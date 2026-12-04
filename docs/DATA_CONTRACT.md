# PROJECT BLACKBOX (ARGUS Investigation OS) — 資料與介面規格契約 (Single Source of Truth)

> **版本狀態**：v1.0.0 (Phase 0 Locked)  
> **契約原則**：本文件為整個專案的**單一真相來源（Single Source of Truth）**。後續所有 Neo4j Cypher 匯入腳本、OWL 2 本體檔案、FastAPI 後端服務、NetworkX 圖機器學習腳本、Gemini GraphRAG 檢索器與前端 Cytoscape.js / iStaging 360° VR 互動模組，皆必須百分之百遵守本契約定義之節點命名、屬性鍵值與 API JSON Schema，嚴禁自行增刪或變更欄位命名。  
> **語言規範**：內部架構說明與開發註解採用**繁體中文（台灣用語）**；所有寫入資料庫之實體名稱、節點標籤、屬性鍵值、API 欄位與前端顯示字串一律使用**專業英文**。

---

## 1. 案件實體與三條平行洗錢網絡命名契約 (Case Entities & Parallel Laundering Networks)

本系統於真實 FinCEN 檔案背景噪音之上，植入三條具備同構雙重帳目偽裝（Split-Ledger Disguise）特徵之跨國洗錢鏈：
- **Chain A**：主線互動調查案件（結合 iStaging 360° VR 現場線索、OWL `sameAs` 實體解析與 `HighRiskJurisdiction` 子類別推論）。
- **Chain B & Chain C**：隱藏於背景圖譜中的平行犯罪網絡，專供自主探勘代理（Autonomous Graph Agent）透過結構同構規則批次揭露。

### 1.1 Chain A — 主線調查案（總洗錢規模：`$48,500,000` USD）

| 角色定位 | 節點標籤 (Label) | 唯一識別碼 (`id`) | 核心標準屬性 (Key Properties) |
| :--- | :--- | :--- | :--- |
| **來源清算基金** | `FinancialEntity` | `FIN_MERIDIAN` | `name: "Meridian Clearing Hub"`, `totalOutflow: 48500000.0`, `currency: "USD"` |
| **偽裝帳目 A（營運支出）** | `VendorEntity` | `OPEX-704` | `name: "Apex Cloud Infra (OPEX-704)"`, `taxId: "CY-884120"`, `ledgerCode: "GL-9901"` |
| **偽裝帳目 B（顧問合約）** | `VendorEntity` | `ADV-912` | `name: "Apex Eurasia Advisory (ADV-912)"`, `taxId: "CY-884120"`, `voucherCode: "VOUCHER-GL-9901"` |
| **離岸空殼公司 1** | `ShellCompany` | `SHELL_AEGIS` | `name: "Aegis Holdings Ltd."`, `jurisdictionCode: "VGB"`, `routedAmount: 18500000.0` |
| **離岸空殼公司 2** | `ShellCompany` | `SHELL_VALKYRIE` | `name: "Valkyrie Advisory Group"`, `jurisdictionCode: "CYP"`, `routedAmount: 16000000.0` |
| **離岸空殼公司 3** | `ShellCompany` | `SHELL_BALTIC_STAR` | `name: "Baltic Star Capital"`, `jurisdictionCode: "LVA"`, `routedAmount: 14000000.0` |
| **最終受益信託** | `BeneficiaryTrust` | `TRUST_VOLKOVA` | `name: "Volkova Private Trust"`, `totalAssets: 48500000.0` |
| **跨國洗錢主謀** | `Person` | `PER_VOLKOVA` | `name: "Elena Volkova"`, `role: "Ultimate Beneficial Owner"`, `chainId: "CHAIN_A"` |
| **內部共犯帳號** | `InternalAccount` | `ADM_VCHEN` | `name: "Victor Chen"`, `accountId: "ADM_VCHEN"`, `department: "Compliance Audit"`, `exemptionRule: "RULE-AML-404"` |

