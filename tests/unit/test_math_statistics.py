"""Independent reference tests for pure numerical descriptive statistics (Step 3.2)."""

from __future__ import annotations

import math
import warnings

import numpy as np
import pytest
from scipy import stats as scipy_stats

from quantlab.engine.math import (
    count,
    interquartile_range,
    kurtosis,
    maximum,
    mean,
    median,
    minimum,
    quantile,
    skewness,
    standard_deviation,
    standard_error,
    total_sum,
    value_range,
    variance,
)


def test_core_descriptive_hand_calculated_reference() -> None:
    # Hand-calculated sample: [2, 4, 4, 4, 5, 5, 7, 9]
    # n=8, sum=40, mean=5, pop_var=4.0, pop_std=2.0, sample_var=32/7, sample_std=sqrt(32/7)
    data = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    assert count(data) == 8
    assert total_sum(data) == pytest.approx(40.0, rel=1e-12)
    assert mean(data) == pytest.approx(5.0, rel=1e-12)
    assert median(data) == pytest.approx(4.5, rel=1e-12)
    assert minimum(data) == pytest.approx(2.0, rel=1e-12)
    assert maximum(data) == pytest.approx(9.0, rel=1e-12)
    assert value_range(data) == pytest.approx(7.0, rel=1e-12)
    assert variance(data, ddof=0) == pytest.approx(4.0, rel=1e-12)
    assert standard_deviation(data, ddof=0) == pytest.approx(2.0, rel=1e-12)
    assert variance(data, ddof=1) == pytest.approx(32.0 / 7.0, rel=1e-12)
    assert standard_deviation(data, ddof=1) == pytest.approx(math.sqrt(32.0 / 7.0), rel=1e-12)
    assert standard_error(data, ddof=1) == pytest.approx(
        math.sqrt(32.0 / 7.0) / math.sqrt(8.0), rel=1e-12
    )
    assert standard_error(data, ddof=0) == pytest.approx(2.0 / math.sqrt(8.0), rel=1e-12)


def test_quantiles_and_iqr_interpolation() -> None:
    data = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert quantile(data, 0.0) == pytest.approx(1.0)
    assert quantile(data, 0.25) == pytest.approx(2.0)
    assert quantile(data, 0.5) == pytest.approx(3.0)
    assert quantile(data, 0.75) == pytest.approx(4.0)
    assert quantile(data, 1.0) == pytest.approx(5.0)
    assert interquartile_range(data) == pytest.approx(2.0)
    assert quantile([1.0, 2.0], 0.25, method="linear") == pytest.approx(1.25)


def test_skewness_and_kurtosis_conventions_vs_scipy() -> None:
    # Right-skewed sample
    data = [1.0, 2.0, 2.0, 3.0, 10.0, 12.0]
    arr = np.asarray(data, dtype=np.float64)
    assert skewness(data) == pytest.approx(float(scipy_stats.skew(arr, bias=False)), rel=1e-12)
    assert skewness(data, bias=True) == pytest.approx(
        float(scipy_stats.skew(arr, bias=True)), rel=1e-12
    )
    assert kurtosis(data) == pytest.approx(
        float(scipy_stats.kurtosis(arr, fisher=True, bias=False)), rel=1e-12
    )
    assert kurtosis(data, fisher=False, bias=False) == pytest.approx(
        float(scipy_stats.kurtosis(arr, fisher=False, bias=False)), rel=1e-12
    )
    # Fisher excess kurtosis == Pearson kurtosis - 3
    assert kurtosis(data, fisher=True, bias=True) == pytest.approx(
        kurtosis(data, fisher=False, bias=True) - 3.0, abs=1e-12
    )


def test_large_offset_stability_and_mutation_safety() -> None:
    offset = 1e9
    arr = np.array([offset + 1.0, offset + 2.0, offset + 3.0], dtype=np.float64)
    snapshot = arr.copy()
    assert variance(arr, ddof=1) == pytest.approx(1.0, rel=1e-9)
    assert standard_deviation(arr, ddof=1) == pytest.approx(1.0, rel=1e-9)
    np.testing.assert_array_equal(arr, snapshot)


def test_constant_sample_and_small_sample_guards() -> None:
    const = [5.0, 5.0, 5.0, 5.0, 5.0]
    assert variance(const, ddof=1) == 0.0
    assert standard_deviation(const, ddof=1) == 0.0
    assert interquartile_range(const) == 0.0
    with pytest.raises(ValueError, match="constant sample"):
        skewness(const)
    with pytest.raises(ValueError, match="constant sample"):
        kurtosis(const)
    with pytest.raises(ValueError, match="at least 3 valid"):
        skewness([1.0, 2.0], bias=False)
    with pytest.raises(ValueError, match="at least 4 valid"):
        kurtosis([1.0, 2.0, 3.0], bias=False)


def test_missing_policy_and_invalid_parameters() -> None:
    with_nan = [1.0, float("nan"), 3.0, 5.0]
    with pytest.raises(ValueError, match="NaN"):
        mean(with_nan)
    assert count(with_nan, missing_policy="drop") == 3
    assert mean(with_nan, missing_policy="drop") == pytest.approx(3.0, rel=1e-12)
    # Infinities are NEVER treated as missing
    with pytest.raises(ValueError, match="infinite"):
        mean([1.0, float("inf"), 3.0], missing_policy="drop")

    with pytest.raises(TypeError, match="ddof"):
        variance([1.0, 2.0], ddof=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="0 <= ddof < n"):
        variance([1.0], ddof=1)
    with pytest.raises(ValueError, match="within \\[0, 1\\]"):
        quantile([1.0, 2.0], 1.5)
    with pytest.raises(TypeError, match="real numeric scalar"):
        quantile([1.0, 2.0], True)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="real numeric scalar"):
        quantile([1.0, 2.0], "0.5")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="quantile method"):
        quantile([1.0, 2.0], 0.5, method="nonexistent")
    with pytest.raises(ValueError, match="missing_policy"):
        mean([1.0, 2.0], missing_policy="ffill")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="at least 1 observation"):
        mean([])


def test_all_nan_drop_and_overflow_guards_no_runtime_warning() -> None:
    with pytest.raises(ValueError, match="at least 1 valid observation"):
        mean([float("nan"), float("nan")], missing_policy="drop")

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", RuntimeWarning)
        with pytest.raises(ValueError, match="non-finite"):
            variance([1e200, 2e200])
        with pytest.raises(ValueError, match="non-finite"):
            standard_error([1e200, 2e200])
        with pytest.raises(ValueError, match="non-finite"):
            value_range([-1e308, 1e308])
    assert not [w for w in caught if issubclass(w.category, RuntimeWarning)]
    assert value_range([-5.0, -1.0]) == pytest.approx(4.0, rel=1e-12)
