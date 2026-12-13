# Project-Defined AML Red Flag Indicators & FATF Reference Framework

> **Terminology & Compliance Scope Notice**:
> - **Project-Defined Indicator Codes (`R-14.1`, `R-14.2`, `R-14.3`)**: These codes are **PROJECT BLACKBOX internal AML Red Flag Indicator IDs** designed for this academic capstone, NOT official FATF Recommendation numbers (for reference, official FATF Recommendation 14 covers Money or Value Transfer Services). Each indicator explicitly cites the corresponding official FATF Recommendations (Rec. 10, 18, 19, 20, and 24) from the *FATF Recommendations (International Standards on Combating Money Laundering and the Financing of Terrorism & Proliferation)*, `https://www.fatf-gafi.org/en/publications/Fatfrecommendations/Fatf-recommendations.html` (accessed 2026-12-04).
> - **Jurisdiction Classification Assumption**: Classifying British Virgin Islands (`VGB`), Cyprus (`CYP`), and Latvia (`LVA`) under `:OffshoreSecrecyHaven` in this project's ontology is a **synthetic case-study modeling assumption** for demonstrating `rdfs:subClassOf` subsumption reasoning, and does **not** represent an official FATF black/grey-list designation.

## Indicator R-14.1 (Project-Defined): Dual-Account Disguise & Shared Tax Identification

**Regulatory Classification**: FATF Recommendation 10 (Customer Due Diligence) & Recommendation 20 (Reporting of Suspicious Transactions) — Typology: Split-Ledger Vendor Disguise

**Compliance Description**:
Financial institutions and compliance auditors must escalate transactions exhibiting split-ledger vendor disguise, wherein a single underlying counterparty operates multiple seemingly unrelated vendor accounts across distinct corporate expense categories (such as operational infrastructure, IT procurement, logistics, marketing, or strategic advisory). A primary forensic indicator of this typology is the discovery of an identical national or offshore tax identification number (Tax ID / TIN), corporate registration key, or cross-referenced general ledger voucher code shared across two or more nominally separate vendor accounts.

Under formal ontological entity resolution (`owl:hasKey` on `hasTaxId` yielding `owl:sameAs` equivalence), distinct vendor records sharing an identical Tax ID must be unified into a single economic actor for anti-money laundering (AML) exposure aggregation. Fragmenting high-value disbursements across dual accounts is a deliberate structuring technique designed to sever automated end-to-end payment tracing, evade single-vendor transaction velocity thresholds, and conceal the true link between originating clearing hubs and downstream offshore layering vehicles.

**Required Investigative Action**:
Immediately trigger formal entity resolution (`SAME_AS` unification) across all vendor accounts sharing a tax identification number or ledger voucher reference, aggregate total cross-account outflows, and trace all downstream transfers originating from any linked alias account.

---

## Indicator R-14.2 (Project-Defined): Multi-Jurisdiction Shell Layering & Offshore Secrecy Haven Subsumption

**Regulatory Classification**: References FATF Recommendation 19 (Higher-Risk Countries) & Recommendation 24 (Transparency and Beneficial Ownership of Legal Persons) — Typology: Multi-Jurisdiction Shell Layering (`OffshoreSecrecyHaven ⊑ HighRiskJurisdiction`, synthetic case-study ontology assumption)

**Compliance Description**:
Complex cross-border money laundering schemes frequently route illicit or misappropriated funds through a network of newly incorporated or non-operational shell companies domiciled in offshore financial centers characterized by corporate opacity, nominee directorships, and beneficial ownership secrecy. In accordance with semantic AML risk taxonomy (`OffshoreSecrecyHaven rdfs:subClassOf HighRiskJurisdiction`), any legal entity registered in an offshore secrecy haven—including but not limited to the British Virgin Islands (`VGB`), Cyprus (`CYP`), and Latvia (`LVA`)—automatically inherits `HighRiskJurisdiction` regulatory status via ontological subsumption, regardless of whether the raw transaction record explicitly carries a high-risk string flag.

When funds are partitioned across multiple shell companies spanning distinct offshore secrecy havens (Layer 1) and subsequently reconverged into a single private beneficiary trust or offshore holding structure (Layer 2), the pattern constitutes textbook multi-jurisdiction layering intended to obscure the identity of the Ultimate Beneficial Owner (UBO).

**Required Investigative Action**:
Execute transitive jurisdiction subsumption (`OffshoreSecrecyHaven ⊑ HighRiskJurisdiction`) across all shell company registration links, flag every impacted shell entity and receiving trust as high risk, and pierce the corporate veil to identify the natural person holding ultimate beneficial ownership (`BENEFICIAL_OWNER_OF`).

---

## Indicator R-14.3 (Project-Defined): Privileged Insider Compliance Override & Whitelist Exemption

**Regulatory Classification**: References FATF Recommendation 18 (Internal Controls and Foreign Branches and Subsidiaries) — Typology: Privileged Insider Collusion & AML Rule Suppression

**Compliance Description**:
Automated transaction monitoring systems (TMS) and sanctions screening filters rely on strict segregation of duties and tamper-evident audit trails. A critical red flag of internal collusion arises when a privileged internal account—such as a Compliance Audit administrator or risk operations officer—manually applies a compliance rule exemption, threshold suppression, or vendor whitelist override (e.g., bypassing `RULE-AML-404`) on specific external vendor accounts without dual-control committee approval or documented business justification.

Suspicion is heightened exponentially when such whitelist exemptions occur during off-hours or within a short temporal window (e.g., 12 to 48 hours) immediately preceding unusually large cross-border disbursements, or when the same privileged insider simultaneously exempts multiple vendor accounts later proven to be aliases of the same underlying entity. Internal overrides effectively blind automated monitoring controls and represent a severe governance breach requiring immediate forensic containment.

**Required Investigative Action**:
Correlate all privileged internal account exemption logs (`EXEMPTED_RULE`) against subsequent disbursement timestamps and resolved vendor aliases, freeze affected payment rails, revoke the insider's administrative credentials, and file an urgent Suspicious Activity Report (SAR) documenting both the external UBO and the internal facilitator.
