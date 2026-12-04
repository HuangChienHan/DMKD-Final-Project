/**
 * PROJECT BLACKBOX (ARGUS Investigation OS) — API 客戶端服務層
 *
 * 所有型別定義與端點路徑皆百分之百對齊後端 backend/app/schemas.py、
 * backend/app/routers/graph.py、agent.py 與 ml.py。
 */

export type SceneType = 'command' | 'offshore' | 'audit';
export type RetrievalMode = 'graphrag' | 'traditional_rag';

/* ============================================================================
 * 1. Cytoscape 基礎節點與邊資料結構
 * ========================================================================== */

export interface CytoscapeNodeData {
  id: string;
  label: string;
  category: string;
  taxId?: string | null;
  jurisdictionCode?: string | null;
  amount?: number | null;
  betweennessScore?: number | null;
  communityId?: number | null;
  mlRiskScore?: number | null;
  isInferredHighRisk: boolean;
  extra: Record<string, unknown>;
}

export interface CytoscapeNode {
  data: CytoscapeNodeData;
  classes?: string | null;
}

export interface CytoscapeEdgeData {
  id: string;
  source: string;
  target: string;
  type: string;
  amount?: number | null;
  inferred: boolean;
}

export interface CytoscapeEdge {
  data: CytoscapeEdgeData;
  classes?: string | null;
}

/* ============================================================================
 * 2. 場景子圖與本體推論 API 型別
 * ========================================================================== */

export interface SceneMeta {
  sceneName: SceneType;
  title: string;
  description: string;
  nodeCount: number;
  edgeCount: number;
  sameAsResolved: boolean;
  subclassInferred: boolean;
}

export interface SceneGraphResponse {
  nodes: CytoscapeNode[];
  edges: CytoscapeEdge[];
  sceneMeta: SceneMeta;
}

export interface ResolveSameAsRequest {
  chainScope?: 'CHAIN_A' | 'ALL';
  persist?: boolean;
}

export interface ResolveSameAsResponse {
  resolvedCount: number;
  bridgeEdges: CytoscapeEdge[];
  unlockedNodes: CytoscapeNode[];
  unlockedEdges: CytoscapeEdge[];
  reasoningSummary: string;
}

export interface InferSubclassRequest {
  targetClass?: string;
}

export interface InferredRiskPath {
  shellCompanyId: string;
  shellCompanyName: string;
  countryCode: string;
  inferredViaClass: string;
  trustId?: string | null;
  routedAmount: number;
}

export interface InferSubclassResponse {
  targetClass: string;
  matchedJurisdictions: string[];
  affectedNodeIds: string[];
  affectedEdgeIds: string[];
  riskPaths: InferredRiskPath[];
  unlockedNodes: CytoscapeNode[];
  unlockedEdges: CytoscapeEdge[];
  reasoningSummary: string;
}

/* ============================================================================
 * 3. 自主探勘代理與 GraphRAG 對話 API 型別
 * ========================================================================== */

export interface AutonomousScanRequest {
  includeChainA?: boolean;
}

export interface ScanWave {
  waveIndex: number;
  chainId: 'CHAIN_A' | 'CHAIN_B' | 'CHAIN_C';
  sourceFundName: string;
  matchedTaxId: string;
  mergedVendorIds: string[];
  bridgeEdge: CytoscapeEdge;
  discoveredNodes: CytoscapeNode[];
  discoveredEdges: CytoscapeEdge[];
  mastermindNodeId: string;
  mastermindName: string;
  launderedAmountUsd: number;
}

export interface AutonomousScanResponse {
  totalChainsDetected: number;
  totalLaunderedUsd: number;
  mastermindNodeIds: string[];
  waves: ScanWave[];
  agentNarrative: string;
  citedNodeIds: string[];
  citedRegulationIds: string[];
}

export interface RetrievedRegulationItem {
  id: string;
  code: string;
  title: string;
  score: number;
  excerpt: string;
}

export interface AgentChatRequest {
  query: string;
  scene: SceneType;
  mode?: RetrievalMode;
}

export interface AgentChatResponse {
  answer: string;
  citedNodeIds: string[];
  citedRegulationIds: string[];
  retrievedRegulations: RetrievedRegulationItem[];
  status: 'PATH_TERMINATED' | 'RESOLVED';
  cypherExecuted?: string | null;
}

/* ============================================================================
 * 4. 圖機器學習指標與 Demo 重置 API 型別
 * ========================================================================== */

export interface CentralityRankItem {
  rank: number;
  nodeId: string;
  name: string;
  category: string;
  betweennessScore: number;
  communityId: number;
}

