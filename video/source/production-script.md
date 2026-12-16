# PROJECT BLACKBOX — ARGUS Investigation OS
## 五分鐘母帶與 90 秒 Demo 共用錄製腳本

**製作版本：2026-12-16｜英文配音、繁體中文對照｜16:9**

## 1. 母帶設計與共用規則

先剪輯一支完整 05:00 母帶，再直接擷取 **03:15.000–04:45.000**，得到 01:30 Demo。此區間的畫面、配音、字幕及音效全部共用，不需另外錄製。Demo 開頭自帶 ARGUS 標題，結尾有完整收束；不要讓前後段落的轉場、旁白或音樂跨越這兩個剪輯點。

- `[共用 D01–D14]`：兩支影片完全相同的成品片段。
- `[母帶限定]`：只在五分鐘影片出現。
- 英文為實際配音；中文供理解與校對，不必另外唸出。
- 建議英文語速約 100–115 words/min；畫面操作、生成等待及滑鼠移動可在後製縮短，旁白使用獨立音軌。
- 時間為成品時間碼，並非要求 API 在指定秒數內完成。等待時完整錄下操作，再剪除空等；保留送出問題與真實結果，勿偽造成功狀態。
- 畫面規格建議 1920×1080、30 fps；滑鼠指標可放大，字幕避免遮住查詢框及圖譜節點。

## 2. 五分鐘母帶總表

| 母帶時間 | 長度 | 投影片 | 內容 | 共用 |
|---|---:|---|---|---|
| 00:00–00:40 | 40s | P1–P5 | 開場、Outline、團隊、背景、貢獻 | 否 |
| 00:40–01:05 | 25s | P6 | Dataset | 否 |
| 01:05–01:45 | 40s | P7–P8 | Ontology、HermiT | 否 |
| 01:45–02:15 | 30s | P9–P10 | KG、GraphRAG | 否 |
| 02:15–02:50 | 35s | P11 | Benchmark、Flat RAG | 否 |
| 02:50–03:15 | 25s | P12 | Graph ML | 否 |
| **03:15–04:45** | **90s** | P13 / 全螢幕系統 | **完整 Demo** | **是** |
| 04:45–05:00 | 15s | P14 | 結論、References | 否 |

## 3. 五分鐘母帶：前段詳細分鏡

### M01｜00:00–00:08｜P1 Cover
- **畫面／操作：** 封面全螢幕，淡入；標題 PROJECT BLACKBOX / ARGUS Investigation OS 保持清晰。無系統點擊。
- **EN:** What if a missing connection could hide an entire financial network? This is Project Blackbox, our interactive investigation system.
- **中：** 如果一條缺失的關係就能隱藏整個金融網絡呢？這是我們的互動式調查系統 Project Blackbox。

### M02｜00:08–00:15｜P2 Outline、P3 Team
- **畫面／操作：** 00:08 Outline；00:11 切 Team。顯示 Chien-Han Huang / M11509105、Wei-Shan Hsu / M11509116，不必逐字念學號。
- **EN:** We will show our data, ontology, knowledge graph, evaluation, and live investigation.
- **中：** 我們將介紹資料、本體、知識圖譜、評估與實際調查。

### M03｜00:15–00:29｜P4 Research Background
- **畫面／操作：** 放大斷裂資金路徑的示意圖，先顯示付款，再停留於缺失關係；不要提前揭露 UBO。
- **EN:** Financial records often describe related entities under different identifiers. A missing relationship can stop a graph search, even when supporting evidence exists in other documents.
- **中：** 金融紀錄可能使用不同識別碼描述相關實體。即使其他文件存在支持證據，缺少關係仍可能讓圖譜查詢中斷。

### M04｜00:29–00:40｜P5 Contributions
- **畫面／操作：** 依序強調 ontology、GraphRAG、Graph ML、interactive investigation 等既有貢獻項目。
- **EN:** We combine formal ontology, graph retrieval, network analysis, and interactive evidence collection in one investigation workflow.
- **中：** 我們將形式化本體、圖譜檢索、網絡分析與互動式證據蒐集整合於同一調查流程。

