"""Thin process adapters connecting Phase 3 models to the simulation runner (Step 4.3).

Zero mathematical duplication: every adapter delegates directly to the accepted Phase 3
stochastic-process classes in ``quantlab.engine.processes``.
"""

from __future__ import annotations

from typing import Protocol

import numpy as np
from numpy.random import Generator

from quantlab.engine.processes import (
    ArithmeticBrownianMotion,
    BrownianMotion,
    GeometricBrownianMotion,
    OrnsteinUhlenbeckProcess,
    TimeGrid,
)
from quantlab.engine.simulation.config import SimulationConfig

SUPPORTED_MODELS: tuple[str, ...] = ("bm", "abm", "gbm", "ou")


class ProcessAdapter(Protocol):
    """Protocol implemented by univariate Phase 3 process adapters."""

    def simulate(self, grid: TimeGrid, *, n_paths: int, rng: Generator) -> np.ndarray: ...


def build_process_adapter(config: SimulationConfig) -> ProcessAdapter:
    """Instantiate the matching Phase 3 process object from ``SimulationConfig``."""
    params = config.params_dict()
    model = config.model_name.lower()

    if model == "bm":
        if params:
            raise ValueError(f"BrownianMotion ('bm') accepts no parameters, got {sorted(params)}.")
        return BrownianMotion()

    if model == "abm":
        _require_keys(params, required={"mu", "sigma"}, optional={"x0"}, model="abm")
        return ArithmeticBrownianMotion(
            mu=params["mu"],
            sigma=params["sigma"],
            x0=params.get("x0", 0.0),
        )

    if model == "gbm":
        _require_keys(params, required={"mu", "sigma", "s0"}, optional=set(), model="gbm")
        return GeometricBrownianMotion(
            mu=params["mu"],
            sigma=params["sigma"],
            s0=params["s0"],
        )

    if model == "ou":
        _require_keys(params, required={"theta", "mu", "sigma", "x0"}, optional=set(), model="ou")
        return OrnsteinUhlenbeckProcess(
            theta=params["theta"],
            mu=params["mu"],
            sigma=params["sigma"],
            x0=params["x0"],
        )

    raise ValueError(f"Unsupported model_name {config.model_name!r}; expected one of {SUPPORTED_MODELS}.")


def _require_keys(
    params: dict[str, float],
    *,
    required: set[str],
    optional: set[str],
    model: str,
) -> None:
    keys = set(params.keys())
    missing = required - keys
    extra = keys - required - optional
    if missing:
        raise ValueError(f"Model {model!r} missing required parameter(s): {sorted(missing)}.")
    if extra:
        raise ValueError(f"Model {model!r} received unexpected parameter(s): {sorted(extra)}.")
