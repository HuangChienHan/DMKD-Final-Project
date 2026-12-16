# 115-1 DMKD 期末專題評分標準對應與自我檢查報告

> **專題名稱**：PROJECT BLACKBOX — ARGUS Investigation OS（跨國反洗錢知識圖譜與鑑識智能平台）  
> **課程**：115-1 資料探勘與知識開發（EMI, MI5110701）｜授課教師：林筱玫（Lydia H.-M. Lin）  
> **檢查日期**：2026-12-15  
> **文件目的**：逐項盤點目前系統實作、文件與證據對齊評分標準的程度，並列出簡報、短片與 Demo 前的待辦缺口。

---

## 一、總覽自評表（Dashboard）

狀態燈號說明：`🟢 已達優秀標準（90–100%）` ｜ `🟡 大致完成，待補齊部分內容（70–89%）` ｜ `🔴 尚未完成，需優先處理`

| # | 評分項目 | 配分 | 比重 | 目前狀態 | 核心現有證據 | 待補強重點 |
| :-: | :--- | :-: | :-: | :-: | :--- | :--- |
| **1** | 問題定義、專案貢獻與資料集 | 1.5 | 15% | 🟡 | `README.md`、`docs/ONTOLOGY_MAPPING.md`、`docs/figures/eda_*.png` | 補齊「3–5 點一句話專案貢獻」與「相關研究比較表」至投影片與文件 |
| **2** | Ontology 與概念建模 | 2.5 | 25% | 🟢 | `ontology/blackbox_aml.ttl`、`ontology/protege_evidence/`（11 張截圖）、`docs/ONTOLOGY_MAPPING.md` | 口頭報告需明確說明「為何選擇這些概念與抽象層次」 |
| **3** | 知識圖譜建構與 GraphRAG 實作 | 2.0 | 20% | 🟢 | Neo4j + FastAPI + Cytoscape.js、`graphrag_service.py`、`01_init_blackbox_case.cypher` | Demo 前確認環境檢查與重置流程順暢（`verify_env.py` + `/api/demo/reset`） |
| **4** | 檢索比較：傳統 RAG vs. GraphRAG | 1.0 | 10% | 🟢 | `evaluation/run_benchmark.py`、`evaluation/results/rag_comparison_report.md`、`slide07_rag_benchmark_light.png` | 已含 5 題（4 題多跳）、並排表格與公平性說明，可直接上投影片 |
| **5** | 知識圖譜上的機器學習 | 1.0 | 10% | 🟢 | `scripts/run_graph_ml.py`、`docs/GRAPH_ML_INSIGHTS.md`、`ml_top_betweenness.png` | 已含 Betweenness + Louvain（Q=0.7555）、概念洞見與 5 項限制 |
| **6** | 口頭報告與溝通能力（EMI） | 1.0 | 10% | 🟡 | 已有 5 張簡報圖表（`docs/slide_figures/`）與可互動 Demo 系統 | 尚未見最終簡報檔與英文講稿；需安排全英文計時彩排與 Q&A 演練 |
| **7** | 短影片製作（3–5 分鐘） | 1.0 | 10% | 🔴 | 系統與視覺化素材均已就緒 | 尚未錄製剪輯；需依 5 段建議架構錄製並加上字幕 |
| **加分** | 開源貢獻（GitHub + README） | +3% | — | 🟡 | 已綁定 GitHub Remote、具中英文 README 與重現腳本 | 確認 Repo 為 Public，並將未追蹤檔案（`docs/slide_figures/` 等）Push 上去 |
| **加分** | iStaging VR Maker 整合 | +3% | — | 🟡 | `assets_vr/panoramas/` 已有 3 張 360° 全景圖；前端已支援 `<=1024px` iframe | `assets_vr/clues_en/` 尚空，且尚未填入已發布的公開 iStaging 導覽連結 |
| **加分** | 其他額外成果（OWL/量化/視覺化） | 最多 +4% | — | 🟢 | Protégé/HermiT 正式推理、Entity Recall 量化基準、可重現腳本、互動式 Cypher Console | 報告與 README 中主動點出這些加分亮點 |

