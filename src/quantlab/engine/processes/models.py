"""Exact-discretization stochastic process models (Phase 3, Step 3.6).

All models:
- Require an explicit ``TimeGrid`` and explicit ``numpy.random.Generator`` (Step 3.4).
- Never use global RNG state or create implicit generators.
- Return ``float64`` arrays of shape ``(n_paths, grid.n_points)``, including ``t_0``.
- Support both uniform and non-uniform strictly increasing time grids.
- Remain independent of pandas, APIs, databases, and providers (ADR-002 / ADR-014).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.random import Generator

from quantlab.engine.math.validation import (
    validate_finite_output,
    validate_non_negative_scalar,
    validate_positive_scalar,
)
from quantlab.engine.processes.time_grid import TimeGrid
from quantlab.engine.random.generators import validate_rng


def _validate_real_scalar(value: Any, *, name: str) -> float:
    if isinstance(value, (bool, complex, str, bytes)) or value is None:
        raise TypeError(f"{name} must be a finite real scalar, got {type(value).__name__}.")
    coerced = float(value)
    if not math.isfinite(coerced):
        raise ValueError(f"{name} must be finite, got {value!r}.")
    return coerced


def _validate_n_paths(n_paths: Any) -> int:
    if isinstance(n_paths, bool) or not isinstance(n_paths, (int, np.integer)):
        raise TypeError(f"n_paths must be a strict positive integer, got {type(n_paths).__name__}.")
    n = int(n_paths)
    if n <= 0:
        raise ValueError(f"n_paths must be strictly positive (>= 1), got {n}.")
    return n


def _validate_grid(grid: Any) -> TimeGrid:
    if not isinstance(grid, TimeGrid):
        raise TypeError(f"grid must be a TimeGrid instance, got {type(grid).__name__}.")
    return grid


@dataclass(frozen=True, slots=True)
class BrownianMotion:
    """Standard Brownian motion ``W_0 = 0``, ``W_{t+dt} - W_t ~ N(0, dt)``."""

    def simulate(self, grid: TimeGrid, *, n_paths: int, rng: Generator) -> np.ndarray:
        g = _validate_grid(grid)
        n = _validate_n_paths(n_paths)
        gen = validate_rng(rng)
        sqrt_dt = np.sqrt(g.dt)
        paths = np.zeros((n, g.n_points), dtype=np.float64)
        z = gen.standard_normal((n, g.n_steps))
        np.cumsum(z * sqrt_dt, axis=1, out=paths[:, 1:])
        return validate_finite_output(paths, name="BrownianMotion paths")


@dataclass(frozen=True, slots=True)
class ArithmeticBrownianMotion:
    """Arithmetic Brownian motion ``dX_t = mu dt + sigma dW_t``."""

    mu: float
    sigma: float
    x0: float = 0.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "mu", _validate_real_scalar(self.mu, name="mu"))
        object.__setattr__(self, "sigma", validate_non_negative_scalar(self.sigma, name="sigma"))
        object.__setattr__(self, "x0", _validate_real_scalar(self.x0, name="x0"))

    def simulate(self, grid: TimeGrid, *, n_paths: int, rng: Generator) -> np.ndarray:
        g = _validate_grid(grid)
        n = _validate_n_paths(n_paths)
        gen = validate_rng(rng)
        dt = g.dt
        sqrt_dt = np.sqrt(dt)
        paths = np.empty((n, g.n_points), dtype=np.float64)
        paths[:, 0] = self.x0
        if self.sigma == 0.0:
            increments = np.broadcast_to(self.mu * dt, (n, g.n_steps))
        else:
            z = gen.standard_normal((n, g.n_steps))
            increments = self.mu * dt + self.sigma * sqrt_dt * z
        paths[:, 1:] = self.x0 + np.cumsum(increments, axis=1)
        return validate_finite_output(paths, name="ArithmeticBrownianMotion paths")


@dataclass(frozen=True, slots=True)
class GeometricBrownianMotion:
    """Geometric Brownian motion ``dS_t = mu S_t dt + sigma S_t dW_t``.

    Uses exact log-space transition:
    ``S_{t+dt} = S_t * exp((mu - 0.5 * sigma^2) * dt + sigma * sqrt(dt) * Z)``.
    ``mu`` is the arithmetic drift; ``mu - 0.5 * sigma^2`` is the log-price drift.
    """

    mu: float
    sigma: float
    s0: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "mu", _validate_real_scalar(self.mu, name="mu"))
        object.__setattr__(self, "sigma", validate_non_negative_scalar(self.sigma, name="sigma"))
        object.__setattr__(self, "s0", validate_positive_scalar(self.s0, name="s0"))

    def simulate(self, grid: TimeGrid, *, n_paths: int, rng: Generator) -> np.ndarray:
        g = _validate_grid(grid)
        n = _validate_n_paths(n_paths)
        gen = validate_rng(rng)
        dt = g.dt
        log_drift = (self.mu - 0.5 * self.sigma * self.sigma) * dt
        if self.sigma == 0.0:
            log_inc = np.broadcast_to(log_drift, (n, g.n_steps))
        else:
            z = gen.standard_normal((n, g.n_steps))
            log_inc = log_drift + self.sigma * np.sqrt(dt) * z
        cum_log = np.cumsum(log_inc, axis=1)
        paths = np.empty((n, g.n_points), dtype=np.float64)
        paths[:, 0] = self.s0
        with np.errstate(over="ignore", under="ignore"):
            paths[:, 1:] = self.s0 * np.exp(cum_log)
        return validate_finite_output(paths, name="GeometricBrownianMotion paths")


@dataclass(frozen=True, slots=True)
class OrnsteinUhlenbeckProcess:
    """Mean-reverting OU process ``dX_t = theta * (mu - X_t) dt + sigma dW_t``.

    Uses the exact conditional Gaussian transition with ``expm1`` for numerical
    stability when ``theta * dt`` is small.
    """

    theta: float
    mu: float
    sigma: float
    x0: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "theta", validate_positive_scalar(self.theta, name="theta"))
        object.__setattr__(self, "mu", _validate_real_scalar(self.mu, name="mu"))
        object.__setattr__(self, "sigma", validate_non_negative_scalar(self.sigma, name="sigma"))
        object.__setattr__(self, "x0", _validate_real_scalar(self.x0, name="x0"))

    @property
    def stationary_variance(self) -> float:
        """Long-run stationary variance ``sigma^2 / (2 * theta)``."""
        return (self.sigma * self.sigma) / (2.0 * self.theta)

    def conditional_mean(self, x_t: float, dt: float) -> float:
        """Exact conditional mean ``E[X_{t+dt} | X_t]``."""
        x = _validate_real_scalar(x_t, name="x_t")
        d = validate_positive_scalar(dt, name="dt")
        return self.mu + (x - self.mu) * math.exp(-self.theta * d)

    def conditional_variance(self, dt: float) -> float:
        """Exact conditional variance ``Var(X_{t+dt} | X_t)``."""
        d = validate_positive_scalar(dt, name="dt")
        return (self.sigma * self.sigma) * (-math.expm1(-2.0 * self.theta * d)) / (2.0 * self.theta)

    def simulate(self, grid: TimeGrid, *, n_paths: int, rng: Generator) -> np.ndarray:
        g = _validate_grid(grid)
        n = _validate_n_paths(n_paths)
        gen = validate_rng(rng)
        dt = g.dt
        decay = np.exp(-self.theta * dt)
        cond_std = self.sigma * np.sqrt((-np.expm1(-2.0 * self.theta * dt)) / (2.0 * self.theta))

        paths = np.empty((n, g.n_points), dtype=np.float64)
        paths[:, 0] = self.x0
        if self.sigma == 0.0:
            for i in range(g.n_steps):
                paths[:, i + 1] = self.mu + (paths[:, i] - self.mu) * decay[i]
        else:
            z = gen.standard_normal((n, g.n_steps))
            for i in range(g.n_steps):
                paths[:, i + 1] = (
                    self.mu + (paths[:, i] - self.mu) * decay[i] + cond_std[i] * z[:, i]
                )
        return validate_finite_output(paths, name="OrnsteinUhlenbeckProcess paths")
