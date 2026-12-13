"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 圖譜場景與本體推論路由

提供：
- GET  /api/graph/scene/{scene_name}
- POST /api/ontology/resolve-sameas
- POST /api/ontology/infer-subclass
- POST /api/demo/reset
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from backend.app.config import settings
from backend.app.db import execute_cypher_file, run_read, run_write
from backend.app.schemas import (
    CytoscapeEdge,
    CytoscapeEdgeData,
    CytoscapeNode,
    CytoscapeNodeData,
    DemoResetResponse,
    InferredRiskPath,
    InferSubclassRequest,
    InferSubclassResponse,
    ResolveSameAsRequest,
    ResolveSameAsResponse,
    SceneGraphResponse,
    SceneMeta,
    SceneType,
)

router = APIRouter(prefix="/api", tags=["Graph & Ontology Reasoning"])

# 場景英文標題與說明對照表
SCENE_DESCRIPTIONS: dict[SceneType, tuple[str, str]] = {
    "command": (
        "Command Center — General Ledger Anomaly",
        "Primary financial disbursement monitoring room tracking Meridian Clearing Hub and split-ledger vendor accounts.",
    ),
    "offshore": (
        "Offshore Layering Vault — Shell & Jurisdiction Topology",
        "Cross-border shell company routing network linked to OffshoreSecrecyHaven and HighRiskJurisdiction ontology classes.",
    ),
    "audit": (
        "Internal Audit Forensics — Insider Whitelist Override",
        "Compliance audit room investigating unauthorized RULE-AML-404 exemptions by internal administrator accounts.",
    ),
}

# 節點主標籤優先順序（當節點擁有多個標籤時，優先挑選契約標準標籤）
PRIMARY_LABEL_PRIORITY: tuple[str, ...] = (
    "FinancialEntity",
    "VendorEntity",
    "ShellCompany",
    "BeneficiaryTrust",
    "InternalAccount",
    "Person",
    "OntologyClass",
    "Country",
)


def pick_primary_category(labels: list[str]) -> str:
    """依契約優先順序挑選主要節點標籤。"""
    for preferred in PRIMARY_LABEL_PRIORITY:
        if preferred in labels:
            return preferred
    return labels[0] if labels else "Entity"


def build_cytoscape_node(raw: dict[str, Any]) -> CytoscapeNode:
    """將 Neo4j 節點查詢列轉換為標準 CytoscapeNode 物件。"""
    props: dict[str, Any] = dict(raw.get("props") or {})
    labels: list[str] = list(raw.get("labels") or [])
    category = pick_primary_category(labels)

    # 國家節點以 code 作為唯一識別碼，其餘案件節點以 id 為主鍵
    node_id = str(props.get("id") or props.get("code") or raw.get("nodeId") or "")
    label = str(props.get("name") or node_id)

    amount_val = (
        props.get("totalOutflow")
        if props.get("totalOutflow") is not None
        else props.get("routedAmount")
        if props.get("routedAmount") is not None
        else props.get("totalAssets")
    )

    is_high_risk = bool(props.get("isInferredHighRisk", False))
    betweenness = float(props.get("betweennessScore") or 0.0)
    community_id = (
        int(props["communityId"]) if props.get("communityId") is not None else -1
    )
    ml_risk = float(props.get("mlRiskScore") or 0.0)

    # 封裝領域延伸屬性至 extra
    extra_keys = (
        "ledgerCode",
        "voucherCode",
        "accountId",
        "department",
        "exemptionRule",
        "chainId",
        "role",
        "currency",
        "description",
    )
    extra = {k: props[k] for k in extra_keys if props.get(k) is not None}

    # 組合 Cytoscape 視覺樣式類別
    css_classes = [category.lower()]
    if is_high_risk:
        css_classes.append("high-risk")
    if category == "Person":
        css_classes.append("mastermind")
    elif category == "InternalAccount":
        css_classes.append("insider")
    elif category == "OntologyClass":
        css_classes.append("ontology-class")

    return CytoscapeNode(
        data=CytoscapeNodeData(
            id=node_id,
            label=label,
            category=category,
            taxId=props.get("taxId"),
            jurisdictionCode=props.get("jurisdictionCode") or props.get("code"),
            amount=float(amount_val) if amount_val is not None else None,
            betweennessScore=betweenness,
            communityId=community_id,
            mlRiskScore=ml_risk,
            isInferredHighRisk=is_high_risk,
            extra=extra,
        ),
        classes=" ".join(css_classes),
    )


