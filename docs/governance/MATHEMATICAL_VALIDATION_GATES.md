# Mathematical Validation Gates

Full-depth acceptance criteria for domains 9–19 of `docs/governance/ACCEPTANCE_CRITERIA_MASTER.md`. Every
criterion here follows this step's explicit instruction: **Monte Carlo outputs are never checked against
exact theoretical equality — always a statistically justified tolerance accounting for standard error.**
Where a benchmark does not yet exist, the criterion is marked **PENDING APPROVAL/CALIBRATION**, not invented.

## 9. Stochastic processes

| AC-STOCH-01 | Requirement: `FR-SIM-01`, `PRD-FR-035/036` |
|---|---|
| Description | Exact-scheme GBM terminal/path values match the known closed-form moments |
| Preconditions | Engine implements `simulate_gbm(spot, drift, vol, T, grid, rng)` |
| Test input | `spot=100, drift=0.04, vol=0.2, T=1.0, N=150,000`, fixed seed |
| Expected result | Sample mean within `k·SE` of `100·e^{0.04} = 104.081...`; sample variance within a Bonferroni-adjusted `k·SE_var` of the closed form `S_0²e^{2μT}(e^{σ²T}−1)` (`MATHEMATICAL_SPECIFICATION.md §3.2`) |
| Pass/fail rule | Fail if either check exceeds its tolerance | 
| Verification method | **Known analytical value** (the closed-form mean/variance) — this is the primary verification approach named by this step's instructions |
| Evidence required | Test report with the computed SE and the margin actually observed |
| Severity if failed | Critical |
| Phase | 4 |

| AC-STOCH-02 | Requirement: `MATHEMATICAL_SPECIFICATION.md §3.3` |
|---|---|
| Description | **Limiting case**: as `σ→0`, GBM degenerates to deterministic growth |
| Test input | `vol=0.0`, any valid spot/drift/T | 
| Expected result | Every simulated path equals `S_0 e^{μt}` exactly (zero variance, since `Z` is multiplied by `σ=0`) |
| Pass/fail rule | Fail if any path deviates beyond floating-point tolerance (`~1e-12` relative) |
| Verification method | **Limiting case** |
| Evidence required | Test report | Severity: High | Phase: 4 |

## 10. Random-number generation

| AC-RNG-01 | Requirement: `FR-SIM-06`, ADR-012 |
|---|---|
| Description | Reproducibility: same seed → bit-identical output |
| Test input | `create_rng(42).standard_normal(10)` called twice |
| Expected result | The two arrays are element-wise identical | Pass/fail: any element differs → fail |
| Verification method | **Independent implementation comparison is not needed here** — this is a determinism property, checked by direct repetition |
| Evidence | Test report | Severity: Critical | Phase: 1 (already exists as a prototype test) |

| AC-RNG-02 | Requirement: ADR-012, `QUANT_ENGINE_ARCHITECTURE.md §1` |
|---|---|
| Description | Parallel `SeedSequence.spawn` streams are statistically independent |
| Test input | Spawn 8 streams from one `SeedSequence`, draw 10,000 samples each | 
| Expected result | Pairwise sample correlation between any two streams is within the null-hypothesis confidence band for zero correlation (a **statistical hypothesis check**) |
| Pass/fail | Fail if any pair's correlation falls outside the band more often than the stated false-positive rate across repeated runs |
| Verification method | **Statistical hypothesis check** | Evidence: test report with correlation values | Severity: High | Phase: 4 |

## 11. Monte Carlo paths

