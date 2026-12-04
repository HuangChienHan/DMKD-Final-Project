# FinCEN to OWL 2 DL Ontology Mapping Specification

> **自動探測產出時間**：2026-12-04 06:33 UTC  
> **來源資料庫**：Local Neo4j FinCEN Files Knowledge Graph  
> **目標形式化本體**：`ontology/blackbox_aml.ttl` (`http://argus.blackbox.org/ontology/aml#`)

本文件由 `scripts/eda_fincen.py` 直接連線本機 Neo4j 探測真實 FinCEN Schema 後自動生成，記錄原始 FinCEN 節點屬性與關係如何對應至 **PROJECT BLACKBOX (ARGUS Investigation OS)** 的 OWL 2 DL 領域本體與外部語意標準（Schema.org 與 FIBO）。

---

## 1. Probed FinCEN Graph Inventory

| Raw FinCEN Label | Node Count | Probed Property Keys |
| :--- | ---: | :--- |
| `:Filing` | 4,507 | `amount`, `begin`, `begin_date`, `begin_date_format`, `beneficiary_bank`, `beneficiary_bank_country`, `beneficiary_bank_id`, `beneficiary_iso`, `beneficiary_lat`, `beneficiary_lng`, `end`, `end_date`, `end_date_format`, `filer_org_name`, `filer_org_name_id`, `id`, `number`, `origin_lat`, `origin_lng`, `originator_bank`, `originator_bank_country`, `originator_bank_id`, `originator_iso`, `sar_id` |
| `:Entity` | 2,763 | `country`, `id`, `location`, `name` |
| `:Country` | 254 | `code`, `location`, `name`, `tld` |

---

## 2. Node Property to Ontology Mapping Table

