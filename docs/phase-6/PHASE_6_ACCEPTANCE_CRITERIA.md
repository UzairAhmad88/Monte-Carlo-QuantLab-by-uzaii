# Phase 6 — Acceptance Criteria

| ID | Criterion | Verification Method |
| --- | --- | --- |
| P6-AC-01 | `PortfolioConfig` is immutable, enforces unique non-empty asset IDs, finite weights summing to `1.0` within `weight_tol` (including explicit `cash_weight`), supports `allow_short=False/True`, and performs no silent normalization | Unit tests in `tests/unit/test_portfolio.py` |
| P6-AC-02 | Rebalanced (`w^T R_t`) and buy-and-hold (organic weight drift) portfolio returns are clearly separated and analytically verified | Unit tests in `tests/unit/test_portfolio.py` |
| P6-AC-03 | Portfolio variance/volatility matches analytical 2-asset formulas across $\rho \in \{+1, 0, -1, 0.3\}$ and fails closed on non-PSD covariance matrices | Unit tests in `tests/unit/test_portfolio.py` |
| P6-AC-04 | Euler risk contributions satisfy $\sum \text{CRC}_i = \sigma_p$ and $\sum \text{pct\_RC}_i = 1.0$, and raise `ValueError` when $\sigma_p = 0$ | Unit tests in `tests/unit/test_portfolio.py` |
| P6-AC-05 | Drawdown analysis captures max drawdown, peak index (including initial wealth `-1`), trough index, duration, and recovery index | Unit tests in `tests/unit/test_portfolio.py` |
| P6-AC-06 | Sharpe, Sortino, and Calmar require explicit `periods_per_year` and return `None` when mathematically undefined | Unit tests in `tests/unit/test_portfolio.py` |
| P6-AC-07 | Benchmark-relative analytics compute exact active return, tracking error, IR, beta, alpha, correlation, and up/down capture (returning `None` on zero variance) | Unit tests in `tests/unit/test_portfolio.py` |
| P6-AC-08 | Concentration metrics compute largest position, top-N, HHI, effective N, and optional diversification ratio | Unit tests in `tests/unit/test_portfolio.py` |
| P6-AC-09 | Rebalancing utility computes exact weight deltas, target/trade values, turnover, cash delta, and `cost_bps` estimate | Unit tests in `tests/unit/test_portfolio.py` |
| P6-AC-10 | `simulate_portfolio_gbm` reuses Phase 4 `simulate_correlated_gbm`, is bit-exact reproducible for a fixed `root_seed`, and reports valid `probability_of_loss` and CI summary | Unit tests in `tests/unit/test_portfolio.py` |
| P6-AC-11 | Ruff check passes cleanly on all Phase 6 files (`All checks passed!`) | `ruff check` |
| P6-AC-12 | Import-linter preserves all 11 ADR-002/ADR-014 architecture contracts (`11 kept, 0 broken`) | `lint-imports` |
| P6-AC-13 | Full backend suite passes with zero regressions against baseline (`433 passed, 9 skipped` prior to Phase 6) | `pytest -q` |
| P6-AC-14 | No modifications to Phase 2–5 code, original worktree, or the 4 protected Phase 1 administrative files | `git status` & `git diff` |