---

## 二、逐項評分細項對應與自我檢查

### 1. 問題定義、專案貢獻與資料集（1.5 分，15%）

| 評分細項 | 分數 | 目前系統對應內容與檔案證據 | 自評 | 自我檢查與補強建議 |
| :--- | :-: | :--- | :-: | :--- |
| **問題定義與知識發現目標** | 0.5 | 聚焦**跨國反洗錢（AML）鑑識**：破解分拆帳目（split-ledger）供應商偽裝、多層離岸空殼公司洗錢鏈、內部合規人員例外覆寫，以及實質受益人（UBO）穿透追蹤。<br>- 證據：`README.md`、`evaluation/benchmark_questions.json`（Q1–Q5）。 | 🟢 | 在投影片「問題定義」頁，明確條列 3–5 個希望知識圖譜回答的具體問題（可直接對應 Q1–Q5）。 |
| **專案貢獻（3–5 點）與相關研究** | 0.5 | 目前 `README.md` 以「五層架構」敘述系統功能，尚未整理成**編號條列 3–5 點、每點一句話且標註證據**的專案貢獻，亦缺少與相關研究（傳統資料探勘、FIBO/AML Ontology、傳統 RAG vs. GraphRAG）的簡要比較。 | 🟡 | **需補齊**：下方「第三節」已草擬符合評分範本的 5 點專案貢獻；另建議在背景研究投影片補一張「相關研究比較表」（資料探勘 / Ontology+KG / RAG vs. GraphRAG）凸顯本專案的 neuro-symbolic 與空間鑑識新意。 |
| **資料蒐集與前處理** | 0.5 | - **來源與規模**：ICIJ FinCEN Files 真實背景圖譜（`4,507 :Filing`、`2,763 :Entity`、`254 :Country`、40,835 條關係）＋ 合成案件 `PROJECT_BLACKBOX`（Chains A/B/C，19 個案件實體，以 `caseTag` 隔離並透過 `VGB/CYP/LVA` 接軌）。<br>- **EDA 與清理**：`scripts/eda_fincen.py`、`docs/figures/eda_amount_distribution.png`、`eda_node_degree.png`、`eda_top_countries.png`、`docs/slide_figures/slide03_data_fusion.png`。<br>- **已知限制**：`docs/ONTOLOGY_MAPPING.md` 第 5 節完整列出 5 項資料限制（申報偏差、缺 UBO、無統一稅籍、扁平國別、SAR 非定罪證據）。 | 🟢 | 完整度極高；簡報時直接引用 `slide03_data_fusion.png` 與 5 項資料限制，即可清楚交代為何需要結合真實背景與合成案件。 |

---

### 2. Ontology 與概念建模（2.5 分，25%）— 本專題最高權重項目

