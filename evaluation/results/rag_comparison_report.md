# Traditional Vector RAG vs. ARGUS GraphRAG — Quantitative Benchmark Report

> **Generated At**: 2026-12-14 05:38 UTC  
> **Controlled LLM Stack**: `gemini-embedding-001` (3072-dim Cosine) + `gemini-3.1-flash-lite`  
> **Traditional RAG Baseline**: Pure Top-5 vector search on `traditional_rag_chunks_index` (zero Cypher traversal, zero OWL reasoning)  
> **ARGUS GraphRAG System**: `fatf_regulation_index` (Top-3) + live Neo4j multi-hop subgraph + OWL 2 DL (`owl:hasKey`, `rdfs:subClassOf`)

---

## 1. Executive Quantitative Summary

![Traditional RAG vs GraphRAG Benchmark](../../docs/figures/rag_vs_graphrag_benchmark.png)

| Evaluation Metric | Traditional Vector RAG | ARGUS GraphRAG | Absolute Gain |
| :--- | ---: | ---: | ---: |
| **Overall Average Entity Recall (Q1–Q5)** | `85.0%` | `100.0%` | `+15.0 pp` |
| **Multi-hop Entity Recall (Q2–Q5 Average)** | `81.2%` | `100.0%` | `+18.8 pp` |
| **Questions Achieving 100% Entity Recall** | `4 / 5` | `5 / 5` | `+1` |
| **Strict Contamination-Free Pass (100% Recall & 0 Cross-Chain False Positives)** | `3 / 5` | `5 / 5` | `+2` |

---

## 2. Per-Question Entity Recall, Contamination Check & Winner Verdict

| ID | Category | Multi-hop | Traditional RAG Recall | Traditional Cross-Chain False Positives | GraphRAG Recall | GraphRAG False Positives | Winner |
| :--- | :--- | :---: | ---: | :--- | ---: | :--- | :---: |
| **Q1** | Single-hop Fact | No | `100.0%` (4/4) | `None` | `100.0%` (4/4) | `None` | Tie |
| **Q2** | Multi-hop Entity Resolution (owl:sameAs) | Yes | `100.0%` (4/4) | `None` | `100.0%` (4/4) | `None` | Tie |
| **Q3** | Multi-hop Taxonomy (rdfs:subClassOf) | Yes | `100.0%` (6/6) | `Valkyrie Nordics Ltd., Baltic Crest Holdings` | `100.0%` (6/6) | `None` | **GraphRAG** |
| **Q4** | 6-hop Insider Collusion Attribution | Yes | `100.0%` (4/4) | `None` | `100.0%` (4/4) | `None` | Tie |
| **Q5** | Global Pattern Aggregation | Yes | `25.0%` (1/4) | `None` | `100.0%` (4/4) | `None` | **GraphRAG** |

---

## 3. Side-by-Side Response Comparison (Q1–Q5)

