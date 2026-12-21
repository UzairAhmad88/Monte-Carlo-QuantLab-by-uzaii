# Phase 0 — Step 0.5: PRD and Technical Requirements Validation

| Field | Value |
|---|---|
| Scope | Requirements validation and traceability only. No application code, dependencies, database, environment config, or Git state changed. |
| Date | 2026-12-21 |
| Documents inspected | 32 of 32 requested — **none missing** (verified by direct path check before any analysis began) |

## 1. Executive summary

Every one of `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md`'s 96 functional requirements and
`docs/product/NON_FUNCTIONAL_REQUIREMENTS.md`'s 25 non-functional requirements was individually inspected
against the engineering requirements, mathematical specification, Step 0.3 market-data research, and Step 0.4
architecture. **22 distinct gaps were found** (1 Critical, 2 High, 10 Medium, 9 Low), consolidated in
`docs/requirements/REQUIREMENTS_GAP_REGISTER.md`. The single Critical finding is that `PRD-FR-057` (MVP,
Critical — multi-currency FX conversion) has **no data source at all** in the current MVP strategy, which
Step 0.3 explicitly classified FX as "Future Scope" — meaning Workflow D's own worked example (a PSX+XAUUSD+
crypto portfolio) cannot be exercised end-to-end exactly as described within the MVP as currently scoped. The
two High findings are a direct numeric contradiction between an already-approved engineering requirement
(`FR-DV-02`: "3·SE") and the already-approved general Monte Carlo tolerance policy (`docs/TESTING_STRATEGY.md
§3.2`: k=4), and an incomplete closed-form/benchmark specification for three of the five Greeks
`PRD-FR-048` requires. No requirement was rewritten in this pass — every finding is a proposed, separately
recorded change awaiting owner approval, per this step's explicit instruction.

## 2. Documents inspected (full list, with result)

All 32 documents named in this step's instructions were located at the path named, with no invented filename:
8 product documents, 7 market-data documents, 12 architecture documents, 2 prior audits (Step 0.1, Step 0.3)
plus the Step 0.4 architecture audit, `docs/DECISIONS.md`, `docs/PROJECT_TRACKER.md`, and `docs/RISK_
REGISTER.md`. **Zero missing documents to report.**

## 3. Functional requirements findings

Full detail in `docs/requirements/FUNCTIONAL_REQUIREMENTS_AUDIT.md`. Summary: 85 of 96 requirements validated
with no finding; 8 found ambiguous/overlapping/infeasible/under-specified at the requirement level (§2 there);
1 cross-document contradiction found (`FR-DV-02` vs. `TESTING_STRATEGY.md §3.2`); 2 architecture-support gaps
found (`PRD-FR-005` team workspace; `PRD-FR-089` scheduled reports). **No duplicated requirement was found
beyond the PRD-FR-035/036 overlap**, and **no unnecessary scope was found** — every MVP-tier requirement
supports at least one of Workflows A–E.

## 4. NFR findings

Full detail in `docs/requirements/NON_FUNCTIONAL_REQUIREMENTS_AUDIT.md`. All 25 product-layer NFRs were
checked against the five-point completeness test (metric/method/threshold/environment/stage). **No invented
threshold was found anywhere** — every NFR that needs a number either has one with a cited source or is
explicitly marked "(proposed — requires benchmarking)," confirming this project's existing discipline rather
than finding a violation of it. The gaps found (GAP-018, GAP-018a, GAP-019) are missing cross-references to
existing test infrastructure and one unstated notice period — none invent or omit a genuinely needed number.

## 5. Mathematical and financial requirements findings

Full detail in `docs/requirements/MATHEMATICAL_AND_FINANCIAL_REQUIREMENTS.md`. Of the full topic list this
step's instructions required (probability/statistics, stochastic processes, Monte Carlo, derivatives,
portfolio/risk, research/backtesting), **all topics are covered except four specific, narrow gaps**: Student-t
parametric VaR/ES (needed by `PRD-FR-069`), the Law of Large Numbers (never explicitly named, though used),
complete closed-form Greeks (Gamma/Theta/Rho missing), and "data leakage" as a concept broader than look-
ahead/survivorship bias. Four proposed additions (`PROP-MATH-01…04`) are recorded for owner approval, **not
inserted into any approved document.**

## 6. Data requirements findings

Full detail in `docs/requirements/DATA_REQUIREMENTS_TRACEABILITY.md`. Every item this step's instructions
listed (instrument/provider/dataset identity, data status, timestamp/timezone, frequency, currency, OHLCV
integrity, missing/duplicate observations, corporate actions, provenance, quality status, licensing
restrictions, user-uploaded/synthetic labelling) is specified and **consistently** specified between
`docs/DATA_DICTIONARY.md` and the Step 0.3 market-data documents — no drift found between the two document
sets. The live/delayed/historical/synthetic/user-supplied distinction (`data_kind`) is confirmed identical in
both places. **Commercial restrictions are confirmed enforceable at the application layer** (the repository/
service layer, per `docs/architecture/SECURITY_ARCHITECTURE.md §9`), not merely described in documentation —
directly verified against this step's explicit instruction to check for that, not merely assume it.

