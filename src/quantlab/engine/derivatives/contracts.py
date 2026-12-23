"""Validated immutable European vanilla option contracts (Phase 5)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Literal

from quantlab.engine.math.validation import (
    validate_non_negative_scalar,
    validate_positive_scalar,
)

OptionType = Literal["call", "put"]
VALID_OPTION_TYPES: tuple[OptionType, ...] = ("call", "put")


def _validate_finite_real(value: Any, *, name: str) -> float:
    if isinstance(value, (bool, complex, str, bytes)) or value is None:
        raise TypeError(f"{name} must be a real numeric scalar, got {type(value).__name__}.")
    coerced = float(value)
    if not math.isfinite(coerced):
        raise ValueError(f"{name} must be finite, got {value!r}.")
    return coerced


def validate_option_type(option_type: Any) -> OptionType:
    """Validate option type string (``'call'`` or ``'put'``)."""
    if not isinstance(option_type, str) or option_type.lower() not in VALID_OPTION_TYPES:
        raise ValueError(
            f"option_type must be one of {VALID_OPTION_TYPES}, got {option_type!r}."
        )
    return option_type.lower()  # type: ignore[return-value]


@dataclass(frozen=True, slots=True)
class EuropeanOptionContract:
    """Immutable European vanilla option contract under continuous compounding.

    Parameters
    ----------
    option_type:
        ``"call"`` or ``"put"``.
    spot:
        Current underlying spot price ``S_0 > 0``.
    strike:
        Contract strike price ``K > 0``.
    maturity:
        Time to expiry ``T >= 0`` in years.
    risk_free_rate:
        Continuously compounded annualized risk-free rate ``r`` (may be negative).
    dividend_yield:
        Continuously compounded annualized dividend / carry yield ``q`` (may be negative).
    volatility:
        Annualized underlying volatility ``sigma >= 0``.
    """

    option_type: OptionType
    spot: float
    strike: float
    maturity: float
    risk_free_rate: float
    volatility: float
    dividend_yield: float = 0.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "option_type", validate_option_type(self.option_type))
        object.__setattr__(self, "spot", validate_positive_scalar(self.spot, name="spot"))
        object.__setattr__(self, "strike", validate_positive_scalar(self.strike, name="strike"))
        object.__setattr__(
            self, "maturity", validate_non_negative_scalar(self.maturity, name="maturity")
        )
        object.__setattr__(
            self,
            "risk_free_rate",
            _validate_finite_real(self.risk_free_rate, name="risk_free_rate"),
        )
        object.__setattr__(
            self,
            "dividend_yield",
            _validate_finite_real(self.dividend_yield, name="dividend_yield"),
        )
        object.__setattr__(
            self, "volatility", validate_non_negative_scalar(self.volatility, name="volatility")
        )

    @property
    def risk_neutral_drift(self) -> float:
        """Risk-neutral drift ``mu_Q = r - q`` under the Black-Scholes measure ``Q``."""
        return self.risk_free_rate - self.dividend_yield

    def intrinsic_value(self) -> float:
        """Immediate exercise payoff at ``S_0`` (``max(S_0 - K, 0)`` or ``max(K - S_0, 0)``)."""
        if self.option_type == "call":
            return max(self.spot - self.strike, 0.0)
        return max(self.strike - self.spot, 0.0)
