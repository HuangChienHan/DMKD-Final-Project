"""
PROJECT BLACKBOX (ARGUS Investigation OS) — Pydantic API 資料契約模型

百分之百對齊 docs/DATA_CONTRACT.md (v1.0.0) 定義之 JSON Schema 與 Cytoscape.js 格式。
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

# 場景列舉型別
SceneType = Literal["command", "offshore", "audit"]


# ------------------------------------------------------------------------------
# 3.0 共用基礎元件：Cytoscape 元素結構
# ------------------------------------------------------------------------------
class CytoscapeNodeData(BaseModel):
    """Cytoscape.js 節點核心資料結構。"""

    id: str = Field(..., description="Unique node ID matching Neo4j id property")
    label: str = Field(..., description="Display name in English")
    category: str = Field(
        ..., description="Primary Neo4j node label, e.g., VendorEntity, ShellCompany"
    )
    taxId: Optional[str] = None
    jurisdictionCode: Optional[str] = None
    amount: Optional[float] = None
    betweennessScore: Optional[float] = Field(
        default=0.0, description="Graph ML betweenness centrality score"
    )
    communityId: Optional[int] = Field(
        default=-1, description="Louvain community cluster ID"
    )
    mlRiskScore: Optional[float] = Field(
        default=0.0, description="Normalized Graph ML risk overlay score (0.0 ~ 1.0)"
    )
    isInferredHighRisk: bool = Field(
        default=False, description="Flagged true after rdfs:subClassOf reasoning"
    )
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional domain attributes (ledgerCode, voucherCode, accountId, etc.)",
    )


class CytoscapeNode(BaseModel):
    """Cytoscape.js 節點包裝物件。"""

    data: CytoscapeNodeData
    classes: Optional[str] = Field(
        default="", description="Space-separated visual style classes, e.g., 'shell high-risk'"
    )


class CytoscapeEdgeData(BaseModel):
    """Cytoscape.js 邊核心資料結構。"""

    id: str = Field(..., description="Unique edge ID, e.g., 'OPEX-704_SAME_AS_ADV-912'")
    source: str = Field(..., description="Source node ID")
    target: str = Field(..., description="Target node ID")
    type: str = Field(..., description="Relationship type, e.g., PAID_TO, ROUTED_TO, SAME_AS")
    amount: Optional[float] = None
    inferred: bool = Field(
        default=False, description="True if dynamically created by OWL reasoning"
    )


class CytoscapeEdge(BaseModel):
    """Cytoscape.js 邊包裝物件。"""

    data: CytoscapeEdgeData
    classes: Optional[str] = Field(
        default="", description="Visual classes, e.g., 'purple-bridge' for SAME_AS"
    )


# ------------------------------------------------------------------------------
# 3.1 取得指定場景子圖：GET /api/graph/scene/{scene_name}
# ------------------------------------------------------------------------------
class SceneMeta(BaseModel):
    """場景子圖元資料。"""

    sceneName: SceneType
    title: str
    description: str
    nodeCount: int
    edgeCount: int
    sameAsResolved: bool = Field(
        ..., description="Whether owl:sameAs bridge is currently active in DB"
    )
    subclassInferred: bool = Field(
        ..., description="Whether HighRiskJurisdiction inference is active"
    )


class SceneGraphResponse(BaseModel):
    """場景子圖回應模型。"""

    nodes: list[CytoscapeNode]
    edges: list[CytoscapeEdge]
    sceneMeta: SceneMeta


# ------------------------------------------------------------------------------
# 3.2 觸發 owl:sameAs 實體解析合併：POST /api/ontology/resolve-sameas
# ------------------------------------------------------------------------------
class ResolveSameAsRequest(BaseModel):
    """實體解析合併請求模型。"""

    chainScope: Literal["CHAIN_A", "ALL"] = Field(
        default="CHAIN_A",
        description="Scope of entity resolution; CHAIN_A resolves OPEX-704 <-> ADV-912",
    )
    persist: bool = Field(
        default=True, description="Whether to persist SAME_AS edges into Neo4j"
    )


class ResolveSameAsResponse(BaseModel):
    """實體解析合併回應模型。"""

    resolvedCount: int
    bridgeEdges: list[CytoscapeEdge] = Field(
        ..., description="Newly created SAME_AS edges with class 'purple-bridge'"
    )
    unlockedNodes: list[CytoscapeNode] = Field(
        ..., description="Downstream ShellCompany, BeneficiaryTrust, and UBO nodes revealed"
    )
    unlockedEdges: list[CytoscapeEdge] = Field(
        ..., description="Downstream ROUTED_TO and BENEFICIAL_OWNER_OF edges revealed"
    )
    reasoningSummary: str = Field(
        ..., description="English explanation of the owl:sameAs unification rule"
    )


# ------------------------------------------------------------------------------
# 3.3 觸發 HighRiskJurisdiction 子類別推論：POST /api/ontology/infer-subclass
# ------------------------------------------------------------------------------
class InferSubclassRequest(BaseModel):
    """本體子類別向上推論請求模型。"""

    targetClass: str = Field(
        default="HighRiskJurisdiction",
        description="Root ontology class to run downward subsumption inference from",
    )


class InferredRiskPath(BaseModel):
    """單條高風險離岸管轄區推論路徑。"""

    shellCompanyId: str
    shellCompanyName: str
    countryCode: str
    inferredViaClass: str = Field(
        ..., description="Intermediate class, e.g., OffshoreSecrecyHaven"
    )
    trustId: Optional[str] = None
    routedAmount: float


class InferSubclassResponse(BaseModel):
    """本體子類別推論回應模型。"""

    targetClass: str
    matchedJurisdictions: list[str] = Field(
        ..., description="ISO codes inferred, e.g., ['VGB', 'CYP', 'LVA']"
    )
    affectedNodeIds: list[str] = Field(
        ...,
        description="IDs of ShellCompany, BeneficiaryTrust, and linked insider nodes flagged high-risk",
    )
    affectedEdgeIds: list[str] = Field(
        ..., description="IDs of edges along the high-risk laundering paths"
    )
    riskPaths: list[InferredRiskPath]
    unlockedNodes: list[CytoscapeNode] = Field(
        default_factory=list,
        description="Contextual nodes including Volkova Private Trust and insider ADM_VCHEN",
    )
    unlockedEdges: list[CytoscapeEdge] = Field(
        default_factory=list,
        description="Contextual edges including INFERRED_HIGH_RISK and EXEMPTED_RULE",
    )
    reasoningSummary: str


# ------------------------------------------------------------------------------
# 3.4 觸發自主代理全圖掃描：POST /api/agent/autonomous-scan
# ------------------------------------------------------------------------------
class AutonomousScanRequest(BaseModel):
    """自主代理全圖掃描請求模型。"""

    includeChainA: bool = Field(
        default=True, description="Include Chain A as Wave 1 baseline verification"
    )


class ScanWave(BaseModel):
    """單一波段自主掃描結果。"""

    waveIndex: int = Field(
        ..., description="1-based wave sequence number (1=Chain A, 2=Chain B, 3=Chain C)"
    )
    chainId: Literal["CHAIN_A", "CHAIN_B", "CHAIN_C"]
    sourceFundName: str
    matchedTaxId: str
    mergedVendorIds: list[str] = Field(
        ..., description="Pair of VendorEntity IDs linked via SAME_AS"
    )
    bridgeEdge: CytoscapeEdge
    discoveredNodes: list[CytoscapeNode]
    discoveredEdges: list[CytoscapeEdge]
    mastermindNodeId: str
    mastermindName: str
    launderedAmountUsd: float


class AutonomousScanResponse(BaseModel):
    """自主代理全圖掃描總結回應模型。"""

    totalChainsDetected: int = Field(..., description="Expected 3 (Chain A, B, C)")
    totalLaunderedUsd: float = Field(
        ..., description="Expected 106900000.0 ($106.9M USD across all 3 chains)"
    )
    mastermindNodeIds: list[str] = Field(
        ...,
        description="Final 3 UBO Person node IDs: ['PER_VOLKOVA', 'PER_VANCE', 'PER_LINDQVIST']",
    )
    waves: list[ScanWave]
    agentNarrative: str = Field(
        ..., description="English executive conviction report generated by Gemini"
    )
    citedNodeIds: list[str] = Field(
        default_factory=list,
        description="All evidence node IDs cited in the final conviction report",
    )
    citedRegulationIds: list[str] = Field(
        default_factory=list,
        description="FATF regulation chunk IDs cited in the final conviction report",
    )


# ------------------------------------------------------------------------------
# 3.5 GraphRAG 調查對話端點：POST /api/agent/chat
# ------------------------------------------------------------------------------
class RetrievedRegulationItem(BaseModel):
    """檢索到的 FATF 法規切片摘要。"""

    id: str
    code: str
    title: str
    score: float
    excerpt: str = ""


class AgentChatRequest(BaseModel):
    """調查對話請求模型。"""

    query: str = Field(..., min_length=1, description="Investigator question in English")
    scene: SceneType = Field(
        default="command", description="Current active investigation scene"
    )
    mode: Literal["graphrag", "traditional_rag"] = Field(
        default="graphrag",
        description="Retrieval mode; defaults to GraphRAG, supports traditional_rag for A/B comparison",
    )


class AgentChatResponse(BaseModel):
    """調查對話回應模型。"""

    answer: str = Field(
        ..., description="Professional English investigative response synthesized by Gemini"
    )
    citedNodeIds: list[str] = Field(
        default_factory=list,
        description="Graph node IDs cited as evidence (highlighted on Cytoscape canvas)",
    )
    citedRegulationIds: list[str] = Field(
        default_factory=list,
        description="RegulationChunk IDs retrieved from fatf_regulation_index",
    )
    retrievedRegulations: list[RetrievedRegulationItem] = Field(
        default_factory=list,
        description="Detailed FATF regulation chunks retrieved from Neo4j vector index",
    )
    status: Literal["PATH_TERMINATED", "RESOLVED"] = Field(
        ...,
        description="PATH_TERMINATED when ledger split blocks UBO tracing; RESOLVED when verified",
    )
    cypherExecuted: Optional[str] = Field(
        default=None, description="Diagnostic Cypher or traversal trace for UI inspection"
    )


# ------------------------------------------------------------------------------
# 3.6 圖機器學習指標摘要：GET /api/ml/metrics
# ------------------------------------------------------------------------------
class CentralityRankItem(BaseModel):
    """中介中心性排行項目。"""

    rank: int
    nodeId: str
    name: str
    category: str
    betweennessScore: float
    communityId: int


class CommunitySummaryItem(BaseModel):
    """Louvain 社群統計摘要項目。"""

    communityId: int
    memberCount: int
    dominantCategory: str
    keyEntities: list[str] = Field(..., description="Top entity names in this community")
    suspicionLevel: Literal["CRITICAL", "HIGH", "LOW"]


class CaseRiskRankItem(BaseModel):
    """PROJECT_BLACKBOX 案件節點 ML 風險排行項目。"""

    rank: int
    nodeId: str
    name: str
    category: str
    mlRiskScore: float
    betweennessScore: float
    communityId: int


class GraphMLMetricsResponse(BaseModel):
    """圖機器學習指標摘要回應模型。"""

    topCentralityEntities: list[CentralityRankItem] = Field(
        ..., description="Top-10 entities ranked by normalized Betweenness Centrality"
    )
    communities: list[CommunitySummaryItem] = Field(
        ..., description="Summary of Louvain modularity communities"
    )
    modularityScore: Optional[float] = Field(
        default=None, description="Overall Louvain modularity Q score"
    )
    caseRiskRanking: list[CaseRiskRankItem] = Field(
        default_factory=list,
        description="PROJECT_BLACKBOX case nodes ranked by mlRiskScore",
    )


# ------------------------------------------------------------------------------
# Demo 重置端點回應：POST /api/demo/reset
# ------------------------------------------------------------------------------
class DemoResetResponse(BaseModel):
    """Demo 狀態重置回應模型。"""

    status: Literal["reset"]
    statementsExecuted: int
    sameAsRemaining: int
    inferredRiskRemaining: int
    message: str


# ------------------------------------------------------------------------------
# 互動 Cypher 鑑識終端機端點：POST /api/cypher/execute
# ------------------------------------------------------------------------------
class CypherExecuteRequest(BaseModel):
    """互動 Cypher 鑑識終端機執行請求模型。"""

    cypher: str = Field(
        ...,
        min_length=1,
        description="Cypher query statement to execute in the forensic console",
    )
    mode: Literal["merge", "replace"] = Field(
        default="merge",
        description="Canvas update mode: incremental merge or full replacement",
    )


class CypherExecuteResponse(BaseModel):
    """互動 Cypher 鑑識終端機執行回應模型。"""

    status: Literal["EXECUTED", "PATH_TERMINATED"] = Field(
        ...,
        description="EXECUTED when records are returned; PATH_TERMINATED when 0 records returned",
    )
    executionTimeMs: float = Field(
        ..., description="Query execution duration in milliseconds"
    )
    recordCount: int = Field(..., description="Total number of Neo4j records returned")
    nodes: list[CytoscapeNode] = Field(
        default_factory=list,
        description="Cytoscape-compatible nodes extracted recursively from result records",
    )
    edges: list[CytoscapeEdge] = Field(
        default_factory=list,
        description="Cytoscape-compatible edges extracted recursively from result records",
    )
    logs: list[str] = Field(
        default_factory=list,
        description="Concise English telemetry log entries for the forensic terminal",
    )
