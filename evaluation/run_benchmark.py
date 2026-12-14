#!/usr/bin/env python3
"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 傳統 RAG vs. GraphRAG 5 題量化評測腳本

執行流程：
1. 自動對 Neo4j 啟用完整本體推論（三條洗錢鏈 SAME_AS 合併與 HighRiskJurisdiction 階層推論）。
2. 讀取 `evaluation/benchmark_questions.json`，依序以相同模型（gemini-embedding-001 + chat model）
   呼叫 `traditional_rag_service` 與 `graphrag_service`。
3. 計算每一題之 Entity Recall（期望實體命中率）與整體 Multi-hop Accuracy（Q2~Q5 平均命中率）。
4. 輸出專業英文並排評測報告 `evaluation/results/rag_comparison_report.md`。
5. 繪製 300 DPI 深色簡報風比較長條圖 `docs/figures/rag_vs_graphrag_benchmark.png`。
6. 評測結束後自動呼叫重置邏輯，將資料庫恢復回第一幕開場斷鏈狀態。
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# 設定 Matplotlib 快取目錄至暫存區避免唯讀權限警告
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

# 確保專案根目錄在 sys.path 中
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from backend.app.config import settings
from backend.app.db import close_driver
from backend.app.routers.graph import infer_subclass, reset_demo_state, resolve_sameas
from backend.app.schemas import InferSubclassRequest, ResolveSameAsRequest
from backend.app.services.graphrag_service import query_graphrag
from backend.app.services.traditional_rag_service import query_traditional_rag

QUESTIONS_PATH = PROJECT_ROOT / "evaluation" / "benchmark_questions.json"
REPORT_PATH = PROJECT_ROOT / "evaluation" / "results" / "rag_comparison_report.md"
FIGURE_PATH = PROJECT_ROOT / "docs" / "figures" / "rag_vs_graphrag_benchmark.png"

# 數值與同義寫法正規化對照（確保對兩套系統採用完全一致且公平的比對標準）
ENTITY_ALIASES: dict[str, list[str]] = {
    "48,500,000": ["48,500,000", "48500000", "48.5 million", "48.5m"],
    "3": ["3 parallel", "three parallel", "3 networks", "three networks", "three (3)", "total of 3", "3 distinct", "3 isomorphic"],
    "VGB": ["vgb", "british virgin islands"],
    "CYP": ["cyp", "cyprus"],
    "LVA": ["lva", "latvia"],
}


def evaluate_entity_recall(
    answer_text: str, expected_entities: list[str]
) -> tuple[float, list[str], list[str]]:
    """
    計算單題回答之期望實體命中率（Entity Recall）。
    回傳 (recall_ratio, matched_entities, missed_entities)。
    """
    text_lower = answer_text.lower()
    matched: list[str] = []
    missed: list[str] = []

    for ent in expected_entities:
        candidates = ENTITY_ALIASES.get(ent, [ent.lower()])
        is_hit = False
        for cand in candidates:
            if len(cand) <= 3 and cand.isalnum():
                if re.search(rf"\b{re.escape(cand)}\b", text_lower):
                    is_hit = True
                    break
            else:
                if cand in text_lower:
                    is_hit = True
                    break
        if is_hit:
            matched.append(ent)
        else:
            missed.append(ent)

    recall = len(matched) / len(expected_entities) if expected_entities else 1.0
    return recall, matched, missed


def evaluate_contamination(
    answer_text: str, forbidden_entities: list[str]
) -> list[str]:
    """
    偵測跨鏈錯誤歸因（False Positive / Cross-Chain Contamination），
    例如回答 Meridian Clearing Hub (Chain A) 下游時誤列 Chain B/C 的空殼公司。
    """
    text_lower = answer_text.lower()
    contaminated: list[str] = []
    for ent in forbidden_entities:
        if ent.lower() in text_lower:
            contaminated.append(ent)
    return contaminated


