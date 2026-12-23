"""Comprehensive unit, reference, edge-case, and reproducibility tests for Phase 6 Portfolio Analytics."""

from __future__ import annotations

import math

import numpy as np
import pytest

from quantlab.engine.portfolio import (
    PortfolioConfig,
    analyze_against_benchmark,
    analyze_concentration,
    buy_and_hold_portfolio_returns,
    calmar_ratio,
    compute_rebalance_trades,
    drawdown_analysis,
    portfolio_covariance_and_correlation,
    portfolio_cumulative_return,
    portfolio_performance_summary,
    portfolio_variance,
    portfolio_volatility,
    portfolio_wealth_index,
    rebalanced_portfolio_returns,
    risk_contributions,
    sharpe_ratio,
    simulate_portfolio_gbm,
    sortino_ratio,
    validate_return_matrix,
)
from quantlab.engine.processes.time_grid import TimeGrid

# ---------------------------------------------------------------------------
# Step 6.1 — PortfolioConfig & return matrix validation
# ---------------------------------------------------------------------------


def test_portfolio_config_valid_long_only_and_with_cash() -> None:
    cfg = PortfolioConfig(asset_ids=("PSO", "HBL"), weights=(0.6, 0.4))
    assert cfg.n_assets == 2
    assert cfg.cash_weight == 0.0
    assert np.allclose(cfg.weights_array, [0.6, 0.4])

    cfg_cash = PortfolioConfig(
        asset_ids=("PSO", "HBL"), weights=(0.5, 0.3), cash_weight=0.2
    )
    assert math.isclose(sum(cfg_cash.weights) + cfg_cash.cash_weight, 1.0, abs_tol=1e-12)


def test_portfolio_config_valid_long_short() -> None:
    cfg = PortfolioConfig(
        asset_ids=("A", "B", "C"), weights=(0.8, 0.5, -0.3), allow_short=True
    )
    assert cfg.allow_short is True
    assert cfg.n_assets == 3


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"asset_ids": (), "weights": ()}, "non-empty tuple"),
        ({"asset_ids": ("A", "A"), "weights": (0.5, 0.5)}, "duplicate"),
        ({"asset_ids": ("A", " "), "weights": (0.5, 0.5)}, "non-empty string"),
        ({"asset_ids": ("A", "B"), "weights": (1.0,)}, "length"),
        ({"asset_ids": ("A", "B"), "weights": (1.2, -0.2)}, "Negative weights"),
        ({"asset_ids": ("A", "B"), "weights": (0.6, 0.6)}, "sum to 1.0"),
        ({"asset_ids": ("A", "B"), "weights": (0.5, 0.5), "cash_weight": -0.1}, "Negative cash_weight"),
        ({"asset_ids": ("A", "B"), "weights": (0.5, 0.5), "weight_tol": -1e-6}, "weight_tol"),
    ],
)
def test_portfolio_config_invalid_inputs_rejected(kwargs: dict, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        PortfolioConfig(**kwargs)


def test_portfolio_config_rejects_nan_and_non_bool_allow_short() -> None:
    with pytest.raises(ValueError):
        PortfolioConfig(asset_ids=("A", "B"), weights=(0.5, float("nan")))
    with pytest.raises(TypeError, match="allow_short"):
        PortfolioConfig(asset_ids=("A", "B"), weights=(0.5, 0.5), allow_short=1)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="cash_weight"):
        PortfolioConfig(asset_ids=("A", "B"), weights=(0.5, 0.5), cash_weight=True)  # type: ignore[arg-type]


def test_validate_return_matrix_edge_cases() -> None:
    mat = validate_return_matrix([[0.01, -0.02], [0.03, 0.01]], n_assets=2)
    assert mat.shape == (2, 2)
    assert mat.dtype == np.float64

    with pytest.raises(ValueError, match="2D"):
        validate_return_matrix([0.01, 0.02])
    with pytest.raises(ValueError, match="at least 1 row"):
        validate_return_matrix(np.empty((0, 2)))
    with pytest.raises(ValueError, match="finite"):
        validate_return_matrix([[0.01, np.nan]])
    with pytest.raises(ValueError, match="column count"):
        validate_return_matrix([[0.01, 0.02]], n_assets=3)