def build_cytoscape_edge(
    source_id: str,
    target_id: str,
    rel_type: str,
    props: dict[str, Any] | None = None,
) -> CytoscapeEdge:
    """將 Neo4j 關係轉換為標準 CytoscapeEdge 物件。"""
    p = props or {}
    inferred = rel_type in ("SAME_AS", "INFERRED_HIGH_RISK") or bool(
        p.get("inferredBy")
    )
    amount_raw = p.get("amount")
    amount_val = float(amount_raw) if amount_raw is not None else None

    css_classes: list[str] = [rel_type.lower().replace("_", "-")]
    if rel_type == "SAME_AS":
        css_classes.append("purple-bridge")
    elif rel_type == "INFERRED_HIGH_RISK":
        css_classes.append("high-risk-edge")
    elif rel_type == "EXEMPTED_RULE":
        css_classes.append("insider-edge")

    edge_id = f"{source_id}_{rel_type}_{target_id}"
    return CytoscapeEdge(
        data=CytoscapeEdgeData(
            id=edge_id,
            source=source_id,
            target=target_id,
            type=rel_type,
            amount=amount_val,
            inferred=inferred,
        ),
        classes=" ".join(css_classes),
    )


def _query_graph_reasoning_flags() -> tuple[bool, bool]:
    """查詢目前資料庫中 PROJECT_BLACKBOX 範圍是否已啟用 SAME_AS 橋接與 HighRiskJurisdiction 子類別推論。"""
    rows = run_read(
        """
        OPTIONAL MATCH (a {caseTag: $caseTag})-[rSame:SAME_AS]->(b {caseTag: $caseTag})
        WITH count(rSame) > 0 AS sameAsResolved
        OPTIONAL MATCH (c {caseTag: $caseTag})-[rRisk:INFERRED_HIGH_RISK]->(d {caseTag: $caseTag})
        RETURN sameAsResolved, count(rRisk) > 0 AS subclassInferred
        """,
        {"caseTag": settings.case_tag},
    )
    if not rows:
        return False, False
    return bool(rows[0]["sameAsResolved"]), bool(rows[0]["subclassInferred"])


