# Phase 3, Step 3.6 — Stochastic Process Foundations

## 1. Modules
- **`quantlab.engine.processes.time_grid`** — immutable `TimeGrid` supporting uniform (`from_steps`) and non-uniform (`from_points`) strictly increasing finite grids with read-only `points` and positive increments `dt`. Time units are caller-defined.
- **`quantlab.engine.processes.models`** — 4 immutable exact-discretization processes returning `(n_paths, grid.n_points)` `float64` arrays (always including `t_0`), requiring explicit `numpy.random.Generator` (Step 3.4):
  - `BrownianMotion`: $W_0=0$, $W_{t+\Delta t}=W_t+\sqrt{\Delta t}Z$
  - `ArithmeticBrownianMotion(mu, sigma, x0=0.0)`: $X_{t+\Delta t}=X_t+\mu\Delta t+\sigma\sqrt{\Delta t}Z$
  - `GeometricBrownianMotion(mu, sigma, s0)`: $S_{t+\Delta t}=S_t\exp((\mu-\tfrac12\sigma^2)\Delta t+\sigma\sqrt{\Delta t}Z)$ (`mu` = arithmetic drift; `mu - 0.5 * sigma^2` = log-price drift)
  - `OrnsteinUhlenbeckProcess(theta, mu, sigma, x0)`: exact conditional transition using `expm1` for small $\theta\Delta t$; exposes `conditional_mean`, `conditional_variance`, and `stationary_variance` ($\sigma^2/(2\theta)$).
- Existing `quantlab.engine.processes.gbm.simulate_gbm_terminal` is preserved untouched.

## 2. Reproducibility & Deferred Scope
- Explicit `rng: Generator` required everywhere; zero global RNG state.
- Correlated multi-asset paths (using Step 3.5 `cholesky_lower`), Monte Carlo pricing, option valuation, portfolio simulation, and VaR/ES are explicitly deferred to Phases 4–7.
