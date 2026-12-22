# Phase 2, Step 2.1 — Implementation Plan: Canonical Domain Models & Pydantic Schemas

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
>
> All five Phase 2 gating ADRs (`ADR-006`, `ADR-008`, `ADR-010`, `ADR-016`, `ADR-018`) are `Accepted` (`2026-12-22`). This document proposes the Step 2.1 implementation plan for owner review only. It does **not** authorize implementation.

---

## 1. Objective & Boundaries

### Objective
Implement the pure, leaf-level, provider-independent Pydantic v2 canonical domain models and enums for the 14 Phase 2 market-data entities inside `quantlab.schemas`, matching `docs/phase-2/PHASE_2_DATA_MODEL_SPECIFICATION.md` and `P2-AC-01a`, with comprehensive zero-infrastructure unit tests in `tests/unit/test_schemas.py`.

### Strictly In Scope (Step 2.1)
- Canonical enums for origin, temporal classification, availability, bar-label/convention status, volume status, validation severity/outcome, import-job status, adjustment method, frequency, and licensing status.
- Pure Pydantic v2 models for all **14** canonical entities:
  1. `Exchange`
  2. `Market`
  3. `Instrument` (backward-compatible extension of existing `src/quantlab/schemas/instruments.py`)
  4. `DataProvider`
  5. `DataSource`
  6. `Dataset` (immutable Pydantic `frozen=True` model)
  7. `OhlcvObservation` (immutable `frozen=True` model)
  8. `HistoricalTimeSeries` (derived read-only logical DTO)
  9. `CurrencyPair`
  10. `FxRate`
  11. `DataImportJob` (controlled-mutable lifecycle status model; write-once `dataset_id` contract documented and validated at domain level where applicable)
  12. `ValidationResult` (append-only summary record DTO)
  13. `DataQualityIssue` (immutable finding record DTO)
  14. `ProvenanceRecord` (immutable lineage & rights-attestation DTO)
- Domain-level invariants:
  - `is_synthetic == (data_origin == "synthetic")`; when `is_synthetic=True`, `temporal_class` MUST be `"not_applicable"`; when `is_synthetic=False`, `temporal_class` MUST be one of `historical | delayed | live`.
  - Quote currency preservation (`USDT != USD`, `ADR-004`); non-empty normalized uppercase ISO/crypto codes; `CurrencyPair.base_currency != CurrencyPair.quote_currency`.
  - OHLC prices strictly positive (`> 0`) and finite (`Decimal`, rejecting `NaN`, `Infinity`, `-Infinity`, `<= 0`, and non-numeric/complex inputs). **OHLCV bar-geometry checks (`high >= max(open, close, low)`, `low <= min(open, close, high)`) are intentionally NOT enforced in `OhlcvObservation` schema validation** — see §2a below.
  - Nullable `volume` (`Decimal | None`, `>= 0` when present, finite) paired with explicit `volume_status` (`present | zero | declared_null | missing_upstream`) and consistency checks (e.g., `volume is None` iff `volume_status in {declared_null, missing_upstream}`; `volume == 0` iff `volume_status == zero`; `volume > 0` iff `volume_status == present`).
  - Timezone validation via stdlib `zoneinfo.ZoneInfo` for declared IANA `source_timezone` / `exchange_timezone`.
  - `source_timestamp` preserved as raw verbatim `str` separately from `ts_utc: datetime | None` (UTC-aware when present).
  - `source_row_number >= 1`; `version_number >= 1`; `content_hash` 64-hex SHA-256 format.
  - `FxRate.rate > 0` finite (`rate = units of quote_currency per 1 unit of base_currency`); no `max_staleness_hours` field on `FxRate`.
  - Rights attestation fields (`rights_attested_at`, `rights_attestation_scope`, `rights_attestation_actor`, `rights_attestation_note`) clearly typed as attestation metadata, never commercial licence grants (`ADR-008`).
- **Derived `data_kind` compatibility helper** *(pending owner confirmation — see Readiness Assessment §2 Item 1)*: **not** stored as a redundant persisted column; if approved, exposed as a computed read-only helper/property preserving `ADR-003` (`"synthetic"` iff `is_synthetic=True`; never inferring `data_origin` or `temporal_class` from `is_synthetic=False`).