# ---------------------------------------------------------------------------
# Step 6.2 — Rebalanced vs Buy-and-Hold Returns
# ---------------------------------------------------------------------------


def test_rebalanced_equal_and_unequal_weights() -> None:
    rets = np.array([[0.10, -0.10], [0.05, 0.05], [-0.02, 0.04]])
    eq = rebalanced_portfolio_returns(rets, [0.5, 0.5])
    assert np.allclose(eq, [0.0, 0.05, 0.01], atol=1e-12)

    uneq = rebalanced_portfolio_returns(rets, [0.7, 0.3])
    assert np.allclose(uneq, [0.04, 0.05, -0.002], atol=1e-12)

    with_cash = rebalanced_portfolio_returns(rets, [0.5, 0.3], cash_weight=0.2, cash_return=0.01)
    assert np.allclose(with_cash, rets @ np.array([0.5, 0.3]) + 0.002, atol=1e-12)


def test_buy_and_hold_drifts_weights_vs_constant_weight_rebalanced() -> None:
    # Asset 0 doubles in period 1 while Asset 1 is flat -> weight drifts from 0.5 to 2/3.
    rets = np.array([[1.0, 0.0], [0.10, -0.10]])
    cfg = PortfolioConfig(asset_ids=("A", "B"), weights=(0.5, 0.5))

    bh = buy_and_hold_portfolio_returns(rets, cfg, initial_wealth=100.0)
    reb = rebalanced_portfolio_returns(rets, cfg.weights_array)

    # Period 1: both earn +50%.
    assert math.isclose(bh.portfolio_returns[0], 0.50, abs_tol=1e-12)
    assert math.isclose(reb[0], 0.50, abs_tol=1e-12)
    assert np.allclose(bh.drifted_weights[0], [2.0 / 3.0, 1.0 / 3.0], atol=1e-12)

    # Period 2: drifted weights (2/3, 1/3) yield (2/3)*0.10 + (1/3)*(-0.10) = +1/30,
    # whereas constant-weight rebalanced yields 0.0.
    assert math.isclose(bh.portfolio_returns[1], 1.0 / 30.0, abs_tol=1e-12)
    assert math.isclose(reb[1], 0.0, abs_tol=1e-12)
    assert np.allclose(bh.wealth_index, [150.0, 155.0], atol=1e-12)


def test_wealth_index_and_cumulative_return() -> None:
    r = np.array([0.10, -0.10, 0.20])
    w = portfolio_wealth_index(r, initial_wealth=100.0)
    assert np.allclose(w, [110.0, 99.0, 118.8], atol=1e-12)
    assert math.isclose(portfolio_cumulative_return(r), 0.188, abs_tol=1e-12)


# ---------------------------------------------------------------------------
# Step 6.3 — Portfolio Variance, Volatility, Covariance & Euler Risk Contributions
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("rho", [1.0, 0.0, -1.0, 0.3])
def test_two_asset_portfolio_volatility_analytical_correlations(rho: float) -> None:
    w = np.array([0.6, 0.4])
    s1, s2 = 0.20, 0.30
    cov = np.array([[s1 * s1, rho * s1 * s2], [rho * s1 * s2, s2 * s2]])
    expected_var = (w[0] * s1) ** 2 + (w[1] * s2) ** 2 + 2.0 * w[0] * w[1] * rho * s1 * s2
    assert math.isclose(portfolio_variance(w, cov), expected_var, abs_tol=1e-14)
    # Near zero variance (rho=-1.0), O(eps) ~ 2e-18 yields sqrt(var) ~ 1.4e-9.
    assert math.isclose(portfolio_volatility(w, cov), math.sqrt(expected_var), abs_tol=1e-8)