| Raw FinCEN Field | Target Ontology Class / Property | External Standard Alignment | Transformation Logic |
| :--- | :--- | :--- | :--- |
| `:Filing.amount` | `:amountUSD (DatatypeProperty, xsd:decimal)` | `schema:MonetaryAmount / fibo-fnd:MonetaryAmount` | Cast numeric transaction amount to USD decimal; aggregate per fund flow edge (:PAID_TO / :ROUTED_TO). |
| `:Filing.begin` | `Edge Property: txDate (xsd:date)` | `schema:startDate / schema:endDate` | Normalize ISO-8601 date string for temporal laundering chain reconstruction. |
| `:Filing.begin_date` | `Edge Property: txDate (xsd:date)` | `schema:startDate / schema:endDate` | Normalize ISO-8601 date string for temporal laundering chain reconstruction. |
| `:Filing.begin_date_format` | `Edge Property: txDate (xsd:date)` | `schema:startDate / schema:endDate` | Normalize ISO-8601 date string for temporal laundering chain reconstruction. |
| `:Filing.beneficiary_bank` | `:FinancialEntity (Cross-reference attribute)` | `fibo-be:LegalEntity` | Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED). |
| `:Filing.beneficiary_bank_country` | `Edge Metadata: transactionCount (xsd:integer)` | `schema:QuantitativeValue` | Store aggregated transaction burst count to detect smurfing/structuring. |
| `:Filing.beneficiary_bank_id` | `:FinancialEntity (Cross-reference attribute)` | `fibo-be:LegalEntity` | Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED). |
| `:Filing.beneficiary_iso` | `:FinancialEntity (Cross-reference attribute)` | `fibo-be:LegalEntity` | Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED). |
| `:Filing.beneficiary_lat` | `:FinancialEntity (Cross-reference attribute)` | `fibo-be:LegalEntity` | Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED). |
| `:Filing.beneficiary_lng` | `:FinancialEntity (Cross-reference attribute)` | `fibo-be:LegalEntity` | Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED). |
| `:Filing.end` | `Edge Property: txDate (xsd:date)` | `schema:startDate / schema:endDate` | Normalize ISO-8601 date string for temporal laundering chain reconstruction. |
| `:Filing.end_date` | `Edge Property: txDate (xsd:date)` | `schema:startDate / schema:endDate` | Normalize ISO-8601 date string for temporal laundering chain reconstruction. |
| `:Filing.end_date_format` | `Edge Property: txDate (xsd:date)` | `schema:startDate / schema:endDate` | Normalize ISO-8601 date string for temporal laundering chain reconstruction. |
| `:Filing.filer_org_name` | `:FinancialEntity (Cross-reference attribute)` | `fibo-be:LegalEntity` | Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED). |
| `:Filing.filer_org_name_id` | `:FinancialEntity (Cross-reference attribute)` | `fibo-be:LegalEntity` | Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED). |
| `:Filing.id` | `Node Identifier (id)` | `schema:identifier` | Retain as background SAR filing reference identifier for provenance auditing. |
| `:Filing.number` | `Edge Metadata: transactionCount (xsd:integer)` | `schema:QuantitativeValue` | Store aggregated transaction burst count to detect smurfing/structuring. |
| `:Filing.origin_lat` | `Background Metadata (origin_lat)` | `schema:PropertyValue` | Preserved on :Filing node for exploratory forensics and baseline audit. |
| `:Filing.origin_lng` | `Background Metadata (origin_lng)` | `schema:PropertyValue` | Preserved on :Filing node for exploratory forensics and baseline audit. |
| `:Filing.originator_bank` | `:FinancialEntity (Cross-reference attribute)` | `fibo-be:LegalEntity` | Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED). |
| `:Filing.originator_bank_country` | `Edge Metadata: transactionCount (xsd:integer)` | `schema:QuantitativeValue` | Store aggregated transaction burst count to detect smurfing/structuring. |
| `:Filing.originator_bank_id` | `:FinancialEntity (Cross-reference attribute)` | `fibo-be:LegalEntity` | Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED). |
| `:Filing.originator_iso` | `:FinancialEntity (Cross-reference attribute)` | `fibo-be:LegalEntity` | Denormalized party string; normalized via Entity relationship traversal (:ORIGINATES / :BENEFITS / :FILED). |
| `:Filing.sar_id` | `Node Identifier (id)` | `schema:identifier` | Retain as background SAR filing reference identifier for provenance auditing. |
| `:Entity.country` | `:registeredIn -> :Jurisdiction` | `schema:Country` | Resolve ISO country reference to :Country node linked via :REGISTERED_IN / :COUNTRY. |
| `:Entity.id` | `:FinancialEntity (id)` | `schema:identifier / fibo-be:LegalEntity` | Map to canonical node ID; augmented with case entities (VendorEntity, ShellCompany, BeneficiaryTrust). |
| `:Entity.location` | `Entity Metadata (location)` | `schema:PostalAddress` | Retain geographical hint for offshore hub clustering. |
| `:Entity.name` | `:FinancialEntity (rdfs:label / name)` | `schema:Organization (schema:name) / fibo-be:LegalEntity` | Standardize English display name for Cytoscape visualization and GraphRAG citation. |
| `:Country.code` | `:Jurisdiction (code / ISO 3166-1 alpha-3)` | `schema:Country (schema:identifier)` | Canonical ISO-3 key; VGB, CYP, LVA classified via :INSTANCE_OF -> :OffshoreSecrecyHaven. |
| `:Country.location` | `:Jurisdiction Metadata (location)` | `schema:Country` | Retained as jurisdiction attribute for regulatory risk scoring. |
| `:Country.name` | `:Jurisdiction (rdfs:label / name)` | `schema:Country (schema:name)` | English sovereign jurisdiction label used in risk subsumption reports. |
| `:Country.tld` | `:Jurisdiction Metadata (tld)` | `schema:Country` | Retained as jurisdiction attribute for regulatory risk scoring. |

---

## 3. Relationship Type to Ontology Object Property Mapping

| Raw FinCEN Relationship Pattern | Edge Count | Target Ontology Object Property | External Standard Alignment | Transformation Logic |
| :--- | ---: | :--- | :--- | :--- |
| `(:Filing)-[:CONCERNS]->(:Entity)` | 24,491 | `Provenance Relation (SAR Reporting)` | `schema:Report / fibo-be:LegalEntity` | Records reporting institution oversight (Filing -> Entity); preserved for network degree & centrality context. |
| `(:Entity)-[:FILED]->(:Filing)` | 4,507 | `Provenance Relation (SAR Reporting)` | `schema:Report / fibo-be:LegalEntity` | Records reporting institution oversight (Entity -> Filing); preserved for network degree & centrality context. |
| `(:Filing)-[:BENEFITS]->(:Entity)` | 4,507 | `:routedTo (ObjectProperty)` | `fibo-fnd:hasRecipient / schema:recipient` | Links reported SAR disbursement (Filing -> Entity) to downstream receiving entity. |
| `(:Filing)-[:ORIGINATOR]->(:Entity)` | 4,507 | `:paidTo / :routedTo (ObjectProperty)` | `fibo-fnd:hasSender / schema:sender` | Maps background SAR flow (Filing -> Entity) into directed AML fund-flow topology. |
| `(:Entity)-[:COUNTRY]->(:Country)` | 2,823 | `:registeredIn (ObjectProperty)` | `schema:addressCountry / fibo-be:isDomiciledIn` | Aligns entity jurisdiction (Entity -> Country) with :Jurisdiction hierarchy for HighRiskShellEntity inference. |

