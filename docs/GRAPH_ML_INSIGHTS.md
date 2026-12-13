# Graph Machine Learning Forensic Insights Report (圖機器學習鑑識洞見報告)

> **Generated At（自動產出時間）**: 2026-12-04 06:55 UTC  
> **Pipeline Script（執行腳本）**: `scripts/run_graph_ml.py`  
> **Algorithms（核心演算法）**: Directed Betweenness Centrality (`NetworkX`) & Louvain Modularity Optimization (`python-louvain`)  

---

## 1. Executive Summary & Network Topology（全圖拓樸與總覽摘要）

| Metric（指標） | Value（數值） | Forensic Interpretation（鑑識意涵） |
| :--- | ---: | :--- |
| **Total Graph Nodes（全圖節點數）** | `2,299` | FinCEN transaction entities + `PROJECT_BLACKBOX` case entities + shared offshore countries |
| **Directed Weighted Edges（有向加權邊數）** | `2,874` | Aggregated USD fund flows (`ORIGINATOR->BENEFITS`, `PAID_TO`, `ROUTED_TO`, `BENEFICIAL_OWNER_OF`, `EXEMPTED_RULE`, `SHARED_COUNTRY`) |
| **Undirected Projection Edges（無向投影邊數）** | `2,874` | Undirected topological backbone used for Louvain community partitioning |
| **Louvain Communities Detected（偵測社群總數）** | `247` | Distinct structural clusters of correspondent banks, shell networks, and regional corridors |
| **Louvain Modularity Score (Q)（模組度分數）** | `0.9075` | Strong modular community structure (`Q > 0.4` indicates well-separated regional/institutional clusters) |

---

## 2. Top 10 Structural Transit Hubs by Betweenness Centrality（前 10 大高中介中心性轉運樞紐）

![Top 10 Betweenness Centrality](figures/ml_top_betweenness.png)

| Rank | Entity Name | Category | Country | Betweenness Score | Total SAR Txns | Community ID |
| ---: | :--- | :--- | :--- | ---: | ---: | ---: |
| 1 | **HSBC** | `Entity` | `HKG` | `0.000050` | `67` | `C-4` |
| 2 | **JSC Norvik Banka** | `Entity` | `LVA` | `0.000008` | `120` | `C-22` |
| 3 | **AS Expobank** | `Entity` | `LVA` | `0.000005` | `72` | `C-19` |
| 4 | **LTB Bank** | `Entity` | `LVA` | `0.000003` | `63` | `C-98` |
| 5 | **The National Bank of Ras(Ras Al-Khaimah, Uae)** | `Entity` | `ARE` | `0.000003` | `10` | `C-45` |
| 6 | **Marfin Popular Bank Public Co Ltd** | `Entity` | `CYP` | `0.000002` | `47` | `C-21` |
| 7 | **AS Meridian Trade Bank** | `Entity` | `LVA` | `0.000002` | `14` | `C-19` |
| 8 | **Aizkraukles Banka** | `Entity` | `LVA` | `0.000002` | `2` | `C-4` |
| 9 | **Fbme Bank Ltd** | `Entity` | `CYP` | `0.000002` | `11` | `C-16` |
| 10 | **Marfin Popular Bank Public Co. Ltd** | `Entity` | `CYP` | `0.000002` | `37` | `C-4` |

---

## 3. Top 10 Louvain Communities Distribution（前 10 大 Louvain 社群規模分佈）

![Louvain Community Distribution](figures/ml_community_distribution.png)

| Rank | Community ID | Member Count | Network Share | Representative Hub Entities（代表性核心實體） |
| ---: | :--- | ---: | ---: | :--- |
| 1 | `C-4` | `136` | `5.92%` | HSBC, Aizkraukles Banka, Marfin Popular Bank Public Co. Ltd |
| 2 | `C-11` | `130` | `5.65%` | Rigensis Bank AS, ABN Amro Bank N.V., Usb Bank P.L.C. |
| 3 | `C-19` | `118` | `5.13%` | AS Expobank, AS Meridian Trade Bank, Aizraulkles Banka |
| 4 | `C-22` | `110` | `4.78%` | JSC Norvik Banka, Norvik Banka, JSC, Baltikums Bank |
| 5 | `C-17` | `89` | `3.87%` | Regionala Investiciju Banka, Cyprus Popular Bank Public Co Ltd, Meridian Trade Bank |
| 6 | `C-0` | `86` | `3.74%` | UniCredit Bank, Standard Chartered Bank Hk Ltd, DBS Bank |
| 7 | `C-31` | `76` | `3.31%` | Commonwealth Bank of Australia, Barclays Bank Plc Ho UK,  Natwest Offshore |
| 8 | `C-15` | `73` | `3.18%` | Rietumu Banka JSC, Hellenic Bank Ltd, RCB Bank Ltd |
| 9 | `C-6` | `70` | `3.04%` | AO Rietumu Banka, Jcl Media, DBS Bank Ltd |
| 10 | `C-21` | `69` | `3.00%` | Marfin Popular Bank Public Co Ltd, Credit Suisse, Piraeus Bank Cyprus Ltd |