def test_perfect_negative_correlation_zero_volatility_hedge() -> None:
    # Exact binary fractions -> IEEE-754 variance is strictly 0.0.
    s1, s2 = 0.25, 0.25
    w = np.array([0.5, 0.5])
    cov = np.array([[s1 * s1, -s1 * s2], [-s1 * s2, s2 * s2]])
    assert portfolio_variance(w, cov) == 0.0
    assert portfolio_volatility(w, cov) == 0.0
    with pytest.raises(ValueError, match="zero"):
        risk_contributions(w, cov)

    # Decimal fractions -> variance is O(eps) ~ 2e-18, volatility ~ 1.4e-9.
    # risk_contributions must also reject this scale-invariant near-zero volatility hedge.
    s1d, s2d = 0.20, 0.30
    wd = np.array([s2d / (s1d + s2d), s1d / (s1d + s2d)])
    covd = np.array([[s1d * s1d, -s1d * s2d], [-s1d * s2d, s2d * s2d]])
    assert math.isclose(portfolio_variance(wd, covd), 0.0, abs_tol=1e-15)
    assert math.isclose(portfolio_volatility(wd, covd), 0.0, abs_tol=1e-8)
    with pytest.raises(ValueError, match="zero"):
        risk_contributions(wd, covd)


def test_euler_risk_contributions_sum_identities() -> None:
    w = np.array([0.5, 0.3, 0.2])
    cov = np.array(
        [
            [0.04, 0.01, 0.005],
            [0.01, 0.09, 0.015],
            [0.005, 0.015, 0.0225],
        ]
    )
    rc = risk_contributions(w, cov)
    assert math.isclose(rc.portfolio_variance, float(w @ cov @ w), abs_tol=1e-15)
    assert math.isclose(np.sum(rc.component_risk_contribution), rc.portfolio_volatility, abs_tol=1e-14)
    assert math.isclose(np.sum(rc.percentage_risk_contribution), 1.0, abs_tol=1e-14)


def test_portfolio_variance_rejects_non_psd_matrix() -> None:
    indef = np.array([[1.0, 2.0], [2.0, 1.0]])
    with pytest.raises(ValueError, match="not positive semidefinite"):
        portfolio_variance([0.5, 0.5], indef)


def test_portfolio_covariance_and_correlation_delegation() -> None:
    rng = np.random.default_rng(7)
    rets = rng.normal(0.0, 0.02, size=(120, 3))
    cov, corr = portfolio_covariance_and_correlation(rets)
    assert cov.shape == (3, 3)
    assert corr.shape == (3, 3)
    assert np.allclose(np.diag(corr), 1.0, atol=1e-12)
    assert np.allclose(cov, np.cov(rets, rowvar=False, ddof=1), atol=1e-14)


# ---------------------------------------------------------------------------
# Step 6.4 — Drawdown, Sharpe, Sortino, Calmar & Performance Summary
# ---------------------------------------------------------------------------


def test_drawdown_analysis_peak_trough_duration_and_recovery() -> None:
    # Wealth: 1.0 -> 1.10 (idx 0, peak) -> 0.88 (idx 1, -20%) -> 0.99 (idx 2) -> 1.10 (idx 3, recovery)
    r = np.array([0.10, -0.20, 0.125, 1.0 / 9.0])
    dd = drawdown_analysis(r)
    assert math.isclose(dd.max_drawdown, -0.20, abs_tol=1e-12)
    assert dd.peak_index == 0
    assert dd.trough_index == 1
    assert dd.max_drawdown_duration == 1
    assert dd.recovery_index == 3


def test_drawdown_captures_period_zero_loss() -> None:
    r = np.array([-0.10, 0.05, 0.10])
    dd = drawdown_analysis(r)
    assert math.isclose(dd.max_drawdown, -0.10, abs_tol=1e-12)
    assert dd.peak_index == -1
    assert dd.trough_index == 0
    assert dd.recovery_index == 2


