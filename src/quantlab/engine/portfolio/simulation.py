"""Portfolio-level Monte Carlo analysis reusing Phase 4 correlated GBM (Step 6.8)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from quantlab.engine.math.validation import as_float64_1d, validate_positive_scalar
from quantlab.engine.portfolio.contracts import PortfolioConfig
from quantlab.engine.processes.time_grid import TimeGrid
from quantlab.engine.random.generators import create_rng
from quantlab.engine.simulation.correlated import simulate_correlated_gbm
from quantlab.engine.simulation.summary import TerminalSummary, summarize_terminal_values


@dataclass(frozen=True, slots=True)
class PortfolioMCResult:
    """Reproducible multi-asset portfolio terminal wealth analysis."""

    terminal_wealth: np.ndarray
    summary: TerminalSummary
    probability_of_loss: float
    root_seed: int
    bit_generator: str
    initial_wealth: float


def simulate_portfolio_gbm(
    config: PortfolioConfig,
    grid: TimeGrid,
    *,
    s0: Any,
    mu: Any,
    sigma: Any,
    correlation_matrix: Any,
    n_paths: int,
    root_seed: int,
    initial_wealth: float = 1.0,
    confidence_level: float = 0.95,
) -> PortfolioMCResult:
    """Simulate a multi-asset **buy-and-hold** portfolio using Phase 4 ``simulate_correlated_gbm``.

    Conventions
    -----------
    - **Buy-and-hold (no interim rebalancing):**
      ``W_T = W_0 * (sum_i w_i * S_{i,T} / S_{i,0} + cash_weight)``.
    - **Measure / drift:** ``mu`` is passed directly to Phase 4 ``simulate_correlated_gbm``
      in the time units of ``grid`` (physical-measure drift by default; risk-neutral
      only if the caller explicitly supplies ``mu_i = r - q_i``).
    - **Cash treatment:** uninvested ``cash_weight`` earns ``0.0`` return (zero cash drift).
    - **Correlation orientation:** ``correlation_matrix`` must be symmetric, unit-diagonal,
      and strictly positive definite (jitter-free Cholesky).
    - **Reproducibility:** uses ``PCG64`` initialized via ``create_rng(root_seed)``.
    """
    if not isinstance(config, PortfolioConfig):
        raise TypeError("config must be a PortfolioConfig instance.")
    w0 = validate_positive_scalar(initial_wealth, name="initial_wealth")
    s0_arr = as_float64_1d(s0, name="s0", min_length=1, allow_nan=False)
    if s0_arr.size != config.n_assets:
        raise ValueError(f"s0 length ({s0_arr.size}) must match config.n_assets ({config.n_assets}).")

    rng = create_rng(root_seed)
    paths = simulate_correlated_gbm(
        grid,
        s0=s0_arr,
        mu=mu,
        sigma=sigma,
        correlation_matrix=correlation_matrix,
        n_paths=n_paths,
        rng=rng,
    )
    # Buy-and-hold terminal value: sum_i (initial_wealth * w_i * S_{i,T} / S_{i,0}) + cash
    growth_factors = paths[:, -1, :] / s0_arr.reshape(1, config.n_assets)
    term_wealth = w0 * (growth_factors @ config.weights_array + config.cash_weight)
    summary = summarize_terminal_values(term_wealth, confidence_level=confidence_level, ddof=1)
    prob_loss = float(np.mean(term_wealth < w0))

    return PortfolioMCResult(
        terminal_wealth=np.ascontiguousarray(term_wealth, dtype=np.float64),
        summary=summary,
        probability_of_loss=prob_loss,
        root_seed=int(root_seed),
        bit_generator="PCG64",
        initial_wealth=w0,
    )