@router.get("/graph/scene/{scene_name}", response_model=SceneGraphResponse)
def get_scene_graph(scene_name: SceneType) -> SceneGraphResponse:
    """
    依指定的 VR 調查場景（command | offshore | audit）載入符合 Cytoscape.js 格式的子圖，
    附帶 Graph ML 指標（betweennessScore, communityId, mlRiskScore）與即時推論旗標。
    """
    same_as_resolved, subclass_inferred = _query_graph_reasoning_flags()

    # 1. 依據場景抽取核心節點集合（command / offshore 嚴格隔離為 Chain A 主線案，保留 Chain B / C 至自主掃描揭露）
    if scene_name == "offshore":
        node_rows = run_read(
            """
            MATCH (n)
            WHERE (
                    n.caseTag = $caseTag
                    AND $scene IN coalesce(n.sceneTags, [])
                    AND coalesce(n.chainId, 'CHAIN_A') = 'CHAIN_A'
                  )
               OR (n:Country AND n.code IN ['VGB', 'CYP', 'LVA'])
               OR (n:OntologyClass AND n.caseTag = $caseTag)
            RETURN coalesce(n.id, n.code) AS nodeId,
                   labels(n) AS labels,
                   properties(n) AS props
            ORDER BY nodeId
            """,
            {"caseTag": settings.case_tag, "scene": scene_name},
        )
    elif scene_name == "command" and same_as_resolved:
        # 若 command 場景中已完成實體合併，僅同步納入 Chain A 已橋接之供應商與下游空殼節點
        node_rows = run_read(
            """
            MATCH (n {caseTag: $caseTag})
            WHERE coalesce(n.chainId, 'CHAIN_A') = 'CHAIN_A'
              AND (
                    $scene IN coalesce(n.sceneTags, [])
                    OR (n:VendorEntity AND exists((:VendorEntity {chainId: 'CHAIN_A'})-[:SAME_AS]-(n)))
                    OR (n:ShellCompany AND exists((:VendorEntity {chainId: 'CHAIN_A'})-[:SAME_AS]-(:VendorEntity)-[:ROUTED_TO]->(n)))
                    OR (n:BeneficiaryTrust AND exists((:ShellCompany {chainId: 'CHAIN_A'})-[:ROUTED_TO]->(n)))
                    OR (n:Person AND exists((n)-[:BENEFICIAL_OWNER_OF]->()))
                  )
            RETURN DISTINCT coalesce(n.id, n.code) AS nodeId,
                   labels(n) AS labels,
                   properties(n) AS props
            ORDER BY nodeId
            """,
            {"caseTag": settings.case_tag, "scene": scene_name},
        )
    elif scene_name == "command":
        # command 初始斷鏈視野：僅顯示 Chain A（Meridian Clearing Hub -> OPEX-704）
        node_rows = run_read(
            """
            MATCH (n {caseTag: $caseTag})
            WHERE $scene IN coalesce(n.sceneTags, [])
              AND coalesce(n.chainId, 'CHAIN_A') = 'CHAIN_A'
            RETURN coalesce(n.id, n.code) AS nodeId,
                   labels(n) AS labels,
                   properties(n) AS props
            ORDER BY nodeId
            """,
            {"caseTag": settings.case_tag, "scene": scene_name},
        )
    else:
        node_rows = run_read(
            """
            MATCH (n {caseTag: $caseTag})
            WHERE $scene IN coalesce(n.sceneTags, [])
            RETURN coalesce(n.id, n.code) AS nodeId,
                   labels(n) AS labels,
                   properties(n) AS props
            ORDER BY nodeId
            """,
            {"caseTag": settings.case_tag, "scene": scene_name},
        )

    nodes_by_id: dict[str, CytoscapeNode] = {}
    for row in node_rows:
        cy_node = build_cytoscape_node(row)
        if cy_node.data.id:
            nodes_by_id[cy_node.data.id] = cy_node

    node_ids = list(nodes_by_id.keys())

    # 2. 查詢上述節點集合之間的所有有向關係邊
    edge_rows = run_read(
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
        {"nodeIds": node_ids},
    )

    edges: list[CytoscapeEdge] = [
        build_cytoscape_edge(
            row["sourceId"], row["targetId"], row["relType"], row.get("props")
        )
        for row in edge_rows
    ]

    title, description = SCENE_DESCRIPTIONS[scene_name]
    return SceneGraphResponse(
        nodes=list(nodes_by_id.values()),
        edges=edges,
        sceneMeta=SceneMeta(
            sceneName=scene_name,
            title=title,
            description=description,
            nodeCount=len(nodes_by_id),
            edgeCount=len(edges),
            sameAsResolved=same_as_resolved,
            subclassInferred=subclass_inferred,
        ),
    )


