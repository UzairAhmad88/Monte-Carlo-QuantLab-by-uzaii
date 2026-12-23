"""Immutable continuous and discrete probability distributions (Phase 3, Step 3.3).

Design notes:
- Pure mathematical objects (no pandas, API, DB, or provider dependencies; ADR-002 / ADR-014).
- Strictly separates continuous distributions (``pdf``) from discrete distributions (``pmf``).
- **No random sampling** is included here; RNG ownership and sampling belong to Step 3.4.
- Mathematically undefined moments return ``None`` rather than ``NaN`` or ``inf``.
- Kurtosis is always **Fisher excess kurtosis** (normal distribution = ``0.0``).
- All calculations use IEEE-754 ``float64`` with explicit domain and parameter validation.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.random import Generator
from scipy import special
from scipy import stats as scipy_stats

from quantlab.engine.math.validation import validate_positive_scalar
from quantlab.engine.random.generators import validate_rng, validate_sample_size

ArrayOrFloat = float | np.ndarray
ArrayOrInt = int | np.ndarray


def _validate_finite_real(value: Any, *, name: str) -> float:
    if isinstance(value, (bool, complex, str, bytes)) or value is None:
        raise TypeError(f"{name} must be a real numeric scalar, got {type(value).__name__}.")
    if isinstance(value, np.generic) and (
        np.issubdtype(value.dtype, np.bool_) or np.issubdtype(value.dtype, np.complexfloating)
    ):
        raise TypeError(f"{name} must be a real numeric scalar, got {value.dtype!r}.")
    try:
        coerced = float(value)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"{name} must be a real numeric scalar: {exc}") from exc
    if not math.isfinite(coerced):
        raise ValueError(f"{name} must be finite, got {value!r}.")
    return coerced


def _validate_probability_scalar(p: Any, *, name: str = "p") -> float:
    pf = _validate_finite_real(p, name=name)
    if pf < 0.0 or pf > 1.0:
        raise ValueError(f"{name} must be within [0, 1], got {p!r}.")
    return pf


def _validate_non_negative_int(n: Any, *, name: str = "n") -> int:
    if isinstance(n, bool) or not isinstance(n, (int, np.integer)):
        raise TypeError(f"{name} must be a strict integer, got {type(n).__name__}.")
    ni = int(n)
    if ni < 0:
        raise ValueError(f"{name} must be non-negative (>= 0), got {ni}.")
    return ni


def _coerce_input(x: Any, *, name: str = "x") -> tuple[np.ndarray, bool]:
    """Convert scalar or array-like real numeric input to ``float64`` ndarray."""
    is_scalar = np.ndim(x) == 0
    if is_scalar:
        if isinstance(x, (bool, complex, str, bytes)) or x is None:
            raise TypeError(f"{name} must be real numeric, got {type(x).__name__}.")
        if isinstance(x, np.generic) and (
            np.issubdtype(x.dtype, np.bool_) or np.issubdtype(x.dtype, np.complexfloating)
        ):
            raise TypeError(f"{name} must be real numeric, got {x.dtype!r}.")
        val = float(x)
        if math.isnan(val):
            raise ValueError(f"{name} must not contain NaN.")
        return np.array(val, dtype=np.float64), True

    if isinstance(x, (str, bytes)):
        raise TypeError(f"{name} must be numeric, not {type(x).__name__}.")
    raw = np.asarray(x)
    if np.issubdtype(raw.dtype, np.bool_) or np.issubdtype(raw.dtype, np.complexfloating):
        raise ValueError(f"{name} must have a real numeric dtype, got {raw.dtype!r}.")
    if raw.dtype.kind not in ("i", "u", "f"):
        raise ValueError(f"{name} must have a real numeric dtype, got {raw.dtype!r}.")
    arr = np.asarray(raw, dtype=np.float64)
    if np.isnan(arr).any():
        raise ValueError(f"{name} must not contain NaN.")
    return arr, False


def _coerce_prob_input(q: Any) -> tuple[np.ndarray, bool]:
    arr, is_scalar = _coerce_input(q, name="q")
    if np.any(np.isinf(arr)) or np.any((arr < 0.0) | (arr > 1.0)):
        raise ValueError("q must be finite and within [0, 1].")
    return arr, is_scalar


def _format_output(arr: np.ndarray, is_scalar: bool) -> ArrayOrFloat:
    return float(arr) if is_scalar else np.asarray(arr, dtype=np.float64)


class ContinuousDistribution(ABC):
    """Base interface for immutable continuous univariate distributions."""

    @property
    @abstractmethod
    def support(self) -> tuple[float, float]:
        """Support interval ``(lower, upper)``."""

    @abstractmethod
    def pdf(self, x: Any) -> ArrayOrFloat:
        """Probability density function evaluated at ``x``."""

    @abstractmethod
    def cdf(self, x: Any) -> ArrayOrFloat:
        """Cumulative distribution function ``P(X <= x)``."""

    @abstractmethod
    def ppf(self, q: Any) -> ArrayOrFloat:
        """Percent-point (quantile / inverse CDF) function for ``q in [0, 1]``."""

    @abstractmethod
    def sample(
        self,
        *,
        rng: Generator,
        size: int | tuple[int, ...] | None = None,
    ) -> ArrayOrFloat:
        """Draw reproducible samples using an explicit ``numpy.random.Generator``."""

    @property
    @abstractmethod
    def mean(self) -> float | None:
        """Expected value ``E[X]``, or ``None`` if mathematically undefined."""

    @property
    @abstractmethod
    def variance(self) -> float | None:
        """Variance ``Var[X]``, or ``None`` if mathematically undefined."""

    @property
    def standard_deviation(self) -> float | None:
        """Standard deviation ``sqrt(Var[X])``, or ``None`` if undefined."""
        v = self.variance
        return None if v is None else math.sqrt(v)

    @property
    @abstractmethod
    def skewness(self) -> float | None:
        """Skewness, or ``None`` if mathematically undefined."""

    @property
    @abstractmethod
    def excess_kurtosis(self) -> float | None:
        """Fisher excess kurtosis (normal = ``0.0``), or ``None`` if undefined."""


class DiscreteDistribution(ABC):
    """Base interface for immutable discrete univariate distributions."""

    @property
    @abstractmethod
    def support(self) -> tuple[int, float]:
        """Support bounds ``(lower_int, upper)`` (``upper`` may be ``+inf``)."""

    @abstractmethod
    def pmf(self, k: Any) -> ArrayOrFloat:
        """Probability mass function ``P(X = k)``."""

    @abstractmethod
    def cdf(self, x: Any) -> ArrayOrFloat:
        """Cumulative distribution function ``P(X <= x)``."""

    @abstractmethod
    def ppf(self, q: Any) -> ArrayOrFloat:
        """Discrete quantile ``inf{k in support : CDF(k) >= q}`` for ``q in [0, 1]``."""

    @abstractmethod
    def sample(
        self,
        *,
        rng: Generator,
        size: int | tuple[int, ...] | None = None,
    ) -> ArrayOrInt:
        """Draw reproducible discrete samples using an explicit ``numpy.random.Generator``."""

    @property
    @abstractmethod
    def mean(self) -> float | None:
        """Expected value ``E[X]``, or ``None`` if undefined."""

    @property
    @abstractmethod
    def variance(self) -> float | None:
        """Variance ``Var[X]``, or ``None`` if undefined."""

    @property
    def standard_deviation(self) -> float | None:
        """Standard deviation ``sqrt(Var[X])``, or ``None`` if undefined."""
        v = self.variance
        return None if v is None else math.sqrt(v)

    @property
    @abstractmethod
    def skewness(self) -> float | None:
        """Skewness, or ``None`` if undefined."""

    @property
    @abstractmethod
    def excess_kurtosis(self) -> float | None:
        """Fisher excess kurtosis (normal = ``0.0``), or ``None`` if undefined."""


@dataclass(frozen=True, slots=True)
class Normal(ContinuousDistribution):
    """Gaussian distribution with location ``mu`` and scale ``sigma > 0``."""

    mu: float = 0.0
    sigma: float = 1.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "mu", _validate_finite_real(self.mu, name="mu"))
        object.__setattr__(self, "sigma", validate_positive_scalar(self.sigma, name="sigma"))

    @property
    def support(self) -> tuple[float, float]:
        return (-math.inf, math.inf)

    def pdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        z = (arr - self.mu) / self.sigma
        with np.errstate(over="ignore", under="ignore"):
            out = np.exp(-0.5 * z * z) / (self.sigma * math.sqrt(2.0 * math.pi))
        return _format_output(out, is_scalar)

    def cdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        z = (arr - self.mu) / self.sigma
        out = 0.5 * special.erfc(-z / math.sqrt(2.0))
        return _format_output(out, is_scalar)

    def ppf(self, q: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_prob_input(q)
        out = self.mu + self.sigma * special.ndtri(arr)
        return _format_output(out, is_scalar)

    def sample(
        self, *, rng: Generator, size: int | tuple[int, ...] | None = None
    ) -> ArrayOrFloat:
        gen = validate_rng(rng)
        sz = validate_sample_size(size)
        out = gen.normal(loc=self.mu, scale=self.sigma, size=sz)
        return float(out) if sz is None else np.asarray(out, dtype=np.float64)

    @property
    def mean(self) -> float:
        return self.mu

    @property
    def variance(self) -> float:
        return self.sigma * self.sigma

    @property
    def skewness(self) -> float:
        return 0.0

    @property
    def excess_kurtosis(self) -> float:
        return 0.0


@dataclass(frozen=True, slots=True)
class Lognormal(ContinuousDistribution):
    """Lognormal distribution parameterized in **log-space** (``ln(X) ~ N(mu, sigma^2)``).

    ``mu`` and ``sigma`` are the location and scale of the underlying normal variable
    ``ln(X)``, NOT the arithmetic mean and standard deviation of ``X``.
    """

    mu: float = 0.0
    sigma: float = 1.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "mu", _validate_finite_real(self.mu, name="mu"))
        object.__setattr__(self, "sigma", validate_positive_scalar(self.sigma, name="sigma"))

    @property
    def support(self) -> tuple[float, float]:
        return (0.0, math.inf)

    def pdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        out = np.zeros_like(arr, dtype=np.float64)
        pos = (arr > 0.0) & np.isfinite(arr)
        if np.any(pos):
            xp = arr[pos]
            z = (np.log(xp) - self.mu) / self.sigma
            with np.errstate(over="ignore", under="ignore"):
                out[pos] = np.exp(-0.5 * z * z) / (xp * self.sigma * math.sqrt(2.0 * math.pi))
        return _format_output(out, is_scalar)

    def cdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        out = np.zeros_like(arr, dtype=np.float64)
        pos = arr > 0.0
        inf_pos = np.isposinf(arr)
        fin_pos = pos & ~inf_pos
        if np.any(fin_pos):
            z = (np.log(arr[fin_pos]) - self.mu) / self.sigma
            out[fin_pos] = 0.5 * special.erfc(-z / math.sqrt(2.0))
        if np.any(inf_pos):
            out[inf_pos] = 1.0
        return _format_output(out, is_scalar)

    def ppf(self, q: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_prob_input(q)
        with np.errstate(over="ignore", under="ignore"):
            out = np.exp(self.mu + self.sigma * special.ndtri(arr))
        return _format_output(out, is_scalar)

    def sample(
        self, *, rng: Generator, size: int | tuple[int, ...] | None = None
    ) -> ArrayOrFloat:
        gen = validate_rng(rng)
        sz = validate_sample_size(size)
        out = gen.lognormal(mean=self.mu, sigma=self.sigma, size=sz)
        return float(out) if sz is None else np.asarray(out, dtype=np.float64)

    @property
    def mean(self) -> float:
        return math.exp(self.mu + 0.5 * self.sigma * self.sigma)

    @property
    def variance(self) -> float:
        s2 = self.sigma * self.sigma
        return math.expm1(s2) * math.exp(2.0 * self.mu + s2)

    @property
    def skewness(self) -> float:
        s2 = self.sigma * self.sigma
        return (math.exp(s2) + 2.0) * math.sqrt(math.expm1(s2))

    @property
    def excess_kurtosis(self) -> float:
        s2 = self.sigma * self.sigma
        return math.exp(4.0 * s2) + 2.0 * math.exp(3.0 * s2) + 3.0 * math.exp(2.0 * s2) - 6.0


@dataclass(frozen=True, slots=True)
class StudentT(ContinuousDistribution):
    """Standard Student's t-distribution with degrees of freedom ``df > 0``.

    Moment existence thresholds:
    - Mean: ``df > 1``
    - Variance / standard deviation: ``df > 2``
    - Skewness: ``df > 3`` (equals ``0.0`` by symmetry)
    - Excess kurtosis: ``df > 4`` (equals ``6 / (df - 4)``)
    """

    df: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "df", validate_positive_scalar(self.df, name="df"))

    @property
    def support(self) -> tuple[float, float]:
        return (-math.inf, math.inf)

    def pdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        out = scipy_stats.t.pdf(arr, df=self.df)
        return _format_output(np.asarray(out, dtype=np.float64), is_scalar)

    def cdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        out = special.stdtr(self.df, arr)
        return _format_output(np.asarray(out, dtype=np.float64), is_scalar)

    def ppf(self, q: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_prob_input(q)
        out = special.stdtrit(self.df, arr)
        return _format_output(np.asarray(out, dtype=np.float64), is_scalar)

    def sample(
        self, *, rng: Generator, size: int | tuple[int, ...] | None = None
    ) -> ArrayOrFloat:
        gen = validate_rng(rng)
        sz = validate_sample_size(size)
        out = gen.standard_t(df=self.df, size=sz)
        return float(out) if sz is None else np.asarray(out, dtype=np.float64)

    @property
    def mean(self) -> float | None:
        return 0.0 if self.df > 1.0 else None

    @property
    def variance(self) -> float | None:
        return self.df / (self.df - 2.0) if self.df > 2.0 else None

    @property
    def skewness(self) -> float | None:
        return 0.0 if self.df > 3.0 else None

    @property
    def excess_kurtosis(self) -> float | None:
        return 6.0 / (self.df - 4.0) if self.df > 4.0 else None


@dataclass(frozen=True, slots=True)
class Uniform(ContinuousDistribution):
    """Continuous uniform distribution on closed interval ``[low, high]`` with ``high > low``."""

    low: float = 0.0
    high: float = 1.0

    def __post_init__(self) -> None:
        lo = _validate_finite_real(self.low, name="low")
        hi = _validate_finite_real(self.high, name="high")
        if hi <= lo:
            raise ValueError(f"high ({hi!r}) must be strictly greater than low ({lo!r}).")
        object.__setattr__(self, "low", lo)
        object.__setattr__(self, "high", hi)

    @property
    def support(self) -> tuple[float, float]:
        return (self.low, self.high)

    def pdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        width = self.high - self.low
        out = np.where((arr >= self.low) & (arr <= self.high), 1.0 / width, 0.0)
        return _format_output(out, is_scalar)

    def cdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        width = self.high - self.low
        out = np.clip((arr - self.low) / width, 0.0, 1.0)
        return _format_output(out, is_scalar)

    def ppf(self, q: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_prob_input(q)
        out = self.low + arr * (self.high - self.low)
        return _format_output(out, is_scalar)

    def sample(
        self, *, rng: Generator, size: int | tuple[int, ...] | None = None
    ) -> ArrayOrFloat:
        gen = validate_rng(rng)
        sz = validate_sample_size(size)
        out = gen.uniform(low=self.low, high=self.high, size=sz)
        return float(out) if sz is None else np.asarray(out, dtype=np.float64)

    @property
    def mean(self) -> float:
        return 0.5 * (self.low + self.high)

    @property
    def variance(self) -> float:
        width = self.high - self.low
        return (width * width) / 12.0

    @property
    def skewness(self) -> float:
        return 0.0

    @property
    def excess_kurtosis(self) -> float:
        return -1.2


@dataclass(frozen=True, slots=True)
class Exponential(ContinuousDistribution):
    """Exponential distribution using **rate** parameterization ``rate > 0`` (scale = ``1 / rate``)."""

    rate: float = 1.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "rate", validate_positive_scalar(self.rate, name="rate"))

    @property
    def support(self) -> tuple[float, float]:
        return (0.0, math.inf)

    def pdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        out = np.zeros_like(arr, dtype=np.float64)
        mask = (arr >= 0.0) & np.isfinite(arr)
        if np.any(mask):
            with np.errstate(over="ignore", under="ignore"):
                out[mask] = self.rate * np.exp(-self.rate * arr[mask])
        return _format_output(out, is_scalar)

    def cdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        out = np.zeros_like(arr, dtype=np.float64)
        pos = arr >= 0.0
        inf_pos = np.isposinf(arr)
        fin_pos = pos & ~inf_pos
        if np.any(fin_pos):
            out[fin_pos] = -np.expm1(-self.rate * arr[fin_pos])
        if np.any(inf_pos):
            out[inf_pos] = 1.0
        return _format_output(out, is_scalar)

    def ppf(self, q: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_prob_input(q)
        with np.errstate(divide="ignore"):
            out = np.where(arr == 1.0, math.inf, -np.log1p(-arr) / self.rate)
        return _format_output(out, is_scalar)

    def sample(
        self, *, rng: Generator, size: int | tuple[int, ...] | None = None
    ) -> ArrayOrFloat:
        gen = validate_rng(rng)
        sz = validate_sample_size(size)
        out = gen.exponential(scale=1.0 / self.rate, size=sz)
        return float(out) if sz is None else np.asarray(out, dtype=np.float64)

    @property
    def mean(self) -> float:
        return 1.0 / self.rate

    @property
    def variance(self) -> float:
        return 1.0 / (self.rate * self.rate)

    @property
    def skewness(self) -> float:
        return 2.0

    @property
    def excess_kurtosis(self) -> float:
        return 6.0


@dataclass(frozen=True, slots=True)
class Bernoulli(DiscreteDistribution):
    """Bernoulli distribution with success probability ``p in [0, 1]``."""

    p: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "p", _validate_probability_scalar(self.p, name="p"))

    @property
    def support(self) -> tuple[int, float]:
        return (0, 1.0)

    def pmf(self, k: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(k, name="k")
        out = np.where(arr == 1.0, self.p, np.where(arr == 0.0, 1.0 - self.p, 0.0))
        return _format_output(out, is_scalar)

    def cdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        out = np.where(arr < 0.0, 0.0, np.where(arr < 1.0, 1.0 - self.p, 1.0))
        return _format_output(out, is_scalar)

    def ppf(self, q: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_prob_input(q)
        if self.p == 0.0:
            out = np.zeros_like(arr, dtype=np.float64)
        elif self.p == 1.0:
            out = np.where(arr == 0.0, 0.0, 1.0)
        else:
            out = np.where(arr <= 1.0 - self.p, 0.0, 1.0)
        return _format_output(out, is_scalar)

    def sample(
        self, *, rng: Generator, size: int | tuple[int, ...] | None = None
    ) -> ArrayOrInt:
        gen = validate_rng(rng)
        sz = validate_sample_size(size)
        out = gen.binomial(n=1, p=self.p, size=sz)
        return int(out) if sz is None else np.asarray(out, dtype=np.int64)

    @property
    def mean(self) -> float:
        return self.p

    @property
    def variance(self) -> float:
        return self.p * (1.0 - self.p)

    @property
    def skewness(self) -> float | None:
        if self.p in (0.0, 1.0):
            return None
        return (1.0 - 2.0 * self.p) / math.sqrt(self.p * (1.0 - self.p))

    @property
    def excess_kurtosis(self) -> float | None:
        if self.p in (0.0, 1.0):
            return None
        pq = self.p * (1.0 - self.p)
        return (1.0 - 6.0 * pq) / pq


@dataclass(frozen=True, slots=True)
class Binomial(DiscreteDistribution):
    """Binomial distribution with strict integer trials ``n >= 0`` and ``p in [0, 1]``."""

    n: int
    p: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "n", _validate_non_negative_int(self.n, name="n"))
        object.__setattr__(self, "p", _validate_probability_scalar(self.p, name="p"))

    @property
    def support(self) -> tuple[int, float]:
        return (0, float(self.n))

    def pmf(self, k: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(k, name="k")
        out = scipy_stats.binom.pmf(arr, n=self.n, p=self.p)
        return _format_output(np.asarray(out, dtype=np.float64), is_scalar)

    def cdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        out = scipy_stats.binom.cdf(arr, n=self.n, p=self.p)
        return _format_output(np.asarray(out, dtype=np.float64), is_scalar)

    def ppf(self, q: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_prob_input(q)
        out = scipy_stats.binom.ppf(arr, n=self.n, p=self.p)
        return _format_output(np.asarray(out, dtype=np.float64), is_scalar)

    def sample(
        self, *, rng: Generator, size: int | tuple[int, ...] | None = None
    ) -> ArrayOrInt:
        gen = validate_rng(rng)
        sz = validate_sample_size(size)
        out = gen.binomial(n=self.n, p=self.p, size=sz)
        return int(out) if sz is None else np.asarray(out, dtype=np.int64)

    @property
    def mean(self) -> float:
        return self.n * self.p

    @property
    def variance(self) -> float:
        return self.n * self.p * (1.0 - self.p)

    @property
    def skewness(self) -> float | None:
        v = self.variance
        if v == 0.0:
            return None
        return (1.0 - 2.0 * self.p) / math.sqrt(v)

    @property
    def excess_kurtosis(self) -> float | None:
        v = self.variance
        if v == 0.0:
            return None
        return (1.0 - 6.0 * self.p * (1.0 - self.p)) / v


@dataclass(frozen=True, slots=True)
class Poisson(DiscreteDistribution):
    """Poisson distribution with strictly positive rate ``rate > 0``.

    ``rate == 0`` is rejected (degenerate point mass at 0 is outside standard Poisson).
    """

    rate: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "rate", validate_positive_scalar(self.rate, name="rate"))

    @property
    def support(self) -> tuple[int, float]:
        return (0, math.inf)

    def pmf(self, k: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(k, name="k")
        out = scipy_stats.poisson.pmf(arr, mu=self.rate)
        return _format_output(np.asarray(out, dtype=np.float64), is_scalar)

    def cdf(self, x: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_input(x)
        out = scipy_stats.poisson.cdf(arr, mu=self.rate)
        return _format_output(np.asarray(out, dtype=np.float64), is_scalar)

    def ppf(self, q: Any) -> ArrayOrFloat:
        arr, is_scalar = _coerce_prob_input(q)
        out = scipy_stats.poisson.ppf(arr, mu=self.rate)
        return _format_output(np.asarray(out, dtype=np.float64), is_scalar)

    def sample(
        self, *, rng: Generator, size: int | tuple[int, ...] | None = None
    ) -> ArrayOrInt:
        gen = validate_rng(rng)
        sz = validate_sample_size(size)
        out = gen.poisson(lam=self.rate, size=sz)
        return int(out) if sz is None else np.asarray(out, dtype=np.int64)

    @property
    def mean(self) -> float:
        return self.rate

    @property
    def variance(self) -> float:
        return self.rate

    @property
    def skewness(self) -> float:
        return 1.0 / math.sqrt(self.rate)

    @property
    def excess_kurtosis(self) -> float:
        return 1.0 / self.rate
