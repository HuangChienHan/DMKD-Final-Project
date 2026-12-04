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
2. **形式化本體與語意推理層（`OWL 2 / Protégé`）**
   強制執行形式化領域公理，包括跨拆分企業供應商帳本的 `owl:sameAs` 實體消歧（例如：合併共用統一編號／稅務識別碼的偽裝帳戶），以及 `rdfs:subClassOf` 包含推理（`OffshoreSecrecyHaven` $\sqsubseteq$ `HighRiskJurisdiction`）。
3. **圖機器學習層（`NetworkX + Louvain`）**
   計算交易網路的結構風險指標——特別是透過正規化中介中心性（Normalized Betweenness Centrality，`betweennessScore`）精準定位金融瓶頸節點，並利用 Louvain 模組度演算法（`communityId`）隔離共謀洗錢集團。
4. **代理智能與 GraphRAG 層（`FastAPI + Google Gemini`）**
   結合針對 FATF 反洗錢建議書的向量檢索與多跳 Cypher 圖譜遍歷（`neo4j-graphrag` + `gemini-2.5-flash`），並配備能於全資料庫進行波浪式同構圖樣掃描的 **自主圖譜代理（Autonomous Graph Agent）**。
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
│   └── figures/                     # 系統架構與分析圖表
├── ontology/
│   └── protege_evidence/            # OWL 2 本體檔案（.owl/.ttl）與 Protégé 推理機截圖
├── data/
│   ├── raw/                         # FinCEN 背景資料集與 Neo4j 傾印檔（由 Git 忽略）
│   ├── knowledge_base/              # FATF AML 法規 Markdown/JSON 語料庫
│   └── cypher/                      # 具確定性的 Cypher 匯入、約束與索引腳本
├── scripts/
│   └── verify_env.py                # 端到端環境、Neo4j/APOC 與 Gemini API 診斷工具
├── evaluation/
│   └── results/                     # 傳統向量 RAG 與 GraphRAG 基準測試輸出結果
├── backend/
│   ├── requirements.txt             # Python 後端與資料科學相依套件
│   └── app/
│       ├── routers/                 # FastAPI REST 端點（/graph、/ontology、/agent、/ml）
│       └── services/                # Neo4j 驅動程式、OWL 推理、GraphRAG 與自主代理邏輯
├── frontend/                        # 互動式 Cytoscape.js 調查儀表板
└── assets_vr/
    ├── panoramas/                   # 360° 等距柱狀投影 VR 房間場景
    ├── clues_en/                    # 供 VR 房間使用的英文鑑識證物與帳本憑證
    └── icons/                       # 自訂 UI 與 VR 熱點標記圖示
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

## 形式化本體與語意推理（Protégé）

> _佔位區塊 — Phase 1/2 交付項目_  
> 形式化 OWL 2 類別階層、物件屬性、SWRL / `owl:sameAs` 實體合併公理，以及來自 **Protégé** 的 Pellet/HermiT 推理機驗證截圖將記錄於此（`ontology/protege_evidence/`）。

---

## 圖機器學習分析（Graph Machine Learning）

> _佔位區塊 — Phase 2/3 交付項目_  
> 針對混合 FinCEN 與合成洗錢圖譜之 **正規化中介中心性（Normalized Betweenness Centrality）** 瓶頸節點排序與 **Louvain 社群偵測** 的方法論及量化結果將記錄於此。

---

## 基準測試：傳統向量 RAG vs. 本體強化 GraphRAG

> _佔位區塊 — Phase 4 交付項目_  
> 比較 `traditional_rag_chunks_index` 與 `fatf_regulation_index` + Cypher 圖譜遍歷之評估指標（多跳準確率、幻覺率、UBO 歸因召回率、路徑終止誠實度）將發布於 `evaluation/results/`。

---

## 沉浸式 360° VR 數位鑑識導覽（iStaging）

> _佔位區塊 — Phase 5 交付項目_  
> 即時 **iStaging 360° 虛擬鑑識空間** 連結（`指揮中心`、`離岸清算金庫` 與 `內部合規稽核辦公室`）以及互動式線索導覽說明將連結於此。