## 7. Traceability results

Full matrix in `docs/requirements/REQUIREMENTS_TRACEABILITY_MATRIX.md`. All 41 MVP-tier requirements are
traced individually (persona → workflow → NFR → architecture component → UI area → test method → phase); the
55 V1/V2/Future requirements are traced by category, stated explicitly as a scoped trace, not a row-by-row
one. **This report does not claim complete, unqualified traceability**: two mapping gaps are disclosed
(visualization/auditability requirements are not explicitly linked to a workflow letter in their source
document, and `PRD-FR-057`'s chain is necessarily incomplete because its dependency does not exist). No
requirement was found with zero traceable test method except `PRD-FR-057` for the stated reason. No test tier
was found without a corresponding requirement. No architecture component was found without a corresponding
requirement.

## 8. MVP workflow assessment

Full detail in `docs/requirements/MVP_WORKFLOW_VALIDATION.md`, all eight checks run against Workflows A–E (and
F, for completeness, confirmed correctly excluded). **Workflow D is the one workflow this validation
recommends reducing or clarifying** — its own worked example (a genuinely multi-currency portfolio) cannot be
delivered end-to-end in the MVP as currently scoped, because no FX data source exists. Workflows A, B, C, E
are confirmed ready at the requirements/design level (B and C each carry one design-completeness gap — the
035/036 overlap and the incomplete Greeks set, respectively — but neither blocks the workflow's core claim).

## 9. Acceptance criteria assessment

Full catalog in `docs/requirements/ACCEPTANCE_CRITERIA_CATALOG.md`. A literal search for the four named
anti-pattern phrases ("works correctly," "fast performance," "professional interface," "accurate results")
found **zero exact matches**, but three criteria (`PRD-FR-008, 056, 059`) use functionally equivalent vague
language and are flagged with proposed, measurable replacements. Every Monte Carlo acceptance criterion
correctly accounts for sampling error rather than demanding exact equality — confirmed project-wide, with the
one caveat that three criteria account for sampling error *without naming the specific multiplier* (a
narrower, less severe issue than ignoring sampling error altogether).

## 10. Requirements gaps

22 distinct gaps, fully detailed with ID, related requirements, description, impact, severity, proposed
change, reason, dependencies, recommended phase, and an explicit owner-approval flag, in
`docs/requirements/REQUIREMENTS_GAP_REGISTER.md`. Mandatory-for-MVP-truthfulness gaps and safe-to-defer
gaps are explicitly separated in that document's final section.

## 11. Proposed PRD changes

All proposed changes are recorded in the gap register and, for the four mathematical additions, in
`docs/requirements/MATHEMATICAL_AND_FINANCIAL_REQUIREMENTS.md §2`. **None has been applied.** The clearest
candidates for quick, low-risk approval are the pure-documentation fixes with no engineering dependency
(GAP-003, GAP-006, GAP-012, GAP-013, GAP-014, GAP-022) — each is a citation fix, a labelling addition, or a
wording broadening with zero implementation cost.

## 12. Implementation dependencies

Full phase-by-phase gate in `docs/requirements/REQUIREMENTS_IMPLEMENTATION_MAPPING.md`. The only gap that
blocks engineering work *before* its phase begins in a load-bearing way is GAP-002 (Phase 5 benchmark-test
correctness) and GAP-004 (Phase 14 sign-off of `PRD-FR-048`). GAP-001 blocks only the FX-specific portion of
Phase 6, not Phase 6 as a whole. No gap found in this validation adds a new external-commercial-approval,
legal-review, or performance-benchmarking dependency beyond what Steps 0.2–0.4 already identified.

## 13. Quality-control results

| Check | Result |
|---|---|
| All 10 requested `docs/requirements/*` files exist, plus the audit | Confirmed (§19 below) |
| Every referenced requirement ID exists or is explicitly marked proposed | Confirmed — every `PRD-FR-xxx`/`FR-xxx`/`NFR-xxx`/`ADR-xxx` cited was checked against the source document read in this pass; every new id introduced (`PROP-MATH-01…04`, `GAP-001…023`) is clearly marked proposed, not inserted into an approved document |
| Traceability matrix mappings verified | Verified by direct cross-reading of each cited document, not assumed; two intentional scope limitations disclosed (§7) |
| Cross-references checked | Every `docs/...` path cited across the 10 new documents was checked against the confirmed-present file list (§2) |
| Acceptance criteria checked for testability | Confirmed in `ACCEPTANCE_CRITERIA_CATALOG.md §5`: 96/96 testable in principle; 93/96 fully specific/measurable/unambiguous as written |
| Mathematical requirements checked for omissions | Confirmed in `MATHEMATICAL_AND_FINANCIAL_REQUIREMENTS.md §1`; four omissions found and proposed, not silently inserted |
| MVP scope checked for accidental inclusion of deferred features | Confirmed clean — no V1/V2/Future requirement was found mislabelled as MVP, and no MVP requirement was found that actually belongs in a later tier |
| No requirement contradicts data licensing restrictions | Confirmed — every licensing-sensitive requirement (`PRD-FR-009, 017, 018, 022, 087`) is consistent with `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md`, and enforcement is at the application layer, not documentation-only (§6 above) |
| No architecture component described as implemented unless verified | Confirmed — every reference to an architecture component in the 10 new documents is phrased as "specified"/"proposed," never "implemented," consistent with the Step 0.4 audit's own verified-vs-proposed distinction |
| No application code changed | Confirmed by file-hash comparison (§19) |
| No dependency installed | Confirmed — no package-manager command was run during this step |
| No environment configuration changed | Confirmed — `.env` still does not exist |
| No database migration created | Confirmed — no migration file or model class was created |
| No Git initialization or commit occurred | Confirmed — `git status` still reports "not a git repository" |

## 14. Unresolved owner decisions

1. Approve or reject each of the 22 gap-register entries and their proposed changes.
2. Specifically decide GAP-001's fork: narrow MVP's Workflow D, or adopt user-uploaded FX-rate CSV as its MVP
   path — this is the one decision that changes what the MVP can truthfully be said to deliver.
3. Approve or reject the four proposed mathematical additions (`PROP-MATH-01…04`).
4. Everything already unresolved from Steps 0.1–0.4 remains unresolved and is not re-litigated here.

## 15. Recommended next step

Owner review of the gap register, with priority attention to GAP-001 (Critical) and GAP-002/GAP-004 (High),
since GAP-002 affects how Phase 5's tests must be written and GAP-004 affects whether `PRD-FR-048` can
honestly be marked `benchmarked` at Phase 14. Subject to that review, Phase 0 Step 0.6 (per the existing phase
plan) is the logical next step — **not started**, per this step's instructions.

## 16. Documents created

10 files under `docs/requirements/` (`REQUIREMENTS_VALIDATION_REPORT.md`, `FUNCTIONAL_REQUIREMENTS_AUDIT.md`,
`NON_FUNCTIONAL_REQUIREMENTS_AUDIT.md`, `MATHEMATICAL_AND_FINANCIAL_REQUIREMENTS.md`,
`DATA_REQUIREMENTS_TRACEABILITY.md`, `REQUIREMENTS_TRACEABILITY_MATRIX.md`, `MVP_WORKFLOW_VALIDATION.md`,
`ACCEPTANCE_CRITERIA_CATALOG.md`, `REQUIREMENTS_GAP_REGISTER.md`, `REQUIREMENTS_IMPLEMENTATION_MAPPING.md`)
plus this audit. **No existing document was modified** — the approved PRD, NFRs, architecture documents, and
every prior audit are preserved exactly as written.

## 17. Distinguishing verified facts, recommendations, and proposed changes

Every finding above is one of three kinds, kept distinct throughout this step's documents: a **verified
fact** (e.g., "FR-DV-02 states 3·SE; TESTING_STRATEGY.md §3.2 states k=4" — both confirmed by direct reading),
a **recommendation** (e.g., "remain in MVP as scoped"), or a **proposed change** (e.g., the exact replacement
text for an acceptance criterion). No proposed change is stated as if it were already approved.

## 18. Classification of findings (severity, per the gap register)

| Severity | Count | Examples |
|---|---|---|
| Critical | 1 | GAP-001 |
| High | 2 | GAP-002, GAP-004 |
| Medium | 10 | GAP-003, 005, 008, 009, 010, 012, 018, 018a, 020, 023 |
| Low | 9 | GAP-006, 007, 011, 013, 014, 016, 017, 019, 022 |

## 19. File-level verification (no application code changed)

A fresh SHA-256 hash of every file under `apps/`, `packages/`, `tests/`, plus `pyproject.toml`,
`docker-compose.yml`, `.env.example`, `.gitignore` (the same 61-file set verified in Steps 0.1 and 0.4) was
taken at the start and end of this step: **identical, no change.** `git status` still reports no repository.
No `.env` file exists. The directory listing used for §2's "32 of 32 present" check is itself evidence this
step touched only `docs/requirements/` and this audit file.

## 20. Final note on scope discipline

This step, like Steps 0.1–0.4, implemented nothing. Every number, formula, and architectural claim this report
and its supporting documents rely on was either read directly from an already-approved document in this
session, or is explicitly marked as a proposal awaiting approval. Where this validation disagreed with an
existing document (GAP-002, GAP-003), that disagreement is stated as a finding with evidence, not silently
corrected.

**STOP. Awaiting project-owner review before Phase 0 Step 0.6.**
