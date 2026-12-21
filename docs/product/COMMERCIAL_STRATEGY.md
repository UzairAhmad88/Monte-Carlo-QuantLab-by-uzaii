# Commercial Strategy and Regulatory/Data Boundaries

## 1. Purpose and scope

This document covers (a) commercial/monetization positioning (Task 6) and (b) product-level requirements
relating to financial-data and regulatory boundaries (Task 7). It does **not** repeat the detailed licensing
evidence already gathered in `docs/PHASE_0_FEASIBILITY.md §5` or the posture already decided in ADR-008
(`docs/DECISIONS.md`) and the risk entries in `docs/RISK_REGISTER.md` (R-01, R-02, R-03, R-14) — it cites them
and adds the commercial and product-facing requirements that follow from them.

**No market size, revenue projection, or customer count is claimed anywhere in this document.** Every
monetization conclusion below is marked as either an evidence-based constraint (what a vendor's terms or an
existing ADR actually require) or a hypothesis requiring owner validation.

## 2. Candidate monetization models (evaluated)

| Model | Description | Fit for Monte Carlo QuantLab | Status |
|---|---|---|---|
| Individual subscription | A single researcher pays a recurring fee for personal use | Good fit for personas P1/P3; matches the MVP's single-user design | **Recommended for initial launch** |
| Professional subscription | Higher tier with licensed real data, portfolio/risk tooling, export | Good fit for persona P2; the clearest "willingness to pay" segment identified in `docs/product/TARGET_USERS_AND_PERSONAS.md` | **Recommended for initial launch**, as a second tier above Individual |
| Research workspace (single user, broader feature set) | A middle tier between Individual and Team | Plausible, but risks fragmenting an already-small initial tier structure before any usage data exists | Hypothesis — defer until Individual/Professional usage is observed |
| Team workspace | Multiple users sharing portfolios/reports under one account | Matches persona P4's organizational use, and `docs/product/MVP_SCOPE.md` V1 scope (PRD-FR-005) | Plan for V1, not MVP — team features (roles, shared workspaces) are explicitly deferred past MVP |
| Enterprise licensing | Custom contract, SSO, dedicated support, possibly on-prem/VPC | Plausible for a desk-level or fund-level buyer (persona P4's employer) | V2/Future — requires sales/support infrastructure the project does not yet have; premature before MVP validation |
| API access | Programmatic access to the simulation/pricing engine | Plausible differentiator (fits the "independent, correct engine" positioning), but **no engineering requirement exists for it yet** (`docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md §16`) | V2/Future — recorded as an open design gap, not assumed |
| Usage-based simulation limits | Pay per path-count/job, or tiered monthly simulation budgets | A credible lever for managing compute cost (ties to NFR-008 scalability) without requiring team/enterprise features | Plausible **complement** to Individual/Professional tiers, not a replacement |
| Premium analytics | Gate advanced models (American/Asian/barrier options, backtesting) behind a higher tier | Aligns naturally with the MVP/V1/V2 feature tiering already defined | Plausible **complement**, applied at the V1/V2 boundary |

## 3. Recommendation for the initial business model

**Recommended**: a two-tier **subscription model** (Individual, Professional) at MVP/R1, with a **usage-based
simulation budget** inside each tier (a monthly path-count or job-count allowance, consistent with the resource
limits already required by `PRD-FR-043`/`PRD-FR-044`) rather than unlimited usage. Team workspaces, enterprise
licensing, and API access are **not** part of the initial model — they are V1/V2 additions once the core
product has been validated with individual and professional users.

**Reasoning**:
1. The MVP is explicitly scoped as single-user (`docs/product/MVP_SCOPE.md`); monetizing around that scope
   avoids building commercial infrastructure (billing per seat, team roles) ahead of the engineering that would
   support it.
2. A usage-based component is a *natural* fit, not an add-on: the platform's own architecture already requires
   job/resource limits (ADR-009, `PRD-FR-043/044`) for operational reasons, so exposing a usage tier to users is
   mostly a pricing decision on top of a control that must exist anyway.
3. Premium analytics gating (American/Asian/barrier pricing, backtesting) maps directly onto the MVP/V1/V2
   feature boundary already justified on engineering grounds — it is not an arbitrary commercial cut.
4. Enterprise/API access are deferred because they would require commitments (SLAs, dedicated support,
   contractual terms) this project cannot responsibly make before the core product is proven and before data
   licensing (below) is resolved.

**This recommendation is a hypothesis for the owner to approve, adjust, or reject** — it is not a claim that
this is the only viable model, and no pricing figures are proposed, since no market validation exists yet.

## 4. Features requiring additional licensing, infrastructure, support, or regulatory review

| Feature | Requires |
|---|---|
| Licensed PSX/XAUUSD data display (`PRD-FR-017/018`) | Signed vendor licence(s); see `docs/PHASE_0_FEASIBILITY.md §5`, ADR-008 |
| Any export containing raw vendor data (`PRD-FR-087`) | Licence terms must explicitly permit redistribution/export, not just display |
| Team workspaces (`PRD-FR-005`) | Additional engineering (roles, scoped sharing) plus a support/billing model for multi-seat accounts |
| Enterprise SSO (`PRD-FR-006`) | Engineering for OIDC integration; likely a support/contract commitment beyond self-serve |
| BYO vendor API keys (`PRD-FR-022`) | Secure key storage infrastructure (NFR-012) before this ships at all |
| Scheduled/recurring reports (`PRD-FR-089`) | Background job infrastructure beyond the MVP's synchronous/async split |
| Any feature positioned as suitable for regulated financial advice | **Out of scope entirely** per ADR-005 and the positioning in `docs/product/PRODUCT_VISION.md §3` — this is not merely a licensing question but a product-boundary decision already made |

## 5. Financial data and regulatory boundaries (Task 7)

This section states **product-level requirements**; it does not re-derive the licensing evidence
(`docs/PHASE_0_FEASIBILITY.md §5`) or restate ADR-008's decision — it translates that decision into what the
product must do.

| Area | Product requirement | Source |
|---|---|---|
| Market-data licensing | No data source is used for display to a user beyond the owner's own account until a recorded licence (or confirmed free/permitted use) exists | ADR-008; `PRD-FR-009/017/018` |
| Exchange data redistribution | Exported reports never include raw vendor data beyond what the specific licence permits; derived analytics (e.g., a computed VaR number) are treated separately from raw series | ADR-008; `PRD-FR-087` |
| Provider terms | Each adapter records which provider terms govern it; a provider-terms change is a tracked event, not a silent continuation | `docs/DATA_DICTIONARY.md §3` (`licence_id`) |
| Delayed vs. real-time data | Every series states whether it is live, delayed, historical, synthetic, or user-supplied (`data_kind`); nothing is presented as real-time unless it genuinely is | ADR-003; `PRD-FR-016` |
| Financial research vs. investment advice | The product is positioned, and every report is labelled, as research output — never as a recommendation or guaranteed forecast | ADR-005; `PRD-FR-090`; `docs/product/PRODUCT_VISION.md §3` |
| User-facing disclaimers | A disclaimer appears on every exported report and in the application's general UI footer/about area | `PRD-FR-090` |
| Data provenance | No series is shown anywhere without provider, `data_kind`, and retrieval time | `PRD-FR-016` |
| Data retention | A documented retention and deletion policy exists before any external user's data is stored; **the specific retention period is an open owner/legal decision, not set here** | NFR-014 |
| Privacy | User data isolated per account; never used to train models or shared across users without explicit consent | NFR-013 |
| Auditability | Every run, data-quality decision, and licence-driven block is logged and attributable | `PRD-FR-091…096` |

### Questions requiring professional legal or regulatory review before commercial launch (not answered here)

1. Whether displaying PSX data under a signed licence, to paying subscribers outside Pakistan, has any
   additional cross-border regulatory implication beyond the commercial licence itself.
2. Whether offering risk/VaR/ES outputs to a paying user, without further disclaimer language a lawyer has
   reviewed, could be construed as investment advice in any jurisdiction the product is sold into.
3. Whether a usage-based or subscription billing model has any tax/consumer-protection implications specific
   to the jurisdictions of first launch.
4. Whether storing user-uploaded financial data (which may itself be someone else's licensed data, per the
   upload attestation in `PRD-FR-013`) creates any liability the attestation does not fully address.
5. Whether BYO vendor API keys (if built, V2) create any liability for the platform if a user's own vendor
   terms are violated through platform use.

**No claim of legal compliance is made anywhere in this document.** These are open questions for counsel, not
resolved positions.

## 6. Consistency check against existing risk register

Cross-checked against `docs/RISK_REGISTER.md`: R-01 (PSX licensing), R-02 (vendor terms), R-03 (LBMA), R-14
(regulatory perception as advice) are all already tracked there with an owner and mitigation. This document
adds no new risk that contradicts those entries; §4 and §5 above are the commercial/product-requirement
expression of the same risks, not a second, divergent risk assessment.

## 7. Data retention — open item

A specific retention period (e.g., "user data deleted N days after account closure") is **not set in this
document**. It is flagged as an owner decision requiring input from whichever jurisdiction's data-protection
norms apply to the platform's first users, and from counsel per §5's open questions. `docs/SECURITY_POLICY.md`
already names this as a Phase 13/15 engineering gate; this section confirms it is also a pre-launch commercial
and legal gate, not purely a technical one.

## 8. Open gap disclosed (not resolved here)

"API access" (§2) is listed as a plausible monetization lever but has **no corresponding functional
requirement** in `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md` as of this document. This is recorded
explicitly as an open design gap for V2/Future, not silently assumed to already be scoped.
