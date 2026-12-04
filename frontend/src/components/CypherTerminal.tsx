import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Keyboard,
  Loader2,
  Play,
  Terminal,
  Trash2,
  X,
} from 'lucide-react';
import {
  executeCypher,
  type CypherCanvasMode,
  type CypherExecuteResponse,
} from '../services/api';

interface CypherTerminalProps {
  isOpen: boolean;
  onClose: () => void;
  onExecuteSuccess: (response: CypherExecuteResponse, mode: CypherCanvasMode) => void;
}

interface ClueMacro {
  key: '1' | '2' | '3' | '4';
  label: string;
  shortcut: string;
  fullCypher: string;
  blankCypher: string;
  blankPlaceholderHint: string;
}

interface TelemetryEntry {
  id: string;
  timestamp: string;
  level: 'ok' | 'alert' | 'error' | 'info' | 'owl';
  message: string;
}

// 四組線索劇本 Cypher 範本（含完整版與 Interactive Blank Mode 留白版）
const CLUE_MACROS: ClueMacro[] = [
  {
    key: '1',
    label: '1. [Clue 1] Trace OPEX-704',
    shortcut: 'Alt+1',
    fullCypher: [
      '// Step 1: Trace downstream laundering path from OPEX-704',
      "MATCH p = (v:VendorEntity {id: 'OPEX-704'})-[:ROUTED_TO*1..3]->(target)",
      'RETURN p',
    ].join('\n'),
    blankCypher: [
      '// Step 1: Trace downstream laundering path from suspect vendor',
      "MATCH p = (v:VendorEntity {id: ''})-[:ROUTED_TO*1..3]->(target)",
      'RETURN p',
    ].join('\n'),
    blankPlaceholderHint: 'OPEX-704',
  },
  {
    key: '2',
    label: '2. [Clue 2] owl:sameAs Merge',
    shortcut: 'Alt+2',
    fullCypher: [
      '// Step 2: OWL owl:hasKey(hasTaxId) split-ledger unification',
      "WITH 'CY-884120' AS clueTaxId",
      'MATCH (f:FinancialEntity)-[p0:PAID_TO]->(v1:VendorEntity {taxId: clueTaxId})',
      'MATCH (v2:VendorEntity {taxId: clueTaxId})-[r0:ROUTED_TO]->(sh:ShellCompany)',
      'WHERE v1.id <> v2.id',
      'MERGE (v1)-[r:SAME_AS]->(v2)',
      "SET r.rule = 'owl:hasKey(hasTaxId)', r.inferredBy = 'OWL_SAME_AS', r.matchedKey = clueTaxId, r.confidence = 1.0",
      'WITH f, p0, v1, r, v2, r0, sh',
      'OPTIONAL MATCH p1 = (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)',
      'OPTIONAL MATCH p2 = (ubo:Person)-[:BENEFICIAL_OWNER_OF]->(tr)',
      'RETURN f, p0, v1, r, v2, r0, sh, p1, p2',
    ].join('\n'),
    blankCypher: [
      '// Step 2: OWL owl:hasKey(hasTaxId) split-ledger unification',
      "WITH '' AS clueTaxId",
      'MATCH (f:FinancialEntity)-[p0:PAID_TO]->(v1:VendorEntity {taxId: clueTaxId})',
      'MATCH (v2:VendorEntity {taxId: clueTaxId})-[r0:ROUTED_TO]->(sh:ShellCompany)',
      'WHERE v1.id <> v2.id',
      'MERGE (v1)-[r:SAME_AS]->(v2)',
      "SET r.rule = 'owl:hasKey(hasTaxId)', r.inferredBy = 'OWL_SAME_AS', r.matchedKey = clueTaxId, r.confidence = 1.0",
      'WITH f, p0, v1, r, v2, r0, sh',
      'OPTIONAL MATCH p1 = (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)',
      'OPTIONAL MATCH p2 = (ubo:Person)-[:BENEFICIAL_OWNER_OF]->(tr)',
      'RETURN f, p0, v1, r, v2, r0, sh, p1, p2',
    ].join('\n'),
    blankPlaceholderHint: 'CY-884120',
  },
  {
    key: '3',
    label: '3. [Clue 3] rdfs:subClassOf',
    shortcut: 'Alt+3',
    fullCypher: [
      '// Step 3: RDFS rdfs:subClassOf jurisdiction taxonomy inference',
      "WITH 'HighRiskJurisdiction' AS targetClass",
      'MATCH pTax = (sh:ShellCompany)-[:REGISTERED_IN]->(c:Country)-[:INSTANCE_OF]->(mid:OntologyClass)-[:SUBCLASS_OF*1..]->(root:OntologyClass {name: targetClass})',
      'SET sh.isInferredHighRisk = true',
      'MERGE (sh)-[rInf:INFERRED_HIGH_RISK]->(root)',
      "SET rInf.inferredBy = 'RDFS_SUBCLASS_OF', rInf.viaClass = mid.name, rInf.countryCode = c.code",
      'WITH pTax, sh, rInf, root',
      'OPTIONAL MATCH pTrust = (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)',
      'OPTIONAL MATCH pUbo = (ubo:Person)-[:BENEFICIAL_OWNER_OF]->(tr)',
      'OPTIONAL MATCH pInsider = (adm:InternalAccount)-[:EXEMPTED_RULE]->(v:VendorEntity)',
      'RETURN pTax, rInf, pTrust, pUbo, pInsider',
    ].join('\n'),
    blankCypher: [
      '// Step 3: RDFS rdfs:subClassOf jurisdiction taxonomy inference',
      "WITH '' AS targetClass",
      'MATCH pTax = (sh:ShellCompany)-[:REGISTERED_IN]->(c:Country)-[:INSTANCE_OF]->(mid:OntologyClass)-[:SUBCLASS_OF*1..]->(root:OntologyClass {name: targetClass})',
      'SET sh.isInferredHighRisk = true',
      'MERGE (sh)-[rInf:INFERRED_HIGH_RISK]->(root)',
      "SET rInf.inferredBy = 'RDFS_SUBCLASS_OF', rInf.viaClass = mid.name, rInf.countryCode = c.code",
      'WITH pTax, sh, rInf, root',
      'OPTIONAL MATCH pTrust = (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)',
      'OPTIONAL MATCH pUbo = (ubo:Person)-[:BENEFICIAL_OWNER_OF]->(tr)',
      'OPTIONAL MATCH pInsider = (adm:InternalAccount)-[:EXEMPTED_RULE]->(v:VendorEntity)',
      'RETURN pTax, rInf, pTrust, pUbo, pInsider',
    ].join('\n'),
    blankPlaceholderHint: 'HighRiskJurisdiction',
  },
  {
    key: '4',
    label: '4. [Act 3] Global Syndicate Scan',
    shortcut: 'Alt+4',
    fullCypher: [
      '// Act 3: Generalized Autonomous Syndicate Scan across Chains A / B / C',
      "MATCH (f:FinancialEntity {caseTag: 'PROJECT_BLACKBOX'})-[p0:PAID_TO]->(v1:VendorEntity)",
      'MATCH (v2:VendorEntity)-[r0:ROUTED_TO]->(sh:ShellCompany)',
      'WHERE v1.taxId IS NOT NULL AND v1.taxId = v2.taxId AND v1.id <> v2.id',
      'MERGE (v1)-[rSame:SAME_AS]->(v2)',
      "SET rSame.rule = 'owl:hasKey(hasTaxId)', rSame.inferredBy = 'OWL_SAME_AS', rSame.matchedKey = v1.taxId, rSame.confidence = 1.0",
      'WITH f, p0, v1, rSame, v2, r0, sh',
      'OPTIONAL MATCH pCountry = (sh)-[:REGISTERED_IN]->(c:Country)',
      'OPTIONAL MATCH pTrust = (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)',
      'OPTIONAL MATCH pUboTrust = (uboT:Person)-[:BENEFICIAL_OWNER_OF]->(tr)',
      'OPTIONAL MATCH pUboShell = (uboS:Person)-[:BENEFICIAL_OWNER_OF]->(sh)',
      'RETURN f, p0, v1, rSame, v2, r0, sh, pCountry, pTrust, pUboTrust, pUboShell',
    ].join('\n'),
    blankCypher: [
      '// Act 3: Generalized Autonomous Syndicate Scan across Chains A / B / C',
      "MATCH (f:FinancialEntity {caseTag: ''})-[p0:PAID_TO]->(v1:VendorEntity)",
      'MATCH (v2:VendorEntity)-[r0:ROUTED_TO]->(sh:ShellCompany)',
      'WHERE v1.taxId IS NOT NULL AND v1.taxId = v2.taxId AND v1.id <> v2.id',
      'MERGE (v1)-[rSame:SAME_AS]->(v2)',
      "SET rSame.rule = 'owl:hasKey(hasTaxId)', rSame.inferredBy = 'OWL_SAME_AS', rSame.matchedKey = v1.taxId, rSame.confidence = 1.0",
      'WITH f, p0, v1, rSame, v2, r0, sh',
      'OPTIONAL MATCH pCountry = (sh)-[:REGISTERED_IN]->(c:Country)',
      'OPTIONAL MATCH pTrust = (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)',
      'OPTIONAL MATCH pUboTrust = (uboT:Person)-[:BENEFICIAL_OWNER_OF]->(tr)',
      'OPTIONAL MATCH pUboShell = (uboS:Person)-[:BENEFICIAL_OWNER_OF]->(sh)',
      'RETURN f, p0, v1, rSame, v2, r0, sh, pCountry, pTrust, pUboTrust, pUboShell',
    ].join('\n'),
    blankPlaceholderHint: 'PROJECT_BLACKBOX',
  },
];

