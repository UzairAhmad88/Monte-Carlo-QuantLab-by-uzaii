# Consolidated Project Roadmap — Phases 1–15

Synthesizes `docs/MASTER_ROADMAP.md`, `docs/product/PRODUCT_ROADMAP.md`,
`docs/architecture/ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md`, and
`docs/governance/PHASE_ACCEPTANCE_GATES.md` into one roadmap with the 8 fields this step requires. **No phase
is reordered** relative to any of those four source documents — this is a synthesis, not a new plan.

## Phase 1 — Architecture and engineering foundation

| Field | Content |
|---|---|
| Purpose | Make the codebase buildable, reproducible, and structurally enforced before any feature is written |
| Entry requirements | Owner approval of ADR-006/007/008/014–021; `git init` authorization |
| Main deliverables | `src/quantlab` namespace; lock files; import-boundary CI check; fixed frontend build; config fail-fast; `plotly.js` removed |
| Dependencies | None (first implementation phase) |
| Critical risks | RISK-ARCH-01/03/04 (active defects) |
| Required tests | AC-REPO-01/02, AC-DEP-01/02, AC-SEC-01 |
| Acceptance criteria | `docs/governance/PHASE_ACCEPTANCE_GATES.md` Phase 1 gate |
| Exit conditions | Clean-clone build+test green in CI |
| Owner decisions | ADR approvals, Git authorization |

## Phase 2 — Market-data infrastructure

| Field | Content |
|---|---|
| Purpose | Provider-independent ingestion, normalization, validation for the MVP's licence-free sources |
| Entry requirements | Phase 1 exit |
| Main deliverables | Instrument registry; CSV/synthetic/Binance-internal adapters; the NaN-defect fix |
| Dependencies | Phase 1 |
| Critical risks | RISK-DATA-01/03/04/05, RISK-MATH (none directly) |
| Required tests | AC-INGEST-01, AC-OHLCV-01, AC-DQ-01…14, AC-PROV-01/02, AC-VERSION-01 |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 2 gate |
| Exit conditions | All v1 instruments registered; CSV/synthetic/Binance paths ingest, validate, store with correct provenance |
| Owner decisions | GAP-001's FX-CSV direction (needed before Phase 6, can be decided here or later, not blocking Phase 2 itself) |

## Phase 3 — Quantitative mathematics foundation

| Field | Content |
|---|---|
| Purpose | Return/volatility/correlation/diagnostics, calendar-aware |
| Entry requirements | Phase 1 exit (may run in parallel with Phase 2) |
| Main deliverables | `FR-AN-01…04` implemented and benchmarked |
| Dependencies | Phase 1 |
| Critical risks | RISK-MATH-04/09 |
| Required tests | AC-STATS-01/02, PSD benchmark tests |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 3 gate |
| Exit conditions | Statistical functions match independent references on worked examples |
| Owner decisions | PROP-MATH-02 (LLN wording, GAP-006) — trivial, no real decision burden |

## Phase 4 — Monte Carlo simulation engine

| Field | Content |
|---|---|
| Purpose | Path-based, correlated, reproducible, resource-limited simulation |
| Entry requirements | Phase 3 exit |
| Main deliverables | Exact/Euler path engine; correlated multi-asset; estimator (mean/SE/CI); antithetic variates; manifest; resource limits; job runner v1 |
| Dependencies | Phase 3 |
| Critical risks | RISK-MATH-01/02/03/07/08; RISK-ARCH-07/08 |
| Required tests | AC-STOCH-01/02, AC-RNG-01/02, AC-PATH-01, AC-CONV-01, AC-VARRED-01, AC-JOB-01/02 |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 4 gate |
| Exit conditions | Correlated, path-based, reproducible simulation matching theory within k·SE, with enforced limits |
| Owner decisions | None new (the sync/async threshold number is an engineering calibration, not an owner decision) |

## Phase 5 — Derivatives and option pricing

| Field | Content |
|---|---|
| Purpose | Black–Scholes benchmark, MC pricing, Greeks |
| Entry requirements | Phase 4 exit |
| Main deliverables | BSM pricing/parity; MC European pricing; Greeks (Delta/Vega complete; Gamma/Theta/Rho pending GAP-004) |
| Dependencies | Phase 4 |
| Critical risks | RISK-MATH-05/06/13 |
| Required tests | AC-BS-01/02; AC-GREEKS-01 once unblocked |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 5 gate (partial-exit allowance for Greeks) |
| Exit conditions | BSM/MC match references to tolerance; Greeks complete **or** owner accepts a partial exit with Gamma/Theta/Rho flagged incomplete |
| Owner decisions | **GAP-004 approval** (formulas/conventions) and the Greeks-completeness choice |

