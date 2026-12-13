// ==============================================================================
// PROJECT BLACKBOX (ARGUS Investigation OS) — Demo 第一幕狀態一鍵重置腳本
// 檔案：data/cypher/02_reset_demo_state.cypher
// 功能：一鍵刪除所有動態推論產生之 [:SAME_AS] 與 [:INFERRED_HIGH_RISK] 關係，
//       並清除動態標記屬性，秒速還原回第一幕開場斷鏈狀態。
// ==============================================================================

// 僅刪除兩端皆屬於 PROJECT_BLACKBOX 的動態推論邊，避免影響共用 Neo4j 資料庫中的其他案件
MATCH (a {caseTag: "PROJECT_BLACKBOX"})-[r:SAME_AS|INFERRED_HIGH_RISK]->(b {caseTag: "PROJECT_BLACKBOX"})
DELETE r;

MATCH (n {caseTag: "PROJECT_BLACKBOX"})
WHERE n.isInferredHighRisk IS NOT NULL
REMOVE n.isInferredHighRisk;
