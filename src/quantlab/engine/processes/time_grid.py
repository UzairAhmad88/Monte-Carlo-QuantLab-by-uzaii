"""Immutable uniform and non-uniform time grids for stochastic processes (Step 3.6).

Time units are caller-defined and must be consistent across process parameters
(drift, volatility, mean-reversion speed) and grid endpoints.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from quantlab.engine.math.validation import as_float64_1d


def _validate_finite_time(value: Any, *, name: str) -> float:
    if isinstance(value, (bool, complex, str, bytes)) or value is None:
        raise TypeError(f"{name} must be a finite real scalar, got {type(value).__name__}.")
    coerced = float(value)
    if not np.isfinite(coerced):
        raise ValueError(f"{name} must be finite, got {value!r}.")
    return coerced


@dataclass(frozen=True, slots=True)
class TimeGrid:
    """Strictly increasing finite 1D time grid ``t_0 < t_1 < ... < t_m``."""

    points: np.ndarray

    def __post_init__(self) -> None:
        arr = as_float64_1d(self.points, name="points", min_length=2, allow_nan=False)
        diffs = np.diff(arr)
        if np.any(diffs <= 0.0):
            raise ValueError("TimeGrid points must be strictly increasing (all dt > 0).")
        arr.setflags(write=False)
        object.__setattr__(self, "points", arr)

    @classmethod
    def from_steps(cls, start: float, end: float, n_steps: int) -> TimeGrid:
        """Build a uniform grid with ``n_steps`` intervals and exact endpoints."""
        t0 = _validate_finite_time(start, name="start")
        t1 = _validate_finite_time(end, name="end")
        if t1 <= t0:
            raise ValueError(f"end ({t1!r}) must be strictly greater than start ({t0!r}).")
        if isinstance(n_steps, bool) or not isinstance(n_steps, (int, np.integer)):
            raise TypeError(f"n_steps must be a strict positive integer, got {type(n_steps).__name__}.")
        steps = int(n_steps)
        if steps <= 0:
            raise ValueError(f"n_steps must be strictly positive (>= 1), got {steps}.")
        pts = np.linspace(t0, t1, steps + 1, dtype=np.float64)
        pts[0] = t0
        pts[-1] = t1
        return cls(points=pts)

    @classmethod
    def from_points(cls, points: Any) -> TimeGrid:
        """Build a (possibly non-uniform) grid from an explicit strictly increasing sequence."""
        return cls(points=points)

    @property
    def start(self) -> float:
        return float(self.points[0])

    @property
    def end(self) -> float:
        return float(self.points[-1])

    @property
    def n_points(self) -> int:
        return int(self.points.size)

    @property
    def n_steps(self) -> int:
        return int(self.points.size - 1)

    @property
    def dt(self) -> np.ndarray:
        """Return 1D array of strictly positive step increments ``Delta t_i``."""
        return np.diff(self.points)

    @property
    def is_uniform(self) -> bool:
        diffs = self.dt
        return bool(np.allclose(diffs, diffs[0], rtol=1e-12, atol=1e-12))
