"""Phase 5 — European Vanilla Derivatives, Black-Scholes, Greeks & MC Valuation."""

from quantlab.engine.derivatives.black_scholes import black_scholes_d1_d2, black_scholes_price
from quantlab.engine.derivatives.contracts import (
    VALID_OPTION_TYPES,
    EuropeanOptionContract,
    OptionType,
    validate_option_type,
)
from quantlab.engine.derivatives.greeks import (
    OptionGreeks,
    black_scholes_greeks,
    finite_difference_greeks,
)
from quantlab.engine.derivatives.monte_carlo import (
    ConvergencePoint,
    EuropeanMCResult,
    convergence_analysis,
    price_european_mc,
)
from quantlab.engine.derivatives.parity import (
    check_price_bounds,
    check_put_call_parity,
    european_price_bounds,
    put_call_parity_residual,
)
from quantlab.engine.derivatives.risk_neutral import RiskNeutralMCConfig

__all__ = [
    "VALID_OPTION_TYPES",
    "ConvergencePoint",
    "EuropeanMCResult",
    "EuropeanOptionContract",
    "OptionGreeks",
    "OptionType",
    "RiskNeutralMCConfig",
    "black_scholes_d1_d2",
    "black_scholes_greeks",
    "black_scholes_price",
    "check_price_bounds",
    "check_put_call_parity",
    "convergence_analysis",
    "european_price_bounds",
    "finite_difference_greeks",
    "price_european_mc",
    "put_call_parity_residual",
    "validate_option_type",
]