---

## 4. PROJECT BLACKBOX Case Subgraph Structural Risk Overlay（案件子圖結構性風險評分回寫結果）

> **Formula & Methodology Note (`mlRiskScore` = Unsupervised Graph Structural Risk Index)**:
> - The API/schema field retains the legacy name `mlRiskScore` for backward compatibility, but it is an **unsupervised graph-based structural centrality index**, **NOT** a supervised machine learning probability of money laundering (no labeled training set or calibrated classifier is used).
> - **Case Subgraph Formula**: On the undirected `PROJECT_BLACKBOX` subgraph, raw structural centrality is computed as `raw(v) = 0.70 * Betweenness(v) + 0.30 * Degree(v)` (weights chosen to emphasize chokepoint bridging while retaining degree differentiation for leaf/hub endpoints), then Min-Max scaled to `[0.15, 1.00]` for Cytoscape.js node-size visualization.
> - **Edge Semantics**: Both global Betweenness Centrality and Louvain community detection run on the **unweighted heterogeneous investigative topology** (`ORIGINATOR->BENEFITS`, `PAID_TO`, `ROUTED_TO`, `BENEFICIAL_OWNER_OF`, `EXEMPTED_RULE`, `SHARED_COUNTRY`). Non-monetary ownership/compliance edges (`BENEFICIAL_OWNER_OF`, `EXEMPTED_RULE`) carry `amount = 0.0` and are never imputed with synthetic monetary volumes.

以下指標已同步透過 `UNWIND` 精準寫回 Neo4j 案件節點（並將 `modularityQ` 持久化至 `:GraphMLMetadata {id: 'LATEST'}`），供前端 Cytoscape.js **Structural Risk Overlay** 動態縮放節點尺寸與標示社群群聚：

| Node ID | Entity Name | Category | Subgraph `mlRiskScore` | Global `betweennessScore` | Louvain `communityId` |
| :--- | :--- | :--- | ---: | ---: | ---: |
| `ADV-912` | Apex Eurasia Advisory (ADV-912) | `VendorEntity` | `1.0000` | `0.00000133` | `C-7` |
| `TRUST_VOLKOVA` | Volkova Private Trust | `BeneficiaryTrust` | `0.7521` | `0.00000000` | `C-7` |
| `ADM_VCHEN` | Victor Chen | `InternalAccount` | `0.6348` | `0.00000000` | `C-7` |
| `OPEX-704` | Apex Cloud Infra (OPEX-704) | `VendorEntity` | `0.4798` | `0.00000000` | `C-7` |
| `SHELL_AEGIS` | Aegis Holdings Ltd. | `ShellCompany` | `0.3455` | `0.00000051` | `C-7` |
| `SHELL_BALTIC_STAR` | Baltic Star Capital | `ShellCompany` | `0.3455` | `0.00000051` | `C-7` |
| `SHELL_VALKYRIE` | Valkyrie Advisory Group | `ShellCompany` | `0.3455` | `0.00000051` | `C-7` |
| `SHELL_BALTIC_CREST` | Baltic Crest Holdings | `ShellCompany` | `0.2939` | `0.00000038` | `C-95` |
| `SHELL_VALKYRIE_NORDICS` | Valkyrie Nordics Ltd. | `ShellCompany` | `0.2939` | `0.00000038` | `C-13` |
| `CON-667` | Helios Structural Consult (CON-667) | `VendorEntity` | `0.1500` | `0.00000000` | `C-95` |
| `FIN_HELIOS` | Helios Infrastructure Fund | `FinancialEntity` | `0.1500` | `0.00000000` | `C-146` |
| `FIN_MERIDIAN` | Meridian Clearing Hub | `FinancialEntity` | `0.1500` | `0.00000000` | `C-7` |
| `FIN_NORDIC` | Nordic Sovereign Capital | `FinancialEntity` | `0.1500` | `0.00000000` | `C-39` |
| `IT-409` | Nordic Core Systems (IT-409) | `VendorEntity` | `0.1500` | `0.00000000` | `C-39` |
| `LOG-202` | Baltic Freight Solutions (LOG-202) | `VendorEntity` | `0.1500` | `0.00000000` | `C-146` |
| `MKT-815` | Nordic Brand Partners (MKT-815) | `VendorEntity` | `0.1500` | `0.00000000` | `C-13` |
| `PER_LINDQVIST` | Soren Lindqvist | `Person` | `0.1500` | `0.00000000` | `C-95` |
| `PER_VANCE` | Marcus Vance | `Person` | `0.1500` | `0.00000000` | `C-13` |
| `PER_VOLKOVA` | Elena Volkova | `Person` | `0.1500` | `0.00000000` | `C-7` |

---

## 5. Conceptual Financial Audit Insights（概念層次之金融稽核洞見）

