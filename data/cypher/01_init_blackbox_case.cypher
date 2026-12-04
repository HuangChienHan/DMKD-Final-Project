// ==============================================================================
// PROJECT BLACKBOX (ARGUS Investigation OS) — 案件與本體階層初始化腳本
// 檔案：data/cypher/01_init_blackbox_case.cypher
// 規範依據：docs/DATA_CONTRACT.md (v1.0.0)
// 實測 FinCEN Country 主鍵屬性：code (ISO 3166-1 alpha-3, e.g., "VGB", "CYP", "LVA")
//
// 設計原則：
// 1. 全程採用 MERGE 語法，確保重複執行具備冪等性（Idempotent），絕不產生重複節點。
// 2. 所有本案注入之節點皆加上 caseTag: "PROJECT_BLACKBOX"，與背景 FinCEN 清晰區隔。
// 3. 初始狀態嚴格「不建立」SAME_AS 邊，保留第一幕開場斷鏈（OPEX-704 下游為 0 筆）效果。
// ==============================================================================

// ------------------------------------------------------------------------------
// 1. 建立唯一性約束（確保核心標籤之 id 唯一與查詢效能）
// ------------------------------------------------------------------------------
CREATE CONSTRAINT financial_entity_id IF NOT EXISTS FOR (n:FinancialEntity) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT vendor_entity_id IF NOT EXISTS FOR (n:VendorEntity) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT shell_company_id IF NOT EXISTS FOR (n:ShellCompany) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT beneficiary_trust_id IF NOT EXISTS FOR (n:BeneficiaryTrust) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT internal_account_id IF NOT EXISTS FOR (n:InternalAccount) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT person_id IF NOT EXISTS FOR (n:Person) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT ontology_class_id IF NOT EXISTS FOR (n:OntologyClass) REQUIRE n.id IS UNIQUE;

// ------------------------------------------------------------------------------
// 2. 顯式司法管轄區本體類別階層（OntologyClass & SUBCLASS_OF / INSTANCE_OF）
// ------------------------------------------------------------------------------
MERGE (clsHighRisk:OntologyClass {id: "CLS_HIGH_RISK_JURISDICTION"})
SET clsHighRisk.name = "HighRiskJurisdiction",
    clsHighRisk.description = "Jurisdiction flagged for strategic AML/CFT deficiencies or heightened money laundering risk",
    clsHighRisk.caseTag = "PROJECT_BLACKBOX";

MERGE (clsOffshore:OntologyClass {id: "CLS_OFFSHORE_HAVEN"})
SET clsOffshore.name = "OffshoreSecrecyHaven",
    clsOffshore.description = "Offshore financial center characterized by corporate opacity and beneficial ownership secrecy",
    clsOffshore.caseTag = "PROJECT_BLACKBOX";

MATCH (clsOffshore:OntologyClass {id: "CLS_OFFSHORE_HAVEN"})
MATCH (clsHighRisk:OntologyClass {id: "CLS_HIGH_RISK_JURISDICTION"})
MERGE (clsOffshore)-[:SUBCLASS_OF]->(clsHighRisk);

// 對應至 FinCEN 既有 :Country 節點（實測主鍵為 code），若資料庫缺失則自動補建
MERGE (cVgb:Country {code: "VGB"})
ON CREATE SET cVgb.name = "British Virgin Islands";
MERGE (cCyp:Country {code: "CYP"})
ON CREATE SET cCyp.name = "Cyprus";
MERGE (cLva:Country {code: "LVA"})
ON CREATE SET cLva.name = "Latvia";

MATCH (clsOffshore:OntologyClass {id: "CLS_OFFSHORE_HAVEN"})
MATCH (cVgb:Country {code: "VGB"})
MATCH (cCyp:Country {code: "CYP"})
MATCH (cLva:Country {code: "LVA"})
MERGE (cVgb)-[:INSTANCE_OF]->(clsOffshore)
MERGE (cCyp)-[:INSTANCE_OF]->(clsOffshore)
MERGE (cLva)-[:INSTANCE_OF]->(clsOffshore);

// ------------------------------------------------------------------------------
// 3. Chain A — 主線調查案（總洗錢規模：$48,500,000 USD）
// ------------------------------------------------------------------------------
MERGE (finMeridian:FinancialEntity {id: "FIN_MERIDIAN"})
SET finMeridian.name = "Meridian Clearing Hub",
    finMeridian.totalOutflow = 48500000.0,
    finMeridian.currency = "USD",
    finMeridian.chainId = "CHAIN_A",
    finMeridian.sceneTags = ["command", "offshore"],
    finMeridian.caseTag = "PROJECT_BLACKBOX";