---

## 4. Semantic Enrichment Extensions (PROJECT BLACKBOX Ontology Additions)

為補足原始 FinCEN 資料集在跨帳目實體解析、離岸風險階層推論與實質受益人追蹤上的語意缺口，本系統於 `ontology/blackbox_aml.ttl` 新增以下形式化本體元件：

| Ontology Component | OWL 2 Construct | External Standard Alignment | Investigative Purpose |
| :--- | :--- | :--- | :--- |
| `:VendorEntity` | `owl:hasKey ( :hasTaxId )` | `schema:Organization`, `fibo-be:LegalEntity` | Automatically infers `owl:sameAs` across split-ledger vendor accounts sharing an identical tax ID (e.g., `OPEX-704` & `ADV-912`). |
| `:OffshoreSecrecyHaven` | `rdfs:subClassOf :HighRiskJurisdiction` | `schema:Country` | Enables transitive risk subsumption for `VGB`, `CYP`, and `LVA` without hardcoding risk flags on each country string. |
| `:HighRiskShellEntity` | `owl:equivalentClass` (Defined Class) | `fibo-be:LegalEntity` | Classifies any `:ShellCompany` with `:registeredIn some :HighRiskJurisdiction` via HermiT reasoning. |
| `:InternalAccount` | `owl:disjointWith :FinancialEntity` | `schema:Person` | Enforces strict separation between insider audit accounts (`ADM_VCHEN`) and external financial entities. |
| `:beneficialOwnerOf` / `:hasBeneficialOwner` | `owl:inverseOf` | `schema:Person` <-> `fibo-be:LegalEntity` | Supports bidirectional UBO traversal between `:BeneficiaryTrust` and natural person masterminds. |

---

## 5. Known Dataset Limitations（資料集已知限制）

1. **申報樣本偏差（Reporting & Selection Bias）**：FinCEN Files 資料集係源自外洩之可疑活動報告（Suspicious Activity Reports, SARs），僅涵蓋部分美元代理清算行於特定年份之申報紀錄，無法代表全球跨境金融交易母體，且部分國家（如美國、英國、塞浦路斯、英屬維京群島、拉脫維亞）因美元清算節點特性而呈現顯著高頻率。
2. **缺失實質受益人欄位（Missing Ultimate Beneficial Ownership, UBO）**：原始 FinCEN 資料僅包含金融機構與法人實體（`Entity`）層級的申報紀錄，缺乏幕後自然人實質受益人（`Person`）與受益信託（`BeneficiaryTrust`）歸屬資訊；本系統遂透過本體擴充與案件圖譜注入來完整演練 UBO 穿透分析。
3. **缺乏統一稅籍與實體消歧鍵值（Absence of Canonical Tax IDs）**：原始 `Entity` 節點並未提供標準化稅籍編號（`taxId`）或 LEI（Legal Entity Identifier），導致同名異字或分拆帳目難以自動合併；本專案透過 `owl:hasKey (:hasTaxId)` 展示形式化實體解析機制。
4. **扁平化國家代碼與缺乏風險階層（Flat Jurisdiction Representation）**：原始 `Country` 節點僅記錄扁平代碼與名稱，未內建 FATF 高風險管轄區或離岸保密天堂之本體分類階層，因此需額外建立 `OntologyClass` 與 `SUBCLASS_OF` 關係進行語意推論。
5. **SAR 並非定罪證據（Non-Adjudicative Nature of SARs）**：依據 FinCEN 與 ICIJ 聲明，出現在 SAR 申報中的金融機構或實體僅反映銀行合規部門之疑慮，本身不構成違法定罪證明；因此本系統將原始 FinCEN 作為真實背景噪音，並以獨立標記 `caseTag: "PROJECT_BLACKBOX"` 區隔教學調查案件。
