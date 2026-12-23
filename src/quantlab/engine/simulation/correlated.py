"""Correlated multivariate Gaussian and GBM simulation (Step 4.4).

Fail-closed matrix policy:
- Uses Phase 3 ``validate_symmetric_matrix``, ``diagnose_matrix``, and ``cholesky_lower``.
- Never adds silent diagonal jitter, clips eigenvalues, symmetrizes, or repairs matrices.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from numpy.random import Generator

from quantlab.engine.math.matrix import (
    DEFAULT_EIGENVALUE_TOL,
    cholesky_lower,
    validate_symmetric_matrix,
)
from quantlab.engine.math.validation import (
    DEFAULT_ATOL,
    DEFAULT_RTOL,
    as_float64_1d,
    validate_finite_output,
    validate_non_negative_scalar,
    validate_positive_scalar,
)
from quantlab.engine.processes.time_grid import TimeGrid
from quantlab.engine.random.generators import validate_rng


def simulate_correlated_normals(
    correlation_matrix: Any,
    *,
    n_paths: int,
    n_steps: int,
    rng: Generator,
    tol: float = DEFAULT_EIGENVALUE_TOL,
    rtol: float = DEFAULT_RTOL,
    atol: float = DEFAULT_ATOL,
) -> np.ndarray:
    """Draw correlated standard-normal innovations of shape ``(n_paths, n_steps, n_assets)``.

    Fails closed if ``correlation_matrix`` is not symmetric, has non-unit diagonal, or
    is not strictly positive definite.
    """
    gen = validate_rng(rng)
    if isinstance(n_paths, bool) or not isinstance(n_paths, (int, np.integer)) or int(n_paths) <= 0:
        raise ValueError("n_paths must be a strict positive integer.")
    if isinstance(n_steps, bool) or not isinstance(n_steps, (int, np.integer)) or int(n_steps) <= 0:
        raise ValueError("n_steps must be a strict positive integer.")

    corr = validate_symmetric_matrix(correlation_matrix, rtol=rtol, atol=atol, name="correlation_matrix")
    if not np.allclose(np.diag(corr), 1.0, rtol=rtol, atol=atol):
        raise ValueError("correlation_matrix diagonal entries must all equal 1.0.")

    lower = cholesky_lower(corr, tol=tol, rtol=rtol, atol=atol)
    n_assets = corr.shape[0]
    indep = gen.standard_normal((int(n_paths), int(n_steps), n_assets))
    return validate_finite_output(indep @ lower.T, name="correlated normals")


def simulate_correlated_gbm(
    grid: TimeGrid,
    *,
    s0: Any,
    mu: Any,
    sigma: Any,
    correlation_matrix: Any,
    n_paths: int,
    rng: Generator,
    tol: float = DEFAULT_EIGENVALUE_TOL,
    rtol: float = DEFAULT_RTOL,
    atol: float = DEFAULT_ATOL,
) -> np.ndarray:
    """Simulate exact correlated multi-asset GBM paths of shape ``(n_paths, n_points, n_assets)``.

    Uses exact log-space transitions with Phase 3 jitter-free Cholesky factorization.
    """
    if not isinstance(grid, TimeGrid):
        raise TypeError(f"grid must be a TimeGrid instance, got {type(grid).__name__}.")
    s0_arr = as_float64_1d(s0, name="s0", min_length=1, allow_nan=False)
    mu_arr = as_float64_1d(mu, name="mu", min_length=1, allow_nan=False)
    sig_arr = as_float64_1d(sigma, name="sigma", min_length=1, allow_nan=False)
    n_assets = s0_arr.size
    if mu_arr.size != n_assets or sig_arr.size != n_assets:
        raise ValueError("s0, mu, and sigma must have identical lengths (n_assets).")
    for v in s0_arr:
        validate_positive_scalar(float(v), name="s0 entry")
    for v in sig_arr:
        validate_non_negative_scalar(float(v), name="sigma entry")

    corr = validate_symmetric_matrix(correlation_matrix, rtol=rtol, atol=atol, name="correlation_matrix")
    if corr.shape != (n_assets, n_assets):
        raise ValueError(
            f"correlation_matrix shape {corr.shape} does not match n_assets={n_assets}."
        )

    z_corr = simulate_correlated_normals(
        corr,
        n_paths=n_paths,
        n_steps=grid.n_steps,
        rng=rng,
        tol=tol,
        rtol=rtol,
        atol=atol,
    )
    dt = grid.dt.reshape(1, grid.n_steps, 1)
    mu_b = mu_arr.reshape(1, 1, n_assets)
    sig_b = sig_arr.reshape(1, 1, n_assets)

    log_inc = (mu_b - 0.5 * sig_b * sig_b) * dt + sig_b * np.sqrt(dt) * z_corr
    cum_log = np.cumsum(log_inc, axis=1)

    paths = np.empty((int(n_paths), grid.n_points, n_assets), dtype=np.float64)
    paths[:, 0, :] = s0_arr.reshape(1, n_assets)
    with np.errstate(over="ignore", under="ignore"):
        paths[:, 1:, :] = s0_arr.reshape(1, 1, n_assets) * np.exp(cum_log)
    if not np.all(np.isfinite(paths)) or not math.isfinite(float(np.max(paths))):
        raise ValueError("Correlated GBM paths produced non-finite value(s).")
    return paths