MERGE (opex704:VendorEntity {id: "OPEX-704"})
SET opex704.name = "Apex Cloud Infra (OPEX-704)",
    opex704.taxId = "CY-884120",
    opex704.ledgerCode = "GL-9901",
    opex704.chainId = "CHAIN_A",
    opex704.sceneTags = ["command", "audit"],
    opex704.caseTag = "PROJECT_BLACKBOX";

MERGE (adv912:VendorEntity {id: "ADV-912"})
SET adv912.name = "Apex Eurasia Advisory (ADV-912)",
    adv912.taxId = "CY-884120",
    adv912.voucherCode = "VOUCHER-GL-9901",
    adv912.chainId = "CHAIN_A",
    adv912.sceneTags = ["offshore", "audit"],
    adv912.caseTag = "PROJECT_BLACKBOX";

MERGE (shellAegis:ShellCompany {id: "SHELL_AEGIS"})
SET shellAegis.name = "Aegis Holdings Ltd.",
    shellAegis.jurisdictionCode = "VGB",
    shellAegis.routedAmount = 18500000.0,
    shellAegis.chainId = "CHAIN_A",
    shellAegis.sceneTags = ["offshore"],
    shellAegis.caseTag = "PROJECT_BLACKBOX";

MERGE (shellValkyrie:ShellCompany {id: "SHELL_VALKYRIE"})
SET shellValkyrie.name = "Valkyrie Advisory Group",
    shellValkyrie.jurisdictionCode = "CYP",
    shellValkyrie.routedAmount = 16000000.0,
    shellValkyrie.chainId = "CHAIN_A",
    shellValkyrie.sceneTags = ["offshore"],
    shellValkyrie.caseTag = "PROJECT_BLACKBOX";

MERGE (shellBalticStar:ShellCompany {id: "SHELL_BALTIC_STAR"})
SET shellBalticStar.name = "Baltic Star Capital",
    shellBalticStar.jurisdictionCode = "LVA",
    shellBalticStar.routedAmount = 14000000.0,
    shellBalticStar.chainId = "CHAIN_A",
    shellBalticStar.sceneTags = ["offshore"],
    shellBalticStar.caseTag = "PROJECT_BLACKBOX";

MERGE (trustVolkova:BeneficiaryTrust {id: "TRUST_VOLKOVA"})
SET trustVolkova.name = "Volkova Private Trust",
    trustVolkova.totalAssets = 48500000.0,
    trustVolkova.chainId = "CHAIN_A",
    trustVolkova.sceneTags = ["offshore"],
    trustVolkova.caseTag = "PROJECT_BLACKBOX";

MERGE (perVolkova:Person {id: "PER_VOLKOVA"})
SET perVolkova.name = "Elena Volkova",
    perVolkova.role = "Ultimate Beneficial Owner",
    perVolkova.chainId = "CHAIN_A",
    perVolkova.sceneTags = ["offshore"],
    perVolkova.caseTag = "PROJECT_BLACKBOX";

MERGE (admVchen:InternalAccount {id: "ADM_VCHEN"})
SET admVchen.name = "Victor Chen",
    admVchen.accountId = "ADM_VCHEN",
    admVchen.department = "Compliance Audit",
    admVchen.exemptionRule = "RULE-AML-404",
    admVchen.chainId = "CHAIN_A",
    admVchen.sceneTags = ["audit"],
    admVchen.caseTag = "PROJECT_BLACKBOX";

