#!/usr/bin/env python3
"""
PROJECT BLACKBOX (ARGUS Investigation OS) — FinCEN 知識圖譜探測與 EDA 分析腳本

功能說明：
1. 連線本機 Neo4j 資料庫，自動探測真實 FinCEN 資料集的節點標籤、屬性鍵名與關係拓樸。
2. 依據探測結果自動產生 `docs/ONTOLOGY_MAPPING.md`，完整記錄原始欄位至 OWL 2 本體與外部標準之對映邏輯。
3. 產出 3 張 300 DPI 深色專業簡報風格英文 EDA 統計圖，儲存於 `docs/figures/`。
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# 設定 Matplotlib 快取目錄以避免權限警告
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_blackbox")

import matplotlib
matplotlib.use("Agg")  # 無頭模式繪圖，確保伺服器與腳本執行穩定
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase

# 專案根目錄與輸出路徑
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_ROOT / "docs"
FIGURES_DIR = DOCS_DIR / "figures"
MAPPING_MD_PATH = DOCS_DIR / "ONTOLOGY_MAPPING.md"

# 深色專業簡報視覺配色（Cyber-Forensic Dark Theme）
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


def apply_dark_style() -> None:
    """套用深色專業簡報風格至 Matplotlib 全域設定。"""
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
    """載入 .env 並建立 Neo4j Driver 連線。"""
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


def probe_schema(session) -> dict[str, Any]:
    """自動探測 Neo4j 中 FinCEN 真實 Schema（節點標籤、屬性鍵名、關係類型與模式）。"""
    labels = [r["label"] for r in session.run("CALL db.labels()")]
    rel_types = [r["relationshipType"] for r in session.run("CALL db.relationshipTypes()")]

    target_labels = ["Filing", "Entity", "Country"]
    node_schema: dict[str, dict[str, Any]] = {}

    for lbl in target_labels:
        if lbl not in labels:
            node_schema[lbl] = {"count": 0, "keys": [], "samples": []}
            continue
        res = session.run(
            f"""
            MATCH (n:{lbl})
            WITH n, keys(n) AS ks
            UNWIND (CASE WHEN size(ks) = 0 THEN [null] ELSE ks END) AS k
            RETURN count(DISTINCT n) AS cnt, collect(DISTINCT k) AS propKeys
            """
        ).single()
        samples = session.run(
            f"MATCH (n:{lbl}) RETURN properties(n) AS props LIMIT 3"
        ).data()
        prop_keys = sorted([k for k in (res["propKeys"] or []) if k is not None])
        node_schema[lbl] = {
            "count": res["cnt"],
            "keys": prop_keys,
            "samples": [s["props"] for s in samples],
        }

    # 探測所有關係的來源標籤與目標標籤組合與數量
    rel_patterns = session.run(
        """
        MATCH (a)-[r]->(b)
        RETURN labels(a) AS srcLabels, type(r) AS relType, labels(b) AS dstLabels,
               count(r) AS cnt, collect(DISTINCT keys(r))[0..3] AS sampleRelKeys
        ORDER BY cnt DESC
        """
    ).data()

    return {
        "all_labels": sorted(labels),
        "all_rel_types": sorted(rel_types),
        "node_schema": node_schema,
        "rel_patterns": rel_patterns,
    }


def print_schema_report(schema: dict[str, Any]) -> None:
    """將探測到的 FinCEN 真實 Schema 格式化輸出至終端機。"""
    print("=" * 78)
    print("  FINCEN NEO4J SCHEMA PROBE REPORT")
    print("=" * 78)
    print(f"All Node Labels      : {schema['all_labels']}")
    print(f"All RelationshipTypes: {schema['all_rel_types']}")
    print("-" * 78)

    for lbl, info in schema["node_schema"].items():
        print(f"\n[Label: :{lbl}] Count = {info['count']:,}")
        print(f"  Property Keys: {info['keys']}")
        if info["samples"]:
            print(f"  Sample[0]    : {info['samples'][0]}")

    print("\n" + "-" * 78)
    print("Relationship Patterns:")
    for p in schema["rel_patterns"]:
        src = ":".join(p["srcLabels"])
        dst = ":".join(p["dstLabels"])
        rkeys = sorted({k for ks in (p["sampleRelKeys"] or []) for k in ks})
        print(f"  (:{src}) -[:{p['relType']} {rkeys}]-> (:{dst})  | count = {p['cnt']:,}")
    print("=" * 78)


def infer_field_mapping_row(label: str, prop: str) -> tuple[str, str, str]:
    """依據真實 FinCEN 欄位名稱自動對應至 Ontology 類別/屬性、外部標準與轉換邏輯。"""
    p = prop.lower()
    if label == "Filing":
        if "amount" in p:
            return (
                ":amountUSD (DatatypeProperty, xsd:decimal)",
                "schema:MonetaryAmount / fibo-fnd:MonetaryAmount",
                "Cast numeric transaction amount to USD decimal; aggregate per fund flow edge (:PAID_TO / :ROUTED_TO).",
            )
        if p in ("id", "icij_sar_id", "sar_id", "filing_id"):
            return (
                "Node Identifier (id)",
                "schema:identifier",
                "Retain as background SAR filing reference identifier for provenance auditing.",
            )
        if "date" in p or "begin" in p or "end" in p:
            return (
                "Edge Property: txDate (xsd:date)",
                "schema:startDate / schema:endDate",
                "Normalize ISO-8601 date string for temporal laundering chain reconstruction.",
            )
        if "number" in p or "count" in p or "tx" in p:
            return (
                "Edge Metadata: transactionCount (xsd:integer)",
                "schema:QuantitativeValue",
                "Store aggregated transaction burst count to detect smurfing/structuring.",
            )
        if "originator" in p or "beneficiary" in p or "filer" in p:
            return (
                ":FinancialEntity (Cross-reference attribute)",
                "fibo-be:LegalEntity",
                "Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED).",
            )
        return (
            f"Background Metadata ({prop})",
            "schema:PropertyValue",
            f"Preserved on :Filing node for exploratory forensics and baseline audit.",
        )

    if label == "Entity":
        if p in ("id", "entity_id"):
            return (
                ":FinancialEntity (id)",
                "schema:identifier / fibo-be:LegalEntity",
                "Map to canonical node ID; augmented with case entities (VendorEntity, ShellCompany, BeneficiaryTrust).",
            )
        if "name" in p:
            return (
                ":FinancialEntity (rdfs:label / name)",
                "schema:Organization (schema:name) / fibo-be:LegalEntity",
                "Standardize English display name for Cytoscape visualization and GraphRAG citation.",
            )
        if "country" in p or "jurisdiction" in p:
            return (
                ":registeredIn -> :Jurisdiction",
                "schema:Country",
                "Resolve ISO country reference to :Country node linked via :REGISTERED_IN / :COUNTRY.",
            )
        if "location" in p or "address" in p or "city" in p:
            return (
                "Entity Metadata (location)",
                "schema:PostalAddress",
                "Retain geographical hint for offshore hub clustering.",
            )
        return (
            f":FinancialEntity Metadata ({prop})",
            "schema:Organization",
            f"Retained on background :Entity nodes alongside Graph ML metrics (:betweennessScore, communityId).",
        )

    if label == "Country":
        if p in ("code", "iso", "iso3", "country_code", "id"):
            return (
                ":Jurisdiction (code / ISO 3166-1 alpha-3)",
                "schema:Country (schema:identifier)",
                "Canonical ISO-3 key; VGB, CYP, LVA classified via :INSTANCE_OF -> :OffshoreSecrecyHaven.",
            )
        if "name" in p:
            return (
                ":Jurisdiction (rdfs:label / name)",
                "schema:Country (schema:name)",
                "English sovereign jurisdiction label used in risk subsumption reports.",
            )
        return (
            f":Jurisdiction Metadata ({prop})",
            "schema:Country",
            "Retained as jurisdiction attribute for regulatory risk scoring.",
        )

    return ("N/A", "N/A", "Preserved as raw background attribute.")


def infer_rel_mapping_row(rel_type: str, src: str, dst: str) -> tuple[str, str, str]:
    """將真實 FinCEN 關係類型對應至 Ontology 物件屬性與外部標準。"""
    rt = rel_type.upper()
    if "ORIGIN" in rt or "SENT" in rt or "PAY" in rt:
        return (
            ":paidTo / :routedTo (ObjectProperty)",
            "fibo-fnd:hasSender / schema:sender",
            f"Maps background SAR flow ({src} -> {dst}) into directed AML fund-flow topology.",
        )
    if "BENEFIT" in rt or "RECEIV" in rt:
        return (
            ":routedTo (ObjectProperty)",
            "fibo-fnd:hasRecipient / schema:recipient",
            f"Links reported SAR disbursement ({src} -> {dst}) to downstream receiving entity.",
        )
    if "COUNTRY" in rt or "LOCAT" in rt or "REGIST" in rt:
        return (
            ":registeredIn (ObjectProperty)",
            "schema:addressCountry / fibo-be:isDomiciledIn",
            f"Aligns entity jurisdiction ({src} -> {dst}) with :Jurisdiction hierarchy for HighRiskShellEntity inference.",
        )
    if "FILE" in rt or "CONCERN" in rt or "REPORT" in rt:
        return (
            "Provenance Relation (SAR Reporting)",
            "schema:Report / fibo-be:LegalEntity",
            f"Records reporting institution oversight ({src} -> {dst}); preserved for network degree & centrality context.",
        )
    return (
        f"Background Graph Relation (:{rel_type})",
        "schema:relatedTo",
        f"Preserved in Neo4j background graph ({src} -> {dst}) for NetworkX structural analysis.",
    )


def generate_ontology_mapping_md(schema: dict[str, Any]) -> None:
    """自動生成 docs/ONTOLOGY_MAPPING.md。"""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines: list[str] = [
        "# FinCEN to OWL 2 DL Ontology Mapping Specification",
        "",
        f"> **自動探測產出時間**：{now_str}  ",
        "> **來源資料庫**：Local Neo4j FinCEN Files Knowledge Graph  ",
        "> **目標形式化本體**：`ontology/blackbox_aml.ttl` (`http://argus.blackbox.org/ontology/aml#`)",
        "",
        "本文件由 `scripts/eda_fincen.py` 直接連線本機 Neo4j 探測真實 FinCEN Schema 後自動生成，記錄原始 FinCEN 節點屬性與關係如何對應至 **PROJECT BLACKBOX (ARGUS Investigation OS)** 的 OWL 2 DL 領域本體與外部語意標準（Schema.org 與 FIBO）。",
        "",
        "---",
        "",
        "## 1. Probed FinCEN Graph Inventory",
        "",
        "| Raw FinCEN Label | Node Count | Probed Property Keys |",
        "| :--- | ---: | :--- |",
    ]

    for lbl in ["Filing", "Entity", "Country"]:
        info = schema["node_schema"].get(lbl, {"count": 0, "keys": []})
        keys_fmt = ", ".join(f"`{k}`" for k in info["keys"]) if info["keys"] else "_None_"
        lines.append(f"| `:{lbl}` | {info['count']:,} | {keys_fmt} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 2. Node Property to Ontology Mapping Table",
            "",
            "| Raw FinCEN Field | Target Ontology Class / Property | External Standard Alignment | Transformation Logic |",
            "| :--- | :--- | :--- | :--- |",
        ]
    )

    for lbl in ["Filing", "Entity", "Country"]:
        info = schema["node_schema"].get(lbl, {"keys": []})
        for prop in info["keys"]:
            target, ext, logic = infer_field_mapping_row(lbl, prop)
            lines.append(f"| `:{lbl}.{prop}` | `{target}` | `{ext}` | {logic} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Relationship Type to Ontology Object Property Mapping",
            "",
            "| Raw FinCEN Relationship Pattern | Edge Count | Target Ontology Object Property | External Standard Alignment | Transformation Logic |",
            "| :--- | ---: | :--- | :--- | :--- |",
        ]
    )

    for p in schema["rel_patterns"]:
        src = ":".join(p["srcLabels"])
        dst = ":".join(p["dstLabels"])
        rel_type = p["relType"]
        # 僅記錄原始 FinCEN 相關標籤的關係，避免重複混入後續專案節點
        if any(lbl in ("Filing", "Entity", "Country") for lbl in p["srcLabels"] + p["dstLabels"]):
            target, ext, logic = infer_rel_mapping_row(rel_type, src, dst)
            lines.append(
                f"| `(:{src})-[:{rel_type}]->(:{dst})` | {p['cnt']:,} | `{target}` | `{ext}` | {logic} |"
            )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Semantic Enrichment Extensions (PROJECT BLACKBOX Ontology Additions)",
            "",
            "為補足原始 FinCEN 資料集在跨帳目實體解析、離岸風險階層推論與實質受益人追蹤上的語意缺口，本系統於 `ontology/blackbox_aml.ttl` 新增以下形式化本體元件：",
            "",
            "| Ontology Component | OWL 2 Construct | External Standard Alignment | Investigative Purpose |",
            "| :--- | :--- | :--- | :--- |",
            "| `:VendorEntity` | `owl:hasKey ( :hasTaxId )` | `schema:Organization`, `fibo-be:LegalEntity` | Automatically infers `owl:sameAs` across split-ledger vendor accounts sharing an identical tax ID (e.g., `OPEX-704` & `ADV-912`). |",
            "| `:OffshoreSecrecyHaven` | `rdfs:subClassOf :HighRiskJurisdiction` | `schema:Country` | Enables transitive risk subsumption for `VGB`, `CYP`, and `LVA` without hardcoding risk flags on each country string. |",
            "| `:HighRiskShellEntity` | `owl:equivalentClass` (Defined Class) | `fibo-be:LegalEntity` | Classifies any `:ShellCompany` with `:registeredIn some :HighRiskJurisdiction` via HermiT reasoning. |",
            "| `:InternalAccount` | `owl:disjointWith :FinancialEntity` | `schema:Person` | Enforces strict separation between insider audit accounts (`ADM_VCHEN`) and external financial entities. |",
            "| `:beneficialOwnerOf` / `:hasBeneficialOwner` | `owl:inverseOf` | `schema:Person` <-> `fibo-be:LegalEntity` | Supports bidirectional UBO traversal between `:BeneficiaryTrust` and natural person masterminds. |",
            "",
            "---",
            "",
            "## 5. Known Dataset Limitations（資料集已知限制）",
            "",
            "1. **申報樣本偏差（Reporting & Selection Bias）**：FinCEN Files 資料集係源自外洩之可疑活動報告（Suspicious Activity Reports, SARs），僅涵蓋部分美元代理清算行於特定年份之申報紀錄，無法代表全球跨境金融交易母體，且部分國家（如美國、英國、塞浦路斯、英屬維京群島、拉脫維亞）因美元清算節點特性而呈現顯著高頻率。",
            "2. **缺失實質受益人欄位（Missing Ultimate Beneficial Ownership, UBO）**：原始 FinCEN 資料僅包含金融機構與法人實體（`Entity`）層級的申報紀錄，缺乏幕後自然人實質受益人（`Person`）與受益信託（`BeneficiaryTrust`）歸屬資訊；本系統遂透過本體擴充與案件圖譜注入來完整演練 UBO 穿透分析。",
            "3. **缺乏統一稅籍與實體消歧鍵值（Absence of Canonical Tax IDs）**：原始 `Entity` 節點並未提供標準化稅籍編號（`taxId`）或 LEI（Legal Entity Identifier），導致同名異字或分拆帳目難以自動合併；本專案透過 `owl:hasKey (:hasTaxId)` 展示形式化實體解析機制。",
            "4. **扁平化國家代碼與缺乏風險階層（Flat Jurisdiction Representation）**：原始 `Country` 節點僅記錄扁平代碼與名稱，未內建 FATF 高風險管轄區或離岸保密天堂之本體分類階層，因此需額外建立 `OntologyClass` 與 `SUBCLASS_OF` 關係進行語意推論。",
            "5. **SAR 並非定罪證據（Non-Adjudicative Nature of SARs）**：依據 FinCEN 與 ICIJ 聲明，出現在 SAR 申報中的金融機構或實體僅反映銀行合規部門之疑慮，本身不構成違法定罪證明；因此本系統將原始 FinCEN 作為真實背景噪音，並以獨立標記 `caseTag: \"PROJECT_BLACKBOX\"` 區隔教學調查案件。",
            "",
        ]
    )

    MAPPING_MD_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] 已生成本體對映文件：{MAPPING_MD_PATH}")


def detect_country_props(country_keys: list[str]) -> tuple[str, str]:
    """自動偵測 Country 節點的代碼欄位與名稱欄位。"""
    code_candidates = ["code", "iso3", "iso", "country_code", "id"]
    name_candidates = ["name", "country", "title", "label"]
    code_key = next((k for k in code_candidates if k in country_keys), country_keys[0] if country_keys else "code")
    name_key = next((k for k in name_candidates if k in country_keys), code_key)
    return code_key, name_key


def detect_amount_prop(filing_keys: list[str]) -> str:
    """自動偵測 Filing 節點的交易金額欄位。"""
    candidates = ["amount", "amount_usd", "amountUSD", "usd_amount", "value"]
    for c in candidates:
        if c in filing_keys:
            return c
    for k in filing_keys:
        if "amount" in k.lower():
            return k
    return "amount"


def detect_entity_name_prop(entity_keys: list[str]) -> str:
    """自動偵測 Entity 節點的顯示名稱欄位。"""
    for c in ["name", "entity", "title", "id"]:
        if c in entity_keys:
            return c
    return entity_keys[0] if entity_keys else "name"


def plot_top_countries(session, country_keys: list[str]) -> Path:
    """圖 1：前 10 大跨境申報相關國家長條圖（300 DPI 深色英文簡報風）。"""
    code_key, name_key = detect_country_props(country_keys)

    # 統計每個 Country 透過 Entity 關聯之 Filing 數量（若無二跳路徑則退回一跳連線數）
    query_2hop = f"""
    MATCH (f:Filing)--(e:Entity)--(c:Country)
    RETURN coalesce(c.`{name_key}`, c.`{code_key}`, 'Unknown') AS countryName,
           coalesce(c.`{code_key}`, '') AS countryCode,
           count(DISTINCT f) AS filingCount
    ORDER BY filingCount DESC
    LIMIT 10
    """
    rows = session.run(query_2hop).data()
    metric_label = "Associated SAR Filings (Distinct Count)"

    if not rows:
        query_1hop = f"""
        MATCH (c:Country)-[r]-()
        RETURN coalesce(c.`{name_key}`, c.`{code_key}`, 'Unknown') AS countryName,
               coalesce(c.`{code_key}`, '') AS countryCode,
               count(r) AS filingCount
        ORDER BY filingCount DESC
        LIMIT 10
        """
        rows = session.run(query_1hop).data()
        metric_label = "Cross-Border Graph Connections"

    df = pd.DataFrame(rows)
    df = df.iloc[::-1].reset_index(drop=True)  # 由下而上遞增，最高值在最上方

    labels = [
        f"{r['countryName']} ({r['countryCode']})" if r["countryCode"] and r["countryCode"] != r["countryName"] else str(r["countryName"])
        for _, r in df.iterrows()
    ]
    values = df["filingCount"].astype(int).tolist()

    # 針對本案關注之離岸管轄區（VGB, CYP, LVA）使用琥珀色高亮，其餘使用青藍漸層
    highlight_codes = {"VGB", "CYP", "LVA"}
    colors = [
        ACCENT_AMBER if str(code).upper() in highlight_codes else ACCENT_CYAN
        for code in df["countryCode"]
    ]

    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    bars = ax.barh(labels, values, color=colors, height=0.66, edgecolor="#0F172A", linewidth=0.8)

    max_val = max(values) if values else 1
    for bar, val in zip(bars, values):
        ax.text(
            val + max_val * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"{val:,}",
            va="center",
            ha="left",
            fontsize=9.5,
            fontweight="bold",
            color=TEXT_PRIMARY,
        )

    ax.set_xlim(0, max_val * 1.16)
    ax.set_xlabel(metric_label, labelpad=10)
    ax.set_title("Top 10 Jurisdictions in Cross-Border FinCEN SAR Filings", pad=16, loc="left")
    ax.xaxis.grid(True, alpha=0.55)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # 若有高亮國家則加入圖例
    if any(str(c).upper() in highlight_codes for c in df["countryCode"]):
        from matplotlib.patches import Patch
        legend_handles = [
            Patch(facecolor=ACCENT_AMBER, label="Target Offshore Secrecy Haven (VGB / CYP / LVA)"),
            Patch(facecolor=ACCENT_CYAN, label="Other Cross-Border Jurisdiction"),
        ]
        ax.legend(
            handles=legend_handles,
            loc="lower right",
            frameon=True,
            facecolor=BG_COLOR,
            edgecolor="#374151",
            fontsize=9,
        )

    fig.text(
        0.01,
        0.01,
        "Source: Local Neo4j FinCEN Files Knowledge Graph | PROJECT BLACKBOX EDA",
        fontsize=8,
        color=TEXT_SECONDARY,
    )
    plt.tight_layout(rect=[0, 0.03, 1, 1])

    out_path = FIGURES_DIR / "eda_top_countries.png"
    fig.savefig(out_path, dpi=300, facecolor=BG_COLOR)
    plt.close(fig)
    print(f"[OK] 已產出圖表：{out_path}")
    return out_path


def plot_amount_distribution(session, filing_keys: list[str]) -> Path:
    """圖 2：交易申報金額對數尺度（Log-scale）分佈直方圖（300 DPI 深色英文簡報風）。"""
    amt_key = detect_amount_prop(filing_keys)
    query = f"""
    MATCH (f:Filing)
    WHERE f.`{amt_key}` IS NOT NULL AND toFloat(f.`{amt_key}`) > 0
    RETURN toFloat(f.`{amt_key}`) AS amount
    """
    rows = session.run(query).data()
    amounts = np.array([r["amount"] for r in rows], dtype=float)

    if len(amounts) == 0:
        raise RuntimeError(f"Filing 節點中找不到有效的正數金額欄位（已嘗試 `{amt_key}`）。")

    log_amounts = np.log10(amounts)
    median_val = float(np.median(amounts))
    mean_val = float(np.mean(amounts))
    max_val = float(np.max(amounts))
    total_val = float(np.sum(amounts))

    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    n_bins = 36
    ax.hist(
        log_amounts,
        bins=n_bins,
        color=ACCENT_TEAL,
        alpha=0.82,
        edgecolor=BG_COLOR,
        linewidth=0.7,
    )

    # 標示中位數與平均數（對數位置）
    ax.axvline(np.log10(median_val), color=ACCENT_AMBER, linestyle="--", linewidth=2.0, label=f"Median: ${median_val:,.0f}")
    ax.axvline(np.log10(mean_val), color=ACCENT_ROSE, linestyle="-.", linewidth=2.0, label=f"Mean: ${mean_val:,.0f}")

    # 將 X 軸刻度轉為易讀的美元金額標籤（$10^k）
    min_exp = int(np.floor(log_amounts.min()))
    max_exp = int(np.ceil(log_amounts.max()))
    ticks = list(range(min_exp, max_exp + 1))

    def fmt_usd_exp(exp_val: float, _pos=None) -> str:
        val = 10 ** exp_val
        if val >= 1e9:
            return f"${val / 1e9:.0f}B"
        if val >= 1e6:
            return f"${val / 1e6:.0f}M"
        if val >= 1e3:
            return f"${val / 1e3:.0f}K"
        return f"${val:.0f}"

    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(fmt_usd_exp))
    ax.set_xlabel("Reported Transaction Amount (USD, Log10 Scale)", labelpad=10)
    ax.set_ylabel("Number of SAR Filings", labelpad=10)
    ax.set_title("Log-Scale Distribution of FinCEN Reported Transaction Amounts", pad=16, loc="left")
    ax.yaxis.grid(True, alpha=0.55)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # 統計摘要方塊
    stats_text = (
        f"Valid Filings (N): {len(amounts):,}\n"
        f"Total Volume: ${total_val / 1e9:.2f}B USD\n"
        f"Median Amount: ${median_val:,.0f}\n"
        f"Mean Amount: ${mean_val:,.0f}\n"
        f"Max Single Filing: ${max_val / 1e6:.1f}M"
    )
    ax.text(
        0.97,
        0.95,
        stats_text,
        transform=ax.transAxes,
        va="top",
        ha="right",
        fontsize=9,
        color=TEXT_PRIMARY,
        bbox=dict(boxstyle="round,pad=0.6", facecolor=BG_COLOR, edgecolor="#374151", alpha=0.92),
    )

    ax.legend(
        loc="upper left",
        frameon=True,
        facecolor=BG_COLOR,
        edgecolor="#374151",
        fontsize=9.5,
    )

    fig.text(
        0.01,
        0.01,
        "Source: Local Neo4j FinCEN Files Knowledge Graph | Heavy-tailed distribution justifies log-scale forensic profiling",
        fontsize=8,
        color=TEXT_SECONDARY,
    )
    plt.tight_layout(rect=[0, 0.03, 1, 1])

    out_path = FIGURES_DIR / "eda_amount_distribution.png"
    fig.savefig(out_path, dpi=300, facecolor=BG_COLOR)
    plt.close(fig)
    print(f"[OK] 已產出圖表：{out_path}")
    return out_path


def plot_entity_node_degree(session, entity_keys: list[str]) -> Path:
    """圖 3：實體節點連線度數（Degree）前 15 名分佈圖（300 DPI 深色英文簡報風）。"""
    name_key = detect_entity_name_prop(entity_keys)
    query = f"""
    MATCH (e:Entity)
    WITH e, COUNT {{ (e)--() }} AS degree
    ORDER BY degree DESC
    LIMIT 15
    RETURN coalesce(e.`{name_key}`, e.id, 'Unnamed Entity') AS entityName, degree
    """
    rows = session.run(query).data()
    df = pd.DataFrame(rows).iloc[::-1].reset_index(drop=True)

    # 適當截斷過長的銀行名稱以維持版面美觀
    def truncate(s: str, max_len: int = 38) -> str:
        s = str(s).strip()
        return s if len(s) <= max_len else s[: max_len - 1] + "…"

    labels = [truncate(n) for n in df["entityName"]]
    degrees = df["degree"].astype(int).tolist()

    # 漸層紫色強調樞紐中心節點
    norm_vals = np.linspace(0.45, 1.0, len(degrees)) if degrees else [1.0]
    colors = [plt.cm.cool(v) for v in norm_vals]

    fig, ax = plt.subplots(figsize=(11.2, 6.8))
    bars = ax.barh(labels, degrees, color=colors, height=0.68, edgecolor="#0F172A", linewidth=0.8)

    max_deg = max(degrees) if degrees else 1
    for bar, deg in zip(bars, degrees):
        ax.text(
            deg + max_deg * 0.015,
            bar.get_y() + bar.get_height() / 2,
            f"{deg:,}",
            va="center",
            ha="left",
            fontsize=9,
            fontweight="bold",
            color=TEXT_PRIMARY,
        )

    ax.set_xlim(0, max_deg * 1.15)
    ax.set_xlabel("Node Degree (Total Incident Relationships)", labelpad=10)
    ax.set_title("Top 15 FinCEN Entity Hubs by Graph Node Degree", pad=16, loc="left")
    ax.xaxis.grid(True, alpha=0.55)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.text(
        0.01,
        0.01,
        "Source: Local Neo4j FinCEN Files Knowledge Graph | High-degree hubs represent major correspondent clearing banks",
        fontsize=8,
        color=TEXT_SECONDARY,
    )
    plt.tight_layout(rect=[0, 0.03, 1, 1])

    out_path = FIGURES_DIR / "eda_node_degree.png"
    fig.savefig(out_path, dpi=300, facecolor=BG_COLOR)
    plt.close(fig)
    print(f"[OK] 已產出圖表：{out_path}")
    return out_path


def main() -> int:
    apply_dark_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    driver, database = get_neo4j_driver()
    try:
        with driver.session(database=database) as session:
            # 1. 探測 FinCEN 真實 Schema
            schema = probe_schema(session)
            print_schema_report(schema)

            # 2. 自動生成 docs/ONTOLOGY_MAPPING.md
            generate_ontology_mapping_md(schema)

            # 3. 產出 3 張 300 DPI 深色簡報風 EDA 圖表
            country_keys = schema["node_schema"].get("Country", {}).get("keys", [])
            filing_keys = schema["node_schema"].get("Filing", {}).get("keys", [])
            entity_keys = schema["node_schema"].get("Entity", {}).get("keys", [])

            plot_top_countries(session, country_keys)
            plot_amount_distribution(session, filing_keys)
            plot_entity_node_degree(session, entity_keys)
    finally:
        driver.close()

    print("\n[DONE] FinCEN Schema 探測、Ontology Mapping 與 EDA 圖表產出全部完成。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
