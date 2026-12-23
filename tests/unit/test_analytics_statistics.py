"""Analytics descriptive statistics and engine parity tests (Step 3.2)."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest

from quantlab.analytics import statistics as a_stats
from quantlab.engine.math import statistics as e_stats


def test_engine_and_analytics_statistics_parity() -> None:
    data = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    s = pd.Series(data, name="returns")
    snapshot = s.copy()

    assert a_stats.count(s) == e_stats.count(data)
    assert a_stats.total_sum(s) == pytest.approx(e_stats.total_sum(data), rel=1e-12)
    assert a_stats.mean(s) == pytest.approx(e_stats.mean(data), rel=1e-12)
    assert a_stats.median(s) == pytest.approx(e_stats.median(data), rel=1e-12)
    assert a_stats.minimum(s) == pytest.approx(e_stats.minimum(data), rel=1e-12)
    assert a_stats.maximum(s) == pytest.approx(e_stats.maximum(data), rel=1e-12)
    assert a_stats.value_range(s) == pytest.approx(e_stats.value_range(data), rel=1e-12)
    for ddof in (0, 1):
        assert a_stats.variance(s, ddof=ddof) == pytest.approx(
            e_stats.variance(data, ddof=ddof), rel=1e-12
        )
        assert a_stats.standard_deviation(s, ddof=ddof) == pytest.approx(
            e_stats.standard_deviation(data, ddof=ddof), rel=1e-12
        )
        assert a_stats.standard_error(s, ddof=ddof) == pytest.approx(
            e_stats.standard_error(data, ddof=ddof), rel=1e-12
        )
    assert a_stats.quantile(s, 0.25) == pytest.approx(e_stats.quantile(data, 0.25), rel=1e-12)
    assert a_stats.interquartile_range(s) == pytest.approx(
        e_stats.interquartile_range(data), rel=1e-12
    )
    assert a_stats.skewness(s) == pytest.approx(e_stats.skewness(data), rel=1e-12)
    assert a_stats.kurtosis(s) == pytest.approx(e_stats.kurtosis(data), rel=1e-12)
    assert a_stats.kurtosis(s, fisher=False) == pytest.approx(
        e_stats.kurtosis(data, fisher=False), rel=1e-12
    )
    # Input Series is never mutated
    pd.testing.assert_series_equal(s, snapshot)


def test_dataframe_column_summary_and_missing_policy() -> None:
    df = pd.DataFrame(
        {
            "A": [1.0, 2.0, 3.0, 10.0, 12.0],
            "B": [2.0, np.nan, 4.0, 6.0, 8.0],
        }
    )
    with pytest.raises(ValueError, match="missing \\(NaN\\)"):
        a_stats.column_summary(df)

    summary = a_stats.column_summary(df, ddof=1, missing_policy="drop")
    assert list(summary.columns) == ["A", "B"]
    assert summary.loc["count", "A"] == 5.0
    assert summary.loc["count", "B"] == 4.0
    assert summary.loc["mean", "B"] == pytest.approx(5.0, rel=1e-12)


def test_analytics_statistics_strict_validation() -> None:
    bad = pd.Series(["1.0", "2.0", "3.0", "4.0"])
    with pytest.raises(ValueError, match="real numeric dtype"):
        a_stats.mean(bad)
    with pytest.raises(ValueError, match="real numeric dtype"):
        a_stats.variance(bad)
    with pytest.raises(ValueError, match="infinite"):
        a_stats.mean(pd.Series([1.0, float("inf"), 2.0]), missing_policy="drop")
    with pytest.raises(ValueError, match="constant sample"):
        a_stats.skewness(pd.Series([3.0, 3.0, 3.0, 3.0]))
    with pytest.raises(TypeError, match="pandas DataFrame"):
        a_stats.column_summary([1.0, 2.0])  # type: ignore[arg-type]


def test_analytics_overflow_and_column_summary_fail_closed() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", RuntimeWarning)
        with pytest.raises(ValueError, match="non-finite"):
            a_stats.variance(pd.Series([1e200, 2e200]))
        with pytest.raises(ValueError, match="non-finite"):
            a_stats.standard_error(pd.Series([1e200, 2e200]))
        with pytest.raises(ValueError, match="non-finite"):
            a_stats.value_range(pd.Series([-1e308, 1e308]))
    assert not [w for w in caught if issubclass(w.category, RuntimeWarning)]
    assert a_stats.value_range(pd.Series([-5.0, -1.0])) == pytest.approx(4.0, rel=1e-12)

    dup_df = pd.DataFrame([[1.0, 2.0, 3.0, 4.0], [5.0, 6.0, 7.0, 8.0]], columns=["A", "A", "B", "C"])
    with pytest.raises(ValueError, match="duplicate column names"):
        a_stats.column_summary(dup_df)

    const_df = pd.DataFrame({"good": [1.0, 2.0, 3.0, 4.0, 5.0], "const": [2.0] * 5})
    with pytest.raises(ValueError, match="const"):
        a_stats.column_summary(const_df)

    short_df = pd.DataFrame({"good": [1.0, 2.0, 3.0, 4.0], "short": [1.0, 2.0, 3.0, np.nan]})
    with pytest.raises(ValueError, match="short"):
        a_stats.column_summary(short_df, missing_policy="drop")
