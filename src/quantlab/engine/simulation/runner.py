"""Chunked Monte Carlo simulation execution engine (Step 4.2)."""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from quantlab.engine.random.generators import spawn_rngs
from quantlab.engine.simulation.adapters import build_process_adapter
from quantlab.engine.simulation.config import ReproducibilityManifest, SimulationConfig


@dataclass(frozen=True, slots=True)
class SimulationResult:
    """Output container holding simulated paths and their reproducibility manifest."""

    paths: np.ndarray
    manifest: ReproducibilityManifest


def run_simulation(config: SimulationConfig, *, run_id: str | None = None) -> SimulationResult:
    """Execute a validated univariate Monte Carlo simulation using chunked PCG64 streams.

    Each chunk ``i`` draws from ``spawn_rngs(config.root_seed, config.n_chunks)[i]``,
    so repeated runs with identical ``(root_seed, n_paths, chunk_size)`` produce
    bit-identical paths. Output shape is ``(config.n_paths, config.grid.n_points)``.
    """
    if not isinstance(config, SimulationConfig):
        raise TypeError(f"config must be a SimulationConfig, got {type(config).__name__}.")
    if config.n_assets != 1:
        raise ValueError(
            f"run_simulation supports 1 asset; got {config.n_assets}. "
            "Use simulate_correlated_gbm for multi-asset simulations."
        )

    adapter = build_process_adapter(config)
    chunk_size = config.chunk_size or config.n_paths
    n_chunks = config.n_chunks
    child_rngs = spawn_rngs(config.root_seed, n_chunks)

    t0 = time.perf_counter()
    paths = np.empty((config.n_paths, config.grid.n_points), dtype=np.float64)
    offset = 0
    for rng_i in child_rngs:
        take = min(chunk_size, config.n_paths - offset)
        paths[offset : offset + take] = adapter.simulate(config.grid, n_paths=take, rng=rng_i)
        offset += take
    elapsed = time.perf_counter() - t0

    manifest = ReproducibilityManifest.build(
        config,
        elapsed_seconds=elapsed,
        run_id=run_id,
    )
    return SimulationResult(paths=paths, manifest=manifest)
