"""Exact terminal-GBM Monte Carlo pricing for European vanilla options under ``Q`` (Phase 5).

Supports:
- Chunked reproducible execution using Phase 3/4 ``spawn_rngs(root_seed, n_chunks)``.
- Antithetic variates ``(Z, -Z)`` with **exact independent pair-average standard error**.
- Convergence analysis across increasing path counts.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import numpy as np

from quantlab.engine.derivatives.black_scholes import black_scholes_price
from quantlab.engine.derivatives.contracts import EuropeanOptionContract
from quantlab.engine.derivatives.risk_neutral import RiskNeutralMCConfig
from quantlab.engine.math.distributions import Normal
from quantlab.engine.math.statistics import mean, standard_deviation, standard_error
from quantlab.engine.random.generators import spawn_rngs

_STD_NORMAL = Normal(0.0, 1.0)


@dataclass(frozen=True, slots=True)
class EuropeanMCResult:
    """Structured result for a risk-neutral European option Monte Carlo valuation."""

    price: float
    standard_deviation: float
    standard_error: float
    confidence_level: float
    ci_low: float
    ci_high: float
    n_paths: int
    effective_sample_count: int
    root_seed: int
    bit_generator: str
    variance_reduction: str
    measure: str
    risk_neutral_drift: float
    n_chunks_executed: int
    elapsed_seconds: float
    analytical_benchmark: float | None = None


@dataclass(frozen=True, slots=True)
class ConvergencePoint:
    """Single convergence-study entry at path count ``n_paths``."""

    n_paths: int
    mc_price: float
    standard_error: float
    analytical_price: float
    abs_error: float


def _payoff(terminal_prices: np.ndarray, contract: EuropeanOptionContract) -> np.ndarray:
    if contract.option_type == "call":
        return np.maximum(terminal_prices - contract.strike, 0.0)
    return np.maximum(contract.strike - terminal_prices, 0.0)


def price_european_mc(
    config: RiskNeutralMCConfig,
    *,
    include_benchmark: bool = True,
) -> EuropeanMCResult:
    """Price a European vanilla option via exact terminal GBM under measure ``Q``."""
    if not isinstance(config, RiskNeutralMCConfig):
        raise TypeError("config must be a RiskNeutralMCConfig instance.")

    c = config.contract
    t = c.maturity
    mu_q = c.risk_neutral_drift
    disc = math.exp(-c.risk_free_rate * t)
    t0 = time.perf_counter()

    # Exact deterministic cases (T == 0 or sigma == 0)
    if t == 0.0 or c.volatility == 0.0:
        exact = black_scholes_price(c)
        elapsed = time.perf_counter() - t0
        return EuropeanMCResult(
            price=exact,
            standard_deviation=0.0,
            standard_error=0.0,
            confidence_level=config.confidence_level,
            ci_low=exact,
            ci_high=exact,
            n_paths=config.n_paths,
            effective_sample_count=config.n_paths // 2 if config.antithetic else config.n_paths,
            root_seed=config.root_seed,
            bit_generator="PCG64",
            variance_reduction="antithetic" if config.antithetic else "none",
            measure="Q",
            risk_neutral_drift=mu_q,
            n_chunks_executed=1,
            elapsed_seconds=elapsed,
            analytical_benchmark=exact if include_benchmark else None,
        )

    log_drift = (mu_q - 0.5 * c.volatility**2) * t
    vol_sqrt_t = c.volatility * math.sqrt(t)
    chunk_size = config.chunk_size or config.n_paths
    n_chunks = config.n_chunks
    child_rngs = spawn_rngs(config.root_seed, n_chunks)

    if config.antithetic:
        # Store independent pair averages (N/2 samples) for unbiased SE computation.
        eff_n = config.n_paths // 2
        samples = np.empty(eff_n, dtype=np.float64)
        offset = 0
        paths_done = 0
        for rng_i in child_rngs:
            take = min(chunk_size, config.n_paths - paths_done)
            half = take // 2
            z = rng_i.standard_normal(half)
            s_pos = c.spot * np.exp(log_drift + vol_sqrt_t * z)
            s_neg = c.spot * np.exp(log_drift - vol_sqrt_t * z)
            pay_avg = 0.5 * (_payoff(s_pos, c) + _payoff(s_neg, c))
            samples[offset : offset + half] = disc * pay_avg
            offset += half
            paths_done += take
        vr_name = "antithetic"
    else:
        eff_n = config.n_paths
        samples = np.empty(eff_n, dtype=np.float64)
        offset = 0
        for rng_i in child_rngs:
            take = min(chunk_size, config.n_paths - offset)
            z = rng_i.standard_normal(take)
            s_t = c.spot * np.exp(log_drift + vol_sqrt_t * z)
            samples[offset : offset + take] = disc * _payoff(s_t, c)
            offset += take
        vr_name = "none"

    est = mean(samples)
    std = standard_deviation(samples, ddof=1) if eff_n >= 2 else 0.0
    se = standard_error(samples, ddof=1) if eff_n >= 2 else 0.0
    z_crit = float(_STD_NORMAL.ppf(0.5 + 0.5 * config.confidence_level))
    hw = z_crit * se
    elapsed = time.perf_counter() - t0
    bench = black_scholes_price(c) if include_benchmark else None

    return EuropeanMCResult(
        price=est,
        standard_deviation=std,
        standard_error=se,
        confidence_level=config.confidence_level,
        ci_low=est - hw,
        ci_high=est + hw,
        n_paths=config.n_paths,
        effective_sample_count=eff_n,
        root_seed=config.root_seed,
        bit_generator="PCG64",
        variance_reduction=vr_name,
        measure="Q",
        risk_neutral_drift=mu_q,
        n_chunks_executed=n_chunks,
        elapsed_seconds=elapsed,
        analytical_benchmark=bench,
    )


def convergence_analysis(
    contract: EuropeanOptionContract,
    path_counts: tuple[int, ...],
    *,
    root_seed: int = 42,
    antithetic: bool = False,
) -> tuple[ConvergencePoint, ...]:
    """Evaluate Monte Carlo estimates and standard errors across increasing path counts."""
    if not path_counts:
        raise ValueError("path_counts must be non-empty.")
    exact = black_scholes_price(contract)
    points: list[ConvergencePoint] = []
    for n in path_counts:
        res = price_european_mc(
            RiskNeutralMCConfig(
                contract=contract,
                n_paths=n,
                root_seed=root_seed,
                antithetic=antithetic,
            ),
            include_benchmark=False,
        )
        points.append(
            ConvergencePoint(
                n_paths=n,
                mc_price=res.price,
                standard_error=res.standard_error,
                analytical_price=exact,
                abs_error=abs(res.price - exact),
            )
        )
    return tuple(points)
