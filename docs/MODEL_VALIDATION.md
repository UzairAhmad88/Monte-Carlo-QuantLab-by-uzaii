# Model Validation

Purpose: decide, with evidence, whether each model's outputs can be shown to users, and under which
labels. A model's `validation_status` is displayed with every result.

## 1. Status levels

| Status | Meaning | May be shown to users? |
|---|---|---|
| `unvalidated` | Implemented, no validation evidence | Internal only, with warning |
| `benchmarked` | Passes analytic/reference benchmarks in §3 | Yes, labelled "benchmarked" |
| `validated` | Benchmarked + independent review + limitations documented + sensitivity analysis | Yes |
| `restricted` | Known issues; usable only within documented domain | Yes, with domain warning |
| `retired` | Superseded | No (kept for reproducing old runs) |

## 2. Validation procedure (per model)

1. Specification complete in MATHEMATICAL_SPECIFICATION.md.
2. Unit tests for input validation and edge cases.
3. Benchmark tests against analytic or published values (§3) with tolerances justified per TESTING_STRATEGY §3.
4. Statistical tests (moments, distribution, convergence rate `SE ∝ N^{-1/2}`).
5. Sensitivity and stability checks (parameter extremes, small σ, short T, large N).
6. Independent re-implementation or third-party library cross-check where licensing permits.
7. Documented limitations and valid parameter domain.
8. Sign-off recorded in §4 with evidence links.

## 3. Reference benchmarks

Black–Scholes–Merton values below were computed independently in Phase 0 (SciPy `norm.cdf`), and the second row
matches the published textbook example (Hull: S=42, K=40, r=10%, σ=20%, T=0.5 → call 4.76, put 0.81).

| S | K | r | q | σ | T | Call | Put | Call Δ | Vega |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 100 | 0.05 | 0.00 | 0.20 | 1.0 | 10.450584 | 5.573526 | 0.636831 | 37.524035 |
| 42 | 40 | 0.10 | 0.00 | 0.20 | 0.5 | 4.759422 | 0.808599 | 0.779131 | 8.813415 |
| 100 | 110 | 0.03 | 0.02 | 0.25 | 0.5 | 3.553525 | 12.910855 | 0.332990 | 25.544245 |

To add in later phases: binomial-tree American put values; geometric-Asian closed form; Reiner–Rubinstein
barrier formulas; Goldman–Sosin–Gatto lookback; textbook VaR/ES worked examples.

## 4. Model inventory

| Model | Location (current) | Status | Evidence | Notes |
|---|---|---|---|---|
| PCG64 RNG wrapper | `packages/quantlab_engine/random/generators.py` | unvalidated | reproducibility test only | Add `SeedSequence` streams |
| GBM terminal (exact) | `packages/quantlab_engine/processes/gbm.py` | unvalidated | mean test with weak tolerance (F-06) | |
| European payoff + discount | `packages/quantlab_engine/pricing/payoff.py` | unvalidated | 2 unit tests | No SE/CI yet |
| Historical VaR/ES | `packages/quantlab_engine/risk/metrics.py` | unvalidated | ordering test | Estimator convention open (F-07) |
| Returns / volatility | `packages/analytics/returns.py` | unvalidated | **no tests** | Gap handling (F-09), annualisation (F-08) |

## 5. Sign-off log

| Date | Model | Version | Status granted | Reviewer | Evidence |
|---|---|---|---|---|---|
| — | — | — | — | — | — |