| 評分細項 | 分數 | 目前系統對應內容與檔案證據 | 自評 | 自我檢查與補強建議 |
| :--- | :-: | :--- | :-: | :--- |
| **核心概念與類別階層** | 0.5 | `ontology/blackbox_aml.ttl` 定義 **9 個領域類別**（`:FinancialEntity` 下的 `:VendorEntity`、`:ShellCompany`、`:BeneficiaryTrust`；獨立之 `:InternalAccount`；`:Jurisdiction` 下的 `:HighRiskJurisdiction` → `:OffshoreSecrecyHaven`；以及定義類別 `:HighRiskShellEntity`）。<br>- 證據：`ontology/protege_evidence/01_class_hierarchy.png`、`10_inferred_hierarchy.png`。 | 🟢 | **口頭說明重點**：務必解釋「抽象層次設計理由」——例如為何將 `OffshoreSecrecyHaven` 建模為 `HighRiskJurisdiction` 的子類別（避免把風險硬編碼在國家字串上，未來新增高風險國家時規則可自動沿用）。 |
| **關係與屬性** | 0.5 | - **6 種物件關係（皆明確標註 `rdfs:domain` 與 `rdfs:range`）**：<br>  `paidTo: FinancialEntity → VendorEntity`<br>  `routedTo: FinancialEntity → FinancialEntity`<br>  `registeredIn: FinancialEntity → Jurisdiction`<br>  `exemptedRule: InternalAccount → VendorEntity`<br>  `beneficialOwnerOf: schema:Person → FinancialEntity`<br>  `hasBeneficialOwner: FinancialEntity → schema:Person`<br>- **5 種資料屬性（含 XSD 型別）**：`hasTaxId (xsd:string)`、`amountUSD (xsd:decimal)`、`betweennessScore (xsd:float)`、`hasEntityId (xsd:string)`、`hasChainId (xsd:string)`。 | 🟢 | 完全符合要求，投影片可直接列出一張精簡的 Domain → Property → Range 表格。 |
| **規則、限制與推理** | 0.5 | 具備 **4 條形式化 OWL 2 DL 規則／限制**（超過「至少 2 條」要求），並於 Protégé + HermiT 驗證且於 Neo4j 具體化：<br>1. **鍵值規則（`owl:hasKey`）**：`VendorEntity` 具 `owl:hasKey (:hasTaxId)` → 推論 `OPEX-704 owl:sameAs ADV-912`（共用 `CY-884120`，另推論 Chain B/C 共 3 組）。<br>2. **類別包含與定義類別（`rdfs:subClassOf` + `owl:equivalentClass`）**：`OffshoreSecrecyHaven ⊑ HighRiskJurisdiction` + `HighRiskShellEntity ≡ ShellCompany ⊓ ∃registeredIn.HighRiskJurisdiction` → 自動推論 5 家離岸空殼公司為高風險。<br>3. **互斥類別（`owl:disjointWith`）**：`FinancialEntity ⊥ InternalAccount`（防範內外部帳戶混淆）。<br>4. **反向關係（`owl:inverseOf`）**：`beneficialOwnerOf ≡ hasBeneficialOwner⁻` → 自動推論 `TRUST_VOLKOVA :hasBeneficialOwner :PER_VOLKOVA`。<br>- 證據：`ontology/protege_evidence/02_hermit_reasoner.png` 至 `11_class_satisfiability.png`。 | 🟢 | **亮點項目**。簡報務必清楚說明「設計時期由 Protégé/HermiT 驗證，執行時期由 FastAPI/Neo4j Cypher 確定性具體化（`POST /api/ontology/resolve-sameas`、`infer-subclass`）」的技術邊界，展現高度專業誠信。 |
| **重用與對齊** | 0.5 | 明確重用並對齊 **Schema.org**（`schema:Organization`、`schema:Person`、`schema:Country`、`schema:MonetaryAmount` 等）與 **EDM Council FIBO**（`fibo-be:LegalEntity`、`fibo-fnd:MonetaryAmount`、`fibo-fnd:hasSender`/`hasRecipient`、`fibo-be:isDomiciledIn`）。<br>- 證據：`ontology/blackbox_aml.ttl`（L17–L35）、`docs/ONTOLOGY_MAPPING.md` 第 2–4 節（清楚區分重用項目與新增的 AML 鑑識擴充）。 | 🟢 | 投影片明確以兩欄對照「重用標準（Schema.org + FIBO）」vs.「本專案新增（Split-Ledger Key、Secrecy Haven 階層、Insider Exemption）」。 |
| **Ontology 圖與 ontology-to-KG 對應** | 0.5 | - **Ontology 圖**：`docs/slide_figures/slide04_ontology_rules.png`、`ontology/protege_evidence/01_class_hierarchy.png`。<br>- **資料欄位對應表**：`docs/ONTOLOGY_MAPPING.md` 第 2、3 節完整列出 FinCEN `:Filing` / `:Entity` / `:Country` 每個欄位與 5 種原始關係如何對應到 Ontology 類別、屬性與實例。 | 🟢 | 建議在 Ontology 投影片放上 `slide04_ontology_rules.png` 並搭配一張精簡版 FinCEN → Ontology 對應範例表（挑 4–5 個代表性欄位即可）。 |

