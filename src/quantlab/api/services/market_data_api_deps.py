"""Lazy dependency factory wiring ``MarketDataApiService`` to ``get_session_factory``."""

from quantlab.api.db.session import get_session_factory
from quantlab.api.services.fx_api import FxApiService
from quantlab.api.services.market_data_api import MarketDataApiService


def build_default_market_data_service() -> MarketDataApiService:
    """Construct service lazily without initializing the DB engine on app import."""
    return MarketDataApiService(get_session_factory())


def build_default_fx_service() -> FxApiService:
    """Construct FX service lazily without initializing the DB engine on app import."""
    return FxApiService(get_session_factory())
