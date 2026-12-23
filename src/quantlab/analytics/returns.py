"""Pandas Series-facing financial return calculations (Phase 3, Step 3.1).

Architectural note (ADR-014): ``.importlinter`` contract ``analytics_isolation``
forbids ``quantlab.analytics`` from importing ``quantlab.engine``. Therefore this
module provides thin, pandas-aware implementations aligned strictly with the exact
mathematical conventions of ``quantlab.engine.math.returns`` without breaking the
accepted isolation contract.

Missing-data policy:
- Never silently forward-fills, interpolates, or bridges across missing prices.
- ``missing_policy="raise"`` (default): raises ``ValueError`` if any NaN is present.
- ``missing_policy="preserve_nan"``: keeps NaN aligned at the affected return positions.
"""

from __future__ import annotations

import math
from typing import Literal

import numpy as np
import pandas as pd

MissingPolicy = Literal["raise", "preserve_nan"]
AnnualizationBasis = Literal["trading_sessions", "calendar_time", "intraday"]

_VALID_MISSING_POLICIES: tuple[MissingPolicy, ...] = ("raise", "preserve_nan")
_VALID_ANNUALIZATION_BASES: tuple[AnnualizationBasis, ...] = (
    "trading_sessions",
    "calendar_time",
    "intraday",
)
_MAX_SAFE_LOG_RETURN: float = 709.0


def _validate_price_series(
    prices: pd.Series,
    *,
    missing_policy: MissingPolicy = "raise",
    check_monotonic: bool = True,
    check_duplicates: bool = True,
) -> pd.Series:
    if not isinstance(prices, pd.Series):
        raise TypeError(f"prices must be a pandas Series, got {type(prices).__name__}.")
    if missing_policy not in _VALID_MISSING_POLICIES:
        raise ValueError(
            f"missing_policy must be one of {_VALID_MISSING_POLICIES}, got {missing_policy!r}."
        )
    if check_duplicates and prices.index.has_duplicates:
        raise ValueError("prices index contains duplicate labels/timestamps.")
    if check_monotonic and len(prices.index) > 1 and not prices.index.is_monotonic_increasing:
        raise ValueError("prices index must be monotonically increasing.")
    if prices.size < 2:
        raise ValueError(f"prices must contain at least 2 observations, got {prices.size}.")
    if pd.api.types.is_bool_dtype(prices.dtype) or not pd.api.types.is_numeric_dtype(prices.dtype):
        raise ValueError(f"prices must have a real numeric dtype, got {prices.dtype!r}.")
    if pd.api.types.is_complex_dtype(prices.dtype):
        raise ValueError(f"prices must not have a complex dtype, got {prices.dtype!r}.")

    values = prices.astype(np.float64)
    if np.isinf(values.to_numpy()).any():
        raise ValueError("prices must not contain infinite values (+inf or -inf).")

    has_nan = bool(values.isna().any())
    if has_nan and missing_policy == "raise":
        raise ValueError(
            "prices contains missing (NaN) values; pass missing_policy='preserve_nan' "
            "to keep gaps explicitly unbridged."
        )

    non_nan = values.dropna()
    if (non_nan <= 0.0).any():
        raise ValueError("prices must be strictly positive (> 0).")
    return values


def _validate_positive_real_scalar(value: object, *, name: str) -> float:
    if isinstance(value, bool):
        raise TypeError(f"{name} must be a real numeric scalar, not bool.")
    if isinstance(value, (complex, str, bytes)) or value is None:
        raise TypeError(f"{name} must be a real numeric scalar, got {type(value).__name__}.")
    if isinstance(value, np.generic) and (
        np.issubdtype(value.dtype, np.bool_) or np.issubdtype(value.dtype, np.complexfloating)
    ):
        raise TypeError(f"{name} must be a real numeric scalar, got {value.dtype!r}.")
    try:
        coerced = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise TypeError(f"{name} must be a real numeric scalar: {exc}") from exc
    if not math.isfinite(coerced) or coerced <= 0.0:
        raise ValueError(f"{name} must be strictly positive and finite, got {value!r}.")
    return coerced


def _validate_numeric_return_series(
    returns: pd.Series, *, name: str = "returns", min_length: int = 1
) -> np.ndarray:
    if not isinstance(returns, pd.Series):
        raise TypeError(f"{name} must be a pandas Series, got {type(returns).__name__}.")
    if returns.size < min_length:
        raise ValueError(f"{name} must contain at least {min_length} observation(s), got {returns.size}.")
    if pd.api.types.is_bool_dtype(returns.dtype) or not pd.api.types.is_numeric_dtype(returns.dtype):
        raise ValueError(f"{name} must have a real numeric dtype, got {returns.dtype!r}.")
    if pd.api.types.is_complex_dtype(returns.dtype):
        raise ValueError(f"{name} must not have a complex dtype, got {returns.dtype!r}.")
    arr = returns.astype(np.float64).to_numpy()
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must contain only finite, non-NaN values.")
    return arr