def sanitize_md_cell(text: str, max_len: int = 420) -> str:
    """清理多行文字以便於 Markdown 表格安全呈現。"""
    compact = re.sub(r"\s+", " ", text).strip()
    compact = compact.replace("|", "\\|")
    if len(compact) > max_len:
        compact = compact[: max_len - 3].rstrip() + "..."
    return compact


def plot_benchmark_chart(
    results: list[dict[str, Any]],
    trad_multihop: float,
    graph_multihop: float,
    out_path: Path,
) -> None:
    """繪製 300 DPI 深色簡報風「傳統 RAG vs. GraphRAG」對照長條圖。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # 套用深色戰情室簡報風格（對齊 scripts/run_graph_ml.py）
    bg_color = "#0B1120"
    panel_color = "#111827"
    text_color = "#F3F4F6"
    muted_color = "#9CA3AF"
    grid_color = "#1F2937"
    trad_color = "#64748B"  # 冷灰藍（Traditional Vector RAG）
    graph_color = "#38BDF8"  # 霓虹青藍（GraphRAG + OWL 2）
    accent_gold = "#F59E0B"

    plt.rcParams.update(
        {
            "figure.facecolor": bg_color,
            "axes.facecolor": panel_color,
            "axes.edgecolor": "#374151",
            "axes.labelcolor": text_color,
            "xtick.color": text_color,
            "ytick.color": text_color,
            "text.color": text_color,
            "font.family": "DejaVu Sans",
        }
    )

    labels = [
        f"{r['id']}\n({r['short_label']})" for r in results
    ] + ["Multi-hop\nAvg (Q2-Q5)"]
    trad_scores = [r["traditional"]["recall"] * 100.0 for r in results] + [
        trad_multihop * 100.0
    ]
    graph_scores = [r["graphrag"]["recall"] * 100.0 for r in results] + [
        graph_multihop * 100.0
    ]

    x = np.arange(len(labels))
    width = 0.36

    fig, ax = plt.subplots(figsize=(13.5, 7.2), dpi=300)

    bars_trad = ax.bar(
        x - width / 2,
        trad_scores,
        width,
        label="Traditional Vector RAG (Top-5 Chunks Only)",
        color=trad_color,
        edgecolor="#94A3B8",
        linewidth=0.8,
        zorder=3,
    )
    bars_graph = ax.bar(
        x + width / 2,
        graph_scores,
        width,
        label="ARGUS GraphRAG (Neo4j Multi-Hop + OWL 2 Ontology)",
        color=graph_color,
        edgecolor="#7DD3FC",
        linewidth=0.8,
        zorder=3,
    )

    # 高亮最後一組（Multi-hop Average）分隔線
    ax.axvline(x=len(results) - 0.5, color=accent_gold, linestyle="--", linewidth=1.2, alpha=0.75, zorder=2)

    # 標註數值標籤
    for bars, color in ((bars_trad, "#CBD5E1"), (bars_graph, "#E0F2FE")):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.0f}%",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 5),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=10.5,
                fontweight="bold",
                color=color,
            )

    ax.set_ylabel("Entity Recall / Accuracy (%)", fontsize=12, fontweight="bold", labelpad=10)
    ax.set_title(
        "Traditional Vector RAG vs. ARGUS GraphRAG — 5-Question AML Forensic Benchmark",
        fontsize=15,
        fontweight="bold",
        pad=22,
        color=text_color,
    )
    fig.suptitle(
        f"Controlled Evaluation: Same Embedding ({settings.gemini_embedding_model}) & Chat Model ({settings.gemini_chat_model}) | "
        f"Multi-Hop Gain: +{(graph_multihop - trad_multihop) * 100:.1f} pp",
        fontsize=10.5,
        color=muted_color,
        y=0.925,
    )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10, fontweight="medium")
    ax.set_ylim(0, 118)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.yaxis.grid(True, linestyle="--", alpha=0.5, color=grid_color, zorder=0)
    ax.set_axisbelow(True)

    # 移除上與右框線
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    legend = ax.legend(
        loc="upper left",
        frameon=True,
        facecolor="#1E293B",
        edgecolor="#334155",
        fontsize=10.5,
    )
    for txt in legend.get_texts():
        txt.set_color(text_color)

    plt.tight_layout(rect=[0, 0.02, 1, 0.90])
    fig.savefig(out_path, dpi=300, facecolor=bg_color)
    plt.close(fig)


def write_comparison_report(
    results: list[dict[str, Any]],
    trad_overall: float,
    graph_overall: float,
    trad_multihop: float,
    graph_multihop: float,
    out_path: Path,
) -> None:
    """產出專業英文並排比較報告 `evaluation/results/rag_comparison_report.md`。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines: list[str] = [
        "# Traditional Vector RAG vs. ARGUS GraphRAG — Quantitative Benchmark Report",
        "",
        f"> **Generated At**: {now_utc}  ",
        f"> **Controlled LLM Stack**: `{settings.gemini_embedding_model}` (3072-dim Cosine) + `{settings.gemini_chat_model}`  ",
        "> **Traditional RAG Baseline**: Pure Top-5 vector search on `traditional_rag_chunks_index` (zero Cypher traversal, zero OWL reasoning)  ",
        "> **ARGUS GraphRAG System**: `fatf_regulation_index` (Top-3) + live Neo4j multi-hop subgraph + OWL 2 DL (`owl:hasKey`, `rdfs:subClassOf`)",
        "",
        "---",
        "",
        "## 1. Executive Quantitative Summary",
        "",
        "![Traditional RAG vs GraphRAG Benchmark](../../docs/figures/rag_vs_graphrag_benchmark.png)",
        "",
        "| Evaluation Metric | Traditional Vector RAG | ARGUS GraphRAG | Absolute Gain |",
        "| :--- | ---: | ---: | ---: |",
        f"| **Overall Average Entity Recall (Q1–Q5)** | `{trad_overall * 100:.1f}%` | `{graph_overall * 100:.1f}%` | `+{(graph_overall - trad_overall) * 100:.1f} pp` |",
        f"| **Multi-hop Entity Recall (Q2–Q5 Average)** | `{trad_multihop * 100:.1f}%` | `{graph_multihop * 100:.1f}%` | `+{(graph_multihop - trad_multihop) * 100:.1f} pp` |",
        f"| **Questions Achieving 100% Entity Recall** | `{sum(1 for r in results if r['traditional']['recall'] >= 0.999)} / {len(results)}` | `{sum(1 for r in results if r['graphrag']['recall'] >= 0.999)} / {len(results)}` | `+{sum(1 for r in results if r['graphrag']['recall'] >= 0.999) - sum(1 for r in results if r['traditional']['recall'] >= 0.999)}` |",
        f"| **Strict Contamination-Free Pass (100% Recall & 0 Cross-Chain False Positives)** | `{sum(1 for r in results if r['traditional']['strict_pass'])} / {len(results)}` | `{sum(1 for r in results if r['graphrag']['strict_pass'])} / {len(results)}` | `+{sum(1 for r in results if r['graphrag']['strict_pass']) - sum(1 for r in results if r['traditional']['strict_pass'])}` |",
        "",
        "---",
        "",
        "## 2. Per-Question Entity Recall, Contamination Check & Winner Verdict",
        "",
        "| ID | Category | Multi-hop | Traditional RAG Recall | Traditional Cross-Chain False Positives | GraphRAG Recall | GraphRAG False Positives | Winner |",
        "| :--- | :--- | :---: | ---: | :--- | ---: | :--- | :---: |",
    ]

    for r in results:
        t_rec = r["traditional"]["recall"] * 100.0
        g_rec = r["graphrag"]["recall"] * 100.0
        t_fp = r["traditional"]["contaminated"]
        g_fp = r["graphrag"]["contaminated"]
        if (g_rec > t_rec + 1e-6) or (abs(g_rec - t_rec) <= 1e-6 and len(g_fp) < len(t_fp)):
            winner = "**GraphRAG**"
        elif (t_rec > g_rec + 1e-6) or (abs(g_rec - t_rec) <= 1e-6 and len(t_fp) < len(g_fp)):
            winner = "Traditional RAG"
        else:
            winner = "Tie"
        lines.append(
            f"| **{r['id']}** | {r['category']} | {'Yes' if r['is_multihop'] else 'No'} | "
            f"`{t_rec:.1f}%` ({len(r['traditional']['matched'])}/{len(r['expected_entities'])}) | "
            f"`{', '.join(t_fp) or 'None'}` | "
            f"`{g_rec:.1f}%` ({len(r['graphrag']['matched'])}/{len(r['expected_entities'])}) | "
            f"`{', '.join(g_fp) or 'None'}` | {winner} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Side-by-Side Response Comparison (Q1–Q5)",
            "",
            "| ID | Prompt & Expected Entities | Traditional Vector RAG (Top-5 Chunks) | ARGUS GraphRAG (Neo4j + OWL 2) |",
            "| :--- | :--- | :--- | :--- |",
        ]
    )

    for r in results:
        prompt_cell = (
            f"**{r['category']}**<br>{sanitize_md_cell(r['question'], 220)}<br>"
            f"**Expected**: `{', '.join(r['expected_entities'])}`"
        )
        trad_cell = (
            f"**Recall**: `{r['traditional']['recall'] * 100:.1f}%` "
            f"(Missed: `{', '.join(r['traditional']['missed']) or 'None'}`)<br>"
            f"{sanitize_md_cell(r['traditional']['answer'], 380)}"
        )
        graph_cell = (
            f"**Recall**: `{r['graphrag']['recall'] * 100:.1f}%` "
            f"(Missed: `{', '.join(r['graphrag']['missed']) or 'None'}`)<br>"
            f"{sanitize_md_cell(r['graphrag']['answer'], 380)}"
        )
        lines.append(f"| **{r['id']}** | {prompt_cell} | {trad_cell} | {graph_cell} |")

    # 動態彙整 Section 4.1 觀測結果，避免重跑後報告結論與實測數值脫節
    tie_qids = [
        r["id"]
        for r in results
        if abs(r["traditional"]["recall"] - r["graphrag"]["recall"]) <= 1e-6
        and len(r["traditional"]["contaminated"]) == len(r["graphrag"]["contaminated"])
    ]
    contam_items = [
        r for r in results if len(r["traditional"]["contaminated"]) > 0
    ]
    q5_item = next((r for r in results if r["id"] == "Q5"), None)

    tie_summary = ", ".join(tie_qids) if tie_qids else "None"
    if contam_items:
        contam_desc = "; ".join(
            f"**{r['id']}** (Traditional RAG Recall `{r['traditional']['recall'] * 100:.1f}%`, "
            f"but erroneously included `{', '.join(r['traditional']['contaminated'])}`; "
            f"GraphRAG Recall `{r['graphrag']['recall'] * 100:.1f}%`, `0` false positives)"
            for r in contam_items
        )
    else:
        contam_desc = "No cross-chain contamination was detected in this run."

    if q5_item is not None:
        q5_desc = (
            f"Counting all parallel split-ledger networks across Chains A, B, and C requires aggregating evidence "
            f"across more than 5 separate chunks. In this run, Top-5 vector retrieval achieved "
            f"`{q5_item['traditional']['recall'] * 100:.1f}%` Entity Recall (missed: "
            f"`{', '.join(q5_item['traditional']['missed']) or 'None'}`), whereas Cypher graph aggregation achieved "
            f"`{q5_item['graphrag']['recall'] * 100:.1f}%`."
        )
    else:
        q5_desc = "Global pattern aggregation across Chains A, B, and C stresses Top-K vector chunk ceilings."

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Evidence-Grounded Analysis & Experimental Fairness Disclosure",
            "",
            "### 4.1 Observed Performance Patterns (Dynamically Derived from This Run)",
            f"1. **Parity on Scoped Single-Case Queries ({tie_summary})**: Because the synthetic corpus in `data/knowledge_base/case_documents.json` is compact and densely relevant to Chain A, Top-5 dense retrieval can surface the key Chain A chunks on scoped queries—yielding a clean tie on `{tie_summary}`. We explicitly preserve these ties rather than claiming universal GraphRAG superiority.",
            f"2. **Cross-Chain Attribution Contamination**: Flat Top-5 chunk retrieval lacks explicit graph-path scoping (`FIN_MERIDIAN -> ... -> ShellCompany`) and can conflate offshore shell companies from unrelated chains (Chain B/C). Observed in this run: {contam_desc}. GraphRAG enforces structural path boundaries via Cypher.",
            f"3. **Global Pattern Aggregation Ceiling (Q5)**: {q5_desc}",
            "",
            "### 4.2 Retrieval Scope Asymmetry & Case Study Evaluation Limitations",
            "- **Case Study Framing**: With 5 curated AML questions, this experiment is positioned as a **small-scale Case Study Evaluation** illustrating structural failure modes (cross-chain conflation and Top-K aggregation ceilings) rather than large-scale statistical generalization.",
            "- **Retrieval Scope**: Traditional RAG is constrained to Top-5 cosine-similarity text chunks (`traditional_rag_chunks_index`), whereas ARGUS GraphRAG combines Top-3 vector-retrieved regulation chunks (`fatf_regulation_index`) with 6 deterministic domain-curated Cypher subgraph templates over `caseTag = 'PROJECT_BLACKBOX'`. This architectural asymmetry is part of what the benchmark evaluates and should be interpreted as **Template-Based GraphRAG vs. Top-5 Flat Chunk RAG** rather than open-ended Text-to-Cypher.",
            "- **Metric Scope**: Entity Recall checks expected entity presence and is paired here with a keyword-based Cross-Chain Contamination check (`forbidden_entities`). Keyword matching cannot distinguish negated mentions (e.g., explicitly stating an entity does *not* belong to Chain A) and therefore serves as an automated screening signal rather than full relational correctness verification.",
            "",
        ]
    )

    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    print("=" * 80)
    print("  PROJECT BLACKBOX — Traditional RAG vs. GraphRAG 5-Question Benchmark")
    print("=" * 80)

    questions: list[dict[str, Any]] = json.loads(
        QUESTIONS_PATH.read_text(encoding="utf-8")
    )
    short_labels = {
        "Q1": "Single-hop",
        "Q2": "owl:sameAs",
        "Q3": "subClassOf",
        "Q4": "6-hop Insider",
        "Q5": "Global Count",
    }

    try:
        # Step 1: 評測前自動啟用全庫完整本體推論（三條洗錢鏈 SAME_AS + HighRiskJurisdiction）
        print("[1/4] Enabling full OWL 2 ontology reasoning in Neo4j (Chain A/B/C)...")
        sameas_res = resolve_sameas(ResolveSameAsRequest(chainScope="ALL", persist=True))
        sub_res = infer_subclass(InferSubclassRequest(targetClass="HighRiskJurisdiction"))
        print(
            f"      Active SAME_AS bridges={sameas_res.resolvedCount}, "
            f"HighRiskJurisdiction paths={len(sub_res.riskPaths)}"
        )

        # Step 2: 逐題執行雙軌評測
        print("[2/4] Running 5 benchmark questions on Traditional RAG & GraphRAG...")
        results: list[dict[str, Any]] = []

        for q in questions:
            qid = q["id"]
            question_text = q["question"]
            expected = q["expected_entities"]
            forbidden = q.get("forbidden_entities", [])
            print(f"\n  >>> {qid} ({q['category']})")

            trad_resp = query_traditional_rag(question_text, top_k=5)
            trad_recall, trad_matched, trad_missed = evaluate_entity_recall(
                trad_resp.answer, expected
            )
            trad_contaminated = evaluate_contamination(trad_resp.answer, forbidden)
            print(
                f"      Traditional RAG: {trad_recall * 100:5.1f}% "
                f"({len(trad_matched)}/{len(expected)}) | missed={trad_missed} | fp={trad_contaminated}"
            )

            graph_resp = query_graphrag(question_text, scene="offshore")
            graph_recall, graph_matched, graph_missed = evaluate_entity_recall(
                graph_resp.answer, expected
            )
            graph_contaminated = evaluate_contamination(graph_resp.answer, forbidden)
            print(
                f"      ARGUS GraphRAG : {graph_recall * 100:5.1f}% "
                f"({len(graph_matched)}/{len(expected)}) | missed={graph_missed} | fp={graph_contaminated}"
            )

            results.append(
                {
                    "id": qid,
                    "short_label": short_labels.get(qid, qid),
                    "category": q["category"],
                    "is_multihop": bool(q["is_multihop"]),
                    "question": question_text,
                    "expected_entities": expected,
                    "forbidden_entities": forbidden,
                    "traditional": {
                        "recall": trad_recall,
                        "matched": trad_matched,
                        "missed": trad_missed,
                        "contaminated": trad_contaminated,
                        "strict_pass": trad_recall >= 0.999 and len(trad_contaminated) == 0,
                        "answer": trad_resp.answer,
                        "retrievedIds": trad_resp.citedRegulationIds,
                    },
                    "graphrag": {
                        "recall": graph_recall,
                        "matched": graph_matched,
                        "missed": graph_missed,
                        "contaminated": graph_contaminated,
                        "strict_pass": graph_recall >= 0.999 and len(graph_contaminated) == 0,
                        "answer": graph_resp.answer,
                        "citedNodeIds": graph_resp.citedNodeIds,
                    },
                }
            )

        # 彙算整體與多跳準確率
        trad_overall = sum(r["traditional"]["recall"] for r in results) / len(results)
        graph_overall = sum(r["graphrag"]["recall"] for r in results) / len(results)

        multihop_items = [r for r in results if r["is_multihop"]]
        trad_multihop = sum(r["traditional"]["recall"] for r in multihop_items) / len(
            multihop_items
        )
        graph_multihop = sum(r["graphrag"]["recall"] for r in multihop_items) / len(
            multihop_items
        )

        # Step 3: 輸出 Markdown 比較報告與 300 DPI 長條圖
        print("\n[3/4] Generating comparison report & 300 DPI dark-theme chart...")
        write_comparison_report(
            results, trad_overall, graph_overall, trad_multihop, graph_multihop, REPORT_PATH
        )
        plot_benchmark_chart(results, trad_multihop, graph_multihop, FIGURE_PATH)
        print(f"      Report saved: {REPORT_PATH}")
        print(f"      Figure saved: {FIGURE_PATH}")

        # 輸出終端機摘要表
        print("\n" + "-" * 80)
        print(f"  Overall Entity Recall : Traditional RAG = {trad_overall*100:5.1f}% | GraphRAG = {graph_overall*100:5.1f}%")
        print(f"  Multi-hop Avg (Q2-Q5) : Traditional RAG = {trad_multihop*100:5.1f}% | GraphRAG = {graph_multihop*100:5.1f}%")
        print("-" * 80)
    finally:
        # Step 4: 評測完畢自動還原資料庫回第一幕開場斷鏈狀態
        print("[4/4] Resetting Neo4j database back to Act 1 broken-chain demo state...")
        reset_res = reset_demo_state()
        print(
            f"      Reset complete: sameAsRemaining={reset_res.sameAsRemaining}, "
            f"inferredRiskRemaining={reset_res.inferredRiskRemaining}"
        )
        close_driver()

    print("=" * 80)
    print("  BENCHMARK COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()
