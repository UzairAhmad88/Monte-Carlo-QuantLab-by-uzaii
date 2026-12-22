"""Canonical reference-data schemas: Exchange, Market, and Instrument.

Preserves backward compatibility with the original 8-field ``Instrument``
construction used by ``quantlab.api.routes.instruments``.
"""

from decimal import Decimal
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator

from quantlab.schemas.enums import AvailabilityStatus


def _validate_iana_timezone(value: str) -> str:
    if not value or not value.strip():
        raise ValueError("Timezone must be a non-empty IANA timezone identifier.")
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"Invalid IANA timezone: {value!r}") from exc
    return value


def _validate_optional_iana_timezone(value: str | None) -> str | None:
    if value is None:
        return None
    return _validate_iana_timezone(value)


def _validate_currency_code(value: str) -> str:
    cleaned = value.strip().upper()
    if not cleaned:
        raise ValueError("Currency code must be non-empty.")
    return cleaned


def _validate_positive_finite_decimal(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None
    if not value.is_finite():
        raise ValueError("Value must be finite.")
    if value <= Decimal("0"):
        raise ValueError("Value must be strictly positive (> 0).")
    return value


class Exchange(BaseModel):
    """Trading venue metadata (e.g., ``PSX``, ``OTC``, ``BINANCE``)."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1)
    timezone: str
    calendar_id: str = Field(min_length=1)

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value: str) -> str:
        return _validate_iana_timezone(value)


class Market(BaseModel):
    """Market segment or asset grouping belonging to an ``Exchange``."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    code: str = Field(min_length=1, max_length=32)
    exchange_id: UUID
    trading_convention: str = Field(min_length=1)


class Instrument(BaseModel):
    """Canonical instrument descriptor.

    Extends the original 8-field scaffold model backward-compatibly with
    optional Phase 2 reference metadata. ``availability`` defaults
    conservatively to ``PENDING_LICENCE`` (ADR-008).
    """

    symbol: str = Field(min_length=1, max_length=32)
    name: str
    asset_class: Literal["equity", "crypto", "metal", "fx", "index", "fund"]
    market: str
    quote_currency: str
    exchange_timezone: str | None = None
    calendar_id: str | None = None
    provider_symbol: str | None = None

    # Phase 2 optional/defaulted extensions (backward-compatible)
    id: UUID | None = None
    market_id: UUID | None = None
    price_precision: int | None = Field(default=None, ge=0)
    tick_size: Decimal | None = None
    availability: AvailabilityStatus = AvailabilityStatus.PENDING_LICENCE

    @field_validator("quote_currency")
    @classmethod
    def check_quote_currency(cls, value: str) -> str:
        return _validate_currency_code(value)

    @field_validator("exchange_timezone")
    @classmethod
    def check_exchange_timezone(cls, value: str | None) -> str | None:
        return _validate_optional_iana_timezone(value)

    @field_validator("tick_size", mode="before")
    @classmethod
    def coerce_tick_size(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, bool | complex):
            raise ValueError("tick_size must be a positive finite Decimal.")
        return value

    @field_validator("tick_size")
    @classmethod
    def check_tick_size(cls, value: Decimal | None) -> Decimal | None:
        return _validate_positive_finite_decimal(value)
