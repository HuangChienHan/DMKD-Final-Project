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
    """格式化檢索到的專案定義 AML 指標供 Gemini 參考。"""
    if not regs:
        return "No project-defined AML investigation indicators retrieved."
    blocks = []
    for idx, reg in enumerate(regs, start=1):
        blocks.append(
            f"[Project-Defined AML Indicator #{idx}] ID={reg['id']} | {reg['code']}: {reg['title']} "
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
        prompt = f"""You are ARGUS, an AML investigation assistant reporting on a live Neo4j Knowledge Graph for a synthetic case study (PROJECT_BLACKBOX).

INVESTIGATOR QUESTION:
{query}

LIVE NEO4J GRAPH TRAVERSAL RESULT (VERIFIED FACTS):
{json.dumps(broken_ctx, indent=2)}

RETRIEVED PROJECT-DEFINED AML INVESTIGATION INDICATORS (Top-3):
{_format_regulations_for_prompt(regs)}

STRICT SEMANTIC GROUNDING & COMPLIANCE INSTRUCTIONS:
1. Respond concisely in clear, professional English suitable for a live demonstration. Do NOT include any arbitrary report date.
2. Organize the response using these 5 concise sections:
   - **Investigation Status**
   - **Verified Graph Facts**
   - **Missing Relationships**
   - **Supported AML Indicators**
   - **Missing Evidence & Recommended Next Steps**
3. **Investigation Status**: Explicitly state that the investigation status is **PATH_TERMINATED** at `Apex Cloud Infra (OPEX-704)`.
4. **Verified Graph Facts**: Report ONLY the verified facts present in the JSON above (e.g., `Meridian Clearing Hub (FIN_MERIDIAN)` disbursed `$48,500,000 USD` to `Apex Cloud Infra (OPEX-704)`, ledger code `GL-9901`, Tax ID `CY-884120`, on `2024-09-14`, with `0` outbound downstream transfers). Do NOT invent any transaction amounts, dates, voucher identifiers, or other metadata not present in the JSON.
5. **Missing Relationships (Strict Broken-Ledger Guardrail)**:
   - Explain clearly that `OPEX-704` has **0 outbound downstream transfers** and no `SAME_AS` entity-resolution bridge is currently materialized in Neo4j.
   - Do NOT identify any disconnected downstream companies as confirmed recipients.
   - Do NOT identify an Ultimate Beneficial Owner (UBO) through an unavailable path.
6. **Supported AML Indicators**:
   - Treat `Indicator R-14.1`, `Indicator R-14.2`, and `Indicator R-14.3` strictly as **project-defined AML investigation indicators**, NOT legally binding regulations or official FATF articles.
   - Note that the broken ledger motivates checking for potential split-ledger linkage under `Indicator R-14.1`, while `Indicator R-14.2` (shell layering / jurisdiction subsumption) and `Indicator R-14.3` (insider rule override) are **not supported** by the currently traversed `PATH_TERMINATED` subgraph.
   - Do NOT infer `OffshoreSecrecyHaven` or `HighRiskJurisdiction` subsumption solely from the `CY-` prefix of `taxId`; no jurisdiction or shell-company nodes were reached in this traversal.
7. **Missing Evidence & Recommended Next Steps**:
   - Recommend further evidence collection (such as physical/VR forensic document review and evaluating `owl:sameAs` entity resolution on shared Tax ID `CY-884120`) as next steps requiring authorized human review.
   - Do NOT claim criminal conduct, intent, or insider collusion is proven, and do NOT claim assets must be frozen or credentials revoked under FATF requirements.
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

    inferred_risk_count = int(reasoning_state.get("totalInferredRiskEdges") or 0)
    inferred_risk_materialized = inferred_risk_count > 0

    prompt = f"""You are ARGUS, an AML investigation assistant operating on a live Neo4j Knowledge Graph enhanced with OWL 2 DL ontology semantics for a synthetic case study (PROJECT_BLACKBOX).

CURRENT INVESTIGATION SCENE: {scene}
LIVE ONTOLOGY REASONING STATE (NEO4J MATERIALIZATION STATUS):
- OPEX-704 owl:sameAs Active: {reasoning_state.get('opexSameAsActive')}
- Total Materialized SAME_AS Edges in Neo4j: {reasoning_state.get('totalSameAsEdges')}
- INFERRED_HIGH_RISK Edges Materialized in Neo4j: {inferred_risk_materialized} (count={inferred_risk_count}, flaggedHighRiskNodes={reasoning_state.get('flaggedHighRiskNodes')})

INVESTIGATOR QUESTION:
{query}

LIVE NEO4J MULTI-HOP SUBGRAPH EVIDENCE (GROUND TRUTH):
{json.dumps(graph_context, indent=2)}

RETRIEVED PROJECT-DEFINED AML INVESTIGATION INDICATORS (Top-3):
{_format_regulations_for_prompt(regs)}

STRICT SEMANTIC GROUNDING & REPORTING INSTRUCTIONS (THESE OVERRIDE ANY LOOSER WORDING IN RETRIEVED INDICATOR TEXT):
1. **Ontology Type Safety**:
   - `ShellCompany` is a financial entity class.
   - `OffshoreSecrecyHaven` is a jurisdiction class, and `OffshoreSecrecyHaven` is a subclass of `HighRiskJurisdiction` (`OffshoreSecrecyHaven rdfs:subClassOf HighRiskJurisdiction`).
   - A `ShellCompany` is linked to a jurisdiction (`Country`) via `REGISTERED_IN`.
   - A `ShellCompany` registered in a `HighRiskJurisdiction` satisfies the formally defined OWL class condition `HighRiskShellEntity` (`ShellCompany` with `registeredIn some HighRiskJurisdiction`).
   - **NEVER** classify a `ShellCompany` directly as an `OffshoreSecrecyHaven` or a `HighRiskJurisdiction`.
   - Clearly distinguish formally defined OWL classes (defined in the ontology) from the selected inference rules actually materialized in Neo4j (`SAME_AS` edges and `INFERRED_HIGH_RISK` edges / `isInferredHighRisk` flags).
   - ONLY claim that `SAME_AS` or `INFERRED_HIGH_RISK` has been materialized in Neo4j if the `LIVE ONTOLOGY REASONING STATE` and JSON evidence above confirm it. Specifically, if `INFERRED_HIGH_RISK Edges Materialized in Neo4j` is `False` (count=0, `shellFlaggedHighRisk: false`), explicitly state that while the jurisdiction taxonomy (`Country -> OffshoreSecrecyHaven -> HighRiskJurisdiction`) is present in the graph, `INFERRED_HIGH_RISK` edges and `isInferredHighRisk` flags have NOT yet been materialized in Neo4j.
2. **Synthetic Case Assumptions & AML Indicator Phrasing**:
   - Explicitly note that classifying `VGB` (British Virgin Islands), `CYP` (Cyprus), and `LVA` (Latvia) as `OffshoreSecrecyHaven` / `HighRiskJurisdiction` is based on **project-defined synthetic case assumptions**, NOT official FATF jurisdiction designations.
   - `Indicator R-14.1`, `Indicator R-14.2`, and `Indicator R-14.3` are **project-defined AML investigation indicators**, NOT legally binding regulations or official FATF articles.
   - When supported by the scoped graph evidence, use these exact phrasings:
     - `Matches Indicator R-14.1` (for resolved dual-account / shared-Tax-ID split-ledger links)
     - `Evidence supports Indicator R-14.2` (for multi-jurisdiction shell layering registered in synthetic high-risk jurisdictions)
     - `Potential risk associated with Indicator R-14.3` (for privileged internal account `EXEMPTED_RULE` overrides observed in the scoped chain)
3. **Evidence-Grounded Conclusions**:
   - Clearly distinguish: (a) retrieved graph facts, (b) ontology-based inferences, (c) potential investigation findings, and (d) recommended human review.
   - Do NOT claim that criminal conduct, intent (e.g., "to evade/bypass monitoring thresholds"), or insider collusion/facilitation has been legally proven; describe `EXEMPTED_RULE` entries neutrally as observed administrative rule exemptions indicating potential risk.
   - When identifying a beneficial owner (e.g., `Elena Volkova (PER_VOLKOVA)`), ALWAYS state explicitly that this identification is **based on the synthetic case graph** (`BENEFICIAL_OWNER_OF`).
   - Do NOT claim that assets must be frozen or credentials must be revoked under FATF requirements; present any potential freezes, credential reviews, or escalations solely as **recommendations requiring authorized human review**.
4. **Financial Evidence & No Fabrication**:
   - Include individual transfer amounts when supported by the retrieved JSON (e.g., initial `PAID_TO` disbursement and each downstream `ROUTED_TO` shell transfer amount).
   - Do NOT double-count upstream and downstream transfers of the same funds (clearly indicate when downstream shell transfers partition the same upstream disbursement).
   - Do NOT invent transaction amounts, dates, voucher identifiers, or other metadata not present in the JSON evidence (note that `OPEX-704` carries `ledgerCode: GL-9901` and `ADV-912` carries `voucherCode: VOUCHER-GL-9901`; they share `taxId: CY-884120`).
5. **Report Metadata**:
   - Do NOT generate an arbitrary report date; omit any report date header. Only cite actual transaction or exemption timestamps present in the retrieved JSON.
6. **Strict Chain Scoping (Zero Cross-Chain Contamination)**:
   - If the question targets a specific entity or chain (such as `OPEX-704`, `Meridian Clearing Hub`, or Chain A), report ONLY entities, transfers, shells, jurisdictions, trusts, UBOs, and insiders connected to that queried chain.
   - NEVER mention entities, shell companies, or people from unrelated chains (e.g., Chain B / `Valkyrie Nordics Ltd.` / `Marcus Vance`, or Chain C / `Baltic Crest Holdings` / `Soren Lindqvist`) ANYWHERE in the response — not even in Recommended Next Steps — unless the question explicitly asks for a global, cross-chain, or entire-database summary.
7. **Entity Naming & Concise Live-Demo Structure**:
   - For EVERY entity referenced, ALWAYS write BOTH its full canonical English name AND its node ID in parentheses (for example: `Aegis Holdings Ltd. (SHELL_AEGIS)`, `Valkyrie Advisory Group (SHELL_VALKYRIE)`, `Baltic Star Capital (SHELL_BALTIC_STAR)`, `Victor Chen (ADM_VCHEN)`, `Elena Volkova (PER_VOLKOVA)`).
   - Include relevant ISO jurisdiction codes (`VGB`, `CYP`, `LVA`), ledger/voucher codes (`GL-9901`, `VOUCHER-GL-9901`), shared Tax IDs, USD amounts, and ontology class names (`OffshoreSecrecyHaven`, `HighRiskJurisdiction`, `HighRiskShellEntity`) whenever supported by the scoped evidence.
   - Keep the report concise, clear, and suitable for a live demonstration, organized into these 5 sections:
     1. **Investigation Status**
     2. **Verified Graph Facts**
     3. **Discovered Relationships**
     4. **Supported AML Indicators**
     5. **Missing Evidence & Recommended Next Steps**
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

    prompt = f"""You are ARGUS Autonomous AML Investigation Agent. You have just completed an ontology-guided graph scan across the selected scope of the synthetic PROJECT_BLACKBOX Knowledge Graph using Cypher-materialized `owl:hasKey(hasTaxId)` entity resolution (`SAME_AS`) and `rdfs:subClassOf` jurisdiction subsumption (`INFERRED_HIGH_RISK`).

SCAN SCOPE SUMMARY (GROUND TRUTH — DO NOT INVENT ANY OTHER CHAINS, ENTITIES, OR AMOUNTS):
- Detected Networks Count: {chain_count}
- Scanned Chain IDs: {chains_label}
- Verified Total Routed Volume in Scope (non-double-counted upstream disbursements): ${total_laundered_usd:,.2f} USD
- Beneficial Owners Identified in Synthetic Case Graph: {ubos_label}

DISCOVERED PARALLEL NETWORKS:
{json.dumps(waves_summary, indent=2)}

INSIDER COMPLIANCE OVERRIDE EVIDENCE IN SCANNED SCOPE:
{json.dumps(insider_summary, indent=2)}

RETRIEVED PROJECT-DEFINED AML INVESTIGATION INDICATORS:
{_format_regulations_for_prompt(regs)}

STRICT SEMANTIC GROUNDING & REPORTING TASK:
Produce a concise, structured English **Multi-Network AML Investigation Summary** strictly grounded in the JSON evidence above. Do NOT generate an arbitrary report date.
1. **Investigation Status & Scope Summary**: Summarize ONLY the {chain_count} detected network(s) ({chains_label}) totaling **${total_laundered_usd:,.2f} USD** (without double-counting upstream and downstream transfers of the same funds), naming ONLY the beneficial owner(s) present in the synthetic case graph above ({ubos_label}). Do NOT mention any chains, entities, UBOs, or amounts not in the JSON payload.
2. **Ontology Type Safety & Synthetic Assumptions**: Distinguish `ShellCompany` entities from `Jurisdiction` classes (`VGB`, `CYP`, `LVA` are classified as `OffshoreSecrecyHaven` ⊑ `HighRiskJurisdiction` under project-defined synthetic case assumptions, NOT official FATF designations). Never classify a shell company directly as a jurisdiction; shell companies registered in a `HighRiskJurisdiction` satisfy the `HighRiskShellEntity` class condition.
3. **Supported AML Indicators**: Treat `Indicator R-14.1`, `Indicator R-14.2`, and `Indicator R-14.3` as project-defined AML investigation indicators (not legally binding regulations or official FATF articles). Map ONLY observed findings using: `Matches Indicator R-14.1`, `Evidence supports Indicator R-14.2`, and `Potential risk associated with Indicator R-14.3` (ONLY if `INSIDER COMPLIANCE OVERRIDE EVIDENCE` is non-empty).
4. **Recommended Human Review**: Do NOT claim criminal conduct, intent, or insider collusion is legally proven, and do NOT claim assets must be frozen or credentials revoked under FATF requirements. Present any account review, hold/freeze evaluation, credential review, or escalation strictly as recommendations requiring authorized human review.
"""
    client = get_genai_client()
    resp = client.models.generate_content(
        model=settings.gemini_chat_model,
        contents=prompt,
    )
    return (resp.text or "").strip(), reg_ids
