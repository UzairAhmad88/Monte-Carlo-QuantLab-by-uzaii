"""Comprehensive verification suite for Phase 5 European derivatives pricing."""

from __future__ import annotations

import math

import pytest

from quantlab.engine.derivatives import (
    EuropeanOptionContract,
    RiskNeutralMCConfig,
    black_scholes_d1_d2,
    black_scholes_greeks,
    black_scholes_price,
    check_price_bounds,
    check_put_call_parity,
    convergence_analysis,
    european_price_bounds,
    finite_difference_greeks,
    price_european_mc,
    put_call_parity_residual,
)


def test_contract_validation_and_negative_rates() -> None:
    c = EuropeanOptionContract(
        option_type="call",
        spot=100.0,
        strike=105.0,
        maturity=1.0,
        risk_free_rate=-0.01,
        dividend_yield=0.02,
        volatility=0.2,
    )
    assert c.risk_neutral_drift == pytest.approx(-0.03, rel=1e-12)
    assert c.intrinsic_value() == 0.0

    with pytest.raises(ValueError, match="option_type"):
        EuropeanOptionContract("straddle", 100.0, 100.0, 1.0, 0.05, 0.2)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="spot"):
        EuropeanOptionContract("call", 0.0, 100.0, 1.0, 0.05, 0.2)
    with pytest.raises(ValueError, match="strike"):
        EuropeanOptionContract("put", 100.0, -5.0, 1.0, 0.05, 0.2)
    with pytest.raises(ValueError, match="maturity"):
        EuropeanOptionContract("call", 100.0, 100.0, -0.1, 0.05, 0.2)
    with pytest.raises(ValueError, match="volatility"):
        EuropeanOptionContract("call", 100.0, 100.0, 1.0, 0.05, -0.2)
    with pytest.raises(ValueError, match="finite"):
        EuropeanOptionContract("call", 100.0, 100.0, 1.0, float("nan"), 0.2)


def test_black_scholes_reference_limiting_cases_parity_and_bounds() -> None:
    # Classic Hull benchmark: S=100, K=100, T=1, r=0.05, q=0, sigma=0.20
    # C ≈ 10.450583572185565, P ≈ 5.573526022256971
    call_c = EuropeanOptionContract("call", 100.0, 100.0, 1.0, 0.05, 0.20)
    put_c = EuropeanOptionContract("put", 100.0, 100.0, 1.0, 0.05, 0.20)
    c_px = black_scholes_price(call_c)
    p_px = black_scholes_price(put_c)
    assert c_px == pytest.approx(10.450583572185565, rel=1e-12)
    assert p_px == pytest.approx(5.573526022256971, rel=1e-12)
    assert check_put_call_parity(c_px, p_px, call_c, tol=1e-12)
    assert check_price_bounds(c_px, call_c)
    assert check_price_bounds(p_px, put_c)

    # Expiry limit T == 0
    assert black_scholes_price(EuropeanOptionContract("call", 110.0, 100.0, 0.0, 0.05, 0.2)) == 10.0
    assert black_scholes_price(EuropeanOptionContract("put", 90.0, 100.0, 0.0, 0.05, 0.2)) == 10.0
    with pytest.raises(ValueError, match="undefined"):
        black_scholes_d1_d2(EuropeanOptionContract("call", 100.0, 100.0, 0.0, 0.05, 0.2))

    # Zero-volatility limit sigma == 0
    zc = EuropeanOptionContract("call", 100.0, 95.0, 1.0, 0.05, 0.0, dividend_yield=0.02)
    assert black_scholes_price(zc) == pytest.approx(
        max(100.0 * math.exp(-0.02) - 95.0 * math.exp(-0.05), 0.0), rel=1e-12
    )

    # Parity & bounds grid across moneyness, maturities, volatilities, dividends, negative rates
    for k in (70.0, 100.0, 130.0):
        for r in (-0.02, 0.05):
            for q in (0.0, 0.03):
                for t in (0.25, 1.5):
                    cc = EuropeanOptionContract("call", 100.0, k, t, r, 0.25, dividend_yield=q)
                    pp = EuropeanOptionContract("put", 100.0, k, t, r, 0.25, dividend_yield=q)
                    cv, pv = black_scholes_price(cc), black_scholes_price(pp)
                    assert abs(put_call_parity_residual(cv, pv, cc)) < 1e-11
                    lo_c, hi_c = european_price_bounds(cc)
                    lo_p, hi_p = european_price_bounds(pp)
                    assert lo_c - 1e-11 <= cv <= hi_c + 1e-11
                    assert lo_p - 1e-11 <= pv <= hi_p + 1e-11