def test_ratios_undefined_return_none() -> None:
    const = np.array([0.01, 0.01, 0.01, 0.01])
    assert sharpe_ratio(const, periods_per_year=252.0) is None
    assert sortino_ratio(const, periods_per_year=252.0) is None
    assert calmar_ratio(const, periods_per_year=252.0) is None


def test_performance_summary_values_and_explicit_annualization() -> None:
    r = np.array([0.02, -0.01, 0.03, -0.02, 0.015, 0.005])
    s = portfolio_performance_summary(r, periods_per_year=12.0, risk_free_rate_per_period=0.002)
    assert s.n_periods == 6
    assert s.periods_per_year == 12.0
    expected_total = float(np.prod(1.0 + r) - 1.0)
    assert math.isclose(s.total_return, expected_total, abs_tol=1e-14)
    expected_cagr = (1.0 + expected_total) ** (12.0 / 6.0) - 1.0
    assert math.isclose(s.cagr, expected_cagr, abs_tol=1e-13)
    assert s.sharpe_ratio is not None
    assert s.sortino_ratio is not None
    assert s.calmar_ratio is not None
    assert math.isclose(s.calmar_ratio, s.cagr / abs(s.max_drawdown), abs_tol=1e-13)


# ---------------------------------------------------------------------------
# Step 6.5 — Benchmark-Relative Analytics
# ---------------------------------------------------------------------------


def test_benchmark_analytics_perfect_tracking_and_scaled_beta() -> None:
    rb = np.array([0.02, -0.01, 0.03, -0.02, 0.01, 0.015])
    same = analyze_against_benchmark(rb, rb, periods_per_year=252.0)
    assert math.isclose(same.tracking_error_annualized, 0.0, abs_tol=1e-15)
    assert same.information_ratio is None
    assert same.beta is not None and math.isclose(same.beta, 1.0, abs_tol=1e-12)
    assert same.alpha_annualized is not None and math.isclose(same.alpha_annualized, 0.0, abs_tol=1e-12)
    assert same.correlation is not None and math.isclose(same.correlation, 1.0, abs_tol=1e-12)
    assert same.up_capture is not None and math.isclose(same.up_capture, 1.0, abs_tol=1e-12)
    assert same.down_capture is not None and math.isclose(same.down_capture, 1.0, abs_tol=1e-12)

    # rp = 1.5 * rb + 0.001
    rp = 1.5 * rb + 0.001
    scaled = analyze_against_benchmark(rp, rb, periods_per_year=12.0)
    assert scaled.beta is not None and math.isclose(scaled.beta, 1.5, abs_tol=1e-12)
    assert scaled.alpha_annualized is not None and math.isclose(scaled.alpha_annualized, 0.012, abs_tol=1e-12)
    assert scaled.information_ratio is not None

    # Flat benchmark -> beta/alpha/correlation/capture undefined (None)
    flat_b = np.zeros(5)
    flat = analyze_against_benchmark([0.01, -0.01, 0.02, 0.0, 0.01], flat_b, periods_per_year=12.0)
    assert flat.beta is None
    assert flat.alpha_annualized is None
    assert flat.correlation is None
    assert flat.up_capture is None
    assert flat.down_capture is None


# ---------------------------------------------------------------------------
# Step 6.6 — Allocation & Concentration
# ---------------------------------------------------------------------------


