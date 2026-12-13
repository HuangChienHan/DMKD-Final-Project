"""
PROJECT BLACKBOX (ARGUS Investigation OS) — GraphRAG 混合檢索與本體推論對話服務

核心流程：
1. 使用 google-genai (gemini-embedding-001) 產生查詢向量。
2. 於 Neo4j 向量索引 `fatf_regulation_index` 檢索最相關之 Top-3 FATF 反洗錢紅旗條文。
3. 讀取資料庫中 `caseTag: "PROJECT_BLACKBOX"` 的即時圖譜與本體推論狀態（包含 `SAME_AS` 與 `INFERRED_HIGH_RISK`）。
4. 開場斷鏈邏輯：於 `scene == "command"` 詢問 `OPEX-704` 下游金流且尚未建立 `SAME_AS` 邊時，
   嚴格回傳 `status = "PATH_TERMINATED"`，且不洩漏未合併之離岸空殼資訊。
5. 本體解析完成後，組裝結構化多跳子圖上下文交由 Gemini 生成專業英文稽核報告與 `citedNodeIds`。
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any

from google import genai

from backend.app.config import settings
from backend.app.db import run_read
from backend.app.schemas import AgentChatResponse, RetrievedRegulationItem, SceneType


@lru_cache(maxsize=1)
def get_genai_client() -> genai.Client:
    """取得單例 Google GenAI 用戶端。"""
    if not settings.gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. Please check your root .env file."
        )
    return genai.Client(api_key=settings.gemini_api_key)


def embed_query(text: str) -> list[float]:
    """呼叫 gemini-embedding-001 產生 3072 維查詢向量。"""
    client = get_genai_client()
    resp = client.models.embed_content(
        model=settings.gemini_embedding_model,
        contents=[text],
    )
    return [float(v) for v in resp.embeddings[0].values]


def retrieve_fatf_regulations(
    query_vec: list[float], top_k: int = 3
) -> list[dict[str, Any]]:
    """於 Neo4j `fatf_regulation_index` 檢索最相關之 Top-K FATF 法規切片。"""
    cypher = """
    CALL db.index.vector.queryNodes($indexName, $topK, $vec)
    YIELD node, score
    RETURN node.id AS id,
           coalesce(node.code, node.id) AS code,
           coalesce(node.title, '') AS title,
           coalesce(node.text, '') AS text,
           score
    ORDER BY score DESC
    """
    return run_read(
        cypher,
        {
            "indexName": settings.fatf_regulation_index,
            "topK": top_k,
            "vec": query_vec,
        },
    )


def _get_live_reasoning_state() -> dict[str, Any]:
    """查詢 Neo4j 中即時的本體推論狀態（SAME_AS 與 INFERRED_HIGH_RISK）。"""
    rows = run_read(
        """
        OPTIONAL MATCH (v1:VendorEntity {id: 'OPEX-704'})-[rOpex:SAME_AS]-(:VendorEntity)
        WITH count(rOpex) > 0 AS opexSameAsActive
        OPTIONAL MATCH ()-[rAll:SAME_AS]->()
        WITH opexSameAsActive, count(rAll) AS totalSameAsEdges
        OPTIONAL MATCH ()-[rRisk:INFERRED_HIGH_RISK]->()
        WITH opexSameAsActive, totalSameAsEdges, count(rRisk) AS totalInferredRiskEdges
        OPTIONAL MATCH (n {caseTag: $caseTag})
        WHERE n.isInferredHighRisk = true
        RETURN opexSameAsActive,
               totalSameAsEdges,
               totalInferredRiskEdges,
               count(n) AS flaggedHighRiskNodes
        """,
        {"caseTag": settings.case_tag},
    )
    if not rows:
        return {
            "opexSameAsActive": False,
            "totalSameAsEdges": 0,
            "totalInferredRiskEdges": 0,
            "flaggedHighRiskNodes": 0,
        }
    return rows[0]


def _is_opex704_downstream_dead_end_query(query: str, scene: SceneType) -> bool:
    """
    判斷目前提問是否屬於第一幕（command 場景）詢問 OPEX-704 下游資金流向或受益人之情境。
    """
    if scene != "command":
        return False
    q_lower = query.lower()
    mentions_opex = any(
        token in q_lower
        for token in ("opex-704", "opex 704", "apex cloud", "gl-9901", "meridian")
    )
    asks_downstream = any(
        token in q_lower
        for token in (
            "downstream",
            "where did",
            "where does",
            "beneficiary",
            "ubo",
            "shell",
            "flow",
            "trace",
            "follow",
            "after",
            "next",
            "recipient",
            "go",
            "money",
            "fund",
        )
    )
    return mentions_opex and asks_downstream


def _fetch_broken_opex704_context() -> dict[str, Any]:
    """抽取斷鏈狀態下 OPEX-704 的真實可達子圖（下游為 0 筆）。"""
    rows = run_read(
        """
        MATCH (src:FinancialEntity)-[p:PAID_TO]->(v:VendorEntity {id: 'OPEX-704'})
        OPTIONAL MATCH (v)-[out]->(downstream)
        RETURN src.id AS sourceId,
               src.name AS sourceName,
               p.amount AS paidAmount,
               p.currency AS currency,
               p.txDate AS txDate,
               v.id AS vendorId,
               v.name AS vendorName,
               v.ledgerCode AS ledgerCode,
               v.taxId AS taxId,
               count(downstream) AS downstreamCount
        """
    )
    return rows[0] if rows else {"vendorId": "OPEX-704", "downstreamCount": 0}


def _fetch_live_multihop_graph_context() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """
    從 Neo4j 抽取 `PROJECT_BLACKBOX` 即時多跳結構化子圖上下文，包含：
    1. 所有案件節點與屬性（含 ML 指標與高風險標記）
    2. 透過真實 `SAME_AS` 橋接展開之多跳洗錢路徑（Chain A / B / C）
    3. 本體管轄區階層推論結果（Country -> OffshoreSecrecyHaven -> HighRiskJurisdiction）
    4. 內部共犯豁免路徑（ADM_VCHEN -> EXEMPTED_RULE -> OPEX-704 / ADV-912）
    """
    # 1. 所有案件節點清單（供引用比對與屬性查詢）
    all_nodes = run_read(
        """
        MATCH (n {caseTag: $caseTag})
        WHERE NOT n:RegulationChunk AND NOT n:TraditionalChunk
        RETURN n.id AS id,
               labels(n)[0] AS category,
               coalesce(n.name, n.id) AS name,
               n.chainId AS chainId,
               n.taxId AS taxId,
               n.ledgerCode AS ledgerCode,
               n.voucherCode AS voucherCode,
               n.jurisdictionCode AS jurisdictionCode,
               coalesce(n.totalOutflow, n.routedAmount, n.totalAssets) AS amountUsd,
               n.accountId AS accountId,
               n.department AS department,
               n.exemptionRule AS exemptionRule,
               n.role AS role,
               coalesce(n.isInferredHighRisk, false) AS isInferredHighRisk,
               coalesce(n.betweennessScore, 0.0) AS betweennessScore,
               coalesce(n.communityId, -1) AS communityId,
               coalesce(n.mlRiskScore, 0.0) AS mlRiskScore
        ORDER BY n.chainId, n.id
        """,
        {"caseTag": settings.case_tag},
    )

    # 2. 初始資金撥付（PAID_TO）
    disbursements = run_read(
        """
        MATCH (f:FinancialEntity {caseTag: $caseTag})-[p:PAID_TO]->(v:VendorEntity)
        RETURN f.id AS sourceId,
               f.name AS sourceName,
               v.id AS vendorId,
               v.name AS vendorName,
               v.ledgerCode AS ledgerCode,
               v.taxId AS taxId,
               p.amount AS amountUsd,
               p.txDate AS txDate,
               f.chainId AS chainId
        ORDER BY f.chainId
        """,
        {"caseTag": settings.case_tag},
    )

    # 3. 已建立之 owl:sameAs 合併配對與完整多跳路徑
    resolved_chains = run_read(
        """
        MATCH (f:FinancialEntity {caseTag: $caseTag})-[p:PAID_TO]->(v1:VendorEntity)
              -[s:SAME_AS]-(v2:VendorEntity)-[r1:ROUTED_TO]->(sh:ShellCompany)
        OPTIONAL MATCH (sh)-[:REGISTERED_IN]->(c:Country)
        OPTIONAL MATCH (c)-[:INSTANCE_OF]->(mid:OntologyClass)-[:SUBCLASS_OF*1..]->(root:OntologyClass)
        OPTIONAL MATCH (sh)-[r2:ROUTED_TO]->(tr:BeneficiaryTrust)
        OPTIONAL MATCH (uboTrust:Person)-[:BENEFICIAL_OWNER_OF]->(tr)
        OPTIONAL MATCH (uboShell:Person)-[:BENEFICIAL_OWNER_OF]->(sh)
        WITH f, p, v1, s, v2, r1, sh, c, mid, root, tr,
             coalesce(uboTrust, uboShell) AS ubo
        RETURN f.chainId AS chainId,
               f.id AS sourceFundId,
               f.name AS sourceFundName,
               p.amount AS totalDisbursedUsd,
               v1.id AS primaryVendorId,
               v1.name AS primaryVendorName,
               v1.ledgerCode AS ledgerCode,
               v2.id AS shadowVendorId,
               v2.name AS shadowVendorName,
               v2.voucherCode AS voucherCode,
               v1.taxId AS sharedTaxId,
               coalesce(s.rule, 'owl:hasKey(hasTaxId)') AS sameAsRule,
               sh.id AS shellCompanyId,
               sh.name AS shellCompanyName,
               r1.amount AS shellRoutedUsd,
               c.code AS countryCode,
               c.name AS countryName,
               mid.name AS ontologyIntermediateClass,
               root.name AS ontologyRootClass,
               coalesce(sh.isInferredHighRisk, false) AS shellFlaggedHighRisk,
               tr.id AS trustId,
               tr.name AS trustName,
               ubo.id AS uboId,
               ubo.name AS uboName
        ORDER BY f.chainId, sh.id
        """,
        {"caseTag": settings.case_tag},
    )

    # 4. 本體司法管轄區階層推論摘要（不論是否合併皆可透過 OntologyClass 查得）
    taxonomy_shells = run_read(
        """
        MATCH (sh:ShellCompany {caseTag: $caseTag})-[:REGISTERED_IN]->(c:Country)
              -[:INSTANCE_OF]->(mid:OntologyClass)-[:SUBCLASS_OF*1..]->(root:OntologyClass {name: 'HighRiskJurisdiction'})
        OPTIONAL MATCH (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)
        RETURN sh.chainId AS chainId,
               sh.id AS shellId,
               sh.name AS shellName,
               sh.routedAmount AS routedAmountUsd,
               c.code AS countryCode,
               c.name AS countryName,
               mid.name AS immediateClass,
               root.name AS inferredSuperClass,
               coalesce(sh.isInferredHighRisk, false) AS isInferredHighRisk,
               tr.id AS trustId,
               tr.name AS trustName
        ORDER BY sh.chainId, sh.id
        """,
        {"caseTag": settings.case_tag},
    )

    # 5. 內部共犯合規豁免與 6 跳關聯追蹤
    insider_exemptions = run_read(
        """
        MATCH (adm:InternalAccount {caseTag: $caseTag})-[ex:EXEMPTED_RULE]->(v:VendorEntity)
        OPTIONAL MATCH (v)-[:SAME_AS*0..1]-(vLinked:VendorEntity)-[:ROUTED_TO]->(sh:ShellCompany)
                       -[:REGISTERED_IN]->(c:Country)-[:INSTANCE_OF]->(mid:OntologyClass)
                       -[:SUBCLASS_OF*1..]->(root:OntologyClass)
        OPTIONAL MATCH (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)<-[:BENEFICIAL_OWNER_OF]-(ubo:Person)
        RETURN adm.id AS insiderId,
               adm.name AS insiderName,
               adm.accountId AS accountId,
               adm.department AS department,
               ex.ruleCode AS exemptedRuleCode,
               ex.timestamp AS exemptionTimestamp,
               collect(DISTINCT v.id) AS directlyExemptedVendors,
               collect(DISTINCT sh.name) AS downstreamHighRiskShells,
               collect(DISTINCT c.code) AS downstreamCountries,
               collect(DISTINCT root.name) AS bypassedOntologyClasses,
               collect(DISTINCT tr.name) AS linkedTrusts,
               collect(DISTINCT ubo.name) AS linkedMasterminds
        """,
        {"caseTag": settings.case_tag},
    )

    # 6. 全圖平行洗錢網絡彙總統計
    parallel_networks = run_read(
        """
        MATCH (f:FinancialEntity {caseTag: $caseTag})-[p:PAID_TO]->(v1:VendorEntity)
              -[:SAME_AS]-(v2:VendorEntity)-[:ROUTED_TO]->(sh:ShellCompany)
        OPTIONAL MATCH (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)
        OPTIONAL MATCH (uboTrust:Person)-[:BENEFICIAL_OWNER_OF]->(tr)
        OPTIONAL MATCH (uboShell:Person)-[:BENEFICIAL_OWNER_OF]->(sh)
        WITH f, p, v1, v2,
             collect(DISTINCT sh.name) AS shells,
             collect(DISTINCT sh.jurisdictionCode) AS jurisdictions,
             coalesce(head(collect(DISTINCT uboTrust.name)), head(collect(DISTINCT uboShell.name))) AS mastermind,
             coalesce(head(collect(DISTINCT uboTrust.id)), head(collect(DISTINCT uboShell.id))) AS mastermindId
        RETURN f.chainId AS chainId,
               f.name AS sourceFund,
               p.amount AS amountUsd,
               v1.id AS vendorA,
               v2.id AS vendorB,
               v1.taxId AS sharedTaxId,
               shells,
               jurisdictions,
               mastermindId,
               mastermind
        ORDER BY f.chainId
        """,
        {"caseTag": settings.case_tag},
    )

    context = {
        "disbursements": disbursements,
        "resolvedMultiHopChains": resolved_chains,
        "highRiskJurisdictionTaxonomy": taxonomy_shells,
        "insiderCollusionPaths": insider_exemptions,
        "parallelSplitLedgerNetworksSummary": {
            "totalResolvedParallelNetworks": len(parallel_networks),
            "networks": parallel_networks,
        },
    }
    return context, all_nodes


def _extract_cited_node_ids(
    answer_text: str, all_nodes: list[dict[str, Any]]
) -> list[str]:
    """比對 Gemini 回答中提及之節點 ID 或名稱，回傳可於 Cytoscape 高亮之節點 ID 清單。"""
    cited: list[str] = []
    answer_lower = answer_text.lower()
    for node in all_nodes:
        nid = str(node.get("id") or "")
        name = str(node.get("name") or "")
        if not nid:
            continue
        # 完整匹配 ID 或英文名稱
        id_hit = re.search(rf"\b{re.escape(nid)}\b", answer_text, flags=re.IGNORECASE)
        name_hit = bool(name) and len(name) >= 4 and (name.lower() in answer_lower)
        if id_hit or name_hit:
            if nid not in cited:
                cited.append(nid)
    return cited


def _format_regulations_for_prompt(regs: list[dict[str, Any]]) -> str:
    """格式化檢索到的 FATF 條文供 Gemini 參考。"""
    if not regs:
        return "No FATF regulations retrieved."
    blocks = []
    for idx, reg in enumerate(regs, start=1):
        blocks.append(
            f"[Regulation #{idx}] ID={reg['id']} | {reg['code']}: {reg['title']} "
            f"(cosine_score={reg['score']:.4f})\n{reg['text']}"
        )
    return "\n\n".join(blocks)


def _to_retrieved_regulation_items(
    regs: list[dict[str, Any]],
) -> list[RetrievedRegulationItem]:
    """轉換法規檢索結果為 Pydantic 回應結構。"""
    return [
        RetrievedRegulationItem(
            id=str(r["id"]),
            code=str(r["code"]),
            title=str(r["title"]),
            score=round(float(r["score"]), 4),
            excerpt=str(r.get("text", ""))[:240],
        )
        for r in regs
    ]


def query_graphrag(query: str, scene: SceneType = "command") -> AgentChatResponse:
    """
    執行 GraphRAG 混合檢索（FATF 向量檢索 + Neo4j 即時多跳子圖抽取）並由 Gemini 生成專業英文回答。
    """
    query_vec = embed_query(query)
    regs = retrieve_fatf_regulations(query_vec, top_k=3)
    reg_items = _to_retrieved_regulation_items(regs)
    reg_ids = [item.id for item in reg_items]

    reasoning_state = _get_live_reasoning_state()
    opex_same_as_active = bool(reasoning_state.get("opexSameAsActive", False))

    client = get_genai_client()

    # --- 開場斷鏈邏輯（Act 1：OPEX-704 尚未與 ADV-912 建立 SAME_AS 邊） ---
    if not opex_same_as_active and _is_opex704_downstream_dead_end_query(query, scene):
        broken_ctx = _fetch_broken_opex704_context()
        cypher_trace = (
            "MATCH (src:FinancialEntity)-[p:PAID_TO]->(v:VendorEntity {id: 'OPEX-704'}) "
            "OPTIONAL MATCH (v)-[out]->(downstream) "
            "RETURN src, p, v, count(downstream) AS downstreamCount // Result: 0 downstream edges"
        )
        prompt = f"""You are ARGUS, a senior Anti-Money Laundering (AML) forensic compliance investigator operating on a live Neo4j Knowledge Graph.

