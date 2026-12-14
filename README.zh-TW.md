# PROJECT BLACKBOX — ARGUS Investigation OS

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Neo4j 5.x](https://img.shields.io/badge/Neo4j-Knowledge_Graph-008CC1?logo=neo4j&logoColor=white)](https://neo4j.com/)
[![OWL 2 Ontology](https://img.shields.io/badge/Ontology-OWL_2_%2F_Prot%C3%A9g%C3%A9-6B4C9A)](https://protege.stanford.edu/)
[![Gemini GraphRAG](https://img.shields.io/badge/Google_Gemini-GraphRAG-4285F4?logo=google&logoColor=white)](https://ai.google.dev/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)

> [English](README.md) | **繁體中文**

**PROJECT BLACKBOX（代號：ARGUS Investigation OS）** 是為「資料探勘與知識開發（EMI）」期末專題所開發的新世代跨境反洗錢（AML）數位鑑識情報平台。

ARGUS 結合 **沉浸式空間鑑識（iStaging 360° VR）**、**Neo4j 知識圖譜**、**OWL 2 形式化本體推理**、**NetworkX 圖機器學習** 與 **Google Gemini GraphRAG**，旨在從真實 FinCEN 交易雜訊中，揭露拆分帳本的企業偽裝、多層離岸空殼公司網路，以及隱藏在背後的最終實質受益人（UBO）。

---

## 系統架構概覽

ARGUS Investigation OS 採用五層神經符號（Neuro-Symbolic）架構設計：

1. **資料與知識圖譜層（`Neo4j 5.x + APOC`）**
   整合真實世界的 FinCEN SAR 背景實體（`Filing`、`Entity`、`Country`）與高精度合成洗錢拓撲（Chain A、B、C），並建置雙向量索引（`fatf_regulation_index` 與 `traditional_rag_chunks_index`）。
2. **形式化本體與語意推理層（`OWL 2 / Protégé` ＋ Cypher 物化執行）**
   於 `ontology/blackbox_aml.ttl` 定義形式化公理（`owl:hasKey(:hasTaxId)` → `owl:sameAs`、`OffshoreSecrecyHaven` $\sqsubseteq$ `HighRiskJurisdiction`、`owl:disjointWith`、`owl:inverseOf`），於設計期透過 Protégé/HermiT 驗證一致性，執行期則由 FastAPI 以確定性 Neo4j Cypher 規則物化（`POST /api/ontology/resolve-sameas`、`POST /api/ontology/infer-subclass`）。
3. **圖機器學習層（`NetworkX + Louvain`）**
   於無權重異質交易網路上計算非監督式結構風險指標——包含正規化中介中心性（`betweennessScore`）、Louvain 社群分群（`communityId` 與動態持久化之 `modularityQ`），以及案件子圖結構性風險指數（API 欄位 `mlRiskScore = 0.70×Betweenness + 0.30×Degree`，Min-Max 正規化至 `[0.15, 1.00]`）。
4. **代理智能與 GraphRAG 層（`FastAPI + Google Gemini`）**
   結合針對本專題自訂 AML 紅旗指標（`R-14.1`–`R-14.3`，參考 FATF 第 10、18、19、20、24 項建議）的 Top-3 向量檢索，與 **6 組預定義確定性多跳 Cypher 查詢模板（Template-Based GraphRAG，非開放式 Text-to-Cypher 以避免查詢幻覺）**，並配備波浪式同構圖樣掃描之 **自主圖譜代理（Autonomous Graph Agent）**。
5. **互動式空間與視覺鑑識層（`Cytoscape.js + iStaging 360° VR`）**
   將戰術級多場景圖譜指揮主控台（`command`、`offshore`、`audit`）與 360° 虛擬犯罪現場勘查結合，讓實體／數位稽核線索能即時解鎖語意圖譜橋接。

---

## 專案目錄結構

```text
DMKD-Final-Project/
├── README.md                        # 專案總覽與快速開始指南（英文版）
├── README.zh-TW.md                  # 專案總覽與快速開始指南（繁體中文版）
├── .env.example                     # 環境變數設定範本
├── .gitignore                       # Git 忽略規則
├── docs/
│   ├── DATA_CONTRACT.md             # 單一事實來源：資料綱要、實體與 API 契約
│   ├── ONTOLOGY_MAPPING.md          # FinCEN 對應 OWL 2 DL 規格與資料集限制
│   ├── GRAPH_ML_INSIGHTS.md         # 中介中心性、Louvain 與結構性風險分析報告
│   └── figures/                     # EDA、Graph ML 與 RAG 評測圖表（300 DPI）
├── ontology/
│   ├── blackbox_aml.ttl             # OWL 2 DL 形式化本體（完整涵蓋 Chain A/B/C）
│   └── protege_evidence/            # Protégé/HermiT 驗證步驟指南與推理機截圖
├── data/
│   ├── raw/                         # 本機 FinCEN 背景資料目錄（由 Git 忽略）
│   ├── knowledge_base/              # 專題自訂 AML 紅旗指標（R-14.x）與案件語料
│   └── cypher/                      # 冪等初始化（01_）與範圍限定重置（02_）Cypher 腳本
├── scripts/
│   ├── verify_env.py                # 端到端環境、Neo4j/APOC 與 Gemini API 診斷工具
│   ├── eda_fincen.py                # FinCEN Schema 探測與探索性資料分析
│   ├── run_cypher_init.py           # PROJECT_BLACKBOX 案件圖譜初始化腳本
│   ├── ingest_vectors.py            # 雙 3072 維 Neo4j 向量索引建置腳本
│   ├── run_graph_ml.py              # NetworkX 中介中心性 + Louvain 分析與 Neo4j 寫回
│   └── test_api.py                  # 後端 API 冒煙測試腳本
├── evaluation/
│   ├── benchmark_questions.json     # 5 題 AML 評測題庫（含跨鏈污染檢查清單）
│   ├── run_benchmark.py             # 可重現之 Traditional RAG vs. GraphRAG 評測腳本
│   └── results/                     # 量化比較報告（rag_comparison_report.md）
├── backend/
│   ├── requirements.txt             # Python 後端與資料科學相依套件
│   ├── tests/                       # Cypher 終端機安全護欄與 4 步驟巨集測試
│   └── app/
│       ├── routers/                 # FastAPI REST 端點（/graph、/ontology、/agent、/ml、/cypher）
│       └── services/                # GraphRAG、Traditional RAG 與 Gemini 服務邏輯
├── frontend/                        # React + Vite + Cytoscape.js 互動調查儀表板
└── assets_vr/
    └── panoramas/                   # 360° 等距柱狀投影 VR 房間場景（3 間鑑識室）
```

---

## 快速開始

### 前置需求
- **Python** `3.10+`
- **Neo4j** `5.x`（Neo4j Desktop 或 Docker），需安裝並啟用 **APOC** 外掛
- **Google Gemini API Key**（需具備 `gemini-2.5-flash` 與 `gemini-embedding-001` 存取權限）

### 1. 建立虛擬環境並安裝相依套件

```bash
# 於專案根目錄執行
python3 -m venv .venv
source .venv/bin/activate

pip install --upgrade pip
pip install -r backend/requirements.txt
```

### 2. 設定環境變數

複製 `.env.example` 為 `.env`，並填入您的本機 Neo4j 連線資訊與 Gemini API Key：

```bash
cp .env.example .env
```

`.env` 中的必要變數：
- `NEO4J_URI`（預設：`neo4j://127.0.0.1:7687`）
- `NEO4J_USER` / `NEO4J_PASSWORD` / `NEO4J_DATABASE`
- `GEMINI_API_KEY`
- `GEMINI_CHAT_MODEL`（`gemini-2.5-flash`）
- `GEMINI_EMBEDDING_MODEL`（`gemini-embedding-001`）

### 3. 驗證環境與連線狀態

執行診斷腳本以驗證 `.env` 設定、Neo4j Bolt 連線、現有 FinCEN 節點標籤、APOC 外掛狀態及 Gemini API 回應是否正常：

```bash
python scripts/verify_env.py
```

當所有檢查皆通過時，終端機將在三個驗證階段皆顯示 `[PASS]`。

---

### 4. 初始化知識圖譜、向量索引與圖機器學習

> **FinCEN 背景資料集與知識整合說明**：背景圖譜（`4,507 :Filing`、`2,763 :Entity`、`254 :Country`）來自公開之 ICIJ FinCEN Files Neo4j 資料集。由於公開 SAR 資料缺乏企業內部總帳、拆單稅號與最終受益人（UBO）結構，本專題建立 Chain A/B/C 合成調查案件（以 `caseTag: "PROJECT_BLACKBOX"` 嚴格隔離），並透過共享 `:Country` 節點（`VGB`、`CYP`、`LVA`）與真實 FinCEN 背景網路銜接。

```bash
# 1. 注入 PROJECT_BLACKBOX Chain A/B/C 與本體階層（冪等可重複執行）
python scripts/run_cypher_init.py

# 2. 建置雙 3072 維 Neo4j 向量索引（fatf_regulation_index 與 traditional_rag_chunks_index）
python scripts/ingest_vectors.py

# 3. 執行 NetworkX 中介中心性與 Louvain 社群分析，並將指標與 Modularity Q 寫回 Neo4j
python scripts/run_graph_ml.py
```

### 5. 啟動前後端服務

```bash
# 終端機 1 — FastAPI 後端（http://127.0.0.1:8000）
uvicorn backend.app.main:app --reload --port 8000

# 終端機 2 — React + Cytoscape.js 前端（http://localhost:5173）
cd frontend && npm install && npm run dev
```

---

## 形式化本體與語意推理（Protégé ＋ Cypher 規則物化）

- **本體檔案**：[`ontology/blackbox_aml.ttl`](ontology/blackbox_aml.ttl)（對齊 Schema.org 與 EDM Council FIBO），完整涵蓋 Chain A、B、C 共 **19 個案件實體** 與 **3 個案件假設司法管轄區**（`VGB`、`CYP`、`LVA`）。
- **核心 OWL 2 DL 公理**：
  - `:VendorEntity` 上定義 `owl:hasKey ( :hasTaxId )` → 推導 `OPEX-704 ≡ ADV-912`（`CY-884120`）、`IT-409 ≡ MKT-815`（`VG-551092`）、`LOG-202 ≡ CON-667`（`LV-903418`）。
  - `:OffshoreSecrecyHaven rdfs:subClassOf :HighRiskJurisdiction` 與定義類別 `:HighRiskShellEntity` → 自動將 5 間離岸空殼公司歸類為高風險實體。
  - `:FinancialEntity owl:disjointWith :InternalAccount` 與 `:beneficialOwnerOf owl:inverseOf :hasBeneficialOwner`。
- **技術邊界與合規用語說明**：
  - 形式化 OWL 2 DL 一致性與推理於設計期使用 **Protégé + HermiT** 離線驗證（詳見 [`ontology/protege_evidence/README.md`](ontology/protege_evidence/README.md)）；執行期由 FastAPI 透過確定性 Neo4j Cypher 規則物化執行（`POST /api/ontology/resolve-sameas`、`POST /api/ontology/infer-subclass`），並非於 API 請求時即時呼叫 HermiT。
  - [`data/knowledge_base/fatf_regulations.md`](data/knowledge_base/fatf_regulations.md) 中的 `R-14.1`–`R-14.3` 為**本專題自訂 AML 紅旗指標編號**，參考 FATF 官方第 10、18、19、20、24 項建議（並非官方第 14 項建議）；將 `VGB`、`CYP`、`LVA` 設為 `:OffshoreSecrecyHaven` 亦屬於**合成教學案件之本體假設**，不代表 FATF 官方黑灰名單認定。

---

## 圖機器學習分析（Graph Machine Learning）

完整量化結果與圖表見 [`docs/GRAPH_ML_INSIGHTS.md`](docs/GRAPH_ML_INSIGHTS.md)。

- **圖譜範圍與邊語意**：共 `2,299` 個節點與 `2,874` 條有向邊，整合 FinCEN SAR 交易邊（`ORIGINATOR -> BENEFITS`）、`PROJECT_BLACKBOX` 案件邊與共享國家橋接。非金流所有權／合規邊（`BENEFICIAL_OWNER_OF`、`EXEMPTED_RULE`）金額固定為 `0.0`，Betweenness 與 Louvain 皆執行於**無權重異質調查拓樸**。
- **核心量化結果**：
  - **Louvain 社群偵測**：於無權重拓樸上共偵測 `190` 個社群，**模組度 Q = `0.7555`**（動態持久化至 `:GraphMLMetadata {id: 'LATEST'}` 並由 `GET /api/ml/metrics` 讀取）。
  - **前 3 大結構轉運咽喉**：`HSBC`（`HKG`，BC `0.000050`）、`JSC Norvik Banka`（`LVA`，BC `0.000008`）、`AS Expobank`（`LVA`，BC `0.000005`）。
- **結構性風險指數（`mlRiskScore`）**：為維持 API Schema 相容性保留欄位名 `mlRiskScore`，實際為**非監督式圖結構中心性指標**（案件無向子圖上計算 `0.70 × Betweenness + 0.30 × Degree` 後 Min-Max 正規化至 `[0.15, 1.00]`），**並非**監督式分類模型預測之洗錢機率。

![Top 10 Betweenness Centrality](docs/figures/ml_top_betweenness.png)

---

## 基準測試：傳統向量 RAG vs. 本體強化 GraphRAG

完整逐題比較與實驗公平性揭露見 [`evaluation/results/rag_comparison_report.md`](evaluation/results/rag_comparison_report.md)（可執行 `python evaluation/run_benchmark.py` 重現）。

| 評估指標 | 傳統向量 RAG（Top-5 切片） | ARGUS GraphRAG（模板 Cypher + OWL 2） | 差異 |
| :--- | ---: | ---: | ---: |
| **整體平均實體召回率（Q1–Q5）** | `85.0%` | `100.0%` | `+15.0 pp` |
| **多跳實體召回率（Q2–Q5）** | `81.2%` | `100.0%` | `+18.8 pp` |
| **嚴格無跨鏈污染通過率（100% Recall 且 0 錯誤歸因）** | `3 / 5` | `5 / 5` | `+2` |

- **實證重點**：兩者在單一案件範圍內的 Q1、Q2、Q4 均達 `100%` 實體召回率（平手）；GraphRAG 的實質優勢體現在 **Q3**（傳統 RAG 雖命中關鍵字卻將 Chain B/C 的 `Baltic Crest Holdings` 與 `Valkyrie Nordics Ltd.` 錯誤歸因至 Meridian Clearing Hub 下游）與 **Q5**（跨三條鏈全域計數突破 Top-5 切片上限，傳統 RAG 僅 `25.0%`，GraphRAG 達 `100.0%`）。
- **檢索架構、引用邊界與展示安全揭露**：
  - **模板化 GraphRAG**：採用 **6 組預定義確定性 Cypher 查詢模板** 搭配 Top-3 法規向量檢索（非開放式 LLM Text-to-Cypher）。
  - **可解釋性原型邊界**：圖譜節點高亮係依據回答中的實體匹配，法規卡片顯示向量檢索結果；系統尚未進行逐句語意蘊含（Claim-to-Evidence）驗證。
  - **本機展示用 Cypher Console**：為支援現場互動示範 `MERGE` / `SET` 本體推論，Console 預設於受控本機環境開放特定寫入語法；現有 Regex Guardrail 屬展示防誤刪護欄，非生產環境資料庫權限隔離（RBAC）。

![Traditional RAG vs GraphRAG Benchmark](docs/figures/rag_vs_graphrag_benchmark.png)

---

## 沉浸式 360° VR 數位鑑識導覽（iStaging）

三張 360° 等距柱狀投影全景圖存放於 [`assets_vr/panoramas/`](assets_vr/panoramas/)，並與前端儀表板三個場景 1-to-1 對應：

1. **指揮中心（`command`）** — `現代金融指揮中心全景-1.png`：總帳異常（`FIN_MERIDIAN` → `OPEX-704`、`$48.5M`、`GL-9901`），呈現第一幕斷鏈（`PATH_TERMINATED`）狀態。
2. **離岸清算金庫（`offshore`）** — `高科技世界地圖檔案庫人體藝術-2.png`：揭露共享稅號 `CY-884120` 串聯 `OPEX-704 ↔ ADV-912`，並追蹤 `VGB`、`CYP`、`LVA` 三國空殼匯流至 `Volkova Private Trust`。
3. **內部合規稽核室（`audit`）** — `高端合規指揮中心全景-3.png`：揪出內部共犯 `Victor Chen (ADM_VCHEN)` 擅自豁免 `RULE-AML-404` 紀錄。

> _說明_：前端響應式介面（支援 `<= 1024px` 窄視窗）專為嵌入 iStaging 360° VR 熱點視窗設計；待 iStaging 公開連結發布後可直接補錄於此。
