"""Pure mathematical portfolio rebalancing utility (Phase 6, Step 6.7).

Computes theoretical target trades and cash deltas only — zero broker/execution logic.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from quantlab.engine.math.validation import (
    as_float64_1d,
    validate_non_negative_scalar,
    validate_positive_scalar,
    validate_same_shape,
)


@dataclass(frozen=True, slots=True)
class RebalanceResult:
    """Theoretical trade schedule to move from current weights to target weights."""

    weight_deltas: np.ndarray
    target_values: np.ndarray
    trade_values: np.ndarray
    turnover: float
    cash_delta: float
    estimated_cost: float


def compute_rebalance_trades(
    current_weights: Any,
    target_weights: Any,
    *,
    portfolio_value: float,
    cost_bps: float = 0.0,
) -> RebalanceResult:
    """Compute theoretical buy/sell trade values and explicit transaction-cost estimate."""
    cw = as_float64_1d(current_weights, name="current_weights", min_length=1, allow_nan=False)
    tw = as_float64_1d(target_weights, name="target_weights", min_length=1, allow_nan=False)
    validate_same_shape(cw, tw, name_a="current_weights", name_b="target_weights")
    pv = validate_positive_scalar(portfolio_value, name="portfolio_value")
    bps = validate_non_negative_scalar(cost_bps, name="cost_bps")

    deltas = tw - cw
    target_vals = tw * pv
    trade_vals = deltas * pv
    turnover = float(0.5 * np.sum(np.abs(deltas)))
    gross_traded = float(np.sum(np.abs(trade_vals)))
    cash_delta = -float(math.fsum(float(x) for x in trade_vals))
    est_cost = gross_traded * (bps / 10_000.0)

    return RebalanceResult(
        weight_deltas=np.ascontiguousarray(deltas, dtype=np.float64),
        target_values=np.ascontiguousarray(target_vals, dtype=np.float64),
        trade_values=np.ascontiguousarray(trade_vals, dtype=np.float64),
        turnover=turnover,
        cash_delta=cash_delta,
        estimated_cost=est_cost,
    )
