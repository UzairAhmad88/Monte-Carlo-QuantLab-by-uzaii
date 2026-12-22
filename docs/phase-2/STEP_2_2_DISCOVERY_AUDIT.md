# Phase 2, Step 2.2 — Discovery Audit

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Repository State Inspected
- **Existing provider file:** `src/quantlab/market_data/providers/base.py` (9 lines total).
- **Empty package markers:** `src/quantlab/market_data/__init__.py` and `src/quantlab/market_data/providers/__init__.py`.
- **Implementations / callers found:** `0` implementations and `0` imports of `MarketDataProvider` anywhere in `src/` or `tests/`.
- **Accepted Step 2.1 foundation:** `src/quantlab/schemas/{enums,instruments,market_data,__init__}.py` (14 canonical entities, 12 enums, zero infrastructure dependencies).
- **Unchanged strict normalizer:** `src/quantlab/market_data/normalization/ohlcv.py` (strict Phase 1 `validate_ohlcv()`).
- **Import boundaries (`.importlinter`):** `market_data_isolation` forbids `quantlab.api`, `quantlab.engine`, `quantlab.analytics`, `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, and `pydantic_settings`. `quantlab.schemas` is permitted.
- **Starter instruments route:** `src/quantlab/api/routes/instruments.py` still returns 9 hard-coded instruments (including `AAPL`, `EURUSD`, and `XAUUSD` labeled `PROVIDER_DEPENDENT`) — tracked for **Step 2.7**.

## 2. Existing `MarketDataProvider` Interface (Verbatim)
```python
from abc import ABC, abstractmethod
import pandas as pd

class MarketDataProvider(ABC):
    @abstractmethod
    def fetch_ohlcv(self, provider_symbol: str, start: str, end: str,
                    interval: str) -> pd.DataFrame:
        """Return timestamp, open, high, low, close, volume columns."""
        raise NotImplementedError
```

## 3. Limitations of the Existing Interface
1. **Forces `pd.DataFrame` return:** Couples acquisition directly to normalized tabular pandas frames and discards raw source payloads, verbatim `source_timestamp`, and provider metadata.
2. **Untyped string parameters:** `start`, `end`, and `interval` are raw `str` values with no UTC-awareness, timezone, or canonical `Frequency` enum enforcement.
3. **No orthogonal classification metadata:** Cannot carry `data_origin`, `temporal_class`, `is_synthetic`, `bar_label_convention`, `bar_convention_status`, or `declares_no_volume`.
4. **No capability discovery or availability check:** Cannot declare supported instruments, supported frequencies, pagination limits, or whether the provider is licensed/enabled (`ADR-008`).
5. **No typed error / retry hierarchy:** Callers cannot distinguish rate limits (retryable) from auth/entitlement/unsupported-symbol failures (non-retryable).
6. **No explicit instrument mapping hook:** Provider symbols are passed as bare strings with no canonical `Instrument` mapping contract.
7. **Over-constrains non-fetch sources:** CSV uploads and synthetic generators do not naturally behave like remote HTTP `fetch_ohlcv(start, end)` feeds.

## 4. Compatibility & Constraints
- Replacing/extending `MarketDataProvider` breaks **zero** existing callers (`0` usages in `src/` or `tests/`).
- No new dependencies are required (`pydantic` and Python 3.12 stdlib suffice; zero HTTP client added in Step 2.2).
- All 5 Phase 2 gating ADRs (`ADR-006`, `ADR-008`, `ADR-010`, `ADR-016`, `ADR-018`) and `ADR-003` remain fully preserved.
