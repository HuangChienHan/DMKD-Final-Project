# PROJECT BLACKBOX — ARGUS Investigation OS

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Neo4j 5.x](https://img.shields.io/badge/Neo4j-Knowledge_Graph-008CC1?logo=neo4j&logoColor=white)](https://neo4j.com/)
[![OWL 2 Ontology](https://img.shields.io/badge/Ontology-OWL_2_%2F_Prot%C3%A9g%C3%A9-6B4C9A)](https://protege.stanford.edu/)
[![Gemini GraphRAG](https://img.shields.io/badge/Google_Gemini-GraphRAG-4285F4?logo=google&logoColor=white)](https://ai.google.dev/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)

> **English** | [繁體中文](README.zh-TW.md)

**PROJECT BLACKBOX (Codename: ARGUS Investigation OS)** is a next-generation cross-border Anti-Money Laundering (AML) forensic intelligence platform developed for the Data Mining and Knowledge Development (EMI) capstone project.

ARGUS bridges **immersive spatial forensics (iStaging 360° VR)** with **Neo4j Knowledge Graphs**, **OWL 2 Formal Ontology Reasoning**, **NetworkX Graph Machine Learning**, and **Google Gemini GraphRAG** to uncover split-ledger corporate disguises, multi-layered offshore shell networks, and ultimate beneficial owners (UBOs) hidden within real-world FinCEN transaction noise.

---

## System Architecture Overview

ARGUS Investigation OS is engineered around a five-tier neuro-symbolic architecture:

1. **Data & Knowledge Graph Layer (`Neo4j 5.x + APOC`)**
   Integrates real-world FinCEN SAR background entities (`Filing`, `Entity`, `Country`) with high-precision synthetic laundering topologies (Chains A, B, and C) and dual vector indices (`fatf_regulation_index` and `traditional_rag_chunks_index`).
2. **Formal Ontology & Semantic Reasoning Layer (`OWL 2 / Protégé` + Cypher Materialization)**
   Formalizes domain axioms in `ontology/blackbox_aml.ttl` (`owl:hasKey(:hasTaxId)` → `owl:sameAs`, `OffshoreSecrecyHaven` $\sqsubseteq$ `HighRiskJurisdiction`, `owl:disjointWith`, `owl:inverseOf`) verified offline in Protégé/HermiT, and materializes them at runtime via deterministic Neo4j Cypher rules (`POST /api/ontology/resolve-sameas`, `POST /api/ontology/infer-subclass`).
3. **Graph Machine Learning Layer (`NetworkX + Louvain`)**
   Computes unsupervised structural risk metrics across the unweighted heterogeneous transaction network—specifically Normalized Betweenness Centrality (`betweennessScore`), Louvain Modularity (`communityId`, dynamically persisted `modularityQ`), and a case-subgraph structural risk index (`mlRiskScore = 0.70×Betweenness + 0.30×Degree`, Min-Max scaled to `[0.15, 1.00]`).
4. **Agentic Intelligence & GraphRAG Layer (`FastAPI + Google Gemini`)**
   Combines Top-3 vector retrieval over Project-defined AML Red Flag Indicators (`R-14.1`–`R-14.3`, referencing FATF Recommendations 10, 18, 19, 20, 24) with **deterministic template-based multi-hop Cypher retrieval** (6 curated forensic templates rather than open-ended LLM-generated Text-to-Cypher, preventing query hallucination), alongside an **Autonomous Graph Agent** for wave-based isomorphic pattern scanning.
5. **Interactive Spatial & Visual Forensics Layer (`Cytoscape.js + iStaging 360° VR`)**
   Pairs a tactical multi-scene graph command console (`command`, `offshore`, `audit`) with 360° virtual crime-scene inspection where physical/digital audit clues unlock semantic graph bridges in real time.

---

## Repository Structure

```text
DMKD-Final-Project/
├── README.md                        # Project overview & quick-start guide (English)
├── .env.example                     # Environment configuration template
├── .gitignore                       # Git exclusion rules
├── docs/
│   ├── DATA_CONTRACT.md             # Single Source of Truth: schema, entities & API contracts
│   ├── ONTOLOGY_MAPPING.md          # FinCEN to OWL 2 DL mapping & dataset limitations
│   ├── GRAPH_ML_INSIGHTS.md         # Betweenness, Louvain & structural risk analysis report
│   └── figures/                     # EDA, Graph ML & RAG benchmark charts (300 DPI)
├── ontology/
│   ├── blackbox_aml.ttl             # Formal OWL 2 DL ontology (Chains A/B/C + Schema.org/FIBO)
│   └── protege_evidence/            # Protégé/HermiT verification guide & reasoner screenshots
├── data/
│   ├── raw/                         # Local FinCEN background dataset directory (Git-ignored)
│   ├── knowledge_base/              # Project-defined AML indicators (R-14.x) & case corpus
│   └── cypher/                      # Deterministic init (01_) & scoped reset (02_) Cypher scripts
├── scripts/
│   ├── verify_env.py                # End-to-end environment, Neo4j/APOC & Gemini diagnostic
│   ├── eda_fincen.py                # FinCEN schema probe & exploratory data analysis
│   ├── run_cypher_init.py           # Idempotent PROJECT_BLACKBOX graph initializer
│   ├── ingest_vectors.py            # Dual Neo4j vector index builder (3072-dim)
│   ├── run_graph_ml.py              # NetworkX Betweenness + Louvain pipeline & Neo4j write-back
│   └── test_api.py                  # Backend API smoke test
├── evaluation/
│   ├── benchmark_questions.json     # 5 AML forensic benchmark questions (+ contamination checks)
│   ├── run_benchmark.py             # Reproducible Traditional RAG vs. GraphRAG runner
│   └── results/                     # Quantitative comparison report (rag_comparison_report.md)
├── backend/
│   ├── requirements.txt             # Python backend & data-science dependencies
│   ├── tests/                       # Cypher console guardrail & 4-step macro tests
│   └── app/
│       ├── routers/                 # FastAPI REST endpoints (/graph, /ontology, /agent, /ml, /cypher)
│       └── services/                # GraphRAG, Traditional RAG & Gemini service logic
├── frontend/                        # React + Vite + Cytoscape.js investigation dashboard
└── assets_vr/
    └── panoramas/                   # 360° equirectangular VR room scenes (3 forensic rooms)
```

---

## Quick Start

### Prerequisites
- **Python** `3.10+`
- **Neo4j** `5.x` (Neo4j Desktop or Docker) with the **APOC** plugin installed and enabled
- **Google Gemini API Key** (with access to `gemini-2.5-flash` and `gemini-embedding-001`)

### 1. Create Virtual Environment & Install Dependencies

```bash
# From the repository root
python3 -m venv .venv
source .venv/bin/activate

pip install --upgrade pip
pip install -r backend/requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and populate your local Neo4j credentials and Gemini API key:

```bash
cp .env.example .env
```

Required variables in `.env`:
- `NEO4J_URI` (default: `neo4j://127.0.0.1:7687`)
- `NEO4J_USER` / `NEO4J_PASSWORD` / `NEO4J_DATABASE`
- `GEMINI_API_KEY`
- `GEMINI_CHAT_MODEL` (`gemini-2.5-flash`)
- `GEMINI_EMBEDDING_MODEL` (`gemini-embedding-001`)

### 3. Verify Environment & Connectivity

Run the diagnostic script to validate `.env` configuration, Neo4j Bolt connectivity, existing FinCEN node labels, APOC plugin status, and Gemini API responsiveness:

```bash
python scripts/verify_env.py
```

When all checks succeed, the terminal will output `[PASS]` across all three verification stages.

---

### 4. Initialize Knowledge Graph, Vector Indices & Graph ML

> **FinCEN Background Dataset & Knowledge Integration**: The real-world background graph (`4,507 :Filing`, `2,763 :Entity`, `254 :Country`) is loaded from the public ICIJ FinCEN Files Neo4j dataset prior to injecting `PROJECT_BLACKBOX`. Because leaked SAR filings omit internal corporate general ledgers, split-ledger tax IDs, and UBO ownership layers, synthetic capstone cases (Chains A/B/C, isolated via `caseTag: "PROJECT_BLACKBOX"`) are joined to the FinCEN backbone through shared `:Country` nodes (`VGB`, `CYP`, `LVA`).

```bash
# 1. Inject PROJECT_BLACKBOX Chains A/B/C & ontology hierarchy (idempotent)
python scripts/run_cypher_init.py

# 2. Build dual 3072-dim Neo4j vector indices (fatf_regulation_index & traditional_rag_chunks_index)
python scripts/ingest_vectors.py

# 3. Run NetworkX Betweenness + Louvain pipeline and write back metrics + Modularity Q to Neo4j
python scripts/run_graph_ml.py
```

### 5. Launch Backend & Frontend

```bash
# Terminal 1 — FastAPI Backend (http://127.0.0.1:8000)
uvicorn backend.app.main:app --reload --port 8000

# Terminal 2 — React + Cytoscape.js Frontend (http://localhost:5173)
cd frontend && npm install && npm run dev
```

---

## Formal Ontology & Semantic Reasoning (Protégé + Cypher Materialization)

- **Ontology Artifact**: [`ontology/blackbox_aml.ttl`](ontology/blackbox_aml.ttl) (aligned with Schema.org and EDM Council FIBO) covers all **19 `PROJECT_BLACKBOX` case individuals** across Chains A, B, and C plus **3 case-assumption jurisdictions** (`VGB`, `CYP`, `LVA`).
- **Core OWL 2 DL Axioms**:
  - `owl:hasKey ( :hasTaxId )` on `:VendorEntity` → infers `owl:sameAs` for `OPEX-704 ≡ ADV-912` (`CY-884120`), `IT-409 ≡ MKT-815` (`VG-551092`), and `LOG-202 ≡ CON-667` (`LV-903418`).
  - `:OffshoreSecrecyHaven rdfs:subClassOf :HighRiskJurisdiction` + defined class `:HighRiskShellEntity` → classifies all 5 offshore shell companies as high-risk.
  - `:FinancialEntity owl:disjointWith :InternalAccount` and `:beneficialOwnerOf owl:inverseOf :hasBeneficialOwner`.
- **Technical Boundary & Compliance Disclaimer**:
  - Formal OWL 2 DL consistency and inference are verified offline in **Protégé + HermiT** (see [`ontology/protege_evidence/README.md`](ontology/protege_evidence/README.md)). At runtime, FastAPI materializes these verified axioms as deterministic Neo4j Cypher rules (`POST /api/ontology/resolve-sameas`, `POST /api/ontology/infer-subclass`) rather than invoking HermiT live.
  - Indicators `R-14.1`–`R-14.3` in [`data/knowledge_base/fatf_regulations.md`](data/knowledge_base/fatf_regulations.md) are **project-defined AML Red Flag Indicators** referencing official FATF Recommendations 10, 18, 19, 20, and 24 (distinct from FATF Recommendation 14). Asserting `VGB`, `CYP`, and `LVA` as `:OffshoreSecrecyHaven` is a **synthetic case-study modeling assumption**, not an official FATF designation.

---

## Graph Machine Learning Analytics

Full quantitative analysis and charts are published in [`docs/GRAPH_ML_INSIGHTS.md`](docs/GRAPH_ML_INSIGHTS.md).

- **Graph Scope**: `2,299` nodes and `2,874` directed edges combining FinCEN SAR flows (`ORIGINATOR -> BENEFITS`), `PROJECT_BLACKBOX` case edges, and shared-jurisdiction bridges. Non-monetary edges (`BENEFICIAL_OWNER_OF`, `EXEMPTED_RULE`) carry `amount = 0.0`; both Betweenness Centrality and Louvain run on the **unweighted heterogeneous investigative topology**.
- **Key Results**:
  - **Louvain Community Detection**: `190` communities with **Modularity Q = `0.7555`** on the unweighted topology (dynamically persisted to `:GraphMLMetadata {id: 'LATEST'}` and served by `GET /api/ml/metrics`).
  - **Top Structural Transit Chokepoints**: `HSBC` (`HKG`, BC `0.000050`), `JSC Norvik Banka` (`LVA`, BC `0.000008`), `AS Expobank` (`LVA`, BC `0.000005`).
- **Structural Risk Index (`mlRiskScore`)**: Retains the API field name `mlRiskScore` for schema compatibility, but is an **unsupervised graph structural centrality index** (`raw = 0.70 × Betweenness + 0.30 × Degree` on the undirected case subgraph, Min-Max scaled to `[0.15, 1.00]`)—**not** a supervised ML probability.

![Top 10 Betweenness Centrality](docs/figures/ml_top_betweenness.png)

---

## Benchmark: Traditional Vector RAG vs. Ontology-Enhanced GraphRAG

Full side-by-side results and fairness disclosures are published in [`evaluation/results/rag_comparison_report.md`](evaluation/results/rag_comparison_report.md) (reproducible via `python evaluation/run_benchmark.py`).

| Evaluation Metric | Traditional Vector RAG (Top-5 Chunks) | ARGUS GraphRAG (Template Cypher + OWL 2) | Gain |
| :--- | ---: | ---: | ---: |
| **Overall Average Entity Recall (Q1–Q5)** | `85.0%` | `100.0%` | `+15.0 pp` |
| **Multi-hop Entity Recall (Q2–Q5)** | `81.2%` | `100.0%` | `+18.8 pp` |
| **Strict Contamination-Free Pass (100% Recall & 0 Cross-Chain False Positives)** | `3 / 5` | `5 / 5` | `+2` |

- **Empirical Takeaway**: Both systems tie at `100%` Entity Recall on scoped Chain A queries (Q1, Q2, Q4). GraphRAG demonstrates concrete structural advantages on **Q3** (Traditional RAG erroneously conflated Chain B/C shells `Baltic Crest Holdings` and `Valkyrie Nordics Ltd.` into Meridian Clearing Hub's answer) and **Q5** (Top-5 chunk ceiling capped Traditional RAG at `25.0%` on global network aggregation vs. `100.0%` for Cypher aggregation).
- **Retrieval, Grounding & Demo Scope Disclosures**:
  - **Template-Based GraphRAG**: Uses **6 deterministic, domain-curated Cypher templates** combined with Top-3 regulation vector retrieval (rather than open-ended LLM Text-to-Cypher).
  - **Explainability Prototype (Evidence Highlighting)**: Graph node highlighting matches entities mentioned in the LLM answer and displays retrieved regulation chunks; sentence-level entailment verification between claims and citations is left for future work.
  - **Local Demo Cypher Console**: The interactive Cypher Console intentionally permits `MERGE`/`SET` so presenters can execute live ontology inference macros in a controlled local demo environment; its regex guardrail is a demo safety net rather than production RBAC.

![Traditional RAG vs GraphRAG Benchmark](docs/figures/rag_vs_graphrag_benchmark.png)

---

## Immersive 360° VR Forensic Tour (iStaging)

Three 360° equirectangular forensic room panoramas are stored in [`assets_vr/panoramas/`](assets_vr/panoramas/) and mapped 1-to-1 to the investigation dashboard scenes:

1. **Command Center (`command`)** — `現代金融指揮中心全景-1.png`: General Ledger anomaly (`FIN_MERIDIAN` → `OPEX-704`, `$48.5M`, `GL-9901`) demonstrating the Act 1 broken-chain (`PATH_TERMINATED`) state.
2. **Offshore Layering Vault (`offshore`)** — `高科技世界地圖檔案庫人體藝術-2.png`: Uncovers shared Tax ID `CY-884120` bridging `OPEX-704 ↔ ADV-912` and shell layering across `VGB`, `CYP`, and `LVA` into `Volkova Private Trust`.
3. **Internal Audit Forensics (`audit`)** — `高端合規指揮中心全景-3.png`: Reveals insider compliance override `RULE-AML-404` executed by `Victor Chen (ADM_VCHEN)`.

> _Note_: The responsive Investigation OS layout (`<= 1024px` viewport support) is designed for direct iframe embedding inside iStaging 360° VR hotspots. Public iStaging tour URLs can be added here once published.
