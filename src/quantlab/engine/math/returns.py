"""Pure NumPy financial return and annualization calculations (Phase 3, Step 3.1).

Conventions:
- Simple return: ``R_t = P_t / P_{t-1} - 1`` (dimensionless decimal fraction; e.g. 0.05 = +5%).
- Log return: ``r_t = ln(P_t / P_{t-1}) = ln(P_t) - ln(P_{t-1})`` (additive across time).
- Cumulative simple return: ``R_{0:T} = prod(1 + R_t) - 1``.
- Cumulative log return: ``r_{0:T} = sum(r_t)``.
- Annualized arithmetic mean: ``N * mean(R)`` (NOT CAGR).
- Annualized volatility: ``std(R, ddof) * sqrt(N)`` (assumes i.i.d. returns).
- CAGR: ``(P_end / P_start) ** (1 / Y) - 1`` (requires explicit elapsed years ``Y``).

No implicit calendar defaults (e.g. 252/260/365) are used anywhere in this module.
All calculations run in IEEE-754 ``float64``.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from quantlab.engine.math.validation import (
    MAX_SAFE_LOG_RETURN,
    AnnualizationBasis,
    as_float64_1d,
    validate_annualization_basis,
    validate_finite_output,
    validate_periods_per_year,
    validate_positive_prices,
    validate_positive_scalar,
    validate_simple_returns,
)


def simple_returns(prices: Any) -> np.ndarray:
    """Compute consecutive simple returns ``R_t = P_t / P_{t-1} - 1``.

    Returns a ``float64`` array of length ``len(prices) - 1``.
    Requires strictly positive, finite prices with at least 2 observations.
    """
    p = validate_positive_prices(prices, name="prices", min_length=2, allow_nan=False)
    with np.errstate(over="ignore", invalid="ignore"):
        out = (p[1:] / p[:-1]) - 1.0
    return validate_finite_output(out, name="simple_returns")


def log_returns(prices: Any) -> np.ndarray:
    """Compute consecutive logarithmic returns ``r_t = ln(P_t) - ln(P_{t-1})``.

    Computing differences of logarithms avoids intermediate ratio overflow for
    extreme positive prices. Returns a ``float64`` array of length ``len(prices) - 1``.
    """
    p = validate_positive_prices(prices, name="prices", min_length=2, allow_nan=False)
    log_p = np.log(p)
    out = np.diff(log_p)
    return validate_finite_output(out, name="log_returns")


def simple_to_log_returns(returns: Any) -> np.ndarray:
    """Convert simple returns to log returns via ``r_t = log1p(R_t)``.

    Requires strictly ``R_t > -1.0`` (-100%).
    """
    r = validate_simple_returns(returns, name="returns", min_length=1, allow_total_loss=False)
    out = np.log1p(r)
    return validate_finite_output(out, name="simple_to_log_returns")


def log_to_simple_returns(log_rets: Any) -> np.ndarray:
    """Convert log returns to simple returns via ``R_t = expm1(r_t)``."""
    r = as_float64_1d(log_rets, name="log_rets", min_length=1, allow_nan=False)
    if np.any(r > MAX_SAFE_LOG_RETURN):
        raise ValueError(
            f"log_rets contains value(s) > {MAX_SAFE_LOG_RETURN}, which would overflow float64 exp."
        )
    out = np.expm1(r)
    return validate_finite_output(out, name="log_to_simple_returns")


def cumulative_simple_return(returns: Any) -> float:
    """Compute total cumulative simple return ``prod_{t=1}^T (1 + R_t) - 1``.

    Uses compensated log-sum-exp (``expm1(fsum(log1p(R)))``) when all ``R_t > -1``
    for improved numerical stability, and returns ``-1.0`` directly if any ``R_t == -1``.
    """
    r = validate_simple_returns(returns, name="returns", min_length=1, allow_total_loss=True)
    if np.any(r == -1.0):
        return -1.0
    total_log = math.fsum(float(x) for x in np.log1p(r))
    if total_log > MAX_SAFE_LOG_RETURN:
        raise ValueError(
            f"cumulative_simple_return overflowed float64 (sum of log1p={total_log!r})."
        )
    result = math.expm1(total_log)
    if not math.isfinite(result):
        raise ValueError("cumulative_simple_return produced a non-finite value.")
    return result


def cumulative_log_return(log_rets: Any) -> float:
    """Compute total cumulative log return ``sum_{t=1}^T r_t`` using compensated summation."""
    r = as_float64_1d(log_rets, name="log_rets", min_length=1, allow_nan=False)
    result = math.fsum(float(x) for x in r)
    if not math.isfinite(result):
        raise ValueError("cumulative_log_return produced a non-finite value.")
    return result


def cumulative_simple_returns_series(returns: Any) -> np.ndarray:
    """Compute running cumulative simple returns ``prod_{s=1}^t (1 + R_s) - 1``."""
    r = validate_simple_returns(returns, name="returns", min_length=1, allow_total_loss=True)
    out = np.cumprod(1.0 + r) - 1.0
    return validate_finite_output(out, name="cumulative_simple_returns_series")


def cumulative_log_returns_series(log_rets: Any) -> np.ndarray:
    """Compute running cumulative log returns ``sum_{s=1}^t r_s``."""
    r = as_float64_1d(log_rets, name="log_rets", min_length=1, allow_nan=False)
    out = np.cumsum(r)
    return validate_finite_output(out, name="cumulative_log_returns_series")


def annualized_mean_arithmetic(
    returns: Any,
    *,
    periods_per_year: float,
    basis: AnnualizationBasis,
) -> float:
    """Compute arithmetic annualized mean return ``N * mean(R)``.

    This is a linear scaling approximation and is **NOT** CAGR.
    Requires explicit ``periods_per_year`` and ``basis``.
    """
    r = as_float64_1d(returns, name="returns", min_length=1, allow_nan=False)
    n_periods = validate_periods_per_year(periods_per_year)
    validate_annualization_basis(basis)
    period_mean = math.fsum(float(x) for x in r) / r.size
    result = period_mean * n_periods
    if not math.isfinite(result):
        raise ValueError("annualized_mean_arithmetic produced a non-finite value.")
    return result


def annualized_volatility(
    returns: Any,
    *,
    periods_per_year: float,
    basis: AnnualizationBasis,
    ddof: int = 1,
) -> float:
    """Compute annualized return volatility ``std(R, ddof) * sqrt(N)``.

    Assumes returns are approximately independent and identically distributed (i.i.d.)
    across periods. Autocorrelation or volatility clustering invalidates exact
    square-root-of-time scaling.
    """
    if isinstance(ddof, bool) or not isinstance(ddof, int) or ddof < 0:
        raise ValueError(f"ddof must be a non-negative integer, got {ddof!r}.")
    r = as_float64_1d(returns, name="returns", min_length=ddof + 1, allow_nan=False)
    n_periods = validate_periods_per_year(periods_per_year)
    validate_annualization_basis(basis)
    result = float(np.std(r, ddof=ddof) * math.sqrt(n_periods))
    if not math.isfinite(result):
        raise ValueError("annualized_volatility produced a non-finite value.")
    return result


def cagr(
    start_price: float,
    end_price: float,
    *,
    elapsed_years: float,
) -> float:
    """Compute Compound Annual Growth Rate ``(P_end / P_start) ** (1 / Y) - 1``.

    Uses ``expm1((log(P_end) - log(P_start)) / Y)`` for numerical stability.
    Extreme negative growth rates may asymptotically underflow to ``-1.0``.
    Distinct from :func:`annualized_mean_arithmetic`.
    """
    p0 = validate_positive_scalar(start_price, name="start_price")
    p1 = validate_positive_scalar(end_price, name="end_price")
    years = validate_positive_scalar(elapsed_years, name="elapsed_years")
    exponent = (math.log(p1) - math.log(p0)) / years
    if exponent > MAX_SAFE_LOG_RETURN:
        raise ValueError(f"cagr exponent {exponent!r} exceeds safe float64 range.")
    result = math.expm1(exponent)
    if not math.isfinite(result):
        raise ValueError("cagr produced a non-finite value.")
    return result