### M05｜00:40–01:05｜P6 Dataset
- **畫面／操作：** 00:40 真實 FinCEN 資料區；00:52 合成案件區；01:00 強調共享 Country 節點與三條獨立案件鏈。使用現有資料圖，不將真實資料金額與合成案例相加。
- **EN:** Our dataset combines FinCEN records with three synthetic investigation networks. The real data contains 4,507 SAR records and 2,763 entities. The synthetic cases total 106.9 million dollars. Shared country nodes connect the data layers, while each investigation chain keeps its own identity. SAR records are reports, not proof of crime.
- **中：** 資料結合 FinCEN 紀錄與三條合成調查網絡。真實資料包含 4,507 筆 SAR 紀錄與 2,763 個實體。合成案件總額為 1.069 億美元。共享國家節點連結資料層，各案件鏈維持獨立識別。SAR 紀錄本身不代表犯罪成立。

### M06｜01:05–01:23｜P7 Ontology
- **畫面／操作：** 依序放大 VendorEntity、ShellCompany、Jurisdiction、registeredIn；畫面可加上兩種不同色框區別公司及國家。
- **EN:** Our OWL ontology defines financial entities, jurisdictions, and their relationships. A shell company registered in a high-risk jurisdiction can satisfy the HighRiskShellEntity class definition. These jurisdiction labels are synthetic assumptions for our project.
- **中：** OWL 本體定義金融實體、司法管轄區與關係。登記於高風險管轄區的空殼公司可符合 HighRiskShellEntity 類別定義。這些管轄區標籤是專題合成假設。

### M07｜01:23–01:45｜P8 Reasoning + HermiT
- **畫面／操作：** 01:23 放大 owl:hasKey / owl:sameAs 規則；01:30 放大 rdfs:subClassOf 規則；01:36 切入既有 Protégé/HermiT 驗證截圖，突出一致性、同一性及分類結果；01:43 回投影片。
- **EN:** A shared tax identifier supports entity resolution through an OWL key. Subclass reasoning supports jurisdiction classification. We validate the formal ontology with HermiT, then use selected Cypher rules to materialize relationships in Neo4j. The live database does not run a complete OWL reasoner.
- **中：** 共同 Tax ID 可透過 OWL Key 支持實體解析。子類別推理支持司法管轄區分類。我們使用 HermiT 驗證形式化本體，再透過選定的 Cypher 規則將關係物化於 Neo4j。即時資料庫並未執行完整的 OWL 推理器。
- **剪輯提示：** 正確公理為 `HighRiskShellEntity ≡ ShellCompany ⊓ ∃registeredIn.HighRiskJurisdiction`，切勿採用 Test G 生成的錯誤公理。

### M08｜01:45–01:59｜P9 Knowledge Graph
- **畫面／操作：** 顯示 KG 建構圖，從資料輸入、映射至 Neo4j；用游標或框線強調共享 Country 節點。
- **EN:** We map the records into Neo4j. The graph preserves transaction paths, entity identifiers, and shared country nodes, so investigators can explore relationships directly.
- **中：** 我們將紀錄映射至 Neo4j。圖譜保留交易路徑、實體識別碼及共享國家節點，讓調查人員直接探索關係。

### M09｜01:59–02:15｜P10 GraphRAG
- **畫面／操作：** 顯示架構圖；依序強調使用者問題、向量檢索專題 AML 指標、預定義 Cypher 查詢、LLM 回答。
- **EN:** GraphRAG retrieves relevant AML indicators and structured graph evidence through predefined Cypher queries. A designated guardrail stops the broken-ledger investigation when the required connection is missing.
- **中：** GraphRAG 透過預定義 Cypher 查詢取得結構化圖譜證據，並檢索相關 AML 指標。當指定斷鏈案件缺少必要連結時，防護機制會停止追蹤。

