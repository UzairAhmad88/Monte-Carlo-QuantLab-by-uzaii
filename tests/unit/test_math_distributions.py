"""Independent SciPy reference tests for Step 3.3 probability distributions."""

from __future__ import annotations

import math

import numpy as np
import pytest
from scipy import stats as scipy_stats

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


def test_normal_matches_scipy_and_identities() -> None:
    d = Normal(mu=2.5, sigma=1.5)
    ref = scipy_stats.norm(loc=2.5, scale=1.5)
    xs = np.array([-3.0, 0.0, 2.5, 5.0, 10.0])
    qs = np.array([0.01, 0.25, 0.5, 0.75, 0.99])

    assert d.support == (-math.inf, math.inf)
    np.testing.assert_allclose(d.pdf(xs), ref.pdf(xs), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(d.cdf(xs), ref.cdf(xs), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(d.ppf(qs), ref.ppf(qs), rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(d.cdf(d.ppf(qs)), qs, rtol=1e-12, atol=1e-12)
    assert d.pdf(2.5 - 1.7) == pytest.approx(d.pdf(2.5 + 1.7), rel=1e-12)
    assert d.mean == pytest.approx(float(ref.mean()), rel=1e-12)
    assert d.variance == pytest.approx(float(ref.var()), rel=1e-12)
    assert d.standard_deviation == pytest.approx(1.5, rel=1e-12)
    assert d.skewness == 0.0
    assert d.excess_kurtosis == 0.0
    assert isinstance(d.pdf(2.5), float)
    assert d.ppf(0.0) == -math.inf
    assert d.ppf(1.0) == math.inf


def test_lognormal_matches_scipy_and_log_space_moments() -> None:
    d = Lognormal(mu=0.3, sigma=0.7)
    ref = scipy_stats.lognorm(s=0.7, scale=math.exp(0.3))
    xs = np.array([-1.0, 0.0, 0.5, 1.0, 3.0, 10.0])
    qs = np.array([0.01, 0.25, 0.5, 0.75, 0.99])

    assert d.support == (0.0, math.inf)
    assert d.pdf(-1.0) == 0.0
    assert d.cdf(0.0) == 0.0
    np.testing.assert_allclose(d.pdf(xs), ref.pdf(xs), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(d.cdf(xs), ref.cdf(xs), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(d.ppf(qs), ref.ppf(qs), rtol=1e-12, atol=1e-12)
    assert d.mean == pytest.approx(float(ref.mean()), rel=1e-12)
    assert d.variance == pytest.approx(float(ref.var()), rel=1e-12)
    assert d.skewness == pytest.approx(float(ref.stats(moments="s")), rel=1e-12)
    assert d.excess_kurtosis == pytest.approx(float(ref.stats(moments="k")), rel=1e-12)


def test_student_t_moment_thresholds_and_scipy() -> None:
    for df, expect in (
        (1.0, (None, None, None, None)),
        (1.5, (0.0, None, None, None)),
        (2.5, (0.0, 2.5 / 0.5, None, None)),
        (3.5, (0.0, 3.5 / 1.5, 0.0, None)),
        (6.0, (0.0, 6.0 / 4.0, 0.0, 6.0 / 2.0)),
    ):
        d = StudentT(df=df)
        assert (d.mean, d.variance, d.skewness, d.excess_kurtosis) == expect

    d = StudentT(df=5.0)
    ref = scipy_stats.t(df=5.0)
    xs = np.array([-4.0, -1.0, 0.0, 1.0, 4.0])
    qs = np.array([0.01, 0.1, 0.5, 0.9, 0.99])
    np.testing.assert_allclose(d.pdf(xs), ref.pdf(xs), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(d.cdf(xs), ref.cdf(xs), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(d.ppf(qs), ref.ppf(qs), rtol=1e-12, atol=1e-12)


def test_uniform_and_exponential_match_scipy_and_memoryless() -> None:
    u = Uniform(low=-2.0, high=6.0)
    uref = scipy_stats.uniform(loc=-2.0, scale=8.0)
    xs = np.array([-3.0, -2.0, 2.0, 6.0, 7.0])
    np.testing.assert_allclose(u.pdf(xs), uref.pdf(xs), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(u.cdf(xs), uref.cdf(xs), rtol=1e-12, atol=1e-15)
    assert u.ppf(0.0) == pytest.approx(-2.0)
    assert u.ppf(1.0) == pytest.approx(6.0)
    assert u.mean == pytest.approx(float(uref.mean()), rel=1e-12)
    assert u.variance == pytest.approx(float(uref.var()), rel=1e-12)
    assert u.excess_kurtosis == pytest.approx(-1.2, rel=1e-12)

    e = Exponential(rate=2.0)
    eref = scipy_stats.expon(scale=0.5)
    exs = np.array([-1.0, 0.0, 0.5, 2.0, 5.0])
    np.testing.assert_allclose(e.pdf(exs), eref.pdf(exs), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(e.cdf(exs), eref.cdf(exs), rtol=1e-12, atol=1e-15)
    # Memoryless property: P(X > s + t) / P(X > s) == P(X > t)
    s, t = 0.7, 1.3
    assert ((1.0 - e.cdf(s + t)) / (1.0 - e.cdf(s))) == pytest.approx(1.0 - e.cdf(t), rel=1e-12)
    assert e.mean == pytest.approx(0.5, rel=1e-12)
    assert e.variance == pytest.approx(0.25, rel=1e-12)
    assert e.skewness == pytest.approx(2.0, rel=1e-12)
    assert e.excess_kurtosis == pytest.approx(6.0, rel=1e-12)


def test_discrete_distributions_match_scipy_and_normalization() -> None:
    b = Bernoulli(p=0.3)
    assert b.pmf(0) + b.pmf(1) == pytest.approx(1.0, rel=1e-12)
    assert b.pmf(0.5) == 0.0
    assert b.cdf(-0.1) == 0.0
    assert b.cdf(0.5) == pytest.approx(0.7, rel=1e-12)
    assert b.cdf(1.0) == 1.0
    assert b.mean == pytest.approx(0.3, rel=1e-12)
    assert b.variance == pytest.approx(0.21, rel=1e-12)
    assert Bernoulli(p=0.0).skewness is None
    assert Bernoulli(p=1.0).excess_kurtosis is None

    bn = Binomial(n=10, p=0.4)
    bnref = scipy_stats.binom(n=10, p=0.4)
    ks = np.arange(-1, 12)
    np.testing.assert_allclose(bn.pmf(ks), bnref.pmf(ks), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(bn.cdf(ks), bnref.cdf(ks), rtol=1e-12, atol=1e-15)
    assert bn.pmf(np.arange(0, 11)).sum() == pytest.approx(1.0, rel=1e-12)
    assert bn.mean == pytest.approx(float(bnref.mean()), rel=1e-12)
    assert bn.variance == pytest.approx(float(bnref.var()), rel=1e-12)
    assert bn.skewness == pytest.approx(float(bnref.stats(moments="s")), rel=1e-12)
    assert bn.excess_kurtosis == pytest.approx(float(bnref.stats(moments="k")), rel=1e-12)
    assert Binomial(n=0, p=0.5).skewness is None

    po = Poisson(rate=3.5)
    poref = scipy_stats.poisson(mu=3.5)
    pks = np.arange(-1, 20)
    np.testing.assert_allclose(po.pmf(pks), poref.pmf(pks), rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(po.cdf(pks), poref.cdf(pks), rtol=1e-12, atol=1e-15)
    assert po.ppf(0.5) == float(poref.ppf(0.5))
    assert po.mean == pytest.approx(3.5, rel=1e-12)
    assert po.variance == pytest.approx(3.5, rel=1e-12)
    assert po.skewness == pytest.approx(float(poref.stats(moments="s")), rel=1e-12)
    assert po.excess_kurtosis == pytest.approx(float(poref.stats(moments="k")), rel=1e-12)


def test_parameter_input_validation_and_no_sampling() -> None:
    with pytest.raises(ValueError):
        Normal(0.0, 0.0)
    with pytest.raises(ValueError):
        Lognormal(0.0, -1.0)
    with pytest.raises(ValueError):
        StudentT(0.0)
    with pytest.raises(ValueError):
        Uniform(5.0, 5.0)
    with pytest.raises(ValueError):
        Exponential(0.0)
    with pytest.raises(ValueError):
        Bernoulli(1.2)
    with pytest.raises(TypeError):
        Binomial(10.5, 0.5)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        Binomial(True, 0.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        Poisson(0.0)

    n = Normal()
    with pytest.raises(ValueError, match="within \\[0, 1\\]"):
        n.ppf(-0.1)
    with pytest.raises(ValueError, match="NaN"):
        n.cdf(float("nan"))
    assert not hasattr(n, "rvs")
    with pytest.raises(TypeError, match="explicit numpy.random.Generator"):
        n.sample(rng="not-a-generator")  # type: ignore[arg-type]
