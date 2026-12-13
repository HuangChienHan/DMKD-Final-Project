# Traditional Vector RAG vs. ARGUS GraphRAG — Quantitative Benchmark Report

> **Generated At**: 2026-12-04 07:26 UTC  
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
| **Q3** | Multi-hop Taxonomy (rdfs:subClassOf) | Yes | `100.0%` (6/6) | `Baltic Crest Holdings, Valkyrie Nordics Ltd.` (Chain B/C conflated into Chain A) | `100.0%` (6/6) | `None` | **GraphRAG** |
| **Q4** | 6-hop Insider Collusion Attribution | Yes | `100.0%` (4/4) | `None` | `100.0%` (4/4) | `None` | Tie |
| **Q5** | Global Pattern Aggregation | Yes | `25.0%` (1/4) | `None` | `100.0%` (4/4) | `None` | **GraphRAG** |

---

## 3. Side-by-Side Response Comparison (Q1–Q5)

| ID | Prompt & Expected Entities | Traditional Vector RAG (Top-5 Chunks) | ARGUS GraphRAG (Neo4j + OWL 2) |
| :--- | :--- | :--- | :--- |
| **Q1** | **Single-hop Fact**<br>What was the initial disbursement amount paid to vendor OPEX-704, which financial institution originated it, and what General Ledger code was used?<br>**Expected**: `Meridian Clearing Hub, OPEX-704, GL-9901, 48,500,000` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the details regarding the initial disbursement to vendor OPEX-704 are as follows: * **Initial Disbursement Amount:** $48,500,000 USD * **Originating Financial Institution:** Meridian Clearing Hub (FIN_MERIDIAN) * **General Ledger Code:** GL-9901 | **Recall**: `100.0%` (Missed: `None`)<br>### Forensic Audit Findings: Vendor OPEX-704 Disbursement Analysis Pursuant to the current investigation of offshore financial layering, I have finalized the forensic audit for the vendor **Apex Cloud Infra (OPEX-704)**. The initial disbursement originated from the **Meridian Clearing Hub (FIN_MERIDIAN)** in the amount of **48,500,000.00 USD** on **2024-09-14**. The financia... |
| **Q2** | **Multi-hop Entity Resolution (owl:sameAs)**<br>Starting strictly from vendor account OPEX-704, resolve any split-ledger alias sharing the same tax identification number and trace all downstream offshore shell recipient companies.<br>**Expected**: `ADV-912, Aegis Holdings Ltd., Valkyrie Advisory Group, Baltic Star Capital` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the forensic investigation into vendor account OPEX-704 proceeds as follows: **1. Entity Resolution (Split-Ledger Alias)** Vendor account **OPEX-704** (Apex Cloud Infra) is linked to vendor account **ADV-912** (Apex Eurasia Advisory) through a shared Cyprus corporate tax identification number: **CY-884120**. Per the vendor registry evidence,... | **Recall**: `100.0%` (Missed: `None`)<br>**ARGUS FORENSIC AUDIT REPORT: CASE OFFSHORE-704** **Entity Resolution and Downstream Trace:** Pursuant to **Indicator R-14.1**, semantic reasoning confirms that Apex Cloud Infra (OPEX-704) and Apex Eurasia Advisory (ADV-912) share the Tax ID `CY-884120`, necessitating their unification as a single economic actor. This entity received a total disbursement of $48,500,000.00 f... |
| **Q3** | **Multi-hop Taxonomy (rdfs:subClassOf)**<br>List all Meridian Clearing Hub downstream recipient shell companies that are registered in a HighRiskJurisdiction, along with their ISO country codes.<br>**Expected**: `VGB, CYP, LVA, Aegis Holdings Ltd., Valkyrie Advisory Group, Baltic Star Capital` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the following downstream shell companies associated with the Meridian Clearing Hub's operations are registered in jurisdictions classified as HighRiskJurisdictions (categorized under the OffshoreSecrecyHaven subclass): * **Baltic Crest Holdings** (SHELL_BALTIC_CREST): Latvia (LVA) * **Valkyrie Nordics Ltd.** (SHELL_VALKYRIE_NORDICS): British... | **Recall**: `100.0%` (Missed: `None`)<br>### AML Forensic Audit Report: Meridian Clearing Hub Downstream Investigation Pursuant to the live Neo4j Knowledge Graph analysis and FATF regulatory indicators, the following shell companies downstream of Meridian Clearing Hub (`FIN_MERIDIAN`) are registered in jurisdictions classified as `OffshoreSecrecyHaven` and `HighRiskJurisdiction` via ontological subsumption. These e... |
| **Q4** | **6-hop Insider Collusion Attribution**<br>Trace across vendor exemptions, offshore shell routing, and ontology parent classes to identify which internal employee exempted AML compliance rules linked to HighRiskJurisdiction exposure benefiting Volkova Private...<br>**Expected**: `Victor Chen, ADM_VCHEN, HighRiskJurisdiction, Elena Volkova` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the following details trace the internal exemption and jurisdictional exposure associated with the Volkova Private Trust: * **Internal Facilitator:** Compliance Audit administrator Victor Chen (internal account ADM_VCHEN) is the individual who manually exempted the compliance rules. * **Compliance Override:** On 2024-09-13, at 22:14:00 UTC an... | **Recall**: `100.0%` (Missed: `None`)<br>### AML FORENSIC AUDIT REPORT: CASE FILE #704-VOLKOVA **1. Identification of Internal Collusion and Rule Suppression** Forensic audit of compliance logs confirms that **Victor Chen (ADM_VCHEN)** of the Compliance Audit department facilitated the illicit movement of funds by executing unauthorized exemptions of **RULE-AML-404**. On 2024-09-13, **Victor Chen (ADM_VCHEN)** manu... |
| **Q5** | **Global Pattern Aggregation**<br>Across the entire database, how many parallel money laundering networks use the dual-account split-ledger disguise typology (two vendor accounts sharing an identical tax ID), and who are all the Ultimate Beneficial Ow...<br>**Expected**: `3, Elena Volkova, Marcus Vance, Soren Lindqvist` | **Recall**: `25.0%` (Missed: `3, Marcus Vance, Soren Lindqvist`)<br>Based on the provided documents, I can provide the following information regarding your inquiry: **Number of Parallel Money Laundering Networks** The retrieved text chunks do not provide a total count of parallel money laundering networks utilizing the dual-account split-ledger disguise typology across the entire database. While Document #1 defines the typology (Indicator R-... | **Recall**: `100.0%` (Missed: `None`)<br>### **AML Forensic Audit Report: Network Analysis & UBO Identification** **1. Parallel Money Laundering Networks (Split-Ledger Typology)** The investigation confirms **3 parallel money laundering networks** utilizing the dual-account split-ledger disguise typology (Indicator R-14.1). In each instance, disparate vendor accounts share an identical Tax ID, facilitating the evas... |

