# Mathematical and Financial Requirements Audit

Specialist review of `docs/MATHEMATICAL_SPECIFICATION.md`, `docs/REQUIREMENTS.md`, and
`docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md` against every topic area this step's master brief requires.
Missing requirements are **proposed with new IDs below, not inserted into the approved documents.**

## 1. Coverage matrix

| Topic | Where specified | Status |
|---|---|---|
| Random variables, sampling | `MATHEMATICAL_SPECIFICATION.md §0` (RNG) | ✅ Covered |
| Probability distributions (normal, lognormal) | `§3.2` (GBM's `Z~N(0,1)`, `S_t` lognormal) | ✅ Covered for the two distributions currently needed |
| Probability distributions (Student-t) | — | ✗ **Missing** — needed by `PRD-FR-069`. See GAP-005, proposed PROP-MATH-01 below |
| Expected value and variance | `§3.2` (`E[S_t]`, `Var[S_t]` closed forms) | ✅ Covered |
| Covariance and correlation | `§3.4` (Cholesky), `FR-AN-03` | ✅ Covered |
| Law of Large Numbers | — | ✗ **Missing — never named explicitly**, though it is the theoretical basis for the MC estimator in `§4`. See PROP-MATH-02 |
| Central Limit Theorem | `§4` ("CLT approximation") | ✅ Covered, explicitly named |
| Brownian motion | `§3.1` | ✅ Covered |
| Geometric Brownian Motion | `§3.2` | ✅ Covered |
| Stochastic differential equations | `§3.2` (`dS_t = μS_t dt + σS_t dW_t`) | ✅ Covered |
| Itô calculus and Itô's lemma | `§3.2` ("By Itô's lemma applied to ln S_t") | ✅ Covered, explicitly named |
| RNG, reproducibility | `§0`, ADR-012, `FR-SIM-06` | ✅ Covered |
| Path generation | `§3.3` (exact + Euler schemes) | ✅ Covered |
| Convergence | `§4`, `TESTING_STRATEGY.md §3.4` (`SE ∝ N^{-1/2}`) | ✅ Covered |
| Standard error, confidence intervals | `§4` | ✅ Covered |
| Variance reduction (antithetic, control) | `§4` | ✅ Covered |
| Correlated simulations | `§3.4` | ✅ Covered |
| European options | `§5` | ✅ Covered |
| Black–Scholes reference pricing | `§5`, `MODEL_VALIDATION.md §3` | ✅ Covered, with independently-computed reference values |
| Monte Carlo pricing | `§5` (`V_0 = e^{-rT}E_Q[payoff]`), `FR-DV-02` | ✅ Covered, **but see GAP-002** (tolerance contradiction) |
| Greeks | — | ⚠ **Partially missing** — no closed-form formula for any Greek in `§5`; reference *values* exist for only 2 of 5 (Delta, Vega) in `MODEL_VALIDATION.md §3`. See GAP-004, PROP-MATH-03 |
| Model assumptions | `§0`, `§3.2` constraints | ✅ Covered |
| Numerical validation | `MODEL_VALIDATION.md` (whole document) | ✅ Covered as a process; specific benchmark gaps noted above |
| Returns | `§1` | ✅ Covered, including explicit gap-reporting (not silent drop) |
| Volatility | `§2` | ✅ Covered, calendar-aware |
| Covariance (portfolio) | `§3.4`, `FR-PR-02` | ✅ Covered |
| Portfolio simulation | `FR-PR-02`, `PRD-FR-059` | ✅ Covered at the requirement level; formula itself is the same multi-asset GBM already specified |
| Historical VaR | `§6` | ✅ Covered, with a stated (if not-yet-implemented) estimator convention |
| Parametric VaR (normal) | `§6` | ✅ Covered |
| Parametric VaR (Student-t) | — | ✗ **Missing**, see above |
| Monte Carlo VaR | `PRD-FR-066` (requirement); formula is the same MC machinery applied to portfolio losses — no separate formula needed | ✅ Covered by composition |
| Expected Shortfall | `§6` | ✅ Covered, including the Acerbi–Tasche convention and an explicit note that the *current code* uses a different, to-be-replaced convention (finding F-07) |
| Stress testing | `§7` ("to be specified … Phase 7") | ⚠ **Deliberately deferred, tracked — not a gap**, correctly scoped to a later phase |
| Research/backtesting: transaction costs, slippage | `FR-BT-01`, `PRD-FR-074` | ✅ Covered at the requirement level; no formula yet (`§7` defers "backtesting conventions" to Phase 8) — appropriately deferred |
| Out-of-sample evaluation, walk-forward | `FR-BT-02`, `PRD-FR-076` | ✅ Covered at the requirement level |
| Look-ahead bias | `FR-BT-03`, `PRD-FR-077` | ✅ Covered |
| Survivorship bias | `FR-BT-03`, `PRD-FR-077` | ✅ Covered |
| Data leakage (as a distinct, broader concept) | — | ✗ **Missing** — only look-ahead/survivorship are named, not the broader concept the master brief separately lists. See GAP-007, PROP-MATH-04 |

## 2. Proposed requirement additions (not inserted into the approved PRD — for owner approval)

| Proposed ID | Topic | Proposed text | Target document/section | Phase | Related gap |
|---|---|---|---|---|---|
| PROP-MATH-01 | Student-t parametric VaR/ES | Add to `MATHEMATICAL_SPECIFICATION.md §6`: the Student-t parametric VaR/ES formulas (location-scale-t quantile and tail-expectation analogues of the existing normal formulas), with degrees-of-freedom as an explicit, recorded parameter | §6 | 7 (same phase as `PRD-FR-069`) | GAP-005 |
| PROP-MATH-02 | Law of Large Numbers | Add one sentence to `MATHEMATICAL_SPECIFICATION.md §4`, alongside the existing CLT citation: "By the (Strong) Law of Large Numbers, `θ̂ → θ` almost surely as `N → ∞`, which is the basis for treating the Monte Carlo estimator as consistent; the CLT then characterizes its finite-N sampling distribution." | §4 | 0 (documentation only, no phase dependency) | GAP-006 |
| PROP-MATH-03 | Closed-form Greeks | Add to `MATHEMATICAL_SPECIFICATION.md §5`: explicit Delta (`e^{-qT}N(d1)` for a call), Gamma (`e^{-qT}φ(d1)/(Sσ√T)`), Vega (`Se^{-qT}φ(d1)√T`), Theta, and Rho formulas for both calls and puts; add Gamma/Theta/Rho reference values to `MODEL_VALIDATION.md §3`'s existing three test cases (which already have Call/Put/Delta/Vega) | §5; `MODEL_VALIDATION.md §3` | 5 (before `PRD-FR-048` can be marked `benchmarked`) | GAP-004 |
| PROP-MATH-04 | Data leakage (general) | Broaden `FR-BT-03`/`PRD-FR-077`'s wording to "look-ahead bias, survivorship bias, and other forms of data leakage (e.g., using out-of-sample statistics to fit in-sample parameters)" | `docs/REQUIREMENTS.md` `FR-BT-03`; `PRD-FR-077` | 8 | GAP-007 |

**These four are proposals only.** No document was edited to add them, per this step's restriction against
modifying the approved PRD/architecture without explicit owner approval.

## 3. Monte Carlo output acceptance criteria — sampling-error discipline (explicit instruction)

Checked specifically: does every Monte Carlo-producing requirement's acceptance criterion account for
sampling error rather than expecting exact equality? **Yes, for all MVP-tier MC requirements** (`PRD-FR-035,
036, 038, 046, 056, 059, 066`) — each either explicitly says "within a standard-error-based tolerance" or is
governed by the global `k·SE` policy (`TESTING_STRATEGY.md §3.2`, `PRD-NFR-021`). The **one exception** is the
engineering `FR-DV-02`'s own stated number (3·SE instead of the policy's 4·SE) — not a sampling-error
*omission*, but a sampling-error *miscalibration* relative to the rest of the project (GAP-002, restated here
because this section's specific check is the one that would catch it).

## 4. What this audit does not do

It does not implement any of the four proposed mathematical additions, and it does not alter
`docs/MATHEMATICAL_SPECIFICATION.md`, `docs/REQUIREMENTS.md`, or `docs/MODEL_VALIDATION.md` — all three remain
exactly as approved in earlier Phase 0 steps.