### §2a. Schema Validation vs. Data-Quality Validation Boundary (OHLCV Geometry)

| Concern | Enforced Where? | Rationale |
|---|---|---|
| Structural types, required fields, valid enums, `source_timestamp` non-empty string, `source_row_number >= 1` | **Step 2.1 `quantlab.schemas` (`OhlcvObservation`)** | Prevents malformed / unrepresentable payloads in memory. |
| Safe numeric representability (`Decimal`, finite, `open/high/low/close > 0`, `volume >= 0` when non-null, `volume_status` consistency) | **Step 2.1 `quantlab.schemas`** | Protects against `NaN`, `Infinity`, negative prices, complex numbers, and silent numeric coercion. |
| `is_synthetic == (data_origin == "synthetic")`, `temporal_class` compatibility, UTC-aware `ts_utc` | **Step 2.1 `quantlab.schemas`** | Core `ADR-003`/`ADR-016` domain invariants. |
| **Bar-geometry checks (`high < low`, `high < max(open, close)`, `low > min(open, close)`)** | **Step 2.5 Data Quality Validation** *(and existing strict Phase 1 `validate_ohlcv()` in `ohlcv.py:375-379`, unchanged)* | Allows questionable raw observations to remain representable as immutable diagnostic records, flagged as `DataQualityIssue`, quarantined/rejected per policy, and blocked from `analytical_eligible=True`. |
| Duplicate timestamps, out-of-order timestamps, missing calendar sessions, unconfirmed daily-bar conventions | **Step 2.5 Data Quality Validation** | Cross-row / dataset-level quality rules per `ADR-016` Stage 4. |

*Consistency check:* `src/quantlab/market_data/normalization/ohlcv.py:375-379` continues to reject `high < max(open, close, low)` and `low > min(open, close, high)` in the strict Phase 1 function (`validate_ohlcv`), which remains **unchanged**. Step 2.1's `OhlcvObservation` schema handles canonical representability *before* Step 2.5 validation decides quarantine/rejection.
- Re-exports in `src/quantlab/schemas/__init__.py` (optional minimal public surface).
- Zero-infrastructure unit tests in `tests/unit/test_schemas.py`.

### Strictly Out of Scope (NOT Step 2.1)
- SQLAlchemy ORM models, Alembic migrations, PostgreSQL triggers, revoked grants, or repository classes → **Step 2.6**.
- Lazy SQLAlchemy engine refactor (`SEC-F03`) → **Step 2.6**.
- `MarketDataProvider` ABC changes or typed adapter errors → **Step 2.2**.
- CSV parser / mapping / ingestion service → **Step 2.3**.
- Synthetic GBM fixture generator → **Step 2.4**.
- `daily.py` date-only normalizer or Data Quality Validation service → **Step 2.5**.
- Modifying `src/quantlab/market_data/normalization/ohlcv.py` → **MUST remain unchanged**.
- Modifying API routes (including `src/quantlab/api/routes/instruments.py`), `API_BIND_HOST` launcher, or cursor pagination endpoints → **Step 2.7**.
- FX CSV import/query endpoints → **Step 2.8**.
- Dependency changes, `uv.lock` edits, `.importlinter` edits, or CI changes.

---

## 2. Exact Deliverables (Future Implementation)

1. `src/quantlab/schemas/enums.py` *(new)* — pure `str, Enum` / `Literal` domain enums.
2. `src/quantlab/schemas/instruments.py` *(modified, backward-compatible)* — extend `Instrument` with optional/defaulted Phase 2 fields (`id`, `market_id`, `price_precision`, `tick_size`, `availability`) and add `Exchange`, `Market` models.
3. `src/quantlab/schemas/market_data.py` *(new)* — Pydantic v2 models for `DataProvider`, `DataSource`, `Dataset`, `OhlcvObservation`, `HistoricalTimeSeries`, `CurrencyPair`, `FxRate`, `DataImportJob`, `ValidationResult`, `DataQualityIssue`, `ProvenanceRecord`.
4. `src/quantlab/schemas/__init__.py` *(modified)* — concise public exports (avoiding any heavy or forbidden imports).
5. `tests/unit/test_schemas.py` *(new)* — thorough positive and negative schema invariant tests, zero-infrastructure.