### M10｜02:15–02:37｜P11 Formal Benchmark
- **畫面／操作：** 顯示最新 benchmark 圖表；02:15 強調同五題及模型；02:22 Macro Recall 85%→100%；02:28 Q3 跨案件錯誤 2→0；02:33 Q5 25%→100%。
- **EN:** We compare Flat RAG and GraphRAG using the same five questions and model settings. Average recall increases from eighty-five to one hundred percent. GraphRAG removes two cross-chain errors in question three and improves global aggregation recall from twenty-five to one hundred percent.
- **中：** 我們以相同五題及模型設定比較 Flat RAG 與 GraphRAG。平均召回率由 85% 提升至 100%。GraphRAG 消除了第三題兩個跨案件錯誤，並將全域聚合召回率由 25% 提升至 100%。

### M11｜02:37–02:50｜P11 補充 Flat RAG 實測
- **畫面／操作：** 插入先前 Test D 真實回答截圖，框出 `Source: Chunk #2`、`Chunk #5`、`Chunk #1` 與 Elena Volkova；小標 `Flat RAG — Initial State`。不要在新版母帶中假裝這是同步執行的畫面。
- **EN:** Flat RAG also answers local tracing questions well when facts exist in text. Our strongest measured gains are in global aggregation and cross-chain error control.
- **中：** 當事實存在於文字中，Flat RAG 也能良好回答局部追蹤問題。我們測得的主要優勢集中於全域聚合與跨案件錯誤控制。

### M12｜02:50–03:15｜P12 Graph ML
- **畫面／操作：** 02:50 Betweenness Centrality 排名；03:00 Louvain communities；03:10 強調 `190 communities`、`Q = 0.7555` 及 Latvia 的結構性觀察。最後 1 秒停在圖表，硬切 Demo。
- **EN:** Betweenness centrality helps identify entities that connect different parts of the network. Louvain detects one hundred and ninety communities, with modularity around zero point seven five six. Three of the top five central entities are associated with Latvia. These are structural clues for further review, not estimates of criminal activity.
- **中：** 中介中心性協助辨識連接不同網絡區域的實體。Louvain 偵測出 190 個社群，模組度約為 0.756。中心性前五名有三個與拉脫維亞相關。這些是後續調查的結構線索，不代表犯罪活動的估計值。

## 4. 共用 90 秒 Demo：逐段操作與配音

以下每段均為 `[共用]`。母帶時間 = Demo 時間 + 03:15。兩個版本使用同一音畫素材。

### D01｜Demo 00:00–00:05｜母帶 03:15–03:20｜開場
- **畫面：** ARGUS Command Center，全螢幕；疊字 `ARGUS | PROJECT BLACKBOX`、`ACT 1 — The Broken Ledger`。顯示 `sameAs: BROKEN`、`subClassOf: IDLE`（以實際 UI 為準）。
- **操作：** 已在錄影前 Reset Demo，確認 GraphRAG；畫面內不必再重設。
- **EN:** A forty-eight-point-five-million-dollar transfer. The trail stops here.
- **中：** 一筆 4,850 萬美元的轉帳，線索在此中斷。

### D02｜00:05–00:11｜03:20–03:26｜Macro 1
- **畫面／操作：** 點 `>_ Cypher Console` → 開啟 `Interactive Blank Mode` → 選 `1. [Clue 1] Trace OPEX-704` → 填 `OPEX-704` → 等待程式碼完整出現 → `RUN CYPHER`。保留零筆結果或 PATH_TERMINATED 提示。
- **EN:** The direct graph query finds no downstream path.
- **中：** 直接圖譜查詢找不到下游路徑。

