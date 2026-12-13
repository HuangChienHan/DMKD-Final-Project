import React, { useEffect, useMemo, useRef, useState } from 'react';
import cytoscape, { Core, ElementDefinition, NodeSingular, StylesheetCSS } from 'cytoscape';
import fcose from 'cytoscape-fcose';
import {
  Crosshair,
  Maximize2,
  RefreshCw,
  ZoomIn,
  ZoomOut,
  X,
  Activity,
  ShieldAlert,
} from 'lucide-react';
import type {
  CytoscapeEdge,
  CytoscapeNode,
  CytoscapeNodeData,
  ScanWave,
} from '../services/api';

// 註冊 fcose 力導向佈局演算法（確保僅執行一次）
let fcoseRegistered = false;
if (!fcoseRegistered) {
  cytoscape.use(fcose);
  fcoseRegistered = true;
}

// Louvain 社群高對比色盤（用於 ML Risk Overlay 模式之節點外框上色）
const COMMUNITY_PALETTE = [
  '#38BDF8', // Cyan
  '#F43F5E', // Crimson
  '#A855F7', // Purple
  '#10B981', // Emerald
  '#F59E0B', // Amber
  '#EC4899', // Pink
  '#22D3EE', // Bright Aqua
  '#FB923C', // Orange
  '#818CF8', // Indigo
  '#A3E635', // Lime
];

const MASTERMIND_IDS = new Set(['PER_VOLKOVA', 'PER_VANCE', 'PER_LINDQVIST']);

export interface FocusRequest {
  nodeId: string;
  nonce: number;
}

export interface CypherFocusBatch {
  nodeIds: string[];
  edgeIds: string[];
  nonce: number;
}

interface GraphCanvasProps {
  nodes: CytoscapeNode[];
  edges: CytoscapeEdge[];
  mlOverlayEnabled: boolean;
  focusRequest: FocusRequest | null;
  cypherFocusBatch?: CypherFocusBatch | null;
  pathTerminatedNonce?: number;
  scanWaves: ScanWave[] | null;
  scanRunId: number;
  highlightedNodeIds?: string[];
  highlightedEdgeIds?: string[];
  onWaveStatusChange?: (status: string | null) => void;
  onScanAnimationComplete?: () => void;
}

/**
 * 格式化美元金額為精簡戰情室顯示格式（例如 $18.5M）
 */
function formatUsdCompact(amount?: number | null): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return '';
  if (amount >= 1_000_000) {
    return `$${(amount / 1_000_000).toFixed(1)}M`;
  }
  if (amount >= 1_000) {
    return `$${(amount / 1_000).toFixed(0)}K`;
  }
  return `$${amount.toFixed(0)}`;
}

/**
 * 依據 communityId 對應高對比外框色彩
 */
function getCommunityColor(communityId?: number | null): string {
  if (communityId === null || communityId === undefined || communityId < 0) {
    return '#64748B';
  }
  return COMMUNITY_PALETTE[Math.abs(communityId) % COMMUNITY_PALETTE.length];
}

/**
 * 將後端 CytoscapeNode / CytoscapeEdge 轉換為 Cytoscape.js 原生 ElementDefinition
 */
function toCyElements(nodes: CytoscapeNode[], edges: CytoscapeEdge[]): ElementDefinition[] {
  const nodeEls: ElementDefinition[] = nodes.map((n) => {
    const mlScore = Math.max(0, Math.min(1, Number(n.data.mlRiskScore ?? 0)));
    const mlDiameter = Math.round(28 + mlScore * 40); // 28px ~ 68px
    const communityColor = getCommunityColor(n.data.communityId);

    const extraClasses = [n.classes ?? ''];
    if (MASTERMIND_IDS.has(n.data.id) && n.data.isInferredHighRisk) {
      extraClasses.push('mastermind-locked');
    }

    return {
      group: 'nodes',
      data: {
        ...n.data,
        mlDiameter,
        communityColor,
      },
      classes: extraClasses.filter(Boolean).join(' '),
    };
  });

  const edgeEls: ElementDefinition[] = edges.map((e) => {
    const amountText = formatUsdCompact(e.data.amount);
    const edgeLabel =
      e.data.type === 'SAME_AS'
        ? 'owl:sameAs'
        : e.data.type === 'INFERRED_HIGH_RISK'
          ? 'rdfs:HighRisk'
          : amountText
            ? `${e.data.type} (${amountText})`
            : e.data.type;

    return {
      group: 'edges',
      data: {
        ...e.data,
        edgeLabel,
      },
      classes: e.classes ?? '',
    };
  });

  return [...nodeEls, ...edgeEls];
}

