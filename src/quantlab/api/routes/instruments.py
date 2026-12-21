from fastapi import APIRouter
from quantlab.schemas.instruments import Instrument

router = APIRouter(tags=["instruments"])

# Starter registry. Confirm symbols, provider mappings and data rights in Phase 0.
INSTRUMENTS = [
    Instrument(symbol="PSO", name="Pakistan State Oil", asset_class="equity", market="PSX", quote_currency="PKR"),
    Instrument(symbol="HBL", name="Habib Bank Limited", asset_class="equity", market="PSX", quote_currency="PKR"),
    Instrument(symbol="OGDC", name="Oil & Gas Development Company", asset_class="equity", market="PSX", quote_currency="PKR"),
    Instrument(symbol="MEBL", name="Meezan Bank", asset_class="equity", market="PSX", quote_currency="PKR"),
    Instrument(symbol="AAPL", name="Apple", asset_class="equity", market="US", quote_currency="USD"),
    Instrument(symbol="BTCUSDT", name="Bitcoin / Tether", asset_class="crypto", market="BINANCE", quote_currency="USDT"),
    Instrument(symbol="ETHUSDT", name="Ether / Tether", asset_class="crypto", market="BINANCE", quote_currency="USDT"),
    Instrument(symbol="XAUUSD", name="Gold / US Dollar", asset_class="metal", market="PROVIDER_DEPENDENT", quote_currency="USD"),
    Instrument(symbol="EURUSD", name="Euro / US Dollar", asset_class="fx", market="FX", quote_currency="USD"),
]

@router.get("/instruments", response_model=list[Instrument])
def list_instruments():
    return INSTRUMENTS
