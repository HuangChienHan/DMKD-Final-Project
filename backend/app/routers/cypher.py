"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 互動 Cypher 鑑識終端機安全執行路由

提供：
- POST /api/cypher/execute

內建安全護欄（Safety Guardrail）攔截破壞性與高權限資料庫操作，
並遞迴走訪 Neo4j Driver 回傳之 Node / Relationship / Path 物件，
轉換為與 graph.py 完全相容之 Cytoscape.js JSON 格式與英文遙測日誌。
"""

from __future__ import annotations

import re
import time
from typing import Any

from fastapi import APIRouter, HTTPException
from neo4j.exceptions import Neo4jError
from neo4j.graph import Node, Path, Relationship

from backend.app.config import settings
from backend.app.db import get_driver
from backend.app.routers.graph import build_cytoscape_edge, build_cytoscape_node
from backend.app.schemas import (
    CypherExecuteRequest,
    CypherExecuteResponse,
    CytoscapeEdge,
    CytoscapeNode,
)

router = APIRouter(prefix="/api", tags=["Live Cypher Forensic Terminal"])

# 安全護欄：不分大小寫攔截破壞性或高權限管理指令
UNSAFE_CYPHER_PATTERN = re.compile(
    r"(?i)(?:"
    r"\bDELETE\b|"
    r"\bDETACH\b|"
    r"\bDROP\b|"
    r"\bREMOVE\b|"
    r"\bCREATE\s+CONSTRAINT\b|"
    r"\bCALL\s+dbms\b|"
    r"\bapoc\.export\b"
    r")"
)


def _validate_safe_cypher(cypher: str) -> str:
    """驗證 Cypher 語句是否非空且未觸犯安全護欄，違規時拋出 HTTP 400。"""
    cleaned = cypher.strip()
    if not cleaned:
        raise HTTPException(
            status_code=400,
            detail="Cypher statement cannot be empty.",
        )

    if UNSAFE_CYPHER_PATTERN.search(cleaned):
        raise HTTPException(
            status_code=400,
            detail="Blocked unsafe Cypher operation in forensic console",
        )
    return cleaned


def _record_node(node: Node, nodes_by_elem_id: dict[str, Node]) -> None:
    """將 Neo4j Node 登錄至暫存表，若已有完整屬性節點則避免被空殼端點覆寫。"""
    elem_id = node.element_id
    existing = nodes_by_elem_id.get(elem_id)
    if existing is None:
        nodes_by_elem_id[elem_id] = node
        return
    # 若既有的只是無標籤無屬性的 Relationship 端點存根，則以完整節點取代
    if not existing.labels and not dict(existing) and (node.labels or dict(node)):
        nodes_by_elem_id[elem_id] = node


def _extract_graph_objects(
    value: Any,
    nodes_by_elem_id: dict[str, Node],
    rels_by_elem_id: dict[str, Relationship],
) -> None:
    """遞迴走訪 Record 欄位值，擷取所有 Node、Relationship 與 Path 物件。"""
    if value is None:
        return

    if isinstance(value, Node):
        _record_node(value, nodes_by_elem_id)
    elif isinstance(value, Relationship):
        rels_by_elem_id[value.element_id] = value
        if value.start_node is not None:
            _record_node(value.start_node, nodes_by_elem_id)
        if value.end_node is not None:
            _record_node(value.end_node, nodes_by_elem_id)
    elif isinstance(value, Path):
        for n in value.nodes:
            _record_node(n, nodes_by_elem_id)
        for r in value.relationships:
            rels_by_elem_id[r.element_id] = r
            if r.start_node is not None:
                _record_node(r.start_node, nodes_by_elem_id)
            if r.end_node is not None:
                _record_node(r.end_node, nodes_by_elem_id)
    elif isinstance(value, (list, tuple, set)):
        for item in value:
            _extract_graph_objects(item, nodes_by_elem_id, rels_by_elem_id)
    elif isinstance(value, dict):
        for v in value.values():
            _extract_graph_objects(v, nodes_by_elem_id, rels_by_elem_id)


def _node_to_cytoscape(node: Node) -> CytoscapeNode:
    """將 Neo4j Node 實例透過 graph.py 共用函式轉換為 CytoscapeNode。"""
    props = dict(node)
    labels = list(node.labels)
    fallback_id = str(props.get("id") or props.get("code") or node.element_id)
    return build_cytoscape_node(
        {
            "nodeId": fallback_id,
            "labels": labels,
            "props": props,
        }
    )


@router.post("/cypher/execute", response_model=CypherExecuteResponse)
def execute_cypher_console(request: CypherExecuteRequest) -> CypherExecuteResponse:
    """
    於鑑識終端機安全執行使用者或巨集輸入之 Cypher 語法，
    自動擷取圖譜節點與邊線並回傳 Cytoscape.js 相容格式與遙測日誌。
    """
    safe_cypher = _validate_safe_cypher(request.cypher)
    driver = get_driver()
    db_name = settings.neo4j_database

    t0 = time.perf_counter()
    nodes_by_elem_id: dict[str, Node] = {}
    rels_by_elem_id: dict[str, Relationship] = {}

    try:
        with driver.session(database=db_name) as session:
            result = session.run(safe_cypher)
            records = list(result)
            summary = result.consume()

            for record in records:
                for val in record.values():
                    _extract_graph_objects(val, nodes_by_elem_id, rels_by_elem_id)

            # 若有僅回傳 Relationship 導致端點為空殼存根，補查完整節點屬性以維持圖譜完整
            stub_elem_ids = [
                eid
                for eid, node in nodes_by_elem_id.items()
                if not node.labels and not dict(node)
            ]
            if stub_elem_ids:
                hydrate_res = session.run(
                    "MATCH (n) WHERE elementId(n) IN $eids RETURN n",
                    {"eids": stub_elem_ids},
                )
                for h_rec in hydrate_res:
                    hydrated = h_rec.get("n")
                    if isinstance(hydrated, Node):
                        nodes_by_elem_id[hydrated.element_id] = hydrated

    except Neo4jError as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Cypher execution error: {exc.message or str(exc)}",
        ) from exc

    execution_time_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    record_count = len(records)

    # 轉換所有擷取到的節點並建立 element_id -> Cytoscape node.id 對照表
    elem_id_to_cy_id: dict[str, str] = {}
    cy_nodes_by_id: dict[str, CytoscapeNode] = {}
    for elem_id, node in nodes_by_elem_id.items():
        cy_node = _node_to_cytoscape(node)
        elem_id_to_cy_id[elem_id] = cy_node.data.id
        cy_nodes_by_id[cy_node.data.id] = cy_node

    # 轉換所有擷取到的關係邊（自動套用 purple-bridge / high-risk-edge 等語意樣式類別）
    cy_edges_by_id: dict[str, CytoscapeEdge] = {}
    for rel in rels_by_elem_id.values():
        if rel.start_node is None or rel.end_node is None:
            continue
        src_id = elem_id_to_cy_id.get(rel.start_node.element_id)
        dst_id = elem_id_to_cy_id.get(rel.end_node.element_id)
        if not src_id or not dst_id:
            continue
        cy_edge = build_cytoscape_edge(src_id, dst_id, rel.type, dict(rel))
        cy_edges_by_id[cy_edge.data.id] = cy_edge

    cy_nodes = list(cy_nodes_by_id.values())
    cy_edges = list(cy_edges_by_id.values())

    # 建構專業英文鑑識遙測日誌
    logs: list[str] = []
    mode_verb = "merged to canvas" if request.mode == "merge" else "replaced canvas"

    if record_count == 0:
        status = "PATH_TERMINATED"
        logs.append("[ALERT] 0 RECORDS RETURNED // PATH_TERMINATED")
        logs.append(
            f"[TELEMETRY] {execution_time_ms:.1f}ms | Neo4j 5.x | "
            "No downstream traversal path matched in current graph topology"
        )
    else:
        status = "EXECUTED"
        logs.append(
            f"[OK] {execution_time_ms:.1f}ms | Neo4j 5.x | "
            f"{record_count} record(s) | +{len(cy_nodes)} nodes, +{len(cy_edges)} edges {mode_verb}"
        )

        # 若有資料庫寫入計數（例如 MERGE SAME_AS 或 SET isInferredHighRisk），回報變更摘要
        counters = summary.counters
        if counters.relationships_created > 0 or counters.properties_set > 0:
            logs.append(
                f"[WRITE] +{counters.relationships_created} rel(s) created, "
                f"{counters.properties_set} property update(s) committed"
            )

        same_as_edges = [e for e in cy_edges if e.data.type == "SAME_AS"]
        if same_as_edges:
            pairs = ", ".join(
                f"{e.data.source} <-> {e.data.target}" for e in same_as_edges
            )
            logs.append(
                f"[OWL] Active owl:sameAs bridge(s): {len(same_as_edges)} ({pairs})"
            )

        high_risk_nodes = [n for n in cy_nodes if n.data.isInferredHighRisk]
        if high_risk_nodes:
            logs.append(
                f"[RDFS] High-risk taxonomy entities flagged: {len(high_risk_nodes)} node(s)"
            )

        masterminds = [n.data.label for n in cy_nodes if n.data.category == "Person"]
        if masterminds:
            logs.append(f"[TARGET] Mastermind UBO locked: {', '.join(masterminds)}")

    return CypherExecuteResponse(
        status=status,
        executionTimeMs=execution_time_ms,
        recordCount=record_count,
        nodes=cy_nodes,
        edges=cy_edges,
        logs=logs,
    )
