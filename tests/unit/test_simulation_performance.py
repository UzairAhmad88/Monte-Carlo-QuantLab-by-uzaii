"""Lightweight repeatable performance & memory sanity checks (Step 4.7)."""

from __future__ import annotations

import tracemalloc

from quantlab.engine.processes import TimeGrid
from quantlab.engine.simulation import SimulationConfig, run_simulation


def test_chunked_simulation_memory_and_runtime_sanity() -> None:
    grid = TimeGrid.from_steps(0.0, 1.0, 50)
    cfg = SimulationConfig(
        model_name="gbm",
        model_params=(("mu", 0.05), ("sigma", 0.2), ("s0", 100.0)),
        grid=grid,
        n_paths=20_000,
        root_seed=999,
        chunk_size=5_000,
    )
    tracemalloc.start()
    try:
        res = run_simulation(cfg)
        _current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert res.paths.shape == (20_000, 51)
    assert res.manifest.n_chunks_executed == 4
    assert res.manifest.elapsed_seconds >= 0.0
    # Peak memory should stay well under 64 MiB for ~8 MiB output array
    assert peak < 64 * 1024 * 1024