INVESTIGATOR QUESTION:
{query}

LIVE NEO4J GRAPH TRAVERSAL RESULT (VERIFIED FACTS):
{json.dumps(broken_ctx, indent=2)}

RETRIEVED FATF RED FLAG REGULATIONS (Top-3):
{_format_regulations_for_prompt(regs)}

STRICT COMPLIANCE INSTRUCTIONS:
1. Respond strictly in professional English suitable for an AML compliance audit.
2. Report the verified fact: Meridian Clearing Hub (`FIN_MERIDIAN`) disbursed $48,500,000 USD to Apex Cloud Infra (`OPEX-704`, General Ledger `GL-9901`, Tax ID `CY-884120`) on 2024-09-14.
3. Explicitly state that the live graph query found **0 downstream outbound transfers** from `OPEX-704`, meaning the audit trail is **PATH_TERMINATED** at `OPEX-704` and the Ultimate Beneficial Owner (UBO) cannot currently be traced.
4. Do NOT speculate about or name any unlinked offshore entities that do not appear in the live graph traversal above.
5. Cite the relevant FATF indicator (e.g., Indicator R-14.1 on split-ledger disguise) and recommend executing physical/VR forensic evidence review and `owl:sameAs` entity resolution on shared Tax ID `CY-884120` to bridge the ledger break.
"""
        resp = client.models.generate_content(
            model=settings.gemini_chat_model,
            contents=prompt,
        )
        answer_text = (resp.text or "").strip()
        return AgentChatResponse(
            answer=answer_text,
            citedNodeIds=["FIN_MERIDIAN", "OPEX-704"],
            citedRegulationIds=reg_ids,
            retrievedRegulations=reg_items,
            status="PATH_TERMINATED",
            cypherExecuted=cypher_trace,
        )

    # --- 完整 GraphRAG 多跳檢索與本體推論模式 ---
    graph_context, all_nodes = _fetch_live_multihop_graph_context()
    cypher_trace = (
        "CALL db.index.vector.queryNodes('fatf_regulation_index', 3, $queryVector) "
        "+ Multi-Hop Ontology Traversal (PAID_TO -> SAME_AS -> ROUTED_TO -> REGISTERED_IN "
        "-> INSTANCE_OF -> SUBCLASS_OF*1.. -> HighRiskJurisdiction & EXEMPTED_RULE)"
    )

    prompt = f"""You are ARGUS, a senior Anti-Money Laundering (AML) forensic compliance auditor operating a live Neo4j Knowledge Graph enhanced with OWL 2 DL ontology reasoning.

