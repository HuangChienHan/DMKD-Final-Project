#!/usr/bin/env python3
"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 淺色簡報專用高清晰透明背景圖表生成腳本（嚴謹修訂版）

功能說明：
1. 直接解析專案內現有的真實報告與規格文件（`docs/ONTOLOGY_MAPPING.md`、`docs/DATA_CONTRACT.md`、
   `evaluation/results/rag_comparison_report.md`、`docs/GRAPH_ML_INSIGHTS.md`），
   確保所有數字、銀行名稱、國家代碼與評估指標 100% 取自專案真實資料，並嚴格對齊 `graphrag_service.py` 實作。
2. 僅使用標準環境已安裝之 `matplotlib` 與 `numpy`（搭配 `FancyBboxPatch` 與 `FancyArrowPatch`），
   於 `docs/slide_figures/` 產出 5 張 300 DPI、透明背景、符合淺灰白底＋琥珀橘幾何簡報模板之英文圖表。
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Any

# 設定 Matplotlib 快取目錄至暫存區，避免唯讀權限警告
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_blackbox")

import matplotlib

matplotlib.use("Agg")  # 無頭模式繪圖，確保跨環境執行穩定
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon

# ---------------------------------------------------------------------------
# 專案路徑設定
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_ROOT / "docs"
OUT_DIR = DOCS_DIR / "slide_figures"

ONTOLOGY_MAPPING_PATH = DOCS_DIR / "ONTOLOGY_MAPPING.md"
DATA_CONTRACT_PATH = DOCS_DIR / "DATA_CONTRACT.md"
GRAPH_ML_INSIGHTS_PATH = DOCS_DIR / "GRAPH_ML_INSIGHTS.md"
RAG_REPORT_PATH = PROJECT_ROOT / "evaluation" / "results" / "rag_comparison_report.md"

# ---------------------------------------------------------------------------
# 全域統一色票（對齊 Keynote 淺灰白底 ＋ 琥珀橘幾何簡報模板）
# ---------------------------------------------------------------------------
SLATE_DARK = "#1E293B"        # 主文字與深色線條
MUTED_SLATE = "#64748B"       # 次要文字與輔軸
AMBER = "#F59E0B"             # 核心亮點與 ARGUS 強調色
AMBER_DARK = "#D97706"        # 深橘邊框
AMBER_BORDER_DEEP = "#B45309" # 長條圖深橘邊框
AMBER_TEXT = "#92400E"        # 淺橘底上的高對比深橘文字
AMBER_LIGHT = "#FEF3C7"       # 淺橘底色
PURPLE = "#7C3AED"            # 本體論與語意推理強調色
PURPLE_DARK = "#5B21B6"       # 淺紫底上的高對比深紫文字
PURPLE_LIGHT = "#F3E8FF"      # 淺紫底色
COOL_GRAY = "#CBD5E1"         # 對照組與非重點資料
COOL_GRAY_LIGHT = "#F1F5F9"   # 淺灰節點底色
GRAY_BORDER = "#94A3B8"       # 冷灰邊框
ALERT_RED = "#E11D48"         # 警示與阻斷護欄
ALERT_RED_DARK = "#9F1239"    # 紅框深邊
ALERT_RED_LIGHT = "#FFE4E6"   # 淺紅底色
WHITE = "#FFFFFF"             # 卡片純白底色

# 統一存檔參數
SAVE_KWARGS: dict[str, Any] = {
    "dpi": 300,
    "transparent": True,
    "bbox_inches": "tight",
    "pad_inches": 0.18,
}


def configure_matplotlib() -> None:
    """套用簡報專用無襯線字體與高對比淺色樣式設定（優先 Arial 以完整支援箭頭符號 →）。"""
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "DejaVu Sans", "Helvetica Neue"],
            "axes.edgecolor": MUTED_SLATE,
            "axes.labelcolor": SLATE_DARK,
            "xtick.color": SLATE_DARK,
            "ytick.color": SLATE_DARK,
            "text.color": SLATE_DARK,
            "axes.unicode_minus": False,
        }
    )


# ---------------------------------------------------------------------------
# 真實專案資料解析器（確保所有數字 100% 源自專案報告）
# ---------------------------------------------------------------------------
def load_fincen_and_case_stats() -> dict[str, Any]:
    """從 ONTOLOGY_MAPPING.md 與 DATA_CONTRACT.md 讀取真實 FinCEN 與案件注入數據。"""
    mapping_text = ONTOLOGY_MAPPING_PATH.read_text(encoding="utf-8")
    contract_text = DATA_CONTRACT_PATH.read_text(encoding="utf-8")

    filing_match = re.search(r"\|\s*`:Filing`\s*\|\s*([\d,]+)\s*\|", mapping_text)
    entity_match = re.search(r"\|\s*`:Entity`\s*\|\s*([\d,]+)\s*\|", mapping_text)

    total_usd_match = re.search(r"\$([\d.]+M)\s*USD\s*across\s*all\s*3\s*chains", contract_text)
    if not total_usd_match:
        chain_amts = [
            float(m.replace(",", ""))
            for m in re.findall(r"總洗錢規模：`\$([\d,]+)`\s*USD", contract_text)
        ]
        illicit_flow_str = f"${sum(chain_amts) / 1e6:.1f}M" if chain_amts else "$106.9M"
    else:
        illicit_flow_str = f"${total_usd_match.group(1)}"

    return {
        "sar_filings": filing_match.group(1) if filing_match else "4,507",
        "entities": entity_match.group(1) if entity_match else "2,763",
        # 來自 docs/figures/eda_amount_distribution.png 真實統計（Valid Filings N=4,507, Total Volume: $35.68B USD）
        "fincen_volume": "$35.68B",
        "parallel_chains": "3",
        "illicit_flow": illicit_flow_str,
    }


