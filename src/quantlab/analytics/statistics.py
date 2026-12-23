"""Pandas Series/DataFrame-facing descriptive statistics (Phase 3, Step 3.2).

Architectural note (ADR-014): ``.importlinter`` contract ``analytics_isolation``
forbids ``quantlab.analytics`` from importing ``quantlab.engine``. This module
implements strictly aligned mathematical definitions validated by parity tests.
"""

from __future__ import annotations

import math
from typing import Any, Literal

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

MissingPolicy = Literal["raise", "drop"]
_VALID_MISSING_POLICIES: tuple[MissingPolicy, ...] = ("raise", "drop")


def _prepare_series(
    values: pd.Series,
    *,
    name: str = "values",
    min_length: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> np.ndarray:
    if not isinstance(values, pd.Series):
        raise TypeError(f"{name} must be a pandas Series, got {type(values).__name__}.")
    if not isinstance(missing_policy, str) or missing_policy not in _VALID_MISSING_POLICIES:
        raise ValueError(
            f"missing_policy must be one of {_VALID_MISSING_POLICIES}, got {missing_policy!r}."
        )
    if pd.api.types.is_bool_dtype(values.dtype) or not pd.api.types.is_numeric_dtype(values.dtype):
        raise ValueError(f"{name} must have a real numeric dtype, got {values.dtype!r}.")
    if pd.api.types.is_complex_dtype(values.dtype):
        raise ValueError(f"{name} must not have a complex dtype, got {values.dtype!r}.")

    arr = values.astype(np.float64).to_numpy(copy=True)
    if np.isinf(arr).any():
        raise ValueError(f"{name} must not contain infinite values (+inf or -inf).")
    if np.isnan(arr).any():
        if missing_policy == "raise":
            raise ValueError(
                f"{name} contains missing (NaN) values; pass missing_policy='drop' "
                "to exclude NaN observations explicitly."
            )
        arr = arr[~np.isnan(arr)]
    if arr.size < min_length:
        raise ValueError(
            f"{name} must contain at least {min_length} valid observation(s), got {arr.size}."
        )
    return arr


def _validate_ddof(ddof: Any, n: int) -> int:
    if isinstance(ddof, bool) or not isinstance(ddof, int):
        raise TypeError(f"ddof must be an integer, not {type(ddof).__name__}.")
    if ddof < 0 or ddof >= n:
        raise ValueError(f"ddof must satisfy 0 <= ddof < n ({n}), got {ddof}.")
    return ddof


def _validate_probability(q: Any) -> float:
    if isinstance(q, (bool, complex, str, bytes)) or q is None:
        raise TypeError(f"q must be a real numeric scalar in [0, 1], got {type(q).__name__}.")
    if isinstance(q, np.generic) and (
        np.issubdtype(q.dtype, np.bool_) or np.issubdtype(q.dtype, np.complexfloating)
    ):
        raise TypeError(f"q must be a real numeric scalar in [0, 1], got {q.dtype!r}.")
    qf = float(q)
    if not math.isfinite(qf) or qf < 0.0 or qf > 1.0:
        raise ValueError(f"q must be finite and within [0, 1], got {q!r}.")
    return qf


def count(values: pd.Series, *, missing_policy: MissingPolicy = "raise") -> int:
    return int(_prepare_series(values, min_length=1, missing_policy=missing_policy).size)


def total_sum(values: pd.Series, *, missing_policy: MissingPolicy = "raise") -> float:
    arr = _prepare_series(values, min_length=1, missing_policy=missing_policy)
    result = math.fsum(float(x) for x in arr)
    if not math.isfinite(result):
        raise ValueError("total_sum produced a non-finite value.")
    return result


def mean(values: pd.Series, *, missing_policy: MissingPolicy = "raise") -> float:
    arr = _prepare_series(values, min_length=1, missing_policy=missing_policy)
    return math.fsum(float(x) for x in arr) / arr.size


def median(values: pd.Series, *, missing_policy: MissingPolicy = "raise") -> float:
    return float(np.median(_prepare_series(values, min_length=1, missing_policy=missing_policy)))


def minimum(values: pd.Series, *, missing_policy: MissingPolicy = "raise") -> float:
    return float(np.min(_prepare_series(values, min_length=1, missing_policy=missing_policy)))


def maximum(values: pd.Series, *, missing_policy: MissingPolicy = "raise") -> float:
    return float(np.max(_prepare_series(values, min_length=1, missing_policy=missing_policy)))


def value_range(values: pd.Series, *, missing_policy: MissingPolicy = "raise") -> float:
    arr = _prepare_series(values, min_length=1, missing_policy=missing_policy)
    with np.errstate(over="ignore", invalid="ignore"):
        result = float(np.max(arr) - np.min(arr))
    if not math.isfinite(result):
        raise ValueError("value_range produced a non-finite value.")
    return result


def variance(
    values: pd.Series,
    *,
    ddof: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> float:
    arr = _prepare_series(values, min_length=1, missing_policy=missing_policy)
    d = _validate_ddof(ddof, arr.size)
    centered = arr - (math.fsum(float(x) for x in arr) / arr.size)
    with np.errstate(over="ignore", invalid="ignore"):
        result = math.fsum(float(x * x) for x in centered) / (arr.size - d)
    if not math.isfinite(result):
        raise ValueError("variance produced a non-finite value.")
    return result


def standard_deviation(
    values: pd.Series,
    *,
    ddof: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> float:
    return math.sqrt(variance(values, ddof=ddof, missing_policy=missing_policy))


def quantile(
    values: pd.Series,
    q: float,
    *,
    method: str = "linear",
    missing_policy: MissingPolicy = "raise",
) -> float:
    qf = _validate_probability(q)
    arr = _prepare_series(values, min_length=1, missing_policy=missing_policy)
    return float(np.quantile(arr, qf, method=method))


def interquartile_range(
    values: pd.Series,
    *,
    method: str = "linear",
    missing_policy: MissingPolicy = "raise",
) -> float:
    arr = _prepare_series(values, min_length=1, missing_policy=missing_policy)
    return float(np.quantile(arr, 0.75, method=method) - np.quantile(arr, 0.25, method=method))


def skewness(
    values: pd.Series,
    *,
    bias: bool = False,
    missing_policy: MissingPolicy = "raise",
) -> float:
    if not isinstance(bias, bool):
        raise TypeError(f"bias must be a bool, not {type(bias).__name__}.")
    min_n = 1 if bias else 3
    arr = _prepare_series(values, min_length=min_n, missing_policy=missing_policy)
    if np.all(arr == arr[0]):
        raise ValueError("skewness is undefined for a constant sample (zero variance).")
    result = float(scipy_stats.skew(arr, bias=bias))
    if not math.isfinite(result):
        raise ValueError("skewness is undefined or non-finite for the provided sample.")
    return result


def kurtosis(
    values: pd.Series,
    *,
    fisher: bool = True,
    bias: bool = False,
    missing_policy: MissingPolicy = "raise",
) -> float:
    if not isinstance(fisher, bool):
        raise TypeError(f"fisher must be a bool, not {type(fisher).__name__}.")
    if not isinstance(bias, bool):
        raise TypeError(f"bias must be a bool, not {type(bias).__name__}.")
    min_n = 1 if bias else 4
    arr = _prepare_series(values, min_length=min_n, missing_policy=missing_policy)
    if np.all(arr == arr[0]):
        raise ValueError("kurtosis is undefined for a constant sample (zero variance).")
    result = float(scipy_stats.kurtosis(arr, fisher=fisher, bias=bias))
    if not math.isfinite(result):
        raise ValueError("kurtosis is undefined or non-finite for the provided sample.")
    return result


def standard_error(
    values: pd.Series,
    *,
    ddof: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> float:
    arr = _prepare_series(values, min_length=1, missing_policy=missing_policy)
    d = _validate_ddof(ddof, arr.size)
    centered = arr - (math.fsum(float(x) for x in arr) / arr.size)
    with np.errstate(over="ignore", invalid="ignore"):
        var = math.fsum(float(x * x) for x in centered) / (arr.size - d)
    if not math.isfinite(var):
        raise ValueError("standard_error produced a non-finite value.")
    return math.sqrt(var) / math.sqrt(arr.size)


def column_summary(
    df: pd.DataFrame,
    *,
    ddof: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> pd.DataFrame:
    """Compute column-wise descriptive statistics preserving ``df.columns``.

    Fail-closed contract: every column must support all requested estimators; any
    failure (constant column, insufficient observations, duplicate column names,
    non-finite result) raises ``ValueError`` and aborts the entire summary.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"df must be a pandas DataFrame, got {type(df).__name__}.")
    if df.shape[1] == 0:
        raise ValueError("df must contain at least 1 column.")
    if df.columns.has_duplicates:
        raise ValueError("DataFrame contains duplicate column names.")
    summary: dict[Any, dict[str, float]] = {}
    for col in df.columns:
        s = df[col]
        try:
            summary[col] = {
                "count": float(count(s, missing_policy=missing_policy)),
                "sum": total_sum(s, missing_policy=missing_policy),
                "mean": mean(s, missing_policy=missing_policy),
                "median": median(s, missing_policy=missing_policy),
                "min": minimum(s, missing_policy=missing_policy),
                "max": maximum(s, missing_policy=missing_policy),
                "range": value_range(s, missing_policy=missing_policy),
                "variance": variance(s, ddof=ddof, missing_policy=missing_policy),
                "std": standard_deviation(s, ddof=ddof, missing_policy=missing_policy),
                "q25": quantile(s, 0.25, missing_policy=missing_policy),
                "q75": quantile(s, 0.75, missing_policy=missing_policy),
                "iqr": interquartile_range(s, missing_policy=missing_policy),
                "skewness": skewness(s, bias=False, missing_policy=missing_policy),
                "excess_kurtosis": kurtosis(
                    s, fisher=True, bias=False, missing_policy=missing_policy
                ),
                "standard_error": standard_error(s, ddof=ddof, missing_policy=missing_policy),
            }
        except (ValueError, TypeError) as exc:
            raise ValueError(f"column_summary failed for column {col!r}: {exc}") from exc
    return pd.DataFrame(summary)[df.columns]
