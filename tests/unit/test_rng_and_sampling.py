"""Tests for reproducible PCG64 RNG streams and distribution sampling (Step 3.4)."""

from __future__ import annotations

import numpy as np
import pytest
from numpy.random import SeedSequence

from quantlab.engine.math import (
    Bernoulli,
    Binomial,
    Exponential,
    Lognormal,
    Normal,
    Poisson,
    StudentT,
    Uniform,
)
from quantlab.engine.random.generators import (
    create_rng,
    derive_named_rng,
    spawn_rngs,
    validate_sample_size,
)


def test_seed_reproducibility_and_distinct_seeds() -> None:
    a = Normal(2.0, 1.5).sample(rng=create_rng(42), size=100)
    b = Normal(2.0, 1.5).sample(rng=create_rng(42), size=100)
    c = Normal(2.0, 1.5).sample(rng=create_rng(43), size=100)
    np.testing.assert_array_equal(a, b)
    assert not np.array_equal(a, c)

    seq_a = create_rng(SeedSequence(99)).standard_normal(10)
    seq_b = create_rng(SeedSequence(99)).standard_normal(10)
    np.testing.assert_array_equal(seq_a, seq_b)


def test_spawn_and_named_streams_are_deterministic_and_isolated() -> None:
    s1a, s2a = spawn_rngs(12345, 2)
    s1b, s2b = spawn_rngs(12345, 2)
    # Consuming s1a must not affect s2a.
    _ = s1a.standard_normal(500)
    draw_s2a = s2a.standard_normal(20)
    draw_s2b = s2b.standard_normal(20)
    np.testing.assert_array_equal(draw_s2a, draw_s2b)
    assert not np.array_equal(s1b.standard_normal(20), draw_s2b)

    # Named stream derivation is order-independent (adding another stream does not alter identities).
    n_eq_1 = derive_named_rng(7, "equity_leg").standard_normal(15)
    _ = derive_named_rng(7, "unrelated_fx_leg").standard_normal(100)
    n_eq_2 = derive_named_rng(7, "equity_leg").standard_normal(15)
    np.testing.assert_array_equal(n_eq_1, n_eq_2)


def test_sample_shapes_dtypes_and_validation() -> None:
    rng = create_rng(1)
    assert isinstance(Normal().sample(rng=rng), float)
    assert isinstance(Bernoulli(0.5).sample(rng=rng), int)
    arr_2d = Uniform(-1.0, 1.0).sample(rng=rng, size=(3, 4))
    assert arr_2d.shape == (3, 4) and arr_2d.dtype == np.float64
    empty = Poisson(2.0).sample(rng=rng, size=0)
    assert empty.shape == (0,) and empty.dtype == np.int64

    with pytest.raises(TypeError, match="bool"):
        validate_sample_size(True)
    with pytest.raises(TypeError, match="strict ints"):
        validate_sample_size((2, 3.5))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="non-negative"):
        validate_sample_size(-5)
    with pytest.raises(ValueError, match="non-empty"):
        derive_named_rng(1, "   ")
    with pytest.raises(TypeError, match="Generator"):
        Normal().sample(rng=None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="strictly positive"):
        spawn_rngs(1, 0)


def test_statistical_moments_for_all_eight_distributions() -> None:
    n = 120_000
    cases = [
        (Normal(2.0, 1.5), 100),
        (Lognormal(0.1, 0.4), 101),
        (StudentT(8.0), 102),
        (Uniform(-2.0, 6.0), 103),
        (Exponential(2.0), 104),
        (Bernoulli(0.35), 105),
        (Binomial(10, 0.4), 106),
        (Poisson(3.2), 107),
    ]
    for dist, seed in cases:
        samples = dist.sample(rng=create_rng(seed), size=n)
        theo_mean = dist.mean
        theo_var = dist.variance
        assert theo_mean is not None and theo_var is not None
        se_mean = np.sqrt(theo_var / n)
        # 5 standard errors keeps false-failure probability < 1e-6 while catching bugs.
        assert abs(float(samples.mean()) - theo_mean) <= 5.0 * se_mean
        assert float(samples.var(ddof=1)) == pytest.approx(theo_var, rel=0.05)

    # Discrete boundary cases
    assert np.all(Bernoulli(0.0).sample(rng=create_rng(1), size=50) == 0)
    assert np.all(Bernoulli(1.0).sample(rng=create_rng(1), size=50) == 1)
    assert np.all(Binomial(0, 0.5).sample(rng=create_rng(1), size=50) == 0)
    assert np.all(Binomial(5, 1.0).sample(rng=create_rng(1), size=50) == 5)
