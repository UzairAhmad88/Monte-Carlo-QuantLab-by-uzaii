# Phase 6 — Product and Technical Plan: Portfolio Analytics

## 1. Objective

Deliver a mathematically rigorous, reproducible, pure NumPy/SciPy **Portfolio Analytics Engine** (`src/quantlab/engine/portfolio/`) in compliance with ADR-002 and ADR-014, reusing Phase 3 mathematical foundations and Phase 4 correlated Monte Carlo simulation without introducing new dependencies or modifying existing Phase 2–5 modules.

## 2. Workstreams (Steps 6.1–6.9)

| Step | Module | Responsibility |
| --- | --- | --- |
| 6.1 | `contracts.py` | Immutable `PortfolioConfig` (no silent weight normalization, explicit `cash_weight` and `allow_short`) and `validate_return_matrix` |
| 6.2 | `returns.py` | Constant-weight rebalanced returns vs buy-and-hold returns with organic weight drift, wealth index, cumulative return |
| 6.3 | `risk.py` | Portfolio variance/volatility ($w^\top \Sigma w$, fail-closed PSD check via Phase 3 `diagnose_matrix`), Euler marginal/component/percentage risk contributions, covariance/correlation delegation |
| 6.4 | `metrics.py` | Drawdown curve/max DD/duration/recovery, Sharpe, Sortino, Calmar, `PortfolioPerformanceSummary` (explicit `periods_per_year`, periodic `risk_free_rate_per_period`, `None` when undefined) |
| 6.5 | `benchmark.py` | Active return, annualized tracking error, information ratio, beta, annualized alpha, correlation, up/down capture ratios |
| 6.6 | `allocation.py` | Largest position, top-N concentration, HHI, effective N holdings, optional diversification ratio |
| 6.7 | `rebalancing.py` | Pure mathematical target trade schedule, turnover, cash delta, explicit `cost_bps` estimate |
| 6.8 | `simulation.py` | Reproducible portfolio-level GBM terminal wealth analysis delegating to Phase 4 `simulate_correlated_gbm` and `summarize_terminal_values` |
| 6.9 | `__init__.py` | Public API exports |

## 3. Architecture & Dependency Boundaries

- **Pure engine layer (`quantlab.engine.portfolio`):** Imports only Python stdlib, `numpy`, `quantlab.engine.math`, `quantlab.engine.processes`, `quantlab.engine.random`, and `quantlab.engine.simulation`.
- **Forbidden imports:** No `pandas`, `fastapi`, `sqlalchemy`, `quantlab.api`, `quantlab.analytics`, `quantlab.market_data`, or `quantlab.schemas`.
- **Explicit conventions:** No hardcoded trading-day assumptions (`252`/`260`/`365`), no silent weight normalization, no silent PSD matrix repair, no fabricated ratios for zero denominators.

## 4. Deferred Scope

Out of scope for Phase 6: broker/exchange integrations, live trading/order execution, mean-variance optimization, Black-Litterman, risk-parity solvers, tax optimization, FastAPI routes, database persistence, and frontend UI.