// Chain A 金流與共犯關係（注意：OPEX-704 與 ADV-912 之間不建立 SAME_AS，保留開場斷鏈）
MATCH (finMeridian:FinancialEntity {id: "FIN_MERIDIAN"})
MATCH (opex704:VendorEntity {id: "OPEX-704"})
MATCH (adv912:VendorEntity {id: "ADV-912"})
MATCH (shellAegis:ShellCompany {id: "SHELL_AEGIS"})
MATCH (shellValkyrie:ShellCompany {id: "SHELL_VALKYRIE"})
MATCH (shellBalticStar:ShellCompany {id: "SHELL_BALTIC_STAR"})
MATCH (trustVolkova:BeneficiaryTrust {id: "TRUST_VOLKOVA"})
MATCH (perVolkova:Person {id: "PER_VOLKOVA"})
MATCH (admVchen:InternalAccount {id: "ADM_VCHEN"})
MATCH (cVgb:Country {code: "VGB"})
MATCH (cCyp:Country {code: "CYP"})
MATCH (cLva:Country {code: "LVA"})
MERGE (finMeridian)-[rPayA:PAID_TO]->(opex704)
SET rPayA.amount = 48500000.0, rPayA.currency = "USD", rPayA.txDate = "2024-09-14"
MERGE (adv912)-[rRouteA1:ROUTED_TO]->(shellAegis)
SET rRouteA1.amount = 18500000.0, rRouteA1.currency = "USD", rRouteA1.layer = 1
MERGE (adv912)-[rRouteA2:ROUTED_TO]->(shellValkyrie)
SET rRouteA2.amount = 16000000.0, rRouteA2.currency = "USD", rRouteA2.layer = 1
MERGE (adv912)-[rRouteA3:ROUTED_TO]->(shellBalticStar)
SET rRouteA3.amount = 14000000.0, rRouteA3.currency = "USD", rRouteA3.layer = 1
MERGE (shellAegis)-[:REGISTERED_IN]->(cVgb)
MERGE (shellValkyrie)-[:REGISTERED_IN]->(cCyp)
MERGE (shellBalticStar)-[:REGISTERED_IN]->(cLva)
MERGE (shellAegis)-[rAggA1:ROUTED_TO]->(trustVolkova)
SET rAggA1.amount = 18500000.0, rAggA1.currency = "USD", rAggA1.layer = 2
MERGE (shellValkyrie)-[rAggA2:ROUTED_TO]->(trustVolkova)
SET rAggA2.amount = 16000000.0, rAggA2.currency = "USD", rAggA2.layer = 2
MERGE (shellBalticStar)-[rAggA3:ROUTED_TO]->(trustVolkova)
SET rAggA3.amount = 14000000.0, rAggA3.currency = "USD", rAggA3.layer = 2
MERGE (perVolkova)-[:BENEFICIAL_OWNER_OF]->(trustVolkova)
MERGE (admVchen)-[rEx1:EXEMPTED_RULE]->(opex704)
SET rEx1.ruleCode = "RULE-AML-404", rEx1.timestamp = "2024-09-13T22:14:00Z"
MERGE (admVchen)-[rEx2:EXEMPTED_RULE]->(adv912)
SET rEx2.ruleCode = "RULE-AML-404", rEx2.timestamp = "2024-09-13T22:16:30Z";

// ------------------------------------------------------------------------------
// 4. Chain B — 自主探勘案 1（總洗錢規模：$31,000,000 USD）
// ------------------------------------------------------------------------------
MERGE (finNordic:FinancialEntity {id: "FIN_NORDIC"})
SET finNordic.name = "Nordic Sovereign Capital",
    finNordic.totalOutflow = 31000000.0,
    finNordic.currency = "USD",
    finNordic.chainId = "CHAIN_B",
    finNordic.sceneTags = ["command", "offshore"],
    finNordic.caseTag = "PROJECT_BLACKBOX";

MERGE (it409:VendorEntity {id: "IT-409"})
SET it409.name = "Nordic Core Systems (IT-409)",
    it409.taxId = "VG-551092",
    it409.chainId = "CHAIN_B",
    it409.sceneTags = ["command"],
    it409.caseTag = "PROJECT_BLACKBOX";

MERGE (mkt815:VendorEntity {id: "MKT-815"})
SET mkt815.name = "Nordic Brand Partners (MKT-815)",
    mkt815.taxId = "VG-551092",
    mkt815.chainId = "CHAIN_B",
    mkt815.sceneTags = ["offshore"],
    mkt815.caseTag = "PROJECT_BLACKBOX";

MERGE (shellValkyrieNordics:ShellCompany {id: "SHELL_VALKYRIE_NORDICS"})
SET shellValkyrieNordics.name = "Valkyrie Nordics Ltd.",
    shellValkyrieNordics.jurisdictionCode = "VGB",
    shellValkyrieNordics.routedAmount = 31000000.0,
    shellValkyrieNordics.chainId = "CHAIN_B",
    shellValkyrieNordics.sceneTags = ["offshore"],
    shellValkyrieNordics.caseTag = "PROJECT_BLACKBOX";

MERGE (perVance:Person {id: "PER_VANCE"})
SET perVance.name = "Marcus Vance",
    perVance.role = "Ultimate Beneficial Owner",
    perVance.chainId = "CHAIN_B",
    perVance.sceneTags = ["offshore"],
    perVance.caseTag = "PROJECT_BLACKBOX";

