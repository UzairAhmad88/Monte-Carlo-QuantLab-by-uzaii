"""Analytical Black-Scholes-Merton Greeks and finite-difference validators (Phase 5).

Canonical annualized units (no hidden scaling):
- ``delta``: dV / dS (dimensionless).
- ``gamma``: d^2V / dS^2 (per unit underlying squared).
- ``theta``: dV / dt (per **year**; negative for standard long time decay).
- ``vega``: dV / dsigma (per **1.00** change in annualized volatility; divide by 100 for 1 vol pt).
- ``rho``: dV / dr (per **1.00** change in continuously compounded rate; divide by 100 for 100 bps).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from quantlab.engine.derivatives.black_scholes import black_scholes_d1_d2, black_scholes_price
from quantlab.engine.derivatives.contracts import EuropeanOptionContract
from quantlab.engine.math.distributions import Normal

_STD_NORMAL = Normal(0.0, 1.0)


@dataclass(frozen=True, slots=True)
class OptionGreeks:
    """Canonical annualized Black-Scholes-Merton option Greeks."""

    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float


def black_scholes_greeks(contract: EuropeanOptionContract) -> OptionGreeks:
    """Compute analytical Black-Scholes-Merton Greeks for ``T > 0`` and ``sigma > 0``.

    For limiting cases (``T == 0`` or ``sigma == 0``), Greeks are non-smooth at the strike
    and are rejected explicitly rather than returning misleading approximations.
    """
    if not isinstance(contract, EuropeanOptionContract):
        raise TypeError(
            f"contract must be a EuropeanOptionContract, got {type(contract).__name__}."
        )
    if contract.maturity == 0.0 or contract.volatility == 0.0:
        raise ValueError(
            "Analytical Black-Scholes Greeks require strictly positive maturity and volatility."
        )

    s = contract.spot
    k = contract.strike
    t = contract.maturity
    r = contract.risk_free_rate
    q = contract.dividend_yield
    sigma = contract.volatility
    sqrt_t = math.sqrt(t)
    disc_q = math.exp(-q * t)
    disc_r = math.exp(-r * t)

    d1, d2 = black_scholes_d1_d2(contract)
    pdf_d1 = float(_STD_NORMAL.pdf(d1))
    cdf_d1 = float(_STD_NORMAL.cdf(d1))
    cdf_d2 = float(_STD_NORMAL.cdf(d2))

    gamma = (disc_q * pdf_d1) / (s * sigma * sqrt_t)
    vega = s * disc_q * pdf_d1 * sqrt_t

    if contract.option_type == "call":
        delta = disc_q * cdf_d1
        theta = (
            -(s * disc_q * pdf_d1 * sigma) / (2.0 * sqrt_t)
            - r * k * disc_r * cdf_d2
            + q * s * disc_q * cdf_d1
        )
        rho = k * t * disc_r * cdf_d2
    else:
        cdf_neg_d1 = float(_STD_NORMAL.cdf(-d1))
        cdf_neg_d2 = float(_STD_NORMAL.cdf(-d2))
        delta = disc_q * (cdf_d1 - 1.0)
        theta = (
            -(s * disc_q * pdf_d1 * sigma) / (2.0 * sqrt_t)
            + r * k * disc_r * cdf_neg_d2
            - q * s * disc_q * cdf_neg_d1
        )
        rho = -k * t * disc_r * cdf_neg_d2

    return OptionGreeks(delta=delta, gamma=gamma, theta=theta, vega=vega, rho=rho)


def finite_difference_greeks(
    contract: EuropeanOptionContract,
    *,
    spot_eps: float = 1e-4,
    vol_eps: float = 1e-4,
    rate_eps: float = 1e-5,
    time_eps: float = 1e-5,
) -> OptionGreeks:
    """Estimate Black-Scholes Greeks via central finite differences for validation."""
    if contract.maturity <= time_eps or contract.volatility <= vol_eps or contract.spot <= spot_eps:
        raise ValueError("Finite-difference step sizes must be strictly smaller than contract params.")

    def _with(**overrides: float) -> float:
        return black_scholes_price(
            EuropeanOptionContract(
                option_type=contract.option_type,
                spot=overrides.get("spot", contract.spot),
                strike=contract.strike,
                maturity=overrides.get("maturity", contract.maturity),
                risk_free_rate=overrides.get("risk_free_rate", contract.risk_free_rate),
                dividend_yield=contract.dividend_yield,
                volatility=overrides.get("volatility", contract.volatility),
            )
        )

    v0 = black_scholes_price(contract)
    v_sp = _with(spot=contract.spot + spot_eps)
    v_sm = _with(spot=contract.spot - spot_eps)
    delta = (v_sp - v_sm) / (2.0 * spot_eps)
    gamma = (v_sp - 2.0 * v0 + v_sm) / (spot_eps * spot_eps)

    v_vp = _with(volatility=contract.volatility + vol_eps)
    v_vm = _with(volatility=contract.volatility - vol_eps)
    vega = (v_vp - v_vm) / (2.0 * vol_eps)

    v_rp = _with(risk_free_rate=contract.risk_free_rate + rate_eps)
    v_rm = _with(risk_free_rate=contract.risk_free_rate - rate_eps)
    rho = (v_rp - v_rm) / (2.0 * rate_eps)

    # dV / dt = -dV / dT
    v_tp = _with(maturity=contract.maturity + time_eps)
    v_tm = _with(maturity=contract.maturity - time_eps)
    theta = -(v_tp - v_tm) / (2.0 * time_eps)

    return OptionGreeks(delta=delta, gamma=gamma, theta=theta, vega=vega, rho=rho)