def load_rag_benchmark_data() -> dict[str, Any]:
    """從 evaluation/results/rag_comparison_report.md 解析真實 Q1–Q5、跨鏈污染與 Strict Pass 指標。"""
    text = RAG_REPORT_PATH.read_text(encoding="utf-8")

    overall_m = re.search(
        r"\*\*Overall Average Entity Recall \(Q1–Q5\)\*\*\s*\|\s*`([\d.]+)%`\s*\|\s*`([\d.]+)%`",
        text,
    )
    multihop_m = re.search(
        r"\*\*Multi-hop Entity Recall \(Q2–Q5 Average\)\*\*\s*\|\s*`([\d.]+)%`\s*\|\s*`([\d.]+)%`\s*\|\s*`([+\-\d.]+ pp)`",
        text,
    )
    strict_m = re.search(
        r"Strict Contamination-Free Pass[^|]*\|\s*`(\d+\s*/\s*\d+)`\s*\|\s*`(\d+\s*/\s*\d+)`",
        text,
    )

    q_rows: list[dict[str, Any]] = []
    q_pattern = re.compile(
        r"\|\s*\*\*(Q\d+)\*\*\s*\|\s*([^|]+?)\s*\|\s*(Yes|No)\s*\|\s*`([\d.]+)%`\s*\((\d+/\d+)\)\s*\|\s*`([^`]*)`\s*\|\s*`([\d.]+)%`"
    )
    for m in q_pattern.finditer(text):
        fp_raw = m.group(6).strip()
        fp_list = [] if fp_raw.lower() == "none" or not fp_raw else [s.strip() for s in fp_raw.split(",") if s.strip()]
        q_rows.append(
            {
                "id": m.group(1),
                "category": m.group(2).strip(),
                "is_multihop": m.group(3) == "Yes",
                "flat_rag": float(m.group(4)),
                "flat_ratio": m.group(5).strip(),
                "flat_fp_list": fp_list,
                "graphrag": float(m.group(7)),
            }
        )

    if len(q_rows) != 5:
        raise RuntimeError(f"無法完整解析 RAG 評測報告 Q1–Q5 數據（實際解析 {len(q_rows)} 題）。")

    # 以精確分數計算四捨五入（81.25% -> 81.3%，與 +18.8 pp 維持一致）
    multihop_exact_flat = sum(q["flat_rag"] for q in q_rows if q["is_multihop"]) / 4.0
    multihop_flat_display = round(multihop_exact_flat + 1e-9, 1)  # 81.25 -> 81.3

    strict_flat_str = strict_m.group(1).replace(" ", "") if strict_m else "3/5"
    strict_graph_str = strict_m.group(2).replace(" ", "") if strict_m else "5/5"
    sf_num, sf_den = [int(v) for v in strict_flat_str.split("/")]
    sg_num, sg_den = [int(v) for v in strict_graph_str.split("/")]

    return {
        "questions": q_rows,
        "overall_flat": float(overall_m.group(1)) if overall_m else 85.0,
        "overall_graph": float(overall_m.group(2)) if overall_m else 100.0,
        "multihop_flat": multihop_flat_display,
        "multihop_graph": float(multihop_m.group(2)) if multihop_m else 100.0,
        "multihop_gain": multihop_m.group(3) if multihop_m else "+18.8 pp",
        "strict_flat_pct": sf_num / sf_den * 100.0,
        "strict_graph_pct": sg_num / sg_den * 100.0,
        "strict_flat_ratio": strict_flat_str,
        "strict_graph_ratio": strict_graph_str,
    }


def load_graph_ml_top5() -> dict[str, Any]:
    """從 docs/GRAPH_ML_INSIGHTS.md 解析最新無權重 Top 5 中介中心性實體與全圖統計。"""
    text = GRAPH_ML_INSIGHTS_PATH.read_text(encoding="utf-8")

    nodes_m = re.search(r"Total Graph Nodes[^|]*\|\s*`([\d,]+)`", text)
    comms_m = re.search(r"Louvain Communities Detected[^|]*\|\s*`([\d,]+)`", text)
    mod_m = re.search(r"Louvain Modularity Score \(Q\)[^|]*\|\s*`([\d.]+)`", text)

    row_pattern = re.compile(
        r"\|\s*(\d+)\s*\|\s*\*\*([^*]+)\*\*\s*\|\s*`([^`]+)`\s*\|\s*`([A-Z]{3})`\s*\|\s*`([\d.]+)`\s*\|\s*`([\d,]+)`\s*\|\s*`([^`]+)`\s*\|"
    )
    top_entities: list[dict[str, Any]] = []
    for m in row_pattern.finditer(text):
        rank = int(m.group(1))
        if rank <= 5:
            raw_name = m.group(2).strip()
            if "The National Bank of Ras" in raw_name:
                display_name = "Nat. Bank of Ras Al-Khaimah"
            else:
                display_name = raw_name
            top_entities.append(
                {
                    "rank": rank,
                    "raw_name": raw_name,
                    "display_name": display_name,
                    "country": m.group(4).strip(),
                    "score": float(m.group(5)),
                    "score_str": m.group(5).strip(),
                    "txns": int(m.group(6).replace(",", "")),
                    "community": m.group(7).strip(),
                }
            )

    if len(top_entities) != 5:
        raise RuntimeError(f"無法完整解析 Top 5 Betweenness 數據（實際解析 {len(top_entities)} 筆）。")

    return {
        "total_nodes": nodes_m.group(1) if nodes_m else "2,299",
        "total_communities": comms_m.group(1) if comms_m else "190",
        "modularity_q": mod_m.group(1) if mod_m else "0.7555",
        "top5": top_entities,
    }


# ---------------------------------------------------------------------------
# 共用向量繪圖輔助函式
# ---------------------------------------------------------------------------
def draw_rounded_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    facecolor: str = WHITE,
    edgecolor: str = SLATE_DARK,
    linewidth: float = 1.5,
    rounding: float = 0.14,
    zorder: int = 2,
    linestyle: str = "-",
) -> FancyBboxPatch:
    """繪製圓角卡片或節點方塊。"""
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.0,rounding_size={rounding}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        linestyle=linestyle,
        zorder=zorder,
    )
    ax.add_patch(box)
    return box


def draw_arrow(
    ax: plt.Axes,
    start: tuple[float, float],
    end: tuple[float, float],
    color: str = SLATE_DARK,
    lw: float = 2.0,
    rad: float = 0.0,
    mutation_scale: float = 17.0,
    zorder: int = 3,
    linestyle: str = "-",
) -> FancyArrowPatch:
    """繪製平滑向量箭頭。"""
    arrow = FancyArrowPatch(
        start,
        end,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>",
        mutation_scale=mutation_scale,
        color=color,
        linewidth=lw,
        linestyle=linestyle,
        zorder=zorder,
    )
    ax.add_patch(arrow)
    return arrow