/**
 * 建構 ARGUS 戰情室三層語意樣式表
 */
function buildStylesheet(mlOverlayEnabled: boolean): StylesheetCSS[] {
  const styles: StylesheetCSS[] = [
    // 基礎節點樣式
    {
      selector: 'node',
      css: {
        label: 'data(label)',
        color: '#E2E8F0',
        'font-family': 'Inter, system-ui, sans-serif',
        'font-size': 11,
        'font-weight': 600,
        'text-valign': 'bottom',
        'text-halign': 'center',
        'text-margin-y': 8,
        'text-wrap': 'wrap',
        'text-max-width': '125px',
        'text-background-color': '#070B14',
        'text-background-opacity': 0.92,
        'text-background-padding': '4px',
        'text-background-shape': 'roundrectangle',
        'text-border-color': '#1E293B',
        'text-border-width': 1,
        'text-border-opacity': 0.85,
        'z-index': 10,
        width: mlOverlayEnabled ? 'data(mlDiameter)' : 40,
        height: mlOverlayEnabled ? 'data(mlDiameter)' : 40,
        'background-color': '#0F172A',
        'border-width': mlOverlayEnabled ? 3.5 : 2,
        'border-color': mlOverlayEnabled ? 'data(communityColor)' : '#38BDF8',
        'transition-property':
          'width, height, border-color, border-width, background-color, underlay-opacity, opacity',
        'transition-duration': 260,
      },
    },
    // 各類實體幾何形狀與語意色彩
    {
      selector: 'node.financialentity',
      css: {
        shape: 'round-hexagon',
        'background-color': '#082F49',
        'border-color': mlOverlayEnabled ? 'data(communityColor)' : '#38BDF8',
        width: mlOverlayEnabled ? 'data(mlDiameter)' : 52,
        height: mlOverlayEnabled ? 'data(mlDiameter)' : 52,
      },
    },
    {
      selector: 'node.vendorentity',
      css: {
        shape: 'round-rectangle',
        'background-color': '#1E293B',
        'border-color': mlOverlayEnabled ? 'data(communityColor)' : '#0EA5E9',
        width: mlOverlayEnabled ? 'data(mlDiameter)' : 44,
        height: mlOverlayEnabled ? 'data(mlDiameter)' : 38,
      },
    },
    {
      selector: 'node.shellcompany',
      css: {
        shape: 'diamond',
        'background-color': '#1E1B4B',
        'border-color': mlOverlayEnabled ? 'data(communityColor)' : '#818CF8',
        width: mlOverlayEnabled ? 'data(mlDiameter)' : 46,
        height: mlOverlayEnabled ? 'data(mlDiameter)' : 46,
      },
    },
    {
      selector: 'node.beneficiarytrust',
      css: {
        shape: 'octagon',
        'background-color': '#3B1D0A',
        'border-color': mlOverlayEnabled ? 'data(communityColor)' : '#F59E0B',
        width: mlOverlayEnabled ? 'data(mlDiameter)' : 48,
        height: mlOverlayEnabled ? 'data(mlDiameter)' : 48,
      },
    },
    {
      selector: 'node.internalaccount, node.insider',
      css: {
        shape: 'pentagon',
        'background-color': '#451A03',
        'border-color': mlOverlayEnabled ? 'data(communityColor)' : '#F97316',
        'underlay-color': '#F97316',
        'underlay-padding': 6,
        'underlay-opacity': 0.22,
      },
    },
    {
      selector: 'node.country',
      css: {
        shape: 'round-tag',
        'background-color': '#042F2E',
        'border-color': mlOverlayEnabled ? 'data(communityColor)' : '#14B8A6',
        width: mlOverlayEnabled ? 'data(mlDiameter)' : 36,
        height: mlOverlayEnabled ? 'data(mlDiameter)' : 36,
      },
    },
    {
      selector: 'node.ontologyclass, node.ontology-class',
      css: {
        shape: 'hexagon',
        'background-color': '#2E1065',
        'border-color': '#A855F7',
        'border-style': 'dashed',
        'underlay-color': '#A855F7',
        'underlay-padding': 6,
        'underlay-opacity': 0.25,
      },
    },
    // 本體推論標記之高風險節點
    {
      selector: 'node.high-risk',
      css: {
        'border-color': mlOverlayEnabled ? 'data(communityColor)' : '#A855F7',
        'border-width': 3,
        'underlay-color': '#A855F7',
        'underlay-padding': 7,
        'underlay-opacity': 0.3,
      },
    },
    // 第三層語意：主謀人物節點基礎樣式
    {
      selector: 'node.person, node.mastermind',
      css: {
        shape: 'ellipse',
        'background-color': '#4C0519',
        'border-color': '#F43F5E',
        'border-width': 3,
        width: mlOverlayEnabled ? 'data(mlDiameter)' : 48,
        height: mlOverlayEnabled ? 'data(mlDiameter)' : 48,
      },
    },
    // 主謀鎖定目標環（Crimson #F43F5E 雙層紅框高亮）
    {
      selector: 'node.mastermind-locked',
      css: {
        'background-color': '#881337',
        'border-color': '#F43F5E',
        'border-width': 5,
        'border-style': 'double',
        'underlay-color': '#F43F5E',
        'underlay-padding': 12,
        'underlay-opacity': 0.45,
        color: '#FFE4E6',
        'font-weight': 700,
      },
    },
    // 第一層語意：正常金流邊（Cyan #38BDF8；預設隱藏標籤避免重疊，Hover 時顯示）
    {
      selector: 'edge',
      css: {
        width: 2.2,
        'line-color': '#38BDF8',
        'target-arrow-color': '#38BDF8',
        'target-arrow-shape': 'triangle',
        'arrow-scale': 1.15,
        'curve-style': 'bezier',
        label: '',
        'text-opacity': 0,
        color: '#E0F2FE',
        'font-family': 'JetBrains Mono, monospace',
        'font-size': 9.5,
        'text-rotation': 'autorotate',
        'text-margin-y': -10,
        'text-background-color': '#070B14',
        'text-background-opacity': 0.94,
        'text-background-padding': '3px',
        'text-background-shape': 'roundrectangle',
        'z-index': 1,
        'transition-property': 'line-color, width, opacity, underlay-opacity, text-opacity',
        'transition-duration': 200,
      },
    },
    // 滑鼠懸停於一般邊線時清楚顯示金額與關係標籤
    {
      selector: 'edge.edge-hovered',
      css: {
        label: 'data(edgeLabel)',
        'text-opacity': 1,
        width: 3.2,
        'font-size': 10,
        'font-weight': 600,
        color: '#F8FAFC',
        'z-index': 50,
      },
    },
    // 註冊地與從屬邊
    {
      selector: 'edge.registered-in, edge.instance-of, edge.subclass-of',
      css: {
        'line-color': '#64748B',
        'target-arrow-color': '#64748B',
        'line-style': 'dotted',
        width: 1.8,
      },
    },
    // 受益人所有權邊
    {
      selector: 'edge.beneficial-owner-of',
      css: {
        'line-color': '#F43F5E',
        'target-arrow-color': '#F43F5E',
        width: 2.8,
        color: '#FDA4AF',
      },
    },
    // 內鬼豁免邊
    {
      selector: 'edge.insider-edge, edge.exempted-rule',
      css: {
        'line-color': '#F97316',
        'target-arrow-color': '#F97316',
        'line-style': 'dashed',
        width: 2.6,
        color: '#FDBA74',
      },
    },
    // 第二層語意：本體推論邊（Purple #A855F7 發光虛線／粗線，常駐清楚顯示標籤）
    {
      selector: 'edge.purple-bridge, edge.same-as',
      css: {
        width: 4.5,
        'line-color': '#A855F7',
        'target-arrow-color': '#A855F7',
        'source-arrow-color': '#A855F7',
        'target-arrow-shape': 'triangle',
        'source-arrow-shape': 'triangle',
        'line-style': 'dashed',
        'line-dash-pattern': [8, 4],
        'underlay-color': '#A855F7',
        'underlay-padding': 6,
        'underlay-opacity': 0.42,
        label: 'data(edgeLabel)',
        'text-opacity': 1,
        'font-size': 10,
        color: '#E9D5FF',
        'font-weight': 700,
        'z-index': 25,
      },
    },
    {
      selector: 'edge.high-risk-edge, edge.inferred-high-risk',
      css: {
        width: 3.4,
        'line-color': '#A855F7',
        'target-arrow-color': '#A855F7',
        'line-style': 'dashed',
        'line-dash-pattern': [6, 3],
        'underlay-color': '#A855F7',
        'underlay-padding': 5,
        'underlay-opacity': 0.35,
        label: 'data(edgeLabel)',
        'text-opacity': 1,
        'font-size': 9.5,
        color: '#D8B4FE',
        'font-weight': 600,
        'z-index': 20,
      },
    },
    // 外部點擊膠囊觸發之 2 秒脈衝聚焦高亮
    {
      selector: 'node.external-focus',
      css: {
        'border-color': '#22D3EE',
        'border-width': 6,
        'underlay-color': '#22D3EE',
        'underlay-padding': 16,
        'underlay-opacity': 0.55,
        'z-index': 999,
      },
    },
    // 推論結果路徑高亮
    {
      selector: 'edge.highlighted-path',
      css: {
        width: 4,
        'underlay-color': '#A855F7',
        'underlay-padding': 5,
        'underlay-opacity': 0.4,
      },
    },
    // Cypher 終端機新增之紫色橋接邊發光脈衝高亮
    {
      selector: 'edge.cypher-pulse-edge',
      css: {
        width: 6.5,
        'line-color': '#C084FC',
        'target-arrow-color': '#C084FC',
        'source-arrow-color': '#C084FC',
        'underlay-color': '#A855F7',
        'underlay-padding': 11,
        'underlay-opacity': 0.72,
        'z-index': 998,
      },
    },
    // Cypher 終端機鎖定之主謀節點發光脈衝高亮
    {
      selector: 'node.cypher-pulse-node',
      css: {
        'border-color': '#FB7185',
        'border-width': 6,
        'underlay-color': '#F43F5E',
        'underlay-padding': 18,
        'underlay-opacity': 0.7,
        'z-index': 999,
      },
    },
    {
      selector: 'node:selected',
      css: {
        'border-color': '#F8FAFC',
        'border-width': 3.5,
      },
    },
  ];

  return styles;
}