// Chain B 金流拓樸（同構雙重帳目斷鏈，待自主代理掃描觸發 SAME_AS）
MATCH (finNordic:FinancialEntity {id: "FIN_NORDIC"})
MATCH (it409:VendorEntity {id: "IT-409"})
MATCH (mkt815:VendorEntity {id: "MKT-815"})
MATCH (shellValkyrieNordics:ShellCompany {id: "SHELL_VALKYRIE_NORDICS"})
MATCH (perVance:Person {id: "PER_VANCE"})
MATCH (cVgb:Country {code: "VGB"})
MERGE (finNordic)-[rPayB:PAID_TO]->(it409)
SET rPayB.amount = 31000000.0, rPayB.currency = "USD", rPayB.txDate = "2024-10-02"
MERGE (mkt815)-[rRouteB1:ROUTED_TO]->(shellValkyrieNordics)
SET rRouteB1.amount = 31000000.0, rRouteB1.currency = "USD", rRouteB1.layer = 1
MERGE (shellValkyrieNordics)-[:REGISTERED_IN]->(cVgb)
MERGE (perVance)-[:BENEFICIAL_OWNER_OF]->(shellValkyrieNordics);

// ------------------------------------------------------------------------------
// 5. Chain C — 自主探勘案 2（總洗錢規模：$27,400,000 USD）
// ------------------------------------------------------------------------------
MERGE (finHelios:FinancialEntity {id: "FIN_HELIOS"})
SET finHelios.name = "Helios Infrastructure Fund",
    finHelios.totalOutflow = 27400000.0,
    finHelios.currency = "USD",
    finHelios.chainId = "CHAIN_C",
    finHelios.sceneTags = ["command", "offshore"],
    finHelios.caseTag = "PROJECT_BLACKBOX";

MERGE (log202:VendorEntity {id: "LOG-202"})
SET log202.name = "Baltic Freight Solutions (LOG-202)",
    log202.taxId = "LV-903418",
    log202.chainId = "CHAIN_C",
    log202.sceneTags = ["command"],
    log202.caseTag = "PROJECT_BLACKBOX";

MERGE (con667:VendorEntity {id: "CON-667"})
SET con667.name = "Helios Structural Consult (CON-667)",
    con667.taxId = "LV-903418",
    con667.chainId = "CHAIN_C",
    con667.sceneTags = ["offshore"],
    con667.caseTag = "PROJECT_BLACKBOX";

MERGE (shellBalticCrest:ShellCompany {id: "SHELL_BALTIC_CREST"})
SET shellBalticCrest.name = "Baltic Crest Holdings",
    shellBalticCrest.jurisdictionCode = "LVA",
    shellBalticCrest.routedAmount = 27400000.0,
    shellBalticCrest.chainId = "CHAIN_C",
    shellBalticCrest.sceneTags = ["offshore"],
    shellBalticCrest.caseTag = "PROJECT_BLACKBOX";

MERGE (perLindqvist:Person {id: "PER_LINDQVIST"})
SET perLindqvist.name = "Soren Lindqvist",
    perLindqvist.role = "Ultimate Beneficial Owner",
    perLindqvist.chainId = "CHAIN_C",
    perLindqvist.sceneTags = ["offshore"],
    perLindqvist.caseTag = "PROJECT_BLACKBOX";

// Chain C 金流拓樸（同構雙重帳目斷鏈，待自主代理掃描觸發 SAME_AS）
MATCH (finHelios:FinancialEntity {id: "FIN_HELIOS"})
MATCH (log202:VendorEntity {id: "LOG-202"})
MATCH (con667:VendorEntity {id: "CON-667"})
MATCH (shellBalticCrest:ShellCompany {id: "SHELL_BALTIC_CREST"})
MATCH (perLindqvist:Person {id: "PER_LINDQVIST"})
MATCH (cLva:Country {code: "LVA"})
MERGE (finHelios)-[rPayC:PAID_TO]->(log202)
SET rPayC.amount = 27400000.0, rPayC.currency = "USD", rPayC.txDate = "2024-10-18"
MERGE (con667)-[rRouteC1:ROUTED_TO]->(shellBalticCrest)
SET rRouteC1.amount = 27400000.0, rRouteC1.currency = "USD", rRouteC1.layer = 1
MERGE (shellBalticCrest)-[:REGISTERED_IN]->(cLva)
MERGE (perLindqvist)-[:BENEFICIAL_OWNER_OF]->(shellBalticCrest);
