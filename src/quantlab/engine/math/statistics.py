"""Pure NumPy/SciPy descriptive statistics and estimators (Phase 3, Step 3.2).

Conventions:
- All computations run in IEEE-754 ``float64`` without mutating caller inputs.
- Variance, standard deviation, and standard error default to ``ddof=1`` (sample).
- Skewness defaults to bias-corrected Fisher-Pearson sample skewness (``bias=False``;
  requires ``n >= 3``). Constant samples raise ``ValueError`` (undefined).
- Kurtosis defaults to bias-corrected Fisher excess kurtosis (``fisher=True, bias=False``;
  normal = ``0.0``; requires ``n >= 4``). Pass ``fisher=False`` for Pearson kurtosis
  (normal = ``3.0``). Constant samples raise ``ValueError`` (undefined).
- Quantiles default to linear interpolation (``method="linear"``).
- Missing data defaults to ``missing_policy="raise"``. Passing ``missing_policy="drop"``
  explicitly excludes NaN values only (infinities always raise ``ValueError``).
- No FastAPI, SQLAlchemy, pandas, or provider dependencies (ADR-002 / ADR-014).
"""

from __future__ import annotations

import math
from typing import Any, Literal

import numpy as np
from scipy import stats as scipy_stats

from quantlab.engine.math.validation import as_float64_1d

MissingPolicy = Literal["raise", "drop"]
_VALID_MISSING_POLICIES: tuple[MissingPolicy, ...] = ("raise", "drop")

_VALID_QUANTILE_METHODS: tuple[str, ...] = (
    "inverted_cdf",
    "averaged_inverted_cdf",
    "closest_observation",
    "interpolated_inverted_cdf",
    "hazen",
    "weibull",
    "linear",
    "median_unbiased",
    "normal_unbiased",
    "lower",
    "higher",
    "midpoint",
    "nearest",
)


def _validate_missing_policy(missing_policy: str) -> MissingPolicy:
    if not isinstance(missing_policy, str) or missing_policy not in _VALID_MISSING_POLICIES:
        raise ValueError(
            f"missing_policy must be one of {_VALID_MISSING_POLICIES}, got {missing_policy!r}."
        )
    return missing_policy  # type: ignore[return-value]


def _validate_ddof(ddof: Any, n: int) -> int:
    if isinstance(ddof, bool) or not isinstance(ddof, int):
        raise TypeError(f"ddof must be an integer, not {type(ddof).__name__}.")
    if ddof < 0 or ddof >= n:
        raise ValueError(f"ddof must satisfy 0 <= ddof < n ({n}), got {ddof}.")
    return ddof


def _validate_probability(q: Any, *, name: str = "q") -> float:
    if isinstance(q, (bool, complex, str, bytes)) or q is None:
        raise TypeError(f"{name} must be a real numeric scalar in [0, 1], got {type(q).__name__}.")
    if isinstance(q, np.generic) and (
        np.issubdtype(q.dtype, np.bool_) or np.issubdtype(q.dtype, np.complexfloating)
    ):
        raise TypeError(f"{name} must be a real numeric scalar in [0, 1], got {q.dtype!r}.")
    try:
        qf = float(q)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"{name} must be a real numeric scalar: {exc}") from exc
    if not math.isfinite(qf) or qf < 0.0 or qf > 1.0:
        raise ValueError(f"{name} must be finite and within [0, 1], got {q!r}.")
    return qf


def _validate_quantile_method(method: str) -> str:
    if not isinstance(method, str) or method not in _VALID_QUANTILE_METHODS:
        raise ValueError(
            f"quantile method must be one of {_VALID_QUANTILE_METHODS}, got {method!r}."
        )
    return method


