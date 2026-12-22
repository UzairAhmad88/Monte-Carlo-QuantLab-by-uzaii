# Phase 2, Step 2.3 — Discovery Audit (CSV Market Data Provider)

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Repository Findings
- **Existing CSV parser / adapter implementations:** **0** found across `src/` and `tests/`.
- **Existing reusable foundation (Steps 2.1 & 2.2):**
  - `src/quantlab/schemas/` — `DataOrigin.USER_CSV`, `TemporalClass`, `Frequency`, `BarLabelConvention`, `BarConventionStatus`, `VolumeStatus`, `QualitySeverity`, `ValidationOutcome`, `DataImportJob`, `ProvenanceRecord`, `validate_classification_invariants()`.
  - `src/quantlab/market_data/providers/base.py` — `BaseDataProvider`, `ProviderCapabilities`, `SymbolMapping`, `RawBarRecord`, `HistoricalOhlcvAcquisitionResult`, `freeze_json_value()`, `to_json_compatible()`, `serialize_canonical_json()`, `resolve_explicit_metadata()`, `check_production_entitlement()`.
  - `src/quantlab/market_data/providers/errors.py` — `ProviderError` hierarchy (`MalformedResponseError`, `InvalidSourceMetadataError`, `EntitlementRestrictedError`, etc.).
- **Unchanged strict Phase 1 validator:** `src/quantlab/market_data/normalization/ohlcv.py` (`validate_ohlcv()`). Must remain unmodified; bare date-only strings remain rejected there (routed to separate `daily.py` in Step 2.5).
- **Persistence / API boundaries:** No SQLAlchemy models, Alembic migrations, or CSV upload API endpoints exist yet (deferred to Steps 2.6 & 2.7).
- **Import boundaries (`.importlinter`):** `quantlab.market_data` may import `quantlab.schemas` and stdlib (`csv`, `hashlib`, `io`, `codecs`, `decimal`, `unicodedata`, `re`). Must NOT import `quantlab.api`, `quantlab.engine`, `quantlab.analytics`, DB, or web packages. Zero new dependencies required.

## 2. Gaps Identified
1. No `CsvMarketDataProvider` implementing `BaseDataProvider`.
2. No `CsvColumnMapping`, `CsvParseOptions`, `CsvRightsAttestation`, or `CsvAcquisitionRequest` DTOs.
3. No bounded UTF-8/BOM decoding, delimiter detection/validation, header normalization, or CSV-injection safeguard helper.
4. No deterministic SHA-256 content hashing for raw CSV bytes.
5. No structured user-rights attestation validation prior to acquisition (`ADR-008`).
6. No test suite for adversarial, malformed, date-only, or nullable-volume CSV inputs.