def test_concentration_metrics_equal_weight_and_single_asset() -> None:
    eq4 = analyze_concentration([0.25, 0.25, 0.25, 0.25], top_n=2)
    assert math.isclose(eq4.largest_position, 0.25, abs_tol=1e-12)
    assert math.isclose(eq4.top_n_concentration, 0.50, abs_tol=1e-12)
    assert math.isclose(eq4.hhi, 0.25, abs_tol=1e-12)
    assert math.isclose(eq4.effective_n_holdings, 4.0, abs_tol=1e-12)
    assert eq4.diversification_ratio is None

    single = analyze_concentration([1.0, 0.0, 0.0], top_n=3)
    assert math.isclose(single.hhi, 1.0, abs_tol=1e-12)
    assert math.isclose(single.effective_n_holdings, 1.0, abs_tol=1e-12)

    cov = np.array([[0.04, 0.0], [0.0, 0.04]])
    div = analyze_concentration([0.5, 0.5], cov_matrix=cov)
    assert div.diversification_ratio is not None
    assert math.isclose(div.diversification_ratio, math.sqrt(2.0), abs_tol=1e-12)


# ---------------------------------------------------------------------------
# Step 6.7 — Pure Mathematical Rebalancing Utility
# ---------------------------------------------------------------------------


def test_rebalance_trades_turnover_cash_delta_and_cost() -> None:
    res = compute_rebalance_trades(
        current_weights=[0.7, 0.3],
        target_weights=[0.5, 0.5],
        portfolio_value=100_000.0,
        cost_bps=10.0,  # 0.10%
    )
    assert np.allclose(res.weight_deltas, [-0.2, 0.2], atol=1e-12)
    assert np.allclose(res.target_values, [50_000.0, 50_000.0], atol=1e-12)
    assert np.allclose(res.trade_values, [-20_000.0, 20_000.0], atol=1e-12)
    assert math.isclose(res.turnover, 0.2, abs_tol=1e-12)
    assert math.isclose(res.cash_delta, 0.0, abs_tol=1e-9)
    # Gross traded = 40,000; 10 bps = 40.0
    assert math.isclose(res.estimated_cost, 40.0, abs_tol=1e-12)


# ---------------------------------------------------------------------------
# Step 6.8 — Reproducible Portfolio Monte Carlo (Phase 4 integration)
# ---------------------------------------------------------------------------


def test_simulate_portfolio_gbm_reproducible_and_valid_summary() -> None:
    cfg = PortfolioConfig(asset_ids=("PSO", "HBL", "OGDC"), weights=(0.5, 0.3, 0.2))
    grid = TimeGrid.from_steps(0.0, 1.0, 52)
    corr = np.array(
        [
            [1.0, 0.4, 0.2],
            [0.4, 1.0, 0.3],
            [0.2, 0.3, 1.0],
        ]
    )
    res1 = simulate_portfolio_gbm(
        cfg,
        grid,
        s0=[100.0, 150.0, 80.0],
        mu=[0.08, 0.07, 0.09],
        sigma=[0.20, 0.22, 0.25],
        correlation_matrix=corr,
        n_paths=2000,
        root_seed=42,
        initial_wealth=1_000_000.0,
    )
    res2 = simulate_portfolio_gbm(
        cfg,
        grid,
        s0=[100.0, 150.0, 80.0],
        mu=[0.08, 0.07, 0.09],
        sigma=[0.20, 0.22, 0.25],
        correlation_matrix=corr,
        n_paths=2000,
        root_seed=42,
        initial_wealth=1_000_000.0,
    )
    assert res1.terminal_wealth.shape == (2000,)
    assert np.array_equal(res1.terminal_wealth, res2.terminal_wealth)
    assert 0.0 <= res1.probability_of_loss <= 1.0
    assert res1.root_seed == 42
    assert res1.bit_generator == "PCG64"
    assert res1.summary.ci_low <= res1.summary.mean <= res1.summary.ci_high
    # Expected terminal wealth E[W_T] = W_0 * sum_i w_i * exp(mu_i * T)
    expected_mean = 1_000_000.0 * (
        0.5 * math.exp(0.08) + 0.3 * math.exp(0.07) + 0.2 * math.exp(0.09)
    )
    assert abs(res1.summary.mean - expected_mean) / expected_mean < 0.03