/**
 * 執行 fcose 力導向佈局
 */
function runFcoseLayout(cy: Core, animate = true): void {
  if (cy.elements().length === 0) return;
  const layout = cy.layout({
    name: 'fcose',
    quality: 'default',
    randomize: true,
    animate,
    animationDuration: animate ? 650 : 0,
    fit: true,
    padding: 64,
    nodeSeparation: 125,
    idealEdgeLength: 165,
    edgeElasticity: 0.4,
    nodeRepulsion: 16500,
    gravity: 0.18,
  } as cytoscape.LayoutOptions);
  layout.run();
}

export const GraphCanvas: React.FC<GraphCanvasProps> = ({
  nodes,
  edges,
  mlOverlayEnabled,
  focusRequest,
  cypherFocusBatch = null,
  pathTerminatedNonce = 0,
  scanWaves,
  scanRunId,
  highlightedNodeIds = [],
  highlightedEdgeIds = [],
  onWaveStatusChange,
  onScanAnimationComplete,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const cyRef = useRef<Core | null>(null);
  const focusTimerRef = useRef<number | null>(null);
  const cypherPulseTimerRef = useRef<number | null>(null);
  const pathAlertTimerRef = useRef<number | null>(null);
  const [selectedNode, setSelectedNode] = useState<CytoscapeNodeData | null>(null);
  const [waveBanner, setWaveBanner] = useState<string | null>(null);
  const [showPathTerminated, setShowPathTerminated] = useState<boolean>(false);

  // 統計目前畫布出現的 Louvain 社群清單供左下角 ML 圖例顯示
  const activeCommunities = useMemo(() => {
    const uniqueIds = new Set<number>();
    nodes.forEach((n) => {
      if (n.data.communityId !== null && n.data.communityId !== undefined && n.data.communityId >= 0) {
        uniqueIds.add(n.data.communityId);
      }
    });
    return Array.from(uniqueIds).sort((a, b) => a - b).slice(0, 6);
  }, [nodes]);

  // 1. 初始化 Cytoscape 實例
  useEffect(() => {
    if (!containerRef.current) return;

    const cy = cytoscape({
      container: containerRef.current,
      elements: [],
      style: buildStylesheet(mlOverlayEnabled),
      minZoom: 0.25,
      maxZoom: 2.8,
      wheelSensitivity: 0.25,
    });

    cy.on('tap', 'node', (evt) => {
      const target = evt.target as NodeSingular;
      const data = target.data() as CytoscapeNodeData;
      setSelectedNode(data);
    });

    cy.on('tap', (evt) => {
      if (evt.target === cy) {
        setSelectedNode(null);
      }
    });

    // 滑鼠移入／移出邊線時動態切換標籤顯示，避免一般金流文字互相遮擋
    cy.on('mouseover', 'edge', (evt) => {
      evt.target.addClass('edge-hovered');
    });

    cy.on('mouseout', 'edge', (evt) => {
      evt.target.removeClass('edge-hovered');
    });

    cyRef.current = cy;

    return () => {
      if (focusTimerRef.current) {
        window.clearTimeout(focusTimerRef.current);
      }
      if (cypherPulseTimerRef.current) {
        window.clearTimeout(cypherPulseTimerRef.current);
      }
      if (pathAlertTimerRef.current) {
        window.clearTimeout(pathAlertTimerRef.current);
      }
      cy.destroy();
      cyRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 2. ML Risk Overlay 模式切換時即時套用新樣式表
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.style(buildStylesheet(mlOverlayEnabled));
  }, [mlOverlayEnabled]);

  // 3. 同步場景節點與邊資料至 Cytoscape 畫布（非自主掃描動畫期間）
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;

    const elements = toCyElements(nodes, edges);
    const existingIds = new Set(cy.elements().map((el) => el.id()));
    const incomingIds = new Set(elements.map((el) => String(el.data?.id ?? '')));

    const isAdditiveUpdate =
      existingIds.size > 0 &&
      Array.from(existingIds).every((id) => incomingIds.has(id)) &&
      incomingIds.size >= existingIds.size;

    cy.batch(() => {
      if (!isAdditiveUpdate) {
        cy.elements().remove();
        cy.add(elements);
      } else {
        // 增量更新：保留舊節點位置，僅補上新解鎖節點／邊並更新現有屬性與樣式類別
        elements.forEach((el) => {
          const id = String(el.data?.id ?? '');
          const existing = cy.getElementById(id);
          if (existing.length > 0) {
            existing.data(el.data ?? {});
            if (typeof el.classes === 'string') {
              existing.classes(el.classes);
            }
          } else {
            cy.add(el);
          }
        });
      }
    });

    runFcoseLayout(cy, true);
  }, [nodes, edges]);

  // 4. 同步本體推論高亮節點與邊（例如 rdfs:subClassOf 結果）
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;

    cy.batch(() => {
      cy.edges().removeClass('highlighted-path');
      highlightedNodeIds.forEach((nid) => {
        const el = cy.getElementById(nid);
        if (el.length > 0) {
          el.addClass('high-risk');
          if (MASTERMIND_IDS.has(nid)) {
            el.addClass('mastermind-locked');
          }
        }
      });
      highlightedEdgeIds.forEach((eid) => {
        const el = cy.getElementById(eid);
        if (el.length > 0) {
          el.addClass('highlighted-path');
        }
      });
    });
  }, [highlightedNodeIds, highlightedEdgeIds]);

  // 5. 外部焦點連動 Hook（點擊右側 Agent 節點膠囊時聚焦並觸發 2 秒脈衝放大閃爍）
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy || !focusRequest) return;

    const target = cy.getElementById(focusRequest.nodeId);
    if (target.length === 0) return;

    if (focusTimerRef.current) {
      window.clearTimeout(focusTimerRef.current);
    }

    cy.nodes().removeClass('external-focus');
    target.addClass('external-focus');
    setSelectedNode(target.data() as CytoscapeNodeData);

    // 平滑移鏡聚焦至目標節點
    cy.animate(
      {
        center: { eles: target },
        zoom: Math.max(cy.zoom(), 1.45),
      },
      {
        duration: 550,
        easing: 'ease-in-out-cubic',
      },
    );

    // 執行 2 秒脈衝放大閃爍特效
    const origWidth = target.numericStyle('width');
    const origHeight = target.numericStyle('height');
    target
      .animate({ style: { width: origWidth * 1.32, height: origHeight * 1.32 } }, { duration: 300 })
      .animate({ style: { width: origWidth, height: origHeight } }, { duration: 300 })
      .animate({ style: { width: origWidth * 1.24, height: origHeight * 1.24 } }, { duration: 300 })
      .animate({ style: { width: origWidth, height: origHeight } }, { duration: 300 });

    focusTimerRef.current = window.setTimeout(() => {
      target.removeClass('external-focus');
      target.removeStyle('width height');
      focusTimerRef.current = null;
    }, 2000);
  }, [focusRequest]);

  // 5b. 互動 Cypher 終端機增量合併後之鏡頭聚焦與紫色橋接邊／主謀發光脈衝動畫
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy || !cypherFocusBatch || cypherFocusBatch.nonce === 0) return;

    if (cypherPulseTimerRef.current) {
      window.clearTimeout(cypherPulseTimerRef.current);
    }

    // 等待 fcose 局部重排接近完成後平滑聚焦至本次新增之節點群並套用發光脈衝
    const delayTimer = window.setTimeout(() => {
      const targetGroup = cy.collection();
      const pulsedNodes: NodeSingular[] = [];
      const pulsedEdges = cy.collection();

      cypherFocusBatch.nodeIds.forEach((nid) => {
        const el = cy.getElementById(nid);
        if (el.length > 0 && el.isNode()) {
          targetGroup.merge(el);
          if (MASTERMIND_IDS.has(nid) || el.hasClass('mastermind') || el.hasClass('person')) {
            el.addClass('mastermind-locked cypher-pulse-node');
            pulsedNodes.push(el as NodeSingular);
          }
        }
      });

      cypherFocusBatch.edgeIds.forEach((eid) => {
        const el = cy.getElementById(eid);
        if (el.length > 0 && el.isEdge()) {
          targetGroup.merge(el);
          if (el.hasClass('purple-bridge') || el.hasClass('same-as')) {
            el.addClass('cypher-pulse-edge');
            pulsedEdges.merge(el);
          }
        }
      });

      if (targetGroup.length === 1 && targetGroup.isNode()) {
        cy.animate(
          {
            center: { eles: targetGroup },
            zoom: Math.max(cy.zoom(), 1.35),
          },
          { duration: 600, easing: 'ease-in-out-cubic' },
        );
      } else if (targetGroup.length > 0) {
        cy.animate(
          {
            fit: { eles: targetGroup, padding: 90 },
          },
          { duration: 650, easing: 'ease-in-out-cubic' },
        );
      }

      // 對主謀節點套用兩次脈衝放大動畫
      pulsedNodes.forEach((node) => {
        const origW = node.numericStyle('width');
        const origH = node.numericStyle('height');
        node
          .animate({ style: { width: origW * 1.3, height: origH * 1.3 } }, { duration: 320 })
          .animate({ style: { width: origW, height: origH } }, { duration: 320 })
          .animate({ style: { width: origW * 1.22, height: origH * 1.22 } }, { duration: 320 })
          .animate({ style: { width: origW, height: origH } }, { duration: 320 });
      });

      cypherPulseTimerRef.current = window.setTimeout(() => {
        pulsedEdges.removeClass('cypher-pulse-edge');
        pulsedNodes.forEach((node) => {
          node.removeClass('cypher-pulse-node');
          node.removeStyle('width height');
        });
        cypherPulseTimerRef.current = null;
      }, 2400);
    }, 680);

    return () => {
      window.clearTimeout(delayTimer);
    };
  }, [cypherFocusBatch]);

  // 5c. Cypher 查詢回傳 0 筆時於畫布上方觸發短暫 PATH_TERMINATED 警示閃爍特效
  useEffect(() => {
    if (pathTerminatedNonce === 0) return;
    setShowPathTerminated(true);
    if (pathAlertTimerRef.current) {
      window.clearTimeout(pathAlertTimerRef.current);
    }
    pathAlertTimerRef.current = window.setTimeout(() => {
      setShowPathTerminated(false);
      pathAlertTimerRef.current = null;
    }, 3400);
  }, [pathTerminatedNonce]);

  // 6. 場景三「全庫自主掃描」三波運鏡動畫序列
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy || !scanWaves || scanWaves.length === 0 || scanRunId === 0) return;

    let cancelled = false;
    const sleep = (ms: number) =>
      new Promise<void>((resolve) => {
        window.setTimeout(resolve, ms);
      });

    const updateBanner = (msg: string | null) => {
      if (cancelled) return;
      setWaveBanner(msg);
      onWaveStatusChange?.(msg);
    };

    const runChoreography = async () => {
      // 先清空並依三波運鏡逐步呈現全圖拓樸
      cy.elements().remove();

      // === WAVE 1：依序聚焦 Chain A、Chain B、Chain C 並逐一點亮紫色 SAME_AS 橋接光束 ===
      for (const wave of scanWaves) {
        if (cancelled) return;
        updateBanner(
          `WAVE 1 // Bridging ${wave.chainId} (${wave.mergedVendorIds.join(' ↔ ')}) via shared Tax ID ${wave.matchedTaxId}`,
        );

        // 先加入該洗錢鏈除 SAME_AS 與高風險國家以外的基礎節點與金流邊
        const baseNodes = wave.discoveredNodes.filter(
          (n) => n.data.category !== 'Country' && n.data.category !== 'OntologyClass',
        );
        const baseNodeIds = new Set(baseNodes.map((n) => n.data.id));
        const baseEdges = wave.discoveredEdges.filter(
          (e) =>
            e.data.type !== 'SAME_AS' &&
            e.data.type !== 'INFERRED_HIGH_RISK' &&
            baseNodeIds.has(e.data.source) &&
            baseNodeIds.has(e.data.target),
        );

        cy.batch(() => {
          toCyElements(baseNodes, baseEdges).forEach((el) => {
            const id = String(el.data?.id ?? '');
            if (cy.getElementById(id).length === 0) {
              cy.add(el);
            }
          });
        });

        runFcoseLayout(cy, false);

        // 動態補上紫色 SAME_AS 橋接光束並聚焦該雙重帳目配對
        const bridgeEls = toCyElements([], [wave.bridgeEdge]);
        bridgeEls.forEach((el) => {
          const id = String(el.data?.id ?? '');
          if (cy.getElementById(id).length === 0) {
            cy.add(el);
          }
        });

        const vendorCollection = cy.collection();
        wave.mergedVendorIds.forEach((vid) => {
          const found = cy.getElementById(vid);
          if (found.length > 0) vendorCollection.merge(found);
        });
        const bridgeEl = cy.getElementById(wave.bridgeEdge.data.id);
        if (bridgeEl.length > 0) vendorCollection.merge(bridgeEl);

        if (vendorCollection.length > 0) {
          cy.animate(
            {
              fit: { eles: vendorCollection, padding: 110 },
            },
            { duration: 750, easing: 'ease-in-out-cubic' },
          );
        }

        await sleep(1650);
      }

      if (cancelled) return;

      // === WAVE 2：展開三國高風險管轄區（VGB / CYP / LVA）並對三位主謀套用猩紅準星鎖定 ===
      updateBanner(
        'WAVE 2 // Expanding HighRiskJurisdiction (VGB, CYP, LVA) & Locking 3 Mastermind UBO Targets',
      );

      cy.batch(() => {
        scanWaves.forEach((wave) => {
          toCyElements(wave.discoveredNodes, wave.discoveredEdges).forEach((el) => {
            const id = String(el.data?.id ?? '');
            if (cy.getElementById(id).length === 0) {
              cy.add(el);
            }
          });
        });
      });

      runFcoseLayout(cy, true);
      await sleep(750);
      if (cancelled) return;

      // 對三位主謀套用猩紅色雙層目標環並短暫聚焦
      const mastermindCollection = cy.collection();
      scanWaves.forEach((wave) => {
        const mm = cy.getElementById(wave.mastermindNodeId);
        if (mm.length > 0) {
          mm.addClass('mastermind-locked');
          mastermindCollection.merge(mm);
        }
      });

      if (mastermindCollection.length > 0) {
        cy.animate(
          {
            fit: { eles: mastermindCollection, padding: 100 },
          },
          { duration: 850, easing: 'ease-in-out-cubic' },
        );
      }

      await sleep(1750);
      if (cancelled) return;

      // === WAVE 3：鏡頭平緩拉遠，同框呈現三條完整平行洗錢網絡 ===
      updateBanner(
        'WAVE 3 // Full-Graph Syndicate Lock Complete — 3 Parallel Networks ($106.9M USD) Framed',
      );

      cy.animate(
        {
          fit: { eles: cy.elements(), padding: 52 },
        },
        { duration: 1100, easing: 'ease-in-out-cubic' },
      );

      await sleep(1600);
      if (!cancelled) {
        onScanAnimationComplete?.();
      }
    };

    void runChoreography();

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scanRunId]);

  const handleZoomIn = () => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.animate({ zoom: Math.min(cy.zoom() * 1.25, 2.8) }, { duration: 220 });
  };

  const handleZoomOut = () => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.animate({ zoom: Math.max(cy.zoom() * 0.8, 0.25) }, { duration: 220 });
  };

  const handleFit = () => {
    const cy = cyRef.current;
    if (!cy) return;
    cy.animate({ fit: { eles: cy.elements(), padding: 55 } }, { duration: 350 });
  };

  const handleRelayout = () => {
    const cy = cyRef.current;
    if (!cy) return;
    runFcoseLayout(cy, true);
  };

  return (
    <div className="graph-canvas-wrapper">
      {/* Cytoscape 互動圖譜容器 */}
      <div ref={containerRef} className="graph-cy-container" />

      {/* Cypher 0 筆回傳之 PATH_TERMINATED 警示閃爍橫幅 */}
      {showPathTerminated && (
        <div className="path-terminated-banner mono" role="alert">
          <ShieldAlert size={16} className="pulse-icon" />
          <span>PATH_TERMINATED // 0 RECORDS RETURNED — SPLIT-LEDGER BREAK DETECTED</span>
        </div>
      )}

      {/* 自主掃描波段進度橫幅 */}
      {waveBanner && (
        <div className="wave-status-banner">
          <Activity size={15} className="pulse-icon" />
          <span>{waveBanner}</span>
          <button
            type="button"
            className="banner-close-btn"
            onClick={() => setWaveBanner(null)}
            aria-label="Dismiss scan banner"
          >
            <X size={13} />
          </button>
        </div>
      )}

      {/* 右上角畫布鏡頭操作工具列 */}
      <div className="canvas-toolbar">
        <button type="button" onClick={handleZoomIn} title="Zoom In">
          <ZoomIn size={16} />
        </button>
        <button type="button" onClick={handleZoomOut} title="Zoom Out">
          <ZoomOut size={16} />
        </button>
        <button type="button" onClick={handleFit} title="Fit All Nodes">
          <Maximize2 size={16} />
        </button>
        <button type="button" onClick={handleRelayout} title="Re-run Force Layout">
          <RefreshCw size={16} />
        </button>
      </div>

      {/* 左下角語意圖例與 ML Risk Overlay 動態圖例 */}
      <div className="canvas-legend-stack">
        <div className="legend-card">
          <div className="legend-title">SEMANTIC TOPOLOGY</div>
          <div className="legend-row">
            <span className="legend-line cyan-line" />
            <span>Cash Flow (PAID_TO / ROUTED_TO)</span>
          </div>
          <div className="legend-row">
            <span className="legend-line purple-dashed" />
            <span>OWL / RDFS Inferred Bridge</span>
          </div>
          <div className="legend-row">
            <span className="legend-dot crimson-ring" />
            <span>Mastermind UBO Target Lock</span>
          </div>
        </div>

        {mlOverlayEnabled && (
          <div className="legend-card ml-legend-card">
            <div className="legend-title ml-title">
              <ShieldAlert size={13} />
              <span>GRAPH ML RISK OVERLAY</span>
            </div>
            <div className="ml-size-scale">
              <span className="size-dot sm" />
              <span className="size-dot md" />
              <span className="size-dot lg" />
              <span className="ml-scale-label">Node Size = Structural Risk Index (mlRiskScore, 28px – 68px)</span>
            </div>
            <div className="ml-comm-grid">
              {activeCommunities.map((cid) => (
                <div key={cid} className="ml-comm-chip">
                  <span
                    className="comm-swatch"
                    style={{ borderColor: getCommunityColor(cid) }}
                  />
                  <span>Cluster #{cid}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* 點選節點之詳細鑑識屬性懸浮卡 */}
      {selectedNode && (
        <div className="node-inspector-card">
          <div className="inspector-header">
            <div className="inspector-title-group">
              <Crosshair size={14} className="text-cyan" />
              <span className="inspector-category">{selectedNode.category}</span>
            </div>
            <button
              type="button"
              className="inspector-close"
              onClick={() => setSelectedNode(null)}
              aria-label="Close inspector"
            >
              <X size={14} />
            </button>
          </div>
          <div className="inspector-name">{selectedNode.label}</div>
          <div className="inspector-id">ID: {selectedNode.id}</div>

          <div className="inspector-metrics">
            {selectedNode.taxId && (
              <div className="inspector-kv">
                <span>Tax ID</span>
                <strong className="mono text-purple">{selectedNode.taxId}</strong>
              </div>
            )}
            {selectedNode.jurisdictionCode && (
              <div className="inspector-kv">
                <span>Jurisdiction</span>
                <strong className="mono">{selectedNode.jurisdictionCode}</strong>
              </div>
            )}
            {selectedNode.amount !== null && selectedNode.amount !== undefined && (
              <div className="inspector-kv">
                <span>Volume</span>
                <strong className="mono text-cyan">
                  ${selectedNode.amount.toLocaleString('en-US')} USD
                </strong>
              </div>
            )}
            <div className="inspector-kv">
              <span>Structural Risk Index</span>
              <strong className="mono">
                {Number(selectedNode.mlRiskScore ?? 0).toFixed(3)}
              </strong>
            </div>
            <div className="inspector-kv">
              <span>Betweenness</span>
              <strong className="mono">
                {Number(selectedNode.betweennessScore ?? 0).toFixed(5)}
              </strong>
            </div>
            <div className="inspector-kv">
              <span>Louvain Cluster</span>
              <strong className="mono">
                {selectedNode.communityId !== null &&
                selectedNode.communityId !== undefined &&
                selectedNode.communityId >= 0
                  ? `#${selectedNode.communityId}`
                  : 'N/A'}
              </strong>
            </div>
            {Object.entries(selectedNode.extra || {}).map(([k, v]) => (
              <div key={k} className="inspector-kv">
                <span>{k}</span>
                <strong className="mono">{String(v)}</strong>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