function nowStamp(): string {
  return new Date().toLocaleTimeString('en-US', {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

function classifyLogLevel(line: string): TelemetryEntry['level'] {
  if (line.startsWith('[ALERT]')) return 'alert';
  if (line.startsWith('[BLOCKED]') || line.startsWith('[ERROR]')) return 'error';
  if (line.startsWith('[OWL]') || line.startsWith('[RDFS]') || line.startsWith('[TARGET]')) {
    return 'owl';
  }
  if (line.startsWith('[OK]') || line.startsWith('[WRITE]')) return 'ok';
  return 'info';
}

export const CypherTerminal: React.FC<CypherTerminalProps> = ({
  isOpen,
  onClose,
  onExecuteSuccess,
}) => {
  const [cypher, setCypher] = useState<string>(CLUE_MACROS[0].fullCypher);
  const [expanded, setExpanded] = useState<boolean>(false);
  const [interactiveBlankMode, setInteractiveBlankMode] = useState<boolean>(false);
  const [activeMacroKey, setActiveMacroKey] = useState<string | null>('1');
  const [isTyping, setIsTyping] = useState<boolean>(false);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [lastAlertPulse, setLastAlertPulse] = useState<boolean>(false);
  const [telemetryLogs, setTelemetryLogs] = useState<TelemetryEntry[]>([
    {
      id: 'init-1',
      timestamp: nowStamp(),
      level: 'info',
      message: '[READY] ARGUS Live Cypher Forensic Console online // Neo4j 5.x Bolt link active',
    },
    {
      id: 'init-2',
      timestamp: nowStamp(),
      level: 'info',
      message: '[HINT] Select a Clue Macro (Alt+1..4) or press Cmd/Ctrl+Enter to execute',
    },
  ]);

  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const telemetryEndRef = useRef<HTMLDivElement | null>(null);
  const typewriterTimerRef = useRef<number | null>(null);

  const appendLogs = useCallback((lines: string[]) => {
    const stamp = nowStamp();
    const entries: TelemetryEntry[] = lines.map((line, idx) => ({
      id: `${Date.now()}-${idx}-${Math.random().toString(36).slice(2, 6)}`,
      timestamp: stamp,
      level: classifyLogLevel(line),
      message: line,
    }));
    setTelemetryLogs((prev) => [...prev.slice(-60), ...entries]);
  }, []);

  // 取消進行中的打字機動畫
  const stopTypewriter = useCallback(() => {
    if (typewriterTimerRef.current !== null) {
      window.clearInterval(typewriterTimerRef.current);
      typewriterTimerRef.current = null;
    }
    setIsTyping(false);
  }, []);

  useEffect(() => {
    return () => stopTypewriter();
  }, [stopTypewriter]);

  // 遙測日誌更新時自動捲動至底部
  useEffect(() => {
    telemetryEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [telemetryLogs]);

  // 觸發線索巨集並以打字機動畫（約 10ms / 字元）輸入至編輯區
  const triggerMacro = useCallback(
    (macro: ClueMacro) => {
      stopTypewriter();
      setActiveMacroKey(macro.key);
      const targetText = interactiveBlankMode ? macro.blankCypher : macro.fullCypher;
      setCypher('');
      setIsTyping(true);

      let index = 0;
      const chunkSize = 1;
      typewriterTimerRef.current = window.setInterval(() => {
        index += chunkSize;
        if (index >= targetText.length) {
          setCypher(targetText);
          stopTypewriter();

          // Interactive Blank Mode 開啟時，自動將游標對焦於留白引號 '' 內方便現場敲入線索
          window.requestAnimationFrame(() => {
            const el = textareaRef.current;
            if (!el) return;
            el.focus();
            if (interactiveBlankMode) {
              const blankIdx = targetText.indexOf("''");
              if (blankIdx !== -1) {
                el.setSelectionRange(blankIdx + 1, blankIdx + 1);
              }
            }
          });
        } else {
          setCypher(targetText.slice(0, index));
        }
      }, 10);

      if (interactiveBlankMode) {
        appendLogs([
          `[MACRO] Loaded ${macro.label} (Interactive Blank Mode — enter '${macro.blankPlaceholderHint}' inside quotes)`,
        ]);
      } else {
        appendLogs([`[MACRO] Loaded ${macro.label} (${macro.shortcut})`]);
      }
    },
    [appendLogs, interactiveBlankMode, stopTypewriter],
  );

  // 執行 Cypher 語法並回報即時遙測日誌
  const handleRunCypher = useCallback(async () => {
    const trimmed = cypher.trim();
    if (!trimmed || isRunning) return;

    stopTypewriter();
    setIsRunning(true);
    setLastAlertPulse(false);

    try {
      const mode: CypherCanvasMode = 'merge';
      const res = await executeCypher(trimmed, mode);
      appendLogs(res.logs);
      if (res.recordCount === 0 || res.status === 'PATH_TERMINATED') {
        setLastAlertPulse(true);
        window.setTimeout(() => setLastAlertPulse(false), 3200);
      }
      onExecuteSuccess(res, mode);
    } catch (err) {
      const errMsg = err instanceof Error ? err.message : 'Cypher execution failed.';
      const prefix = errMsg.includes('Blocked unsafe') ? '[BLOCKED]' : '[ERROR]';
      appendLogs([`${prefix} ${errMsg}`]);
    } finally {
      setIsRunning(false);
    }
  }, [appendLogs, cypher, isRunning, onExecuteSuccess, stopTypewriter]);

  // 綁定全域快捷鍵 Alt+1 ~ Alt+4（僅於終端機開啟時生效）
  useEffect(() => {
    if (!isOpen) return;

    const handleGlobalKeyDown = (e: KeyboardEvent) => {
      if (e.altKey && !e.ctrlKey && !e.metaKey && ['1', '2', '3', '4'].includes(e.key)) {
        const found = CLUE_MACROS.find((m) => m.key === e.key);
        if (found) {
          e.preventDefault();
          triggerMacro(found);
        }
      }
    };

    window.addEventListener('keydown', handleGlobalKeyDown);
    return () => window.removeEventListener('keydown', handleGlobalKeyDown);
  }, [isOpen, triggerMacro]);

  // 編輯區支援 Cmd+Enter（macOS）或 Ctrl+Enter 立即執行
  const handleEditorKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
      e.preventDefault();
      void handleRunCypher();
    }
  };

  if (!isOpen) return null;

  return (
    <section
      className={`cypher-terminal-drawer ${expanded ? 'expanded' : ''} ${
        lastAlertPulse ? 'alert-flash' : ''
      }`}
      aria-label="Live Cypher Forensic Terminal"
    >
      {/* 終端機頂部標題列：提示符、Interactive Blank Mode 開關、高度切換與關閉 */}
      <div className="terminal-header">
        <div className="terminal-title-group">
          <Terminal size={14} className="text-cyan" />
          <span className="terminal-prompt mono">argus@neo4j-5x:~$</span>
          <span className="terminal-badge mono">LIVE CYPHER FORENSIC CONSOLE</span>
          <span className="terminal-mode-pill mono">CANVAS: MERGE</span>
        </div>

        <div className="terminal-controls">
          <label
            className={`blank-mode-toggle ${interactiveBlankMode ? 'on' : ''}`}
            title="Leave key clue value blank inside quotes and auto-focus cursor for live presentation typing"
          >
            <input
              type="checkbox"
              checked={interactiveBlankMode}
              onChange={(e) => setInteractiveBlankMode(e.target.checked)}
            />
            <Keyboard size={12} />
            <span>Interactive Blank Mode</span>
          </label>

          <button
            type="button"
            className="terminal-icon-btn"
            onClick={() => setExpanded((v) => !v)}
            title={expanded ? 'Restore half-height console' : 'Expand console height'}
            aria-label={expanded ? 'Restore console height' : 'Expand console height'}
          >
            {expanded ? <ChevronDown size={15} /> : <ChevronUp size={15} />}
          </button>

          <button
            type="button"
            className="terminal-icon-btn"
            onClick={onClose}
            title="Close Cypher Console"
            aria-label="Close Cypher Console"
          >
            <X size={15} />
          </button>
        </div>
      </div>

      {/* 四顆線索劇本快捷鍵膠囊（Alt+1 ~ Alt+4） */}
      <div className="terminal-macro-bar">
        <span className="macro-bar-label mono">CLUE MACROS:</span>
        <div className="macro-chips">
          {CLUE_MACROS.map((macro) => (
            <button
              key={macro.key}
              type="button"
              className={`macro-chip mono ${activeMacroKey === macro.key ? 'active' : ''}`}
              onClick={() => triggerMacro(macro)}
              title={`Load ${macro.label} (${macro.shortcut})`}
            >
              <span>{macro.label}</span>
              <kbd className="macro-kbd">{macro.shortcut}</kbd>
            </button>
          ))}
        </div>
      </div>

      {/* 主體：左側 Cypher 編輯器 + 右側即時遙測日誌 */}
      <div className="terminal-body">
        {/* 左側 Cypher 輸入區與執行列 */}
        <div className="terminal-editor-pane">
          <div className="editor-prompt-row mono">
            <span className="prompt-user">argus@neo4j-5x</span>
            <span className="prompt-sep">:</span>
            <span className="prompt-path">~/blackbox</span>
            <span className="prompt-dollar">$</span>
            <span className="prompt-cursor" />
            {isTyping && <span className="typing-indicator">TYPEWRITER STREAMING...</span>}
          </div>

          <textarea
            ref={textareaRef}
            className="cypher-textarea mono"
            value={cypher}
            onChange={(e) => {
              if (isTyping) stopTypewriter();
              setCypher(e.target.value);
            }}
            onKeyDown={handleEditorKeyDown}
            spellCheck={false}
            placeholder="MATCH (n) RETURN n LIMIT 25"
            aria-label="Cypher query editor"
          />

          <div className="terminal-editor-footer">
            <span className="editor-shortcut-hint mono">
              Press <kbd>⌘/Ctrl + Enter</kbd> to execute • Safety Guardrail Active
            </span>
            <button
              type="button"
              className="run-cypher-btn mono"
              onClick={() => void handleRunCypher()}
              disabled={isRunning || !cypher.trim()}
            >
              {isRunning ? (
                <>
                  <Loader2 size={13} className="spin-icon" />
                  <span>EXECUTING...</span>
                </>
              ) : (
                <>
                  <Play size={13} />
                  <span>RUN CYPHER</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* 右側即時遙測日誌面板 */}
        <div className="terminal-telemetry-pane">
          <div className="telemetry-header">
            <span className="telemetry-title mono">
              {lastAlertPulse && <AlertTriangle size={12} className="text-amber pulse-icon" />}
              TELEMETRY OUTPUT
            </span>
            <button
              type="button"
              className="telemetry-clear-btn mono"
              onClick={() => setTelemetryLogs([])}
              title="Clear telemetry output"
            >
              <Trash2 size={11} />
              <span>CLEAR</span>
            </button>
          </div>

          <div className="telemetry-log-list mono">
            {telemetryLogs.length === 0 ? (
              <div className="telemetry-empty">Awaiting Cypher execution telemetry...</div>
            ) : (
              telemetryLogs.map((entry) => (
                <div key={entry.id} className={`telemetry-line level-${entry.level}`}>
                  <span className="telemetry-ts">[{entry.timestamp}]</span>
                  <span className="telemetry-msg">{entry.message}</span>
                </div>
              ))
            )}
            <div ref={telemetryEndRef} />
          </div>
        </div>
      </div>
    </section>
  );
};
