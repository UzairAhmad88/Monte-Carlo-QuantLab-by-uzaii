"""European put-call parity and no-arbitrage pricing bounds (Phase 5)."""

from __future__ import annotations

import math

from quantlab.engine.derivatives.contracts import EuropeanOptionContract


def put_call_parity_residual(
    call_price: float,
    put_price: float,
    contract_ref: EuropeanOptionContract,
) -> float:
    """Return ``(C - P) - (S_0 * exp(-q*T) - K * exp(-r*T))`` (should be ~0)."""
    if not isinstance(contract_ref, EuropeanOptionContract):
        raise TypeError("contract_ref must be a EuropeanOptionContract.")
    t = contract_ref.maturity
    rhs = contract_ref.spot * math.exp(-contract_ref.dividend_yield * t) - (
        contract_ref.strike * math.exp(-contract_ref.risk_free_rate * t)
    )
    return float(call_price - put_price - rhs)


def check_put_call_parity(
    call_price: float,
    put_price: float,
    contract_ref: EuropeanOptionContract,
    *,
    tol: float = 1e-10,
) -> bool:
    """Return ``True`` if put-call parity holds within absolute tolerance ``tol``."""
    return abs(put_call_parity_residual(call_price, put_price, contract_ref)) <= tol


def european_price_bounds(contract: EuropeanOptionContract) -> tuple[float, float]:
    """Return ``(lower_bound, upper_bound)`` no-arbitrage bounds for a European option."""
    if not isinstance(contract, EuropeanOptionContract):
        raise TypeError("contract must be a EuropeanOptionContract.")
    t = contract.maturity
    pv_spot = contract.spot * math.exp(-contract.dividend_yield * t)
    pv_strike = contract.strike * math.exp(-contract.risk_free_rate * t)
    if contract.option_type == "call":
        return max(0.0, pv_spot - pv_strike), pv_spot
    return max(0.0, pv_strike - pv_spot), pv_strike


def check_price_bounds(
    price: float,
    contract: EuropeanOptionContract,
    *,
    tol: float = 1e-10,
) -> bool:
    """Return ``True`` if ``price`` lies within no-arbitrage bounds allowing ``tol``."""
    lo, hi = european_price_bounds(contract)
    return (lo - tol) <= price <= (hi + tol)