**Chain A 金流與共犯拓樸路徑**：
1. `Meridian Clearing Hub` -[:`PAID_TO`]-> `OPEX-704` / `ADV-912`（斷裂於雙重供應商帳目；兩者共享 `taxId: "CY-884120"` 與憑證編碼 `GL-9901`，待觸發 `SAME_AS` 橋接）。
2. 經 `SAME_AS` 實體合併後串聯至三家離岸空殼公司：
   - -[:`ROUTED_TO` {`amount: 18500000.0`}]-> `Aegis Holdings Ltd.` -[:`REGISTERED_IN`]-> `Country {code: "VGB"}`
   - -[:`ROUTED_TO` {`amount: 16000000.0`}]-> `Valkyrie Advisory Group` -[:`REGISTERED_IN`]-> `Country {code: "CYP"}`
   - -[:`ROUTED_TO` {`amount: 14000000.0`}]-> `Baltic Star Capital` -[:`REGISTERED_IN`]-> `Country {code: "LVA"}`
3. 三家空殼公司匯聚：-[:`ROUTED_TO`]-> `Volkova Private Trust` <-[:`BENEFICIAL_OWNER_OF`]- `Elena Volkova`。
4. 內部稽核繞過：`Victor Chen (ADM_VCHEN)` -[:`EXEMPTED_RULE`]-> `OPEX-704` & `ADV-912`。

---

### 1.2 Chain B — 自主探勘案 1（總洗錢規模：`$31,000,000` USD）

| 角色定位 | 節點標籤 (Label) | 唯一識別碼 (`id`) | 核心標準屬性 (Key Properties) |
| :--- | :--- | :--- | :--- |
| **來源主權基金** | `FinancialEntity` | `FIN_NORDIC` | `name: "Nordic Sovereign Capital"`, `totalOutflow: 31000000.0`, `currency: "USD"` |
| **雙重帳目 1** | `VendorEntity` | `IT-409` | `name: "Nordic Core Systems (IT-409)"`, `taxId: "VG-551092"` |
| **雙重帳目 2** | `VendorEntity` | `MKT-815` | `name: "Nordic Brand Partners (MKT-815)"`, `taxId: "VG-551092"` |
| **離岸空殼公司** | `ShellCompany` | `SHELL_VALKYRIE_NORDICS` | `name: "Valkyrie Nordics Ltd."`, `jurisdictionCode: "VGB"`, `routedAmount: 31000000.0` |
| **幕後主謀** | `Person` | `PER_VANCE` | `name: "Marcus Vance"`, `role: "Ultimate Beneficial Owner"`, `chainId: "CHAIN_B"` |

**Chain B 拓樸摘要**：`Nordic Sovereign Capital` -> (`IT-409` & `MKT-815`, 共享 `taxId: "VG-551092"`) -> `Valkyrie Nordics Ltd.` (`VGB`) <-[:`BENEFICIAL_OWNER_OF`]- `Marcus Vance`。

---

### 1.3 Chain C — 自主探勘案 2（總洗錢規模：`$27,400,000` USD）

| 角色定位 | 節點標籤 (Label) | 唯一識別碼 (`id`) | 核心標準屬性 (Key Properties) |
| :--- | :--- | :--- | :--- |
| **來源基建基金** | `FinancialEntity` | `FIN_HELIOS` | `name: "Helios Infrastructure Fund"`, `totalOutflow: 27400000.0`, `currency: "USD"` |
| **雙重帳目 1** | `VendorEntity` | `LOG-202` | `name: "Baltic Freight Solutions (LOG-202)"`, `taxId: "LV-903418"` |
| **雙重帳目 2** | `VendorEntity` | `CON-667` | `name: "Helios Structural Consult (CON-667)"`, `taxId: "LV-903418"` |
| **離岸空殼公司** | `ShellCompany` | `SHELL_BALTIC_CREST` | `name: "Baltic Crest Holdings"`, `jurisdictionCode: "LVA"`, `routedAmount: 27400000.0` |
| **幕後主謀** | `Person` | `PER_LINDQVIST` | `name: "Soren Lindqvist"`, `role: "Ultimate Beneficial Owner"`, `chainId: "CHAIN_C"` |

**Chain C 拓樸摘要**：`Helios Infrastructure Fund` -> (`LOG-202` & `CON-667`, 共享 `taxId: "LV-903418"`) -> `Baltic Crest Holdings` (`LVA`) <-[:`BENEFICIAL_OWNER_OF`]- `Soren Lindqvist`。

---

## 2. Neo4j 本體類別階層與關鍵關係定義 (Ontology Schema & Graph Indices)