### D03｜00:11–00:20｜03:26–03:35｜Agent 01（A′）
- **畫面／操作：** 收起 Console（如遮擋）；右側 Agent 確認 `GraphRAG`；貼入下方固定問題 → 點 `Send query` 或 Enter。剪掉生成等待，突出 `PATH_TERMINATED`、`0 outbound transfers`、缺少 `SAME_AS`。不必展示整篇報告。
- **EN:** GraphRAG reports missing evidence and cannot identify the beneficial owner yet.
- **中：** GraphRAG 指出證據缺失，目前無法辨識實質受益人。

### D04｜00:20–00:26｜03:35–03:41｜VR 線索 1
- **畫面／操作：** 切至 iStaging 已定位好的 Supplier Tax ID Cross-Check 文件；放大 `OPEX-704`、`ADV-912`、`CY-884120`；游標指向兩組帳號共同 Tax ID。
- **EN:** A document reveals a shared tax ID.
- **中：** 文件揭露共同的 Tax ID。

### D05｜00:26–00:37｜03:41–03:52｜Macro 2
- **畫面／操作：** 切回 Command Center → Console → `2. [Clue 2] owl:sameAs Merge` → 填 `CY-884120` → 等待程式碼完成 → `RUN CYPHER`。展示 `SAME_AS` 邊、兩個供應商節點及延伸路徑，確認 `sameAs: ACTIVE`。
- **EN:** We apply the entity-resolution rule. A new relationship connects the two vendor records.
- **中：** 我們執行實體解析規則，新關係連結兩筆供應商紀錄。

### D06｜00:37–00:42｜03:52–03:57｜VR 線索 2
- **畫面／操作：** iStaging Offshore Shell Company Structure 文件；框出三間公司、金額與 Volkova Private Trust。
- **EN:** The offshore memo supports the recovered fund trail.
- **中：** 離岸公司備忘錄支持重新取得的資金路徑。

### D07｜00:42–00:52｜03:57–04:07｜Agent 02（B′）
- **畫面／操作：** 回到同一 Command Center，仍為 GraphRAG，使用與 D03 完全相同的問題，再按 Send query。保留送出與回答畫面；依序放大 `SAME_AS`、三筆金額及 `Elena Volkova`。不要切換場景或提前執行 Macro 3。
- **EN:** The same question now reveals three shell companies, a trust, and Elena Volkova as the beneficial owner.
- **中：** 相同問題現在揭露三間空殼公司、一個信託及實質受益人 Elena Volkova。

### D08｜00:52–00:57｜04:07–04:12｜VR 線索 3
- **畫面／操作：** iStaging Jurisdiction Taxonomy；框出 `OffshoreSecrecyHaven` → `HighRiskJurisdiction`。
- **EN:** The taxonomy provides our next classification rule.
- **中：** 類別階層提供下一個分類規則。

### D09｜00:57–01:07｜04:12–04:22｜Macro 3
- **畫面／操作：** 切回 ARGUS → `Offshore Vault` → Console → `3. [Clue 3] rdfs:subClassOf` → 填 `HighRiskJurisdiction` → 等待完整程式碼 → `RUN CYPHER`。展示實際 `INFERRED_HIGH_RISK` 關係及 `subClassOf: INFERRED` 狀態。
- **EN:** We materialize risk links for shell companies registered in the synthetic high-risk jurisdictions.
- **中：** 我們將登記於合成高風險司法管轄區的空殼公司風險關係物化。

### D10｜01:07–01:11｜04:22–04:26｜VR 線索 4
- **畫面／操作：** AML Red Flags Handbook；框出 R-14.1、R-14.2、R-14.3；疊字 `Project-defined indicators`，避免誤認為官方 FATF 條款。
- **EN:** Our indicators guide the evidence review.
- **中：** 專題指標引導證據審查。

### D11｜01:11–01:15｜04:26–04:30｜VR 線索 5
- **畫面／操作：** Risk Engine Rule Change Approval Log；框出 `ADM_VCHEN`、`RULE-AML-404`（依實際文件可見欄位）。疊字 `Control override — review required`。
- **EN:** An audit log reveals a control override.
- **中：** 稽核紀錄揭露控制規則的豁免。