---

### 3. 知識圖譜建構與 GraphRAG 實作（2.0 分，20%）

| 評分細項 | 分數 | 目前系統對應內容與檔案證據 | 自評 | 自我檢查與補強建議 |
| :--- | :-: | :--- | :-: | :--- |
| **系統架構** | 0.5 | 五層神經符號架構（Neo4j 5.x + APOC → OWL 2 / Cypher 具體化 → NetworkX Graph ML → FastAPI + Gemini GraphRAG → Cytoscape.js + 360° VR）。<br>- 證據：`README.md`、`docs/slide_figures/slide05_hybrid_graphrag_arch.png`、`docs/DATA_CONTRACT.md`。 | 🟢 | 流程圖已製作完成，涵蓋「資料 → Ontology 指引建構 → 知識圖譜 → GraphRAG」完整端到端路徑。 |
| **以 ontology 為指引的知識圖譜建構** | 0.5 | - **建構流程**：`data/cypher/01_init_blackbox_case.cypher` + `scripts/run_cypher_init.py` 依循 Ontology 類別與關係建置知識圖譜並連接 FinCEN 背景圖；`scripts/ingest_vectors.py` 建立 3072 維雙向量索引（`fatf_regulation_index`、`traditional_rag_chunks_index`）。<br>- **實體消歧與合併**：`POST /api/ontology/resolve-sameas`（`backend/app/routers/graph.py`）依 `owl:hasKey(:hasTaxId)` 動態建立 `[:SAME_AS]` 語意橋接，合併分拆帳目。 | 🟢 | 報告時可簡短說明：為確保反洗錢鑑識零幻覺與可稽核性，本系統採用「Ontology 指引的規則式對應 + Cypher 實體消歧」，而非不可控的純 LLM 抽取。 |
| **圖儲存與查詢** | 0.5 | - **儲存**：Neo4j 5.x + APOC（`backend/app/db.py`）。<br>- **運用類別階層／關係之查詢**：`backend/app/routers/graph.py` 使用 `SUBCLASS_OF*` 遞移階層與 `SAME_AS` 關係；另實作互動式 Cypher Console（`backend/app/routers/cypher.py`、`frontend/src/components/CypherTerminal.tsx`）附 4 步推論巨集與單元測試（`backend/tests/test_cypher_console.py`）。 | 🟢 | 現場 Demo 可打開 Cypher Terminal 直接展示運用 `SUBCLASS_OF` 或 `SAME_AS` 的 Cypher 查詢，強化證據力。 |
| **可運作的 GraphRAG 與多跳推理** | 0.5 | - **實作**：`backend/app/services/graphrag_service.py` 結合 Top-3 法規向量檢索（`R-14.1`–`R-14.3`）與 **6 套確定性多跳 Cypher 樣板**＋ Google Gemini 生成結構化稽核報告與證據節點高亮；另支援自主圖譜掃描代理（`POST /api/agent/autonomous-scan`）。<br>- **前端介面**：`frontend/src/pages/InvestigationOS.tsx`、`AgentChatPanel.tsx`、`OntologyControlBar.tsx`。 | 🟢 | **Demo 前檢查**：務必確認後端與前端啟動正常，並於 Demo 中至少現場執行一題多跳查詢（如 Q2 跨帳目追查空殼或 Q4 六跳內神通外鬼歸因）。 |

---

### 4. 檢索比較：傳統 RAG vs. GraphRAG（1.0 分，10%）

