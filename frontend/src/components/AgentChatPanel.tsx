import React, { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  Bot,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Crosshair,
  Loader2,
  Send,
  Sparkles,
  Terminal,
  User,
} from 'lucide-react';
import type {
  RetrievalMode,
  RetrievedRegulationItem,
  SceneType,
} from '../services/api';

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  status?: 'PATH_TERMINATED' | 'RESOLVED';
  citedNodeIds?: string[];
  citedRegulationIds?: string[];
  retrievedRegulations?: RetrievedRegulationItem[];
  cypherExecuted?: string | null;
  mode?: RetrievalMode;
  badgeLabel?: string;
}

interface AgentChatPanelProps {
  scene: SceneType;
  messages: ChatMessage[];
  isLoading: boolean;
  retrievalMode: RetrievalMode;
  onModeChange: (mode: RetrievalMode) => void;
  onSendQuery: (query: string) => void;
  onFocusNode: (nodeId: string) => void;
}

// 各場景專屬 Demo 英文快捷提問清單
const SCENE_QUICK_PROMPTS: Record<SceneType, string[]> = {
  command: ['Trace downstream funds and beneficial owner of OPEX-704'],
  offshore: ['Identify all entities registered in HighRiskJurisdiction'],
  audit: ['Summarize the insider override and all parallel syndicates'],
};

const MASTERMIND_OR_ONTOLOGY_PREFIXES = ['PER_', 'CLS_', 'TRUST_', 'ADM_'];

function isPurplePill(nodeId: string): boolean {
  return MASTERMIND_OR_ONTOLOGY_PREFIXES.some((prefix) => nodeId.startsWith(prefix));
}

