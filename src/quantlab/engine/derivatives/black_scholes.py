"""Black-Scholes-Merton analytical pricing for European vanilla options (Phase 5).

Conventions:
- Continuous compounding for ``r`` (risk-free rate) and ``q`` (dividend/carry yield).
- Maturity ``T`` in years; volatility ``sigma`` annualized.
- Exact limiting cases:
  - ``T == 0``: intrinsic value ``max(S_0 - K, 0)`` (call) or ``max(K - S_0, 0)`` (put).
  - ``sigma == 0`` (and ``T > 0``): deterministic forward payoff discounted at ``r``:
    ``max(S_0 * exp(-q*T) - K * exp(-r*T), 0)`` (call) or
    ``max(K * exp(-r*T) - S_0 * exp(-q*T), 0)`` (put).
"""

from __future__ import annotations

import math

from quantlab.engine.derivatives.contracts import EuropeanOptionContract
from quantlab.engine.math.distributions import Normal

_STD_NORMAL = Normal(0.0, 1.0)


def black_scholes_d1_d2(contract: EuropeanOptionContract) -> tuple[float, float]:
    """Compute ``(d1, d2)`` for a strictly positive ``T > 0`` and ``sigma > 0`` contract."""
    if not isinstance(contract, EuropeanOptionContract):
        raise TypeError(
            f"contract must be a EuropeanOptionContract, got {type(contract).__name__}."
        )
    if contract.maturity == 0.0 or contract.volatility == 0.0:
        raise ValueError("d1 and d2 are undefined when maturity == 0 or volatility == 0.")
    sqrt_t = math.sqrt(contract.maturity)
    vol_sqrt_t = contract.volatility * sqrt_t
    d1 = (
        math.log(contract.spot / contract.strike)
        + (contract.risk_free_rate - contract.dividend_yield + 0.5 * contract.volatility**2)
        * contract.maturity
    ) / vol_sqrt_t
    d2 = d1 - vol_sqrt_t
    return d1, d2


def black_scholes_price(contract: EuropeanOptionContract) -> float:
    """Compute exact Black-Scholes-Merton European call or put price."""
    if not isinstance(contract, EuropeanOptionContract):
        raise TypeError(
            f"contract must be a EuropeanOptionContract, got {type(contract).__name__}."
        )
    t = contract.maturity
    if t == 0.0:
        return contract.intrinsic_value()

    disc_q = math.exp(-contract.dividend_yield * t)
    disc_r = math.exp(-contract.risk_free_rate * t)
    pv_spot = contract.spot * disc_q
    pv_strike = contract.strike * disc_r

    if contract.volatility == 0.0:
        if contract.option_type == "call":
            return max(pv_spot - pv_strike, 0.0)
        return max(pv_strike - pv_spot, 0.0)

    d1, d2 = black_scholes_d1_d2(contract)
    if contract.option_type == "call":
        price = pv_spot * float(_STD_NORMAL.cdf(d1)) - pv_strike * float(_STD_NORMAL.cdf(d2))
    else:
        price = pv_strike * float(_STD_NORMAL.cdf(-d2)) - pv_spot * float(_STD_NORMAL.cdf(-d1))

    if not math.isfinite(price):
        raise ValueError("black_scholes_price produced a non-finite value.")
    return price