### 2.1 標準節點標籤 (Node Labels)
所有應用層與推論查詢固定操作以下 9 種標準標籤（相容保留原始 FinCEN 之 `Filing`、`Entity` 背景標籤供統計與混合視覺化使用）：
1. `FinancialEntity`：資金來源金融機構、清算中心或主權／基建基金。
2. `VendorEntity`：企業帳冊登記之外部供應商帳目（可能存在同一實體拆分多帳號之偽裝）。
3. `ShellCompany`：設立於離岸司法管轄區之空殼公司。
4. `BeneficiaryTrust`：匯聚多層次分流資金之最終受益人私募信託。
5. `InternalAccount`：金融機構內部員工／系統管理員帳號（用於追蹤內鬼竄改或豁免稽核規則）。
6. `Person`：自然人實體（如最終受益所有人 UBO 主謀）。
7. `Country`：國家或司法管轄區（以 ISO 3166-1 alpha-3 代碼如 `"VGB"`, `"CYP"`, `"LVA"` 作為 `code` 主鍵）。
8. `OntologyClass`：儲存於 Neo4j 內之形式化 OWL 2 類別節點（如 `OffshoreSecrecyHaven`, `HighRiskJurisdiction`）。
9. `RegulationChunk`：FATF 國際反洗錢法規與內部稽核規範之文本切片節點（含 Embedding 向量）。

**通用節點基礎屬性規範**：
- `id` (`string`, Unique Constraint)：全圖譜唯一識別碼（Cytoscape.js 直接對應 `data.id`）。
- `name` (`string`)：英文展示名稱（Cytoscape.js 對應 `data.label`）。
- `sceneTags` (`list<string>`)：標記該節點所屬之 VR 調查場景，允許值為 `["command", "offshore", "audit"]`。

### 2.2 標準關係類型 (Relationship Types)
1. `PAID_TO`：`FinancialEntity` 支付款項予 `VendorEntity`（屬性：`amount`, `currency`, `txDate`）。
2. `ROUTED_TO`：資金於 `VendorEntity`、`ShellCompany`、`BeneficiaryTrust` 之間的分流與匯聚移轉（屬性：`amount`, `currency`, `layer`）。
3. `REGISTERED_IN`：`ShellCompany` 或 `VendorEntity` 註冊於特定 `Country`。
4. `BENEFICIAL_OWNER_OF`：`Person` 為 `BeneficiaryTrust` 或 `ShellCompany` 之實質受益人。
5. `EXEMPTED_RULE`：`InternalAccount` 對特定 `VendorEntity` 施加合規豁免或白名單覆寫（屬性：`ruleCode`, `timestamp`）。
6. `SAME_AS`：**動態語意推論邊**。當觸發 OWL `owl:sameAs` 實體解析（如偵測到共享 `taxId` 或關聯傳票編號）時動態建立於兩個 `VendorEntity` 之間（屬性：`inferredBy: "OWL_SAME_AS"`, `matchedKey`, `confidence: 1.0`）。
7. `INSTANCE_OF`：實例節點（如 `Country`）歸屬於特定 `OntologyClass`。
8. `SUBCLASS_OF`：`OntologyClass` 之間的類別繼承階層關係（對應 `rdfs:subClassOf`）。

### 2.3 顯式司法管轄區本體階層 (Explicit Ontology Class Hierarchy)
系統在圖譜中顯式建立以下三層級本體推論鏈，使查詢「高風險司法管轄區（`HighRiskJurisdiction`）」時能自動涵蓋未直接標記字串之離岸保密天堂：

```text
(:Country {code: "VGB", name: "British Virgin Islands"}) -[:INSTANCE_OF]-> (:OntologyClass {id: "CLS_OFFSHORE_HAVEN", name: "OffshoreSecrecyHaven"})
(:Country {code: "CYP", name: "Cyprus"})                 -[:INSTANCE_OF]-> (:OntologyClass {id: "CLS_OFFSHORE_HAVEN", name: "OffshoreSecrecyHaven"})
(:Country {code: "LVA", name: "Latvia"})                 -[:INSTANCE_OF]-> (:OntologyClass {id: "CLS_OFFSHORE_HAVEN", name: "OffshoreSecrecyHaven"})

(:OntologyClass {id: "CLS_OFFSHORE_HAVEN", name: "OffshoreSecrecyHaven"}) -[:SUBCLASS_OF]-> (:OntologyClass {id: "CLS_HIGH_RISK_JURISDICTION", name: "HighRiskJurisdiction"})
```

