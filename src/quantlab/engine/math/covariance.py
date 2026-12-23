"""Pure NumPy covariance and Pearson correlation calculations (Phase 3, Step 3.5).

Input orientation for 2D arrays:
- Rows represent observations (``n_obs``).
- Columns represent variables / assets (``n_vars``).

Missing-data policy:
- ``missing_policy="raise"`` (default): reject any ``NaN``.
- ``missing_policy="drop"``: complete-case row deletion across all variables.
- Infinities (``+inf`` / ``-inf``) always raise ``ValueError``.
"""

from __future__ import annotations

import math
from typing import Any, Literal

import numpy as np

from quantlab.engine.math.matrix import as_float64_2d
from quantlab.engine.math.validation import as_float64_1d, validate_same_shape

MissingPolicy = Literal["raise", "drop"]
_VALID_MISSING_POLICIES: tuple[MissingPolicy, ...] = ("raise", "drop")
_CORR_BOUND_TOL: float = 1e-12


def _validate_policy(missing_policy: str) -> MissingPolicy:
    if not isinstance(missing_policy, str) or missing_policy not in _VALID_MISSING_POLICIES:
        raise ValueError(
            f"missing_policy must be one of {_VALID_MISSING_POLICIES}, got {missing_policy!r}."
        )
    return missing_policy  # type: ignore[return-value]


def _validate_ddof(ddof: Any, n_obs: int) -> int:
    if isinstance(ddof, bool) or not isinstance(ddof, int):
        raise TypeError(f"ddof must be an integer, not {type(ddof).__name__}.")
    if ddof < 0 or ddof >= n_obs:
        raise ValueError(f"ddof must satisfy 0 <= ddof < n_obs ({n_obs}), got {ddof}.")
    return ddof


def _prepare_pair(
    x: Any, y: Any, *, missing_policy: MissingPolicy = "raise"
) -> tuple[np.ndarray, np.ndarray]:
    policy = _validate_policy(missing_policy)
    ax = as_float64_1d(x, name="x", min_length=1, allow_nan=(policy == "drop"))
    ay = as_float64_1d(y, name="y", min_length=1, allow_nan=(policy == "drop"))
    validate_same_shape(ax, ay, name_a="x", name_b="y")
    if policy == "drop":
        mask = ~(np.isnan(ax) | np.isnan(ay))
        ax = ax[mask]
        ay = ay[mask]
    if ax.size == 0:
        raise ValueError("No valid complete-case observations remain after dropping NaN values.")
    return ax, ay


def _prepare_2d(observations: Any, *, missing_policy: MissingPolicy = "raise") -> np.ndarray:
    policy = _validate_policy(missing_policy)
    arr = as_float64_2d(
        observations, name="observations", min_rows=1, min_cols=1, allow_nan=(policy == "drop")
    )
    if policy == "drop":
        mask = ~np.isnan(arr).any(axis=1)
        arr = arr[mask]
    if arr.shape[0] == 0:
        raise ValueError("No valid complete-case observation rows remain after dropping NaN values.")
    return arr


def covariance(
    x: Any,
    y: Any,
    *,
    ddof: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> float:
    """Compute sample (``ddof=1``, default) or population (``ddof=0``) covariance."""
    ax, ay = _prepare_pair(x, y, missing_policy=missing_policy)
    d = _validate_ddof(ddof, ax.size)
    cx = ax - (math.fsum(float(v) for v in ax) / ax.size)
    cy = ay - (math.fsum(float(v) for v in ay) / ay.size)
    with np.errstate(over="ignore", invalid="ignore"):
        result = math.fsum(float(a * b) for a, b in zip(cx, cy, strict=True)) / (ax.size - d)
    if not math.isfinite(result):
        raise ValueError("covariance produced a non-finite value.")
    return result


def covariance_matrix(
    observations: Any,
    *,
    ddof: int = 1,
    missing_policy: MissingPolicy = "raise",
) -> np.ndarray:
    """Compute covariance matrix for 2D ``(n_obs, n_vars)`` observations."""
    arr = _prepare_2d(observations, missing_policy=missing_policy)
    n_obs = arr.shape[0]
    d = _validate_ddof(ddof, n_obs)
    means = np.mean(arr, axis=0, keepdims=True)
    centered = arr - means
    with np.errstate(over="ignore", invalid="ignore"):
        cov = (centered.T @ centered) / float(n_obs - d)
    if not np.all(np.isfinite(cov)):
        raise ValueError("covariance_matrix produced non-finite value(s).")
    # Ensure exact symmetry against rounding noise from matrix multiply.
    return np.ascontiguousarray(0.5 * (cov + cov.T), dtype=np.float64)


def pearson_correlation(
    x: Any,
    y: Any,
    *,
    missing_policy: MissingPolicy = "raise",
) -> float:
    """Compute Pearson correlation between ``x`` and ``y``.

    Raises ``ValueError`` if either variable has zero variance (constant series).
    """
    ax, ay = _prepare_pair(x, y, missing_policy=missing_policy)
    if ax.size < 2:
        raise ValueError(f"pearson_correlation requires at least 2 observations, got {ax.size}.")
    cov_xy = covariance(ax, ay, ddof=1, missing_policy="raise")
    var_x = covariance(ax, ax, ddof=1, missing_policy="raise")
    var_y = covariance(ay, ay, ddof=1, missing_policy="raise")
    if var_x == 0.0 or var_y == 0.0:
        raise ValueError("pearson_correlation is undefined for zero-variance (constant) input.")
    corr = cov_xy / math.sqrt(var_x * var_y)
    if not math.isfinite(corr) or abs(corr) > 1.0 + _CORR_BOUND_TOL:
        raise ValueError(f"pearson_correlation produced invalid value: {corr!r}.")
    return float(max(-1.0, min(1.0, corr)))


def correlation_matrix(
    observations: Any,
    *,
    missing_policy: MissingPolicy = "raise",
) -> np.ndarray:
    """Compute Pearson correlation matrix for 2D ``(n_obs, n_vars)`` observations.

    Raises ``ValueError`` if any column has zero variance (constant variable).
    """
    arr = _prepare_2d(observations, missing_policy=missing_policy)
    if arr.shape[0] < 2:
        raise ValueError(
            f"correlation_matrix requires at least 2 observation rows, got {arr.shape[0]}."
        )
    cov = covariance_matrix(arr, ddof=1, missing_policy="raise")
    diag = np.diag(cov)
    if np.any(diag <= 0.0):
        raise ValueError("correlation_matrix is undefined when any column has zero variance.")
    stds = np.sqrt(diag)
    corr = cov / np.outer(stds, stds)
    if not np.all(np.isfinite(corr)):
        raise ValueError("correlation_matrix produced non-finite value(s).")
    if np.max(np.abs(corr)) > 1.0 + _CORR_BOUND_TOL:
        raise ValueError("correlation_matrix produced value(s) outside [-1, 1].")
    corr = np.clip(0.5 * (corr + corr.T), -1.0, 1.0)
    np.fill_diagonal(corr, 1.0)
    return np.ascontiguousarray(corr, dtype=np.float64)
