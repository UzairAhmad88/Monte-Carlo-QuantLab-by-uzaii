"""Deterministic and statistical tests for Step 3.6 stochastic processes."""

from __future__ import annotations

import math

import numpy as np
import pytest

from quantlab.engine.processes import (
    ArithmeticBrownianMotion,
    BrownianMotion,
    GeometricBrownianMotion,
    OrnsteinUhlenbeckProcess,
    TimeGrid,
)
from quantlab.engine.random.generators import create_rng


def test_time_grid_uniform_non_uniform_and_validation() -> None:
    u = TimeGrid.from_steps(0.0, 2.0, 4)
    assert u.n_points == 5 and u.n_steps == 4 and u.is_uniform
    np.testing.assert_allclose(u.dt, [0.5, 0.5, 0.5, 0.5], rtol=1e-12)

    nu = TimeGrid.from_points([0.0, 0.1, 0.5, 2.0])
    assert not nu.is_uniform
    np.testing.assert_allclose(nu.dt, [0.1, 0.4, 1.5], rtol=1e-12)
    with pytest.raises(ValueError):
        nu.points[0] = 99.0  # read-only

    with pytest.raises(ValueError, match="strictly greater"):
        TimeGrid.from_steps(1.0, 1.0, 5)
    with pytest.raises(TypeError, match="strict positive integer"):
        TimeGrid.from_steps(0.0, 1.0, True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="strictly increasing"):
        TimeGrid.from_points([0.0, 0.5, 0.5, 1.0])
    with pytest.raises(ValueError, match="strictly increasing"):
        TimeGrid.from_points([0.0, 1.0, 0.5])


def test_deterministic_zero_volatility_and_reproducibility() -> None:
    grid = TimeGrid.from_points([0.0, 0.25, 1.0, 2.5])

    bm_a = BrownianMotion().simulate(grid, n_paths=5, rng=create_rng(42))
    bm_b = BrownianMotion().simulate(grid, n_paths=5, rng=create_rng(42))
    np.testing.assert_array_equal(bm_a, bm_b)
    assert np.all(bm_a[:, 0] == 0.0)
    assert bm_a.shape == (5, 4) and bm_a.dtype == np.float64

    abm = ArithmeticBrownianMotion(mu=0.5, sigma=0.0, x0=10.0).simulate(
        grid, n_paths=2, rng=create_rng(1)
    )
    np.testing.assert_allclose(abm[0], 10.0 + 0.5 * grid.points, rtol=1e-12)

    gbm = GeometricBrownianMotion(mu=0.08, sigma=0.0, s0=100.0).simulate(
        grid, n_paths=2, rng=create_rng(1)
    )
    np.testing.assert_allclose(gbm[0], 100.0 * np.exp(0.08 * grid.points), rtol=1e-12)

    ou = OrnsteinUhlenbeckProcess(theta=1.5, mu=5.0, sigma=0.0, x0=10.0)
    ou_paths = ou.simulate(grid, n_paths=2, rng=create_rng(1))
    expected_ou = 5.0 + (10.0 - 5.0) * np.exp(-1.5 * grid.points)
    np.testing.assert_allclose(ou_paths[0], expected_ou, rtol=1e-12)


def test_statistical_moments_for_all_four_processes() -> None:
    n_paths = 100_000
    grid = TimeGrid.from_points([0.0, 0.3, 1.0, 1.8])
    t_end = grid.end

    # Brownian Motion: E[W_t]=0, Var(W_t)=t, Var(dW_i)=dt_i
    bm = BrownianMotion().simulate(grid, n_paths=n_paths, rng=create_rng(200))
    assert abs(float(bm[:, -1].mean())) <= 5.0 * math.sqrt(t_end / n_paths)
    assert float(bm[:, -1].var(ddof=1)) == pytest.approx(t_end, rel=0.05)
    for i, dt_i in enumerate(grid.dt):
        inc = bm[:, i + 1] - bm[:, i]
        assert float(inc.var(ddof=1)) == pytest.approx(float(dt_i), rel=0.05)

    # ABM: E[X_t] = x0 + mu*t, Var(X_t) = sigma^2 * t
    abm = ArithmeticBrownianMotion(mu=0.4, sigma=1.2, x0=3.0).simulate(
        grid, n_paths=n_paths, rng=create_rng(201)
    )
    abm_var = (1.2**2) * t_end
    assert abs(float(abm[:, -1].mean()) - (3.0 + 0.4 * t_end)) <= 5.0 * math.sqrt(abm_var / n_paths)
    assert float(abm[:, -1].var(ddof=1)) == pytest.approx(abm_var, rel=0.05)

    # GBM: E[S_t] = s0*exp(mu*t), Var(S_t) = s0^2*exp(2*mu*t)*(exp(sigma^2*t)-1)
    mu, sigma, s0 = 0.05, 0.2, 100.0
    gbm = GeometricBrownianMotion(mu=mu, sigma=sigma, s0=s0).simulate(
        grid, n_paths=n_paths, rng=create_rng(202)
    )
    assert np.all(gbm > 0.0)
    theo_mean = s0 * math.exp(mu * t_end)
    theo_var = (s0**2) * math.exp(2.0 * mu * t_end) * math.expm1((sigma**2) * t_end)
    assert abs(float(gbm[:, -1].mean()) - theo_mean) <= 5.0 * math.sqrt(theo_var / n_paths)
    assert float(gbm[:, -1].var(ddof=1)) == pytest.approx(theo_var, rel=0.06)
    log_ret = np.log(gbm[:, -1] / s0)
    assert abs(float(log_ret.mean()) - (mu - 0.5 * sigma**2) * t_end) <= 5.0 * math.sqrt(
        (sigma**2) * t_end / n_paths
    )
    assert float(log_ret.var(ddof=1)) == pytest.approx((sigma**2) * t_end, rel=0.05)

    # OU: exact conditional mean & variance at t_end
    ou_proc = OrnsteinUhlenbeckProcess(theta=1.2, mu=2.0, sigma=0.5, x0=5.0)
    ou = ou_proc.simulate(grid, n_paths=n_paths, rng=create_rng(203))
    c_mean = ou_proc.conditional_mean(5.0, t_end)
    c_var = ou_proc.conditional_variance(t_end)
    assert abs(float(ou[:, -1].mean()) - c_mean) <= 5.0 * math.sqrt(c_var / n_paths)
    assert float(ou[:, -1].var(ddof=1)) == pytest.approx(c_var, rel=0.05)


def test_process_validation_and_small_ou_step_stability() -> None:
    grid = TimeGrid.from_steps(0.0, 1e-8, 2)
    ou = OrnsteinUhlenbeckProcess(theta=1e-6, mu=0.0, sigma=1.0, x0=1.0)
    assert math.isfinite(ou.conditional_variance(1e-8))
    assert ou.conditional_variance(1e-8) == pytest.approx(1e-8, rel=1e-6)

    with pytest.raises(ValueError):
        GeometricBrownianMotion(0.05, 0.2, 0.0)
    with pytest.raises(ValueError):
        OrnsteinUhlenbeckProcess(0.0, 0.0, 1.0, 0.0)
    with pytest.raises(TypeError, match="Generator"):
        BrownianMotion().simulate(grid, n_paths=2, rng=None)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="strict positive integer"):
        BrownianMotion().simulate(grid, n_paths=True, rng=create_rng(1))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="non-finite"):
        GeometricBrownianMotion(1000.0, 0.1, 1.0).simulate(
            TimeGrid.from_steps(0.0, 1.0, 2), n_paths=1, rng=create_rng(1)
        )