---

## 3. Existing Code Reuse, Modifications & New Modules

| File | Action | Details |
|---|---|---|
| `src/quantlab/schemas/instruments.py` | **Modify (backward-compatible)** | Reuse existing 8 fields (`symbol`, `name`, `asset_class`, `market`, `quote_currency`, `exchange_timezone`, `calendar_id`, `provider_symbol`). Add optional/defaulted Phase 2 metadata (`id`, `market_id`, `price_precision`, `tick_size`, `availability`) so existing callers in `src/quantlab/api/routes/instruments.py` and `tests/integration/test_api.py` continue working untouched. |
| `src/quantlab/schemas/__init__.py` | **Modify** | Currently empty; export the canonical schema classes and enums. |
| `src/quantlab/schemas/enums.py` | **Create** | Pure stdlib `enum` definitions (`DataOrigin`, `TemporalClass`, `AvailabilityStatus`, `LicenceStatus`, `BarLabelConvention`, `BarConventionStatus`, `AdjustmentMethod`, `Frequency`, `VolumeStatus`, `ImportJobStatus`, `ValidationOutcome`, `QualitySeverity`). |
| `src/quantlab/schemas/market_data.py` | **Create** | Remaining 11 canonical entities (`DataProvider`, `DataSource`, `Dataset`, `OhlcvObservation`, `HistoricalTimeSeries`, `CurrencyPair`, `FxRate`, `DataImportJob`, `ValidationResult`, `DataQualityIssue`, `ProvenanceRecord`). |
| `tests/unit/test_schemas.py` | **Create** | Unit tests covering valid payloads, boundary values, and every invariant failure mode. |
| `src/quantlab/api/routes/instruments.py` | **Reuse untouched in Step 2.1** | Keep unchanged in Step 2.1; aligning `INSTRUMENTS` with `ADR-006` (`AAPL`/`EURUSD` gating, `XAUUSD` OTC spot label) is tracked as a roadmap gap for **Step 2.7** (see Readiness Assessment §4). |
| `src/quantlab/market_data/normalization/ohlcv.py` | **Reuse untouched** | Strict Phase 1 `validate_ohlcv()` must not be modified. |
| `src/quantlab/market_data/providers/base.py` | **Reuse untouched** | Deferred to Step 2.2. |
| `src/quantlab/api/db/session.py` | **Reuse untouched** | Lazy init (`SEC-F03`) deferred to Step 2.6. |

---

## 4. Import-Boundary & Dependency Compliance

`.importlinter` contract `schemas_is_leaf` forbids `quantlab.schemas` from importing:
- `quantlab.api`, `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`
- `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings`
- `pandas`, `numpy`, `scipy`

Step 2.1 uses **only** `pydantic` (already in `pyproject.toml`) and Python 3.12 stdlib (`datetime`, `decimal`, `enum`, `math`, `re`, `typing`, `uuid`, `zoneinfo`). Zero new dependencies or lockfile edits are needed.

`.importlinter` contract `unit_tests_isolation` forbids `tests.unit` from importing `quantlab.api`, `fastapi`, `starlette`, `sqlalchemy`, `alembic`, `psycopg`. `tests/unit/test_schemas.py` will import only `pytest`, stdlib, and `quantlab.schemas`.

---

## 5. Implementation Sequence (Once Authorized)

1. Confirm owner disposition of Readiness Assessment items (especially Item 1: `data_kind` compatibility approach).
2. Create `src/quantlab/schemas/enums.py`.
3. Extend `src/quantlab/schemas/instruments.py` backward-compatibly (`Exchange`, `Market`, extended `Instrument`).
4. Create `src/quantlab/schemas/market_data.py` with all 11 remaining canonical entities, `ConfigDict(frozen=True)` on immutable/append-only records, and `extra="forbid"` where appropriate.
5. Update `src/quantlab/schemas/__init__.py` exports.
6. Create `tests/unit/test_schemas.py` covering positive, negative, edge-case, immutability, timezone, `Decimal` precision, and `ADR-003`/`ADR-004`/`ADR-006`/`ADR-018` invariants.
7. Run verification:
   - `uv run --frozen --extra dev pytest -v`
   - `uv run --frozen --extra dev lint-imports`
   - Confirm API smoke checks still pass (`/health`, `/api/v1/instruments`).
   - Confirm `uv.lock` and `apps/web/package-lock.json` hashes are unchanged.

