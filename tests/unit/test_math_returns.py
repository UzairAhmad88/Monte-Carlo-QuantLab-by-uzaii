"""Independent mathematical reference tests for Phase 3, Step 3.1 (zero infrastructure)."""

from __future__ import annotations

import math
import warnings

import numpy as np
import pandas as pd
import pytest

from quantlab.analytics import returns as analytics_returns
from quantlab.engine.math import (
    annualized_mean_arithmetic,
    annualized_volatility,
    as_float64_1d,
    cagr,
    cumulative_log_return,
    cumulative_log_returns_series,
    cumulative_simple_return,
    cumulative_simple_returns_series,
    log_returns,
    log_to_simple_returns,
    simple_returns,
    simple_to_log_returns,
    validate_annualization_basis,
    validate_positive_prices,
    validate_same_shape,
)


def test_simple_and_log_returns_known_sequences() -> None:
    prices = [100.0, 110.0, 99.0, 99.0]
    sr = simple_returns(prices)
    lr = log_returns(prices)

    assert sr.dtype == np.float64
    assert lr.dtype == np.float64
    np.testing.assert_allclose(sr, [0.10, -0.10, 0.0], rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(
        lr,
        [math.log(1.10), math.log(0.90), 0.0],
        rtol=1e-12,
        atol=1e-12,
    )
    # Exact identity: r_t = ln(1 + R_t)
    np.testing.assert_allclose(lr, simple_to_log_returns(sr), rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(sr, log_to_simple_returns(lr), rtol=1e-12, atol=1e-12)


def test_small_return_equivalence_and_extreme_price_stability() -> None:
    prices = [100.0, 100.0001]
    sr = simple_returns(prices)
    lr = log_returns(prices)
    assert math.isclose(float(lr[0]), float(sr[0]), rel_tol=1e-5)

    # Huge positive prices should not overflow difference-of-logs calculation.
    huge = [1e200, 1.05e200]
    np.testing.assert_allclose(log_returns(huge), [math.log(1.05)], rtol=1e-12)


def test_cumulative_returns_consistency_and_total_loss() -> None:
    prices = [100.0, 120.0, 90.0, 108.0]
    sr = simple_returns(prices)
    lr = log_returns(prices)

    cum_s = cumulative_simple_return(sr)
    cum_l = cumulative_log_return(lr)
    assert cum_s == pytest.approx(0.08, rel=1e-12, abs=1e-12)
    assert cum_l == pytest.approx(math.log(1.08), rel=1e-12, abs=1e-12)
    assert math.expm1(cum_l) == pytest.approx(cum_s, rel=1e-12, abs=1e-12)

    np.testing.assert_allclose(
        cumulative_simple_returns_series(sr),
        [0.20, -0.10, 0.08],
        rtol=1e-12,
        atol=1e-12,
    )
    np.testing.assert_allclose(
        cumulative_log_returns_series(lr),
        [math.log(1.2), math.log(0.9), math.log(1.08)],
        rtol=1e-12,
        atol=1e-12,
    )

    # -100% total loss is valid for cumulative_simple_return, invalid for log conversion.
    assert cumulative_simple_return([0.10, -1.0, 0.50]) == -1.0
    with pytest.raises(ValueError, match="strictly greater than -1.0"):
        simple_to_log_returns([0.10, -1.0])


def test_annualization_and_cagr_distinct_semantics() -> None:
    # +50% then -50%: arithmetic mean is 0%, CAGR is (0.75)**(1/2) - 1 = -13.397...%
    prices = [100.0, 150.0, 75.0]
    sr = simple_returns(prices)

    arith_mean = annualized_mean_arithmetic(sr, periods_per_year=1.0, basis="calendar_time")
    compounded = cagr(100.0, 75.0, elapsed_years=2.0)
    assert arith_mean == pytest.approx(0.0, abs=1e-12)
    assert compounded == pytest.approx(math.sqrt(0.75) - 1.0, rel=1e-12)
    assert arith_mean != pytest.approx(compounded, abs=1e-2)

    # Volatility scaling with explicit periods_per_year (e.g. 4 quarterly periods).
    q_rets = [0.01, -0.01, 0.02, -0.02]
    expected_vol = float(np.std(q_rets, ddof=1) * math.sqrt(4.0))
    assert (
        annualized_volatility(q_rets, periods_per_year=4.0, basis="calendar_time", ddof=1)
        == pytest.approx(expected_vol, rel=1e-12)
    )


@pytest.mark.parametrize(
    "bad_prices",
    [
        [],
        [100.0],
        [100.0, 0.0],
        [100.0, -10.0],
        [100.0, float("nan")],
        [100.0, float("inf")],
        [100.0, float("-inf")],
        [[100.0, 101.0]],
        ["100", "101"],
        [True, False],
        [1 + 2j, 2 + 3j],
    ],
)
def test_invalid_prices_rejected(bad_prices: object) -> None:
    with pytest.raises(ValueError):
        validate_positive_prices(bad_prices)
    with pytest.raises(ValueError):
        simple_returns(bad_prices)
    with pytest.raises(ValueError):
        log_returns(bad_prices)


def test_validation_scalar_and_shape_guards() -> None:
    with pytest.raises(ValueError, match="periods_per_year"):
        annualized_mean_arithmetic([0.01], periods_per_year=0, basis="trading_sessions")
    with pytest.raises(ValueError, match="periods_per_year"):
        annualized_volatility([0.01, 0.02], periods_per_year=-252, basis="trading_sessions")
    with pytest.raises(ValueError, match="elapsed_years"):
        cagr(100.0, 110.0, elapsed_years=0.0)
    with pytest.raises(ValueError, match="annualization basis"):
        validate_annualization_basis("lunar_calendar")
    with pytest.raises(ValueError, match="overflow"):
        log_to_simple_returns([1000.0])
    with pytest.raises(ValueError, match="identical shapes"):
        validate_same_shape(np.array([1.0, 2.0]), np.array([1.0, 2.0, 3.0]))
    with pytest.raises(TypeError, match="1D numeric sequence"):
        as_float64_1d("1234")
    with pytest.raises(ValueError, match="non-negative integer"):
        annualized_volatility([0.01, 0.02], periods_per_year=4, basis="intraday", ddof=-1)
    with pytest.raises(ValueError, match="at least 2 observation"):
        annualized_volatility([0.01], periods_per_year=4, basis="intraday", ddof=1)


def test_analytics_returns_alignment_and_missing_data_policy() -> None:
    idx = pd.date_range("2026-01-01", periods=4, freq="D", tz="UTC")
    s = pd.Series([100.0, 110.0, 121.0, 121.0], index=idx)

    sr = analytics_returns.simple_returns(s)
    lr = analytics_returns.log_returns(s)
    assert sr.index.equals(idx[1:])
    assert lr.index.equals(idx[1:])
    np.testing.assert_allclose(sr.to_numpy(), [0.10, 0.10, 0.0], rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(
        lr.to_numpy(),
        [math.log(1.10), math.log(1.10), 0.0],
        rtol=1e-12,
        atol=1e-12,
    )
    assert analytics_returns.cumulative_simple_return(sr) == pytest.approx(0.21, rel=1e-12)
    assert analytics_returns.cumulative_log_return(lr) == pytest.approx(math.log(1.21), rel=1e-12)
    assert analytics_returns.annualized_volatility(sr, 365) == pytest.approx(
        float(sr.std(ddof=1) * math.sqrt(365.0)), rel=1e-12
    )
    assert analytics_returns.cagr(100.0, 121.0, elapsed_years=2.0) == pytest.approx(0.10, rel=1e-12)

    # Missing observation: default raises; preserve_nan keeps gaps unbridged.
    s_gap = pd.Series([100.0, np.nan, 110.0, 121.0], index=idx)
    with pytest.raises(ValueError, match="missing \\(NaN\\)"):
        analytics_returns.simple_returns(s_gap)

    sr_gap = analytics_returns.simple_returns(s_gap, missing_policy="preserve_nan")
    assert sr_gap.index.equals(idx[1:])
    assert math.isnan(float(sr_gap.iloc[0]))
    assert math.isnan(float(sr_gap.iloc[1]))
    assert float(sr_gap.iloc[2]) == pytest.approx(0.10, rel=1e-12)

    # Duplicate and non-monotonic indexes rejected by default.
    dup_idx = pd.DatetimeIndex([idx[0], idx[0], idx[1]])
    with pytest.raises(ValueError, match="duplicate"):
        analytics_returns.simple_returns(pd.Series([100.0, 101.0, 102.0], index=dup_idx))

    rev_idx = pd.DatetimeIndex([idx[2], idx[1], idx[0]])
    with pytest.raises(ValueError, match="monotonically increasing"):
        analytics_returns.log_returns(pd.Series([100.0, 101.0, 102.0], index=rev_idx))


def test_engine_and_analytics_parity_and_secondary_coverage() -> None:
    idx = pd.date_range("2026-01-01", periods=5, freq="D", tz="UTC")
    prices = [100.0, 110.0, 99.0, 108.9, 108.9]
    s = pd.Series(prices, index=idx, name="close")

    sr_e = simple_returns(prices)
    sr_a = analytics_returns.simple_returns(s)
    assert sr_a.name == "close"
    assert sr_a.index.equals(idx[1:])
    np.testing.assert_allclose(sr_a.to_numpy(), sr_e, rtol=1e-12, atol=1e-12)

    lr_e = log_returns(prices)
    lr_a = analytics_returns.log_returns(s)
    assert lr_a.name == "close"
    assert lr_a.index.equals(idx[1:])
    np.testing.assert_allclose(lr_a.to_numpy(), lr_e, rtol=1e-12, atol=1e-12)

    assert analytics_returns.cumulative_simple_return(sr_a) == pytest.approx(
        cumulative_simple_return(sr_e), rel=1e-12, abs=1e-12
    )
    assert analytics_returns.cumulative_log_return(lr_a) == pytest.approx(
        cumulative_log_return(lr_e), rel=1e-12, abs=1e-12
    )
    assert analytics_returns.annualized_mean_arithmetic(
        sr_a, 4.0, basis="calendar_time"
    ) == pytest.approx(
        annualized_mean_arithmetic(sr_e, periods_per_year=4.0, basis="calendar_time"),
        rel=1e-12,
        abs=1e-12,
    )
    for ddof in (0, 1):
        expected_vol = float(np.std(sr_e, ddof=ddof) * math.sqrt(4.0))
        eng_vol = annualized_volatility(sr_e, periods_per_year=4.0, basis="calendar_time", ddof=ddof)
        ana_vol = analytics_returns.annualized_volatility(
            sr_a, 4.0, basis="calendar_time", ddof=ddof
        )
        assert eng_vol == pytest.approx(expected_vol, rel=1e-12)
        assert ana_vol == pytest.approx(expected_vol, rel=1e-12)

    assert analytics_returns.cagr(100.0, 108.9, elapsed_years=2.0) == pytest.approx(
        cagr(100.0, 108.9, elapsed_years=2.0), rel=1e-12
    )
    assert analytics_returns.cumulative_simple_return(pd.Series([0.10, -1.0, 0.50])) == -1.0


@pytest.mark.parametrize("bad_scalar", ["100", b"100", None, True, 1 + 2j])
def test_strict_scalar_type_parity(bad_scalar: object) -> None:
    s = pd.Series([0.01, 0.02])
    with pytest.raises(TypeError):
        cagr(bad_scalar, 110.0, elapsed_years=1.0)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        analytics_returns.cagr(bad_scalar, 110.0, elapsed_years=1.0)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        analytics_returns.annualized_volatility(s, bad_scalar)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        analytics_returns.annualized_mean_arithmetic(s, bad_scalar)  # type: ignore[arg-type]


def test_analytics_rejects_non_numeric_return_series() -> None:
    bad = pd.Series(["0.1", "0.2"])
    with pytest.raises(ValueError, match="real numeric dtype"):
        analytics_returns.cumulative_simple_return(bad)
    with pytest.raises(ValueError, match="real numeric dtype"):
        analytics_returns.cumulative_log_return(bad)
    with pytest.raises(ValueError, match="real numeric dtype"):
        analytics_returns.annualized_mean_arithmetic(bad, 4.0)
    with pytest.raises(ValueError, match="real numeric dtype"):
        analytics_returns.annualized_volatility(bad, 4.0)


def test_simple_returns_overflow_raises_without_runtime_warning() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", RuntimeWarning)
        with pytest.raises(ValueError, match="non-finite"):
            simple_returns([1e-300, 1e300])
    assert not [w for w in caught if issubclass(w.category, RuntimeWarning)]
