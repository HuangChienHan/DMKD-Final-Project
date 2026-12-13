import React from 'react';
import {
  Activity,
  BarChart3,
  GitMerge,
  Layers,
  Loader2,
  Network,
  Radar,
  RotateCcw,
  Shield,
  ShieldAlert,
} from 'lucide-react';
import type { SceneMeta, SceneType } from '../services/api';

interface OntologyControlBarProps {
  activeScene: SceneType;
  sceneMeta: SceneMeta | null;
  mlOverlayEnabled: boolean;
  mlDrawerOpen: boolean;
  terminalOpen: boolean;
  actionBusy: boolean;
  resetBusy: boolean;
  onSceneChange: (scene: SceneType) => void;
  onToggleMlOverlay: () => void;
  onToggleMlDrawer: () => void;
  onToggleTerminal: () => void;
  onPrimaryAction: () => void;
  onResetDemo: () => void;
}

const SCENE_TABS: { id: SceneType; label: string; act: string }[] = [
  { id: 'command', label: 'Command Center', act: 'ACT 1' },
  { id: 'offshore', label: 'Offshore Vault', act: 'ACT 2' },
  { id: 'audit', label: 'Audit Forensics', act: 'ACT 3' },
];

export const OntologyControlBar: React.FC<OntologyControlBarProps> = ({
  activeScene,
  sceneMeta,
  mlOverlayEnabled,
  mlDrawerOpen,
  terminalOpen,
  actionBusy,
  resetBusy,
  onSceneChange,
  onToggleMlOverlay,
  onToggleMlDrawer,
  onToggleTerminal,
  onPrimaryAction,
  onResetDemo,
}) => {
  // 依場景定義專屬漸進式解鎖行動按鈕
  const primaryActionConfig = {
    command: {
      label: 'Resolve Entity (owl:sameAs)',
      icon: <GitMerge size={15} />,
      variant: 'purple',
    },
    offshore: {
      label: 'Infer Taxonomy (rdfs:subClassOf)',
      icon: <Network size={15} />,
      variant: 'purple',
    },
    audit: {
      label: 'Launch Autonomous Full-Graph Scan',
      icon: <Radar size={15} />,
      variant: 'crimson',
    },
  }[activeScene];

  return (
    <header className="top-control-bar">
      {/* 左側：品牌識別與三場景切換分頁 */}
      <div className="bar-left">
        <div className="brand-lockup">
          <div className="brand-emblem">
            <Shield size={17} />
          </div>
          <div className="brand-text">
            <span className="brand-name">ARGUS</span>
            <span className="brand-tag">INVESTIGATION OS</span>
          </div>
        </div>

        <nav className="scene-tabs" aria-label="Investigation scenes">
          {SCENE_TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              className={`scene-tab ${activeScene === tab.id ? 'active' : ''}`}
              onClick={() => onSceneChange(tab.id)}
            >
              <span className="tab-act">{tab.act}</span>
              <span className="tab-label">{tab.label}</span>
            </button>
          ))}
        </nav>
      </div>

      {/* 中央：當前場景專屬本體推論／自主掃描主行動按鈕 */}
      <div className="bar-center">
        <button
          type="button"
          className={`primary-action-btn ${primaryActionConfig.variant}`}
          onClick={onPrimaryAction}
          disabled={actionBusy}
        >
          {actionBusy ? (
            <Loader2 size={15} className="spin-icon" />
          ) : (
            primaryActionConfig.icon
          )}
          <span>{primaryActionConfig.label}</span>
        </button>

        {sceneMeta && (
          <div className="reasoning-pills">
            <span
              className={`state-pill ${sceneMeta.sameAsResolved ? 'on' : 'off'}`}
              title="OWL owl:hasKey(hasTaxId) entity unification status"
            >
              <Activity size={11} />
              sameAs: {sceneMeta.sameAsResolved ? 'ACTIVE' : 'BROKEN'}
            </span>
            <span
              className={`state-pill ${sceneMeta.subclassInferred ? 'on' : 'off'}`}
              title="RDFS rdfs:subClassOf HighRiskJurisdiction inference status"
            >
              <ShieldAlert size={11} />
              subClassOf: {sceneMeta.subclassInferred ? 'INFERRED' : 'IDLE'}
            </span>
          </div>
        )}
      </div>

      {/* 右側：Cypher Console 開關、ML Risk Overlay 開關、ML Metrics Drawer 展開鈕與低調 Reset Demo 按鈕 */}
      <div className="bar-right">
        <button
          type="button"
          className={`control-btn cypher-console-btn mono ${terminalOpen ? 'active-console' : ''}`}
          onClick={onToggleTerminal}
          title="Toggle Live Cypher Forensic Terminal (Alt+1..4 Clue Macros)"
        >
          <span className="cypher-breathing-dot" aria-hidden="true" />
          <span>&gt;_ Cypher Console</span>
        </button>

        <button
          type="button"
          className={`control-btn ${mlOverlayEnabled ? 'active-cyan' : ''}`}
          onClick={onToggleMlOverlay}
          title="Scale node sizes by unsupervised Structural Risk Index (0.7×Betweenness + 0.3×Degree, API field: mlRiskScore) and color borders by Louvain communityId"
        >
          <Layers size={15} />
          <span>Structural Risk</span>
        </button>

        <button
          type="button"
          className={`control-btn ${mlDrawerOpen ? 'active-purple' : ''}`}
          onClick={onToggleMlDrawer}
          title="Inspect Top-10 Betweenness Centrality & Louvain Modularity Q"
        >
          <BarChart3 size={15} />
          <span>ML Metrics</span>
        </button>

        <button
          type="button"
          className="reset-demo-btn"
          onClick={onResetDemo}
          disabled={resetBusy}
          title="Reset Neo4j graph state to Act 1 broken-chain baseline"
        >
          {resetBusy ? (
            <Loader2 size={13} className="spin-icon" />
          ) : (
            <RotateCcw size={13} />
          )}
          <span>Reset Demo</span>
        </button>
      </div>
    </header>
  );
};