def _prepare_sample(
    values: Any,
    *,
    name: str = "values",
    min_length: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> np.ndarray:
    policy = _validate_missing_policy(missing_policy)
    arr = as_float64_1d(values, name=name, min_length=1, allow_nan=(policy == "drop"))
    if policy == "drop":
        arr = arr[~np.isnan(arr)]
    if arr.size < min_length:
        raise ValueError(
            f"{name} must contain at least {min_length} valid observation(s), got {arr.size}."
        )
    return arr


def count(values: Any, *, missing_policy: MissingPolicy = "raise") -> int:
    """Return the count of valid finite observations."""
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    return int(arr.size)


def total_sum(values: Any, *, missing_policy: MissingPolicy = "raise") -> float:
    """Return the compensated floating-point sum via ``math.fsum``."""
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    result = math.fsum(float(x) for x in arr)
    if not math.isfinite(result):
        raise ValueError("total_sum produced a non-finite value.")
    return result


def mean(values: Any, *, missing_policy: MissingPolicy = "raise") -> float:
    """Return the arithmetic mean using compensated summation."""
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    result = math.fsum(float(x) for x in arr) / arr.size
    if not math.isfinite(result):
        raise ValueError("mean produced a non-finite value.")
    return result


def median(values: Any, *, missing_policy: MissingPolicy = "raise") -> float:
    """Return the sample median."""
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    return float(np.median(arr))


def minimum(values: Any, *, missing_policy: MissingPolicy = "raise") -> float:
    """Return the minimum observation."""
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    return float(np.min(arr))


def maximum(values: Any, *, missing_policy: MissingPolicy = "raise") -> float:
    """Return the maximum observation."""
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    return float(np.max(arr))


def value_range(values: Any, *, missing_policy: MissingPolicy = "raise") -> float:
    """Return the sample range ``max(x) - min(x)``."""
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    with np.errstate(over="ignore", invalid="ignore"):
        result = float(np.max(arr) - np.min(arr))
    if not math.isfinite(result):
        raise ValueError("value_range produced a non-finite value.")
    return result


def variance(
    values: Any,
    *,
    ddof: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> float:
    """Return sample (``ddof=1``, default) or population (``ddof=0``) variance."""
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    d = _validate_ddof(ddof, arr.size)
    centered = arr - (math.fsum(float(x) for x in arr) / arr.size)
    with np.errstate(over="ignore", invalid="ignore"):
        sq_sum = math.fsum(float(x * x) for x in centered)
    result = sq_sum / (arr.size - d)
    if not math.isfinite(result):
        raise ValueError("variance produced a non-finite value.")
    return result


def standard_deviation(
    values: Any,
    *,
    ddof: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> float:
    """Return sample (``ddof=1``, default) or population (``ddof=0``) standard deviation."""
    var = variance(values, ddof=ddof, missing_policy=missing_policy)
    return math.sqrt(var)


def quantile(
    values: Any,
    q: float,
    *,
    method: str = "linear",
    missing_policy: MissingPolicy = "raise",
) -> float:
    """Return the ``q``-quantile using the explicit interpolation ``method``."""
    qf = _validate_probability(q)
    meth = _validate_quantile_method(method)
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    return float(np.quantile(arr, qf, method=meth))


def interquartile_range(
    values: Any,
    *,
    method: str = "linear",
    missing_policy: MissingPolicy = "raise",
) -> float:
    """Return the interquartile range ``Q(0.75) - Q(0.25)``."""
    meth = _validate_quantile_method(method)
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    q75 = float(np.quantile(arr, 0.75, method=meth))
    q25 = float(np.quantile(arr, 0.25, method=meth))
    return q75 - q25


def skewness(
    values: Any,
    *,
    bias: bool = False,
    missing_policy: MissingPolicy = "raise",
) -> float:
    """Return Fisher-Pearson skewness (bias-corrected by default, ``bias=False``).

    Requires ``n >= 3`` when ``bias=False`` and ``n >= 1`` when ``bias=True``.
    Raises ``ValueError`` for constant samples (zero variance).
    """
    if not isinstance(bias, bool):
        raise TypeError(f"bias must be a bool, not {type(bias).__name__}.")
    min_n = 1 if bias else 3
    arr = _prepare_sample(values, min_length=min_n, missing_policy=missing_policy)
    if np.all(arr == arr[0]):
        raise ValueError("skewness is undefined for a constant sample (zero variance).")
    result = float(scipy_stats.skew(arr, bias=bias))
    if not math.isfinite(result):
        raise ValueError("skewness is undefined or non-finite for the provided sample.")
    return result


def kurtosis(
    values: Any,
    *,
    fisher: bool = True,
    bias: bool = False,
    missing_policy: MissingPolicy = "raise",
) -> float:
    """Return kurtosis; defaults to bias-corrected Fisher excess kurtosis (normal = ``0.0``).

    Pass ``fisher=False`` for Pearson kurtosis (normal = ``3.0``).
    Requires ``n >= 4`` when ``bias=False`` and ``n >= 1`` when ``bias=True``.
    Raises ``ValueError`` for constant samples (zero variance).
    """
    if not isinstance(fisher, bool):
        raise TypeError(f"fisher must be a bool, not {type(fisher).__name__}.")
    if not isinstance(bias, bool):
        raise TypeError(f"bias must be a bool, not {type(bias).__name__}.")
    min_n = 1 if bias else 4
    arr = _prepare_sample(values, min_length=min_n, missing_policy=missing_policy)
    if np.all(arr == arr[0]):
        raise ValueError("kurtosis is undefined for a constant sample (zero variance).")
    result = float(scipy_stats.kurtosis(arr, fisher=fisher, bias=bias))
    if not math.isfinite(result):
        raise ValueError("kurtosis is undefined or non-finite for the provided sample.")
    return result


def standard_error(
    values: Any,
    *,
    ddof: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> float:
    """Return standard error of the mean ``s / sqrt(n)`` (assumes i.i.d. observations).

    Does not adjust for serial correlation or heteroskedasticity.
    """
    arr = _prepare_sample(values, min_length=1, missing_policy=missing_policy)
    d = _validate_ddof(ddof, arr.size)
    centered = arr - (math.fsum(float(x) for x in arr) / arr.size)
    with np.errstate(over="ignore", invalid="ignore"):
        var = math.fsum(float(x * x) for x in centered) / (arr.size - d)
    if not math.isfinite(var):
        raise ValueError("standard_error produced a non-finite value.")
    return math.sqrt(var) / math.sqrt(arr.size)
