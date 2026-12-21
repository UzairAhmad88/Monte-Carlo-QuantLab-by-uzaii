from typing import Literal
from pydantic import BaseModel, Field

class Instrument(BaseModel):
    symbol: str = Field(min_length=1, max_length=32)
    name: str
    asset_class: Literal["equity", "crypto", "metal", "fx", "index", "fund"]
    market: str
    quote_currency: str
    exchange_timezone: str | None = None
    calendar_id: str | None = None
    provider_symbol: str | None = None