def test_simulate_portfolio_gbm_mismatched_s0_rejected() -> None:
    cfg = PortfolioConfig(asset_ids=("A", "B"), weights=(0.5, 0.5))
    grid = TimeGrid.from_steps(0.0, 1.0, 10)
    with pytest.raises(ValueError, match="s0 length"):
        simulate_portfolio_gbm(
            cfg,
            grid,
            s0=[100.0],
            mu=[0.05, 0.05],
            sigma=[0.2, 0.2],
            correlation_matrix=np.eye(2),
            n_paths=100,
            root_seed=1,
        )


def test_review_regressions_scalar_validation_and_mc_edge_cases() -> None:
    # Finite scalar guards on cash_return, cash_weight, risk_free_rate_per_period, target_return
    rets = np.array([[0.01, -0.01], [0.02, 0.01]])
    cfg = PortfolioConfig(asset_ids=("A", "B"), weights=(0.5, 0.5))
    with pytest.raises(ValueError, match="cash_return"):
        rebalanced_portfolio_returns(rets, [0.5, 0.5], cash_return=float("nan"))
    with pytest.raises(ValueError, match="cash_weight"):
        rebalanced_portfolio_returns(rets, [0.5, 0.5], cash_weight=float("inf"))
    with pytest.raises(ValueError, match="cash_return"):
        buy_and_hold_portfolio_returns(rets, cfg, cash_return=float("nan"))
    with pytest.raises(TypeError, match="risk_free_rate_per_period"):
        sharpe_ratio([0.01, 0.02, -0.01], periods_per_year=252.0, risk_free_rate_per_period=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="target_return_per_period"):
        sortino_ratio([0.01, 0.02, -0.01], periods_per_year=252.0, target_return_per_period=float("nan"))
    with pytest.raises(ValueError, match="risk_free_rate_per_period"):
        analyze_against_benchmark(
            [0.01, 0.02, -0.01],
            [0.01, 0.015, -0.005],
            periods_per_year=252.0,
            risk_free_rate_per_period=float("inf"),
        )

    # Wrong cov_matrix shape rejected cleanly in analyze_concentration
    with pytest.raises(ValueError, match="does not match"):
        analyze_concentration([0.5, 0.5], cov_matrix=np.eye(3))

    # Zero-volatility deterministic GBM portfolio
    grid = TimeGrid.from_steps(0.0, 1.0, 10)
    zero_vol = simulate_portfolio_gbm(
        cfg,
        grid,
        s0=[100.0, 100.0],
        mu=[0.05, 0.05],
        sigma=[0.0, 0.0],
        correlation_matrix=np.eye(2),
        n_paths=50,
        root_seed=7,
        initial_wealth=1_000.0,
    )
    expected_det = 1_000.0 * math.exp(0.05)
    assert np.allclose(zero_vol.terminal_wealth, expected_det, atol=1e-10)
    assert zero_vol.summary.std == 0.0
    assert zero_vol.probability_of_loss == 0.0

    # Cash-only portfolio (weights=(0.0,), cash_weight=1.0) earns 0.0 drift
    cash_cfg = PortfolioConfig(asset_ids=("CASH_REF",), weights=(0.0,), cash_weight=1.0)
    cash_mc = simulate_portfolio_gbm(
        cash_cfg,
        grid,
        s0=[100.0],
        mu=[0.10],
        sigma=[0.30],
        correlation_matrix=np.eye(1),
        n_paths=50,
        root_seed=7,
        initial_wealth=500.0,
    )
    assert np.allclose(cash_mc.terminal_wealth, 500.0, atol=1e-12)
    assert cash_mc.probability_of_loss == 0.0

    # Strongly negative drift -> high probability of loss
    neg_mc = simulate_portfolio_gbm(
        cfg,
        grid,
        s0=[100.0, 100.0],
        mu=[-0.50, -0.50],
        sigma=[0.10, 0.10],
        correlation_matrix=np.eye(2),
        n_paths=200,
        root_seed=9,
        initial_wealth=100.0,
    )
    assert neg_mc.probability_of_loss > 0.99