export const AgentChatPanel: React.FC<AgentChatPanelProps> = ({
  scene,
  messages,
  isLoading,
  retrievalMode,
  onModeChange,
  onSendQuery,
  onFocusNode,
}) => {
  const [inputValue, setInputValue] = useState('');
  const [expandedCypherIds, setExpandedCypherIds] = useState<Record<string, boolean>>({});
  const scrollEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = inputValue.trim();
    if (!trimmed || isLoading) return;
    onSendQuery(trimmed);
    setInputValue('');
  };

  const toggleCypher = (msgId: string) => {
    setExpandedCypherIds((prev) => ({ ...prev, [msgId]: !prev[msgId] }));
  };

  const quickPrompts = SCENE_QUICK_PROMPTS[scene];

  return (
    <aside className="agent-panel">
      {/* 面板頂部標題與檢索模式切換 */}
      <div className="agent-panel-header">
        <div className="agent-title-group">
          <div className="agent-icon-badge">
            <Bot size={16} />
          </div>
          <div>
            <div className="agent-title">ARGUS GRAPH-RAG AGENT</div>
            <div className="agent-subtitle">Neo4j Traversal + FATF Vector Retrieval</div>
          </div>
        </div>

        <div className="mode-toggle" role="group" aria-label="Retrieval mode">
          <button
            type="button"
            className={retrievalMode === 'graphrag' ? 'active' : ''}
            onClick={() => onModeChange('graphrag')}
            title="GraphRAG: Vector + Multi-Hop Ontology Cypher"
          >
            GraphRAG
          </button>
          <button
            type="button"
            className={retrievalMode === 'traditional_rag' ? 'active' : ''}
            onClick={() => onModeChange('traditional_rag')}
            title="Traditional Flat-Chunk Vector RAG Baseline"
          >
            Flat RAG
          </button>
        </div>
      </div>

      {/* 對話歷史捲動區域 */}
      <div className="agent-messages">
        {messages.length === 0 && (
          <div className="agent-empty-state">
            <Sparkles size={22} className="text-cyan" />
            <h4>Forensic Copilot Ready</h4>
            <p>
              Query the knowledge graph using natural language or trigger a scene-calibrated
              investigation prompt below.
            </p>
          </div>
        )}

        {messages.map((msg) => (
          <div key={msg.id} className={`chat-bubble ${msg.role}`}>
            <div className="chat-meta">
              <span className="chat-sender">
                {msg.role === 'user' ? (
                  <>
                    <User size={12} /> INVESTIGATOR
                  </>
                ) : (
                  <>
                    <Bot size={12} /> {msg.badgeLabel ?? 'ARGUS AGENT'}
                  </>
                )}
              </span>
              <span className="chat-time">{msg.timestamp}</span>
            </div>

            {/* 狀態橫幅：PATH_TERMINATED 琥珀色警告 / RESOLVED 翠綠色驗證徽章 */}
            {msg.role === 'assistant' && msg.status === 'PATH_TERMINATED' && (
              <div className="status-banner terminated">
                <AlertTriangle size={14} />
                <span>PATH_TERMINATED // 0 Downstream Neighbors</span>
              </div>
            )}

            {msg.role === 'assistant' && msg.status === 'RESOLVED' && (
              <div className="status-banner resolved">
                <CheckCircle2 size={14} />
                <span>EVIDENCE CHAIN RESOLVED</span>
              </div>
            )}

            {/* 回應正文 */}
            <div className="chat-body">{msg.content}</div>

            {/* 可點擊節點引用膠囊（點擊即觸發 GraphCanvas 鏡頭聚焦與 2 秒脈衝高亮） */}
            {msg.citedNodeIds && msg.citedNodeIds.length > 0 && (
              <div className="citations-block">
                <div className="citations-label">
                  <Crosshair size={11} />
                  <span>CITED GRAPH ENTITIES (CLICK TO FOCUS)</span>
                </div>
                <div className="node-pill-list">
                  {msg.citedNodeIds.map((nodeId) => (
                    <button
                      key={nodeId}
                      type="button"
                      className={`node-pill ${isPurplePill(nodeId) ? 'purple' : 'cyan'}`}
                      onClick={() => onFocusNode(nodeId)}
                      title={`Focus camera on ${nodeId}`}
                    >
                      {nodeId}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* 檢索命中之 FATF 法規切片標籤 */}
            {msg.retrievedRegulations && msg.retrievedRegulations.length > 0 ? (
              <div className="citations-block">
                <div className="citations-label">
                  <BookOpen size={11} />
                  <span>RETRIEVED FATF REGULATIONS</span>
                </div>
                <div className="reg-chip-list">
                  {msg.retrievedRegulations.map((reg) => (
                    <div
                      key={reg.id}
                      className="reg-chip"
                      title={reg.excerpt || reg.title}
                    >
                      <span className="reg-code">{reg.code || reg.id}</span>
                      <span className="reg-title">{reg.title}</span>
                      <span className="reg-score">{(reg.score * 100).toFixed(0)}%</span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              msg.citedRegulationIds &&
              msg.citedRegulationIds.length > 0 && (
                <div className="citations-block">
                  <div className="citations-label">
                    <BookOpen size={11} />
                    <span>CITED FATF REGULATIONS</span>
                  </div>
                  <div className="reg-chip-list">
                    {msg.citedRegulationIds.map((regId) => (
                      <div key={regId} className="reg-chip compact">
                        <span className="reg-code">{regId}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )
            )}

            {/* 可折疊 Cypher 查詢診斷區塊 */}
            {msg.cypherExecuted && (
              <div className="cypher-accordion">
                <button
                  type="button"
                  className="cypher-toggle"
                  onClick={() => toggleCypher(msg.id)}
                >
                  <Terminal size={11} />
                  <span>Diagnostic Cypher Trace</span>
                  {expandedCypherIds[msg.id] ? (
                    <ChevronUp size={12} />
                  ) : (
                    <ChevronDown size={12} />
                  )}
                </button>
                {expandedCypherIds[msg.id] && (
                  <pre className="cypher-code">{msg.cypherExecuted}</pre>
                )}
              </div>
            )}
          </div>
        ))}

        {isLoading && (
          <div className="chat-bubble assistant loading-bubble">
            <Loader2 size={15} className="spin-icon text-cyan" />
            <span>Synthesizing Neo4j evidence &amp; FATF guidelines...</span>
          </div>
        )}

        <div ref={scrollEndRef} />
      </div>

      {/* 依場景切換之 Demo 快捷提問按鈕區 */}
      <div className="quick-prompts-bar">
        <div className="quick-prompts-label">SCENE QUICK QUERY</div>
        {quickPrompts.map((prompt) => (
          <button
            key={prompt}
            type="button"
            className="quick-prompt-btn"
            disabled={isLoading}
            onClick={() => onSendQuery(prompt)}
          >
            <Sparkles size={13} />
            <span>{prompt}</span>
          </button>
        ))}
      </div>

      {/* 自由文字提問輸入列 */}
      <form className="agent-input-form" onSubmit={handleSubmit}>
        <input
          type="text"
          className="agent-input"
          placeholder="Ask ARGUS about accounts, shells, or UBOs..."
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          disabled={isLoading}
        />
        <button
          type="submit"
          className="agent-send-btn"
          disabled={isLoading || !inputValue.trim()}
          aria-label="Send query"
        >
          <Send size={15} />
        </button>
      </form>
    </aside>
  );
};
