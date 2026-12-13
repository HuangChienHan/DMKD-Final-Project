"""
PROJECT BLACKBOX (ARGUS Investigation OS) — GraphRAG 對話與自主探勘代理路由

提供：
- POST /api/agent/chat
- POST /api/agent/autonomous-scan
"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter

from backend.app.config import settings
from backend.app.db import run_read
from backend.app.routers.graph import (
    build_cytoscape_edge,
    build_cytoscape_node,
    infer_subclass,
    resolve_sameas,
)
from backend.app.schemas import (
    AgentChatRequest,
    AgentChatResponse,
    AutonomousScanRequest,
    AutonomousScanResponse,
    CytoscapeEdge,
    CytoscapeNode,
    InferSubclassRequest,
    ResolveSameAsRequest,
    ScanWave,
)
from backend.app.services.graphrag_service import (
    generate_conviction_report,
    query_graphrag,
)
from backend.app.services.traditional_rag_service import query_traditional_rag

router = APIRouter(prefix="/api/agent", tags=["GraphRAG & Autonomous Agent"])


@router.post("/chat", response_model=AgentChatResponse)
def agent_chat(request: AgentChatRequest) -> AgentChatResponse:
    """
    調查對話端點：預設執行 GraphRAG（FATF 向量檢索 + Neo4j 即時多跳子圖），
    亦可切換 `mode="traditional_rag"` 進行純向量 RAG 對照測試。
    """
    if request.mode == "traditional_rag":
        return query_traditional_rag(request.query)
    return query_graphrag(request.query, scene=request.scene)


@router.post("/autonomous-scan", response_model=AutonomousScanResponse)
def autonomous_scan(
    request: AutonomousScanRequest | None = None,
) -> AutonomousScanResponse:
    """
    自主探勘代理全圖掃描：
    1. 套用 `owl:hasKey(hasTaxId)` 規則合併全庫 Chain A / B / C 三組雙重供應商帳目。
    2. 套用 `HighRiskJurisdiction` 子類別推論，標記所有離岸保密天堂空殼公司。
    3. 建構結構化 `waves` 動畫序列（Chain A / Chain B / Chain C 與三位主謀）。
    4. 由 Gemini 結合 FATF R-14.1 ~ R-14.3 生成終局英文綜合定罪報告與 `citedNodeIds`。
    """
    req = request or AutonomousScanRequest()

    # Step 1: 全庫套用 owl:hasKey(hasTaxId) 實體解析合併（Chain A / B / C）
    resolve_sameas(ResolveSameAsRequest(chainScope="ALL", persist=True))

    # Step 2: 全庫套用 HighRiskJurisdiction 子類別推論
    infer_subclass(InferSubclassRequest(targetClass="HighRiskJurisdiction"))

    # Step 3: 依序組裝三條洗錢網絡之 Wave 動畫序列
    chain_rows = run_read(
        """
        MATCH (f:FinancialEntity {caseTag: $caseTag})-[p:PAID_TO]->(v1:VendorEntity)
              -[s:SAME_AS]-(v2:VendorEntity)-[:ROUTED_TO]->(sh:ShellCompany)
        OPTIONAL MATCH (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)
        OPTIONAL MATCH (uboTrust:Person)-[:BENEFICIAL_OWNER_OF]->(tr)
        OPTIONAL MATCH (uboShell:Person)-[:BENEFICIAL_OWNER_OF]->(sh)
        WITH f, p, v1, s, v2,
             collect(DISTINCT sh.id) AS shellIds,
             collect(DISTINCT sh.name) AS shellNames,
             collect(DISTINCT sh.jurisdictionCode) AS jurisdictions,
             coalesce(head(collect(DISTINCT uboTrust.id)), head(collect(DISTINCT uboShell.id))) AS mastermindId,
             coalesce(head(collect(DISTINCT uboTrust.name)), head(collect(DISTINCT uboShell.name))) AS mastermindName
        RETURN f.chainId AS chainId,
               f.id AS sourceFundId,
               f.name AS sourceFundName,
               p.amount AS launderedAmountUsd,
               v1.id AS v1Id,
               v2.id AS v2Id,
               v1.taxId AS matchedTaxId,
               shellIds,
               shellNames,
               jurisdictions,
               mastermindId,
               mastermindName
        ORDER BY f.chainId
        """,
        {"caseTag": settings.case_tag},
    )

    waves: list[ScanWave] = []
    waves_summary_for_llm: list[dict[str, Any]] = []
    all_cited_node_ids: list[str] = []
    mastermind_ids: list[str] = []
    total_laundered_usd = 0.0

    for row in chain_rows:
        chain_id: Literal["CHAIN_A", "CHAIN_B", "CHAIN_C"] = row["chainId"]
        if not req.includeChainA and chain_id == "CHAIN_A":
            continue

        wave_index = len(waves) + 1
        v1_id = str(row["v1Id"])
        v2_id = str(row["v2Id"])
        tax_id = str(row["matchedTaxId"])
        mastermind_id = str(row["mastermindId"])
        mastermind_name = str(row["mastermindName"])
        amount_usd = float(row["launderedAmountUsd"] or 0.0)

        total_laundered_usd += amount_usd
        if mastermind_id not in mastermind_ids:
            mastermind_ids.append(mastermind_id)

        # 查詢此洗錢鏈之所有相關節點（含國家與本體高風險類別）
        chain_node_rows = run_read(
            """
            MATCH (n {caseTag: $caseTag, chainId: $chainId})
            OPTIONAL MATCH (n)-[:REGISTERED_IN]->(c:Country)
            OPTIONAL MATCH (n)-[:INFERRED_HIGH_RISK]->(cls:OntologyClass)
            WITH collect(DISTINCT n) + collect(DISTINCT c) + collect(DISTINCT cls) AS nodes
            UNWIND nodes AS node
            WITH DISTINCT node
            WHERE node IS NOT NULL
            RETURN coalesce(node.id, node.code) AS nodeId,
                   labels(node) AS labels,
                   properties(node) AS props
            ORDER BY nodeId
            """,
            {"caseTag": settings.case_tag, "chainId": chain_id},
        )
        discovered_nodes: list[CytoscapeNode] = [
            build_cytoscape_node(nr) for nr in chain_node_rows
        ]
        chain_node_ids = [n.data.id for n in discovered_nodes]
        for nid in chain_node_ids:
            if nid not in all_cited_node_ids:
                all_cited_node_ids.append(nid)

        # 查詢此洗錢鏈之所有邊
        chain_edge_rows = run_read(
            """
            MATCH (a)-[r]->(b)
            WHERE coalesce(a.id, a.code) IN $nodeIds
              AND coalesce(b.id, b.code) IN $nodeIds
            RETURN DISTINCT coalesce(a.id, a.code) AS sourceId,
                   coalesce(b.id, b.code) AS targetId,
                   type(r) AS relType,
                   properties(r) AS props
            ORDER BY sourceId, relType, targetId
            """,
            {"nodeIds": chain_node_ids},
        )
        discovered_edges: list[CytoscapeEdge] = [
            build_cytoscape_edge(
                er["sourceId"], er["targetId"], er["relType"], er.get("props")
            )
            for er in chain_edge_rows
        ]

        bridge_edge = build_cytoscape_edge(
            v1_id,
            v2_id,
            "SAME_AS",
            {
                "rule": "owl:hasKey(hasTaxId)",
                "inferredBy": "OWL_SAME_AS",
                "matchedKey": tax_id,
                "confidence": 1.0,
            },
        )

        waves.append(
            ScanWave(
                waveIndex=wave_index,
                chainId=chain_id,
                sourceFundName=str(row["sourceFundName"]),
                matchedTaxId=tax_id,
                mergedVendorIds=[v1_id, v2_id],
                bridgeEdge=bridge_edge,
                discoveredNodes=discovered_nodes,
                discoveredEdges=discovered_edges,
                mastermindNodeId=mastermind_id,
                mastermindName=mastermind_name,
                launderedAmountUsd=amount_usd,
            )
        )

        waves_summary_for_llm.append(
            {
                "waveIndex": wave_index,
                "chainId": chain_id,
                "sourceFundId": row["sourceFundId"],
                "sourceFundName": row["sourceFundName"],
                "matchedTaxId": tax_id,
                "mergedVendorIds": [v1_id, v2_id],
                "shellCompanies": row["shellNames"],
                "highRiskJurisdictions": row["jurisdictions"],
                "mastermindNodeId": mastermind_id,
                "mastermindName": mastermind_name,
                "launderedAmountUsd": amount_usd,
            }
        )

    # 查詢內鬼豁免證據（僅限本次掃描涵蓋之 Chain 範圍）供終局定罪報告引用
    included_chain_ids = [w.chainId for w in waves]
    insider_rows = (
        run_read(
            """
            MATCH (adm:InternalAccount {caseTag: $caseTag})-[ex:EXEMPTED_RULE]->(v:VendorEntity)
            WHERE v.chainId IN $chainIds
            RETURN adm.id AS insiderId,
                   adm.name AS insiderName,
                   adm.department AS department,
                   ex.ruleCode AS ruleCode,
                   ex.timestamp AS timestamp,
                   collect(DISTINCT v.id) AS exemptedVendors
            """,
            {"caseTag": settings.case_tag, "chainIds": included_chain_ids},
        )
        if included_chain_ids
        else []
    )
    for ir in insider_rows:
        if ir["insiderId"] not in all_cited_node_ids:
            all_cited_node_ids.append(str(ir["insiderId"]))

    # Step 4: 由 Gemini 生成結合 FATF R-14.1 ~ R-14.3 之終局英文綜合定罪報告
    agent_narrative, cited_reg_ids = generate_conviction_report(
        waves_summary=waves_summary_for_llm,
        insider_summary=insider_rows,
        total_laundered_usd=total_laundered_usd,
    )

    return AutonomousScanResponse(
        totalChainsDetected=len(waves),
        totalLaunderedUsd=round(total_laundered_usd, 2),
        mastermindNodeIds=mastermind_ids,
        waves=waves,
        agentNarrative=agent_narrative,
        citedNodeIds=all_cited_node_ids,
        citedRegulationIds=cited_reg_ids,
    )