## Phase 6 — Portfolio analytics

| Field | Content |
|---|---|
| Purpose | Multi-asset, (optionally) multi-currency portfolio construction and aggregation |
| Entry requirements | Phase 3 and Phase 4 exit |
| Main deliverables | Portfolio definition; return/volatility/contribution; FX conversion (pending GAP-001) |
| Dependencies | Phases 3, 4 |
| Critical risks | RISK-DATA-06 |
| Required tests | AC-PORT-01; AC-FX-01 once unblocked |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 6 gate (partial-exit allowance for FX) |
| Exit conditions | Single-currency/CSV-substituted portfolios fully testable; multi-currency pending GAP-001 |
| Owner decisions | **GAP-001 approval** (FX-CSV direction, or Workflow D narrowing) |

## Phase 7 — Risk management

| Field | Content |
|---|---|
| Purpose | VaR/ES (all methodologies), drawdown, scenario/stress |
| Entry requirements | Phase 6 exit (at least its unblocked scope) |
| Main deliverables | Historical/parametric/MC VaR; Acerbi–Tasche ES; drawdown; scenario engine; Student-t VaR (GAP-005) |
| Dependencies | Phase 6 |
| Critical risks | **RISK-MATH-10 (Critical-band)** |
| Required tests | AC-VAR-01, AC-SCEN-01 |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 7 gate |
| Exit conditions | `ES≥VaR` holds; VaR/ES match a published worked example (GAP-023) |
| Owner decisions | GAP-005 (Student-t formula approval) |

## Phase 8 — Quantitative research and backtesting

| Field | Content |
|---|---|
| Purpose | Backtesting with bias guards |
| Entry requirements | Phases 2, 3, 6 exit |
| Main deliverables | Event-ordered backtester; walk-forward; look-ahead/survivorship/leakage guards |
| Dependencies | Phases 2, 3, 6 |
| Critical risks | RISK-MATH-11/12 |
| Required tests | "Perturb the future" automated test |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 8 gate |
| Exit conditions | Backtest result invariant to future-data perturbation |
| Owner decisions | GAP-007 (data-leakage wording), GAP-016 (strategy representation) — may defer this whole phase, per `docs/product/MVP_SCOPE.md`'s V2 placement |

## Phase 9 — Backend APIs and application services

| Field | Content |
|---|---|
| Purpose | Harden and expose the full `/api/v1` surface |
| Entry requirements | Phases 2, 4, 5, 6, 7 exit (at least their unblocked scope) |
| Main deliverables | Versioned, error-consistent, job-aware API |
| Dependencies | Phases 2, 4–7 |
| Critical risks | RISK-ARCH-06; RISK-SEC-08 |
| Required tests | AC-API-01/02, AC-JOB-01/02 (full wiring) |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 9 gate |
| Exit conditions | Every endpoint has a passing contract test |
| Owner decisions | GAP-002/003/012/013/014 (documentation fixes, batchable) |

## Phase 10 — Frontend application

| Field | Content |
|---|---|
| Purpose | A real, functional UI for the 6 MVP areas |
| Entry requirements | Phase 9 exit |
| Main deliverables | Feature-folder frontend; TanStack Query/Zustand split |
| Dependencies | Phase 9 |
| Critical risks | None newly elevated |
| Required tests | AC-UI-01/02 |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 10 gate |
| Exit conditions | Workflows A–E (or owner-approved reduced scope) run end to end in the UI |
| Owner decisions | GAP-022 (Workflow A note) |

## Phase 11 — Visualization and reporting

| Field | Content |
|---|---|
| Purpose | Charts and exportable, reproducible reports |
| Entry requirements | Phase 10 exit |
| Main deliverables | Path-fan/convergence/risk charts; CSV/JSON/PDF export with manifest and licence filtering |
| Dependencies | Phase 10 |
| Critical risks | None newly elevated |
| Required tests | AC-REPORT-01/02 |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 11 gate |
| Exit conditions | Exported report reproduces its run exactly; no licence-restricted raw data ever exported |
| Owner decisions | GAP-018 (manifest-sufficiency checklist) |