| ID | Prompt & Expected Entities | Traditional Vector RAG (Top-5 Chunks) | ARGUS GraphRAG (Neo4j + OWL 2) |
| :--- | :--- | :--- | :--- |
| **Q1** | **Single-hop Fact**<br>What was the initial disbursement amount paid to vendor OPEX-704, which financial institution originated it, and what General Ledger code was used?<br>**Expected**: `Meridian Clearing Hub, OPEX-704, GL-9901, 48,500,000` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the details regarding the disbursement to vendor OPEX-704 are as follows: * **Initial Disbursement Amount:** $48,500,000 USD. * **Originating Financial Institution:** Meridian Clearing Hub (FIN_MERIDIAN). * **General Ledger Code:** GL-9901. | **Recall**: `100.0%` (Missed: `None`)<br>### AML Forensic Audit Report: Disbursement Investigation for OPEX-704 **1. Disbursement Details and Financial Origin** The initial disbursement to the vendor Apex Cloud Infra (OPEX-704) was processed in the amount of **$48,500,000.00 USD** on 2024-09-14. The transaction originated from the Meridian Clearing Hub (FIN_MERIDIAN) and was recorded under the General Ledger code *... |
| **Q2** | **Multi-hop Entity Resolution (owl:sameAs)**<br>Starting strictly from vendor account OPEX-704, resolve any split-ledger alias sharing the same tax identification number and trace all downstream offshore shell recipient companies.<br>**Expected**: `ADV-912, Aegis Holdings Ltd., Valkyrie Advisory Group, Baltic Star Capital` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided forensic documents, the investigative findings regarding vendor account OPEX-704 and its downstream offshore recipients are as follows: **1. Alias Resolution (Split-Ledger):** Vendor account **OPEX-704** (Apex Cloud Infra) shares the same Cyprus tax identification number (**CY-884120**) as vendor account **ADV-912** (Apex Eurasia Advisory). Per the regu... | **Recall**: `100.0%` (Missed: `None`)<br>### ARGUS FORENSIC AUDIT REPORT: CASE FILE OPEX-704 **1. Entity Resolution and Financial Aggregation (Indicator R-14.1)** Through ontological entity resolution (`owl:sameAs` via `owl:hasKey(hasTaxId)`), we have unified **Apex Cloud Infra (OPEX-704)** and **Apex Eurasia Advisory (ADV-912)** as a single economic actor sharing the tax identification number **CY-884120**. This s... |
| **Q3** | **Multi-hop Taxonomy (rdfs:subClassOf)**<br>List all Meridian Clearing Hub downstream recipient shell companies that are registered in a HighRiskJurisdiction, along with their ISO country codes.<br>**Expected**: `VGB, CYP, LVA, Aegis Holdings Ltd., Valkyrie Advisory Group, Baltic Star Capital` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the following Meridian Clearing Hub downstream recipient shell companies are registered in jurisdictions classified as HighRiskJurisdiction (OffshoreSecrecyHaven): * **Baltic Crest Holdings** (SHELL_BALTIC_CREST): Latvia (LVA) * **Valkyrie Nordics Ltd.** (SHELL_VALKYRIE_NORDICS): British Virgin Islands (VGB) * **Aegis Holdings Ltd.** (SHELL_A... | **Recall**: `100.0%` (Missed: `None`)<br>**TO:** AML Oversight Committee **FROM:** ARGUS (Forensic Compliance Auditor) **SUBJECT:** Forensic Audit Findings: Meridian Clearing Hub Downstream Recipient Shell Entities Pursuant to the current investigation into Meridian Clearing Hub (FIN_MERIDIAN) and applying ontological subsumption (`OffshoreSecrecyHaven` ⊑ `HighRiskJurisdiction`), we have identified three shell comp... |
| **Q4** | **6-hop Insider Collusion Attribution**<br>Trace across vendor exemptions, offshore shell routing, and ontology parent classes to identify which internal employee exempted AML compliance rules linked to HighRiskJurisdiction exposure benefiting Volkova Private...<br>**Expected**: `Victor Chen, ADM_VCHEN, HighRiskJurisdiction, Elena Volkova` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the internal employee who exempted the AML compliance rules is **Victor Chen** (Compliance Audit administrator, internal account **ADM_VCHEN**). The following details trace the connection between the compliance override, the HighRiskJurisdiction exposure, and the Volkova Private Trust: * **Internal Exemption:** On 2024-09-13, Victor Chen manu... | **Recall**: `100.0%` (Missed: `None`)<br>### AML Forensic Audit Report: Case Investigation #704-VOLKOVA **Internal Collusion and Rule Suppression** The forensic evidence confirms that **Victor Chen (ADM_VCHEN)**, a member of the Compliance Audit department, bypassed mandatory AML oversight to facilitate high-risk disbursements. On September 13, 2024, **Victor Chen (ADM_VCHEN)** explicitly exempted two vendor accoun... |
| **Q5** | **Global Pattern Aggregation**<br>Across the entire database, how many parallel money laundering networks use the dual-account split-ledger disguise typology (two vendor accounts sharing an identical tax ID), and who are all the Ultimate Beneficial Ow...<br>**Expected**: `3, Elena Volkova, Marcus Vance, Soren Lindqvist` | **Recall**: `25.0%` (Missed: `3, Marcus Vance, Soren Lindqvist`)<br>Based on the provided documents, I can provide the following information: **Number of Parallel Money Laundering Networks** The provided documents do not state the total number of parallel money laundering networks across the database. While the documents define the "dual-account split-ledger" typology (Indicator R-14.1) and identify one specific instance involving the vendor... | **Recall**: `100.0%` (Missed: `None`)<br>### AML FORENSIC AUDIT REPORT: CASE FILE OFFSHORE-2024 Based on the live Neo4j Knowledge Graph analysis, there are **three (3) parallel money laundering networks** currently operational, all utilizing the dual-account split-ledger disguise typology (FATF Indicator R-14.1). These networks leverage shared Tax IDs to obfuscate $106,900,000 USD in aggregate disbursements. The id... |

---

## 4. Evidence-Grounded Analysis & Experimental Fairness Disclosure

### 4.1 Observed Performance Patterns (Dynamically Derived from This Run)
1. **Parity on Scoped Single-Case Queries (Q1, Q2, Q4)**: Because the synthetic corpus in `data/knowledge_base/case_documents.json` is compact and densely relevant to Chain A, Top-5 dense retrieval can surface the key Chain A chunks on scoped queries—yielding a clean tie on `Q1, Q2, Q4`. We explicitly preserve these ties rather than claiming universal GraphRAG superiority.
2. **Cross-Chain Attribution Contamination**: Flat Top-5 chunk retrieval lacks explicit graph-path scoping (`FIN_MERIDIAN -> ... -> ShellCompany`) and can conflate offshore shell companies from unrelated chains (Chain B/C). Observed in this run: **Q3** (Traditional RAG Recall `100.0%`, but erroneously included `Valkyrie Nordics Ltd., Baltic Crest Holdings`; GraphRAG Recall `100.0%`, `0` false positives). GraphRAG enforces structural path boundaries via Cypher.
3. **Global Pattern Aggregation Ceiling (Q5)**: Counting all parallel split-ledger networks across Chains A, B, and C requires aggregating evidence across more than 5 separate chunks. In this run, Top-5 vector retrieval achieved `25.0%` Entity Recall (missed: `3, Marcus Vance, Soren Lindqvist`), whereas Cypher graph aggregation achieved `100.0%`.

### 4.2 Retrieval Scope Asymmetry & Case Study Evaluation Limitations
- **Case Study Framing**: With 5 curated AML questions, this experiment is positioned as a **small-scale Case Study Evaluation** illustrating structural failure modes (cross-chain conflation and Top-K aggregation ceilings) rather than large-scale statistical generalization.
- **Retrieval Scope**: Traditional RAG is constrained to Top-5 cosine-similarity text chunks (`traditional_rag_chunks_index`), whereas ARGUS GraphRAG combines Top-3 vector-retrieved regulation chunks (`fatf_regulation_index`) with 6 deterministic domain-curated Cypher subgraph templates over `caseTag = 'PROJECT_BLACKBOX'`. This architectural asymmetry is part of what the benchmark evaluates and should be interpreted as **Template-Based GraphRAG vs. Top-5 Flat Chunk RAG** rather than open-ended Text-to-Cypher.
- **Metric Scope**: Entity Recall checks expected entity presence and is paired here with a keyword-based Cross-Chain Contamination check (`forbidden_entities`). Keyword matching cannot distinguish negated mentions (e.g., explicitly stating an entity does *not* belong to Chain A) and therefore serves as an automated screening signal rather than full relational correctness verification.