@router.post("/ontology/resolve-sameas", response_model=ResolveSameAsResponse)
def resolve_sameas(
    request: ResolveSameAsRequest | None = None,
) -> ResolveSameAsResponse:
    """
    依據 OWL 2 `owl:hasKey(hasTaxId)` 規則比對共享稅號之雙重供應商帳目，
    動態建立 `[:SAME_AS {rule: "owl:hasKey(hasTaxId)"}]` 紫色橋接邊，
    並回傳新展開的離岸空殼公司與受益信託／主謀子圖。
    """
    req = request or ResolveSameAsRequest()

    # 1. 尋找共享 taxId 的雙重供應商帳目配對（方向：PAID_TO 入口帳目 -> ROUTED_TO 出口帳目）
    if req.chainScope == "CHAIN_A":
        match_cypher = """
        MATCH (v1:VendorEntity {id: 'OPEX-704', caseTag: $caseTag})
        MATCH (v2:VendorEntity {id: 'ADV-912', caseTag: $caseTag})
        WHERE v1.taxId = 'CY-884120' AND v2.taxId = 'CY-884120'
        RETURN v1.id AS srcId, v2.id AS dstId, v1.taxId AS taxId, v1.chainId AS chainId
        """
    else:
        match_cypher = """
        MATCH (:FinancialEntity {caseTag: $caseTag})-[:PAID_TO]->(v1:VendorEntity {caseTag: $caseTag})
        MATCH (v2:VendorEntity {caseTag: $caseTag})-[:ROUTED_TO]->(:ShellCompany {caseTag: $caseTag})
        WHERE v1.taxId IS NOT NULL AND v1.taxId = v2.taxId AND v1.id <> v2.id
        RETURN DISTINCT v1.id AS srcId, v2.id AS dstId, v1.taxId AS taxId, v1.chainId AS chainId
        ORDER BY v1.chainId
        """

    pairs = run_read(match_cypher, {"caseTag": settings.case_tag})

    bridge_edges: list[CytoscapeEdge] = []
    dst_vendor_ids: list[str] = []

    for pair in pairs:
        src_id = str(pair["srcId"])
        dst_id = str(pair["dstId"])
        tax_id = str(pair["taxId"])
        dst_vendor_ids.append(dst_id)

        if req.persist:
            run_write(
                """
                MATCH (v1:VendorEntity {id: $srcId})
                MATCH (v2:VendorEntity {id: $dstId})
                MERGE (v1)-[r:SAME_AS]->(v2)
                SET r.rule = 'owl:hasKey(hasTaxId)',
                    r.inferredBy = 'OWL_SAME_AS',
                    r.matchedKey = $taxId,
                    r.confidence = 1.0
                """,
                {"srcId": src_id, "dstId": dst_id, "taxId": tax_id},
            )

        bridge_edges.append(
            build_cytoscape_edge(
                src_id,
                dst_id,
                "SAME_AS",
                {
                    "rule": "owl:hasKey(hasTaxId)",
                    "inferredBy": "OWL_SAME_AS",
                    "matchedKey": tax_id,
                    "confidence": 1.0,
                },
            )
        )

    # 2. 抽取透過橋接邊新展開的下游子圖（出口帳目、離岸空殼公司、註冊國家、受益信託與主謀）
    unlocked_nodes_map: dict[str, CytoscapeNode] = {}
    unlocked_edges_map: dict[str, CytoscapeEdge] = {}

    if dst_vendor_ids:
        downstream_node_rows = run_read(
            """
            MATCH (v2:VendorEntity)
            WHERE v2.id IN $dstIds
            OPTIONAL MATCH (v2)-[:ROUTED_TO]->(sh:ShellCompany)
            OPTIONAL MATCH (sh)-[:REGISTERED_IN]->(c:Country)
            OPTIONAL MATCH (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)
            OPTIONAL MATCH (uboT:Person)-[:BENEFICIAL_OWNER_OF]->(tr)
            OPTIONAL MATCH (uboS:Person)-[:BENEFICIAL_OWNER_OF]->(sh)
            WITH collect(DISTINCT v2) + collect(DISTINCT sh) + collect(DISTINCT c)
                 + collect(DISTINCT tr) + collect(DISTINCT uboT) + collect(DISTINCT uboS) AS allNodes
            UNWIND allNodes AS n
            WITH DISTINCT n
            WHERE n IS NOT NULL
            RETURN coalesce(n.id, n.code) AS nodeId,
                   labels(n) AS labels,
                   properties(n) AS props
            ORDER BY nodeId
            """,
            {"dstIds": dst_vendor_ids},
        )
        for row in downstream_node_rows:
            cy_node = build_cytoscape_node(row)
            if cy_node.data.id:
                unlocked_nodes_map[cy_node.data.id] = cy_node

        unlocked_id_list = list(unlocked_nodes_map.keys())
        downstream_edge_rows = run_read(
            """
            MATCH (a)-[r:ROUTED_TO|REGISTERED_IN|BENEFICIAL_OWNER_OF]->(b)
            WHERE coalesce(a.id, a.code) IN $nodeIds
              AND coalesce(b.id, b.code) IN $nodeIds
            RETURN DISTINCT coalesce(a.id, a.code) AS sourceId,
                   coalesce(b.id, b.code) AS targetId,
                   type(r) AS relType,
                   properties(r) AS props
            ORDER BY sourceId, relType, targetId
            """,
            {"nodeIds": unlocked_id_list},
        )
        for row in downstream_edge_rows:
            cy_edge = build_cytoscape_edge(
                row["sourceId"], row["targetId"], row["relType"], row.get("props")
            )
            unlocked_edges_map[cy_edge.data.id] = cy_edge

    shell_names = [
        n.data.label
        for n in unlocked_nodes_map.values()
        if n.data.category == "ShellCompany"
    ]
    tax_ids_str = ", ".join(sorted({str(p["taxId"]) for p in pairs}))
    summary = (
        f"Executed OWL 2 owl:hasKey(hasTaxId) entity resolution across scope {req.chainScope}. "
        f"Created {len(bridge_edges)} SAME_AS bridge(s) on shared tax ID(s) [{tax_ids_str}], "
        f"unlocking {len(shell_names)} offshore shell company node(s): {', '.join(shell_names)}."
    )

    return ResolveSameAsResponse(
        resolvedCount=len(bridge_edges),
        bridgeEdges=bridge_edges,
        unlockedNodes=list(unlocked_nodes_map.values()),
        unlockedEdges=list(unlocked_edges_map.values()),
        reasoningSummary=summary,
    )


