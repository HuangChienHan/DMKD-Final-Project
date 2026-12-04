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
2. **Formal Ontology & Semantic Reasoning Layer (`OWL 2 / Protégé`)**
   Enforces formal domain axioms including `owl:sameAs` entity resolution across split corporate vendor ledgers (e.g., unifying disguised accounts sharing tax identifiers) and `rdfs:subClassOf` subsumption inference (`OffshoreSecrecyHaven` $\sqsubseteq$ `HighRiskJurisdiction`).
3. **Graph Machine Learning Layer (`NetworkX + Louvain`)**
   Computes structural risk metrics across the transaction network—specifically Normalized Betweenness Centrality (`betweennessScore`) to pinpoint financial chokepoints and Louvain Modularity (`communityId`) to isolate collusive syndicates.
4. **Agentic Intelligence & GraphRAG Layer (`FastAPI + Google Gemini`)**
   Combines vector retrieval over FATF AML recommendations with multi-hop Cypher graph traversal (`neo4j-graphrag` + `gemini-2.5-flash`), alongside an **Autonomous Graph Agent** capable of wave-based isomorphic pattern scanning across the entire database.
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
│   └── figures/                     # System architecture & analytical charts
├── ontology/
│   └── protege_evidence/            # OWL 2 ontology files (.owl/.ttl) & Protégé reasoner screenshots
├── data/
│   ├── raw/                         # FinCEN background datasets & Neo4j dumps (ignored in Git)
│   ├── knowledge_base/              # FATF AML regulation markdown/JSON corpus
│   └── cypher/                      # Deterministic Cypher ingestion, constraints & index scripts
├── scripts/
│   └── verify_env.py                # End-to-end environment, Neo4j/APOC & Gemini API diagnostic tool
├── evaluation/
│   └── results/                     # Traditional Vector RAG vs. GraphRAG benchmark outputs
├── backend/
│   ├── requirements.txt             # Python backend & data-science dependencies
│   └── app/
│       ├── routers/                 # FastAPI REST endpoints (/graph, /ontology, /agent, /ml)
│       └── services/                # Neo4j driver, OWL inference, GraphRAG & Autonomous Agent logic
├── frontend/                        # Interactive Cytoscape.js investigation dashboard
└── assets_vr/
    ├── panoramas/                   # 360° equirectangular VR room scenes
    ├── clues_en/                    # English forensic artifacts & ledger vouchers for VR rooms
    └── icons/                       # Custom UI & VR hotspot markers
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

## Formal Ontology & Semantic Reasoning (Protégé)

> _Placeholder — Phase 1/2 Deliverable_  
> Formal OWL 2 class hierarchies, object properties, SWRL / `owl:sameAs` unification axioms, and Pellet/HermiT reasoner verification screenshots from **Protégé** will be documented here (`ontology/protege_evidence/`).

---

## Graph Machine Learning Analytics

> _Placeholder — Phase 2/3 Deliverable_  
> Methodology and quantitative results for **Normalized Betweenness Centrality** chokepoint ranking and **Louvain Community Detection** across the hybrid FinCEN + synthetic laundering graph will be documented here.

---

## Benchmark: Traditional Vector RAG vs. Ontology-Enhanced GraphRAG

> _Placeholder — Phase 4 Deliverable_  
> Comparative evaluation metrics (Multi-hop Accuracy, Hallucination Rate, UBO Attribution Recall, and Path-Termination Honesty) comparing `traditional_rag_chunks_index` against `fatf_regulation_index` + Cypher graph traversal will be published in `evaluation/results/`.

---

## Immersive 360° VR Forensic Tour (iStaging)

> _Placeholder — Phase 5 Deliverable_  
> Live **iStaging 360° Virtual Forensic Room** links (`Command Center`, `Offshore Clearing Vault`, and `Internal Compliance Audit Office`) and interactive clue walkthrough instructions will be linked here.
