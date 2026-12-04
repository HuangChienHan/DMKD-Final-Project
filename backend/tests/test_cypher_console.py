"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 互動 Cypher 鑑識終端機驗證測試

驗證項目：
1. 安全護欄（Safety Guardrail）：正確攔截 DETACH DELETE、DROP、REMOVE、CREATE CONSTRAINT、CALL dbms、apoc.export 並回傳 HTTP 400。
2. 真實執行 Step 1 ～ Step 4 四段 Cypher 範本，驗證回傳 Cytoscape JSON 結構、SAME_AS purple-bridge 樣式、
   HighRiskJurisdiction 推論屬性與三位主謀節點，並於測試完畢後還原 Demo 初始狀態。
"""

from __future__ import annotations

import sys
from pathlib import Path

# 確保專案根目錄在模組搜尋路徑中
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient

from backend.app.main import app


def test_safety_guardrail(client: TestClient) -> None:
    """驗證所有危險 Cypher 關鍵字皆會被安全護欄攔截並回傳 HTTP 400。"""
    unsafe_queries = [
        "MATCH (n) DETACH DELETE n",
        "match (n) delete n",
        "DROP INDEX fatf_regulation_index",
        "MATCH (n:VendorEntity) REMOVE n.taxId",
        "CREATE CONSTRAINT test_c FOR (n:Person) REQUIRE n.id IS UNIQUE",
        "CALL dbms.components() YIELD name RETURN name",
        "CALL apoc.export.json.all('dump.json', {})",
    ]
    for query in unsafe_queries:
        res = client.post("/api/cypher/execute", json={"cypher": query, "mode": "merge"})
        assert res.status_code == 400, f"Expected 400 for unsafe query: {query}, got {res.status_code}"
        detail = res.json().get("detail", "")
        assert (
            detail == "Blocked unsafe Cypher operation in forensic console"
        ), f"Unexpected error detail: {detail}"
    print(f"[PASS] Safety Guardrail blocked all {len(unsafe_queries)} destructive queries (HTTP 400).")


def test_four_step_clue_macros(client: TestClient) -> None:
    """驗證 Step 1 ~ Step 4 四段 Cypher 語法真實執行與 Cytoscape JSON 轉換。"""
    # 先重置回第一幕斷鏈初始狀態
    reset_res = client.post("/api/demo/reset")
    assert reset_res.status_code == 200, f"Demo reset failed: {reset_res.text}"

    try:
        # Step 1: 斷鏈追蹤 OPEX-704（應回傳 0 筆與 PATH_TERMINATED）
        step1_cypher = (
            "MATCH p = (v:VendorEntity {id: 'OPEX-704'})-[:ROUTED_TO*1..3]->(target) "
            "RETURN p"
        )
        r1 = client.post("/api/cypher/execute", json={"cypher": step1_cypher, "mode": "merge"})
        assert r1.status_code == 200, r1.text
        d1 = r1.json()
        assert d1["status"] == "PATH_TERMINATED", f"Expected PATH_TERMINATED, got {d1}"
        assert d1["recordCount"] == 0
        assert d1["nodes"] == []
        assert d1["edges"] == []
        print(f"[PASS] Step 1 (Trace OPEX-704): status={d1['status']}, records=0, time={d1['executionTimeMs']}ms")

        # Step 2: owl:sameAs 稅籍合併（CY-884120）
        step2_cypher = """
        WITH 'CY-884120' AS clueTaxId
        MATCH (f:FinancialEntity)-[p0:PAID_TO]->(v1:VendorEntity {taxId: clueTaxId})
        MATCH (v2:VendorEntity {taxId: clueTaxId})-[r0:ROUTED_TO]->(sh:ShellCompany)
        WHERE v1.id <> v2.id
        MERGE (v1)-[r:SAME_AS]->(v2)
        SET r.rule = 'owl:hasKey(hasTaxId)', r.inferredBy = 'OWL_SAME_AS', r.matchedKey = clueTaxId, r.confidence = 1.0
        WITH f, p0, v1, r, v2, r0, sh
        OPTIONAL MATCH p1 = (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)
        OPTIONAL MATCH p2 = (ubo:Person)-[:BENEFICIAL_OWNER_OF]->(tr)
        RETURN f, p0, v1, r, v2, r0, sh, p1, p2
        """
        r2 = client.post("/api/cypher/execute", json={"cypher": step2_cypher, "mode": "merge"})
        assert r2.status_code == 200, r2.text
        d2 = r2.json()
        assert d2["status"] == "EXECUTED"
        assert d2["recordCount"] > 0
        same_as_edges = [e for e in d2["edges"] if e["data"]["type"] == "SAME_AS"]
        assert len(same_as_edges) >= 1, "Expected SAME_AS edge"
        assert "purple-bridge" in (same_as_edges[0].get("classes") or "")
        node_ids_2 = {n["data"]["id"] for n in d2["nodes"]}
        assert {"OPEX-704", "ADV-912", "PER_VOLKOVA"}.issubset(node_ids_2)
        print(
            f"[PASS] Step 2 (owl:sameAs Merge): status={d2['status']}, "
            f"nodes={len(d2['nodes'])}, edges={len(d2['edges'])}, time={d2['executionTimeMs']}ms"
        )

        # Step 3: rdfs:subClassOf 階層穿透（HighRiskJurisdiction）
        step3_cypher = """
        WITH 'HighRiskJurisdiction' AS targetClass
        MATCH pTax = (sh:ShellCompany)-[:REGISTERED_IN]->(c:Country)-[:INSTANCE_OF]->(mid:OntologyClass)-[:SUBCLASS_OF*1..]->(root:OntologyClass {name: targetClass})
        SET sh.isInferredHighRisk = true
        MERGE (sh)-[rInf:INFERRED_HIGH_RISK]->(root)
        SET rInf.inferredBy = 'RDFS_SUBCLASS_OF', rInf.viaClass = mid.name, rInf.countryCode = c.code
        WITH pTax, sh, rInf, root
        OPTIONAL MATCH pTrust = (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)
        OPTIONAL MATCH pUbo = (ubo:Person)-[:BENEFICIAL_OWNER_OF]->(tr)
        OPTIONAL MATCH pInsider = (adm:InternalAccount)-[:EXEMPTED_RULE]->(v:VendorEntity)
        RETURN pTax, rInf, pTrust, pUbo, pInsider
        """
        r3 = client.post("/api/cypher/execute", json={"cypher": step3_cypher, "mode": "merge"})
        assert r3.status_code == 200, r3.text
        d3 = r3.json()
        assert d3["status"] == "EXECUTED"
        assert d3["recordCount"] > 0
        high_risk_shells = [
            n for n in d3["nodes"] if n["data"]["category"] == "ShellCompany" and n["data"]["isInferredHighRisk"]
        ]
        assert len(high_risk_shells) >= 3, "Expected >= 3 high-risk shell companies"
        assert any(e["data"]["type"] == "INFERRED_HIGH_RISK" for e in d3["edges"])
        print(
            f"[PASS] Step 3 (rdfs:subClassOf): status={d3['status']}, "
            f"highRiskShells={len(high_risk_shells)}, nodes={len(d3['nodes'])}, time={d3['executionTimeMs']}ms"
        )

        # Step 4: Act 3 全庫泛化掃描（Chains A / B / C）
        step4_cypher = """
        MATCH (f:FinancialEntity {caseTag: 'PROJECT_BLACKBOX'})-[p0:PAID_TO]->(v1:VendorEntity)
        MATCH (v2:VendorEntity)-[r0:ROUTED_TO]->(sh:ShellCompany)
        WHERE v1.taxId IS NOT NULL AND v1.taxId = v2.taxId AND v1.id <> v2.id
        MERGE (v1)-[rSame:SAME_AS]->(v2)
        SET rSame.rule = 'owl:hasKey(hasTaxId)', rSame.inferredBy = 'OWL_SAME_AS', rSame.matchedKey = v1.taxId, rSame.confidence = 1.0
        WITH f, p0, v1, rSame, v2, r0, sh
        OPTIONAL MATCH pCountry = (sh)-[:REGISTERED_IN]->(c:Country)
        OPTIONAL MATCH pTrust = (sh)-[:ROUTED_TO]->(tr:BeneficiaryTrust)
        OPTIONAL MATCH pUboTrust = (uboT:Person)-[:BENEFICIAL_OWNER_OF]->(tr)
        OPTIONAL MATCH pUboShell = (uboS:Person)-[:BENEFICIAL_OWNER_OF]->(sh)
        RETURN f, p0, v1, rSame, v2, r0, sh, pCountry, pTrust, pUboTrust, pUboShell
        """
        r4 = client.post("/api/cypher/execute", json={"cypher": step4_cypher, "mode": "merge"})
        assert r4.status_code == 200, r4.text
        d4 = r4.json()
        assert d4["status"] == "EXECUTED"
        node_ids_4 = {n["data"]["id"] for n in d4["nodes"]}
        assert {"PER_VOLKOVA", "PER_VANCE", "PER_LINDQVIST"}.issubset(
            node_ids_4
        ), f"Missing masterminds in {node_ids_4}"
        same_as_4 = [e for e in d4["edges"] if e["data"]["type"] == "SAME_AS"]
        assert len(same_as_4) == 3, f"Expected 3 SAME_AS bridges across Chains A/B/C, got {len(same_as_4)}"
        print(
            f"[PASS] Step 4 (Global Syndicate Scan): status={d4['status']}, "
            f"SAME_AS={len(same_as_4)}, nodes={len(d4['nodes'])}, edges={len(d4['edges'])}, time={d4['executionTimeMs']}ms"
        )
    finally:
        # 測試完成後還原回乾淨的 Act 1 初始狀態
        client.post("/api/demo/reset")


def main() -> None:
    with TestClient(app) as client:
        test_safety_guardrail(client)
        test_four_step_clue_macros(client)
    print("ALL CYPHER CONSOLE TESTS PASSED.")


if __name__ == "__main__":
    main()
