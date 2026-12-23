"""Reusable numerical validation helpers for pure NumPy engine calculations.

All functions operate on IEEE-754 ``float64`` data and raise explicit
``ValueError`` messages for mathematically undefined or unsupported inputs.
No FastAPI, SQLAlchemy, pandas, or provider dependencies are permitted (ADR-002 / ADR-014).
"""

from __future__ import annotations

import math
from typing import Any, Literal

import numpy as np

AnnualizationBasis = Literal["trading_sessions", "calendar_time", "intraday"]

VALID_ANNUALIZATION_BASES: tuple[AnnualizationBasis, ...] = (
    "trading_sessions",
    "calendar_time",
    "intraday",
)

DEFAULT_RTOL: float = 1e-12
DEFAULT_ATOL: float = 1e-12

# exp(709.78) overflows IEEE-754 float64; keep a conservative guard.
MAX_SAFE_LOG_RETURN: float = 709.0


def _reject_unsupported_scalar(value: Any, *, name: str) -> float:
    """Validate and coerce a real numeric scalar to finite ``float``."""
    if isinstance(value, bool):
        raise TypeError(f"{name} must be a real numeric scalar, not bool.")
    if isinstance(value, (complex, str, bytes)) or value is None:
        raise TypeError(f"{name} must be a real numeric scalar, got {type(value).__name__}.")
    if isinstance(value, np.generic) and np.issubdtype(value.dtype, np.bool_):
        raise ValueError(f"{name} must be a real numeric scalar, not bool.")
    if isinstance(value, np.generic) and np.issubdtype(value.dtype, np.complexfloating):
        raise ValueError(f"{name} must be a real numeric scalar, not complex.")
    try:
        coerced = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} could not be converted to float64: {exc}") from exc
    if not math.isfinite(coerced):
        raise ValueError(f"{name} must be finite, got {coerced!r}.")
    return coerced


def as_float64_1d(
    values: Any,
    *,
    name: str = "values",
    min_length: int = 1,
    allow_nan: bool = False,
) -> np.ndarray:
    """Convert a 1D real-numeric sequence/array to contiguous ``float64``.

    Rejects booleans, complex values, strings/bytes, object arrays containing
    non-numeric items (including Python ``Decimal`` sequences, which must be
    explicitly converted to ``float64`` at the caller boundary), multi-dimensional
    arrays, inputs shorter than ``min_length``, infinite values, and (unless
    ``allow_nan=True``) NaNs.
    """
    if isinstance(values, (str, bytes)):
        raise TypeError(f"{name} must be a 1D numeric sequence or array, not {type(values).__name__}.")

    try:
        raw = np.asarray(values)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} could not be converted to a NumPy array: {exc}") from exc

    if raw.ndim != 1:
        raise ValueError(f"{name} must be 1-dimensional, got {raw.ndim}D array with shape {raw.shape}.")

    if raw.size < min_length:
        raise ValueError(
            f"{name} must contain at least {min_length} observation(s), got {raw.size}."
        )

    if np.issubdtype(raw.dtype, np.bool_):
        raise ValueError(f"{name} must contain real numeric values, not bool dtype.")
    if np.issubdtype(raw.dtype, np.complexfloating):
        raise ValueError(f"{name} must contain real numeric values, not complex dtype.")
    if raw.dtype.kind not in ("i", "u", "f"):
        # Allow empty float-convertible lists? We already checked size >= min_length;
        # reject string/bytes/datetime/object arrays explicitly to prevent silent coercion.
        if raw.size == 0 and raw.dtype.kind == "O":
            return np.empty(0, dtype=np.float64)
        raise ValueError(
            f"{name} must have a real numeric dtype (int/uint/float), got {raw.dtype!r}."
        )

    arr = np.ascontiguousarray(raw, dtype=np.float64)

    if np.isinf(arr).any():
        raise ValueError(f"{name} must not contain infinite values (+inf or -inf).")
    if not allow_nan and np.isnan(arr).any():
        raise ValueError(f"{name} must not contain NaN values.")

    return arr


def validate_positive_prices(
    prices: Any,
    *,
    name: str = "prices",
    min_length: int = 2,
    allow_nan: bool = False,
) -> np.ndarray:
    """Validate a 1D sequence of strictly positive finite prices."""
    arr = as_float64_1d(prices, name=name, min_length=min_length, allow_nan=allow_nan)
    non_nan = arr[~np.isnan(arr)] if allow_nan else arr
    if np.any(non_nan <= 0.0):
        raise ValueError(f"{name} must be strictly positive (> 0).")
    return arr


def validate_simple_returns(
    returns: Any,
    *,
    name: str = "returns",
    min_length: int = 1,
    allow_total_loss: bool = True,
) -> np.ndarray:
    """Validate a 1D sequence of finite simple returns.

    When ``allow_total_loss=True``, ``R_t == -1.0`` (-100%) is allowed (valid for
    product-based cumulative returns). When ``allow_total_loss=False``, requires
    strictly ``R_t > -1.0`` (required for logarithmic conversion ``ln(1 + R_t)``).
    """
    arr = as_float64_1d(returns, name=name, min_length=min_length, allow_nan=False)
    if allow_total_loss:
        if np.any(arr < -1.0):
            raise ValueError(f"{name} contains value(s) < -1.0 (below -100% total loss).")
    else:
        if np.any(arr <= -1.0):
            raise ValueError(f"{name} must be strictly greater than -1.0 (> -100%).")
    return arr


def validate_positive_scalar(value: Any, *, name: str) -> float:
    """Validate a strictly positive finite real scalar."""
    coerced = _reject_unsupported_scalar(value, name=name)
    if coerced <= 0.0:
        raise ValueError(f"{name} must be strictly positive (> 0), got {coerced!r}.")
    return coerced


def validate_non_negative_scalar(value: Any, *, name: str) -> float:
    """Validate a non-negative finite real scalar."""
    coerced = _reject_unsupported_scalar(value, name=name)
    if coerced < 0.0:
        raise ValueError(f"{name} must be non-negative (>= 0), got {coerced!r}.")
    return coerced


def validate_periods_per_year(periods_per_year: Any) -> float:
    """Validate an explicit positive finite ``periods_per_year`` annualization factor.

    No implicit trading-calendar default (such as 252, 260, or 365) is permitted.
    """
    return validate_positive_scalar(periods_per_year, name="periods_per_year")


def validate_annualization_basis(basis: str) -> AnnualizationBasis:
    """Validate an explicit annualization basis identifier."""
    if not isinstance(basis, str) or basis not in VALID_ANNUALIZATION_BASES:
        raise ValueError(
            f"annualization basis must be one of {VALID_ANNUALIZATION_BASES}, got {basis!r}."
        )
    return basis  # type: ignore[return-value]


def validate_same_shape(
    a: np.ndarray,
    b: np.ndarray,
    *,
    name_a: str = "a",
    name_b: str = "b",
) -> None:
    """Ensure two arrays have identical shapes."""
    if a.shape != b.shape:
        raise ValueError(
            f"{name_a} and {name_b} must have identical shapes, got {a.shape} and {b.shape}."
        )


def validate_finite_output(values: np.ndarray, *, name: str = "result") -> np.ndarray:
    """Verify computed numerical output contains only finite values (overflow/underflow guard)."""
    if not np.all(np.isfinite(values)):
        raise ValueError(f"{name} produced non-finite value(s) (overflow or invalid operation).")
    return values
