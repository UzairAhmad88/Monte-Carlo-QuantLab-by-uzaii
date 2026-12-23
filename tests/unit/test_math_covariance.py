"""Independent reference tests for covariance and Pearson correlation (Step 3.5)."""

from __future__ import annotations

import numpy as np
import pytest

from quantlab.engine.math import (
    correlation_matrix,
    covariance,
    covariance_matrix,
    pearson_correlation,
    variance,
)


def test_hand_calculated_covariance_and_correlation() -> None:
    # x = [1, 2, 3], y = [2, 4, 6]
    # mean_x = 2, mean_y = 4
    # sample cov(x, y) = ((−1)(−2) + 0 + (1)(2)) / 2 = 2.0
    # pop cov(x, y) = 4/3
    x = [1.0, 2.0, 3.0]
    y = [2.0, 4.0, 6.0]
    assert covariance(x, y, ddof=1) == pytest.approx(2.0, rel=1e-12)
    assert covariance(x, y, ddof=0) == pytest.approx(4.0 / 3.0, rel=1e-12)
    assert pearson_correlation(x, y) == pytest.approx(1.0, rel=1e-12)
    assert pearson_correlation(x, [-2.0, -4.0, -6.0]) == pytest.approx(-1.0, rel=1e-12)


def test_covariance_and_correlation_matrices_match_numpy() -> None:
    obs = np.array(
        [
            [1.0, 2.0, 5.0],
            [2.0, 4.0, 3.0],
            [3.0, 5.0, 2.0],
            [4.0, 9.0, 1.0],
        ]
    )
    cov_s = covariance_matrix(obs, ddof=1)
    cov_p = covariance_matrix(obs, ddof=0)
    np.testing.assert_allclose(cov_s, np.cov(obs, rowvar=False, ddof=1), rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(cov_p, np.cov(obs, rowvar=False, ddof=0), rtol=1e-12, atol=1e-12)
    # Symmetry and diagonal consistency with variance()
    np.testing.assert_array_equal(cov_s, cov_s.T)
    for j in range(obs.shape[1]):
        assert cov_s[j, j] == pytest.approx(variance(obs[:, j], ddof=1), rel=1e-12)

    corr = correlation_matrix(obs)
    np.testing.assert_allclose(corr, np.corrcoef(obs, rowvar=False), rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(np.diag(corr), 1.0, rtol=1e-12)
    assert np.all((corr >= -1.0) & (corr <= 1.0))


def test_missing_data_and_zero_variance_guards() -> None:
    obs_nan = np.array([[1.0, 2.0], [np.nan, 4.0], [2.0, 4.0], [3.0, 6.0]])
    with pytest.raises(ValueError, match="NaN"):
        covariance_matrix(obs_nan)
    cov_drop = covariance_matrix(obs_nan, ddof=1, missing_policy="drop")
    assert cov_drop[0, 1] == pytest.approx(2.0, rel=1e-12)

    with pytest.raises(ValueError, match="infinite"):
        covariance_matrix([[1.0, float("inf")], [2.0, 3.0]], missing_policy="drop")

    # Constant variable rejected explicitly for correlation
    obs_const = np.array([[1.0, 5.0], [2.0, 5.0], [3.0, 5.0]])
    with pytest.raises(ValueError, match="zero variance"):
        correlation_matrix(obs_const)
    with pytest.raises(ValueError, match="zero-variance"):
        pearson_correlation([1.0, 2.0, 3.0], [5.0, 5.0, 5.0])
    with pytest.raises(ValueError, match="0 <= ddof < n_obs"):
        covariance_matrix([[1.0, 2.0]], ddof=1)
