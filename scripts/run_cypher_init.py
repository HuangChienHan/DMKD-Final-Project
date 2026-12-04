#!/usr/bin/env python3
"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 一鍵匯入案件與本體階層並執行自動驗證腳本

功能說明：
1. 自動讀取並執行 `data/cypher/01_init_blackbox_case.cypher`（支援 `--reset` 執行重置腳本）。
2. 執行完畢後自動於 Neo4j 進行三項核心驗證：
   - 驗證 1：`OPEX-704` 下游外連關係目前為 0 筆（確認第一幕開場斷鏈成立）。
   - 驗證 2：`HighRiskJurisdiction` 向下本體推論可查詢到 `VGB`、`CYP`、`LVA` 三國。
   - 驗證 3：Chain A / B / C 三組共享稅籍編號（`CY-884120`、`VG-551092`、`LV-903418`）皆精準對應兩筆不同會計科目。
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INIT_CYPHER_PATH = PROJECT_ROOT / "data" / "cypher" / "01_init_blackbox_case.cypher"
RESET_CYPHER_PATH = PROJECT_ROOT / "data" / "cypher" / "02_reset_demo_state.cypher"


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


def parse_cypher_statements(cypher_path: Path) -> list[str]:
    """讀取 Cypher 檔案，移除單行註解（//）並以分號切分為獨立可執行語句。"""
    raw_text = cypher_path.read_text(encoding="utf-8")
    cleaned_lines = [
        line for line in raw_text.splitlines() if not line.strip().startswith("//")
    ]
    joined = "\n".join(cleaned_lines)
    statements = [stmt.strip() for stmt in joined.split(";") if stmt.strip()]
    return statements


def execute_cypher_file(session, cypher_path: Path) -> int:
    """依序執行指定 Cypher 檔案中的所有語句。"""
    statements = parse_cypher_statements(cypher_path)
    for idx, stmt in enumerate(statements, start=1):
        session.run(stmt).consume()
    print(f"[OK] 已執行 {cypher_path.name}，共 {len(statements)} 條 Cypher 語句。")
    return len(statements)


def verify_blackbox_state(session) -> bool:
    """執行三項核心圖譜驗證並印出詳細結果。"""
    print("\n" + "=" * 78)
    print("  NEO4J PROJECT BLACKBOX INITIALIZATION VERIFICATION")
    print("=" * 78)
    all_passed = True

    # 統計本案注入之節點與動態邊數量
    stats = session.run(
        """
        MATCH (n {caseTag: "PROJECT_BLACKBOX"})
        WITH count(n) AS caseNodes
        OPTIONAL MATCH ()-[s:SAME_AS]->()
        RETURN caseNodes, count(s) AS sameAsCount
        """
    ).single()
    print(f"[INFO] caseTag='PROJECT_BLACKBOX' 節點總數：{stats['caseNodes']} | SAME_AS 邊數量：{stats['sameAsCount']}")

    # ------------------------------------------------------------------
    # 驗證 1：OPEX-704 下游目前為 0 筆（確認開場斷鏈成立）
    # ------------------------------------------------------------------
    res1 = session.run(
        """
        MATCH (v:VendorEntity {id: "OPEX-704"})
        OPTIONAL MATCH (v)-[r]->(downstream)
        RETURN v.id AS vendorId, count(r) AS downstreamCount
        """
    ).single()
    v1_ok = res1 is not None and res1["downstreamCount"] == 0
    status1 = "PASS" if v1_ok else "FAIL"
    print(f"[{status1}] 驗證 1（開場斷鏈）：OPEX-704 下游關係數 = {res1['downstreamCount'] if res1 else 'MISSING'}（預期 0）")
    all_passed &= v1_ok

    # ------------------------------------------------------------------
    # 驗證 2：HighRiskJurisdiction 向下可查詢到 VGB、CYP、LVA 三國
    # ------------------------------------------------------------------
    res2 = session.run(
        """
        MATCH (c:Country)-[:INSTANCE_OF]->(:OntologyClass)-[:SUBCLASS_OF*1..]->(:OntologyClass {name: "HighRiskJurisdiction"})
        RETURN collect(DISTINCT c.code) AS countryCodes
        """
    ).single()
    found_codes = sorted(res2["countryCodes"] if res2 and res2["countryCodes"] else [])
    expected_codes = ["CYP", "LVA", "VGB"]
    v2_ok = set(expected_codes).issubset(set(found_codes))
    status2 = "PASS" if v2_ok else "FAIL"
    print(f"[{status2}] 驗證 2（本體階層推論）：HighRiskJurisdiction -> {found_codes}（預期包含 {expected_codes}）")
    all_passed &= v2_ok

    # ------------------------------------------------------------------
    # 驗證 3：Chain A / B / C 三組共享稅籍編號皆精準對應兩筆不同會計科目
    # ------------------------------------------------------------------
    expected_tax_pairs = {
        "CY-884120": {"OPEX-704", "ADV-912"},
        "VG-551092": {"IT-409", "MKT-815"},
        "LV-903418": {"LOG-202", "CON-667"},
    }
    rows3 = session.run(
        """
        MATCH (v:VendorEntity)
        WHERE v.taxId IN ["CY-884120", "VG-551092", "LV-903418"]
        RETURN v.taxId AS taxId, collect(DISTINCT v.id) AS vendorIds
        ORDER BY taxId
        """
    ).data()
    found_map = {r["taxId"]: set(r["vendorIds"]) for r in rows3}
    v3_ok = True
    for tax_id, expected_ids in expected_tax_pairs.items():
        actual_ids = found_map.get(tax_id, set())
        pair_ok = actual_ids == expected_ids and len(actual_ids) == 2
        v3_ok &= pair_ok
        pair_status = "PASS" if pair_ok else "FAIL"
        print(f"  [{pair_status}] taxId={tax_id} -> {sorted(actual_ids)}（預期 {sorted(expected_ids)}）")

    status3 = "PASS" if v3_ok else "FAIL"
    print(f"[{status3}] 驗證 3（三組共享稅籍雙重帳目）：{'全數吻合' if v3_ok else '存在異常'}")
    all_passed &= v3_ok

    print("=" * 78)
    print(f"OVERALL VERIFICATION RESULT: {'ALL CHECKS PASSED' if all_passed else 'FAILED'}")
    print("=" * 78)
    return all_passed


def main() -> int:
    parser = argparse.ArgumentParser(description="執行 PROJECT BLACKBOX Cypher 初始化與驗證")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="先執行 02_reset_demo_state.cypher 清除動態推論關係後再重新驗證",
    )
    args = parser.parse_args()

    driver, database = get_neo4j_driver()
    try:
        with driver.session(database=database) as session:
            execute_cypher_file(session, INIT_CYPHER_PATH)
            if args.reset:
                execute_cypher_file(session, RESET_CYPHER_PATH)
            passed = verify_blackbox_state(session)
    finally:
        driver.close()

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