| 評分細項 | 分數 | 目前系統對應內容與檔案證據 | 自評 | 自我檢查與補強建議 |
| :--- | :-: | :--- | :-: | :--- |
| **並排比較** | 0.5 | `evaluation/run_benchmark.py` 以相同 5 題（`Q1` 單跳、`Q2–Q5` 共 **4 題多跳**，超過 ≥2 題要求）在控制相同 Embedding（`gemini-embedding-001`）與 LLM 下，比較 Traditional RAG（Top-5 Chunks）與 ARGUS GraphRAG。<br>- **結果表格**：`evaluation/results/rag_comparison_report.md` 第 2、3 節完整列出每題問題、兩系統回答、Entity Recall、跨鏈誤判（False Positives）與勝出判定（Q1/Q2/Q4 平手，Q3 與 Q5 由 GraphRAG 勝出；整體 Recall `85.0%` vs `100.0%`，無污染通過率 `3/5` vs `5/5`）。<br>- **圖表**：`docs/figures/rag_vs_graphrag_benchmark.png`、`docs/slide_figures/slide07_rag_benchmark_light.png`。 | 🟢 | 實驗設計嚴謹且誠實保留 3 題平手，完全避免誇大宣傳，這在教師評分與 Q&A 中會非常加分。 |
| **說明** | 0.5 | `evaluation/results/rag_comparison_report.md` 第 4 節清楚分析勝負原因：<br>1. **Q3 跨鏈污染**：傳統文字切塊缺乏圖路徑邊界，誤把 Chain B/C 的 `Baltic Crest Holdings` 與 `Valkyrie Nordics Ltd.` 混入 Chain A 的 `Meridian Clearing Hub` 答案；GraphRAG 透過 Cypher 路徑與 `rdfs:subClassOf` 精準鎖定。<br>2. **Q5 全域聚合上限**：跨 3 條洗錢鏈的統計超過 Top-5 切塊上限，導致傳統 RAG 僅達 `25.0%` Recall，而 Cypher 聚合達 `100.0%`。<br>3. 並誠實揭露小規模案例評估與樣板化 GraphRAG 的檢索範圍差異。 | 🟢 | 投影片濃縮呈現 Q3（跨鏈污染）與 Q5（Top-K 上限）兩個關鍵對比案例即可清楚說明 Ontology 與圖結構的價值。 |

---

### 5. 知識圖譜上的機器學習（1.0 分，10%）

| 評分細項 | 分數 | 目前系統對應內容與檔案證據 | 自評 | 自我檢查與補強建議 |
| :--- | :-: | :--- | :-: | :--- |
| **可運作的圖機器學習／圖分析** | 0.5 | `scripts/run_graph_ml.py` 在全圖（`2,299` 節點、`2,874` 邊）執行：<br>1. **有向中介中心性（Betweenness Centrality, NetworkX）**<br>2. **Louvain 社群偵測（`python-louvain`）**：偵測 `190` 個社群、**Modularity Q = `0.7555`**<br>3. **子圖結構風險指標（`mlRiskScore`）**：`0.70×Betweenness + 0.30×Degree` 正規化至 `[0.15, 1.00]`，回寫 Neo4j 與 `:GraphMLMetadata` 並透過 `GET /api/ml/metrics` 呈現於前端 Cytoscape.js **Structural Risk Overlay**。<br>- 證據：`docs/GRAPH_ML_INSIGHTS.md`、`docs/figures/ml_top_betweenness.png`、`ml_community_distribution.png`、`docs/slide_figures/slide08_ml_top5_betweenness_light.png`。 | 🟢 | 已完整跑通並整合至前端視覺化；口頭報告時如實說明 `mlRiskScore` 為「非監督式圖結構中心性指標」而非監督式洗錢機率，展現科學嚴謹度。 |
| **發現的知識與反思** | 0.5 | `docs/GRAPH_ML_INSIGHTS.md` 第 5、6 節完整記錄：<br>- **新洞見**：中介中心性揪出原始金額／筆數排序容易忽略的「跨區轉運咽喉」（如 `HSBC (HKG)`、`JSC Norvik Banka (LVA)`、`AS Expobank (LVA)`）；高模組度（Q=0.7555）證實跨境 SAR 呈現緊密區域代理行群聚，使案件空殼自動歸群至真實離岸社群（如 `C-34`、`C-17`）。<br>- **限制與未來工作**：列出 5 項限制（未加權金額、靜態快照忽略時間因果、Louvain 解析度極限、缺乏節點屬性聯合編碼、FinCEN 申報偏差）與對應改進方向（Leiden、時序圖、R-GCN/GraphSAGE）。 | 🟢 | 概念層次說明與技術反思皆已到位。 |

