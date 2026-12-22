# Phase 2, Step 2.2 — Test Strategy

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Test Isolation Policy
- All Step 2.2 tests are **zero-infrastructure unit/contract tests** in `tests/unit/test_provider_contracts.py`.
- **Zero live network calls**, **zero external provider access**, **zero database**, **zero `.env` dependency** (`SEC-F01`), **zero API imports** (`unit_tests_isolation`).

## 2. Test Categories
| Category | What Is Verified |
|---|---|
| **Contract completeness** | `BaseDataProvider` and `HistoricalBarFetcher` enforce required identity/capability/fetch signatures without forcing remote fetch methods on CSV/synthetic sources. |
| **DTO validation** | `ProviderCapabilities`, `SymbolMapping`, `HistoricalOhlcvRequest`, `RawBarRecord`, and `HistoricalOhlcvAcquisitionResult` accept valid payloads and reject invalid types, naive/`non-UTC` datetimes, `end_utc <= start_utc`, invalid IANA timezones, and `source_row_number < 1`. |
| **Classification invariants** | Orthogonal `(data_origin, temporal_class, is_synthetic)` consistency enforced on `HistoricalOhlcvAcquisitionResult`; `source_timezone=None` preserved (never silently converted to UTC). |
| **Deep immutability, strict JSON & malformed policy** | Nested dict/list mutation attempts on `RawBarRecord.payload` and `source_metadata` raise `TypeError`; nested `float('nan')`, `float('inf')`, `float('-inf')`, and non-JSON-serializable values raise `MalformedResponseError`; numeric strings (`"100.50"`, `"NaN"`) remain preserved verbatim; `to_json_compatible` produces deterministic JSON (`allow_nan=False`) without mutating frozen records; representable bad-price/`high < low` raw records remain preserved untouched |
| **Error & retry matrix** | Every error class sets exact `error_code`, `retryable` boolean, optional `retry_after_seconds` on `RateLimitError`, and safe string representation without secret leakage. |
| **Licensing safeguard** | Attempting to run a `pending`/`internal_only` dummy provider in production mode raises `EntitlementRestrictedError` (non-retryable) with no silent fallback to synthetic data. |
| **Dummy in-memory adapter conformance** | A test-only fake adapter validates the full contract end-to-end (explicitly marked `data_origin="synthetic"` in test fixtures, never exposed as real market data). |
| **Import boundaries** | `uv run --frozen --extra dev lint-imports` verifies `market_data_isolation`, `schemas_is_leaf`, and `unit_tests_isolation` remain `KEPT`. |

## 3. Regression Gate
- All `190` existing tests (140 Phase 1 + 50 Step 2.1) must continue passing with `0` failures.
- All `11` `.importlinter` contracts must remain kept (`0` broken).
