# Traditional Vector RAG vs. ARGUS GraphRAG — Quantitative Benchmark Report

> **Generated At**: 2026-12-16 01:24 UTC  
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
| **Q1** | **Single-hop Fact**<br>What was the initial disbursement amount paid to vendor OPEX-704, which financial institution originated it, and what General Ledger code was used?<br>**Expected**: `Meridian Clearing Hub, OPEX-704, GL-9901, 48,500,000` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the details regarding the disbursement to vendor OPEX-704 are as follows: * **Initial Disbursement Amount:** $48,500,000 USD. * **Originating Financial Institution:** Meridian Clearing Hub (FIN_MERIDIAN). * **General Ledger Code:** GL-9901. | **Recall**: `100.0%` (Missed: `None`)<br>### Investigation Status The investigation into **Apex Cloud Infra (OPEX-704)**, part of `CHAIN_A`, is active. The system has confirmed `owl:sameAs` materialization for this entity, and Neo4j confirms that `INFERRED_HIGH_RISK` edges have been materialized (`count=5`), including the flagging of nodes associated with this disbursement chain. ### Verified Graph Facts * **Initia... |
| **Q2** | **Multi-hop Entity Resolution (owl:sameAs)**<br>Starting strictly from vendor account OPEX-704, resolve any split-ledger alias sharing the same tax identification number and trace all downstream offshore shell recipient companies.<br>**Expected**: `ADV-912, Aegis Holdings Ltd., Valkyrie Advisory Group, Baltic Star Capital` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the resolution and tracing of the requested accounts are as follows: **1. Entity Resolution (Split-Ledger Alias)** Vendor account **OPEX-704** (Apex Cloud Infra) shares Tax Identification Number **CY-884120** with vendor account **ADV-912** (Apex Eurasia Advisory). Pursuant to indicator R-14.1, these accounts must be unified as a single econo... | **Recall**: `100.0%` (Missed: `None`)<br>### 1. Investigation Status This investigation is focused on vendor account **Apex Cloud Infra (OPEX-704)**. Using the Neo4j Knowledge Graph with materialized OWL 2 DL semantics, we have performed entity resolution to unify split-ledger aliases sharing an identical tax identification number. Five `INFERRED_HIGH_RISK` edges have been materialized within the knowledge graph. A... |
| **Q3** | **Multi-hop Taxonomy (rdfs:subClassOf)**<br>List all Meridian Clearing Hub downstream recipient shell companies that are registered in a HighRiskJurisdiction, along with their ISO country codes.<br>**Expected**: `VGB, CYP, LVA, Aegis Holdings Ltd., Valkyrie Advisory Group, Baltic Star Capital` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the following Meridian Clearing Hub downstream recipient shell companies are registered in jurisdictions classified as HighRiskJurisdiction (under the OffshoreSecrecyHaven subclass): * **Baltic Crest Holdings** (ISO code: **LVA**) * **Valkyrie Nordics Ltd.** (ISO code: **VGB**) * **Aegis Holdings Ltd.** (ISO code: **VGB**) * **Valkyrie Adviso... | **Recall**: `100.0%` (Missed: `None`)<br>### 1. Investigation Status The investigation into the **Meridian Clearing Hub (FIN_MERIDIAN)** disbursement chain (Chain A) confirms that the Neo4j Knowledge Graph has materialized the `INFERRED_HIGH_RISK` edges (count=5). Consequently, the associated downstream shell companies have been flagged as `HighRiskShellEntity` nodes. Note that the classification of `VGB`, `CYP`, a... |
| **Q4** | **6-hop Insider Collusion Attribution**<br>Trace across vendor exemptions, offshore shell routing, and ontology parent classes to identify which internal employee exempted AML compliance rules linked to HighRiskJurisdiction exposure benefiting Volkova Private...<br>**Expected**: `Victor Chen, ADM_VCHEN, HighRiskJurisdiction, Elena Volkova` | **Recall**: `100.0%` (Missed: `None`)<br>Based on the provided documents, the internal employee responsible for the compliance rule exemption is **Victor Chen (internal account ADM_VCHEN)**, a Compliance Audit administrator. The identification is traced as follows: * **Rule Exemption & Beneficiary Link:** On 2024-09-13, Victor Chen manually invoked the `RULE-AML-404` exemption for **Apex Eurasia Advisory (ADV-912)*... | **Recall**: `100.0%` (Missed: `None`)<br>### 1. Investigation Status The investigation is active regarding the funds originating from **Meridian Clearing Hub (FIN_MERIDIAN)**. Neo4j has materialized 3 `SAME_AS` edges and 5 `INFERRED_HIGH_RISK` edges. The system currently recognizes the systemic risk posed by the routing of funds through offshore entities linked to **Volkova Private Trust (TRUST_VOLKOVA)**. Administ... |
| **Q5** | **Global Pattern Aggregation**<br>Across the entire database, how many parallel money laundering networks use the dual-account split-ledger disguise typology (two vendor accounts sharing an identical tax ID), and who are all the Ultimate Beneficial Ow...<br>**Expected**: `3, Elena Volkova, Marcus Vance, Soren Lindqvist` | **Recall**: `25.0%` (Missed: `3, Marcus Vance, Soren Lindqvist`)<br>Based on the provided documents, I cannot determine the total number of parallel money laundering networks using the dual-account split-ledger disguise typology across the entire database, nor can I identify all Ultimate Beneficial Owner (UBO) masterminds associated with such networks. The retrieved documents provide the following specific evidence: * **Typology Identificati... | **Recall**: `100.0%` (Missed: `None`)<br>### Investigation Status The current investigation of PROJECT_BLACKBOX across the entire database has identified **3 parallel money laundering networks** employing the dual-account split-ledger disguise typology. The materialization status in Neo4j confirms **3 `SAME_AS` edges** and **5 `INFERRED_HIGH_RISK` edges**, affecting **6 unique flagged high-risk nodes**. ### Verifie... |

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
