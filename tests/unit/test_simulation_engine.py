"""Comprehensive tests for Phase 4 Monte Carlo simulation engine (Steps 4.1–4.7)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from quantlab.engine.processes import TimeGrid
from quantlab.engine.random.generators import create_rng
from quantlab.engine.simulation import (
    ReproducibilityManifest,
    SimulationConfig,
    run_simulation,
    simulate_correlated_gbm,
    simulate_correlated_normals,
    summarize_terminal_values,
)


def test_config_validation_and_measure_metadata() -> None:
    grid = TimeGrid.from_steps(0.0, 1.0, 4)
    cfg = SimulationConfig(
        model_name="gbm",
        model_params=(("mu", 0.05), ("sigma", 0.2), ("s0", 100.0)),
        grid=grid,
        n_paths=100,
        root_seed=42,
        chunk_size=30,
        measure="Q",
    )
    assert cfg.n_chunks == 4
    assert cfg.measure == "Q"
    assert cfg.params_dict() == {"mu": 0.05, "sigma": 0.2, "s0": 100.0}

    with pytest.raises(ValueError, match="measure"):
        SimulationConfig("gbm", (("mu", 0.05), ("sigma", 0.2), ("s0", 100.0)), grid, 10, 1, measure="X")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="strict integer"):
        SimulationConfig("bm", (), grid, True, 1)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="duplicate"):
        SimulationConfig("bm", (), grid, 10, 1, asset_names=("A", "A"))


def test_chunked_reproducibility_and_manifest_replay() -> None:
    grid = TimeGrid.from_points([0.0, 0.25, 0.75, 1.0])
    cfg = SimulationConfig(
        model_name="gbm",
        model_params=(("mu", 0.05), ("sigma", 0.2), ("s0", 100.0)),
        grid=grid,
        n_paths=250,
        root_seed=123,
        chunk_size=100,
        measure="P",
    )
    res1 = run_simulation(cfg, run_id="run-fixed-1")
    res2 = run_simulation(cfg, run_id="run-fixed-1")
    np.testing.assert_array_equal(res1.paths, res2.paths)
    assert res1.paths.shape == (250, 4) and res1.paths.dtype == np.float64

    # Deterministic JSON round-trip and exact replay from manifest
    raw_json = res1.manifest.to_json()
    restored = ReproducibilityManifest.from_json(raw_json)
    assert restored.run_id == "run-fixed-1"
    assert restored.bit_generator == "PCG64"
    res_replay = run_simulation(restored.config, run_id=restored.run_id)
    np.testing.assert_array_equal(res1.paths, res_replay.paths)

    # All 4 process adapters work via run_simulation
    for name, params in (
        ("bm", ()),
        ("abm", (("mu", 0.1), ("sigma", 0.3), ("x0", 2.0))),
        ("ou", (("theta", 1.5), ("mu", 1.0), ("sigma", 0.2), ("x0", 3.0))),
    ):
        r = run_simulation(SimulationConfig(name, params, grid, 50, 7, chunk_size=20))
        assert r.paths.shape == (50, 4)
        assert np.all(np.isfinite(r.paths))

    with pytest.raises(ValueError, match="Unsupported model_name"):
        run_simulation(SimulationConfig("heston", (), grid, 10, 1))


def test_correlated_simulation_matches_target_and_fails_closed() -> None:
    target = np.array([[1.0, 0.7, -0.3], [0.7, 1.0, 0.2], [-0.3, 0.2, 1.0]])
    z = simulate_correlated_normals(
        target, n_paths=50_000, n_steps=1, rng=create_rng(555)
    )[:, 0, :]
    emp_corr = np.corrcoef(z, rowvar=False)
    np.testing.assert_allclose(emp_corr, target, atol=0.02)

    grid = TimeGrid.from_steps(0.0, 1.0, 4)
    paths = simulate_correlated_gbm(
        grid,
        s0=[100.0, 50.0, 200.0],
        mu=[0.05, 0.03, 0.07],
        sigma=[0.2, 0.25, 0.15],
        correlation_matrix=target,
        n_paths=20_000,
        rng=create_rng(556),
    )
    assert paths.shape == (20_000, 5, 3)
    assert np.all(paths > 0.0)
    log_rets = np.log(paths[:, -1, :] / np.array([100.0, 50.0, 200.0]))
    np.testing.assert_allclose(np.corrcoef(log_rets, rowvar=False), target, atol=0.03)

    # Fail closed on non-PD, singular PSD, asymmetric, or non-unit diagonal
    with pytest.raises(ValueError, match="not positive definite"):
        simulate_correlated_normals([[1.0, 1.0], [1.0, 1.0]], n_paths=10, n_steps=1, rng=create_rng(1))
    with pytest.raises(ValueError, match="not positive definite"):
        simulate_correlated_normals([[1.0, 1.5], [1.5, 1.0]], n_paths=10, n_steps=1, rng=create_rng(1))
    with pytest.raises(ValueError, match="diagonal"):
        simulate_correlated_normals([[2.0, 0.1], [0.1, 1.0]], n_paths=10, n_steps=1, rng=create_rng(1))
    with pytest.raises(ValueError, match="symmetric"):
        simulate_correlated_normals([[1.0, 0.2], [0.5, 1.0]], n_paths=10, n_steps=1, rng=create_rng(1))


def test_terminal_summary_and_ci_coverage() -> None:
    grid = TimeGrid.from_steps(0.0, 1.0, 2)
    res = run_simulation(
        SimulationConfig(
            model_name="gbm",
            model_params=(("mu", 0.05), ("sigma", 0.2), ("s0", 100.0)),
            grid=grid,
            n_paths=80_000,
            root_seed=777,
            chunk_size=20_000,
        )
    )
    summary = summarize_terminal_values(res.paths[:, -1], confidence_level=0.95, ddof=1)
    theo_mean = 100.0 * math.exp(0.05)
    assert summary.n_paths == 80_000
    assert summary.ddof == 1
    assert summary.ci_low < summary.mean < summary.ci_high
    assert abs(summary.mean - theo_mean) <= 5.0 * summary.standard_error
    assert summary.q05 < summary.q50 < summary.q95

    with pytest.raises(ValueError, match="strictly inside \\(0, 1\\)"):
        summarize_terminal_values([1.0, 2.0, 3.0], confidence_level=1.0)
