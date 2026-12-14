#!/usr/bin/env python3
"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 圖機器學習分析管線 (Graph ML Pipeline)

功能說明：
1. 從本機 Neo4j 讀取 FinCEN 真實交易邊（ORIGINATOR / BENEFITS）與
   PROJECT_BLACKBOX 案件金流邊（PAID_TO / ROUTED_TO / BENEFICIAL_OWNER_OF / EXEMPTED_RULE）
   及共享 Country 關聯，以 NetworkX 建構有向加權交易網路圖。
2. 計算全圖中介中心性（Betweenness Centrality）與案件子圖正規化風險值（mlRiskScore, 0.0~1.0）。
3. 於無向投影圖執行 Louvain 社群偵測（python-louvain），取得各節點 communityId 與模組度 Q 值。
4. 使用 UNWIND 搭配 elementId(n) 批次將 betweennessScore、communityId、mlRiskScore 寫回 Neo4j。
5. 產出 2 張 300 DPI 深色簡報風英文圖表至 `docs/figures/`，並自動生成洞見報告 `docs/GRAPH_ML_INSIGHTS.md`。
"""

from __future__ import annotations

import os
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# 設定 Matplotlib 快取目錄以避免權限警告
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_blackbox")

import community as community_louvain
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import networkx as nx
import numpy as np
from dotenv import load_dotenv
from neo4j import GraphDatabase

# 專案路徑常數
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_ROOT / "docs"
FIGURES_DIR = DOCS_DIR / "figures"
INSIGHTS_MD_PATH = DOCS_DIR / "GRAPH_ML_INSIGHTS.md"

# 深色專業簡報視覺配色（延續 Phase 1 EDA Cyber-Forensic Dark Theme）
BG_COLOR = "#0B1120"
PANEL_COLOR = "#111827"
GRID_COLOR = "#1F2937"
TEXT_PRIMARY = "#F9FAFB"
TEXT_SECONDARY = "#9CA3AF"
ACCENT_CYAN = "#38BDF8"
ACCENT_TEAL = "#2DD4BF"
ACCENT_AMBER = "#F59E0B"
ACCENT_VIOLET = "#A78BFA"
ACCENT_ROSE = "#FB7185"

# 案件核心節點標籤優先排序（決定主類別顯示名稱）
CASE_LABEL_PRIORITY = [
    "FinancialEntity",
    "VendorEntity",
    "ShellCompany",
    "BeneficiaryTrust",
    "Person",
    "InternalAccount",
    "Entity",
    "Country",
]


def apply_dark_style() -> None:
    """套用與 Phase 1 EDA 一致之深色專業簡報風格至 Matplotlib 全域設定。"""
    plt.rcParams.update(
        {
            "figure.facecolor": BG_COLOR,
            "axes.facecolor": PANEL_COLOR,
            "axes.edgecolor": "#374151",
            "axes.labelcolor": TEXT_PRIMARY,
            "axes.titlecolor": TEXT_PRIMARY,
            "xtick.color": TEXT_SECONDARY,
            "ytick.color": TEXT_PRIMARY,
            "text.color": TEXT_PRIMARY,
            "grid.color": GRID_COLOR,
            "grid.linestyle": "--",
            "grid.linewidth": 0.7,
            "font.family": "DejaVu Sans",
            "axes.titlesize": 14,
            "axes.titleweight": "bold",
            "axes.labelsize": 11,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
        }
    )


def get_neo4j_driver():
    """讀取 .env 並建立 Neo4j Driver 連線。"""
    load_dotenv(PROJECT_ROOT / ".env")
    uri = os.getenv("NEO4J_URI", "neo4j://127.0.0.1:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "")
    database = os.getenv("NEO4J_DATABASE", "neo4j")
    if not password:
        raise RuntimeError("環境變數 NEO4J_PASSWORD 未設定，請檢查 .env 檔案。")
    driver = GraphDatabase.driver(uri, auth=(user, password))
    driver.verify_connectivity()
    return driver, database


def pick_primary_label(labels: list[str]) -> str:
    """依契約優先順序挑選節點的主要語意標籤。"""
    for lbl in CASE_LABEL_PRIORITY:
        if lbl in labels:
            return lbl
    return labels[0] if labels else "Unknown"


def build_transaction_graph(session) -> tuple[nx.DiGraph, dict[str, dict[str, Any]]]:
    """
    從 Neo4j 抽取 FinCEN 真實交易邊、PROJECT_BLACKBOX 案件金流邊與共享 Country 關聯，
    建構有向加權圖 `G_dir` 與節點中繼資料字典 `node_meta`。
    """
    G = nx.DiGraph()
    node_meta: dict[str, dict[str, Any]] = {}

    def register_node(
        eid: str,
        node_id: str | None,
        name: str | None,
        labels: list[str],
        country: str | None = None,
        case_tag: str | None = None,
    ) -> None:
        if eid not in node_meta:
            primary_lbl = pick_primary_label(labels)
            display_name = name or node_id or eid
            node_meta[eid] = {
                "elementId": eid,
                "id": node_id or display_name,
                "name": display_name,
                "labels": labels,
                "category": primary_lbl,
                "country": country or "N/A",
                "caseTag": case_tag,
                "tx_count": 0,
                "total_volume": 0.0,
            }
            G.add_node(eid, **node_meta[eid])

    # 1. 讀取 FinCEN 真實交易邊：orig <-[:ORIGINATOR]- Filing -[:BENEFITS]-> bene
    fincen_edges = session.run(
        """
        MATCH (orig:Entity)<-[:ORIGINATOR]-(f:Filing)-[:BENEFITS]->(bene:Entity)
        WITH orig, bene,
             sum(coalesce(toFloat(f.amount), 0.0)) AS totalAmount,
             count(f) AS txCount
        OPTIONAL MATCH (orig)-[:COUNTRY]->(oc:Country)
        WITH orig, bene, totalAmount, txCount, head(collect(DISTINCT oc.code)) AS origIso
        OPTIONAL MATCH (bene)-[:COUNTRY]->(bc:Country)
        WITH orig, bene, totalAmount, txCount, origIso, head(collect(DISTINCT bc.code)) AS beneIso
        RETURN elementId(orig) AS srcEid, orig.id AS srcId, orig.name AS srcName,
               labels(orig) AS srcLabels, coalesce(orig.country, origIso) AS srcCountry,
               elementId(bene) AS dstEid, bene.id AS dstId, bene.name AS dstName,
               labels(bene) AS dstLabels, coalesce(bene.country, beneIso) AS dstCountry,
               totalAmount, txCount
        """
    ).data()

    for row in fincen_edges:
        src_eid = row["srcEid"]
        dst_eid = row["dstEid"]
        amount = float(row["totalAmount"] or 0.0)
        tx_count = int(row["txCount"] or 0)

        register_node(
            src_eid, row["srcId"], row["srcName"], row["srcLabels"], row["srcCountry"]
        )
        register_node(
            dst_eid, row["dstId"], row["dstName"], row["dstLabels"], row["dstCountry"]
        )

        # 累計節點總交易筆數與金額
        node_meta[src_eid]["tx_count"] += tx_count
        node_meta[src_eid]["total_volume"] += amount
        node_meta[dst_eid]["tx_count"] += tx_count
        node_meta[dst_eid]["total_volume"] += amount

        if G.has_edge(src_eid, dst_eid):
            G[src_eid][dst_eid]["weight"] += max(amount, 1.0)
            G[src_eid][dst_eid]["tx_count"] += tx_count
        else:
            G.add_edge(
                src_eid,
                dst_eid,
                weight=max(amount, 1.0),
                tx_count=tx_count,
                edge_type="FINCEN_FLOW",
            )

    # 2. 讀取 PROJECT_BLACKBOX 案件關係邊（區分金流邊 PAID_TO/ROUTED_TO 與非金流所有權/合規邊 BENEFICIAL_OWNER_OF/EXEMPTED_RULE）
    #    註：非金流邊金額為 0.0，絕不以任意假金額補值；Betweenness 與 Louvain 均採無權重拓樸計算。
    case_edges = session.run(
        """
        MATCH (a {caseTag: "PROJECT_BLACKBOX"})-[r:PAID_TO|ROUTED_TO|BENEFICIAL_OWNER_OF|EXEMPTED_RULE]->(b {caseTag: "PROJECT_BLACKBOX"})
        RETURN elementId(a) AS srcEid, a.id AS srcId, a.name AS srcName,
               labels(a) AS srcLabels, a.jurisdictionCode AS srcCountry, a.caseTag AS srcTag,
               elementId(b) AS dstEid, b.id AS dstId, b.name AS dstName,
               labels(b) AS dstLabels, b.jurisdictionCode AS dstCountry, b.caseTag AS dstTag,
               type(r) AS relType,
               coalesce(toFloat(r.amount), 0.0) AS amount
        """
    ).data()

    for row in case_edges:
        src_eid = row["srcEid"]
        dst_eid = row["dstEid"]
        rel_type = row["relType"]
        is_monetary = rel_type in ("PAID_TO", "ROUTED_TO")
        amount = float(row["amount"] or 0.0) if is_monetary else 0.0

        register_node(
            src_eid,
            row["srcId"],
            row["srcName"],
            row["srcLabels"],
            row["srcCountry"],
            row["srcTag"],
        )
        register_node(
            dst_eid,
            row["dstId"],
            row["dstName"],
            row["dstLabels"],
            row["dstCountry"],
            row["dstTag"],
        )

        if is_monetary:
            node_meta[src_eid]["tx_count"] += 1
            node_meta[src_eid]["total_volume"] += amount
            node_meta[dst_eid]["tx_count"] += 1
            node_meta[dst_eid]["total_volume"] += amount

        if G.has_edge(src_eid, dst_eid):
            G[src_eid][dst_eid]["monetary_amount"] = (
                G[src_eid][dst_eid].get("monetary_amount", 0.0) + amount
            )
            G[src_eid][dst_eid]["tx_count"] += 1 if is_monetary else 0
        else:
            G.add_edge(
                src_eid,
                dst_eid,
                weight=1.0,
                monetary_amount=amount,
                tx_count=1 if is_monetary else 0,
                edge_type=rel_type,
                edge_domain="FUND_FLOW" if is_monetary else "OWNERSHIP_OR_COMPLIANCE",
            )

    # 3. 納入共享 Country 關聯（將案件空殼公司與同管轄區 FinCEN 實體於無向投影中串聯）
    # 註：有向邊方向皆指向 :Country（出度為 0），因此不會扭曲有向中介中心性，
    #     但可讓案件節點於 Louvain 無向社群偵測中取得具金融意義的社群歸屬。
    country_links = session.run(
        """
        MATCH (s {caseTag: "PROJECT_BLACKBOX"})-[:REGISTERED_IN]->(c:Country)
        WITH collect(DISTINCT c) AS caseCountries
        UNWIND caseCountries AS c
        OPTIONAL MATCH (sCase {caseTag: "PROJECT_BLACKBOX"})-[:REGISTERED_IN]->(c)
        WITH c, collect(DISTINCT {
            eid: elementId(sCase), id: sCase.id, name: sCase.name,
            labels: labels(sCase), country: c.code, caseTag: sCase.caseTag
        }) AS caseNodes
        OPTIONAL MATCH (eFin:Entity)-[:COUNTRY]->(c)
        WHERE (eFin)<-[:ORIGINATOR]-(:Filing) OR (eFin)<-[:BENEFITS]-(:Filing)
        RETURN elementId(c) AS cEid, c.code AS cCode, c.name AS cName, labels(c) AS cLabels,
               caseNodes,
               collect(DISTINCT {
                   eid: elementId(eFin), id: eFin.id, name: eFin.name,
                   labels: labels(eFin), country: c.code, caseTag: null
               }) AS finNodes
        """
    ).data()

    for row in country_links:
        c_eid = row["cEid"]
        register_node(
            c_eid, row["cCode"], row["cName"], row["cLabels"], row["cCode"], None
        )
        for item in row["caseNodes"] + row["finNodes"]:
            if not item or not item.get("eid"):
                continue
            n_eid = item["eid"]
            if n_eid not in node_meta:
                register_node(
                    n_eid,
                    item["id"],
                    item["name"],
                    item["labels"],
                    item["country"],
                    item["caseTag"],
                )
            if not G.has_edge(n_eid, c_eid):
                G.add_edge(
                    n_eid,
                    c_eid,
                    weight=1.0,
                    tx_count=1,
                    edge_type="SHARED_COUNTRY",
                )

    return G, node_meta


def compute_graph_ml(
    G_dir: nx.DiGraph, node_meta: dict[str, dict[str, Any]]
) -> tuple[dict[str, float], dict[str, int], dict[str, float], float]:
    """
    計算全圖中介中心性（Betweenness Centrality）、Louvain 社群與模組度 Q，
    以及 PROJECT_BLACKBOX 案件子圖正規化風險值（mlRiskScore, 0.0 ~ 1.0）。
    """
    # 1. 全圖有向中介中心性（Normalized Betweenness Centrality）
    betweenness: dict[str, float] = nx.betweenness_centrality(G_dir, normalized=True)

    # 2. 無向投影圖執行 Louvain 社群偵測（統一邊權重為 1.0，確保與無權重拓樸分析方法論一致）
    G_undir = G_dir.to_undirected()
    nx.set_edge_attributes(G_undir, 1.0, "weight")
    partition: dict[str, int] = community_louvain.best_partition(
        G_undir, weight="weight", random_state=42
    )
    modularity_q: float = float(
        community_louvain.modularity(partition, G_undir, weight="weight")
    )

    # 3. 計算 mlRiskScore（0.0 ~ 1.0）：
    #    - 針對非案件節點：以全圖 betweennessScore 進行 Min-Max 正規化
    #    - 針對 PROJECT_BLACKBOX 案件節點：於案件無向子圖計算結構中心性（結合子圖中介中心性與度數中心性）
    #      再進行 Min-Max 正規化至 [0.15, 1.0]，供前端 Cytoscape.js ML Risk Overlay 清晰呈現節點尺寸差異。
    ml_risk: dict[str, float] = {}

    non_case_eids = [
        eid
        for eid, m in node_meta.items()
        if m["caseTag"] != "PROJECT_BLACKBOX" and m["category"] != "Country"
    ]
    max_global_bc = max((betweenness.get(eid, 0.0) for eid in non_case_eids), default=1.0)
    if max_global_bc <= 0.0:
        max_global_bc = 1.0

    for eid in non_case_eids:
        ml_risk[eid] = round(betweenness.get(eid, 0.0) / max_global_bc, 6)

    case_eids = [
        eid for eid, m in node_meta.items() if m["caseTag"] == "PROJECT_BLACKBOX"
    ]
    if case_eids:
        G_case = G_undir.subgraph(case_eids).copy()
        case_bc = nx.betweenness_centrality(G_case, normalized=True)
        case_deg = nx.degree_centrality(G_case)

        # 結合案件子圖中介中心性（70%）與度數中心性（30%），確保端點與樞紐皆具區辨度
        raw_case_scores = {
            eid: 0.70 * case_bc.get(eid, 0.0) + 0.30 * case_deg.get(eid, 0.0)
            for eid in case_eids
        }
        min_s = min(raw_case_scores.values())
        max_s = max(raw_case_scores.values())
        span = max_s - min_s

        for eid, raw_val in raw_case_scores.items():
            if span > 1e-12:
                norm_val = (raw_val - min_s) / span
                # 映射至 [0.15, 1.0] 區間，避免邊緣案件節點過小
                ml_risk[eid] = round(0.15 + 0.85 * norm_val, 6)
            else:
                ml_risk[eid] = 0.5

    return betweenness, partition, ml_risk, modularity_q


def write_back_to_neo4j(
    session,
    node_meta: dict[str, dict[str, Any]],
    betweenness: dict[str, float],
    partition: dict[str, int],
    ml_risk: dict[str, float],
    modularity_q: float,
    total_communities: int,
    total_nodes: int,
) -> int:
    """以 UNWIND + elementId(n) 批次將 Graph ML 指標與全圖 Modularity Q 中繼資料寫回 Neo4j。"""
    rows = []
    for eid, meta in node_meta.items():
        # 跳過 Country 輔助橋接節點，專注回寫至金融實體與案件節點
        if meta["category"] == "Country":
            continue
        rows.append(
            {
                "elementId": eid,
                "betweennessScore": round(float(betweenness.get(eid, 0.0)), 8),
                "communityId": int(partition.get(eid, -1)),
                "mlRiskScore": round(float(ml_risk.get(eid, 0.0)), 6),
            }
        )

    batch_size = 500
    total_updated = 0
    for start in range(0, len(rows), batch_size):
        batch = rows[start : start + batch_size]
        res = session.run(
            """
            UNWIND $rows AS row
            MATCH (n)
            WHERE elementId(n) = row.elementId
            SET n.betweennessScore = row.betweennessScore,
                n.communityId = row.communityId,
                n.mlRiskScore = row.mlRiskScore
            RETURN count(n) AS updated
            """,
            rows=batch,
        ).single()
        total_updated += int(res["updated"])

    # 持久化全圖 Louvain Modularity Q 與執行中繼資料，供 /api/ml/metrics 動態讀取
    session.run(
        """
        MERGE (m:GraphMLMetadata {id: 'LATEST'})
        SET m.modularityQ = $modularityQ,
            m.totalCommunities = $totalCommunities,
            m.totalNodes = $totalNodes,
            m.computedAt = $computedAt,
            m.graphScope = 'FinCEN_SAR + PROJECT_BLACKBOX (Unweighted Topology)'
        """,
        modularityQ=round(float(modularity_q), 6),
        totalCommunities=int(total_communities),
        totalNodes=int(total_nodes),
        computedAt=datetime.now(timezone.utc).isoformat(),
    )
    return total_updated


def plot_top_betweenness(top10: list[dict[str, Any]], out_path: Path) -> None:
    """繪製前 10 大高中介中心性實體水平長條圖（300 DPI 深色簡報風英文圖表）。"""
    apply_dark_style()
    fig, ax = plt.subplots(figsize=(12.5, 6.8), dpi=300)

    # 反轉順序讓第一名顯示於最上方
    items = list(reversed(top10))
    labels = [
        (item["name"][:38] + "...") if len(item["name"]) > 41 else item["name"]
        for item in items
    ]
    scores = [item["betweennessScore"] for item in items]
    tx_counts = [item["tx_count"] for item in items]

    # 漸層色系強調前三名核心轉運樞紐
    colors = [
        ACCENT_ROSE if i >= len(items) - 3 else ACCENT_CYAN
        for i in range(len(items))
    ]

    y_pos = np.arange(len(items))
    bars = ax.barh(y_pos, scores, color=colors, height=0.66, edgecolor="none", alpha=0.92)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=9.8)
    ax.set_xlabel("Normalized Betweenness Centrality Score", labelpad=10)
    ax.set_title(
        "Top 10 Structural Transit Hubs by Betweenness Centrality",
        loc="left",
        pad=26,
        fontsize=14.5,
        fontweight="bold",
    )
    ax.text(
        0.0,
        1.025,
        "Directed FinCEN + Project Blackbox Fund-Flow Network  |  Annotated with Total SAR Transaction Count",
        fontsize=9.8,
        color=ACCENT_AMBER,
        fontweight="bold",
        transform=ax.transAxes,
    )

    max_score = max(scores) if scores else 0.1
    ax.set_xlim(0, max_score * 1.38)
    ax.grid(axis="x", alpha=0.45)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for bar, score, tx in zip(bars, scores, tx_counts):
        ax.text(
            bar.get_width() + max_score * 0.018,
            bar.get_y() + bar.get_height() / 2,
            f"{score:.6f}  ({tx:,} txns)",
            va="center",
            ha="left",
            fontsize=9.2,
            color=TEXT_PRIMARY,
            fontweight="bold",
        )

    # 圖例說明
    from matplotlib.patches import Patch

    legend_handles = [
        Patch(facecolor=ACCENT_ROSE, label="Tier-1 Chokepoint Hubs (Top 3)"),
        Patch(facecolor=ACCENT_CYAN, label="Tier-2 Correspondent Transit Hubs (Rank 4–10)"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="lower right",
        frameon=True,
        facecolor=BG_COLOR,
        edgecolor="#374151",
        fontsize=9.0,
    )

    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=BG_COLOR, bbox_inches="tight")
    plt.close(fig)


def plot_community_distribution(
    top10_comms: list[tuple[int, int]],
    total_communities: int,
    modularity_q: float,
    total_nodes: int,
    out_path: Path,
) -> None:
    """繪製前 10 大 Louvain 社群規模分佈圖（300 DPI 深色簡報風英文圖表）。"""
    apply_dark_style()
    fig, ax = plt.subplots(figsize=(11.8, 6.4), dpi=300)

    comm_labels = [f"C-{cid}" for cid, _ in top10_comms]
    sizes = [cnt for _, cnt in top10_comms]
    x_pos = np.arange(len(comm_labels))

    palette = [
        ACCENT_VIOLET if i < 3 else ACCENT_TEAL for i in range(len(comm_labels))
    ]
    bars = ax.bar(x_pos, sizes, color=palette, width=0.62, edgecolor="none", alpha=0.92)

    ax.set_xticks(x_pos)
    ax.set_xticklabels(comm_labels, fontsize=10, fontweight="bold")
    ax.set_xlabel("Louvain Community Cluster ID (Top 10 Largest)", labelpad=10)
    ax.set_ylabel("Number of Member Entities", labelpad=10)
    ax.set_title(
        "Top 10 Louvain Modularity Communities by Network Size",
        loc="left",
        pad=26,
        fontsize=14.5,
        fontweight="bold",
    )
    ax.text(
        0.0,
        1.025,
        f"Total Detected Communities: {total_communities:,}  |  Modularity Q = {modularity_q:.4f}  |  Total Nodes: {total_nodes:,}",
        fontsize=9.8,
        color=ACCENT_AMBER,
        fontweight="bold",
        transform=ax.transAxes,
    )

    max_size = max(sizes) if sizes else 10
    ax.set_ylim(0, max_size * 1.18)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.grid(axis="y", alpha=0.45)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for bar, sz in zip(bars, sizes):
        share_pct = (sz / total_nodes * 100.0) if total_nodes > 0 else 0.0
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max_size * 0.02,
            f"{sz:,}\n({share_pct:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=8.8,
            color=TEXT_PRIMARY,
            fontweight="bold",
        )

    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=BG_COLOR, bbox_inches="tight")
    plt.close(fig)


def generate_insights_markdown(
    G_dir: nx.DiGraph,
    G_undir_edges: int,
    node_meta: dict[str, dict[str, Any]],
    betweenness: dict[str, float],
    partition: dict[str, int],
    ml_risk: dict[str, float],
    modularity_q: float,
    top10_bc: list[dict[str, Any]],
    top10_comms: list[tuple[int, int]],
    comm_members: dict[int, list[str]],
    total_communities: int,
    out_path: Path,
) -> None:
    """自動產出雙語（英文 + 繁體中文）圖機器學習洞見報告 `docs/GRAPH_ML_INSIGHTS.md`。"""
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    total_nodes = G_dir.number_of_nodes()
    total_dir_edges = G_dir.number_of_edges()

    # 整理 PROJECT_BLACKBOX 案件子圖節點指標
    case_rows = []
    for eid, meta in node_meta.items():
        if meta["caseTag"] == "PROJECT_BLACKBOX":
            case_rows.append(
                {
                    "id": meta["id"],
                    "name": meta["name"],
                    "category": meta["category"],
                    "betweennessScore": betweenness.get(eid, 0.0),
                    "mlRiskScore": ml_risk.get(eid, 0.0),
                    "communityId": partition.get(eid, -1),
                }
            )
    case_rows.sort(key=lambda r: (-r["mlRiskScore"], r["id"]))

    lines: list[str] = [
        "# Graph Machine Learning Forensic Insights Report (圖機器學習鑑識洞見報告)",
        "",
        f"> **Generated At（自動產出時間）**: {now_str}  ",
        "> **Pipeline Script（執行腳本）**: `scripts/run_graph_ml.py`  ",
        "> **Algorithms（核心演算法）**: Directed Betweenness Centrality (`NetworkX`) & Louvain Modularity Optimization (`python-louvain`)  ",
        "",
        "---",
        "",
        "## 1. Executive Summary & Network Topology（全圖拓樸與總覽摘要）",
        "",
        "| Metric（指標） | Value（數值） | Forensic Interpretation（鑑識意涵） |",
        "| :--- | ---: | :--- |",
        f"| **Total Graph Nodes（全圖節點數）** | `{total_nodes:,}` | FinCEN transaction entities + `PROJECT_BLACKBOX` case entities + shared offshore countries |",
        f"| **Directed Weighted Edges（有向加權邊數）** | `{total_dir_edges:,}` | Aggregated USD fund flows (`ORIGINATOR->BENEFITS`, `PAID_TO`, `ROUTED_TO`, `BENEFICIAL_OWNER_OF`, `EXEMPTED_RULE`, `SHARED_COUNTRY`) |",
        f"| **Undirected Projection Edges（無向投影邊數）** | `{G_undir_edges:,}` | Undirected topological backbone used for Louvain community partitioning |",
        f"| **Louvain Communities Detected（偵測社群總數）** | `{total_communities:,}` | Distinct structural clusters of correspondent banks, shell networks, and regional corridors |",
        f"| **Louvain Modularity Score (Q)（模組度分數）** | `{modularity_q:.4f}` | Strong modular community structure (`Q > 0.4` indicates well-separated regional/institutional clusters) |",
        "",
        "---",
        "",
        "## 2. Top 10 Structural Transit Hubs by Betweenness Centrality（前 10 大高中介中心性轉運樞紐）",
        "",
        "![Top 10 Betweenness Centrality](figures/ml_top_betweenness.png)",
        "",
        "| Rank | Entity Name | Category | Country | Betweenness Score | Total SAR Txns | Community ID |",
        "| ---: | :--- | :--- | :--- | ---: | ---: | ---: |",
    ]

    for idx, item in enumerate(top10_bc, start=1):
        lines.append(
            f"| {idx} | **{item['name']}** | `{item['category']}` | `{item['country']}` | "
            f"`{item['betweennessScore']:.6f}` | `{item['tx_count']:,}` | `C-{item['communityId']}` |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Top 10 Louvain Communities Distribution（前 10 大 Louvain 社群規模分佈）",
            "",
            "![Louvain Community Distribution](figures/ml_community_distribution.png)",
            "",
            "| Rank | Community ID | Member Count | Network Share | Representative Hub Entities（代表性核心實體） |",
            "| ---: | :--- | ---: | ---: | :--- |",
        ]
    )

    for idx, (cid, cnt) in enumerate(top10_comms, start=1):
        share = cnt / total_nodes * 100.0 if total_nodes > 0 else 0.0
        # 依中介中心性排序挑選該社群前 3 名代表實體
        members = comm_members.get(cid, [])
        members_sorted = sorted(
            members,
            key=lambda eid: (betweenness.get(eid, 0.0), node_meta[eid]["tx_count"]),
            reverse=True,
        )
        rep_names = [
            node_meta[eid]["name"]
            for eid in members_sorted
            if node_meta[eid]["category"] != "Country"
        ][:3]
        rep_str = ", ".join(rep_names) if rep_names else "N/A"
        lines.append(
            f"| {idx} | `C-{cid}` | `{cnt:,}` | `{share:.2f}%` | {rep_str} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. PROJECT BLACKBOX Case Subgraph Structural Risk Overlay（案件子圖結構性風險評分回寫結果）",
            "",
            "> **Formula & Methodology Note (`mlRiskScore` = Unsupervised Graph Structural Risk Index)**:  ",
            "> - Retains the legacy API field name `mlRiskScore` for backward compatibility, but represents an **unsupervised structural centrality index** rather than a supervised ML probability of money laundering.  ",
            "> - Formula on undirected `PROJECT_BLACKBOX` subgraph: `raw(v) = 0.70 * Betweenness(v) + 0.30 * Degree(v)`, Min-Max normalized to `[0.15, 1.00]`.  ",
            "> - Non-monetary ownership/compliance edges (`BENEFICIAL_OWNER_OF`, `EXEMPTED_RULE`) carry `amount = 0.0`; global Betweenness & Louvain run on the unweighted heterogeneous investigative topology.",
            "",
            "以下指標已同步透過 `UNWIND` 精準寫回 Neo4j 案件節點（並將 `modularityQ` 持久化至 `:GraphMLMetadata {id: 'LATEST'}`），供前端 Cytoscape.js **Structural Risk Overlay** 動態縮放節點尺寸與標示社群群聚：",
            "",
            "| Node ID | Entity Name | Category | Subgraph `mlRiskScore` | Global `betweennessScore` | Louvain `communityId` |",
            "| :--- | :--- | :--- | ---: | ---: | ---: |",
        ]
    )

    for r in case_rows:
        lines.append(
            f"| `{r['id']}` | {r['name']} | `{r['category']}` | `{r['mlRiskScore']:.4f}` | "
            f"`{r['betweennessScore']:.8f}` | `C-{r['communityId']}` |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 5. Conceptual Financial Audit Insights（概念層次之金融稽核洞見）",
            "",
            "### 5.1 Why Betweenness Centrality Exposes Hidden Laundering Chokepoints（為何中介中心性能揪出原始表格看不見的洗錢咽喉）",
            "- **English**: Traditional tabular SQL queries rank entities purely by total transaction volume or raw filing count, which often spotlights high-volume retail clearing banks while missing low-volume, strategically positioned transit intermediaries. **Betweenness Centrality** measures the fraction of shortest directed fund-flow paths passing through an entity. A bank or shell entity with moderate raw transaction volume but high betweenness acts as a **structural bridge (chokepoint)** linking otherwise disconnected regional corridors (e.g., Baltic / Eastern European originating institutions bridging into USD clearing hubs and offshore secrecy havens). Disrupting or auditing these top betweenness chokepoints yields disproportionate investigative leverage compared to auditing high-degree leaf accounts.",
            "- **繁體中文**：傳統關聯式資料庫表格僅能依「交易總金額」或「申報筆數」排序，容易只聚焦在大型零售清算行，卻遺漏交易量中等但佔據關鍵跨區橋接位置的轉運實體。**中介中心性（Betweenness Centrality）**量化一個節點出現在全圖所有最短金流路徑上的比例；具備高中介中心性的銀行或空殼實體正是跨國洗錢網路的**結構性咽喉（Structural Chokepoint）**——它們串聯了原本互不相連的離岸管轄區與美元清算走廊。稽核單位優先凍結或深查這些咽喉節點，往往能以最小成本截斷整條跨國洗錢鏈。",
            "",
            "### 5.2 Structural Cohesion via Louvain Modularity（Louvain 模組化社群偵測的集團辨識價值）",
            f"- **English**: Achieving a modularity score of **Q = {modularity_q:.4f}** across **{total_communities:,}** detected communities confirms that cross-border SAR transactions are not uniformly random; instead, they self-organize into tightly knit institutional and jurisdictional syndicates. By projecting `PROJECT_BLACKBOX` offshore shell companies (`VGB`, `CYP`, `LVA`) onto the shared-jurisdiction FinCEN backbone, investigators can immediately observe how illicit case vehicles co-cluster with real-world offshore clearing communities.",
            f"- **繁體中文**：全圖於 **{total_communities:,}** 個社群上取得 **Modularity Q = {modularity_q:.4f}**，顯示跨境可疑資金並非隨機流動，而是高度自組織為緊密的代理行與離岸司法管轄區群聚。透過將 `PROJECT_BLACKBOX` 的離岸空殼公司（`VGB`、`CYP`、`LVA`）與真實 FinCEN 共享管轄區網路投影整合，調查員可直覺辨識案件空殼實體落入哪一個現實離岸洗錢群聚，輔助自主探勘代理（Autonomous Graph Agent）鎖定同構犯罪網絡。",
            "",
            "---",
            "",
            "## 6. Algorithmic Limitations & Future Improvements（演算法限制與未來改進方向）",
            "",
            "1. **Unweighted Topological Shortest Paths vs. Monetary Flow Weighting（拓樸最短路徑未考量金額權重）**  ",
            "   - *Limitation*: Standard `nx.betweenness_centrality` treats every hop equally regardless of whether an edge carries `$10K` or `$48.5M`, and ignores multi-edge velocity bursts (smurfing).  ",
            "   - *Future Direction*: Introduce inverse-amount weighted shortest paths (`distance = 1 / log(1 + amount)`) and flow-based centrality metrics (e.g., Current-Flow Betweenness or PageRank with monetary teleportation).",
            "2. **Static Snapshot vs. Temporal Causality（靜態快照忽略時間因果順序）**  ",
            "   - *Limitation*: Aggregating all SAR filings into a static graph can create illusory paths `A -> B -> C` where `B -> C` occurred chronologically before `A -> B`.  ",
            "   - *Future Direction*: Adopt **Temporal Graph Analytics** (`txDate`-constrained time-respecting paths) to enforce strict chronological money-laundering causality.",
            "3. **Louvain Resolution Limit & Stochasticity（Louvain 解析度極限與隨機性）**  ",
            "   - *Limitation*: Louvain modularity optimization suffers from the resolution limit (potentially merging small, tightly knit shell rings into larger regional clusters) and can yield disconnected communities in rare edge cases.  ",
            "   - *Future Direction*: Upgrade to the **Leiden Algorithm** with multi-resolution parameter sweeps and stability consensus clustering.",
            "4. **Inductive Representation Learning（從純拓樸指標邁向圖神經網路 GNN）**  ",
            "   - *Limitation*: Hand-crafted structural features (`betweennessScore`, `communityId`) do not jointly encode node attributes such as `taxId` anomalies, `OffshoreSecrecyHaven` ontology classes, or insider override timestamps (`EXEMPTED_RULE`).  ",
            "   - *Future Direction*: Train a heterogeneous **GraphSAGE / Relational GCN (R-GCN)** model combining structural topology, OWL 2 ontology embeddings, and tabular SAR features for inductive AML risk scoring on unseen entities.",
            "5. **SAR Selection Bias（FinCEN 資料集申報偏差）**  ",
            "   - *Limitation*: As documented in `docs/ONTOLOGY_MAPPING.md`, FinCEN Files reflect only leaked US-correspondent SARs rather than the complete global SWIFT ledger, elevating US/UK/Baltic correspondent hubs in centrality rankings.  ",
            "   - *Future Direction*: Normalize centrality scores against baseline correspondent banking volume (null-model degree-preserving rewiring) to isolate abnormal transit hubs from legitimate tier-1 clearing banks.",
            "",
        ]
    )

    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    print("=" * 78)
    print("  PROJECT BLACKBOX — Graph Machine Learning Pipeline (NetworkX + Louvain)")
    print("=" * 78)

    driver, database = get_neo4j_driver()
    try:
        with driver.session(database=database) as session:
            # 1. 建構交易網路圖
            print("[1/5] 正在從 Neo4j 讀取 FinCEN 交易邊、案件金流邊與共享 Country 關聯...")
            G_dir, node_meta = build_transaction_graph(session)
            G_undir_edges = G_dir.to_undirected().number_of_edges()
            print(
                f"      建圖完成：Nodes={G_dir.number_of_nodes():,}, "
                f"Directed Edges={G_dir.number_of_edges():,}, "
                f"Undirected Edges={G_undir_edges:,}"
            )

            # 2. 計算 Betweenness Centrality、Louvain Communities 與 mlRiskScore
            print("[2/5] 正在計算 Betweenness Centrality、Louvain 社群與案件子圖風險值...")
            betweenness, partition, ml_risk, modularity_q = compute_graph_ml(
                G_dir, node_meta
            )

            # 彙整社群統計
            comm_members: dict[int, list[str]] = defaultdict(list)
            for eid, cid in partition.items():
                comm_members[cid].append(eid)
            comm_counts = Counter({cid: len(m) for cid, m in comm_members.items()})
            total_communities = len(comm_counts)
            top10_comms = comm_counts.most_common(10)

            # 彙整 Top 10 中介中心性實體（排除 Country 橋接節點）
            ranked_entities = [
                {
                    "elementId": eid,
                    "id": meta["id"],
                    "name": meta["name"],
                    "category": meta["category"],
                    "country": meta["country"],
                    "tx_count": meta["tx_count"],
                    "betweennessScore": betweenness.get(eid, 0.0),
                    "communityId": partition.get(eid, -1),
                    "mlRiskScore": ml_risk.get(eid, 0.0),
                }
                for eid, meta in node_meta.items()
                if meta["category"] != "Country"
            ]
            ranked_entities.sort(
                key=lambda x: (x["betweennessScore"], x["tx_count"]), reverse=True
            )
            top10_bc = ranked_entities[:10]

            print(
                f"      計算完成：Total Communities={total_communities:,}, "
                f"Modularity Q={modularity_q:.4f}"
            )
            print("      Top-5 Betweenness Centrality Entities:")
            for rank, item in enumerate(top10_bc[:5], start=1):
                print(
                    f"        #{rank} {item['name']} ({item['country']}) | "
                    f"BC={item['betweennessScore']:.6f} | txns={item['tx_count']:,} | C-{item['communityId']}"
                )

            # 3. 批次寫回 Neo4j（含動態 Modularity Q 中繼資料）
            print("[3/5] 正在使用 UNWIND + elementId(n) 批次寫回 Neo4j...")
            updated_count = write_back_to_neo4j(
                session,
                node_meta,
                betweenness,
                partition,
                ml_risk,
                modularity_q=modularity_q,
                total_communities=total_communities,
                total_nodes=G_dir.number_of_nodes(),
            )
            print(f"      寫回完成：共更新 {updated_count:,} 個節點。")

            # 4. 驗證 Neo4j 寫回筆數
            verify = session.run(
                """
                MATCH (n)
                WHERE n.betweennessScore IS NOT NULL AND n.communityId IS NOT NULL
                RETURN count(n) AS totalWithML,
                       count(CASE WHEN n.caseTag = 'PROJECT_BLACKBOX' THEN 1 END) AS caseWithML
                """
            ).single()
            print(
                f"      Neo4j 驗證查詢：共 {verify['totalWithML']:,} 個節點含 betweennessScore & communityId"
                f"（其中 PROJECT_BLACKBOX 案件節點：{verify['caseWithML']} 個）"
            )

            # 5. 繪製 2 張 300 DPI 深色英文圖表並生成洞見報告
            print("[4/5] 正在輸出 300 DPI 深色簡報風圖表至 docs/figures/...")
            bc_fig_path = FIGURES_DIR / "ml_top_betweenness.png"
            comm_fig_path = FIGURES_DIR / "ml_community_distribution.png"
            plot_top_betweenness(top10_bc, bc_fig_path)
            plot_community_distribution(
                top10_comms,
                total_communities,
                modularity_q,
                G_dir.number_of_nodes(),
                comm_fig_path,
            )
            print(f"      已儲存：{bc_fig_path.relative_to(PROJECT_ROOT)}")
            print(f"      已儲存：{comm_fig_path.relative_to(PROJECT_ROOT)}")

            print("[5/5] 正在自動生成洞見報告 docs/GRAPH_ML_INSIGHTS.md...")
            generate_insights_markdown(
                G_dir=G_dir,
                G_undir_edges=G_undir_edges,
                node_meta=node_meta,
                betweenness=betweenness,
                partition=partition,
                ml_risk=ml_risk,
                modularity_q=modularity_q,
                top10_bc=top10_bc,
                top10_comms=top10_comms,
                comm_members=comm_members,
                total_communities=total_communities,
                out_path=INSIGHTS_MD_PATH,
            )
            print(f"      已儲存：{INSIGHTS_MD_PATH.relative_to(PROJECT_ROOT)}")
            print("=" * 78)
    finally:
        driver.close()


if __name__ == "__main__":
    main()
