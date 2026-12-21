# Phase Acceptance Gates

Formal entry/exit gate for each of the 16 phases, extending `docs/MASTER_ROADMAP.md` (deliverables) and
`docs/architecture/ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md` (build order) with explicit, checkable gate
fields. **A later phase's requirement is never made mandatory in an earlier phase unless a genuine dependency
exists** — each "Entry conditions" row states exactly which prior gate(s) must be exited, and nothing else.

## Phase 0 — Product discovery and feasibility

| Field | Content |
|---|---|
| Entry conditions | None (first phase) |
| Required implementation | None — documentation only |
| Required tests | None |
| Required documentation | Feasibility report, PRD, requirements, architecture, risk register, acceptance-criteria framework (this document set) |
| Security requirements | None yet (no code exists) |
| Evidence | All Step 0.1–0.6 documents, each internally quality-controlled |
| Blocking defects | None (documentation cannot have a "defect" in the code sense; a documentation gap is tracked as a GAP, not a blocking defect) |
| Exit criteria | Owner approves the consolidated Phase 0 output (scope, ADRs 006–021, the 22 requirements gaps, the 54-risk register, and this acceptance framework) |
| Owner approval | **Required, not yet given** |

## Phase 1 — Architecture and engineering foundation

| Field | Content |
|---|---|
| Entry conditions | Phase 0 exit (owner approval of scope/architecture) |
| Required implementation | Git initialization (owner-authorized); `src/quantlab` namespace (ADR-007); dependency lock files (ADR-013); import-boundary CI rule (ADR-014); fixed frontend build; config fail-fast on insecure defaults; `plotly.js` removed |
| Required tests | AC-REPO-01, AC-REPO-02, AC-DEP-01, AC-DEP-02, AC-ENGINE-01 |
| Required documentation | Updated `docs/PROJECT_TRACKER.md` reflecting closure of F-02, F-03, F-04, F-05, F-10, F-11, F-12, F-15 |
| Security requirements | AC-SEC-01 (zero critical/high dependency findings) |
| Evidence | CI logs for every test above; a clean-clone build log |
| Blocking defects | RISK-ARCH-03, RISK-ARCH-04 (both currently active, confirmed) must be closed before this gate exits |
| Exit criteria | All required tests pass in CI on a clean clone; `git status` shows a real repository with the foundation committed |
| Owner approval | Required |

## Phase 2 — Market-data infrastructure

| Field | Content |
|---|---|
| Entry conditions | Phase 1 exit |
| Required implementation | Instrument registry; CSV/synthetic ingestion; one real adapter (Binance, internal-only per ADR-008); normalization + validation services; the NaN-defect fix |
| Required tests | AC-INGEST-01, AC-OHLCV-01 (AC-DQ-01…14 from `DATA_QUALITY_ACCEPTANCE_GATES.md`), AC-PROV-01/02, AC-VERSION-01 |
| Required documentation | `docs/DATA_DICTIONARY.md` ★ fields verified against source where feasible; GAP-020 (timezone test) addressed |
| Security requirements | AC-SEC-02 (upload validation) |
| Evidence | Test reports for every AC-DQ rule, including the before/after regression evidence for AC-DQ-02 |
| Blocking defects | The confirmed all-NaN defect (closes only once AC-OHLCV-01/AC-DQ-02 pass) |
| Exit criteria | All v1 instruments registered; CSV/synthetic/Binance paths each demonstrably ingest, validate, and store data with correct provenance |
| Owner approval | Required |

## Phase 3 — Quantitative mathematics foundation

