# Requirements Gap Register

Consolidates every gap found across this validation pass. All proposed changes are **recommendations for
owner approval** — none has been applied to any approved document.

## Severity key

**Critical** = blocks an MVP claim from being true as written. **High** = a real contradiction between
approved documents, or a significant missing specification on an MVP/High-priority item. **Medium** = a real
gap that should close before the relevant phase starts, but does not block anything today. **Low** = a
documentation-quality or completeness nit.

## Register

| Gap ID | Related requirement(s) | Description | Impact | Severity | Proposed change | Reason | Dependencies | Recommended phase | Owner approval required? |
|---|---|---|---|---|---|---|---|---|---|
| GAP-001 | `PRD-FR-057`, Workflow D, `MVP_SCOPE.md §1` | MVP-Critical FX-conversion requirement has no data source; Step 0.3 classifies all FX as Future Scope | Workflow D cannot be exercised end-to-end as its own example (PSX+XAUUSD+crypto) describes within MVP | **Critical** | Either (a) explicitly adopt user-uploaded FX-rate CSV as the MVP path for `PRD-FR-057`, or (b) narrow MVP's Workflow D to single-currency/CSV-substituted portfolios and move the multi-currency example to V1 | The MVP claim "Workflows A–E fully real end to end" is not supported as currently scoped | FX data source research (none exists) | 2/6 | **Yes** |
| GAP-002 | `FR-DV-02` (`docs/REQUIREMENTS.md`), `PRD-NFR-021`, `docs/TESTING_STRATEGY.md §3.2` | `FR-DV-02`'s AC states "3·SE"; the project's general MC tolerance policy sets k=4 | Phase 5 benchmark tests would be written against an inconsistent number depending on which document is followed | **High** | Change `FR-DV-02`'s AC to "within k·SE of BSM (k=4 per `docs/TESTING_STRATEGY.md §3.2`) over a parameter grid" | Removes a direct contradiction between two already-approved documents | None | 5 (before implementation) | **Yes** |
| GAP-003 | `FR-RK-01` (`docs/REQUIREMENTS.md`) | Cites "MATHEMATICAL_SPECIFICATION §5" for the VaR/ES convention; the convention is actually in §6 (§5 is Derivatives) | Minor — a reader following the citation lands on the wrong section | Medium | Correct the citation from §5 to §6 | Factual citation error | None | 0 (documentation fix, no phase dependency) | **Yes** (edits an approved document) |
| GAP-004 | `PRD-FR-048`, `MATHEMATICAL_SPECIFICATION.md §5`, `MODEL_VALIDATION.md §3` | No closed-form formula for any Greek; reference values exist for only 2 of 5 (Delta, Vega) | `PRD-FR-048` (MVP, High) cannot be marked `benchmarked` for Gamma/Theta/Rho | **High** | Add the three missing Greek formulas to `§5` and their reference values to `MODEL_VALIDATION.md §3`'s existing three cases (PROP-MATH-03) | Closes a real specification gap before Phase 5 | None (pure documentation/maths work) | 5 | **Yes** |
| GAP-005 | `PRD-FR-069`, `MATHEMATICAL_SPECIFICATION.md §6` | Student-t parametric VaR/ES required (V1) but no formula exists | Blocks `PRD-FR-069` implementation until closed | Medium | Add Student-t parametric VaR/ES formula (PROP-MATH-01) | Closes a specification gap ahead of the phase that needs it | None | 7 | **Yes** |
| GAP-006 | `MATHEMATICAL_SPECIFICATION.md §4` | Law of Large Numbers never explicitly named, though it is the theoretical basis for MC estimator consistency | Low — CLT is already named; LLN's absence is a completeness, not a correctness, issue | Low | Add one sentence naming LLN alongside the existing CLT citation (PROP-MATH-02) | Completes the explicitly-required topic list | None | 0 | **Yes** |
| GAP-007 | `FR-BT-03`, `PRD-FR-077` | "Data leakage" (a broader concept) is not named; only look-ahead/survivorship bias are | Low — the two named cases are the most common instances, but the broader concept is unaddressed | Low-Medium | Broaden wording to include "other forms of data leakage" (PROP-MATH-04) | Matches the explicitly-required topic list | None | 8 | **Yes** |
| GAP-008 | `PRD-FR-035`, `PRD-FR-036` | Both cite the same engineering dependency (`FR-SIM-01`); once path simulation exists, terminal-value is a subsumed special case | Risk of duplicated implementation effort or ambiguous test ownership | Medium | Either merge 035 into 036 as an explicit special case, or restate 035 as "harden the existing prototype" with its own narrower dependency | Removes a logical overlap between two MVP-Critical requirements | None | 4 | **Yes** |
| GAP-009 | `PRD-FR-005`, `docs/architecture/DATABASE_AND_PERSISTENCE_ARCHITECTURE.md §3` | No Workspace/Team entity exists in the persistence ER diagram | V1 team-workspace work has no data-model starting point | Medium | Add a Workspace entity (and its relation to User/Portfolio) to the ER diagram | Closes an architecture-support gap for an already-approved V1 requirement | None | 1 (design) / 13 (build) | **Yes** |
| GAP-010 | `PRD-FR-056`, `PRD-FR-059` | AC says "agree/match within tolerance" without naming the tolerance | Ambiguous, functionally equivalent to a rejected "accurate results" pattern | Medium | Replace with explicit "within k·SE (k=4)" wording, per `ACCEPTANCE_CRITERIA_CATALOG.md §1` | Removes vagueness; aligns with the project's own numerical-accuracy NFR | None | 6 | **Yes** |
| GAP-011 | `PRD-FR-008` | AC "returns correct results" is a rejected vague pattern | Not independently testable without further definition | Low-Medium | Replace per `ACCEPTANCE_CRITERIA_CATALOG.md §1`'s proposed wording | Removes vagueness | None | 2 | **Yes** |
| GAP-012 | `FR-PL-02` | "Requests never block > 1 s on compute" is an unlabelled, uncaveated performance number, inconsistent with the "proposed — requires benchmarking" discipline established in the product-layer NFRs | Minor inconsistency; could be mistaken for a committed SLA | Medium | Relabel as "(proposed — requires benchmarking)" or replace the hard number with a reference to ADR-017's threshold mechanism | Consistency with the project's own performance-claim discipline | ADR-017 (exists, Step 0.4) | 1/9 | **Yes** |
| GAP-013 | `PRD-FR-079…084`, `docs/product/USER_WORKFLOWS.md` | Workflows A–F carry no explicit MVP/V1/V2 tier label in the workflow document itself; visualization FRs are not explicitly linked to a workflow letter | A reader of `USER_WORKFLOWS.md` alone could miss that Workflow F is deferred, or which workflow a visualization FR supports | Medium | Add a one-line tier annotation to each workflow, and a "supports workflow X" line to each visualization/reporting/auditability FR | Improves traceability without changing any decision | None | 0 | **Yes** |
| GAP-014 | `PRD-FR-001…003`, `PRD-FR-091…096`, `PRODUCT_REQUIREMENTS_DOCUMENT.md §15` | Accounts/Auditability requirements are cross-cutting (not tied to one workflow) but this is not stated explicitly in §15's traceability section | Could be misread as an omission | Low | Add one line to §15 explicitly naming Accounts/Auditability as cross-cutting | Clarifies intentional design | None | 0 | **Yes** |
| GAP-015 | `PRODUCT_REQUIREMENTS_DOCUMENT.md` (structural) | Data/API/UI/security/testing implications are implicit in the "Dependencies"/"Acceptance criteria" columns rather than separate columns | Minor structural observation; no case found where this implicitness caused a real error beyond GAP-010/011 | Low | No change proposed — noted for awareness only | N/A | N/A | N/A | No |
| GAP-016 | `PRD-FR-073` | "A simple systematic strategy" has no defined representation shape | Not acceptance-testable until defined; V2, not urgent | Low | Define a strategy representation (DSL or fixed signal-type set) before Phase 8 design work begins | Makes the requirement testable | None | 8 (design) | **Yes** |
| GAP-017 | `PRD-FR-089` | No architecture component (scheduler) exists for recurring reports | V2; no architecture doc addresses recurring/cron jobs | Low | Add a scheduler component note to a future architecture revision ahead of V2 | Closes an architecture-support gap | None | 12+ (V2) | **Yes** |
| GAP-018 | `PRD-NFR-019` | "Sufficient to explain the result to a third party" has no checklist of what "sufficient" means | Ambiguous acceptance condition for report exports | Medium | Define an explicit field checklist (e.g., every `docs/DATA_DICTIONARY.md §6` run-record field) that a report must include | Makes the NFR testable | None | 11 | **Yes** |
| GAP-018a | Multiple NFRs (001, 002, 010, 013, 017, 023, 024) | Threshold exists but does not cross-reference the specific test tier in `TESTING_AND_VALIDATION_ARCHITECTURE.md §1` | Minor traceability gap only | Low | Add a one-line cross-reference to each | Improves traceability | None | 0 | **Yes** |
| GAP-019 | `PRD-NFR-005` | No stated advance-notice period for planned maintenance | Minor; R1-stage only | Low | Add a placeholder period (e.g., "≥24h"), marked proposed | Completes the NFR | None | 15 | **Yes** |
| GAP-020 | `PRD-FR-024` / data requirements | No PRD-FR explicitly tests timezone/DST correctness, despite `CANONICAL_DATA_MODEL.md §3.1`'s detailed asset-class DST rules | Risk that DST handling ships untested even though it's specified | Medium | Add an explicit timezone/DST correctness check to `PRD-FR-024`'s acceptance criteria or a new requirement | Ensures a specified behavior is actually verified | None | 2 | **Yes** |
| GAP-021 | Same as GAP-013 | (Merged into GAP-013; listed once there) | — | — | — | — | — | — |
| GAP-022 | Workflow A (`USER_WORKFLOWS.md`) | PSX/XAUUSD instruments are registry-visible but not data-usable in MVP; not stated explicitly in the workflow document | Minor — could confuse a reader into expecting real PSX/XAUUSD data in MVP Workflow A | Low | Add one sentence to Workflow A noting this explicitly | Prevents a false expectation | None | 0 | **Yes** |
| GAP-023 | `PRD-FR-063/064`, `MODEL_VALIDATION.md §3` | "Matches a worked textbook example" references an example not yet published in `MODEL_VALIDATION.md` (only BSM examples exist there) | Benchmark test cannot be written against a concrete, citable number yet | Medium | Add a worked historical VaR/ES example (with its source) to `MODEL_VALIDATION.md §3` | Makes the acceptance criterion concretely testable | None | 7 | **Yes** |

## Severity summary

| Severity | Count |
|---|---|
| Critical | 1 (GAP-001) |
| High | 2 (GAP-002, GAP-004) |
| Medium | 10 (GAP-003, 005, 008, 009, 010, 012, 018, 018a, 020, 023) |
| Low | 9 (GAP-006, 007, 011, 013, 014, 016, 017, 019, 022) |
| **Total** | **22 distinct gaps** (GAP-021 merged into GAP-013, GAP-015 is an observation with no action) |

## Mandatory MVP gaps vs. future enhancements

**Must be resolved before MVP can be truthfully described as "Workflows A–E fully real end to end"**: GAP-001
(Critical), GAP-002 (High, affects Phase 5 which is MVP-tier), GAP-004 (High, affects an MVP-High-priority
requirement), GAP-008, GAP-010, GAP-011, GAP-020 (Medium, all touch MVP-tier requirements directly).

**Future enhancements (safe to resolve later without affecting MVP truthfulness)**: GAP-003, 005, 006, 007,
009, 012, 013, 014, 016, 017, 018, 018a, 019, 022, 023 — each affects a V1/V2 requirement, a pure documentation
clarity item, or a non-blocking cross-reference.