CURRENT INVESTIGATION SCENE: {scene}
LIVE ONTOLOGY REASONING STATE:
- OPEX-704 owl:sameAs Active: {reasoning_state.get('opexSameAsActive')}
- Total Active SAME_AS Bridges: {reasoning_state.get('totalSameAsEdges')}
- Total INFERRED_HIGH_RISK Links: {reasoning_state.get('totalInferredRiskEdges')}

INVESTIGATOR QUESTION:
{query}

LIVE NEO4J MULTI-HOP SUBGRAPH EVIDENCE (GROUND TRUTH):
{json.dumps(graph_context, indent=2)}

RETRIEVED FATF RED FLAG REGULATIONS (Top-3):
{_format_regulations_for_prompt(regs)}

STRICT AUDIT REPORTING INSTRUCTIONS:
1. Respond in clear, authoritative, professional English (AML forensic compliance tone).
2. Base your answer strictly on the LIVE NEO4J MULTI-HOP SUBGRAPH EVIDENCE and RETRIEVED FATF REGULATIONS above.
3. For EVERY entity referenced in your answer, ALWAYS write BOTH its full canonical English name AND its node ID in parentheses (for example: `Aegis Holdings Ltd. (SHELL_AEGIS)`, `Valkyrie Advisory Group (SHELL_VALKYRIE)`, `Baltic Star Capital (SHELL_BALTIC_STAR)`, `Victor Chen (ADM_VCHEN)`, `Elena Volkova (PER_VOLKOVA)`). Never list only IDs without full names.
4. Explicitly include ISO jurisdiction codes (`VGB`, `CYP`, `LVA`), ledger/voucher codes (`GL-9901`), shared Tax IDs, USD amounts, and ontology classes (`OffshoreSecrecyHaven`, `HighRiskJurisdiction`) whenever relevant to the question.
5. When answering multi-hop, taxonomy, insider collusion, or global pattern aggregation questions, explicitly enumerate every matching entity and hop in the evidence chain and cite applicable FATF indicators (`Indicator R-14.1`, `Indicator R-14.2`, `Indicator R-14.3`).
6. Keep the response well-structured and concise (2-4 short paragraphs or bullet points).
"""
    resp = client.models.generate_content(
        model=settings.gemini_chat_model,
        contents=prompt,
    )
    answer_text = (resp.text or "").strip()
    cited_ids = _extract_cited_node_ids(answer_text, all_nodes)

    return AgentChatResponse(
        answer=answer_text,
        citedNodeIds=cited_ids,
        citedRegulationIds=reg_ids,
        retrievedRegulations=reg_items,
        status="RESOLVED",
        cypherExecuted=cypher_trace,
    )


def generate_conviction_report(
    waves_summary: list[dict[str, Any]],
    insider_summary: list[dict[str, Any]],
    total_laundered_usd: float,
) -> tuple[str, list[str]]:
    """
    供自主代理掃描（Wave 3）呼叫：結合三條犯罪鏈證據與 FATF R-14.1 ~ R-14.3 生成終局英文綜合定罪報告。
    回傳 (report_text, cited_regulation_ids)。
    """
    # 檢索 FATF R-14.1 ~ R-14.3 全部條文
    regs = run_read(
        """
        MATCH (r:RegulationChunk)
        RETURN r.id AS id,
               coalesce(r.code, r.id) AS code,
               coalesce(r.title, '') AS title,
               coalesce(r.text, '') AS text,
               1.0 AS score
        ORDER BY r.code
        """
    )
    reg_ids = [str(r["id"]) for r in regs]

    chain_ids = [str(w.get("chainId")) for w in waves_summary if w.get("chainId")]
    ubo_names = sorted(
        {
            str(w["mastermindName"])
            for w in waves_summary
            if w.get("mastermindName") and str(w["mastermindName"]).lower() != "none"
        }
    )
    chain_count = len(waves_summary)
    chains_label = ", ".join(chain_ids) if chain_ids else "None"
    ubos_label = ", ".join(ubo_names) if ubo_names else "None identified in scanned scope"

    if chain_count == 0:
        return (
            "No split-ledger laundering networks were detected within the selected scan scope "
            "(0 chains, $0.00 USD total laundered volume). No enforcement referral actions are generated.",
            [],
        )

    prompt = f"""You are ARGUS Autonomous AML Forensic Agent. You have just completed an ontology-guided graph scan across the selected scope of the PROJECT_BLACKBOX Knowledge Graph using Cypher-materialized `owl:hasKey(hasTaxId)` entity resolution and `rdfs:subClassOf` HighRiskJurisdiction subsumption.