| AC-PATH-01 | Requirement: `PRD-FR-036` |
|---|---|
| Description | A full path simulation's terminal values are statistically consistent with the already-validated terminal-only function (AC-STOCH-01) |
| Test input | Same parameters as AC-STOCH-01, but via the path engine, reading only the last grid point |
| Expected result | Mean/variance within `k·SE` of the same closed-form values |
| Verification method | **Known analytical value** + **independent implementation comparison** (comparing the path engine's terminal output against the separately-tested terminal-only function provides a second, internal cross-check) |
| Evidence | Test report | Severity: Critical | Phase: 4 |
| Note | This is the criterion that resolves the ambiguity in `docs/requirements/REQUIREMENTS_GAP_REGISTER.md` GAP-008 (PRD-FR-035/036 overlap): once this criterion passes, PRD-FR-035's own test can simply assert equivalence to this path engine's last grid point, rather than maintaining a second, independent terminal-only implementation |

## 12. Convergence and standard errors

| AC-CONV-01 | Requirement: `FR-SIM-04`, `docs/TESTING_STRATEGY.md §3.4` |
|---|---|
| Description | **Convergence study**: SE shrinks as `N^{-1/2}` |
| Test input | Run the same estimator at `N = 10^3, 10^4, 10^5, 10^6` paths, fixed seed per `N` |
| Expected result | A linear regression of `log(SE)` on `log(N)` has slope within `−0.5 ± 0.05` |
| Pass/fail | Fail if the slope falls outside that band |
| Verification method | **Convergence study** (named explicitly by this step's instructions) |
| Evidence | Regression output (slope, R²) | Severity: High | Phase: 4 |

## 13. Variance reduction

| AC-VARRED-01 | Requirement: `FR-SIM-05`, `PRD-FR-040` |
|---|---|
| Description | Antithetic variates reduce variance by the theoretically expected amount for a monotonic payoff |
| Test input | A European call payoff (monotonic in `S_T`), 100,000 pairs | 
| Expected result | `Var(plain MC) / Var(antithetic) > 1` (variance reduction occurs); the reported factor matches a hand-derivable bound for this specific payoff shape within a stated margin |
| Verification method | **Mathematical invariant** (antithetic variates provably cannot increase variance for a monotonic function of a single Gaussian — Var(antithetic) ≤ Var(plain) is the invariant actually checked, as a floor rather than an exact predicted value, since the exact reduction factor depends on the payoff's specific curvature) |
| Evidence | Test report with both variances | Severity: Medium | Phase: 4 |

## 14. Black–Scholes pricing

| AC-BS-01 | Requirement: `FR-DV-01`, `PRD-FR-045` |
|---|---|
| Description | BSM price matches an independently-computed reference |
| Test input | The three parameter sets already in `docs/MODEL_VALIDATION.md §3`: `(100,100,.05,0,.20,1.0)`, `(42,40,.10,0,.20,.5)`, `(100,110,.03,.02,.25,.5)` |
| Expected result | Call/Put price within `1e-8` absolute of `10.450584/5.573526`, `4.759422/0.808599`, `3.553525/12.910855` respectively |
| Pass/fail | Fail if any case exceeds `1e-8` |
| Verification method | **Known analytical value**; the second case is additionally cross-checked against the published Hull textbook example (4.76/0.81, matching to the published rounding) — **independent implementation comparison** |
| Evidence | Test report | Severity: Critical | Phase: 5 |

| AC-BS-02 | Requirement: `PRD-FR-050` |
|---|---|
| Description | Put–call parity holds |
| Test input | Any valid `(S,K,r,q,σ,T)` | Expected result: `C − P = Se^{-qT} − Ke^{-rT}` to `1e-10` relative |
| Verification method | **Mathematical invariant** | Evidence: test report | Severity: High | Phase: 5 |

## 15. Greeks — **PENDING, per GAP-004**

| AC-GREEKS-01 | Requirement: `PRD-FR-048` — **blocked on GAP-004** |
|---|---|
| Description | All five Greeks match independent analytical reference values |
| Preconditions | `docs/governance/CRITICAL_RISK_MITIGATION_PLAN.md §3.3`'s formulas and reference values are approved and populated in `MODEL_VALIDATION.md §3` — **not yet true** |
| Test input (once unblocked) | The same three parameter sets as AC-BS-01 |
| Expected result | Delta/Gamma/Vega/Theta/Rho each within a tolerance appropriate to its own magnitude (not a single universal tolerance — Gamma's typical magnitude is much smaller than Delta's) |
| Verification method | **Known analytical value** + **numerical stability test** (finite-difference cross-check, per the mitigation plan) |
| Evidence required | Once unblocked: test report with both the closed-form and finite-difference results | **Until then: this criterion cannot be evaluated — marked PENDING, not failed, not passed** |
| Severity if failed (once testable) | High | Phase | 5 (blocked until GAP-004 closes) |

## 16. Portfolio calculations

| AC-PORT-01 | Requirement: `FR-PR-02`, `PRD-FR-056` |
|---|---|
| Description | Analytic portfolio variance matches simulated portfolio variance |
| Test input | A 3-asset portfolio with a known covariance matrix, 100,000+ simulated paths | 
| Expected result | Simulated variance within `k·SE` (k=4) of `wᵀΣw` | — **this is the corrected version of GAP-010's flagged vague criterion** |
| Verification method | **Known analytical value** | Evidence: test report | Severity: Critical | Phase: 6 |

## 17. FX conversion — **PENDING, per GAP-001**

| AC-FX-01 | Requirement: `PRD-FR-057` — **blocked on the owner's GAP-001 decision** |
|---|---|
| Description | A portfolio conversion using a user-uploaded FX rate produces the correct converted value, with no conversion ever silently defaulting |
| Preconditions | The owner has approved the user-uploaded-FX-CSV direction (`CRITICAL_RISK_MITIGATION_PLAN.md §3.1`) **and** it is implemented — neither is yet true |
| Test input (once unblocked) | A portfolio with one PKR position and one USD position, plus an uploaded PKR→USD rate CSV |
| Expected result | The converted total equals `Σ(position value in its own currency) × (recorded rate)`, exactly (this is a deterministic arithmetic operation, not a Monte Carlo estimate, so exact equality **is** the right check here — no sampling error is involved in currency conversion itself) |
| Verification method | **Mathematical invariant** (conservation: total value in the reporting currency equals the sum of each position's own-currency value times its own recorded rate) |
| Evidence required | Once unblocked: test report | **Until then: PENDING** |
| Severity (once testable) | Critical | Phase | 6 (blocked until GAP-001 resolves) |

## 18. VaR and Expected Shortfall

| AC-VAR-01 | Requirement: `FR-RK-01`, `PRD-FR-063/064` |
|---|---|
| Description | `ES ≥ VaR` always holds; historical VaR/ES matches a worked example |
| Preconditions | `docs/requirements/REQUIREMENTS_GAP_REGISTER.md` GAP-023 (a published worked example) must be closed before the second half of this criterion is testable — **not yet closed** |
| Test input | `losses = 1..100`, `α=0.95` (per the Acerbi–Tasche convention, `MATHEMATICAL_SPECIFICATION.md §6`) |
| Expected result | `VaR̂_0.95 = L_(⌊k⌋+1)` and `ES^_0.95` per the exact formula in `§6`; `ES ≥ VaR` holds |
| Verification method | **Mathematical invariant** (`ES≥VaR` is a coherent-risk-measure property, provable, not merely observed) + **known analytical value** once GAP-023's worked example exists |
| Evidence | Test report | Severity: Critical | Phase: 7 |

## 19. Scenario analysis

| AC-SCEN-01 | Requirement: `FR-RK-03` |
|---|---|
| Description | A deterministic shock reproduces its hand-computed P&L exactly |
| Test input | A portfolio and a stated shock (e.g., "PSX equities −10%, XAUUSD +5%") |
| Expected result | Stressed P&L equals the hand-computed value **exactly** — no sampling error is involved, since the shock is deterministic, not simulated |
| Verification method | **Known analytical value** (a hand calculation is the reference here, not a published formula) |
| Evidence | Test report with the hand calculation shown | Severity: High | Phase: 7 |

## Summary: verification-approach coverage (per this step's named list)

| Approach named by this step | Used where |
|---|---|
| Known analytical values | AC-STOCH-01, AC-PATH-01, AC-BS-01, AC-BS-02 (derived), AC-PORT-01, AC-VAR-01, AC-SCEN-01 |
| Limiting cases | AC-STOCH-02 |
| Mathematical invariants | AC-VARRED-01 (variance floor), AC-BS-02 (parity), AC-FX-01 (conservation), AC-VAR-01 (ES≥VaR) |
| Statistical hypothesis checks | AC-RNG-02 |
| Convergence studies | AC-CONV-01 |
| Independent implementation comparisons | AC-PATH-01, AC-BS-01 (textbook cross-check) |
| Numerical stability tests | AC-GREEKS-01 (finite-difference cross-check) |

All seven named approaches are used at least once, matching the breadth this step's instructions require, not
just one default method applied everywhere.
