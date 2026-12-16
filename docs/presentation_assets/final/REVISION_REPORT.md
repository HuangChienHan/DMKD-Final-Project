# PROJECT BLACKBOX — Final Presentation Figure Revision Report

> **修訂日期**：2026-12-15  
> **原始生成腳本**：`scripts/generate_presentation_assets.py`（以 `--revised-only` 執行，完整保留未修訂之 FIG 01、FIG 03、FIG 11）  
> **修訂前備份路徑**：`docs/presentation_assets/backup_pre_final/`  
> **人工檢核 Contact Sheet**：`docs/presentation_assets/final/revised_contact_sheet.png`

---

## 1. 修訂摘要總表（共 9 張圖片）

| 圖片檔名 | 對應頁碼 | 修改前重點 | 修改後重點 | 修改原因 | 驗證來源 |
| :--- | :---: | :--- | :--- | :--- | :--- |
| `fig02_broken_money_trail` | Page 4 | 提前揭露 `ADV-912`、`CY-884120`、三家空殼金額、`Volkova Private Trust` 與 `Elena Volkova` | 右側改為抽象低飽和虛線節點（`Unknown Vendor`、`Hidden Companies`、`Unknown Beneficial Owner`），移除 Tax ID 劇透，底部加入 `Synthetic Investigation Scenario` 與檢索動機句 | 保留後續 Demo 故事懸念，讓第 4 頁專注呈現斷鏈研究問題 | `docs/DATA_CONTRACT.md` |
| `fig04_dataset_overview` | Page 6 | `4,507 SAR Filings`、`$35.68B Total Volume`、`254 Countries`、`$106.9M Illicit Flow`、`19 Case Nodes`、`Laundered Flow (USD Millions)` | 改為 `4,507 SAR Records`、`$35.68B Reported Amount`、`254 Country Nodes`、`$106.9M Synthetic Case Amount`、`19 Case Entities`、`Case Amount (USD Millions)`，底部加入 SAR 研究限制註記 | 避免將 Neo4j Country 節點數誤讀為主權國家數、避免將 SAR 申報金額解讀為已定罪犯罪金額，並精確界定 `19` 為 Chains A(9)+B(5)+C(5) 案件實體數 | `docs/ONTOLOGY_MAPPING.md`、`data/cypher/01_init_blackbox_case.cypher`、`README.md` |
| `fig05_ontology_model` | Page 7 | `:OffshoreSecrecyHaven → :OntologyClass`；缺少 `:hasTaxId` 與 `:registeredIn` 映射；無底部星號案例假設註記 | 改為 `:OffshoreSecrecyHaven → :OntologyClass (class node)`；補齊 `:hasTaxId [Data] → taxId (property)` 與 `:registeredIn [Obj] → :REGISTERED_IN`；底部加入 `*Risk classes are based on synthetic case assumptions (not an official FATF designation).` | 明確區分 OWL Class → Neo4j Label/Class Node、Data Property → Property、Object Property → Relationship，避免將案例假設誤讀為 FATF 官方名單 | `ontology/blackbox_aml.ttl`、`data/cypher/01_init_blackbox_case.cypher` |
| `fig06_semantic_reasoning` | Page 8 | Rule 2 條件僅寫 `:ShellCompany + :registeredIn`；`CYP* → OffshoreSecrecyHaven` 未標註 `rdf:type`；Rule 1 寫 `Unifies split-ledger aliases` | Rule 2 補齊完整存在量化等價條件 `ShellCompany AND (registeredIn some HighRiskJurisdiction)` 並加 `equivalentClass`；上鏈明確區分 `rdf:type` 與 `rdfs:subClassOf`；Rule 1 改為 `Infers identity links across Chains A, B & C` | 修正本體公理遺漏、正確區分 Individual (`rdf:type`) 與 Class (`rdfs:subClassOf`)，並避免暗示 Neo4j 刪除或實體合併原本節點 | `ontology/blackbox_aml.ttl`、`backend/app/routers/graph.py` |
| `fig07_unified_kg` | Page 9 | 右區標題為 `Synthetic Investigation Subgraph`（未標示 Chain A Example）；`SAME_AS` 使用雙向箭頭 `<->` | 標題改為 `Synthetic Investigation Subgraph — Chain A Example`；副標改為 `All Synthetic Cases: 3 Chains \| $106.9M`；`:SAME_AS (Inferred)` 改為無雙向箭頭之紫色虛線語意連結 | 區分 Chain A 代表性信託結構與三案總金額 `$106.9M`，且 `graph.py` 第 358 行以單一 `MERGE (v1)-[:SAME_AS]->(v2)` 儲存，避免誤導為雙向雙邊 | `data/cypher/01_init_blackbox_case.cypher`、`backend/app/routers/graph.py`、`scripts/run_graph_ml.py` |
| `fig08_system_architecture` | Page 10 | 判斷框為 `Path Available?`（Yes→Gemini, No→PATH_TERMINATED 無連回 Gemini）；寫死 `Gemini 2.5 Flash` 與 `Grounded Audit Report`；未標註 `Top-3` 與 `Manual Clue Input` | 改為 `Broken-Ledger Path Missing?`（`Yes` → `PATH_TERMINATED (OPEX-704 Guardrail)` → 紅虛線 `Constrained Diagnostic` 至 `Gemini LLM`；`No` → 正常 `Gemini LLM`）；模型改稱 `Gemini LLM`；輸出改稱 `Investigation Report`；補上 `Top-3`、`3,072-dim Embeddings` 與 `Manual Clue Input` | 100% 對齊 `graphrag_service.py` 第 390–437 行實作：斷鏈護欄僅針對指定 `OPEX-704` 情境，且仍呼叫受限 Gemini 生成診斷回應；VR 僅傳遞 `?scene=...`，線索屬手動輸入 | `backend/app/services/graphrag_service.py`、`frontend/src/pages/InvestigationOS.tsx` |
| `fig09_quantitative_benchmark` | Page 11 | `Overall Recall (Q1–Q5)`、`Top-5 chunk ceiling`、`6-hop Insider Collusion Attribution`、`100%* (+2 FP)`，未揭露檢索範圍差異 | 改為 `Overall Macro Recall (Q1–Q5)`、`Top-5 Retrieved Chunks`、`Multi-hop Insider Attribution`、`100% (6/6), +2 FP`；補上 Strict Pass 定義 `Full recall & no detected cross-chain errors` 與底部實驗設定揭露條 | 精確對應五題等權重平均（Macro Recall）、消除 hop 計算與共謀定罪語意爭議，並明確揭露兩系統檢索範圍差異 | `evaluation/results/rag_comparison_report.md`、`evaluation/benchmark_questions.json`、`evaluation/run_benchmark.py` |
| `fig10_graph_ml_results` | Page 12 | Modularity 副標為 `Strong Structural Cohesion`；結論未加 `Investigation Priorities` | Modularity 副標改為 `Community Partition Quality`；明確標註 `Unweighted Directed` 與 `Share of 2,299 Nodes`；結論改為 `3 of the Top 5 Bridge Entities Located in Latvia — Structural Concentration (Investigation Priorities)`；更新簡潔研究限制句 | 修正 Modularity 統計解讀，避免將圖結構中心性誤讀為洗錢機率或定罪證據 | `docs/GRAPH_ML_INSIGHTS.md`、`scripts/run_graph_ml.py` |
| `fig12_project_resources` ＋ `fig12a_github_qr` | Page 14 | 原獨立檔名為 `fig12_qr_github`，Quiet Zone 為 2 modules | 依規範輸出高對比黑白 `fig12a_github_qr.svg` / `.png`（4-module quiet zone，標籤 `GitHub Repository / Open-source Project`），並通過像素級獨立解碼驗證；未生成 `fig12b_istaging_qr` | 確保 QR Code 符合掃描規範且 100% 不對未驗證 URL 生成假 QR | `git remote -v`、`README.md`、`docs/RUBRIC_SELF_CHECK.md` |

