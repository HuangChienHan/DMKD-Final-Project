import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertCircle,
  BarChart3,
  CheckCircle2,
  Cpu,
  Loader2,
  Network,
  X,
} from 'lucide-react';
import {
  getMlMetrics,
  getSceneGraph,
  inferSubclass,
  resetDemoState,
  resolveSameAs,
  runAutonomousScan,
  sendAgentChat,
  type CypherCanvasMode,
  type CypherExecuteResponse,
  type CytoscapeEdge,
  type CytoscapeNode,
  type GraphMLMetricsResponse,
  type RetrievalMode,
  type ScanWave,
  type SceneMeta,
  type SceneType,
} from '../services/api';
import {
  GraphCanvas,
  type CypherFocusBatch,
  type FocusRequest,
} from '../components/GraphCanvas';
import { AgentChatPanel, type ChatMessage } from '../components/AgentChatPanel';
import { OntologyControlBar } from '../components/OntologyControlBar';
import { CypherTerminal } from '../components/CypherTerminal';

const VALID_SCENES: SceneType[] = ['command', 'offshore', 'audit'];

/**
 * 解析瀏覽器 URL 查詢參數 `?scene=...`，若根路徑 `/` 或無效參數則預設導向 `command`
 */
function parseSceneFromUrl(): SceneType {
  const params = new URLSearchParams(window.location.search);
  const raw = params.get('scene');
  if (raw && VALID_SCENES.includes(raw as SceneType)) {
    return raw as SceneType;
  }
  return 'command';
}

/**
 * 同步瀏覽器網址為 `/investigation?scene=<scene>`
 */
function syncUrlToScene(scene: SceneType, replace = false): void {
  const targetUrl = `/investigation?scene=${scene}`;
  const current = `${window.location.pathname}${window.location.search}`;
  if (current === targetUrl) return;
  if (replace) {
    window.history.replaceState({ scene }, '', targetUrl);
  } else {
    window.history.pushState({ scene }, '', targetUrl);
  }
}