---

### 6. 口頭報告與溝通能力（1.0 分，10%）

| 評分細項 | 分數 | 目前準備狀態 | 自評 | 自我檢查與補強建議 |
| :--- | :-: | :--- | :-: | :--- |
| **報告架構** | 0.4 | 已有 5 張高品質簡報圖表（`docs/slide_figures/`），但尚未看到完整投影片簡報檔。 | 🟡 | 請依下方「第四節：建議投影片 14 張檢核表」完成簡報，維持「問題 → Ontology → 系統 → 比較與 ML 結果 → Demo」的清晰邏輯，並嚴格控管報告時間。 |
| **溝通能力（EMI）** | 0.3 | 系統介面、文件、Ontology 標籤與 Benchmark 皆已完成英文版，具備良好 EMI 基礎。 | 🟡 | 準備英文講稿與常見 Q&A 應答（例如：「為什麼用規則/樣板 Cypher 而不是 LLM Text-to-Cypher？」、「為什麼需要融合合成案件與 FinCEN？」、「HermiT 是即時跑的嗎？」）。 |
| **Demo 品質** | 0.3 | 具備 3 幕式互動系統（Act 1 斷鏈 → Act 2 `owl:sameAs` 與子類推論 → Act 3 GraphRAG + Graph ML Overlay + Autonomous Scan）與一鍵重置（`POST /api/demo/reset`）。 | 🟢 | 現場 Demo 建議同步備妥一段預錄備援畫面，以防現場網路或 Gemini API 延遲。 |

---

### 7. 短影片製作（1.0 分，10%）

| 評分細項 | 分數 | 目前準備狀態 | 自評 | 自我檢查與補強建議 |
| :--- | :-: | :--- | :-: | :--- |
| **影片架構** | 0.3 | 尚未錄製。 | 🔴 | 嚴格遵循評分標準建議之 **3–5 分鐘**五段架構（詳見第四節時間軸規劃）。 |
| **畫面與剪輯品質** | 0.3 | 尚未錄製。 | 🔴 | 錄製解析度建議 1080p、放大 Cytoscape 節點與 Cypher 文字確保易讀、檢查麥克風收音清晰，並**加上英文字幕**（EMI 加分印象）。 |
| **Demo 說明** | 0.4 | 尚未錄製。 | 🔴 | 務必涵蓋 4 項必備畫面：① Protégé/OWL Ontology 與推理結果、② Neo4j/Cytoscape 知識圖譜、③ 一次 GraphRAG 多跳查詢、④ Graph ML（Betweenness + Louvain Overlay）結果。 |

---

### 8. 加分項自我檢查（選項）

| 加分項目 | 最高加分 | 目前狀態 | 自我檢查與補強行動 |
| :--- | :-: | :-: | :--- |
| **開源貢獻（公開 GitHub + README）** | +3% | 🟡 | Remote 已指向 `https://github.com/HuangChienHan/DMKD-Final-Project.git`，且具備完整中英文 `README`、`.env.example` 與重現腳本。<br>**待辦**：① 確認 GitHub 設為 **Public**；② 將目前未追蹤的 `docs/slide_figures/`、`scripts/generate_slide_figures.py` 與本檔案 `docs/RUBRIC_SELF_CHECK.md` commit 並 push；③ 檢查無外洩 `.env` 或 API Key。 |
| **iStaging VR Maker 整合** | +3% | 🟡 | `assets_vr/panoramas/` 已有 3 張 360° 全景圖（Command Center / Offshore Vault / Audit Forensics），前端已支援 `<= 1024px` iframe 嵌入。<br>**待辦**：① 在 iStaging VR Maker 建立場景並嵌入前端 Investigation OS 或熱點線索；② 將公開 VR 導覽連結補入 `README.md` 與投影片，並在影片／Demo 中展示 15–20 秒。 |
| **其他額外成果（教師認定）** | 最多 +4% | 🟢 | 本專案同時涵蓋以下 4 類額外成果，建議在貢獻與結尾投影片明確標示：<br>1. **形式化 OWL 2 DL + Protégé/HermiT 推理器驗證**（`ontology/blackbox_aml.ttl` + 11 張截圖）<br>2. **量化評估基準**（Entity Recall + Cross-Chain Contamination + 可重現腳本 `evaluation/run_benchmark.py`）<br>3. **可重現流程與測試**（`verify_env.py`、冪等初始化、單元測試 `test_cypher_console.py`）<br>4. **進階 KG 視覺化與可解釋性**（Cytoscape.js 互動圖譜、Evidence Highlighting、Cypher Console、Autonomous Graph Agent） |

