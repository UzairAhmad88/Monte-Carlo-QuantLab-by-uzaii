# MVP Workflow Validation

Validates Workflows A–E (per `docs/product/MVP_SCOPE.md`'s "not F" MVP boundary) against the eight checks
this step requires. Workflow F is included at the end for completeness, correctly marked out-of-MVP.

## Workflow A — Select instrument, retrieve data, validate, analyze returns

| Check | Answer |
|---|---|
| Independently usable? | **Yes** — needs no other workflow to run first |
| Inputs available? | **Partially** — CSV upload and synthetic generation are fully available (design-complete, not yet built); Binance is available for internal/dev display only; PSX/XAUUSD are **not** available (licence-gated) |
| Dependencies ready? | **Mostly** — the canonical model, validator spec, and adapter contract are fully specified (Step 0.3); the NaN-defect fix is specified test-first but **not yet implemented** |
| Mathematical basis specified? | **Yes** — returns/volatility conventions (`MATHEMATICAL_SPECIFICATION.md §1/§2`) |
| Expected output defined? | **Yes** — `docs/product/USER_WORKFLOWS.md` Workflow A |
| Errors/edge cases documented? | **Yes** — including the specific NaN-row case |
| Correctness testable? | **Yes** — fixture-based for validation; benchmark-based for returns/volatility |
| Depends on unapproved commercial data rights? | **No**, as scoped for MVP (CSV/synthetic/Binance-internal only) |
| **Recommendation** | **Remain in MVP, as scoped.** The only caveat: PSX/XAUUSD instruments will be *visible* in the registry (per `PRD-FR-007`) but *not usable* for real data in this workflow — this is correct per ADR-008, but should be stated explicitly in the workflow document itself (currently only inferable), a Low-severity documentation gap (GAP-022) |

## Workflow B — Configure and analyze a Monte Carlo simulation

| Check | Answer |
|---|---|
| Independently usable? | **Yes** — can run on user-specified parameters alone, no data dependency required |
| Inputs available? | **Yes** |
| Dependencies ready? | **No** — the path-based engine, chunked execution, and job runner this workflow needs **do not exist yet**; only a terminal-value prototype exists |
| Mathematical basis specified? | **Yes**, fully (`MATHEMATICAL_SPECIFICATION.md §3/§4`) |
| Expected output defined? | **Yes** |
| Errors/edge cases documented? | **Yes** (resource limits, non-PSD correlation, job failure) |
| Correctness testable? | **Yes**, via the k·SE policy — **once PRD-FR-035/036's overlap (GAP-008) is resolved**, so benchmark ownership is unambiguous |
| Depends on unapproved commercial data rights? | **No** |
| **Recommendation** | **Remain in MVP.** This is the workflow with the largest implementation gap (terminal-only → full path engine) but no requirements or design gap — it is purely an engineering lift, correctly scoped |

## Workflow C — Configure a European option, compare MC pricing to Black–Scholes

| Check | Answer |
|---|---|
| Independently usable? | **Yes** — no data dependency |
| Inputs available? | **Yes** |
| Dependencies ready? | **Partially** — Black–Scholes price/parity formulas are fully specified; **Greek formulas for Gamma/Theta/Rho are not** (GAP-004) |
| Mathematical basis specified? | **Mostly** — see Greeks gap |
| Expected output defined? | **Yes** |
| Errors/edge cases documented? | **Yes** |
| Correctness testable? | **Yes for price/parity/Delta/Vega; not yet for Gamma/Theta/Rho** (no reference values exist) |
| Depends on unapproved commercial data rights? | **No** |
| **Recommendation** | **Remain in MVP**, but **reduce** `PRD-FR-048`'s MVP scope to the two Greeks that currently have reference values (Delta, Vega) **or** close GAP-004 (add the missing formulas/reference values) before Phase 5 sign-off — stated as an explicit choice for the owner, not decided here |

## Workflow D — Create a multi-asset portfolio and calculate portfolio risk

| Check | Answer |
|---|---|
| Independently usable? | **No** — depends on Workflow A's validated datasets for any real-instrument portfolio (synthetic/CSV-only portfolios can run independently) |
| Inputs available? | **Partially** — positions in crypto (via Binance-internal) and CSV/synthetic instruments are available; **PSX and XAUUSD positions have no real data path in MVP**, and **FX conversion has no data source at all** (GAP-001) |
| Dependencies ready? | **No**, specifically because of the FX gap |
| Mathematical basis specified? | **Yes** for the portfolio/covariance maths itself; **no** for FX conversion (there is nothing to convert with) |
| Expected output defined? | **Yes** |
| Errors/edge cases documented? | **Yes**, including "missing FX rate blocks the calculation" — which is the correct behavior, but it means the full PSX+XAUUSD+crypto portfolio example given in the workflow's own "required inputs" (`docs/product/USER_WORKFLOWS.md` Workflow D) **cannot actually be exercised end-to-end in the MVP as written**, only via CSV-substituted instruments |
| Correctness testable? | **Yes for single-currency or CSV-substituted portfolios; no for the genuinely multi-currency example the workflow itself describes** |
| Depends on unapproved commercial data rights? | **Yes, for the FX leg specifically** |
| **Recommendation** | **Reduce for MVP**: either (a) explicitly scope MVP's Workflow D to single-currency or user-supplied-FX-rate portfolios (the CSV path already supports this per `PRD-FR-010`, just not yet stated as the intended MVP path), or (b) keep the PSX+XAUUSD+crypto example as a V1 goal and restate the MVP-D example using only crypto + CSV-uploaded instruments in the same currency. **This is the clearest case in this validation where the documented MVP claim ("Workflows A–E fully real end to end," `MVP_SCOPE.md §1`) is not fully supported as written** — recorded as GAP-001, Critical, requiring an owner decision |

## Workflow E — Calculate VaR and Expected Shortfall using multiple methodologies

| Check | Answer |
|---|---|
| Independently usable? | Depends on Workflow D for a portfolio, or can run on a single CSV/synthetic position directly |
| Inputs available? | **Yes**, for the same scope Workflow D can actually deliver (single-currency/CSV) |
| Dependencies ready? | **Yes** for historical/parametric-normal/MC VaR; **no** for Student-t (deferred to V1 anyway, so not an MVP gap) |
| Mathematical basis specified? | **Yes** |
| Expected output defined? | **Yes** |
| Errors/edge cases documented? | **Yes** (small-sample warning, methodology disagreement shown not resolved) |
| Correctness testable? | **Yes** — worked textbook examples already independently computed in this project's own Phase 0 work style |
| Depends on unapproved commercial data rights? | Only insofar as it depends on Workflow D's portfolio, which has the FX caveat above; a single-instrument VaR has no such dependency |
| **Recommendation** | **Remain in MVP**, with the same scope caveat as Workflow D (single-currency/CSV-substituted inputs until FX is resolved) |

## Workflow F — Stress testing and reporting (out of MVP, for completeness)

Correctly excluded from MVP per `docs/product/MVP_SCOPE.md §2`. All eight checks were still run for
completeness: it is independently usable (depends on D), its inputs/dependencies are not ready (no scenario
engine exists), its maths is explicitly deferred to Phase 7 (`MATHEMATICAL_SPECIFICATION.md §7`, by design, not
an oversight), and it does not depend on unapproved commercial rights any more than Workflow D already does.
**Recommendation: confirmed correctly deferred to V1, no change.**

## Summary recommendation table

| Workflow | Status | Recommendation |
|---|---|---|
| A | Ready, with one documentation clarification (GAP-022) | Remain in MVP as scoped |
| B | Ready at the requirements/design level; large engineering lift ahead, no requirements gap | Remain in MVP |
| C | Ready except Greeks completeness (GAP-004) | Remain in MVP; resolve or explicitly narrow GAP-004 before Phase 5 sign-off |
| D | **Not fully ready as described** (GAP-001, FX) | **Reduce MVP scope or add the CSV-FX fallback explicitly** — owner decision required |
| E | Ready, inherits D's caveat | Remain in MVP with the same scope note |
| F | Correctly out of MVP | No change |