def _validate_periods_per_year(periods_per_year: float) -> float:
    return _validate_positive_real_scalar(periods_per_year, name="periods_per_year")


def _validate_basis(basis: AnnualizationBasis | None) -> None:
    if basis is not None and basis not in _VALID_ANNUALIZATION_BASES:
        raise ValueError(
            f"annualization basis must be one of {_VALID_ANNUALIZATION_BASES}, got {basis!r}."
        )


def simple_returns(
    prices: pd.Series,
    *,
    missing_policy: MissingPolicy = "raise",
    check_monotonic: bool = True,
    check_duplicates: bool = True,
) -> pd.Series:
    """Compute consecutive simple returns ``R_t = P_t / P_{t-1} - 1`` aligned to ``prices.index[1:]``.

    Never forward-fills or bridges missing observations.
    """
    values = _validate_price_series(
        prices,
        missing_policy=missing_policy,
        check_monotonic=check_monotonic,
        check_duplicates=check_duplicates,
    )
    prev = values.shift(1)
    result = (values / prev - 1.0).iloc[1:]
    if np.isinf(result.to_numpy(dtype=np.float64, na_value=0.0)).any():
        raise ValueError("simple_returns produced non-finite value(s) (overflow).")
    return result


def log_returns(
    prices: pd.Series,
    *,
    missing_policy: MissingPolicy = "raise",
    check_monotonic: bool = True,
    check_duplicates: bool = True,
) -> pd.Series:
    """Compute consecutive log returns ``r_t = ln(P_t) - ln(P_{t-1})`` aligned to ``prices.index[1:]``.

    Never forward-fills or bridges missing observations.
    """
    values = _validate_price_series(
        prices,
        missing_policy=missing_policy,
        check_monotonic=check_monotonic,
        check_duplicates=check_duplicates,
    )
    log_vals = np.log(values)
    result = (log_vals - log_vals.shift(1)).iloc[1:]
    if np.isinf(result.to_numpy(dtype=np.float64, na_value=0.0)).any():
        raise ValueError("log_returns produced non-finite value(s) (overflow).")
    return result


def cumulative_simple_return(returns: pd.Series) -> float:
    """Compute total cumulative simple return ``prod(1 + R_t) - 1`` on a finite Series."""
    arr = _validate_numeric_return_series(returns, name="returns", min_length=1)
    if np.any(arr < -1.0):
        raise ValueError("returns contains value(s) < -1.0 (below -100% total loss).")
    if np.any(arr == -1.0):
        return -1.0
    total_log = math.fsum(float(x) for x in np.log1p(arr))
    if total_log > _MAX_SAFE_LOG_RETURN:
        raise ValueError("cumulative_simple_return overflowed float64.")
    return math.expm1(total_log)


def cumulative_log_return(log_rets: pd.Series) -> float:
    """Compute total cumulative log return ``sum(r_t)`` on a finite Series."""
    arr = _validate_numeric_return_series(log_rets, name="log_rets", min_length=1)
    return math.fsum(float(x) for x in arr)


def annualized_mean_arithmetic(
    returns: pd.Series,
    periods_per_year: float,
    *,
    basis: AnnualizationBasis | None = None,
) -> float:
    """Compute arithmetic annualized mean return ``N * mean(R)`` (NOT CAGR)."""
    arr = _validate_numeric_return_series(returns, name="returns", min_length=1)
    n_periods = _validate_periods_per_year(periods_per_year)
    _validate_basis(basis)
    return (math.fsum(float(x) for x in arr) / arr.size) * n_periods


def annualized_volatility(
    returns: pd.Series,
    periods_per_year: float,
    *,
    basis: AnnualizationBasis | None = None,
    ddof: int = 1,
) -> float:
    """Compute annualized return volatility ``std(R, ddof) * sqrt(N)`` (assumes i.i.d. returns)."""
    if isinstance(ddof, bool) or not isinstance(ddof, int) or ddof < 0:
        raise ValueError(f"ddof must be a non-negative integer, got {ddof!r}.")
    arr = _validate_numeric_return_series(returns, name="returns", min_length=ddof + 1)
    n_periods = _validate_periods_per_year(periods_per_year)
    _validate_basis(basis)
    return float(np.std(arr, ddof=ddof) * math.sqrt(n_periods))


def cagr(start_price: float, end_price: float, *, elapsed_years: float) -> float:
    """Compute Compound Annual Growth Rate ``(P_end / P_start) ** (1 / Y) - 1``."""
    p0 = _validate_positive_real_scalar(start_price, name="start_price")
    p1 = _validate_positive_real_scalar(end_price, name="end_price")
    years = _validate_positive_real_scalar(elapsed_years, name="elapsed_years")
    exponent = (math.log(p1) - math.log(p0)) / years
    if exponent > _MAX_SAFE_LOG_RETURN:
        raise ValueError(f"cagr exponent {exponent!r} exceeds safe float64 range.")
    return math.expm1(exponent)