@pytest.mark.parametrize("opt_type", ["call", "put"])
@pytest.mark.parametrize("strike", [80.0, 100.0, 125.0])
def test_analytical_greeks_match_finite_differences(opt_type: str, strike: float) -> None:
    c = EuropeanOptionContract(
        option_type=opt_type,  # type: ignore[arg-type]
        spot=100.0,
        strike=strike,
        maturity=0.75,
        risk_free_rate=0.04,
        dividend_yield=0.015,
        volatility=0.22,
    )
    a = black_scholes_greeks(c)
    fd = finite_difference_greeks(c)
    assert a.delta == pytest.approx(fd.delta, abs=1e-6)
    assert a.gamma == pytest.approx(fd.gamma, abs=1e-5)
    assert a.theta == pytest.approx(fd.theta, abs=1e-4)
    assert a.vega == pytest.approx(fd.vega, abs=1e-5)
    assert a.rho == pytest.approx(fd.rho, abs=1e-5)
    assert a.gamma > 0.0 and a.vega > 0.0
    if opt_type == "call":
        assert 0.0 < a.delta < 1.0
    else:
        assert -1.0 < a.delta < 0.0


def test_greeks_reject_degenerate_limits() -> None:
    with pytest.raises(ValueError, match="strictly positive"):
        black_scholes_greeks(EuropeanOptionContract("call", 100.0, 100.0, 0.0, 0.05, 0.2))
    with pytest.raises(ValueError, match="strictly positive"):
        black_scholes_greeks(EuropeanOptionContract("put", 100.0, 100.0, 1.0, 0.05, 0.0))


@pytest.mark.parametrize(
    "opt_type,strike,r,q,sigma,t",
    [
        ("call", 100.0, 0.05, 0.0, 0.20, 1.0),
        ("call", 80.0, 0.05, 0.02, 0.25, 0.5),
        ("call", 120.0, -0.01, 0.01, 0.30, 1.5),
        ("put", 100.0, 0.05, 0.0, 0.20, 1.0),
        ("put", 120.0, 0.03, 0.02, 0.25, 0.75),
        ("put", 80.0, -0.01, 0.0, 0.35, 1.25),
    ],
)
def test_mc_matches_black_scholes_and_risk_neutral_metadata(
    opt_type: str, strike: float, r: float, q: float, sigma: float, t: float
) -> None:
    c = EuropeanOptionContract(opt_type, 100.0, strike, t, r, sigma, dividend_yield=q)  # type: ignore[arg-type]
    cfg = RiskNeutralMCConfig(contract=c, n_paths=100_000, root_seed=1234, chunk_size=25_000)
    res = price_european_mc(cfg)
    assert res.measure == "Q"
    assert res.risk_neutral_drift == pytest.approx(r - q, rel=1e-12)
    assert res.bit_generator == "PCG64"
    assert res.n_chunks_executed == 4
    assert res.analytical_benchmark is not None
    assert abs(res.price - res.analytical_benchmark) <= 4.0 * res.standard_error


def test_antithetic_variance_reduction_reproducibility_and_convergence() -> None:
    c = EuropeanOptionContract("call", 100.0, 100.0, 1.0, 0.05, 0.20, dividend_yield=0.01)

    plain = price_european_mc(RiskNeutralMCConfig(c, n_paths=80_000, root_seed=42, chunk_size=20_000))
    anti_1 = price_european_mc(
        RiskNeutralMCConfig(c, n_paths=80_000, root_seed=42, chunk_size=20_000, antithetic=True)
    )
    anti_2 = price_european_mc(
        RiskNeutralMCConfig(c, n_paths=80_000, root_seed=42, chunk_size=20_000, antithetic=True)
    )

    # Exact reproducibility
    assert anti_1.price == anti_2.price
    assert anti_1.standard_error == anti_2.standard_error
    assert anti_1.effective_sample_count == 40_000
    assert anti_1.variance_reduction == "antithetic"
    # Antithetic reduces SE substantially on ATM European call
    assert anti_1.standard_error < plain.standard_error
    assert abs(anti_1.price - black_scholes_price(c)) <= 4.0 * anti_1.standard_error

    # Convergence: SE shrinks ~ O(N^-1/2)
    pts = convergence_analysis(c, (2_000, 8_000, 32_000), root_seed=99, antithetic=True)
    assert len(pts) == 3
    ratio = pts[0].standard_error / pts[2].standard_error
    # sqrt(32000 / 2000) == 4.0; allow generous sampling tolerance
    assert 3.0 < ratio < 5.2

    # Odd path count rejected for antithetic
    with pytest.raises(ValueError, match="even"):
        RiskNeutralMCConfig(c, n_paths=101, root_seed=1, antithetic=True)