export interface CommunitySummaryItem {
  communityId: number;
  memberCount: number;
  dominantCategory: string;
  keyEntities: string[];
  suspicionLevel: 'CRITICAL' | 'HIGH' | 'LOW';
}

export interface CaseRiskRankItem {
  rank: number;
  nodeId: string;
  name: string;
  category: string;
  mlRiskScore: number;
  betweennessScore: number;
  communityId: number;
}

export interface GraphMLMetricsResponse {
  topCentralityEntities: CentralityRankItem[];
  communities: CommunitySummaryItem[];
  modularityScore?: number | null;
  caseRiskRanking: CaseRiskRankItem[];
}

export interface DemoResetResponse {
  status: 'reset';
  statementsExecuted: number;
  sameAsRemaining: number;
  inferredRiskRemaining: number;
  message: string;
}

export type CypherCanvasMode = 'merge' | 'replace';

export interface CypherExecuteRequest {
  cypher: string;
  mode?: CypherCanvasMode;
}

export interface CypherExecuteResponse {
  status: 'EXECUTED' | 'PATH_TERMINATED';
  executionTimeMs: number;
  recordCount: number;
  nodes: CytoscapeNode[];
  edges: CytoscapeEdge[];
  logs: string[];
}

/* ============================================================================
 * 5. 統一 HTTP 請求封裝函式
 * ========================================================================== */

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const errorBody = (await response.json()) as { detail?: string };
      if (errorBody?.detail) {
        detail = errorBody.detail;
      }
    } catch {
      // 若非 JSON 錯誤格式則沿用 statusText
    }
    throw new Error(`API Error (${response.status}): ${detail}`);
  }

  return (await response.json()) as T;
}

/**
 * 取得指定調查場景（command | offshore | audit）之 Cytoscape 子圖與狀態元資料
 */
export function getSceneGraph(scene: SceneType): Promise<SceneGraphResponse> {
  return requestJson<SceneGraphResponse>(`/api/graph/scene/${scene}`, {
    method: 'GET',
  });
}

/**
 * 觸發 OWL 2 owl:hasKey(hasTaxId) 實體解析合併，動態建立紫色 SAME_AS 橋接邊
 */
export function resolveSameAs(
  payload: ResolveSameAsRequest = { chainScope: 'CHAIN_A', persist: true },
): Promise<ResolveSameAsResponse> {
  return requestJson<ResolveSameAsResponse>('/api/ontology/resolve-sameas', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

/**
 * 觸發 rdfs:subClassOf 本體階層推論，標記高風險離岸管轄區與空殼路徑
 */
export function inferSubclass(
  payload: InferSubclassRequest = { targetClass: 'HighRiskJurisdiction' },
): Promise<InferSubclassResponse> {
  return requestJson<InferSubclassResponse>('/api/ontology/infer-subclass', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

/**
 * 啟動自主探勘代理全庫掃描，依序揭露 Chain A / B / C 與三位幕後主謀
 */
export function runAutonomousScan(
  payload: AutonomousScanRequest = { includeChainA: true },
): Promise<AutonomousScanResponse> {
  return requestJson<AutonomousScanResponse>('/api/agent/autonomous-scan', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

/**
 * 傳送調查員自然語言提問至 GraphRAG / Traditional RAG 對話端點
 */
export function sendAgentChat(
  query: string,
  scene: SceneType,
  mode: RetrievalMode = 'graphrag',
): Promise<AgentChatResponse> {
  const body: AgentChatRequest = { query, scene, mode };
  return requestJson<AgentChatResponse>('/api/agent/chat', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}

/**
 * 取得全圖 NetworkX Betweenness Centrality Top-10 與 Louvain 社群指標
 */
export function getMlMetrics(): Promise<GraphMLMetricsResponse> {
  return requestJson<GraphMLMetricsResponse>('/api/ml/metrics', {
    method: 'GET',
  });
}

/**
 * 重置 Neo4j Demo 狀態，清除所有動態推論邊並還原至第一幕開場斷鏈狀態
 */
export function resetDemoState(): Promise<DemoResetResponse> {
  return requestJson<DemoResetResponse>('/api/demo/reset', {
    method: 'POST',
  });
}

/**
 * 透過鑑識終端機安全執行 Cypher 語法並回傳 Cytoscape 節點／邊線與遙測日誌
 */
export function executeCypher(
  cypher: string,
  mode: CypherCanvasMode = 'merge',
): Promise<CypherExecuteResponse> {
  const body: CypherExecuteRequest = { cypher, mode };
  return requestJson<CypherExecuteResponse>('/api/cypher/execute', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}