---

## 2. 保留未修改項目
- `fig01_project_cover`（Page 1 封面）：維持原檔未動。
- `fig03_core_contributions`（Page 5 四大核心貢獻）：維持原檔未動。
- `fig11_demo_cover`（Page 13 Demo 封面）：維持原檔未動。

---

## 3. 尚未確認的數據與待辦項目
- **iStaging Public LiveTour URL（缺少）**：經檢索 `README.md`、`README.zh-TW.md`、`docs/RUBRIC_SELF_CHECK.md` 與前端原始碼，專案目前尚未登錄已發布之公開 iStaging 導覽網址。依嚴格規範**未生成 `fig12b_istaging_qr.svg` / `.png`**。待公開網址確認後，執行以下指令即可補產已驗證之 iStaging QR Code：
  ```bash
  .venv/bin/python scripts/generate_presentation_assets.py --revised-only --istaging-url "<YOUR_VERIFIED_ISTAGING_URL>"
  ```

---

## 4. 實際輸出檔案路徑
- **可編輯 SVG**：`docs/presentation_assets/svg/`
  - `fig02_broken_money_trail.svg`、`fig04_dataset_overview.svg`、`fig05_ontology_model.svg`、`fig06_semantic_reasoning.svg`、`fig07_unified_kg.svg`、`fig08_system_architecture.svg`、`fig09_quantitative_benchmark.svg`、`fig10_graph_ml_results.svg`、`fig12_project_resources.svg`、`fig12a_github_qr.svg`
- **300 DPI 透明背景 PNG**：`docs/presentation_assets/png/`（與上述同檔名 `.png`）
- **1920×1080 模擬 16:9 預覽圖**：`docs/presentation_assets/previews/slide{02,04,05,06,07,08,09,10,12}_preview.png`
- **本輪修訂專屬 Contact Sheet**：`docs/presentation_assets/final/revised_contact_sheet.png`
- **原始備份**：`docs/presentation_assets/backup_pre_final/`

---

## 5. 最終視覺與技術驗收結果
- **QR Code 像素解碼實測**：直接讀取 `docs/presentation_assets/png/fig12a_github_qr.png` 像素取樣 33×33 模組並獨立解碼，成功還原 `https://github.com/HuangChienHan/DMKD-Final-Project`（Byte Mode, 51 bytes, 完全一致）。
- **視覺品質檢查**：已逐一開啟 `revised_contact_sheet.png` 與各高優先 16:9 模擬投影片預覽圖（FIG 02、05、06、08 等），確認：
  - 無缺字、無編譯警告、無文字重疊、無元素裁切。
  - 所有箭頭方向（`rdfs:subClassOf`、`rdf:type`、`ORIGINATOR`/`BENEFITS`、`Broken-Ledger Path Missing?` 之 `Yes`/`No` 分支與 `Constrained Diagnostic` 箭頭）皆 100% 符合實作與本體公理。
  - 維持既有淺色與琥珀橘簡報風格與原始像素尺寸，可直接於 Keynote / PowerPoint 覆蓋替換。
