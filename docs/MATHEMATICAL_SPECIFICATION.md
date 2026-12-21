# Mathematical Specification

Version 0.2 (Phase 0 conventions). Each model section will grow in its implementing phase to include:
definition, assumptions, parameters, input constraints, outputs, numerical method, reference tests and
known limitations. A model may not be released until its section is complete (MODEL_VALIDATION.md).

## 0. Global conventions

| Item | Convention |
|---|---|
| Time | Year fractions. Option maturity: ACT/365F from valuation to expiry timestamp (UTC), unless a contract specifies otherwise |
| Rates | Continuously compounded, annualised: `r` (risk-free), `q` (dividend/convenience yield) |
| Volatility, drift | Annualised, continuous-time parameters `σ`, `μ` |
| Measures | **P** (physical/real-world) for forecasting scenarios and risk; **Q** (risk-neutral) for derivative valuation. Every run records its measure |
| Under Q | Equity drift = `r − q`; FX/metal drift = `r_quote − r_base`; crypto: no standard Q measure, so any Q-pricing of crypto must state its assumed carry and be labelled experimental |
| Loss sign | Loss `L = −(P&L)`; positive numbers are losses |
| Currency | Every monetary output carries an ISO 4217 code (USDT treated as its own code) |
| RNG | `numpy.random.Generator(PCG64)`; parallel streams via `SeedSequence.spawn`; seed recorded in run manifest |

## 1. Returns

- Simple return: `R_t = P_t / P_{t−1} − 1`.
- Log return: `r_t = ln(P_t / P_{t−1})`; requires `P > 0`.
- Returns are computed between **consecutive valid observations on the instrument's calendar**. A missing
  expected session is a data gap that is **reported**, not silently skipped (Phase 0 finding F-09).
- Total-return series use prices adjusted for splits and dividends; methodology is recorded on the dataset.

## 2. Volatility & annualisation

- Sample standard deviation with `ddof = 1`.
- `σ_ann = σ_period · √(m)`, where `m` = number of return periods per year **for that instrument's calendar**.
  - Crypto (24×7, UTC daily bars): `m = 365`.
  - XAUUSD (OTC, 24×5): `m` = number of weekday sessions per year (≈260) under the chosen daily-close convention.
  - PSX: `m` = trading sessions per year from the PSX calendar (computed from the calendar, not assumed to be 252).
- Mixed-calendar portfolios: returns are aligned to a declared common calendar, and the alignment method is
  recorded. Options: intersection of sessions, or aggregation to the common calendar.
- `√m` scaling assumes i.i.d. returns; diagnostics (autocorrelation) are reported alongside.

## 3. Stochastic processes

### 3.1 Brownian motion
`W_0 = 0`; independent increments; `W_t − W_s ~ N(0, t − s)`; continuous paths.

### 3.2 Geometric Brownian Motion
`dS_t = μ S_t dt + σ S_t dW_t`. By Itô's lemma applied to `ln S_t`:
`d ln S_t = (μ − σ²/2) dt + σ dW_t`, so
`S_t = S_0 exp((μ − σ²/2) t + σ W_t)`.
Moments: `E[S_t] = S_0 e^{μt}`, `Var[S_t] = S_0² e^{2μt}(e^{σ²t} − 1)`.
Constraints: `S_0 > 0`, `σ ≥ 0`, `t ≥ 0`.

### 3.3 Discretisation on a grid `0 = t_0 < … < t_n = T`
- **Exact (log) scheme** (default): `S_{k+1} = S_k exp((μ − σ²/2)Δ_k + σ √Δ_k Z_k)`. No discretisation bias.
- **Euler–Maruyama**: `S_{k+1} = S_k (1 + μ Δ_k + σ √Δ_k Z_k)`. Weak order 1, strong order 1/2. It can produce
  non-positive prices; it is provided for teaching and for models without exact solutions.