### 5.1 Why Betweenness Centrality Exposes Hidden Laundering Chokepoints（為何中介中心性能揪出原始表格看不見的洗錢咽喉）
- **English**: Traditional tabular SQL queries rank entities purely by total transaction volume or raw filing count, which often spotlights high-volume retail clearing banks while missing low-volume, strategically positioned transit intermediaries. **Betweenness Centrality** measures the fraction of shortest directed fund-flow paths passing through an entity. A bank or shell entity with moderate raw transaction volume but high betweenness acts as a **structural bridge (chokepoint)** linking otherwise disconnected regional corridors (e.g., Baltic / Eastern European originating institutions bridging into USD clearing hubs and offshore secrecy havens). Disrupting or auditing these top betweenness chokepoints yields disproportionate investigative leverage compared to auditing high-degree leaf accounts.
- **繁體中文**：傳統關聯式資料庫表格僅能依「交易總金額」或「申報筆數」排序，容易只聚焦在大型零售清算行，卻遺漏交易量中等但佔據關鍵跨區橋接位置的轉運實體。**中介中心性（Betweenness Centrality）**量化一個節點出現在全圖所有最短金流路徑上的比例；具備高中介中心性的銀行或空殼實體正是跨國洗錢網路的**結構性咽喉（Structural Chokepoint）**——它們串聯了原本互不相連的離岸管轄區與美元清算走廊。稽核單位優先凍結或深查這些咽喉節點，往往能以最小成本截斷整條跨國洗錢鏈。

### 5.2 Structural Cohesion via Louvain Modularity（Louvain 模組化社群偵測的集團辨識價值）
- **English**: Achieving a modularity score of **Q = 0.9075** across **247** detected communities confirms that cross-border SAR transactions are not uniformly random; instead, they self-organize into tightly knit institutional and jurisdictional syndicates. By projecting `PROJECT_BLACKBOX` offshore shell companies (`VGB`, `CYP`, `LVA`) onto the shared-jurisdiction FinCEN backbone, investigators can immediately observe how illicit case vehicles co-cluster with real-world offshore clearing communities.
- **繁體中文**：全圖於 **247** 個社群上取得 **Modularity Q = 0.9075**，顯示跨境可疑資金並非隨機流動，而是高度自組織為緊密的代理行與離岸司法管轄區群聚。透過將 `PROJECT_BLACKBOX` 的離岸空殼公司（`VGB`、`CYP`、`LVA`）與真實 FinCEN 共享管轄區網路投影整合，調查員可直覺辨識案件空殼實體落入哪一個現實離岸洗錢群聚，輔助自主探勘代理（Autonomous Graph Agent）鎖定同構犯罪網絡。

---

## 6. Algorithmic Limitations & Future Improvements（演算法限制與未來改進方向）

1. **Unweighted Topological Shortest Paths vs. Monetary Flow Weighting（拓樸最短路徑未考量金額權重）**  
   - *Limitation*: Standard `nx.betweenness_centrality` treats every hop equally regardless of whether an edge carries `$10K` or `$48.5M`, and ignores multi-edge velocity bursts (smurfing).  
   - *Future Direction*: Introduce inverse-amount weighted shortest paths (`distance = 1 / log(1 + amount)`) and flow-based centrality metrics (e.g., Current-Flow Betweenness or PageRank with monetary teleportation).
2. **Static Snapshot vs. Temporal Causality（靜態快照忽略時間因果順序）**  
   - *Limitation*: Aggregating all SAR filings into a static graph can create illusory paths `A -> B -> C` where `B -> C` occurred chronologically before `A -> B`.  
   - *Future Direction*: Adopt **Temporal Graph Analytics** (`txDate`-constrained time-respecting paths) to enforce strict chronological money-laundering causality.
3. **Louvain Resolution Limit & Stochasticity（Louvain 解析度極限與隨機性）**  
   - *Limitation*: Louvain modularity optimization suffers from the resolution limit (potentially merging small, tightly knit shell rings into larger regional clusters) and can yield disconnected communities in rare edge cases.  
   - *Future Direction*: Upgrade to the **Leiden Algorithm** with multi-resolution parameter sweeps and stability consensus clustering.
4. **Inductive Representation Learning（從純拓樸指標邁向圖神經網路 GNN）**  
   - *Limitation*: Hand-crafted structural features (`betweennessScore`, `communityId`) do not jointly encode node attributes such as `taxId` anomalies, `OffshoreSecrecyHaven` ontology classes, or insider override timestamps (`EXEMPTED_RULE`).  
   - *Future Direction*: Train a heterogeneous **GraphSAGE / Relational GCN (R-GCN)** model combining structural topology, OWL 2 ontology embeddings, and tabular SAR features for inductive AML risk scoring on unseen entities.
5. **SAR Selection Bias（FinCEN 資料集申報偏差）**  
   - *Limitation*: As documented in `docs/ONTOLOGY_MAPPING.md`, FinCEN Files reflect only leaked US-correspondent SARs rather than the complete global SWIFT ledger, elevating US/UK/Baltic correspondent hubs in centrality rankings.  
   - *Future Direction*: Normalize centrality scores against baseline correspondent banking volume (null-model degree-preserving rewiring) to isolate abnormal transit hubs from legitimate tier-1 clearing banks.