---

## 4. Evidence-Grounded Analysis & Experimental Fairness Disclosure

### 4.1 Observed Performance Patterns (Aligned with Empirical Scores)

1. **Parity on Scoped Single-Case Queries (Q1, Q2, Q4 — Tie)**: Because the synthetic corpus in `data/knowledge_base/case_documents.json` is compact and densely relevant to Chain A, Top-5 dense vector retrieval successfully surfaces the key Chain A chunks on Q1, Q2, and Q4, yielding a **100% Entity Recall tie** with zero cross-chain false positives for both architectures.
2. **Cross-Chain Attribution Contamination (Q3 — GraphRAG Advantage)**: Although Entity Recall alone reports `100.0%` for Traditional RAG on Q3, inspecting the actual output in Section 3 shows that Traditional RAG **erroneously included `Baltic Crest Holdings` (Chain C) and `Valkyrie Nordics Ltd.` (Chain B)** as downstream recipients of Meridian Clearing Hub (Chain A). Flat text chunks lack explicit relational path scoping, whereas GraphRAG traverses the exact `FIN_MERIDIAN -> ... -> ShellCompany` topology with zero false positives.
3. **Global Pattern Aggregation Ceiling (Q5 — GraphRAG Advantage)**: Counting all parallel split-ledger networks across Chains A, B, and C requires inspecting more than 5 separate ledger, registry, and ownership documents simultaneously. Top-5 vector retrieval hits a hard context-window ceiling (`25.0%` recall, missing `3`, `Marcus Vance`, `Soren Lindqvist`), whereas Cypher graph aggregation deterministically returns all 3 networks and UBOs (`100.0%`).

### 4.2 Retrieval Scope Asymmetry & Benchmark Limitations

- **Retrieval Scope**: Traditional RAG is constrained to Top-5 cosine-similarity text chunks (`traditional_rag_chunks_index`), whereas ARGUS GraphRAG combines Top-3 vector-retrieved compliance chunks (`fatf_regulation_index`) with 6 deterministic domain-curated Cypher subgraph templates over `caseTag = 'PROJECT_BLACKBOX'`. Results should therefore be interpreted as **Template-Based GraphRAG vs. Top-5 Flat Chunk RAG** rather than open-ended Text-to-Cypher.
- **Metric Scope**: Entity Recall measures expected entity presence (not full multi-hop reasoning accuracy by itself) and is paired here with a Cross-Chain Contamination check (`forbidden_entities`). With 5 curated AML questions, this benchmark illustrates concrete structural failure modes (cross-chain conflation and Top-K aggregation ceiling) rather than large-scale statistical generalization.