### 3.4 Correlated assets
Given correlation matrix `C` (symmetric, unit diagonal, positive definite), `Z = L ε` with `L Lᵀ = C` (Cholesky),
`ε ~ N(0, I)`. If `C` is not PD, the run fails with a diagnostic. Nearest-PD repair (Higham) is applied only
when explicitly requested, and that is recorded.

## 4. Monte Carlo estimation

For i.i.d. samples `Y_1 … Y_N` of a quantity with finite variance:
- Estimator `θ̂ = (1/N) Σ Y_i`.
- Standard error `SE = s / √N`, with `s` the sample standard deviation (`ddof = 1`).
- Two-sided `(1 − a)` CI: `θ̂ ± z_{1−a/2} · SE` (CLT approximation; 95% → 1.959964).
- Every MC result reports `θ̂, SE, CI, N`, seed, and variance-reduction method.

Variance reduction:
- **Antithetic variates**: pairs `(Z, −Z)`. SE is computed from the `N/2` i.i.d. **pair averages**, never from the `N`
  correlated draws.
- **Control variates**: `Y_cv = Y − b (X − E[X])` with known `E[X]`. `b*` = `Cov(Y,X)/Var(X)`, estimated from a
  pilot sample or from the same sample (which introduces O(1/N) bias; the choice is recorded).
- Reported metric: variance-reduction factor `Var(Y)/Var(Y_vr)` adjusted for cost per sample.

## 5. Derivatives (European, Phase 5 baseline)

- Payoffs: call `max(S_T − K, 0)`, put `max(K − S_T, 0)`; `K > 0`.
- Risk-neutral value: `V_0 = e^{−rT} E_Q[payoff]`.
- Black–Scholes–Merton:
  `d1 = [ln(S/K) + (r − q + σ²/2)T] / (σ√T)`, `d2 = d1 − σ√T`,
  `C = S e^{−qT} N(d1) − K e^{−rT} N(d2)`, `P = K e^{−rT} N(−d2) − S e^{−qT} N(−d1)`.
  Put–call parity: `C − P = S e^{−qT} − K e^{−rT}`.
- Edge cases (`T = 0`, `σ = 0`) are handled by explicit limits, not by division.

## 6. Risk measures

For confidence `α ∈ (0,1)` and loss `L`:
- `VaR_α(L) = inf{ ℓ : P(L ≤ ℓ) ≥ α }`.
- `ES_α(L) = (1/(1−α)) ∫_α^1 VaR_u(L) du`, so `ES_α ≥ VaR_α`.

**Empirical estimators (proposed standard, Phase 7 decision)**, with losses sorted descending `L_(1) ≥ … ≥ L_(n)`
and `k = n(1−α)`:
- `VaR̂_α = L_(⌊k⌋+1)` (inverted empirical CDF; no interpolation).
- `ES^_α = (1/k) [ Σ_{i=1}^{⌊k⌋} L_(i) + (k − ⌊k⌋) · L_(⌊k⌋+1) ]` (Acerbi–Tasche; coherent).

The current scaffold uses an interpolated quantile and averages `L ≥ VaR̂`. This must be replaced or explicitly
documented in Phase 7 (finding F-07).

- Parametric (normal): `VaR = −μ_P + σ_P z_α`, `ES = −μ_P + σ_P φ(z_α)/(1−α)` for portfolio P&L mean `μ_P` and
  standard deviation `σ_P`.
- Horizon: VaR horizon `h` (days on the instrument calendar) is always stated. `√h` scaling is used only when
  declared, and is labelled an approximation.

## 7. To be specified in later phases

Distribution diagnostics & tests (Phase 3); covariance shrinkage (Phase 3); Greeks estimators, American (LSM),
Asian, barrier, lookback (Phase 5); portfolio FX treatment (Phase 6); stress testing, attribution, VaR backtests
(Phase 7); backtesting conventions (Phase 8).
