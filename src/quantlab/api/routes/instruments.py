"""Authoritative ADR-006 instrument registry API routes (thin wrapper)."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from quantlab.api.services.instrument_registry import (
    InstrumentRegistryEntry,
    get_instrument,
    list_instruments,
)
from quantlab.schemas import AvailabilityStatus

router = APIRouter(tags=["instruments"])


@router.get("/instruments", response_model=list[InstrumentRegistryEntry])
def list_registered_instruments(
    asset_class: Annotated[str | None, Query()] = None,
    exchange: Annotated[str | None, Query()] = None,
    market: Annotated[str | None, Query()] = None,
    availability: Annotated[AvailabilityStatus | None, Query()] = None,
    is_active: Annotated[bool | None, Query()] = True,
) -> list[InstrumentRegistryEntry]:
    """List instruments from the authoritative ADR-006 registry."""
    return list_instruments(
        asset_class=asset_class,
        exchange=exchange,
        market=market,
        availability=availability,
        is_active=is_active,
    )


@router.get("/instruments/{identifier}", response_model=InstrumentRegistryEntry)
def get_registered_instrument(identifier: str) -> InstrumentRegistryEntry:
    """Retrieve a single active instrument by stable UUID or symbol."""
    entry = get_instrument(identifier)
    if entry is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "INSTRUMENT_NOT_FOUND",
                "message": f"Instrument {identifier!r} is not in the active ADR-006 registry.",
            },
        )
    return entry
