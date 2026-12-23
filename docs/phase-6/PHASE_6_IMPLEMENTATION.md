# Phase 6 — Implementation Notes

## 1. Module Inventory

Created under `src/quantlab/engine/portfolio/`:

1. `__init__.py` — public exports (24 symbols).
2. `contracts.py` — `PortfolioConfig`, `validate_return_matrix`.
3. `returns.py` — `BuyAndHoldResult`, `rebalanced_portfolio_returns`, `buy_and_hold_portfolio_returns`, `portfolio_wealth_index`, `portfolio_cumulative_return`.
4. `risk.py` — `RiskContributionResult`, `portfolio_variance`, `portfolio_volatility`, `risk_contributions`, `portfolio_covariance_and_correlation`.
5. `metrics.py` — `DrawdownResult`, `PortfolioPerformanceSummary`, `drawdown_analysis`, `sharpe_ratio`, `sortino_ratio`, `calmar_ratio`, `portfolio_performance_summary`.
6. `benchmark.py` — `BenchmarkAnalytics`, `analyze_against_benchmark`.
7. `allocation.py` — `ConcentrationMetrics`, `analyze_concentration`.
8. `rebalancing.py` — `RebalanceResult`, `compute_rebalance_trades`.
9. `simulation.py` — `PortfolioMCResult`, `simulate_portfolio_gbm`.

Test suite:
- `tests/unit/test_portfolio.py`

## 2. Key Mathematical Conventions

- **Portfolio variance:** $\sigma_p^2 = w^\top \Sigma w$, validated via Phase 3 `diagnose_matrix(cov_matrix, tol=tol)` (fail-closed, no silent PSD repair).
- **Euler risk contributions:** $\text{MCR} = (\Sigma w)/\sigma_p$, $\text{CRC}_i = w_i \cdot \text{MCR}_i$, $\text{pct\_RC}_i = \text{CRC}_i / \sigma_p$.
- **Rebalanced vs buy-and-hold:** Rebalanced computes $R_{p,t} = w^\top R_t + w_c r_c$; buy-and-hold updates dollar holdings $V_{i,t} = V_{i,t-1}(1 + R_{i,t})$ and tracks drifted weights $V_{i,t} / \sum V_t$.
- **Sharpe:** $\sqrt{N} \cdot \overline{R - r_f} / s_{R - r_f}$ (with explicit `ddof=1`).
- **Sortino:** $\sqrt{N} \cdot \overline{R - t} / \sqrt{\frac{1}{M}\sum \min(R_i - t, 0)^2}$.
- **Calmar:** $\text{CAGR} / |\text{max\_drawdown}|$.
- **Drawdown:** Running peak includes initial wealth $1.0$ so period-0 losses are captured (`peak_index = -1`).
- **Concentration:** Computed on normalized absolute weights $|w_i| / \sum |w_j|$ for gross-exposure consistency; $\text{HHI} = \sum \tilde{w}_i^2$, $\text{EffN} = 1/\text{HHI}$.
- **Turnover & cost:** $\text{turnover} = \frac{1}{2}\sum |w_i^{\text{target}} - w_i^{\text{curr}}|$; $\text{estimated\_cost} = \left(\sum |\text{trade\_value}_i|\right) \cdot \text{cost\_bps}/10{,}000$.
- **Portfolio MC:** Buy-and-hold terminal wealth $W_T = W_0\left(\sum w_i S_{i,T}/S_{i,0} + w_c\right)$ using Phase 4 `simulate_correlated_gbm` with `PCG64` root seed. `mu` is caller-specified drift matching `TimeGrid` units (physical-measure by default; risk-neutral only when caller passes $r - q$). Uninvested `cash_weight` earns `0.0` return.
- **Benchmark capture ratios:** `up_capture` and `down_capture` use ratios of conditional **arithmetic mean** returns ($\overline{R_p \mid R_b > 0} / \overline{R_b \mid R_b > 0}$ and analogously for $R_b < 0$).
- **Zero-volatility risk contributions:** `risk_contributions` applies a scale-invariant variance guard (`var <= max(tol, 0.0) * max(1.0, sum(w^2) * max(|diag(cov)|))`) so both exact binary and decimal $O(\varepsilon)$ zero-volatility hedges fail closed with `ValueError`.
- **Rebalancing cash semantics:** `cash_delta = -sum((tw - cw) * pv)` (zero for fully invested transitions; positive when raising cash; negative when deploying cash). Supports short weights (`w_i < 0`).

## 3. Reused Phase 3 & Phase 4 Primitives

- Phase 3: `as_float64_1d`, `validate_non_negative_scalar`, `validate_positive_scalar`, `validate_periods_per_year`, `validate_same_shape`, `cumulative_simple_return`, `cagr`, `mean`, `standard_deviation`, `variance`, `covariance`, `pearson_correlation`, `covariance_matrix`, `correlation_matrix`, `diagnose_matrix`, `TimeGrid`, `create_rng`.
- Phase 4: `simulate_correlated_gbm`, `TerminalSummary`, `summarize_terminal_values`.