function nowTimeLabel(): string {
  return new Date().toLocaleTimeString('en-US', {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

function mergeNodes(existing: CytoscapeNode[], incoming: CytoscapeNode[]): CytoscapeNode[] {
  const map = new Map<string, CytoscapeNode>();
  existing.forEach((n) => map.set(n.data.id, n));
  incoming.forEach((n) => map.set(n.data.id, n));
  return Array.from(map.values());
}

function mergeEdges(existing: CytoscapeEdge[], incoming: CytoscapeEdge[]): CytoscapeEdge[] {
  const map = new Map<string, CytoscapeEdge>();
  existing.forEach((e) => map.set(e.data.id, e));
  incoming.forEach((e) => map.set(e.data.id, e));
  return Array.from(map.values());
}

export const InvestigationOS: React.FC = () => {
  const [scene, setScene] = useState<SceneType>(() => parseSceneFromUrl());
  const [nodes, setNodes] = useState<CytoscapeNode[]>([]);
  const [edges, setEdges] = useState<CytoscapeEdge[]>([]);
  const [sceneMeta, setSceneMeta] = useState<SceneMeta | null>(null);
  const [graphLoading, setGraphLoading] = useState<boolean>(true);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  // ML 疊層與指標抽屜狀態
  const [mlOverlayEnabled, setMlOverlayEnabled] = useState<boolean>(false);
  const [mlDrawerOpen, setMlDrawerOpen] = useState<boolean>(false);
  const [mlMetrics, setMlMetrics] = useState<GraphMLMetricsResponse | null>(null);
  const [mlLoading, setMlLoading] = useState<boolean>(false);

  // 推論高亮與外部聚焦狀態
  const [highlightedNodeIds, setHighlightedNodeIds] = useState<string[]>([]);
  const [highlightedEdgeIds, setHighlightedEdgeIds] = useState<string[]>([]);
  const [focusRequest, setFocusRequest] = useState<FocusRequest | null>(null);

  // 自主掃描波段動畫狀態
  const [scanWaves, setScanWaves] = useState<ScanWave[] | null>(null);
  const [scanRunId, setScanRunId] = useState<number>(0);

  // 右側 Agent 對話狀態
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [chatLoading, setChatLoading] = useState<boolean>(false);
  const [retrievalMode, setRetrievalMode] = useState<RetrievalMode>('graphrag');

  // 控制列按鈕執行狀態
  const [actionBusy, setActionBusy] = useState<boolean>(false);
  const [resetBusy, setResetBusy] = useState<boolean>(false);

  // 互動 Cypher 鑑識終端機抽屜與畫布連動狀態
  const [terminalOpen, setTerminalOpen] = useState<boolean>(false);
  const [cypherFocusBatch, setCypherFocusBatch] = useState<CypherFocusBatch | null>(null);
  const [pathTerminatedNonce, setPathTerminatedNonce] = useState<number>(0);

  const showToast = useCallback((msg: string) => {
    setToastMessage(msg);
    window.setTimeout(() => {
      setToastMessage((prev) => (prev === msg ? null : prev));
    }, 4200);
  }, []);

  // 初次載入時將根路徑 `/` 正規化為 `/investigation?scene=command`，並監聽瀏覽器上一頁／下一頁
  useEffect(() => {
    syncUrlToScene(scene, true);
    const onPopState = () => {
      setScene(parseSceneFromUrl());
    };
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 載入指定場景子圖
  const loadScene = useCallback(async (targetScene: SceneType) => {
    setGraphLoading(true);
    setErrorBanner(null);
    setHighlightedNodeIds([]);
    setHighlightedEdgeIds([]);
    setScanWaves(null);
    try {
      const data = await getSceneGraph(targetScene);
      setNodes(data.nodes);
      setEdges(data.edges);
      setSceneMeta(data.sceneMeta);
    } catch (err) {
      setErrorBanner(
        err instanceof Error
          ? err.message
          : 'Failed to load scene graph from backend.',
      );
    } finally {
      setGraphLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadScene(scene);
  }, [scene, loadScene]);

  const handleSceneChange = (nextScene: SceneType) => {
    if (nextScene === scene) return;
    syncUrlToScene(nextScene, false);
    setScene(nextScene);
  };

  // 展開 ML Metrics Drawer 時向後端讀取 /api/ml/metrics
  const handleToggleMlDrawer = async () => {
    const nextOpen = !mlDrawerOpen;
    setMlDrawerOpen(nextOpen);
    if (nextOpen && !mlMetrics) {
      setMlLoading(true);
      try {
        const metrics = await getMlMetrics();
        setMlMetrics(metrics);
      } catch (err) {
        setErrorBanner(
          err instanceof Error ? err.message : 'Failed to load Graph ML metrics.',
        );
      } finally {
        setMlLoading(false);
      }
    }
  };

  // 觸發畫布聚焦單一節點並閃爍 2 秒
  const handleFocusNode = useCallback((nodeId: string) => {
    setFocusRequest({ nodeId, nonce: Date.now() });
  }, []);

  // 處理互動 Cypher 終端機執行結果：增量合併至畫布、觸發聚焦脈衝或 PATH_TERMINATED 閃爍
  const handleCypherExecuteSuccess = useCallback(
    (res: CypherExecuteResponse, mode: CypherCanvasMode) => {
      if (res.recordCount === 0 || res.status === 'PATH_TERMINATED') {
        setPathTerminatedNonce((n) => n + 1);
        showToast('PATH_TERMINATED — 0 records returned from Cypher traversal');
        return;
      }

      if (res.nodes.length === 0 && res.edges.length === 0) {
        showToast(
          `Cypher executed in ${res.executionTimeMs.toFixed(1)}ms (${res.recordCount} tabular records)`,
        );
        return;
      }

      // 計算本次新增之節點與邊線 ID 供鏡頭平滑聚焦與脈衝高亮
      const existingNodeIds = new Set(nodes.map((n) => n.data.id));
      const existingEdgeIds = new Set(edges.map((e) => e.data.id));

      const newlyAddedNodeIds = res.nodes
        .map((n) => n.data.id)
        .filter((id) => !existingNodeIds.has(id));
      const newlyAddedEdgeIds = res.edges
        .map((e) => e.data.id)
        .filter((id) => !existingEdgeIds.has(id));

      const sameAsEdgeIds = res.edges
        .filter((e) => e.data.type === 'SAME_AS')
        .map((e) => e.data.id);
      const mastermindNodeIds = res.nodes
        .filter((n) => n.data.category === 'Person')
        .map((n) => n.data.id);

      const focusNodeIds = Array.from(
        new Set([
          ...(newlyAddedNodeIds.length > 0
            ? newlyAddedNodeIds
            : res.nodes.map((n) => n.data.id)),
          ...mastermindNodeIds,
        ]),
      );
      const focusEdgeIds = Array.from(
        new Set([...newlyAddedEdgeIds, ...sameAsEdgeIds]),
      );

      if (mode === 'replace') {
        setNodes(res.nodes);
        setEdges(res.edges);
      } else {
        setNodes((prev) => mergeNodes(prev, res.nodes));
        setEdges((prev) => mergeEdges(prev, res.edges));
      }

      // 同步更新狀態列之本體推論旗標
      const hasSameAs = res.edges.some((e) => e.data.type === 'SAME_AS');
      const hasInferredRisk =
        res.edges.some((e) => e.data.type === 'INFERRED_HIGH_RISK') ||
        res.nodes.some((n) => n.data.isInferredHighRisk);
      if (hasSameAs || hasInferredRisk) {
        setSceneMeta((prev) =>
          prev
            ? {
                ...prev,
                sameAsResolved: prev.sameAsResolved || hasSameAs,
                subclassInferred: prev.subclassInferred || hasInferredRisk,
              }
            : prev,
        );
      }

      setCypherFocusBatch({
        nodeIds: focusNodeIds,
        edgeIds: focusEdgeIds,
        nonce: Date.now(),
      });

      showToast(
        `Cypher ${res.executionTimeMs.toFixed(1)}ms — merged +${newlyAddedNodeIds.length} new node(s), +${newlyAddedEdgeIds.length} new edge(s)`,
      );
    },
    [edges, nodes, showToast],
  );

  // 右側 Agent 提問處理
  const handleSendQuery = async (query: string) => {
    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: query,
      timestamp: nowTimeLabel(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setChatLoading(true);
    setErrorBanner(null);

    try {
      const res = await sendAgentChat(query, scene, retrievalMode);
      const assistantMsg: ChatMessage = {
        id: `agent-${Date.now()}`,
        role: 'assistant',
        content: res.answer,
        timestamp: nowTimeLabel(),
        status: res.status,
        citedNodeIds: res.citedNodeIds,
        citedRegulationIds: res.citedRegulationIds,
        retrievedRegulations: res.retrievedRegulations,
        cypherExecuted: res.cypherExecuted,
        mode: retrievalMode,
        badgeLabel: retrievalMode === 'graphrag' ? 'ARGUS GRAPH-RAG' : 'FLAT VECTOR RAG',
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      const errText = err instanceof Error ? err.message : 'Agent query failed.';
      setErrorBanner(errText);
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: `Request error: ${errText}`,
          timestamp: nowTimeLabel(),
          badgeLabel: 'SYSTEM ERROR',
        },
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  // 各場景主行動按鈕處理（Act 1 sameAs / Act 2 subClassOf / Act 3 Autonomous Scan）
  const handlePrimaryAction = async () => {
    setActionBusy(true);
    setErrorBanner(null);

    try {
      if (scene === 'command') {
        const res = await resolveSameAs({ chainScope: 'CHAIN_A', persist: true });
        setNodes((prev) => mergeNodes(prev, res.unlockedNodes));
        setEdges((prev) =>
          mergeEdges(prev, [...res.bridgeEdges, ...res.unlockedEdges]),
        );
        setSceneMeta((prev) =>
          prev
            ? {
                ...prev,
                sameAsResolved: true,
                nodeCount: Math.max(prev.nodeCount, res.unlockedNodes.length),
              }
            : prev,
        );

        const citedIds = Array.from(
          new Set([
            'OPEX-704',
            'ADV-912',
            ...res.unlockedNodes.map((n) => n.data.id),
          ]),
        );
        setMessages((prev) => [
          ...prev,
          {
            id: `sameas-${Date.now()}`,
            role: 'assistant',
            content: res.reasoningSummary,
            timestamp: nowTimeLabel(),
            status: 'RESOLVED',
            citedNodeIds: citedIds,
            badgeLabel: 'OWL 2 REASONER // sameAs',
          },
        ]);
        showToast(
          `owl:sameAs resolved (${res.resolvedCount} bridge created, downstream shells unlocked)`,
        );
      } else if (scene === 'offshore') {
        const res = await inferSubclass({ targetClass: 'HighRiskJurisdiction' });
        setNodes((prev) => mergeNodes(prev, res.unlockedNodes));
        setEdges((prev) => mergeEdges(prev, res.unlockedEdges));
        setHighlightedNodeIds(res.affectedNodeIds);
        setHighlightedEdgeIds(res.affectedEdgeIds);
        setSceneMeta((prev) =>
          prev ? { ...prev, subclassInferred: true } : prev,
        );

        setMessages((prev) => [
          ...prev,
          {
            id: `subclass-${Date.now()}`,
            role: 'assistant',
            content: res.reasoningSummary,
            timestamp: nowTimeLabel(),
            status: 'RESOLVED',
            citedNodeIds: res.affectedNodeIds,
            badgeLabel: 'RDFS REASONER // subClassOf',
          },
        ]);
        showToast(
          `Inferred HighRiskJurisdiction across ${res.matchedJurisdictions.join(', ')}`,
        );
      } else {
        // 場景三：全庫自主掃描（三波運鏡動畫 + 終局定罪報告推送）
        const res = await runAutonomousScan({ includeChainA: true });

        // 將所有掃描到的節點與邊整理後提供給狀態，同時啟動 GraphCanvas 三波運鏡
        const allNodes = res.waves.flatMap((w) => w.discoveredNodes);
        const allEdges = res.waves.flatMap((w) => [
          w.bridgeEdge,
          ...w.discoveredEdges,
        ]);
        setNodes((prev) => mergeNodes(prev, allNodes));
        setEdges((prev) => mergeEdges(prev, allEdges));
        setScanWaves(res.waves);
        setScanRunId((prev) => prev + 1);
        setSceneMeta((prev) =>
          prev
            ? {
                ...prev,
                sameAsResolved: true,
                subclassInferred: true,
              }
            : prev,
        );

        // 自動推送終局定罪報告至右側 AgentChatPanel
        const headerSummary = `AUTONOMOUS SCAN COMPLETE — ${res.totalChainsDetected} Parallel Laundering Syndicates Detected | Total Volume: $${(
          res.totalLaunderedUsd / 1_000_000
        ).toFixed(1)}M USD | Masterminds Locked: ${res.mastermindNodeIds.join(', ')}\n\n`;

        setMessages((prev) => [
          ...prev,
          {
            id: `scan-${Date.now()}`,
            role: 'assistant',
            content: `${headerSummary}${res.agentNarrative}`,
            timestamp: nowTimeLabel(),
            status: 'RESOLVED',
            citedNodeIds: res.citedNodeIds,
            citedRegulationIds: res.citedRegulationIds,
            badgeLabel: 'AUTONOMOUS CONVICTION REPORT',
          },
        ]);
        showToast(
          `Autonomous Scan locked ${res.totalChainsDetected} syndicates ($${(
            res.totalLaunderedUsd / 1_000_000
          ).toFixed(1)}M USD)`,
        );
      }
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : 'Ontology / Agent action failed.',
      );
    } finally {
      setActionBusy(false);
    }
  };

  // 一鍵重置 Demo 狀態
  const handleResetDemo = async () => {
    setResetBusy(true);
    setErrorBanner(null);
    try {
      const res = await resetDemoState();
      setMessages([]);
      setScanWaves(null);
      setScanRunId(0);
      setHighlightedNodeIds([]);
      setHighlightedEdgeIds([]);
      setMlMetrics(null);
      await loadScene(scene);
      showToast(res.message);
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : 'Failed to reset demo state.',
      );
    } finally {
      setResetBusy(false);
    }
  };

  return (
    <div className="os-shell">
      {/* 頂部導覽與本體控制列 */}
      <OntologyControlBar
        activeScene={scene}
        sceneMeta={sceneMeta}
        mlOverlayEnabled={mlOverlayEnabled}
        mlDrawerOpen={mlDrawerOpen}
        terminalOpen={terminalOpen}
        actionBusy={actionBusy}
        resetBusy={resetBusy}
        onSceneChange={handleSceneChange}
        onToggleMlOverlay={() => setMlOverlayEnabled((v) => !v)}
        onToggleMlDrawer={() => void handleToggleMlDrawer()}
        onToggleTerminal={() => setTerminalOpen((v) => !v)}
        onPrimaryAction={() => void handlePrimaryAction()}
        onResetDemo={() => void handleResetDemo()}
      />

      {/* 響應式次標題狀態列（支援 iStaging <= 1024px 窄視窗，描述截斷且右側計數不壓縮） */}
      {sceneMeta && (
        <div className="scene-status-bar">
          <div className="scene-status-left">
            <Cpu size={13} className="text-cyan shrink-0" />
            <span className="scene-status-title shrink-0">{sceneMeta.title}</span>
            <span className="scene-status-sep shrink-0">//</span>
            <span
              className="scene-status-desc truncate"
              title={sceneMeta.description}
            >
              {sceneMeta.description}
            </span>
          </div>
          <div className="scene-status-counts shrink-0 mono">
            <span className="count-pill">NODES: {nodes.length}</span>
            <span className="count-pill">EDGES: {edges.length}</span>
          </div>
        </div>
      )}

      {/* 全域錯誤或成功提示條 */}
      {errorBanner && (
        <div className="global-alert error">
          <AlertCircle size={15} />
          <span>{errorBanner}</span>
          <button
            type="button"
            onClick={() => setErrorBanner(null)}
            aria-label="Dismiss error"
          >
            <X size={14} />
          </button>
        </div>
      )}

      {toastMessage && (
        <div className="global-toast">
          <CheckCircle2 size={15} className="text-emerald" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* 主工作區：左側 Cytoscape 戰情畫布 + 右側 ARGUS Agent 面板 */}
      <main className="os-workspace">
        <section className="canvas-stage">
          {graphLoading && (
            <div className="canvas-loading-overlay">
              <Loader2 size={24} className="spin-icon text-cyan" />
              <span>Loading Neo4j Knowledge Subgraph ({scene.toUpperCase()})...</span>
            </div>
          )}

          <GraphCanvas
            nodes={nodes}
            edges={edges}
            mlOverlayEnabled={mlOverlayEnabled}
            focusRequest={focusRequest}
            cypherFocusBatch={cypherFocusBatch}
            pathTerminatedNonce={pathTerminatedNonce}
            scanWaves={scanWaves}
            scanRunId={scanRunId}
            highlightedNodeIds={highlightedNodeIds}
            highlightedEdgeIds={highlightedEdgeIds}
          />

          <CypherTerminal
            isOpen={terminalOpen}
            onClose={() => setTerminalOpen(false)}
            onExecuteSuccess={handleCypherExecuteSuccess}
          />
        </section>

        <AgentChatPanel
          scene={scene}
          messages={messages}
          isLoading={chatLoading}
          retrievalMode={retrievalMode}
          onModeChange={setRetrievalMode}
          onSendQuery={(q) => void handleSendQuery(q)}
          onFocusNode={handleFocusNode}
        />
      </main>

      {/* ML Metrics Drawer（顯示動態 Louvain Modularity Q 與 Top-10 Betweenness Centrality） */}
      {mlDrawerOpen && (
        <div className="ml-drawer-backdrop" onClick={() => setMlDrawerOpen(false)}>
          <aside
            className="ml-drawer"
            onClick={(e) => e.stopPropagation()}
            aria-label="Graph ML Metrics Drawer"
          >
            <div className="ml-drawer-header">
              <div className="ml-drawer-title">
                <BarChart3 size={17} className="text-purple" />
                <div>
                  <h3>GRAPH ML TELEMETRY</h3>
                  <span>NetworkX Centrality &amp; Louvain Community Detection</span>
                </div>
              </div>
              <button
                type="button"
                className="drawer-close-btn"
                onClick={() => setMlDrawerOpen(false)}
                aria-label="Close ML drawer"
              >
                <X size={16} />
              </button>
            </div>

            <div className="ml-drawer-body">
              {mlLoading && (
                <div className="ml-loading-box">
                  <Loader2 size={20} className="spin-icon text-purple" />
                  <span>Computing Neo4j Graph ML metrics...</span>
                </div>
              )}

              {!mlLoading && mlMetrics && (
                <>
                  {/* Louvain Modularity Q 核心指標卡 */}
                  <div className="modularity-card">
                    <div className="modularity-label">
                      <Network size={14} className="text-cyan" />
                      <span>GLOBAL LOUVAIN MODULARITY (Q)</span>
                    </div>
                    <div className="modularity-value mono">
                      Q = {mlMetrics.modularityScore != null ? mlMetrics.modularityScore.toFixed(4) : 'N/A'}
                    </div>
                    <div className="modularity-sub">
                      Strong community segregation detected across{' '}
                      {mlMetrics.communities.length} summarized clusters in the FinCEN +
                      PROJECT_BLACKBOX graph.
                    </div>
                  </div>

                  {/* Top-10 Betweenness Centrality 排行榜 */}
                  <div className="ml-section">
                    <div className="ml-section-title">
                      <Activity size={13} className="text-cyan" />
                      <span>TOP-10 BETWEENNESS CENTRALITY BOTTLENECKS</span>
                    </div>
                    <div className="ml-table-wrap">
                      <table className="ml-table">
                        <thead>
                          <tr>
                            <th>#</th>
                            <th>Entity</th>
                            <th>Category</th>
                            <th>Score</th>
                            <th>Cluster</th>
                          </tr>
                        </thead>
                        <tbody>
                          {mlMetrics.topCentralityEntities.map((item) => (
                            <tr
                              key={item.nodeId}
                              className="clickable-row"
                              onClick={() => handleFocusNode(item.nodeId)}
                              title="Click to focus entity on canvas if present"
                            >
                              <td className="mono">{item.rank}</td>
                              <td>
                                <div className="entity-cell-name">{item.name}</div>
                                <div className="entity-cell-id mono">{item.nodeId}</div>
                              </td>
                              <td>
                                <span className="cat-badge">{item.category}</span>
                              </td>
                              <td className="mono text-cyan">
                                {item.betweennessScore.toFixed(5)}
                              </td>
                              <td className="mono">#{item.communityId}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  {/* Louvain 社群摘要 */}
                  <div className="ml-section">
                    <div className="ml-section-title">
                      <Network size={13} className="text-purple" />
                      <span>LOUVAIN COMMUNITY CLUSTERS</span>
                    </div>
                    <div className="community-list">
                      {mlMetrics.communities.slice(0, 8).map((c) => (
                        <div key={c.communityId} className="community-card">
                          <div className="community-card-top">
                            <span className="mono community-id">
                              Cluster #{c.communityId} ({c.memberCount} nodes)
                            </span>
                            <span
                              className={`suspicion-pill ${c.suspicionLevel.toLowerCase()}`}
                            >
                              {c.suspicionLevel}
                            </span>
                          </div>
                          <div className="community-entities">
                            {c.keyEntities.join(' • ')}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </div>
          </aside>
        </div>
      )}
    </div>
  );
};