SCAN SCOPE SUMMARY (GROUND TRUTH — DO NOT INVENT ANY OTHER CHAINS, ENTITIES, OR AMOUNTS):
- Detected Networks Count: {chain_count}
- Scanned Chain IDs: {chains_label}
- Verified Total Laundered Volume: ${total_laundered_usd:,.2f} USD
- Verified Ultimate Beneficial Owners (UBOs) in Scope: {ubos_label}

DISCOVERED PARALLEL LAUNDERING NETWORKS:
{json.dumps(waves_summary, indent=2)}

INSIDER COMPLIANCE OVERRIDE EVIDENCE IN SCANNED SCOPE:
{json.dumps(insider_summary, indent=2)}

APPLICABLE PROJECT-DEFINED AML RED FLAG INDICATORS (REFERENCING FATF RECOMMENDATIONS):
{_format_regulations_for_prompt(regs)}

STRICT REPORTING TASK:
Produce a formal, authoritative English **Multi-Network AML Conviction & Referral Report** strictly grounded in the JSON evidence above:
1. **Executive Verdict**: Summarize ONLY the {chain_count} detected network(s) ({chains_label}) totaling **${total_laundered_usd:,.2f} USD**, naming ONLY the UBO(s) present in the evidence above ({ubos_label}). Do NOT mention any chains, entities, UBOs, or dollar totals that are not in the JSON payload.
2. **Typology & Regulatory Violations**: Map ONLY the actually observed findings to the applicable indicators (`Indicator R-14.1` for shared-Tax-ID split-ledger accounts observed in `waves_summary`, `Indicator R-14.2` for offshore shell jurisdictions observed in `waves_summary`, and `Indicator R-14.3` ONLY if `INSIDER COMPLIANCE OVERRIDE EVIDENCE` is non-empty).
3. **Recommended Enforcement Actions**: Recommend targeted asset freezes and referrals strictly for the shell companies, trusts, UBOs, and insiders (if any) present in the evidence above.

Keep the report crisp, structured, and ready for executive briefing.
"""
    client = get_genai_client()
    resp = client.models.generate_content(
        model=settings.gemini_chat_model,
        contents=prompt,
    )
    return (resp.text or "").strip(), reg_ids