### 2.4 圖機器學習回寫屬性 (Graph ML Write-back Properties)
由 NetworkX 與 `python-louvain` 計算完成後，統一寫回對應實體節點（`FinancialEntity`, `VendorEntity`, `ShellCompany`, `BeneficiaryTrust`, `Person`, `InternalAccount`）：
- `betweennessScore` (`float`)：正規化介數中心性分數（Normalized Betweenness Centrality，介於 `0.0` ~ `1.0`），用於量化洗錢樞紐瓶頸程度並映射前端節點視覺尺寸。
- `communityId` (`int`)：Louvain 模組化演算法偵測之社群編號（非負整數），用於標記結構緊密之犯罪集團子群聚。

### 2.5 Neo4j 向量索引契約 (Vector Index Names)
為公平對比「傳統純向量檢索（Traditional Vector RAG）」與「知識圖譜增強檢索（GraphRAG）」，固定建立以下兩組獨立向量索引（使用 `gemini-embedding-001` 產生向量，餘弦相似度 `cosine`）：
- `fatf_regulation_index`：**GraphRAG 專用向量索引**，建立於 `:RegulationChunk(embedding)` 之上，檢索後結合 Cypher 圖譜多跳鄰域展開（VectorCypherRetriever）。
- `traditional_rag_chunks_index`：**傳統 RAG 對照組專用向量索引**，建立於純文本壓平切片 `:FlatDocumentChunk(embedding)`（或獨立標籤切片）之上，僅執行 Top-K 向量相似度檢索，不執行任何圖譜遍歷或本體推論。

---

## 3. FastAPI REST 介面與 Cytoscape JSON 契約 (API & Frontend Contract)

所有 API 路由統一掛載於 `/api` 前綴下，回傳格式皆為 UTF-8 JSON，欄位命名採用 `camelCase`（透過 Pydantic `alias` 或直出屬性對齊前端 TypeScript 與 Cytoscape.js 標準格式）。

### 3.0 共用基礎元件：Cytoscape 元素結構

```python
from typing import Literal, Optional, Any
from pydantic import BaseModel, Field

SceneType = Literal["command", "offshore", "audit"]

class CytoscapeNodeData(BaseModel):
    # Cytoscape 節點核心資料結構
    id: str = Field(..., description="Unique node ID matching Neo4j id property")
    label: str = Field(..., description="Display name in English")
    category: str = Field(..., description="Primary Neo4j node label, e.g., VendorEntity, ShellCompany")
    taxId: Optional[str] = None
    jurisdictionCode: Optional[str] = None
    amount: Optional[float] = None
    betweennessScore: Optional[float] = Field(default=0.0, description="Graph ML betweenness centrality score")
    communityId: Optional[int] = Field(default=-1, description="Louvain community cluster ID")
    isInferredHighRisk: bool = Field(default=False, description="Flagged true after rdfs:subClassOf reasoning")
    extra: dict[str, Any] = Field(default_factory=dict, description="Additional domain attributes (ledgerCode, voucherCode, accountId, etc.)")

class CytoscapeNode(BaseModel):
    data: CytoscapeNodeData
    classes: Optional[str] = Field(default="", description="Space-separated visual style classes, e.g., 'shell high-risk'")

class CytoscapeEdgeData(BaseModel):
    # Cytoscape 邊核心資料結構
    id: str = Field(..., description="Unique edge ID, e.g., 'OPEX-704_SAME_AS_ADV-912'")
    source: str = Field(..., description="Source node ID")
    target: str = Field(..., description="Target node ID")
    type: str = Field(..., description="Relationship type, e.g., PAID_TO, ROUTED_TO, SAME_AS")
    amount: Optional[float] = None
    inferred: bool = Field(default=False, description="True if dynamically created by OWL reasoning")

class CytoscapeEdge(BaseModel):
    data: CytoscapeEdgeData
    classes: Optional[str] = Field(default="", description="Visual classes, e.g., 'purple-bridge' for SAME_AS")
```

---

### 3.1 取得指定場景子圖：`GET /api/graph/scene/{scene_name}`

依使用者目前所在的 iStaging 360° VR 調查室或儀表板分頁（`command` 指揮中心、`offshore` 離岸金流室、`audit` 內稽鑑識室），載入對應之初始知識子圖。