---

## 三、建議「專案貢獻（5 點）」草稿（可直接用於投影片與 README）

以下依評分標準範本撰寫（每點一句話，包含「做了什麼」、「為何重要」與「對應證據」）：

1. **Ontology 建模**：我們為跨國反洗錢鑑識設計了一套 OWL 2 DL 領域本體（包含 9 個核心類別、6 種物件關係、5 種資料屬性與 4 條推理規則），並對齊 Schema.org 與 EDM Council FIBO，透過 Protégé/HermiT 驗證跨帳目實體解析與離岸風險階層推論（見 `ontology/blackbox_aml.ttl` 與 `ontology/protege_evidence/`）。
2. **Ontology 指引之知識圖譜建構**：我們建立一套可重現且具冪等性的本體指引建構流程，將 4,507 筆真實 FinCEN SAR 背景圖譜與 19 個跨鏈洗錢案件實體（Chains A–C）融合至 Neo4j，並透過 `owl:hasKey(:hasTaxId)` 實現自動化分拆帳目消歧（見 `docs/ONTOLOGY_MAPPING.md` 與 `POST /api/ontology/resolve-sameas`）。
3. **GraphRAG 多跳鑑識系統**：我們實作結合雙向量索引與確定性多跳 Cypher 樣板的 ARGUS GraphRAG 系統，在 5 題 AML 基準測試中將整體 Entity Recall 從傳統 RAG 的 85.0% 提升至 100.0%，並徹底消除 Q3 跨鏈誤判與 Q5 Top-K 聚合上限問題（見 `evaluation/results/rag_comparison_report.md`）。
4. **圖機器學習知識發現**：我們在 2,299 個節點與 2,874 條邊的跨境金流網路上執行中介中心性與 Louvain 社群偵測（Modularity Q = 0.7555，190 個社群），揭露傳統交易量排序看不見的跨區洗錢咽喉銀行與離岸群聚結構（見 `docs/GRAPH_ML_INSIGHTS.md`）。
5. **開源與沉浸式視覺化應用**：我們打造結合 Cytoscape.js 互動圖譜、即時 Cypher Console 與 iStaging 360° VR 空間鑑識的前端調查平台，並於 GitHub 開源完整本體、程式碼、重現腳本與驗證文件（見 `README.md` 與 `assets_vr/panoramas/`）。

---

## 四、投影片（14 張）與短影片（3–5 分鐘）對照檢核表

### A. 建議投影片結構檢核（共 14 張）

