"""Authoritative ADR-006 v1 instrument registry (single source of truth).

Initial supported universe (ADR-006, accepted 2026-12-22):
- PSX equities: PSO, HBL, OGDC, MEBL (PKR)
- Gold: XAUUSD (vendor-provided OTC spot only; never LBMA Gold Price)
- Crypto: BTCUSDT, ETHUSDT (USDT distinct from USD)

Obsolete scaffold symbols (e.g., AAPL, EURUSD) are intentionally excluded.
"""

from uuid import UUID, uuid5

from pydantic import BaseModel, ConfigDict

from quantlab.schemas import AvailabilityStatus

_REGISTRY_NAMESPACE = UUID("6f4d0e6a-8c3e-4b75-9a21-5f4c1b8e9a01")


def _stable_id(symbol: str) -> UUID:
    return uuid5(_REGISTRY_NAMESPACE, f"quantlab.instrument.{symbol.upper()}")


class InstrumentRegistryEntry(BaseModel):
    """Authoritative registry entry exposed via instrument APIs."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: UUID
    symbol: str
    name: str
    exchange: str
    market: str
    asset_class: str
    base_currency: str | None = None
    quote_currency: str
    exchange_timezone: str | None = None
    calendar_id: str | None = None
    availability: AvailabilityStatus
    is_active: bool
    note: str | None = None


_INITIAL_INSTRUMENTS: tuple[InstrumentRegistryEntry, ...] = (
    InstrumentRegistryEntry(
        id=_stable_id("PSO"),
        symbol="PSO",
        name="Pakistan State Oil",
        exchange="PSX",
        market="PSX",
        asset_class="equity",
        base_currency=None,
        quote_currency="PKR",
        exchange_timezone="Asia/Karachi",
        calendar_id="PSX",
        availability=AvailabilityStatus.PENDING_LICENCE,
        is_active=True,
        note="PSX live/commercial feeds require an authorized provider (ADR-008); CSV/synthetic permitted.",
    ),
    InstrumentRegistryEntry(
        id=_stable_id("HBL"),
        symbol="HBL",
        name="Habib Bank Limited",
        exchange="PSX",
        market="PSX",
        asset_class="equity",
        base_currency=None,
        quote_currency="PKR",
        exchange_timezone="Asia/Karachi",
        calendar_id="PSX",
        availability=AvailabilityStatus.PENDING_LICENCE,
        is_active=True,
        note="PSX live/commercial feeds require an authorized provider (ADR-008); CSV/synthetic permitted.",
    ),
    InstrumentRegistryEntry(
        id=_stable_id("OGDC"),
        symbol="OGDC",
        name="Oil & Gas Development Company",
        exchange="PSX",
        market="PSX",
        asset_class="equity",
        base_currency=None,
        quote_currency="PKR",
        exchange_timezone="Asia/Karachi",
        calendar_id="PSX",
        availability=AvailabilityStatus.PENDING_LICENCE,
        is_active=True,
        note="PSX live/commercial feeds require an authorized provider (ADR-008); CSV/synthetic permitted.",
    ),
    InstrumentRegistryEntry(
        id=_stable_id("MEBL"),
        symbol="MEBL",
        name="Meezan Bank Limited",
        exchange="PSX",
        market="PSX",
        asset_class="equity",
        base_currency=None,
        quote_currency="PKR",
        exchange_timezone="Asia/Karachi",
        calendar_id="PSX",
        availability=AvailabilityStatus.PENDING_LICENCE,
        is_active=True,
        note="PSX live/commercial feeds require an authorized provider (ADR-008); CSV/synthetic permitted.",
    ),
    InstrumentRegistryEntry(
        id=_stable_id("XAUUSD"),
        symbol="XAUUSD",
        name="Gold / US Dollar (Vendor OTC Spot)",
        exchange="OTC",
        market="OTC",
        asset_class="metal",
        base_currency="XAU",
        quote_currency="USD",
        exchange_timezone="UTC",
        calendar_id="OTC",
        availability=AvailabilityStatus.PENDING_LICENCE,
        is_active=True,
        note="Vendor-provided OTC spot data only; must NOT be represented as LBMA Gold Price (ADR-006 / ADR-008).",
    ),
    InstrumentRegistryEntry(
        id=_stable_id("BTCUSDT"),
        symbol="BTCUSDT",
        name="Bitcoin / Tether",
        exchange="BINANCE",
        market="CRYPTO",
        asset_class="crypto",
        base_currency="BTC",
        quote_currency="USDT",
        exchange_timezone="UTC",
        calendar_id="UTC_24_7",
        availability=AvailabilityStatus.PENDING_LICENCE,
        is_active=True,
        note="USDT is distinct from USD (ADR-006). Binance API is internal dev/test only pending written rights (ADR-008).",
    ),
    InstrumentRegistryEntry(
        id=_stable_id("ETHUSDT"),
        symbol="ETHUSDT",
        name="Ether / Tether",
        exchange="BINANCE",
        market="CRYPTO",
        asset_class="crypto",
        base_currency="ETH",
        quote_currency="USDT",
        exchange_timezone="UTC",
        calendar_id="UTC_24_7",
        availability=AvailabilityStatus.PENDING_LICENCE,
        is_active=True,
        note="USDT is distinct from USD (ADR-006). Binance API is internal dev/test only pending written rights (ADR-008).",
    ),
)

_BY_ID: dict[UUID, InstrumentRegistryEntry] = {item.id: item for item in _INITIAL_INSTRUMENTS}
_BY_SYMBOL: dict[str, InstrumentRegistryEntry] = {
    item.symbol.upper(): item for item in _INITIAL_INSTRUMENTS
}


def list_instruments(
    *,
    asset_class: str | None = None,
    exchange: str | None = None,
    market: str | None = None,
    availability: AvailabilityStatus | None = None,
    is_active: bool | None = True,
) -> list[InstrumentRegistryEntry]:
    """Return instruments matching optional filters (stable symbol order)."""
    items = list(_INITIAL_INSTRUMENTS)
    if is_active is not None:
        items = [e for e in items if e.is_active is is_active]
    if asset_class is not None:
        ac = asset_class.strip().lower()
        items = [e for e in items if e.asset_class.lower() == ac]
    if exchange is not None:
        ex = exchange.strip().upper()
        items = [e for e in items if e.exchange.upper() == ex]
    if market is not None:
        mkt = market.strip().upper()
        items = [e for e in items if e.market.upper() == mkt or e.exchange.upper() == mkt]
    if availability is not None:
        items = [e for e in items if e.availability == availability]
    return items


def get_instrument(identifier: str | UUID) -> InstrumentRegistryEntry | None:
    """Resolve an active instrument by stable UUID or case-insensitive symbol."""
    if isinstance(identifier, UUID):
        entry = _BY_ID.get(identifier)
        return entry if (entry is not None and entry.is_active) else None
    raw = identifier.strip()
    if not raw:
        return None
    try:
        parsed_uuid = UUID(raw)
    except ValueError:
        entry = _BY_SYMBOL.get(raw.upper())
        return entry if (entry is not None and entry.is_active) else None
    entry = _BY_ID.get(parsed_uuid)
    return entry if (entry is not None and entry.is_active) else None