## Phase 12 — Performance and scalability

| Field | Content |
|---|---|
| Purpose | Replace "proposed — requires benchmarking" placeholders with real figures |
| Entry requirements | Phases 4, 9 exit |
| Main deliverables | Benchmark harness; TimescaleDB/Celery evaluated against measured load |
| Dependencies | Phases 4, 9 |
| Critical risks | None newly elevated |
| Required tests | AC-PERF-01, once a figure exists |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 12 gate |
| Exit conditions | A performance figure exists for each previously-proposed NFR |
| Owner decisions | Acceptance of measured figures, or renegotiation |

## Phase 13 — Security and commercial readiness

| Field | Content |
|---|---|
| Purpose | Close every outstanding security risk before any non-owner exposure |
| Entry requirements | Phase 9 exit |
| Main deliverables | Authentication, RBAC, isolation, audit log, retention, rate limiting |
| Dependencies | Phase 9 |
| Critical risks | **RISK-SEC-05 (Critical-band)**; RISK-SEC-01/02/06/10 |
| Required tests | AC-AUTH-01/02, AC-ISO-01, AC-SEC-01/02 |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 13 gate |
| Exit conditions | No tier beyond owner-only use exposed without the full control set verified |
| Owner decisions | Retention period (RISK-SEC-09) |

## Phase 14 — Quality assurance and model validation

| Field | Content |
|---|---|
| Purpose | Confirm, not build — move every model from `unvalidated` to `benchmarked`/`validated` |
| Entry requirements | Phases 2–13 exit |
| Main deliverables | Full regression; `docs/MODEL_VALIDATION.md §5` sign-offs with real evidence |
| Dependencies | All prior phases |
| Critical risks | Any model still `unvalidated`; GAP-004/GAP-023 specifically |
| Required tests | Full suite across every tier |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 14 gate |
| Exit conditions | No model shown to a non-owner carries `unvalidated` status |
| Owner decisions | Sign-off review |

## Phase 15 — Production deployment and launch

| Field | Content |
|---|---|
| Purpose | Go live |
| Entry requirements | Phases 13, 14 exit |
| Main deliverables | Deployment infra, monitoring, backups |
| Dependencies | Phases 13, 14 |
| Critical risks | RISK-DATA-01, RISK-COM-01/02/05, RISK-SEC-09 |
| Required tests | AC-DEPLOY-01/02 |
| Acceptance criteria | `PHASE_ACCEPTANCE_GATES.md` Phase 15 gate |
| Exit conditions | `docs/RELEASE_CHECKLIST.md` satisfied in full, with evidence |
| Owner decisions | **The final commercial go/no-go** |

## True critical path

**Phase 1 → Phase 2/3 (parallel) → Phase 4 → Phase 5/6 (parallel, each with a partial-exit allowance) →
Phase 7 → Phase 9 → Phase 10 → Phase 11 → Phase 13 → Phase 14 → Phase 15.** Phase 8 (backtesting) and Phase
12 (performance) are **not** on the critical path to a demonstrable MVP — Phase 8 is V2-deferrable by owner
choice, and Phase 12's benchmarking can proceed in parallel with Phases 9–11 once Phase 4/9 exist.

## Blocker classification (mandatory, explicit)

| Category | Items |
|---|---|
| **Phase 1 blockers** | ADR/Git owner approval only — no technical or product gap |
| **Phase 2 blockers** | None beyond Phase 1's exit — GAP-001 does not block Phase 2's own deliverables, only Phase 6's FX feature |
| **Mathematical validation blockers** | GAP-004 (Phase 5 Greeks completeness), GAP-023 (Phase 7 VaR/ES worked example), GAP-005 (Phase 7 Student-t) |
| **Commercial launch blockers** | RISK-DATA-01, RISK-COM-01/02/05, RISK-SEC-09, the five legal questions — all Phase 15 only |
| **Future enhancements (not blockers)** | Backtesting (Phase 8/V2), API access, team workspaces, enterprise SSO, scheduled reports |

**No unresolved commercial question is forced to block engineering that can proceed independently** —
confirmed directly by this classification, per this step's explicit instruction.
