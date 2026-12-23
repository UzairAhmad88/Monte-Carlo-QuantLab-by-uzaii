"""Portfolio return engines: constant-weight rebalanced vs buy-and-hold (Step 6.2).

Clearly distinguishes:
- **Rebalanced (constant-weight):** ``R_{p,t} = w^T R_t`` at every period.
- **Buy-and-hold:** weights drift organically with asset returns:
  ``V_{i,t} = V_{i,t-1} * (1 + R_{i,t})``, ``R_{p,t} = (sum_i V_{i,t}) / (sum_i V_{i,t-1}) - 1``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from quantlab.engine.math.returns import cumulative_simple_return
from quantlab.engine.math.validation import as_float64_1d, validate_positive_scalar
from quantlab.engine.portfolio.contracts import PortfolioConfig, validate_return_matrix


def _validate_finite_real(value: Any, *, name: str) -> float:
    if isinstance(value, (bool, complex, str, bytes)) or value is None:
        raise TypeError(f"{name} must be a finite real scalar, got {type(value).__name__}.")
    coerced = float(value)
    if not math.isfinite(coerced):
        raise ValueError(f"{name} must be finite, got {value!r}.")
    return coerced


@dataclass(frozen=True, slots=True)
class BuyAndHoldResult:
    """Output of a buy-and-hold portfolio simulation accounting for weight drift."""

    portfolio_returns: np.ndarray
    wealth_index: np.ndarray
    drifted_weights: np.ndarray  # shape (n_obs, n_assets)


def rebalanced_portfolio_returns(
    asset_returns: Any,
    weights: Any,
    *,
    cash_return: float = 0.0,
    cash_weight: float = 0.0,
) -> np.ndarray:
    """Compute constant-weight (periodically rebalanced) arithmetic portfolio returns."""
    rets = validate_return_matrix(asset_returns)
    w = as_float64_1d(weights, name="weights", min_length=1, allow_nan=False)
    if rets.shape[1] != w.size:
        raise ValueError(
            f"weights length ({w.size}) must match asset_returns columns ({rets.shape[1]})."
        )
    c_ret = _validate_finite_real(cash_return, name="cash_return")
    c_wt = _validate_finite_real(cash_weight, name="cash_weight")
    return np.ascontiguousarray(rets @ w + c_wt * c_ret, dtype=np.float64)


def buy_and_hold_portfolio_returns(
    asset_returns: Any,
    config: PortfolioConfig,
    *,
    initial_wealth: float = 1.0,
    cash_return: float = 0.0,
) -> BuyAndHoldResult:
    """Compute buy-and-hold portfolio returns and drifted weights over time."""
    if not isinstance(config, PortfolioConfig):
        raise TypeError("config must be a PortfolioConfig instance.")
    w0 = validate_positive_scalar(initial_wealth, name="initial_wealth")
    c_ret = _validate_finite_real(cash_return, name="cash_return")
    rets = validate_return_matrix(asset_returns, n_assets=config.n_assets)
    n_obs = rets.shape[0]

    holdings = w0 * config.weights_array.copy()
    cash_bal = w0 * config.cash_weight
    prev_total = w0

    port_rets = np.empty(n_obs, dtype=np.float64)
    wealth = np.empty(n_obs, dtype=np.float64)
    drifted = np.empty((n_obs, config.n_assets), dtype=np.float64)

    for t in range(n_obs):
        holdings = holdings * (1.0 + rets[t])
        cash_bal = cash_bal * (1.0 + c_ret)
        total = float(np.sum(holdings) + cash_bal)
        if prev_total <= 0.0:
            raise ValueError("Portfolio total wealth became non-positive during buy-and-hold.")
        port_rets[t] = (total / prev_total) - 1.0
        wealth[t] = total
        drifted[t] = holdings / total if total > 0.0 else 0.0
        prev_total = total

    return BuyAndHoldResult(
        portfolio_returns=port_rets,
        wealth_index=wealth,
        drifted_weights=drifted,
    )


def portfolio_wealth_index(
    portfolio_returns: Any,
    *,
    initial_wealth: float = 1.0,
) -> np.ndarray:
    """Compute cumulative wealth index starting from ``initial_wealth`` after each return."""
    w0 = validate_positive_scalar(initial_wealth, name="initial_wealth")
    r = as_float64_1d(portfolio_returns, name="portfolio_returns", min_length=1, allow_nan=False)
    return np.ascontiguousarray(w0 * np.cumprod(1.0 + r), dtype=np.float64)


def portfolio_cumulative_return(portfolio_returns: Any) -> float:
    """Delegate cumulative simple return to Phase 3 ``engine.math.returns``."""
    return cumulative_simple_return(portfolio_returns)
