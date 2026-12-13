# Protégé / HermiT OWL 2 DL Verification Guide & Architectural Boundary

## 1. Architectural Boundary: Design-Time OWL Reasoning vs. Runtime Cypher Materialization

To maintain strict technical transparency:

- **Design-Time Formal Ontology Verification (`ontology/blackbox_aml.ttl`)**:
  The OWL 2 DL axioms (`owl:hasKey`, `rdfs:subClassOf`, `owl:equivalentClass`, `owl:disjointWith`, `owl:inverseOf`) and all 19 `PROJECT_BLACKBOX` case individuals (Chains A, B, and C) plus 3 case-assumption jurisdictions (`VGB`, `CYP`, `LVA`) are formalized in `ontology/blackbox_aml.ttl` and verified offline in **Protégé** using the **HermiT** reasoner.
- **Runtime Execution (`backend/app/routers/graph.py`)**:
  Neo4j does **not** invoke HermiT at request time. Instead, the FastAPI backend materializes the verified OWL 2 DL rules as deterministic Cypher queries:
  - `POST /api/ontology/resolve-sameas` → materializes `owl:hasKey (:hasTaxId)` as `[:SAME_AS {rule: "owl:hasKey(hasTaxId)"}]`.
  - `POST /api/ontology/infer-subclass` → materializes `OffshoreSecrecyHaven ⊑ HighRiskJurisdiction` as `[:INFERRED_HIGH_RISK {inferredBy: "RDFS_SUBCLASS_OF"}]`.

## 2. Reproducible Protégé + HermiT Verification Steps

1. Open **Protégé 5.6+** and select `File → Open...` → choose `ontology/blackbox_aml.ttl`.
2. Select `Reasoner → HermiT` and click `Reasoner → Start reasoner`.
3. Verify zero ontology inconsistencies in the Protégé log.
4. **Verify Rule 1 (`owl:hasKey (:hasTaxId)` → `owl:sameAs`)**:
   - Inspect individual `OPEX-704` → under *Property assertions / Same Individual As*, confirm `ADV-912` is inferred (`hasTaxId = "CY-884120"`).
   - Inspect `IT-409` → confirm `MKT-815` is inferred (`hasTaxId = "VG-551092"`).
   - Inspect `LOG-202` → confirm `CON-667` is inferred (`hasTaxId = "LV-903418"`).
5. **Verify Rule 2 (`rdfs:subClassOf` + `owl:equivalentClass` → `:HighRiskShellEntity`)**:
   - Inspect class `:HighRiskJurisdiction` → confirm `VGB`, `CYP`, `LVA` appear as inferred instances.
   - Inspect defined class `:HighRiskShellEntity` → confirm all 5 shell companies (`SHELL_AEGIS`, `SHELL_VALKYRIE`, `SHELL_BALTIC_STAR`, `SHELL_VALKYRIE_NORDICS`, `SHELL_BALTIC_CREST`) are inferred as members.
6. **Verify Rule 4 (`owl:inverseOf`)**:
   - Inspect `TRUST_VOLKOVA` → confirm `:hasBeneficialOwner :PER_VOLKOVA` is inferred.
7. Save screenshots of the inferred class/individual views into this directory (`ontology/protege_evidence/`).