@router.post("/ontology/infer-subclass", response_model=InferSubclassResponse)
def infer_subclass(
    request: InferSubclassRequest | None = None,
) -> InferSubclassResponse:
    """
    沿著 `Country -[:INSTANCE_OF]-> OffshoreSecrecyHaven -[:SUBCLASS_OF]-> HighRiskJurisdiction`
    向上執行本體階層推論，標記所有高風險離岸空殼公司，並串接至 `Volkova Private Trust`
    與內部共犯 `ADM_VCHEN` 的合規豁免紀錄。
    """
    req = request or InferSubclassRequest()

    # 1. 執行子類別向上推論，於 Neo4j 建立 [:INFERRED_HIGH_RISK] 與標記 isInferredHighRisk = true
    rows = run_write(
        """
        MATCH (sh:ShellCompany {caseTag: $caseTag})-[:REGISTERED_IN]->(c:Country)
              -[:INSTANCE_OF]->(mid:OntologyClass)-[:SUBCLASS_OF*1..]->(root:OntologyClass {name: $targetClass})
        SET sh.isInferredHighRisk = true
        MERGE (sh)-[rInf:INFERRED_HIGH_RISK]->(root)
        SET rInf.inferredBy = 'RDFS_SUBCLASS_OF',
            rInf.viaClass = mid.name,
            rInf.countryCode = c.code
        WITH sh, c, mid, root
        OPTIONAL MATCH (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)
        FOREACH (_ IN CASE WHEN tr IS NOT NULL THEN [1] ELSE [] END |
            SET tr.isInferredHighRisk = true
        )
        RETURN sh.id AS shellCompanyId,
               sh.name AS shellCompanyName,
               c.code AS countryCode,
               mid.name AS inferredViaClass,
               root.id AS rootClassId,
               tr.id AS trustId,
               coalesce(sh.routedAmount, 0.0) AS routedAmount
        ORDER BY sh.id
        """,
        {"caseTag": settings.case_tag, "targetClass": req.targetClass},
    )

    risk_paths: list[InferredRiskPath] = []
    matched_jurisdictions_set: set[str] = set()
    affected_node_ids: list[str] = []
    affected_edge_ids: list[str] = []

    for row in rows:
        sh_id = str(row["shellCompanyId"])
        c_code = str(row["countryCode"])
        root_id = str(row["rootClassId"])
        trust_id = row.get("trustId")

        matched_jurisdictions_set.add(c_code)
        if sh_id not in affected_node_ids:
            affected_node_ids.append(sh_id)
        if trust_id and str(trust_id) not in affected_node_ids:
            affected_node_ids.append(str(trust_id))

        affected_edge_ids.append(f"{sh_id}_INFERRED_HIGH_RISK_{root_id}")
        affected_edge_ids.append(f"{sh_id}_REGISTERED_IN_{c_code}")
        if trust_id:
            affected_edge_ids.append(f"{sh_id}_ROUTED_TO_{trust_id}")

        risk_paths.append(
            InferredRiskPath(
                shellCompanyId=sh_id,
                shellCompanyName=str(row["shellCompanyName"]),
                countryCode=c_code,
                inferredViaClass=str(row["inferredViaClass"]),
                trustId=str(trust_id) if trust_id else None,
                routedAmount=float(row["routedAmount"]),
            )
        )

    # 2. 串接 Volkova Private Trust、主謀 Elena Volkova 與內鬼 ADM_VCHEN 豁免紀錄
    context_nodes_rows = run_read(
        """
        MATCH (n)
        WHERE (n:BeneficiaryTrust AND n.id = 'TRUST_VOLKOVA')
           OR (n:Person AND n.id = 'PER_VOLKOVA')
           OR (n:InternalAccount AND n.id = 'ADM_VCHEN')
           OR (n:OntologyClass AND n.caseTag = $caseTag)
           OR (n:Country AND n.code IN ['VGB', 'CYP', 'LVA'])
           OR (n:ShellCompany AND n.isInferredHighRisk = true)
        RETURN DISTINCT coalesce(n.id, n.code) AS nodeId,
               labels(n) AS labels,
               properties(n) AS props
        ORDER BY nodeId
        """,
        {"caseTag": settings.case_tag},
    )
    unlocked_nodes = [build_cytoscape_node(r) for r in context_nodes_rows]

    # 將 TRUST_VOLKOVA、PER_VOLKOVA 與 ADM_VCHEN 納入 affectedNodeIds 供前端連動高亮
    for special_id in ("TRUST_VOLKOVA", "PER_VOLKOVA", "ADM_VCHEN"):
        if any(n.data.id == special_id for n in unlocked_nodes):
            if special_id not in affected_node_ids:
                affected_node_ids.append(special_id)

    # 查詢相關推論邊與內鬼豁免邊
    context_edge_rows = run_read(
        """
        MATCH (a)-[r:INFERRED_HIGH_RISK|INSTANCE_OF|SUBCLASS_OF|EXEMPTED_RULE|ROUTED_TO|BENEFICIAL_OWNER_OF]->(b)
        WHERE (a.caseTag = $caseTag OR b.caseTag = $caseTag)
          AND (
              type(r) IN ['INFERRED_HIGH_RISK', 'INSTANCE_OF', 'SUBCLASS_OF', 'EXEMPTED_RULE']
              OR (type(r) = 'ROUTED_TO' AND b:BeneficiaryTrust)
              OR (type(r) = 'BENEFICIAL_OWNER_OF' AND b:BeneficiaryTrust)
          )
        RETURN DISTINCT coalesce(a.id, a.code) AS sourceId,
               coalesce(b.id, b.code) AS targetId,
               type(r) AS relType,
               properties(r) AS props
        ORDER BY sourceId, relType, targetId
        """,
        {"caseTag": settings.case_tag},
    )
    unlocked_edges = [
        build_cytoscape_edge(r["sourceId"], r["targetId"], r["relType"], r.get("props"))
        for r in context_edge_rows
    ]
    for e in unlocked_edges:
        if e.data.type == "EXEMPTED_RULE" and e.data.id not in affected_edge_ids:
            affected_edge_ids.append(e.data.id)

    matched_jurisdictions = sorted(matched_jurisdictions_set)
    summary = (
        f"Executed rdfs:subClassOf subsumption inference targeting '{req.targetClass}'. "
        f"Resolved jurisdictions {matched_jurisdictions} via OffshoreSecrecyHaven -> {req.targetClass}, "
        f"flagging {len(risk_paths)} offshore shell companies as high-risk and linking the funds to "
        f"Volkova Private Trust (TRUST_VOLKOVA) and insider compliance override account Victor Chen (ADM_VCHEN, RULE-AML-404)."
    )

    return InferSubclassResponse(
        targetClass=req.targetClass,
        matchedJurisdictions=matched_jurisdictions,
        affectedNodeIds=affected_node_ids,
        affectedEdgeIds=affected_edge_ids,
        riskPaths=risk_paths,
        unlockedNodes=unlocked_nodes,
        unlockedEdges=unlocked_edges,
        reasoningSummary=summary,
    )


