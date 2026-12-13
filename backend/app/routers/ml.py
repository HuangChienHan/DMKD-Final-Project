"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 圖機器學習指標查詢路由

提供：
- GET /api/ml/metrics：回傳 Top-10 高中介中心性實體清單、全圖 Louvain 社群摘要與
  PROJECT_BLACKBOX 案件節點之 mlRiskScore 排行。
"""

from __future__ import annotations

from collections import Counter
from typing import Literal

from fastapi import APIRouter

from backend.app.config import settings
from backend.app.db import run_read
from backend.app.routers.graph import pick_primary_category
from backend.app.schemas import (
    CaseRiskRankItem,
    CentralityRankItem,
    CommunitySummaryItem,
    GraphMLMetricsResponse,
)

router = APIRouter(prefix="/api/ml", tags=["Graph ML Metrics"])


def _fetch_persisted_modularity_q() -> float:
    """從 Neo4j `:GraphMLMetadata {id: 'LATEST'}` 動態讀取最新計算的 Louvain Modularity Q。"""
    rows = run_read(
        """
        MATCH (m:GraphMLMetadata {id: 'LATEST'})
        RETURN toFloat(m.modularityQ) AS modularityQ
        LIMIT 1
        """
    )
    if rows and rows[0].get("modularityQ") is not None:
        return round(float(rows[0]["modularityQ"]), 4)
    return 0.0


@router.get("/metrics", response_model=GraphMLMetricsResponse)
def get_ml_metrics() -> GraphMLMetricsResponse:
    """
    從 Neo4j 即時彙整並回傳：
    1. Top-10 高中介中心性實體（Betweenness Centrality）
    2. 全圖 Louvain 社群摘要（優先呈現含 PROJECT_BLACKBOX 案件節點與前 10 大社群）
    3. PROJECT_BLACKBOX 案件節點之 mlRiskScore 排行
    """
    # 1. Top-10 高中介中心性實體
    top_bc_rows = run_read(
        """
        MATCH (n)
        WHERE n.betweennessScore IS NOT NULL AND NOT n:Country
        RETURN coalesce(n.id, elementId(n)) AS nodeId,
               coalesce(n.name, n.id, 'Unknown') AS name,
               labels(n) AS labels,
               toFloat(n.betweennessScore) AS betweennessScore,
               toInteger(coalesce(n.communityId, -1)) AS communityId
        ORDER BY betweennessScore DESC, name ASC
        LIMIT 10
        """
    )

    top_centrality: list[CentralityRankItem] = [
        CentralityRankItem(
            rank=idx,
            nodeId=str(row["nodeId"]),
            name=str(row["name"]),
            category=pick_primary_category(list(row["labels"] or [])),
            betweennessScore=round(float(row["betweennessScore"]), 8),
            communityId=int(row["communityId"]),
        )
        for idx, row in enumerate(top_bc_rows, start=1)
    ]

    # 2. 全圖 Louvain 社群摘要（計算成員數、主導標籤、核心實體與風險等級）
    comm_rows = run_read(
        """
        MATCH (n)
        WHERE n.communityId IS NOT NULL AND NOT n:Country
        WITH toInteger(n.communityId) AS cid, n
        ORDER BY coalesce(n.mlRiskScore, 0.0) DESC, coalesce(n.betweennessScore, 0.0) DESC
        WITH cid,
             count(n) AS memberCount,
             any(x IN collect(n.caseTag) WHERE x = $caseTag) AS hasCaseEntity,
             [x IN collect(labels(n)[0])] AS allLabels,
             collect(coalesce(n.name, n.id))[0..5] AS topNames
        RETURN cid AS communityId,
               memberCount,
               hasCaseEntity,
               allLabels,
               topNames
        ORDER BY hasCaseEntity DESC, memberCount DESC
        LIMIT 15
        """,
        {"caseTag": settings.case_tag},
    )

    communities: list[CommunitySummaryItem] = []
    for row in comm_rows:
        label_counts = Counter(row.get("allLabels") or [])
        dominant_category = (
            label_counts.most_common(1)[0][0] if label_counts else "Entity"
        )
        member_count = int(row["memberCount"])
        has_case = bool(row["hasCaseEntity"])

        suspicion: Literal["CRITICAL", "HIGH", "LOW"]
        if has_case:
            suspicion = "CRITICAL"
        elif member_count >= 100:
            suspicion = "HIGH"
        else:
            suspicion = "LOW"

        communities.append(
            CommunitySummaryItem(
                communityId=int(row["communityId"]),
                memberCount=member_count,
                dominantCategory=str(dominant_category),
                keyEntities=[str(e) for e in (row.get("topNames") or [])[:5]],
                suspicionLevel=suspicion,
            )
        )

    # 3. PROJECT_BLACKBOX 案件節點 mlRiskScore 排行
    case_risk_rows = run_read(
        """
        MATCH (n {caseTag: $caseTag})
        WHERE n.mlRiskScore IS NOT NULL
        RETURN n.id AS nodeId,
               coalesce(n.name, n.id) AS name,
               labels(n) AS labels,
               toFloat(n.mlRiskScore) AS mlRiskScore,
               toFloat(coalesce(n.betweennessScore, 0.0)) AS betweennessScore,
               toInteger(coalesce(n.communityId, -1)) AS communityId
        ORDER BY mlRiskScore DESC, nodeId ASC
        """,
        {"caseTag": settings.case_tag},
    )

    case_risk_ranking: list[CaseRiskRankItem] = [
        CaseRiskRankItem(
            rank=idx,
            nodeId=str(row["nodeId"]),
            name=str(row["name"]),
            category=pick_primary_category(list(row["labels"] or [])),
            mlRiskScore=round(float(row["mlRiskScore"]), 6),
            betweennessScore=round(float(row["betweennessScore"]), 8),
            communityId=int(row["communityId"]),
        )
        for idx, row in enumerate(case_risk_rows, start=1)
    ]

    return GraphMLMetricsResponse(
        topCentralityEntities=top_centrality,
        communities=communities,
        modularityScore=_fetch_persisted_modularity_q(),
        caseRiskRanking=case_risk_ranking,
    )