- **Path Parameter**：`scene_name: Literal["command", "offshore", "audit"]`
- **Response Schema (`SceneGraphResponse`)**：

```python
class SceneMeta(BaseModel):
    sceneName: SceneType
    title: str
    description: str
    nodeCount: int
    edgeCount: int
    sameAsResolved: bool = Field(..., description="Whether owl:sameAs bridge is currently active in DB")
    subclassInferred: bool = Field(..., description="Whether HighRiskJurisdiction inference is active")

class SceneGraphResponse(BaseModel):
    nodes: list[CytoscapeNode]
    edges: list[CytoscapeEdge]
    sceneMeta: SceneMeta
```

---

### 3.2 觸發 `owl:sameAs` 實體解析合併：`POST /api/ontology/resolve-sameas`

當調查員於 VR 現場發現 `OPEX-704` 與 `ADV-912` 共享統一稅號 `CY-884120` 與傳票 `GL-9901` 時呼叫。後端執行形式化規則比對，動態建立紫色 `SAME_AS` 橋接邊並解鎖下游斷裂之空殼金流子圖。

- **Request Schema (`ResolveSameAsRequest`)**：

```python
class ResolveSameAsRequest(BaseModel):
    chainScope: Literal["CHAIN_A", "ALL"] = Field(
        default="CHAIN_A",
        description="Scope of entity resolution; CHAIN_A resolves OPEX-704 <-> ADV-912"
    )
    persist: bool = Field(default=True, description="Whether to persist SAME_AS edges into Neo4j")
```

- **Response Schema (`ResolveSameAsResponse`)**：

```python
class ResolveSameAsResponse(BaseModel):
    resolvedCount: int
    bridgeEdges: list[CytoscapeEdge] = Field(..., description="Newly created SAME_AS edges with class 'purple-bridge'")
    unlockedNodes: list[CytoscapeNode] = Field(..., description="Downstream ShellCompany, BeneficiaryTrust, and UBO nodes revealed")
    unlockedEdges: list[CytoscapeEdge] = Field(..., description="Downstream ROUTED_TO and BENEFICIAL_OWNER_OF edges revealed")
    reasoningSummary: str = Field(..., description="English explanation of the owl:sameAs unification rule")
```

---

### 3.3 觸發 `HighRiskJurisdiction` 子類別推論：`POST /api/ontology/infer-subclass`

沿 `(:Country)-[:INSTANCE_OF]->(:OntologyClass {name: "OffshoreSecrecyHaven"})-[:SUBCLASS_OF*1..]->(:OntologyClass {name: "HighRiskJurisdiction"})` 執行本體階層推論，標記所有註冊於 `VGB`、`CYP`、`LVA` 之空殼公司與收款信託路徑。

- **Request Schema (`InferSubclassRequest`)**：

```python
class InferSubclassRequest(BaseModel):
    targetClass: str = Field(
        default="HighRiskJurisdiction",
        description="Root ontology class to run downward subsumption inference from"
    )
```

- **Response Schema (`InferSubclassResponse`)**：

```python
class InferredRiskPath(BaseModel):
    shellCompanyId: str
    shellCompanyName: str
    countryCode: str
    inferredViaClass: str = Field(..., description="Intermediate class, e.g., OffshoreSecrecyHaven")
    trustId: Optional[str] = None
    routedAmount: float

class InferSubclassResponse(BaseModel):
    targetClass: str
    matchedJurisdictions: list[str] = Field(..., description="ISO codes inferred, e.g., ['VGB', 'CYP', 'LVA']")
    affectedNodeIds: list[str] = Field(..., description="IDs of ShellCompany and BeneficiaryTrust nodes flagged high-risk")
    affectedEdgeIds: list[str] = Field(..., description="IDs of edges along the high-risk laundering paths")
    riskPaths: list[InferredRiskPath]
    reasoningSummary: str
```

---

### 3.4 觸發自主代理全圖掃描：`POST /api/agent/autonomous-scan`

將調查員在 Chain A 驗證成功的「共享稅號雙重帳目 + 離岸保密天堂分流」本體模式轉化為自主掃描代理，對整個背景圖譜進行多波段（Wave-based）掃描，依序揭露 Chain A、Chain B、Chain C 及三位幕後主謀。

- **Request Schema (`AutonomousScanRequest`)**：