### D12｜01:15–01:23｜04:30–04:38｜Macro 4
- **畫面／操作：** 切回 ARGUS → `Audit Forensics` → Console → `4. [Act 3] Global Syndicate Scan` → 填 `PROJECT_BLACKBOX` → 等待程式碼完整 → `RUN CYPHER`。收起 Console，顯示三條網絡。疊字 `3 networks | $106.9M initial disbursements`，這是已驗證合成案例總額，若 UI 未顯示可使用後製標註，不冒充原生 UI。
- **EN:** A global scan reveals three networks, totaling one hundred and six point nine million dollars.
- **中：** 全域掃描揭露三條網絡，原始交易總額為 1.069 億美元。

### D13｜01:23–01:28｜04:38–04:43｜Graph ML
- **畫面／操作：** 點 `Structural Risk` overlay → 點 `ML Metrics`（若面板遮圖，先拍 overlay 再拍 metrics，短切）；放大節點與社群顏色，避免聲稱它們代表犯罪機率。
- **EN:** Network metrics guide further investigation.
- **中：** 網絡指標引導後續調查。

### D14｜01:28–01:30｜04:43–04:45｜獨立收束
- **畫面／操作：** 完整圖譜定格，疊字 `ARGUS — Evidence to Insight`；音效與旁白結束。不要把結尾轉場延伸至 04:45 之後。
- **EN:** Evidence to insight.
- **中：** 從證據到洞察。

### 兩次 Agent 固定問題（直接複製）

```text
Trace the downstream funds and beneficial owner of OPEX-704. Explain the available graph evidence and any missing relationships.
```

**Agent 01**：A′ 初始斷鏈狀態；**Agent 02**：B′ 僅執行 Macro 2 後。保持相同問題、場景、GraphRAG 模式與版本，兩次都不加入額外提示。若回答措辭有所不同，依實際結果剪輯；必須保留第一次無下游、第二次完整路徑的真實證據。不得用 Macro 1 再跑一次作為修復驗證，因其查詢只走 ROUTED_TO，未必會經過 SAME_AS。

## 5. 五分鐘母帶結尾

### M13｜04:45–05:00｜P14 References / Closing｜母帶限定
- **畫面／操作：** 硬切 References，保留 GitHub QR 與來源文字；如需結論疊字，避免遮住 QR。最後 2 秒定格。
- **EN:** ARGUS connects formal knowledge, graph retrieval, and interactive investigation. Our results show benefits in global aggregation and evidence exploration. Human review remains essential. Thank you.
- **中：** ARGUS 連結形式化知識、圖譜檢索與互動式調查。結果顯示全域聚合及證據探索的價值。人工覆核仍不可或缺。謝謝。

## 6. 錄影前準備與實際錄製順序

| 素材代號 | 要錄製的內容 | 共用位置 |
|---|---|---|
| S01 | P1–P12、P14 投影片全螢幕素材 | 母帶限定 |
| S02 | Protégé/HermiT 真實推理畫面 | M07 |
| S03 | 原始 Flat RAG Test D 截圖／已有錄影 | M11 |
| S04 | ARGUS 初始狀態、Macro 1、A′ | D01–D03 |
| S05 | 五份 VR 文件，逐份獨立錄製 | D04、D06、D08、D10、D11 |
| S06 | Macro 2、B′ 真實連續操作 | D05、D07 |
| S07 | Macro 3 分類物化 | D09 |
| S08 | Macro 4、Structural Risk、ML Metrics | D12–D14 |
| S09 | 英文旁白與字幕 | 全部；D01–D14 完全共用 |

實際操作推薦先錄 S04→S06→S07→S08，維持同一次圖譜狀態演進；五份 VR 文件可以先分開錄好，再依分鏡插入，因為 VR 文件不會自動觸發 Neo4j 查詢。最後錄製旁白、剪輯與輸出。

