"""Portfolio covariance, variance, volatility, and Euler risk contributions (Step 6.3).

Mathematical foundation:
- ``sigma_p^2 = w^T Sigma w``
- ``sigma_p = sqrt(w^T Sigma w)``
- Marginal contribution to risk (MCR): ``(Sigma w) / sigma_p``
- Component contribution to risk (CRC): ``w_i * MCR_i`` (satisfies ``sum(CRC) == sigma_p``)
- Percentage risk contribution: ``CRC_i / sigma_p`` (satisfies ``sum(pct_RC) == 1.0``)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from quantlab.engine.math.covariance import correlation_matrix, covariance_matrix
from quantlab.engine.math.matrix import DEFAULT_EIGENVALUE_TOL, diagnose_matrix
from quantlab.engine.math.validation import as_float64_1d


@dataclass(frozen=True, slots=True)
class RiskContributionResult:
    """Portfolio volatility and Euler risk-contribution decomposition."""

    portfolio_variance: float
    portfolio_volatility: float
    marginal_risk_contribution: np.ndarray
    component_risk_contribution: np.ndarray
    percentage_risk_contribution: np.ndarray


def portfolio_variance(
    weights: Any,
    cov_matrix: Any,
    *,
    tol: float = DEFAULT_EIGENVALUE_TOL,
) -> float:
    """Compute ``w^T Sigma w`` after validating symmetry and PSD (no silent repair)."""
    w = as_float64_1d(weights, name="weights", min_length=1, allow_nan=False)
    diag = diagnose_matrix(cov_matrix, tol=tol)
    if not diag.is_psd:
        raise ValueError(
            f"cov_matrix is not positive semidefinite (min_eigenvalue={diag.min_eigenvalue:.3e}, "
            f"tol={diag.tol:.3e}); no silent repair is performed."
        )
    cov = np.asarray(cov_matrix, dtype=np.float64)
    if cov.shape != (w.size, w.size):
        raise ValueError(
            f"cov_matrix shape {cov.shape} does not match weights length {w.size}."
        )
    var = float(w @ cov @ w)
    if var < -tol:
        raise ValueError(f"Computed negative portfolio variance: {var!r}.")
    return max(0.0, var)


def portfolio_volatility(
    weights: Any,
    cov_matrix: Any,
    *,
    tol: float = DEFAULT_EIGENVALUE_TOL,
) -> float:
    """Compute ``sqrt(w^T Sigma w)``."""
    return math.sqrt(portfolio_variance(weights, cov_matrix, tol=tol))


def risk_contributions(
    weights: Any,
    cov_matrix: Any,
    *,
    tol: float = DEFAULT_EIGENVALUE_TOL,
) -> RiskContributionResult:
    """Compute marginal, component, and percentage risk contributions (Euler decomposition)."""
    w = as_float64_1d(weights, name="weights", min_length=1, allow_nan=False)
    var = portfolio_variance(w, cov_matrix, tol=tol)
    vol = math.sqrt(var)
    cov = np.asarray(cov_matrix, dtype=np.float64)
    w_norm2 = float(np.sum(w * w))
    max_diag = float(np.max(np.abs(np.diag(cov)))) if cov.size > 0 else 0.0
    scale = max(1.0, w_norm2 * max_diag)
    if vol == 0.0 or var <= max(tol, 0.0) * scale:
        raise ValueError("Risk contributions are undefined when portfolio volatility is zero.")
    sigma_w = cov @ w
    mcr = sigma_w / vol
    crc = w * mcr
    pct = crc / vol
    return RiskContributionResult(
        portfolio_variance=var,
        portfolio_volatility=vol,
        marginal_risk_contribution=np.ascontiguousarray(mcr, dtype=np.float64),
        component_risk_contribution=np.ascontiguousarray(crc, dtype=np.float64),
        percentage_risk_contribution=np.ascontiguousarray(pct, dtype=np.float64),
    )


def portfolio_covariance_and_correlation(
    asset_returns: Any,
    *,
    ddof: int = 1,
    missing_policy: str = "raise",
) -> tuple[np.ndarray, np.ndarray]:
    """Delegate covariance and correlation matrix estimation to Phase 3."""
    cov = covariance_matrix(asset_returns, ddof=ddof, missing_policy=missing_policy)  # type: ignore[arg-type]
    corr = correlation_matrix(asset_returns, missing_policy=missing_policy)  # type: ignore[arg-type]
    return cov, corr