---

## 6. Risks & Rollback Considerations

| Risk | Mitigation |
|---|---|
| Breaking existing `/api/v1/instruments` response shape or `test_api.py` | Make newly added `Instrument` fields optional with safe defaults; verify `test_api.py` unmodified. |
| Float rounding drift in financial prices/rates | Use `Decimal` with explicit finiteness and positivity validators (no `float`-only representation for persisted prices/volumes/rates). |
| Over-constraining `Instrument` with premature DB UUID requirements | Allow `id: UUID | None = None` and `market_id: UUID | None = None` on the existing starter `Instrument` DTO until DB-backed records are wired in Step 2.6/2.7 (or separate `InstrumentCreate` / `InstrumentRecord` DTOs if preferred). |
| Ambiguity in `data_kind` vs `(data_origin, temporal_class, is_synthetic)` | Await owner confirmation of Readiness Assessment Item 1 before locking final field/property name. |
| Ambiguity in OHLC cross-field checks vs validation-stage quarantine (`ADR-016`) | **Resolved technical design (pending owner sign-off):** `OhlcvObservation` validates structural types, finiteness, and positive prices only; bar-geometry checks (`high < low`, etc.) run in Step 2.5 validation (and remain in unchanged Phase 1 `validate_ohlcv()`), so questionable raw observations stay representable and are quarantined/rejected without silent repair. |
| **Rollback** | Step 2.1 touches only `src/quantlab/schemas/` and `tests/unit/test_schemas.py` with zero DB/migration/dependency changes — rollback is a clean revert of those files. |

---

## 7. Test Strategy

- Zero-infrastructure unit tests in `tests/unit/test_schemas.py` (no DB, no HTTP, no `.env`).
- Cover every enum, every entity's minimal valid and full valid payloads, and every rejection case:
  - `is_synthetic` vs `data_origin` mismatch (`synthetic` + `False`, `user_csv` + `True`).
  - `temporal_class` mismatch (`synthetic` + `historical`, `user_csv` + `not_applicable`).
  - `CurrencyPair` identical base/quote rejected; `USDT` vs `USD` preserved distinct.
  - `Decimal` prices: `0`, `-1`, `NaN`, `Infinity`, `-Infinity`, complex/non-numeric strings rejected; valid positive decimals accepted.
  - `volume` + `volume_status` consistency across all 4 states (`present`, `zero`, `declared_null`, `missing_upstream`); negative/infinite/non-numeric rejected.
  - Timezone validation: valid IANA tz accepted, invalid tz rejected.
  - `ts_utc` timezone-awareness: naive `ts_utc` rejected; `ts_utc=None` accepted when `session_date` and `source_timestamp` are present (unconfirmed daily convention).
  - `content_hash` SHA-256 format validation.
  - Immutability (`ValidationError` on attribute reassignment for `frozen=True` models: `Dataset`, `OhlcvObservation`, `DataQualityIssue`, `ProvenanceRecord`, `ValidationResult`).
  - Existing `Instrument(...)` 8-arg instantiation compatibility.
- Regression: full `uv run --frozen --extra dev pytest -v` (existing 140 tests + new schema tests) and `uv run --frozen --extra dev lint-imports` (all 11 contracts kept).

---

## 8. Definition of Done

1. All 14 canonical entities and enums implemented in `quantlab.schemas` per `PHASE_2_DATA_MODEL_SPECIFICATION.md` and `P2-AC-01a`.
2. Zero violations of `.importlinter` (`11 kept, 0 broken`).
3. All existing 140 Phase 1 tests + all new `tests/unit/test_schemas.py` tests pass.
4. No changes to `ohlcv.py`, `providers/base.py`, `api/routes/instruments.py`, `api/db/session.py`, dependencies, lockfiles, or CI.
5. `STEP_2_1_ACCEPTANCE_CRITERIA.md` evidence checklist completed and independently reviewed.