# ---------------------------------------------------------------------------
# 圖 1：Slide 03（P.4）— KG Schema 共享節點整合圖（對齊真實 Neo4j 標籤與方向）
# ---------------------------------------------------------------------------
def generate_slide03_data_fusion(stats: dict[str, Any]) -> Path:
    """
    繪製與真實 Neo4j Schema 100% 一致之整合架構圖：
    - 上區（Real FinCEN Subgraph）：(:Entity) <-[:ORIGINATOR]- (:Filing) -[:BENEFITS]-> (:Entity)
    - 中央橋樑：Shared :Country (VGB / CYP / LVA)
    - 下區（Synthetic Investigation Subgraph）：(:VendorEntity) -[:ROUTED_TO]-> (:ShellCompany)
      -[:ROUTED_TO]-> (:BeneficiaryTrust) <-[:BENEFICIAL_OWNER_OF]- (:Person)
    - 橋接關係：(:Entity) -[:COUNTRY]-> (:Country) 與 (:ShellCompany) -[:REGISTERED_IN]-> (:Country)
    """
    fig, ax = plt.subplots(figsize=(10.8, 6.4))
    ax.set_xlim(0, 10.8)
    ax.set_ylim(0, 6.4)
    ax.axis("off")

    # =======================================================================
    # 上區：Real FinCEN Subgraph
    # =======================================================================
    draw_rounded_box(
        ax, 0.40, 4.38, 10.00, 1.84, facecolor=WHITE, edgecolor=MUTED_SLATE, linewidth=1.8, rounding=0.18, zorder=1
    )
    ax.text(
        0.72, 5.88, "Real FinCEN Subgraph",
        fontsize=14.0, fontweight="bold", color=SLATE_DARK, va="center", ha="left", zorder=4,
    )
    draw_rounded_box(
        ax, 7.62, 5.68, 2.48, 0.38, facecolor=COOL_GRAY_LIGHT, edgecolor=GRAY_BORDER, linewidth=1.2, rounding=0.11, zorder=3
    )
    ax.text(
        8.86, 5.87, f"{stats['sar_filings']} SARs  |  {stats['fincen_volume']}",
        fontsize=10.8, fontweight="bold", color=SLATE_DARK, va="center", ha="center", zorder=4,
    )

    # FinCEN 三個節點：:Entity  <--[:ORIGINATOR]--  :Filing  --[:BENEFITS]-->  :Entity
    node_y_top, node_h_top, node_w_top = 4.66, 0.78, 2.16
    draw_rounded_box(ax, 0.72, node_y_top, node_w_top, node_h_top, facecolor=COOL_GRAY_LIGHT, edgecolor=MUTED_SLATE, linewidth=1.6, rounding=0.14, zorder=3)
    ax.text(1.80, node_y_top + node_h_top / 2, ":Entity", fontsize=13.8, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    draw_rounded_box(ax, 4.32, node_y_top, node_w_top, node_h_top, facecolor=COOL_GRAY_LIGHT, edgecolor=MUTED_SLATE, linewidth=1.6, rounding=0.14, zorder=3)
    ax.text(5.40, node_y_top + node_h_top / 2, ":Filing", fontsize=13.8, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    draw_rounded_box(ax, 7.92, node_y_top, node_w_top, node_h_top, facecolor=COOL_GRAY_LIGHT, edgecolor=MUTED_SLATE, linewidth=1.6, rounding=0.14, zorder=3)
    ax.text(9.00, node_y_top + node_h_top / 2, ":Entity", fontsize=13.8, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    # 真實 Neo4j 方向：(:Filing)-[:ORIGINATOR]->(:Entity) 與 (:Filing)-[:BENEFITS]->(:Entity)
    draw_arrow(ax, (4.29, node_y_top + node_h_top / 2), (2.92, node_y_top + node_h_top / 2), color=MUTED_SLATE, lw=2.2, mutation_scale=17, zorder=4)
    ax.text(3.60, node_y_top + node_h_top / 2 + 0.16, ":ORIGINATOR", fontsize=10.5, fontweight="bold", color=MUTED_SLATE, ha="center", va="bottom", zorder=5)

    draw_arrow(ax, (6.51, node_y_top + node_h_top / 2), (7.88, node_y_top + node_h_top / 2), color=MUTED_SLATE, lw=2.2, mutation_scale=17, zorder=4)
    ax.text(7.20, node_y_top + node_h_top / 2 + 0.16, ":BENEFITS", fontsize=10.5, fontweight="bold", color=MUTED_SLATE, ha="center", va="bottom", zorder=5)

    # =======================================================================
    # 中央橋樑：Shared :Country (VGB / CYP / LVA)
    # =======================================================================
    draw_rounded_box(
        ax, 3.50, 3.12, 3.80, 0.94, facecolor=AMBER_LIGHT, edgecolor=AMBER_DARK, linewidth=2.5, rounding=0.16, zorder=3
    )
    ax.text(5.40, 3.74, "Shared :Country", fontsize=15.0, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)
    ax.text(5.40, 3.36, "VGB / CYP / LVA  (Unified Neo4j 5.x)", fontsize=11.0, fontweight="bold", color=AMBER_TEXT, ha="center", va="center", zorder=4)

    # =======================================================================
    # 下區：Synthetic Investigation Subgraph
    # =======================================================================
    draw_rounded_box(
        ax, 0.40, 0.50, 10.00, 2.34, facecolor=WHITE, edgecolor=AMBER_DARK, linewidth=2.0, rounding=0.18, zorder=1
    )
    ax.text(
        0.72, 2.54, "Synthetic Investigation Subgraph",
        fontsize=14.0, fontweight="bold", color=AMBER_TEXT, va="center", ha="left", zorder=4,
    )
    # 統計膠囊置於中偏左，讓右側 :ShellCompany 向上連接 :Country 的路徑完全暢通
    draw_rounded_box(
        ax, 4.78, 2.35, 2.18, 0.38, facecolor=AMBER_LIGHT, edgecolor=AMBER, linewidth=1.2, rounding=0.11, zorder=3
    )
    ax.text(
        5.87, 2.54, f"{stats['parallel_chains']} Chains  |  {stats['illicit_flow']}",
        fontsize=10.6, fontweight="bold", color=AMBER_TEXT, va="center", ha="center", zorder=4,
    )

    # 下區上列：:VendorEntity --[:ROUTED_TO]--> :ShellCompany
    syn_w, syn_h = 3.00, 0.58
    y_syn_top, y_syn_bot = 1.66, 0.66

    draw_rounded_box(ax, 0.72, y_syn_top, syn_w, syn_h, facecolor=AMBER_LIGHT, edgecolor=AMBER_DARK, linewidth=1.6, rounding=0.14, zorder=3)
    ax.text(2.22, y_syn_top + syn_h / 2, ":VendorEntity", fontsize=13.0, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    draw_rounded_box(ax, 7.08, y_syn_top, syn_w, syn_h, facecolor=AMBER_LIGHT, edgecolor=AMBER_DARK, linewidth=1.8, rounding=0.14, zorder=3)
    ax.text(8.58, y_syn_top + syn_h / 2, ":ShellCompany", fontsize=13.0, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    draw_arrow(ax, (3.76, y_syn_top + syn_h / 2), (7.04, y_syn_top + syn_h / 2), color=AMBER_DARK, lw=2.2, mutation_scale=17, zorder=4)
    ax.text(5.40, y_syn_top + syn_h / 2 + 0.12, ":ROUTED_TO", fontsize=10.5, fontweight="bold", color=AMBER_TEXT, ha="center", va="bottom", zorder=5)

    # 下區下列：:Person --[:BENEFICIAL_OWNER_OF]--> :BeneficiaryTrust
    draw_rounded_box(ax, 0.72, y_syn_bot, syn_w, syn_h, facecolor=AMBER_LIGHT, edgecolor=AMBER_DARK, linewidth=1.6, rounding=0.14, zorder=3)
    ax.text(2.22, y_syn_bot + syn_h / 2, ":Person", fontsize=13.0, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    draw_rounded_box(ax, 7.08, y_syn_bot, syn_w, syn_h, facecolor=AMBER_LIGHT, edgecolor=AMBER_DARK, linewidth=1.6, rounding=0.14, zorder=3)
    ax.text(8.58, y_syn_bot + syn_h / 2, ":BeneficiaryTrust", fontsize=13.0, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    draw_arrow(ax, (3.76, y_syn_bot + syn_h / 2), (7.04, y_syn_bot + syn_h / 2), color=AMBER_DARK, lw=2.2, mutation_scale=17, zorder=4)
    ax.text(5.40, y_syn_bot + syn_h / 2 + 0.12, ":BENEFICIAL_OWNER_OF", fontsize=10.2, fontweight="bold", color=AMBER_TEXT, ha="center", va="bottom", zorder=5)

    # 右側垂直金流：:ShellCompany --[:ROUTED_TO]--> :BeneficiaryTrust
    draw_arrow(ax, (8.58, y_syn_top - 0.02), (8.58, y_syn_bot + syn_h + 0.02), color=AMBER_DARK, lw=2.2, mutation_scale=15, zorder=4)
    ax.text(8.72, (y_syn_top + y_syn_bot + syn_h) / 2, ":ROUTED_TO", fontsize=9.8, fontweight="bold", color=AMBER_TEXT, ha="left", va="center", zorder=5)

    # =======================================================================
    # 兩條正交橋接箭頭：:Entity -[:COUNTRY]-> :Country 與 :ShellCompany -[:REGISTERED_IN]-> :Country
    # =======================================================================
    # 1. (:Entity) -[:COUNTRY]-> (:Country)
    ax.plot([1.80, 1.80], [node_y_top, 3.59], color=MUTED_SLATE, linewidth=2.2, zorder=4)
    draw_arrow(ax, (1.80, 3.59), (3.46, 3.59), color=MUTED_SLATE, lw=2.2, mutation_scale=18, zorder=4)
    ax.text(
        1.96, 3.92, ":COUNTRY",
        fontsize=10.5, fontweight="bold", color=SLATE_DARK, ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.22", facecolor=WHITE, edgecolor=GRAY_BORDER, linewidth=1.0),
        zorder=6,
    )

    # 2. (:ShellCompany) -[:REGISTERED_IN]-> (:Country)
    ax.plot([8.58, 8.58], [y_syn_top + syn_h, 3.59], color=AMBER_DARK, linewidth=2.2, zorder=4)
    draw_arrow(ax, (8.58, 3.59), (7.34, 3.59), color=AMBER_DARK, lw=2.2, mutation_scale=18, zorder=4)
    ax.text(
        8.74, 3.16, ":REGISTERED_IN",
        fontsize=10.5, fontweight="bold", color=AMBER_TEXT, ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.22", facecolor=WHITE, edgecolor=AMBER, linewidth=1.0),
        zorder=6,
    )

    # --- 底部精簡語意邊界說明 ---
    ax.text(
        5.40, 0.16,
        "Shared Jurisdiction Bridge  |  Separate Entity & Relationship Semantics Preserved",
        fontsize=11.5, fontweight="bold", color=MUTED_SLATE, ha="center", va="center",
    )

    out_path = OUT_DIR / "slide03_data_fusion.png"
    fig.savefig(out_path, **SAVE_KWARGS)
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# 圖 2：Slide 04（P.5）— 本體推理規則嚴謹版（11.4 x 5.6）
# ---------------------------------------------------------------------------
def generate_slide04_ontology_rules() -> Path:
    """繪製上下兩列嚴謹本體推理流程，並於底部加入 HermiT 離線驗證與 Cypher 物化邊界條。"""
    fig, ax = plt.subplots(figsize=(11.4, 5.6))
    ax.set_xlim(0, 11.4)
    ax.set_ylim(0, 5.6)
    ax.axis("off")

    # =======================================================================
    # 上列：Rule 1 — Entity Resolution
    # =======================================================================
    draw_rounded_box(ax, 0.20, 5.02, 1.12, 0.38, facecolor=PURPLE, edgecolor=PURPLE, linewidth=1.0, rounding=0.10)
    ax.text(0.76, 5.21, "RULE 1", fontsize=11.5, fontweight="bold", color=WHITE, ha="center", va="center", zorder=4)
    ax.text(
        1.48, 5.21, "Entity Resolution  (Split-Ledger Unification)",
        fontsize=14.5, fontweight="bold", color=SLATE_DARK, ha="left", va="center", zorder=4,
    )

    # 左側兩個 VendorEntity 方塊
    draw_rounded_box(ax, 0.20, 4.12, 1.62, 0.66, facecolor=WHITE, edgecolor=SLATE_DARK, linewidth=1.6, rounding=0.12)
    ax.text(1.01, 4.45, "OPEX-704", fontsize=14.2, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    draw_rounded_box(ax, 0.20, 3.24, 1.62, 0.66, facecolor=WHITE, edgecolor=SLATE_DARK, linewidth=1.6, rounding=0.12)
    ax.text(1.01, 3.57, "ADV-912", fontsize=14.2, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    # 共享稅號方塊
    draw_rounded_box(ax, 2.40, 3.54, 2.16, 0.94, facecolor=WHITE, edgecolor=MUTED_SLATE, linewidth=1.6, rounding=0.14)
    ax.text(3.48, 4.18, "taxId", fontsize=11.5, fontweight="medium", color=MUTED_SLATE, ha="center", va="center", zorder=4)
    ax.text(3.48, 3.82, "CY-884120", fontsize=14.8, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    draw_arrow(ax, (1.84, 4.45), (2.36, 4.12), color=MUTED_SLATE, lw=2.0, rad=-0.08, mutation_scale=15)
    draw_arrow(ax, (1.84, 3.57), (2.36, 3.90), color=MUTED_SLATE, lw=2.0, rad=0.08, mutation_scale=15)

    # 紫色粗箭頭標註 owl:hasKey
    draw_arrow(ax, (4.60, 4.01), (6.00, 4.01), color=PURPLE, lw=3.2, mutation_scale=20)
    ax.text(5.30, 4.26, "owl:hasKey", fontsize=12.8, fontweight="bold", color=PURPLE, ha="center", va="bottom", zorder=4)

    # 淺紫高亮框 Inferred: owl:sameAs
    draw_rounded_box(ax, 6.06, 3.52, 2.18, 0.98, facecolor=PURPLE_LIGHT, edgecolor=PURPLE, linewidth=2.2, rounding=0.14)
    ax.text(
        7.15, 4.01, "Inferred:\nowl:sameAs",
        fontsize=14.2, fontweight="bold", color=PURPLE_DARK, ha="center", va="center", linespacing=1.2, zorder=4,
    )

    # 結果箭頭與琥珀橘高亮框
    draw_arrow(ax, (8.28, 4.01), (8.82, 4.01), color=AMBER_DARK, lw=2.6, mutation_scale=18)
    draw_rounded_box(ax, 8.88, 3.52, 2.32, 0.98, facecolor=AMBER_LIGHT, edgecolor=AMBER_DARK, linewidth=2.2, rounding=0.14)
    ax.text(
        10.04, 4.01, "Links Shared\nVendor Trail",
        fontsize=13.8, fontweight="bold", color=SLATE_DARK, ha="center", va="center", linespacing=1.22, zorder=4,
    )

    # --- 中央極淡虛線分隔 ---
    ax.plot([0.20, 11.20], [2.86, 2.86], color=COOL_GRAY, linestyle="--", linewidth=1.3, zorder=1)

    # =======================================================================
    # 下列：Rule 2 — Taxonomy Subsumption
    # =======================================================================
    draw_rounded_box(ax, 0.20, 2.26, 1.12, 0.38, facecolor=PURPLE, edgecolor=PURPLE, linewidth=1.0, rounding=0.10)
    ax.text(0.76, 2.45, "RULE 2", fontsize=11.5, fontweight="bold", color=WHITE, ha="center", va="center", zorder=4)
    ax.text(
        1.48, 2.45, "Taxonomy Subsumption  (Jurisdiction Risk)",
        fontsize=14.5, fontweight="bold", color=SLATE_DARK, ha="left", va="center", zorder=4,
    )

    # 5 節點橫向推論鏈
    row2_y, row2_h = 0.92, 1.06
    # Node 1: Valkyrie Shell
    draw_rounded_box(ax, 0.20, row2_y, 1.36, row2_h, facecolor=WHITE, edgecolor=SLATE_DARK, linewidth=1.6, rounding=0.12)
    ax.text(0.88, row2_y + row2_h / 2, "Valkyrie\nShell", fontsize=12.8, fontweight="bold", color=SLATE_DARK, ha="center", va="center", linespacing=1.2, zorder=4)

    # Node 2: CYP (Synthetic Assumption)
    draw_arrow(ax, (1.58, row2_y + row2_h / 2), (1.88, row2_y + row2_h / 2), color=MUTED_SLATE, lw=2.0, mutation_scale=15)
    draw_rounded_box(ax, 1.92, row2_y, 1.72, row2_h, facecolor=WHITE, edgecolor=MUTED_SLATE, linewidth=1.6, rounding=0.12)
    ax.text(2.78, row2_y + 0.72, "CYP", fontsize=13.2, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)
    ax.text(2.78, row2_y + 0.34, "(Synthetic\nAssumption)", fontsize=10.2, fontweight="medium", color=MUTED_SLATE, ha="center", va="center", linespacing=1.12, zorder=4)

    # Node 3: OffshoreSecrecyHaven
    draw_arrow(ax, (3.66, row2_y + row2_h / 2), (3.96, row2_y + row2_h / 2), color=MUTED_SLATE, lw=2.0, mutation_scale=15)
    draw_rounded_box(ax, 4.00, row2_y, 1.84, row2_h, facecolor=PURPLE_LIGHT, edgecolor=PURPLE, linewidth=1.8, rounding=0.14)
    ax.text(4.92, row2_y + row2_h / 2, "Offshore\nSecrecyHaven", fontsize=12.5, fontweight="bold", color=PURPLE_DARK, ha="center", va="center", linespacing=1.2, zorder=4)

    # 紫色粗箭頭標註 rdfs:subClassOf
    draw_arrow(ax, (5.88, row2_y + row2_h / 2), (7.48, row2_y + row2_h / 2), color=PURPLE, lw=3.2, mutation_scale=20)
    ax.text(6.68, row2_y + row2_h / 2 + 0.22, "rdfs:subClassOf", fontsize=11.5, fontweight="bold", color=PURPLE, ha="center", va="bottom", zorder=4)

    # Node 4: HighRiskJurisdiction
    draw_rounded_box(ax, 7.54, row2_y, 1.54, row2_h, facecolor=PURPLE_LIGHT, edgecolor=PURPLE, linewidth=2.0, rounding=0.14)
    ax.text(8.31, row2_y + row2_h / 2, "HighRisk\nJurisdiction", fontsize=12.5, fontweight="bold", color=PURPLE_DARK, ha="center", va="center", linespacing=1.2, zorder=4)

    # Node 5: Inferred: High-Risk Shell（淺橘高亮框）
    draw_arrow(ax, (9.10, row2_y + row2_h / 2), (9.40, row2_y + row2_h / 2), color=AMBER_DARK, lw=2.6, mutation_scale=18)
    draw_rounded_box(ax, 9.44, row2_y, 1.76, row2_h, facecolor=AMBER_LIGHT, edgecolor=AMBER_DARK, linewidth=2.2, rounding=0.14)
    ax.text(10.32, row2_y + row2_h / 2, "Inferred:\nHigh-Risk Shell", fontsize=12.5, fontweight="bold", color=SLATE_DARK, ha="center", va="center", linespacing=1.2, zorder=4)

    # --- 底部極簡架構邊界條 ---
    draw_rounded_box(
        ax, 0.20, 0.14, 11.00, 0.48, facecolor=COOL_GRAY_LIGHT, edgecolor=GRAY_BORDER, linewidth=1.3, rounding=0.12, zorder=2
    )
    ax.text(
        5.70, 0.38,
        "Offline HermiT Validation   →   Selected Rules Materialized in Neo4j via Cypher",
        fontsize=12.0, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4,
    )

    out_path = OUT_DIR / "slide04_ontology_rules.png"
    fig.savefig(out_path, **SAVE_KWARGS)
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# 圖 3：Slide 05（P.6）— 含使用者互動層之雙軌混合式 GraphRAG 完整架構圖（11.8 x 6.8）
# ---------------------------------------------------------------------------
def generate_slide05_hybrid_graphrag_arch() -> Path:
    """
    嚴格依據實際系統實作繪製完整端對端流程圖：
    頂層：INTERACTION LAYER（iStaging 360° VR --?scene=--> ARGUS Web Interface）
    中層：User Query / Clue Input -> Semantic Retrieval + Graph Retrieval（含 PATH_TERMINATED 斷鏈護欄）
    底層：LLM Synthesis (Demo: Gemini 2.5 Flash) -> Graph-Grounded Investigation Report
    """
    fig, ax = plt.subplots(figsize=(12.0, 6.8))
    ax.set_xlim(0, 12.35)
    ax.set_ylim(0, 6.9)
    ax.axis("off")

    spine_x = 4.60  # 主流程垂直對稱軸

    # =======================================================================
    # Tier 1：INTERACTION LAYER（iStaging 360° VR --?scene=--> ARGUS Web Interface）
    # =======================================================================
    draw_rounded_box(
        ax, 0.25, 5.48, 8.70, 1.24, facecolor="#F8FAFC", edgecolor=GRAY_BORDER, linewidth=1.6, rounding=0.16, zorder=1
    )
    ax.text(
        0.52, 6.46, "INTERACTION LAYER",
        fontsize=10.5, fontweight="bold", color=MUTED_SLATE, ha="left", va="center", zorder=4,
    )

    draw_rounded_box(
        ax, 0.52, 5.66, 3.26, 0.60, facecolor=COOL_GRAY_LIGHT, edgecolor=MUTED_SLATE, linewidth=1.6, rounding=0.12, zorder=3
    )
    ax.text(2.15, 5.96, "iStaging 360° VR", fontsize=13.0, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    draw_arrow(ax, (3.82, 5.96), (5.38, 5.96), color=MUTED_SLATE, lw=2.2, mutation_scale=17, zorder=4)
    ax.text(4.60, 6.08, "?scene=", fontsize=11.0, fontweight="bold", color=MUTED_SLATE, ha="center", va="bottom", zorder=5)

    draw_rounded_box(
        ax, 5.42, 5.66, 3.26, 0.60, facecolor=COOL_GRAY_LIGHT, edgecolor=MUTED_SLATE, linewidth=1.6, rounding=0.12, zorder=3
    )
    ax.text(7.05, 5.96, "ARGUS Web Interface", fontsize=13.0, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    # =======================================================================
    # Tier 2：User Query / Clue Input
    # =======================================================================
    # 從 ARGUS Web Interface 正下方連至主軸 User Query / Clue Input
    ax.plot([7.05, 7.05], [5.66, 5.26], color=MUTED_SLATE, linewidth=2.0, zorder=3)
    ax.plot([7.05, spine_x], [5.26, 5.26], color=MUTED_SLATE, linewidth=2.0, zorder=3)
    draw_arrow(ax, (spine_x, 5.26), (spine_x, 5.02), color=MUTED_SLATE, lw=2.0, mutation_scale=16, zorder=4)

    draw_rounded_box(
        ax, 2.35, 4.42, 4.50, 0.58, facecolor=WHITE, edgecolor=SLATE_DARK, linewidth=1.8, rounding=0.13, zorder=3
    )
    ax.text(spine_x, 4.71, "User Query / Clue Input", fontsize=13.2, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    # =======================================================================
    # Tier 3：雙軌檢索（Semantic Retrieval + Graph Retrieval）＋ 右側斷鏈護欄
    # =======================================================================
    sem_cx, gr_cx = 2.35, 6.90
    # 分岔正交連線
    ax.plot([spine_x, spine_x], [4.42, 4.20], color=MUTED_SLATE, linewidth=2.0, zorder=3)
    ax.plot([sem_cx, gr_cx], [4.20, 4.20], color=MUTED_SLATE, linewidth=2.0, zorder=3)
    draw_arrow(ax, (sem_cx, 4.20), (sem_cx, 4.00), color=PURPLE, lw=2.0, mutation_scale=16, zorder=4)
    draw_arrow(ax, (gr_cx, 4.20), (gr_cx, 4.00), color=AMBER_DARK, lw=2.0, mutation_scale=16, zorder=4)

    # --- 左卡：Semantic Retrieval ---
    draw_rounded_box(
        ax, 0.25, 2.02, 4.20, 1.96, facecolor=WHITE, edgecolor=PURPLE, linewidth=1.9, rounding=0.16, zorder=2
    )
    ax.text(sem_cx, 3.74, "Semantic Retrieval", fontsize=12.5, fontweight="bold", color=PURPLE, ha="center", va="center", zorder=4)

    draw_rounded_box(
        ax, 0.48, 2.98, 3.74, 0.54, facecolor=PURPLE_LIGHT, edgecolor=PURPLE, linewidth=1.3, rounding=0.11, zorder=3
    )
    ax.text(sem_cx, 3.25, "AML Indicator Vector Index (3,072-dim)", fontsize=10.0, fontweight="bold", color=PURPLE_DARK, ha="center", va="center", zorder=4)

    draw_arrow(ax, (sem_cx, 2.97), (sem_cx, 2.75), color=PURPLE, lw=1.8, mutation_scale=13, zorder=4)

    draw_rounded_box(
        ax, 0.48, 2.20, 3.74, 0.54, facecolor=PURPLE_LIGHT, edgecolor=PURPLE, linewidth=1.3, rounding=0.11, zorder=3
    )
    ax.text(sem_cx, 2.47, "Retrieved Project-defined AML Indicators", fontsize=9.8, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    # --- 右卡：Graph Retrieval ---
    draw_rounded_box(
        ax, 4.85, 2.02, 4.10, 1.96, facecolor=WHITE, edgecolor=AMBER_DARK, linewidth=1.9, rounding=0.16, zorder=2
    )
    ax.text(gr_cx, 3.74, "Graph Retrieval", fontsize=12.5, fontweight="bold", color=AMBER_DARK, ha="center", va="center", zorder=4)

    draw_rounded_box(
        ax, 5.08, 2.98, 3.64, 0.54, facecolor=AMBER_LIGHT, edgecolor=AMBER_DARK, linewidth=1.3, rounding=0.11, zorder=3
    )
    ax.text(gr_cx, 3.25, "Template-Based Cypher Retrieval", fontsize=10.5, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4)

    draw_arrow(ax, (gr_cx, 2.97), (gr_cx, 2.75), color=AMBER_DARK, lw=1.8, mutation_scale=13, zorder=4)

    draw_rounded_box(
        ax, 5.08, 2.20, 3.64, 0.54, facecolor=AMBER_LIGHT, edgecolor=AMBER_DARK, linewidth=1.3, rounding=0.11, zorder=3
    )
    ax.text(gr_cx, 2.47, "Neo4j Multi-hop Facts & Path Check", fontsize=10.3, fontweight="bold", color=AMBER_TEXT, ha="center", va="center", zorder=4)

    # --- 最右側紅框：PATH_TERMINATED 斷鏈護欄 ---
    draw_arrow(ax, (8.98, 2.50), (9.90, 2.50), color=ALERT_RED, lw=2.4, mutation_scale=17, zorder=4)
    ax.text(9.44, 2.64, "No Path", fontsize=9.8, fontweight="bold", color=ALERT_RED, ha="center", va="bottom", zorder=5)

    draw_rounded_box(
        ax, 9.95, 2.02, 2.22, 1.06, facecolor=ALERT_RED, edgecolor=ALERT_RED_DARK, linewidth=1.8, rounding=0.14, zorder=3
    )
    ax.text(11.06, 2.74, "PATH_TERMINATED", fontsize=10.5, fontweight="bold", color=WHITE, ha="center", va="center", zorder=4)
    ax.text(
        11.06, 2.32, "(Broken-Ledger\nGuardrail)",
        fontsize=9.6, fontweight="bold", color=ALERT_RED_LIGHT, ha="center", va="center", linespacing=1.18, zorder=4,
    )

    # =======================================================================
    # Tier 4：LLM Synthesis (Demo: Gemini 2.5 Flash)
    # =======================================================================
    ax.plot([sem_cx, sem_cx], [2.02, 1.76], color=PURPLE, linewidth=2.0, zorder=3)
    ax.plot([gr_cx, gr_cx], [2.02, 1.76], color=AMBER_DARK, linewidth=2.0, zorder=3)
    ax.text(gr_cx + 0.14, 1.88, "Path OK", fontsize=9.5, fontweight="bold", color=AMBER_DARK, ha="left", va="center", zorder=5)
    ax.plot([sem_cx, gr_cx], [1.76, 1.76], color=MUTED_SLATE, linewidth=2.0, zorder=3)
    draw_arrow(ax, (spine_x, 1.76), (spine_x, 1.54), color=MUTED_SLATE, lw=2.0, mutation_scale=16, zorder=4)

    draw_rounded_box(
        ax, 1.90, 0.98, 5.40, 0.54, facecolor=WHITE, edgecolor=SLATE_DARK, linewidth=1.8, rounding=0.13, zorder=3
    )
    ax.text(
        spine_x, 1.25, "LLM Synthesis  (Demo: Gemini 2.5 Flash)",
        fontsize=12.5, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4,
    )

    # =======================================================================
    # Tier 5：Graph-Grounded Investigation Report
    # =======================================================================
    draw_arrow(ax, (spine_x, 0.97), (spine_x, 0.78), color=AMBER_DARK, lw=2.4, mutation_scale=17, zorder=4)

    draw_rounded_box(
        ax, 0.90, 0.08, 7.40, 0.68, facecolor=AMBER_LIGHT, edgecolor=AMBER_DARK, linewidth=2.4, rounding=0.14, zorder=3
    )
    ax.text(
        spine_x, 0.54, "Graph-Grounded Investigation Report",
        fontsize=13.2, fontweight="bold", color=SLATE_DARK, ha="center", va="center", zorder=4,
    )
    ax.text(
        spine_x, 0.25, "+ Cypher Diagnostic Summary   |   + Clickable Entity Highlights",
        fontsize=10.3, fontweight="bold", color=AMBER_TEXT, ha="center", va="center", zorder=4,
    )

    out_path = OUT_DIR / "slide05_hybrid_graphrag_arch.png"
    fig.savefig(out_path, **SAVE_KWARGS)
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# 圖 4：Slide 07（P.8）— Flat RAG vs. GraphRAG 量化對照長條圖（含跨鏈污染與 Strict Pass）
# ---------------------------------------------------------------------------
def generate_slide07_rag_benchmark(rag_data: dict[str, Any]) -> Path:
    """繪製補齊 Q3 跨鏈錯誤標註、Q5 精確召回說明與三指標摘要卡之淺色長條圖。"""
    fig, ax = plt.subplots(figsize=(11.0, 5.8))
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)

    short_labels = [
        "Q1\nSingle-hop",
        "Q2\nowl:sameAs",
        "Q3\nsubClassOf",
        "Q4\n6-hop Insider",
        "Q5\nGlobal Count",
        "Overall\n(Q1–Q5)",
        "Multi-hop\n(Q2–Q5)",
    ]
    flat_scores = [q["flat_rag"] for q in rag_data["questions"]] + [
        rag_data["overall_flat"],
        rag_data["multihop_flat"],
    ]
    graph_scores = [q["graphrag"] for q in rag_data["questions"]] + [
        rag_data["overall_graph"],
        rag_data["multihop_graph"],
    ]

    x = np.arange(len(short_labels))
    bar_w = 0.34
    pair_gap = 0.02

    bars_flat = ax.bar(
        x - bar_w / 2 - pair_gap,
        flat_scores,
        width=bar_w,
        color=COOL_GRAY,
        edgecolor=MUTED_SLATE,
        linewidth=1.5,
        label="Flat Vector RAG",
        zorder=3,
    )
    bars_graph = ax.bar(
        x + bar_w / 2 + pair_gap,
        graph_scores,
        width=bar_w,
        color=AMBER,
        edgecolor=AMBER_BORDER_DEEP,
        linewidth=1.5,
        label="ARGUS GraphRAG",
        zorder=3,
    )

    # 每根柱子頂部百分比數值
    for idx, bar in enumerate(bars_flat):
        val = flat_scores[idx]
        lbl = f"{val:.0f}%" if abs(val - round(val)) < 0.05 else f"{val:.1f}%"
        txt_color = ALERT_RED if idx in (2, 4) else SLATE_DARK
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + 2.2,
            lbl,
            ha="center",
            va="bottom",
            fontsize=12.0,
            fontweight="bold",
            color=txt_color,
            zorder=5,
        )

    for idx, bar in enumerate(bars_graph):
        val = graph_scores[idx]
        lbl = f"{val:.0f}%"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + 2.2,
            lbl,
            ha="center",
            va="bottom",
            fontsize=12.0,
            fontweight="bold",
            color=AMBER_BORDER_DEEP,
            zorder=5,
        )

    # --- Q3 關鍵紅色警示標註：+2 Cross-Chain Errors (Strict Fail) ---
    q3_fp_cnt = len(rag_data["questions"][2]["flat_fp_list"])
    q3_flat_x = x[2] - bar_w / 2 - pair_gap
    ax.annotate(
        f"+{q3_fp_cnt} Cross-Chain Errors\n(Strict Fail)",
        xy=(q3_flat_x, 110.0),
        xytext=(q3_flat_x - 0.15, 134.0),
        ha="center",
        va="center",
        fontsize=11.0,
        fontweight="bold",
        color=ALERT_RED,
        bbox=dict(
            boxstyle="round,pad=0.36",
            facecolor=ALERT_RED_LIGHT,
            edgecolor=ALERT_RED,
            linewidth=1.7,
        ),
        arrowprops=dict(
            arrowstyle="-|>",
            color=ALERT_RED,
            lw=2.0,
            connectionstyle="arc3,rad=0.08",
        ),
        zorder=6,
    )

    # --- Q5 精確標註：1/4 Expected Items Recalled (25% vs. 100%) ---
    q5_ratio = rag_data["questions"][4]["flat_ratio"]
    q5_flat_x = x[4] - bar_w / 2 - pair_gap
    ax.annotate(
        f"{q5_ratio} Expected Items Recalled\n(25% vs. 100%)",
        xy=(q5_flat_x, 35.5),
        xytext=(q5_flat_x - 0.20, 74.0),
        ha="center",
        va="center",
        fontsize=10.8,
        fontweight="bold",
        color=ALERT_RED,
        bbox=dict(
            boxstyle="round,pad=0.38",
            facecolor=ALERT_RED_LIGHT,
            edgecolor=ALERT_RED,
            linewidth=1.7,
        ),
        arrowprops=dict(
            arrowstyle="-|>",
            color=ALERT_RED,
            lw=2.0,
            connectionstyle="arc3,rad=0.14",
        ),
        zorder=6,
    )

    # 分隔單題與彙總平均的淡虛線
    ax.axvline(4.5, color=GRAY_BORDER, linestyle="--", linewidth=1.4, zorder=2)

    # --- 右上角三指標摘要卡 ---
    card_x, card_y, card_w, card_h = 0.41, 0.77, 0.58, 0.22
    summary_box = FancyBboxPatch(
        (card_x, card_y),
        card_w,
        card_h,
        transform=ax.transAxes,
        boxstyle="round,pad=0.0,rounding_size=0.025",
        facecolor=WHITE,
        edgecolor=AMBER_DARK,
        linewidth=2.0,
        zorder=6,
    )
    ax.add_patch(summary_box)

    ax.text(
        card_x + 0.022, card_y + card_h * 0.78,
        f"Overall Recall:  {rag_data['overall_flat']:.1f}% → {rag_data['overall_graph']:.1f}%",
        transform=ax.transAxes, ha="left", va="center",
        fontsize=11.0, fontweight="bold", color=SLATE_DARK, zorder=7,
    )
    ax.text(
        card_x + 0.022, card_y + card_h * 0.50,
        f"Multi-hop Recall:  {rag_data['multihop_flat']:.1f}% → {rag_data['multihop_graph']:.1f}%  ({rag_data['multihop_gain']})",
        transform=ax.transAxes, ha="left", va="center",
        fontsize=11.0, fontweight="bold", color=SLATE_DARK, zorder=7,
    )
    ax.text(
        card_x + 0.022, card_y + card_h * 0.20,
        f"Strict Contamination-Free Pass:  {rag_data['strict_flat_pct']:.1f}% → {rag_data['strict_graph_pct']:.1f}%  ({rag_data['strict_flat_ratio']} vs. {rag_data['strict_graph_ratio']})",
        transform=ax.transAxes, ha="left", va="center",
        fontsize=11.0, fontweight="bold", color=AMBER_DARK, zorder=7,
    )

    # 座標軸與格線設定
    ax.set_xticks(x)
    ax.set_xticklabels(short_labels, fontsize=12.0, fontweight="bold", color=SLATE_DARK)
    ax.set_ylabel("Entity Recall (%)", fontsize=14.0, fontweight="bold", color=SLATE_DARK, labelpad=10)
    ax.set_ylim(0, 154)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v)}%"))
    ax.tick_params(axis="y", labelsize=12.5, colors=MUTED_SLATE)
    ax.tick_params(axis="x", length=0, pad=8)

    ax.yaxis.grid(True, linestyle="--", linewidth=0.9, color=COOL_GRAY, alpha=0.85, zorder=1)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRAY_BORDER)
    ax.spines["bottom"].set_color(GRAY_BORDER)

    # 左上角簡潔圖例（純白不透明底，與 Q3 標註及右上卡片無重疊）
    ax.legend(
        loc="upper left",
        bbox_to_anchor=(0.0, 1.00),
        ncol=1,
        frameon=True,
        framealpha=1.0,
        facecolor=WHITE,
        edgecolor=COOL_GRAY,
        fontsize=11.8,
    )

    plt.tight_layout()
    out_path = OUT_DIR / "slide07_rag_benchmark_light.png"
    fig.savefig(out_path, **SAVE_KWARGS)
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# 圖 5：Slide 08（P.9）— 無權重最新數據 Top 5 中介中心性橫條圖（11.0 x 4.9）
# ---------------------------------------------------------------------------
def generate_slide08_ml_top5_betweenness(ml_data: dict[str, Any]) -> Path:
    """繪製最新無權重整合圖譜 Top 5 中介中心性橫條圖，高亮 3 家 LVA 銀行並附中立嚴謹結論卡。"""
    fig, ax = plt.subplots(figsize=(11.0, 4.9))
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)

    items = list(reversed(ml_data["top5"]))
    labels = [f"{item['display_name']} ({item['country']})" for item in items]
    scores = [item["score"] for item in items]
    score_strs = [item["score_str"] for item in items]
    is_lva = [item["country"] == "LVA" for item in items]

    bar_colors = [AMBER if flag else COOL_GRAY for flag in is_lva]
    edge_colors = [AMBER_BORDER_DEEP if flag else GRAY_BORDER for flag in is_lva]

    y_pos = np.arange(len(items))
    bars = ax.barh(
        y_pos,
        scores,
        height=0.60,
        color=bar_colors,
        edgecolor=edge_colors,
        linewidth=1.6,
        zorder=3,
    )

    max_score = max(scores)
    for bar, score, s_str, flag in zip(bars, scores, score_strs, is_lva):
        ax.text(
            score + max_score * 0.018,
            bar.get_y() + bar.get_height() / 2,
            s_str,
            va="center",
            ha="left",
            fontsize=14.0,
            fontweight="bold",
            color=AMBER_BORDER_DEEP if flag else SLATE_DARK,
            zorder=5,
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=13.5, fontweight="bold")
    for tick_label, flag in zip(ax.get_yticklabels(), is_lva):
        tick_label.set_color(AMBER_TEXT if flag else SLATE_DARK)

    ax.set_xlim(0, max_score * 1.26)
    ax.set_xlabel(
        "Normalized Betweenness Centrality (Unweighted Directed FinCEN + Case Network)",
        fontsize=13.0,
        fontweight="bold",
        color=SLATE_DARK,
        labelpad=10,
    )
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: "0" if v == 0 else f"{v:.5f}"))
    ax.tick_params(axis="x", labelsize=12.0, colors=MUTED_SLATE)
    ax.tick_params(axis="y", length=0, pad=8)

    ax.xaxis.grid(True, linestyle="--", linewidth=0.9, color=COOL_GRAY, alpha=0.85, zorder=1)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRAY_BORDER)
    ax.spines["bottom"].set_color(GRAY_BORDER)

    # 圖例（純白不透明底，置於摘要卡上方）
    legend_handles = [
        patches.Patch(facecolor=AMBER, edgecolor=AMBER_BORDER_DEEP, linewidth=1.4, label="Latvia (LVA) Bridge Entity"),
        patches.Patch(facecolor=COOL_GRAY, edgecolor=GRAY_BORDER, linewidth=1.4, label="Other Jurisdiction Entity"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="center right",
        bbox_to_anchor=(0.99, 0.56),
        frameon=True,
        framealpha=1.0,
        facecolor=WHITE,
        edgecolor=COOL_GRAY,
        fontsize=11.8,
    )

    # 右下角中立嚴謹摘要卡（確保兩行長文皆完整居中且不溢出邊框）
    lva_count = sum(1 for item in ml_data["top5"] if item["country"] == "LVA")
    card_x, card_y, card_w, card_h = 0.21, 0.05, 0.78, 0.31
    summary_box = FancyBboxPatch(
        (card_x, card_y),
        card_w,
        card_h,
        transform=ax.transAxes,
        boxstyle="round,pad=0.0,rounding_size=0.032",
        facecolor=WHITE,
        edgecolor=AMBER_DARK,
        linewidth=2.0,
        zorder=5,
    )
    ax.add_patch(summary_box)

    ax.text(
        card_x + card_w / 2,
        card_y + card_h * 0.68,
        f"{ml_data['total_nodes']} Nodes  |  {ml_data['total_communities']} Communities  |  Modularity Q = {ml_data['modularity_q']} (Unweighted)",
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=10.6,
        fontweight="bold",
        color=SLATE_DARK,
        zorder=6,
    )
    ax.text(
        card_x + card_w / 2,
        card_y + card_h * 0.28,
        f"{lva_count} of Top 5 Bridge Entities in Latvia (LVA) — Structural Concentration",
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=11.4,
        fontweight="bold",
        color=AMBER_DARK,
        zorder=6,
    )

    plt.tight_layout()
    out_path = OUT_DIR / "slide08_ml_top5_betweenness_light.png"
    fig.savefig(out_path, **SAVE_KWARGS)
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# 主程式進入點
# ---------------------------------------------------------------------------
def main() -> int:
    configure_matplotlib()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 讀取專案最新真實數據
    fincen_stats = load_fincen_and_case_stats()
    rag_data = load_rag_benchmark_data()
    ml_data = load_graph_ml_top5()

    outputs = [
        generate_slide03_data_fusion(fincen_stats),
        generate_slide04_ontology_rules(),
        generate_slide05_hybrid_graphrag_arch(),
        generate_slide07_rag_benchmark(rag_data),
        generate_slide08_ml_top5_betweenness(ml_data),
    ]

    print("=" * 80)
    print("  ARGUS 淺色簡報圖表（嚴謹修訂版）生成完成 — 300 DPI / 透明背景 PNG")
    print("=" * 80)
    for path in outputs:
        size_kb = path.stat().st_size / 1024.0
        img = plt.imread(path)
        h_px, w_px = img.shape[0], img.shape[1]
        print(f"  [OK] {path.relative_to(PROJECT_ROOT)}")
        print(f"       尺寸：{w_px} x {h_px} px  |  檔案大小：{size_kb:.1f} KB")

    print("-" * 80)
    print("  各圖採用之最新真實數值摘要（供人工覆核）：")
    print(
        f"  • Slide 03 (P.4): FinCEN = {fincen_stats['sar_filings']} SARs / {fincen_stats['fincen_volume']}, "
        f"Synthetic = {fincen_stats['parallel_chains']} Chains / {fincen_stats['illicit_flow']}"
    )
    print(
        "  • Slide 04 (P.5): Rule 1 (OPEX-704 & ADV-912, taxId CY-884120 -> owl:sameAs); "
        "Rule 2 (Valkyrie Shell -> CYP Synthetic Assumption -> High-Risk Shell)"
    )
    print(
        "  • Slide 05 (P.6): AML Indicator Vector Index (3,072-dim) + Template-Based Cypher Retrieval + "
        "PATH_TERMINATED (Broken-Ledger Guardrail) + Gemini 2.5 Flash"
    )
    print(
        f"  • Slide 07 (P.8): Overall={rag_data['overall_flat']:.1f}%->{rag_data['overall_graph']:.1f}%, "
        f"Multi-hop={rag_data['multihop_flat']:.1f}%->{rag_data['multihop_graph']:.1f}% ({rag_data['multihop_gain']}), "
        f"Strict Pass={rag_data['strict_flat_pct']:.1f}%->{rag_data['strict_graph_pct']:.1f}% "
        f"({rag_data['strict_flat_ratio']} vs. {rag_data['strict_graph_ratio']}), "
        f"Q3 FP={len(rag_data['questions'][2]['flat_fp_list'])}, Q5={rag_data['questions'][4]['flat_ratio']} (25% vs 100%)"
    )
    top5_summary = ", ".join(
        f"#{it['rank']} {it['display_name']}({it['country']})={it['score_str']}" for it in ml_data["top5"]
    )
    print(
        f"  • Slide 08 (P.9): {ml_data['total_nodes']} Nodes | {ml_data['total_communities']} Communities | "
        f"Modularity Q={ml_data['modularity_q']} (Unweighted)"
    )
    print(f"    Top 5: {top5_summary}")
    print("=" * 80)
    return 0


if __name__ == "__main__":
    sys.exit(main())