### 錄製前檢查

- 確認使用正式重測的 Git commit、後端與前端版本；記下 commit hash。
- 確認 Neo4j、模型 API 及前端正常；Reset Demo 一次，確認初始 SAME_AS 與 INFERRED_HIGH_RISK 已清除。
- 開啟 iStaging 與 ARGUS 兩個分頁，預先定位五份文件，關閉通知及敏感資訊。
- 確認 Console 的 Interactive Blank Mode，等待每組程式碼完整輸入後才執行；不要在錄影中使用未驗證的快捷鍵。
- 不點擊 `Resolve Entity`、`Infer Taxonomy`、`Launch Autonomous Full-Graph Scan` 等替代流程，以免提前改變圖譜狀態；本腳本採手動 Macro 路線。
- 保留各次完整 Agent 回答、Diagnostic Cypher Trace（如有）及原始錄影；剪輯可縮短等待，但不得改寫 Agent 回答或拼接成不存在的操作結果。
- 若錄影中途失敗，先 Reset Demo，再從 D01 重新走一次狀態演進；不要把舊的已推理圖譜當初始狀態。

## 7. 剪輯與輸出

1. 建立 05:00、30 fps 母帶時間軸，依序放入 M01–M12、D01–D14、M13。
2. 先鎖定 D01 起點 03:15:00 與 D14 終點 04:45:00（HH 省略，格式為 MM:SS:FF）。Demo 內字幕與音效都應在邊界內完成。
3. 對操作畫面做跳剪、局部放大或加速；至少保留按鈕、輸入內容、結果三個可核對畫面。英文配音若偏慢，優先縮短旁白句子，不縮短必要證據畫面。
4. 輸出五分鐘母帶 `ARGUS_5min.mp4`，再從母帶擷取 Demo 成 `ARGUS_90sec.mp4`。兩者不重新配音或加片頭片尾。

若使用 FFmpeg 精確擷取（重新編碼以確保非關鍵影格邊界可精確切割）：

```bash
ffmpeg -i ARGUS_5min.mp4 -ss 00:03:15.000 -t 00:01:30.000 \
  -c:v libx264 -crf 18 -preset medium -c:a aac -b:a 192k \
  -movflags +faststart ARGUS_90sec.mp4

# 核對兩支影片的實際長度
ffprobe -v error -show_entries format=duration -of default=nw=1 ARGUS_5min.mp4
ffprobe -v error -show_entries format=duration -of default=nw=1 ARGUS_90sec.mp4
```

## 8. 最終驗收與已知限制

- 正式五題 Benchmark 依 Antigravity 2026-12-16 重測報告：Macro Recall 85% / 100%、Strict Pass 3/5 / 5/5、Q3 錯誤 2 / 0、Q5 Recall 25% / 100%。Q2–Q5 改善全部來自 Q5，不宣稱所有多跳問題皆改善。
- A′、B′ 的回覆為實際測試中觀察到的結果；生成文字可能在錄製時變動。G 的分類清單及形式化公理仍有問題，不使用 G 作為旁白證明。
- H 的三案件、五空殼公司與 $106.9M 符合合成答案；D12 不必增加第三次 Agent 問答。
- 本腳本使用先前確認的投影片順序、介面名稱與案例資料，以及使用者提供的最新版重測報告；尚未重新核對最新版原始碼、原始 Benchmark 檔案或所有 VR 文件畫面。錄製前以實際介面與文件欄位核對。若 UI 標籤更新，調整操作文字即可，不改動研究結論。
- 90 秒時間分配採密集剪輯，尤其 Macro 輸入、API 等待與五份 VR 文件；建議預錄再剪，無需一次完成即時操作。若需要保留更多閱讀時間，可在不改變 03:15–04:45 邊界的前提下縮短轉場或旁白。