```python
class AutonomousScanRequest(BaseModel):
    includeChainA: bool = Field(default=True, description="Include Chain A as Wave 1 baseline verification")
```

- **Response Schema (`AutonomousScanResponse`)**：

```python
class ScanWave(BaseModel):
    waveIndex: int = Field(..., description="1-based wave sequence number (1=Chain A, 2=Chain B, 3=Chain C)")
    chainId: Literal["CHAIN_A", "CHAIN_B", "CHAIN_C"]
    sourceFundName: str
    matchedTaxId: str
    mergedVendorIds: list[str] = Field(..., description="Pair of VendorEntity IDs linked via SAME_AS")
    bridgeEdge: CytoscapeEdge
    discoveredNodes: list[CytoscapeNode]
    discoveredEdges: list[CytoscapeEdge]
    mastermindNodeId: str
    mastermindName: str
    launderedAmountUsd: float

class AutonomousScanResponse(BaseModel):
    totalChainsDetected: int = Field(..., description="Expected 3 (Chain A, B, C)")
    totalLaunderedUsd: float = Field(..., description="Expected 106900000.0 ($106.9M USD across all 3 chains)")
    mastermindNodeIds: list[str] = Field(
        ...,
        description="Final 3 UBO Person node IDs: ['PER_VOLKOVA', 'PER_VANCE', 'PER_LINDQVIST']"
    )
    waves: list[ScanWave]
    agentNarrative: str = Field(..., description="English executive summary generated by the Autonomous Graph Agent")
```

---

### 3.5 GraphRAG 調查對話端點：`POST /api/agent/chat`

接收使用者自然語言提問與當前場景，結合 `fatf_regulation_index` 向量檢索與 Neo4j 多跳子圖查詢產生具證據溯源之英文回答。當 `SAME_AS` 尚未觸發而導致金流追蹤斷裂時，明確回傳 `status = "PATH_TERMINATED"` 引導使用者進入 VR 蒐證或啟動本體解析；解析後則回傳 `"RESOLVED"`。

- **Request Schema (`AgentChatRequest`)**：

```python
class AgentChatRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Investigator question in English")
    scene: SceneType = Field(default="command", description="Current active investigation scene")
    mode: Literal["graphrag", "traditional_rag"] = Field(
        default="graphrag",
        description="Retrieval mode; defaults to GraphRAG, supports traditional_rag for A/B comparison"
    )
```

- **Response Schema (`AgentChatResponse`)**：

```python
class AgentChatResponse(BaseModel):
    answer: str = Field(..., description="Professional English investigative response synthesized by Gemini")
    citedNodeIds: list[str] = Field(
        default_factory=list,
        description="Graph node IDs cited as evidence (highlighted on Cytoscape canvas)"
    )
    citedRegulationIds: list[str] = Field(
        default_factory=list,
        description="RegulationChunk IDs retrieved from fatf_regulation_index"
    )
    status: Literal["PATH_TERMINATED", "RESOLVED"] = Field(
        ...,
        description="PATH_TERMINATED when ledger split blocks UBO tracing; RESOLVED when full path or answer is verified"
    )
    cypherExecuted: Optional[str] = Field(default=None, description="Diagnostic Cypher or traversal trace for UI inspection")
```

---

### 3.6 圖機器學習指標摘要：`GET /api/ml/metrics`

回傳由 NetworkX 預計算或即時聚合之全圖結構中心性排名與 Louvain 社群偵測統計摘要。

- **Response Schema (`GraphMLMetricsResponse`)**：

```python
class CentralityRankItem(BaseModel):
    rank: int
    nodeId: str
    name: str
    category: str
    betweennessScore: float
    communityId: int

class CommunitySummaryItem(BaseModel):
    communityId: int
    memberCount: int
    dominantCategory: str
    keyEntities: list[str] = Field(..., description="Top entity names in this community")
    suspicionLevel: Literal["CRITICAL", "HIGH", "LOW"]

class GraphMLMetricsResponse(BaseModel):
    topCentralityEntities: list[CentralityRankItem] = Field(
        ...,
        description="Top-10 entities ranked by normalized Betweenness Centrality"
    )
    communities: list[CommunitySummaryItem] = Field(
        ...,
        description="Summary of Louvain modularity communities"
    )
    modularityScore: Optional[float] = Field(default=None, description="Overall Louvain modularity Q score")
```
