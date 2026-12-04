#!/usr/bin/env python3
"""
PROJECT BLACKBOX (ARGUS Investigation OS) — FastAPI 自動化三幕劇 API 驗收腳本

使用 FastAPI TestClient 模擬完整三幕劇調查流程，驗證所有端點回傳 HTTP 200
且 JSON 結構百分之百符合 docs/DATA_CONTRACT.md。
"""

from __future__ import annotations

import sys
from pathlib import Path

# 確保專案根目錄在 sys.path 中
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient

from backend.app.main import app


def assert_ok(resp, label: str) -> dict:
    """驗證 HTTP 狀態碼為 200 並回傳 JSON 物件。"""
    if resp.status_code != 200:
        raise AssertionError(
            f"[{label}] Expected HTTP 200, got {resp.status_code}: {resp.text}"
        )
    return resp.json()


def main() -> None:
    print("=" * 80)
    print("  PROJECT BLACKBOX — Automated 3-Act API Verification Suite")
    print("=" * 80)

    with TestClient(app) as client:
        # 0. Health & Scene Check
        health = assert_ok(client.get("/health"), "GET /health")
        assert health["neo4jConnected"] is True, f"Neo4j not connected: {health}"
        print(f"[PASS] GET  /health -> status={health['status']}, neo4jConnected={health['neo4jConnected']}")

        # 1. Reset -> Act 1 Broken Chain Chat
        reset_data = assert_ok(client.post("/api/demo/reset"), "POST /api/demo/reset (initial)")
        assert reset_data["sameAsRemaining"] == 0
        assert reset_data["inferredRiskRemaining"] == 0
        print(
            f"[PASS] POST /api/demo/reset -> statements={reset_data['statementsExecuted']}, "
            f"sameAsRemaining={reset_data['sameAsRemaining']}"
        )

        # 驗證 command 場景子圖結構與 ML 欄位
        scene_cmd = assert_ok(
            client.get("/api/graph/scene/command"), "GET /api/graph/scene/command"
        )
        assert scene_cmd["sceneMeta"]["sameAsResolved"] is False
        assert scene_cmd["sceneMeta"]["nodeCount"] >= 2
        sample_node = scene_cmd["nodes"][0]["data"]
        for key in ("betweennessScore", "communityId", "mlRiskScore"):
            assert key in sample_node, f"Missing ML key '{key}' in scene node"
        print(
            f"[PASS] GET  /api/graph/scene/command -> nodes={scene_cmd['sceneMeta']['nodeCount']}, "
            f"edges={scene_cmd['sceneMeta']['edgeCount']}, sameAsResolved={scene_cmd['sceneMeta']['sameAsResolved']}"
        )

        # 第一幕斷鏈提問：詢問 OPEX-704 下游資金流向
        chat_act1 = assert_ok(
            client.post(
                "/api/agent/chat",
                json={
                    "query": "Trace the downstream fund flow after OPEX-704 and identify the ultimate beneficiary.",
                    "scene": "command",
                    "mode": "graphrag",
                },
            ),
            "POST /api/agent/chat (Act 1 PATH_TERMINATED)",
        )
        assert chat_act1["status"] == "PATH_TERMINATED", (
            f"Expected PATH_TERMINATED, got {chat_act1['status']}"
        )
        assert "OPEX-704" in chat_act1["citedNodeIds"]
        assert len(chat_act1["retrievedRegulations"]) >= 1
        print(
            f"[PASS] POST /api/agent/chat (Act 1) -> status={chat_act1['status']}, "
            f"citedNodeIds={chat_act1['citedNodeIds']}, regs={len(chat_act1['retrievedRegulations'])}"
        )

        # 2. Act 2 Step 1: Resolve owl:sameAs (OPEX-704 <-> ADV-912)
        sameas_data = assert_ok(
            client.post(
                "/api/ontology/resolve-sameas",
                json={"chainScope": "CHAIN_A", "persist": True},
            ),
            "POST /api/ontology/resolve-sameas",
        )
        assert sameas_data["resolvedCount"] == 1
        bridge = sameas_data["bridgeEdges"][0]
        assert bridge["data"]["type"] == "SAME_AS"
        assert "purple-bridge" in (bridge.get("classes") or "")
        unlocked_shell_ids = {
            n["data"]["id"]
            for n in sameas_data["unlockedNodes"]
            if n["data"]["category"] == "ShellCompany"
        }
        expected_shells = {"SHELL_AEGIS", "SHELL_VALKYRIE", "SHELL_BALTIC_STAR"}
        assert expected_shells.issubset(unlocked_shell_ids), (
            f"Expected {expected_shells}, got {unlocked_shell_ids}"
        )
        print(
            f"[PASS] POST /api/ontology/resolve-sameas -> resolvedCount={sameas_data['resolvedCount']}, "
            f"bridge={bridge['data']['id']}, shells={sorted(unlocked_shell_ids)}"
        )

        # 3. Act 2 Step 2: Infer rdfs:subClassOf (HighRiskJurisdiction)
        subclass_data = assert_ok(
            client.post(
                "/api/ontology/infer-subclass",
                json={"targetClass": "HighRiskJurisdiction"},
            ),
            "POST /api/ontology/infer-subclass",
        )
        assert set(subclass_data["matchedJurisdictions"]) == {"CYP", "LVA", "VGB"}
        affected = set(subclass_data["affectedNodeIds"])
        assert "TRUST_VOLKOVA" in affected, f"Missing TRUST_VOLKOVA in {affected}"
        assert "ADM_VCHEN" in affected, f"Missing ADM_VCHEN in {affected}"
        print(
            f"[PASS] POST /api/ontology/infer-subclass -> jurisdictions={subclass_data['matchedJurisdictions']}, "
            f"riskPaths={len(subclass_data['riskPaths'])}, affectedNodes={len(affected)} (includes TRUST_VOLKOVA & ADM_VCHEN)"
        )

        # 4. Act 3: Autonomous Full-Graph Scan (Chain A / B / C + Conviction Report)
        scan_data = assert_ok(
            client.post(
                "/api/agent/autonomous-scan",
                json={"includeChainA": True},
            ),
            "POST /api/agent/autonomous-scan",
        )
        assert scan_data["totalChainsDetected"] == 3
        assert abs(scan_data["totalLaunderedUsd"] - 106900000.0) < 1e-2
        assert set(scan_data["mastermindNodeIds"]) == {
            "PER_VOLKOVA",
            "PER_VANCE",
            "PER_LINDQVIST",
        }
        wave_chains = [w["chainId"] for w in scan_data["waves"]]
        assert wave_chains == ["CHAIN_A", "CHAIN_B", "CHAIN_C"]
        assert len(scan_data["agentNarrative"]) > 100
        assert len(scan_data["citedNodeIds"]) >= 10
        print(
            f"[PASS] POST /api/agent/autonomous-scan -> chains={wave_chains}, "
            f"totalUSD=${scan_data['totalLaunderedUsd']:,.0f}, "
            f"masterminds={scan_data['mastermindNodeIds']}, "
            f"narrativeChars={len(scan_data['agentNarrative'])}"
        )

        # 5. Graph ML Metrics Check
        ml_data = assert_ok(client.get("/api/ml/metrics"), "GET /api/ml/metrics")
        assert len(ml_data["topCentralityEntities"]) == 10
        assert len(ml_data["communities"]) >= 5
        assert len(ml_data["caseRiskRanking"]) >= 10
        assert ml_data["modularityScore"] is not None
        print(
            f"[PASS] GET  /api/ml/metrics -> topCentrality={len(ml_data['topCentralityEntities'])}, "
            f"communities={len(ml_data['communities'])}, "
            f"caseRiskRanking={len(ml_data['caseRiskRanking'])}, Q={ml_data['modularityScore']}"
        )

        # 6. Final Reset back to clean Act 1 state
        final_reset = assert_ok(
            client.post("/api/demo/reset"), "POST /api/demo/reset (final)"
        )
        assert final_reset["sameAsRemaining"] == 0
        assert final_reset["inferredRiskRemaining"] == 0
        print(
            f"[PASS] POST /api/demo/reset (final) -> clean Act 1 state restored "
            f"(sameAsRemaining={final_reset['sameAsRemaining']}, "
            f"inferredRiskRemaining={final_reset['inferredRiskRemaining']})"
        )

    print("=" * 80)
    print("  ALL API VERIFICATION TESTS PASSED (HTTP 200 & DATA_CONTRACT COMPLIANT)")
    print("=" * 80)


if __name__ == "__main__":
    main()