- [ ] **P1 主題／主視覺**：PROJECT BLACKBOX — ARGUS Investigation OS 標題與視覺主圖
- [ ] **P2 報告大綱**：Problem → Ontology → System & GraphRAG → Evaluation & Graph ML → Demo
- [ ] **P3 團隊介紹**：成員名單與分工
- [ ] **P4 背景研究**：反洗錢痛點 + 相關研究比較表（傳統資料探勘 vs. Ontology/KG vs. RAG/GraphRAG）
- [ ] **P5 專案貢獻（3–5 點）**：直接採用本文件第三節之 5 點條列
- [ ] **P6 資料集**：FinCEN 規模統計 + EDA 圖表 + `slide03_data_fusion.png` + 5 項已知限制
- [ ] **P7 Ontology 設計（1/2）**：類別階層、關係（Domain/Range）、Schema.org & FIBO 對齊與抽象設計理由
- [ ] **P8 Ontology 設計（2/2）**：`slide04_ontology_rules.png` + 4 條 OWL 規則 + Protégé/HermiT 推理新事實實例 + FinCEN-to-Ontology 對應摘要
- [ ] **P9 系統設計（1/2）**：`slide05_hybrid_graphrag_arch.png` 五層架構 + Ontology 指引建構與 `SAME_AS` 實體消歧
- [ ] **P10 系統設計（2/2）**：Neo4j 階層查詢 + Template-based GraphRAG 多跳流程 + 技術邊界揭露
- [ ] **P11 RAG vs. GraphRAG 比較**：`slide07_rag_benchmark_light.png` + 5 題並排摘要 + Q3 污染與 Q5 上限原因說明
- [ ] **P12 圖機器學習與發現的知識**：`slide08_ml_top5_betweenness_light.png` + Louvain Q=0.7555 + 概念洞見與 5 項限制
- [ ] **P13 內嵌 Demo 影片（或現場 Demo 轉場頁）**：系統 3 幕操作與 iStaging VR 亮點
- [ ] **P14 參考資料**：ICIJ FinCEN Files、FATF Recommendations、Schema.org、EDM Council FIBO、Neo4j、Protégé/HermiT、NetworkX/Louvain

### B. 短影片架構檢核（目標 3–5 分鐘，建議控制在 4:00 左右）

- [ ] **0:00–0:15（約 15 秒）團隊介紹**：專題名稱、團隊成員與分工
- [ ] **0:15–1:30（60–90 秒）問題、專案介紹與貢獻**：展示跨國洗錢分拆帳目痛點與 5 大核心貢獻
- [ ] **1:30–2:15（30–60 秒）Ontology 設計說明**：快速展示 `blackbox_aml.ttl`、類別階層、Schema.org/FIBO 對齊與 Protégé/HermiT 推理截圖
- [ ] **2:15–4:15（80–150 秒）系統展示（核心段落）**：
  - [ ] 展示 Neo4j / Cytoscape 知識圖譜（Act 1 斷鏈 → Act 2 觸發 `owl:sameAs` 與 `rdfs:subClassOf`）
  - [ ] 執行一次 GraphRAG 多跳查詢（並簡要對照傳統 RAG 差異）
  - [ ] 開啟 Graph ML Structural Risk Overlay（展示 Betweenness 咽喉節點與 Louvain 社群）
  - [ ] （加分）穿插 15 秒 iStaging 360° VR 場景導覽與熱點聯動
- [ ] **4:15–4:30（約 15 秒）結論與參考資料**：總結洞見、GitHub 開源連結與參考資料
- [ ] **品質檢查**：1080p 清晰畫面、收音清楚、已加上英文字幕

---

## 五、繳交與 Demo 前優先待辦清單（Action Items）

1. **🔴 [最高優先] 錄製與剪輯 3–5 分鐘短影片**：依第四節 B 區時間軸錄製並加上字幕。
2. **🟡 [高優先] 完成 14 張英文投影片並補齊「5 點專案貢獻」與「相關研究比較」**：同時將 5 點專案貢獻同步補充至 `README.md` 與 `README.zh-TW.md`。
3. **🟡 [高優先] 完成 iStaging VR Maker 公開發布**：確認 3 個全景空間熱點已連結知識圖譜／前端介面，並將公開導覽 URL 寫入 `README.md` 與投影片。
4. **🟡 [中優先] GitHub 開源整理**：確認 Repo 為 Public，將 `docs/slide_figures/`、`scripts/generate_slide_figures.py` 與 `docs/RUBRIC_SELF_CHECK.md` 進行 commit & push。
5. **🟢 [Demo 前檢查] 執行端到端彩排**：執行 `python scripts/verify_env.py`、`pytest backend/tests/test_cypher_console.py` 與 `POST /api/demo/reset`，完成至少一次全英文計時口頭報告與現場 Demo 彩排。
