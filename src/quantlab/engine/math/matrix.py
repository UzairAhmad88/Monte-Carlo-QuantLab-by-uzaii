"""Pure NumPy matrix validation, eigenvalue diagnostics, and Cholesky factorization (Step 3.5).

No silent symmetrization, eigenvalue clipping, or diagonal jitter is performed.
No pandas, API, DB, or provider dependencies (ADR-002 / ADR-014).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from quantlab.engine.math.validation import DEFAULT_ATOL, DEFAULT_RTOL, validate_non_negative_scalar

DEFAULT_EIGENVALUE_TOL: float = 1e-10


@dataclass(frozen=True, slots=True)
class MatrixDiagnostics:
    """Eigenvalue-based definiteness diagnostics for a symmetric matrix."""

    min_eigenvalue: float
    max_eigenvalue: float
    is_psd: bool
    is_positive_definite: bool
    is_singular_psd: bool
    tol: float


def as_float64_2d(
    matrix: Any,
    *,
    name: str = "matrix",
    min_rows: int = 1,
    min_cols: int = 1,
    allow_nan: bool = False,
) -> np.ndarray:
    """Convert a 2D real-numeric array-like to a contiguous ``float64`` copy."""
    if isinstance(matrix, (str, bytes)):
        raise TypeError(f"{name} must be a 2D numeric array, not {type(matrix).__name__}.")
    raw = np.asarray(matrix)
    if raw.ndim != 2:
        raise ValueError(f"{name} must be 2-dimensional, got {raw.ndim}D shape {raw.shape}.")
    if raw.shape[0] < min_rows or raw.shape[1] < min_cols:
        raise ValueError(
            f"{name} must have shape at least ({min_rows}, {min_cols}), got {raw.shape}."
        )
    if np.issubdtype(raw.dtype, np.bool_) or np.issubdtype(raw.dtype, np.complexfloating):
        raise ValueError(f"{name} must have a real numeric dtype, got {raw.dtype!r}.")
    if raw.dtype.kind not in ("i", "u", "f"):
        raise ValueError(f"{name} must have a real numeric dtype, got {raw.dtype!r}.")

    arr = np.array(raw, dtype=np.float64, copy=True)
    if np.isinf(arr).any():
        raise ValueError(f"{name} must not contain infinite values (+inf or -inf).")
    if not allow_nan and np.isnan(arr).any():
        raise ValueError(f"{name} must not contain NaN values.")
    return arr


def validate_square_matrix(matrix: Any, *, name: str = "matrix") -> np.ndarray:
    """Validate that ``matrix`` is 2D, square, finite, and real numeric."""
    arr = as_float64_2d(matrix, name=name, min_rows=1, min_cols=1, allow_nan=False)
    if arr.shape[0] != arr.shape[1]:
        raise ValueError(f"{name} must be square, got shape {arr.shape}.")
    return arr


def is_symmetric(
    matrix: Any,
    *,
    rtol: float = DEFAULT_RTOL,
    atol: float = DEFAULT_ATOL,
) -> bool:
    """Return ``True`` if square finite ``matrix`` equals its transpose within tolerance."""
    r = validate_non_negative_scalar(rtol, name="rtol")
    a = validate_non_negative_scalar(atol, name="atol")
    arr = validate_square_matrix(matrix)
    return bool(np.allclose(arr, arr.T, rtol=r, atol=a))


def validate_symmetric_matrix(
    matrix: Any,
    *,
    rtol: float = DEFAULT_RTOL,
    atol: float = DEFAULT_ATOL,
    name: str = "matrix",
) -> np.ndarray:
    """Validate square finite symmetry without modifying the input matrix."""
    arr = validate_square_matrix(matrix, name=name)
    r = validate_non_negative_scalar(rtol, name="rtol")
    a = validate_non_negative_scalar(atol, name="atol")
    if not np.allclose(arr, arr.T, rtol=r, atol=a):
        max_asym = float(np.max(np.abs(arr - arr.T)))
        raise ValueError(
            f"{name} must be symmetric within rtol={r}, atol={a} (max asymmetry={max_asym:.3e})."
        )
    return arr


def diagnose_matrix(
    matrix: Any,
    *,
    tol: float = DEFAULT_EIGENVALUE_TOL,
    rtol: float = DEFAULT_RTOL,
    atol: float = DEFAULT_ATOL,
) -> MatrixDiagnostics:
    """Compute eigenvalue-based PSD, positive-definite, and singularity diagnostics.

    Distinguishes:
    - Positive definite: ``min_eigenvalue > tol``
    - Singular PSD: ``-tol <= min_eigenvalue <= tol``
    - Indefinite / non-PSD: ``min_eigenvalue < -tol``
    """
    t = validate_non_negative_scalar(tol, name="tol")
    arr = validate_symmetric_matrix(matrix, rtol=rtol, atol=atol)
    eigs = np.linalg.eigvalsh(arr)
    min_eig = float(eigs[0])
    max_eig = float(eigs[-1])
    if not (math.isfinite(min_eig) and math.isfinite(max_eig)):
        raise ValueError("Matrix eigenvalue computation produced non-finite value(s).")
    is_psd = min_eig >= -t
    is_pd = min_eig > t
    return MatrixDiagnostics(
        min_eigenvalue=min_eig,
        max_eigenvalue=max_eig,
        is_psd=is_psd,
        is_positive_definite=is_pd,
        is_singular_psd=is_psd and not is_pd,
        tol=t,
    )


def condition_number(
    matrix: Any,
    *,
    norm: float | str | None = 2,
    rank_tol: float | None = None,
) -> float:
    """Return the matrix condition number under NumPy's ``norm`` convention (default 2-norm).

    Uses an SVD-based, scale-invariant numerical-rank check (Golub & Van Loan / NumPy
    convention: ``tol = max(m, n) * eps * s_max`` when ``rank_tol`` is ``None``) so
    exact and BLAS-rounded rank-deficient matrices return ``+inf`` consistently across
    platforms. Valid nonsingular (including ill-conditioned but full-rank) matrices
    return their finite ``np.linalg.cond`` value unchanged.
    """
    arr = validate_square_matrix(matrix)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        s = np.linalg.svd(arr, compute_uv=False)
    if not np.all(np.isfinite(s)):
        raise ValueError("condition_number SVD produced non-finite singular value(s).")
    s_max = float(s[0])
    s_min = float(s[-1])
    if s_max == 0.0:
        return math.inf
    if rank_tol is None:
        tol = float(max(arr.shape)) * float(np.finfo(np.float64).eps) * s_max
    else:
        tol = validate_non_negative_scalar(rank_tol, name="rank_tol")
    if s_min <= tol:
        return math.inf
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        cond = float(np.linalg.cond(arr, p=norm))
    if math.isnan(cond):
        raise ValueError("condition_number produced NaN.")
    return cond


def cholesky_lower(
    matrix: Any,
    *,
    tol: float = DEFAULT_EIGENVALUE_TOL,
    rtol: float = DEFAULT_RTOL,
    atol: float = DEFAULT_ATOL,
) -> np.ndarray:
    """Return lower-triangular Cholesky factor ``L`` such that ``A == L @ L.T``.

    Requires strict symmetry and positive definiteness. Never adds silent diagonal jitter.
    """
    arr = validate_symmetric_matrix(matrix, rtol=rtol, atol=atol)
    diag = diagnose_matrix(arr, tol=tol, rtol=rtol, atol=atol)
    if not diag.is_positive_definite:
        raise ValueError(
            f"Matrix is not positive definite (min_eigenvalue={diag.min_eigenvalue:.3e}, "
            f"tol={diag.tol:.3e}); Cholesky factorization rejected."
        )
    try:
        return np.linalg.cholesky(arr)
    except np.linalg.LinAlgError as exc:
        raise ValueError(f"Cholesky factorization failed: {exc}") from exc