| Field | Content |
|---|---|
| Entry conditions | Phase 1 exit (**not** Phase 2 — statistics can be tested on fixtures/synthetic data alone, confirmed in `docs/MASTER_ROADMAP.md`'s ordering note; this phase may run in parallel with Phase 2) |
| Required implementation | Returns, calendar-aware volatility, covariance/correlation, distribution diagnostics |
| Required tests | AC-STATS-01, AC-STATS-02, plus PSD benchmark tests for covariance |
| Required documentation | PROP-MATH-02 (LLN, GAP-006) addressed |
| Security requirements | None beyond Phase 1's general baseline |
| Evidence | Benchmark test reports |
| Blocking defects | None new |
| Exit criteria | Statistical functions match independent references on worked examples |
| Owner approval | Required |

## Phase 4 — Monte Carlo simulation engine

| Field | Content |
|---|---|
| Entry conditions | Phase 3 exit (engine needs the statistics layer's conventions, e.g. calendar-aware annualisation, for some downstream uses — though the core simulation primitives themselves only need Phase 1) |
| Required implementation | Path-based GBM/Euler; correlated multi-asset; estimator (mean/SE/CI); antithetic variates; reproducibility manifest; resource limits; chunked execution; job runner v1 |
| Required tests | AC-STOCH-01/02, AC-RNG-01/02, AC-PATH-01, AC-CONV-01, AC-VARRED-01, AC-JOB-01/02 |
| Required documentation | GAP-008 (PRD-FR-035/036 overlap) resolved per AC-PATH-01's note |
| Security requirements | Resource-limit enforcement (closes RISK-ARCH-08) |
| Evidence | Test reports for every AC above |
| Blocking defects | RISK-MATH-01/02/03/04/07/08/09 must each have a passing test before this gate exits |
| Exit criteria | Correlated, path-based, reproducible simulation with enforced limits, matching theory within k·SE |
| Owner approval | Required |

## Phase 5 — Derivatives and option pricing

| Field | Content |
|---|---|
| Entry conditions | Phase 4 exit |
| Required implementation | Black–Scholes–Merton pricing; MC European pricing; **Greeks (blocked on GAP-004's approval, §3.3 of the mitigation plan)**; put–call parity check |
| Required tests | AC-BS-01/02; AC-GREEKS-01 **only once unblocked** |
| Required documentation | GAP-002 corrected (FR-DV-02's AC cites k=4); GAP-004 closed (formulas + reference values in `MODEL_VALIDATION.md §3`) |
| Security requirements | None beyond Phase 1 baseline |
| Evidence | Benchmark test reports |
| Blocking defects | RISK-MATH-05, RISK-MATH-06 |
| Exit criteria | BSM and MC pricing match references to their stated tolerances; **Greeks beyond Delta/Vega cannot be marked complete until GAP-004 closes — this gate may exit with Delta/Vega/parity complete and Gamma/Theta/Rho explicitly flagged incomplete, if the owner accepts a partial exit; otherwise GAP-004 blocks full exit** |
| Owner approval | Required (and specifically must address the Greeks-completeness choice) |

## Phase 6 — Portfolio analytics

| Field | Content |
|---|---|
| Entry conditions | Phase 3 and Phase 4 exit |
| Required implementation | Portfolio definition, return/volatility/contribution; **FX conversion — blocked on GAP-001's owner decision** |
| Required tests | AC-PORT-01; AC-FX-01 **only once unblocked** |
| Required documentation | GAP-001 resolved (owner decision recorded in `docs/governance/OWNER_DECISION_REGISTER.md`); GAP-010 corrected (explicit k·SE wording) |
| Security requirements | None beyond Phase 1 baseline |
| Evidence | Benchmark test reports |
| Blocking defects | RISK-DATA-06 |
| Exit criteria | Single-currency/CSV-substituted portfolios fully testable; **multi-currency portfolios cannot exit this gate until GAP-001 resolves — this gate may exit partially, exactly mirroring Phase 5's Greeks situation** |
| Owner approval | Required (and specifically must address GAP-001) |

## Phase 7 — Risk management

| Field | Content |
|---|---|
| Entry conditions | Phase 6 exit (at least its single-currency scope) |
| Required implementation | Historical/parametric/MC VaR; ES (Acerbi–Tasche convention, replacing the prototype's F-07 convention); drawdown; scenario/stress; VaR backtesting; Student-t parametric VaR (PROP-MATH-01, GAP-005) |
| Required tests | AC-VAR-01, AC-SCEN-01 |
| Required documentation | GAP-023 (worked VaR/ES example published); GAP-005 (Student-t formula added) |
| Security requirements | None beyond Phase 1 baseline |
| Evidence | Benchmark test reports |
| Blocking defects | RISK-MATH-10 (the active F-07 defect must be replaced, not merely documented as needing replacement) |
| Exit criteria | `ES≥VaR` holds on every test case; VaR/ES match a published worked example |
| Owner approval | Required |

## Phase 8 — Quantitative research and backtesting

| Field | Content |
|---|---|
| Entry conditions | Phase 2 (data), Phase 3 (statistics), Phase 6 (portfolio) exit |
| Required implementation | Event-ordered backtester, costs/slippage, walk-forward/out-of-sample, look-ahead/survivorship/data-leakage guards |
| Required tests | "Perturb the future, past signals unchanged" automated test (`FR-BT-03`) |
| Required documentation | GAP-007 (data-leakage wording broadened), GAP-016 (strategy representation defined) |
| Security requirements | None beyond Phase 1 baseline |
| Evidence | Test reports |
| Blocking defects | RISK-MATH-11, RISK-MATH-12 |
| Exit criteria | A backtest's result is invariant to future-data perturbation |
| Owner approval | Required (V2-tier; may be deferred by owner decision without blocking Phases 9–15) |

## Phase 9 — Backend APIs and application services

| Field | Content |
|---|---|
| Entry conditions | Phases 2, 4, 5, 6, 7 exit (at least their partial/unblocked scope) for the endpoints that expose them |
| Required implementation | Full `/api/v1` surface; job endpoints; problem+json errors; pagination |
| Required tests | AC-API-01/02, AC-JOB-01/02 (full endpoint wiring, beyond Phase 4's engine-level job tests) |
| Required documentation | GAP-003 (FR-RK-01's §5→§6 citation fix), GAP-012 (FR-PL-02's performance-label fix), GAP-013/014 (workflow/cross-cutting labelling) |
| Security requirements | Error responses never leak secrets or internal stack traces |
| Evidence | Contract-test reports for every endpoint |
| Blocking defects | None new beyond what Phases 2–7 already carry forward |
| Exit criteria | Every endpoint has a passing contract test; no endpoint blocks on compute inside the request cycle beyond the configured threshold |
| Owner approval | Required |

## Phase 10 — Frontend application

| Field | Content |
|---|---|
| Entry conditions | Phase 9 exit |
| Required implementation | Feature-folder structure; TanStack Query/Zustand split (ADR-020); the 6 MVP application areas |
| Required tests | AC-UI-01/02 |
| Required documentation | GAP-022 (Workflow A's PSX/XAUUSD registry-visible-but-not-usable note) |
| Security requirements | No secret or internal API detail exposed in the bundle |
| Evidence | Playwright + axe reports |
| Blocking defects | None new |
| Exit criteria | Workflows A–E (or their owner-approved reduced scope, per Phases 5/6's partial-exit notes) run end to end in the UI |
| Owner approval | Required |

## Phase 11 — Visualization and reporting

| Field | Content |
|---|---|
| Entry conditions | Phase 10 exit |
| Required implementation | Path-fan/convergence/risk charts; CSV/JSON/PDF export with manifest and licence filtering |
| Required tests | AC-REPORT-01/02 |
| Required documentation | GAP-018 (manifest-sufficiency checklist) |
| Security requirements | Export licence-filtering (AC-REPORT-02) is mandatory, not optional |
| Evidence | Test reports; a sample exported report reviewed against the GAP-018 checklist |
| Blocking defects | None new |
| Exit criteria | An exported report reproduces its source run exactly; no licence-restricted raw data ever appears in an export |
| Owner approval | Required |

## Phase 12 — Performance and scalability

| Field | Content |
|---|---|
| Entry conditions | Phases 4, 9 exit (needs a working engine and API to benchmark) |
| Required implementation | Benchmarking harness on declared reference hardware; TimescaleDB/Celery evaluation against *measured* load (not before) |
| Required tests | AC-PERF-01, once a figure exists |
| Required documentation | First real, non-"proposed" performance figures recorded in `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md`, replacing the "requires benchmarking" placeholders where evidence now exists |
| Security requirements | None beyond Phase 1 baseline |
| Evidence | Benchmark reports on named hardware |
| Blocking defects | None new |
| Exit criteria | A performance figure exists for each previously-"proposed" NFR, and is met or explicitly renegotiated |
| Owner approval | Required |

## Phase 13 — Security and commercial readiness

| Field | Content |
|---|---|
| Entry conditions | Phase 9 exit (needs a real API surface to secure) |
| Required implementation | Authentication, RBAC, per-user isolation, audit logging, retention policy, rate limiting |
| Required tests | AC-AUTH-01/02, AC-ISO-01, AC-SEC-01/02, plus every "Phase 13" item in `MASTER_RISK_REGISTER.md`'s Phase column |
| Required documentation | Retention period decided (RISK-SEC-09, an explicit owner/legal decision) |
| Security requirements | **This entire phase is the security requirement** — RISK-SEC-01/02/04/05/06/07/08/09/10 must all move from `Open` to at least `Mitigating` with real evidence |
| Evidence | Security-test reports; a completed threat-model review |
| Blocking defects | RISK-SEC-05 (no authentication) is the one true Critical-band security risk and must close here |
| Exit criteria | No tier beyond owner-only use is exposed without the full control set verified by test |
| Owner approval | Required |

## Phase 14 — Quality assurance and model validation

| Field | Content |
|---|---|
| Entry conditions | All of Phases 2–13 exit (this phase's purpose is to confirm the whole system, not one domain) |
| Required implementation | None new — this phase verifies, it does not build |
| Required tests | The full regression suite across every tier in `docs/architecture/TESTING_AND_VALIDATION_ARCHITECTURE.md §1` |
| Required documentation | Every model in `docs/MODEL_VALIDATION.md §4` moved from `unvalidated` to `benchmarked` or `validated`, with cited evidence, not a scheduled promise |
| Security requirements | Full security-test suite green |
| Evidence | `docs/MODEL_VALIDATION.md §5`'s sign-off log populated with real dates, reviewers, and evidence links |
| Blocking defects | Any model still `unvalidated`; GAP-004 and GAP-023 specifically, since both gate a sign-off |
| Exit criteria | No model shown to a non-owner user carries `unvalidated` status |
| Owner approval | Required |

## Phase 15 — Production deployment and launch

| Field | Content |
|---|---|
| Entry conditions | Phases 13, 14 exit |
| Required implementation | Deployment infrastructure, environments, monitoring, backups |
| Required tests | AC-DEPLOY-01/02 |
| Required documentation | `docs/RELEASE_CHECKLIST.md` fully satisfied; all five `docs/product/COMMERCIAL_STRATEGY.md §5` legal questions answered; all Step 0.3 vendor licences signed or the launch scope reduced to exclude unlicensed instruments |
| Security requirements | Full `docs/RELEASE_CHECKLIST.md` security section |
| Evidence | A completed, successful restore drill; a signed-off release checklist |
| Blocking defects | RISK-DATA-01, RISK-COM-01/02/05, RISK-SEC-09 — none of these may remain `Open` at launch |
| Exit criteria | The release checklist is satisfied in full, with evidence, not merely checked off |
| Owner approval | **Required — this is the final go/no-go decision for commercial launch** |

## Cross-cutting note on dependency discipline

No phase above lists a requirement whose only justification is "it would be nice to have by then" — every
listed item was checked against `docs/architecture/ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md`'s dependency view
and `docs/MASTER_ROADMAP.md`'s phase ordering. Two deliberate **partial-exit allowances** are called out
explicitly (Phase 5's Greeks, Phase 6's FX) rather than silently blocking the whole gate on an unresolved
owner decision that does not, in fact, block the rest of that phase's scope.
