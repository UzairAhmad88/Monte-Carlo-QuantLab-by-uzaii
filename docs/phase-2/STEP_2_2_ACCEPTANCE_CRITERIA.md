# Phase 2, Step 2.2 — Acceptance Criteria

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
>
> All criteria below are **NOT YET EVALUATED**.

| ID | Category | Requirement | Verification Method | Expected Result |
|---|---|---|---|---|
| `S2.2-AC-01` | Contract completeness | `BaseDataProvider`, `HistoricalBarFetcher`, `ProviderCapabilities`, `SymbolMapping`, `HistoricalOhlcvRequest`, `RawBarRecord`, `HistoricalOhlcvAcquisitionResult` defined and exported | Code inspection + unit tests | All contracts import cleanly and instantiate with valid payloads |
| `S2.2-AC-02` | Capability split | CSV/synthetic sources are NOT forced to implement remote `fetch_historical_ohlcv()` | Contract test with dummy upload/synthetic providers | Subclasses of `BaseDataProvider` satisfy contract without remote fetch method |
| `S2.2-AC-03` | Provider independence | Zero provider-specific DTOs leak into `quantlab.engine` or canonical `OhlcvObservation` | `lint-imports` + code review | `market_data_isolation` & `engine_isolation` KEPT |
| `S2.2-AC-04` | Instrument mapping | Explicit `SymbolMapping` DTO maps provider symbol to canonical `instrument_id`/`symbol`; unmapped symbol raises `UnsupportedInstrumentError` | Unit tests | No implicit/fuzzy symbol mapping |
| `S2.2-AC-05` | Deep immutability, strict JSON, serialization & timestamps | `payload`/`source_metadata` recursively frozen (`MappingProxyType`/`tuple`); nested `NaN`/`Inf`/`-Inf` floats and non-JSON values fail with `MalformedResponseError`; numeric strings preserved verbatim; `to_json_compatible` yields deterministic JSON (`sort_keys=True, allow_nan=False`) without mutating record; verbatim `source_timestamp` preserved separately from `source_timezone`/offset/`ts_utc`/calendar | Unit tests | Nested mutation raises `TypeError`; non-finite/non-JSON raises `MalformedResponseError`; JSON output deterministic and non-mutating |
| `S2.2-AC-06` | Classification invariants | `HistoricalOhlcvAcquisitionResult` reuses public `validate_classification_invariants` from `quantlab.schemas` (zero duplication) | Code inspection + parameterized unit tests | Contradictions raise `ValidationError`; single source of truth |
| `S2.2-AC-07` | Error / retry hierarchy | All 10 typed `ProviderError` subclasses expose exact `error_code`, `retryable` flag, and secret-free messages; `DataUnavailableError` strictly non-retryable | Unit tests | Retryable (`RATE_LIMITED`, `NETWORK_TIMEOUT`, `PROVIDER_UNAVAILABLE`) vs non-retryable exact |
| `S2.2-AC-08` | Licensing vs. capability | Technical capability flags remain separate from commercial entitlement; `internal_only` / `pending` provider in prod mode fails closed with `EntitlementRestrictedError` (no silent fallback) | Unit test with dummy restricted provider | Raises `EntitlementRestrictedError(retryable=False)` even when `supports_historical_fetch=True` |
| `S2.2-AC-09` | Test isolation | All Step 2.2 tests run offline with zero DB/network/API/`.env` | `pytest tests/unit/test_provider_contracts.py -v` | Passes zero-infrastructure |
| `S2.2-AC-10` | Import boundaries | All `11` `.importlinter` contracts intact | `uv run --frozen --extra dev lint-imports` | `11 kept, 0 broken` |
| `S2.2-AC-11` | Regression & scope | All `190` existing tests + new Step 2.2 tests pass; `ohlcv.py`, `api/`, deps, lockfiles unchanged; `schemas/` change limited to public export of `validate_classification_invariants` | `pytest -q`, `git status`, SHA-256 check | `0` failures; lockfiles unchanged |
| `S2.2-AC-12` | Six-stage alignment | Contract cleanly stops at Stage 1 → Stage 2 (`ADR-016`) without performing normalization, validation, or DB writes | Architecture review | Zero DB/normalization/quality code in `providers/` |