@router.post("/demo/reset", response_model=DemoResetResponse)
def reset_demo_state() -> DemoResetResponse:
    """
    讀取並執行 `data/cypher/02_reset_demo_state.cypher`，
    一鍵清除所有動態推論邊與屬性，還原回第一幕開場斷鏈狀態。
    """
    executed = execute_cypher_file(settings.reset_cypher_path)
    verify_rows = run_read(
        """
        OPTIONAL MATCH (a {caseTag: $caseTag})-[rSame:SAME_AS]->(b {caseTag: $caseTag})
        WITH count(rSame) AS sameAsCount
        OPTIONAL MATCH (c {caseTag: $caseTag})-[rRisk:INFERRED_HIGH_RISK]->(d {caseTag: $caseTag})
        RETURN sameAsCount, count(rRisk) AS inferredRiskCount
        """,
        {"caseTag": settings.case_tag},
    )
    same_as_remaining = int(verify_rows[0]["sameAsCount"]) if verify_rows else 0
    inferred_remaining = int(verify_rows[0]["inferredRiskCount"]) if verify_rows else 0

    return DemoResetResponse(
        status="reset",
        statementsExecuted=executed,
        sameAsRemaining=same_as_remaining,
        inferredRiskRemaining=inferred_remaining,
        message=(
            "Demo state successfully restored to Act 1 initial broken-chain topology "
            "(0 SAME_AS bridges, 0 INFERRED_HIGH_RISK edges)."
        ),
    )
