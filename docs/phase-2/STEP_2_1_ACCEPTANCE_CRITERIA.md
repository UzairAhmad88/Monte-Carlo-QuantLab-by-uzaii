# Phase 2, Step 2.1 — Measurable Acceptance Criteria

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
>
> All criteria below are **NOT YET EVALUATED**. Writing a criterion does not satisfy it. Each criterion will be verified only after explicit owner authorization of Step 2.1 implementation.

---

## 1. Functional Acceptance (`S2.1-FUNC-*`)

| ID | Requirement | Verification Method | Expected Result | Evidence Required |
|---|---|---|---|---|
| `S2.1-FUNC-01` | All 14 canonical entities from `PHASE_2_DATA_MODEL_SPECIFICATION.md` (`Exchange`, `Market`, `Instrument`, `DataProvider`, `DataSource`, `Dataset`, `OhlcvObservation`, `HistoricalTimeSeries`, `CurrencyPair`, `FxRate`, `DataImportJob`, `ValidationResult`, `DataQualityIssue`, `ProvenanceRecord`) are defined as Pydantic v2 models in `quantlab.schemas`. | Code inspection + unit tests importing each model from `quantlab.schemas`. | All 14 classes import cleanly and instantiate with valid payloads. | Module export list + passing unit test output. |
| `S2.1-FUNC-02` | Required canonical enums (`data_origin`, `temporal_class`, `availability`, `licence_status`, `bar_label_convention`, `bar_convention_status`, `adjustment_method`, `frequency`, `volume_status`, `import_job_status`, `validation_outcome`, `quality_severity`) accept only documented values. | Parameterized unit tests for valid and invalid enum values. | All valid values accepted; unknown strings raise `ValidationError`. | Passing `pytest` output for enum tests. |
| `S2.1-FUNC-03` | Existing `Instrument` instantiation with the original 8 fields (`symbol`, `name`, `asset_class`, `market`, `quote_currency`, `exchange_timezone`, `calendar_id`, `provider_symbol`) remains backward-compatible with `src/quantlab/api/routes/instruments.py` and `tests/integration/test_api.py`. | Existing `test_api.py` + dedicated backward-compatibility unit test. | `/api/v1/instruments` returns `200` and includes `PSO`; no existing caller breaks. | Passing `pytest` output including `test_api.py`. |
| `S2.1-FUNC-04` | `FxRate` enforces `rate > 0` finite (`quote_currency / base_currency`) and omits `max_staleness_hours`. `CurrencyPair` rejects identical `base_currency` and `quote_currency`. | Unit tests on `CurrencyPair` and `FxRate`. | Identical pair rejected; negative/zero/non-finite rate rejected; `max_staleness_hours` absent. | Passing `pytest` output + model field inspection. |

---

## 2. Architecture Acceptance (`S2.1-ARCH-*`)

| ID | Requirement | Verification Method | Expected Result | Evidence Required |
|---|---|---|---|---|
| `S2.1-ARCH-01` | `quantlab.schemas` remains a pure leaf package: zero imports of `quantlab.api`, `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, web frameworks, ORM/DB packages, `pandas`, `numpy`, or `scipy`. | `uv run --frozen --extra dev lint-imports` (`schemas_is_leaf`). | `11 contracts kept, 0 broken`. | Complete `lint-imports` output. |
| `S2.1-ARCH-02` | `tests/unit/test_schemas.py` stays zero-infrastructure (no API, HTTP, SQLAlchemy, Alembic, or psycopg imports). | `uv run --frozen --extra dev lint-imports` (`unit_tests_isolation`). | Contract kept (`0` broken). | Complete `lint-imports` output. |
| `S2.1-ARCH-03` | Scope boundaries respected: no SQLAlchemy models, migrations, triggers, repos, adapters, normalizer edits, `ohlcv.py` edits, `session.py` edits, or route edits. | `git diff --stat` and changed-file inventory. | Only `src/quantlab/schemas/*` and `tests/unit/test_schemas.py` (plus Step 2.1 docs if requested) modified/created. | Exact `git status` and `git diff --stat`. |
| `S2.1-ARCH-04` | `ADR-006`, `ADR-008`, `ADR-010`, `ADR-016`, `ADR-018` architectural invariants are faithfully represented in schema field semantics (e.g., `USDT != USD`, `source_timestamp` separate from `ts_utc`, `bar_label_convention` separate from `source_timezone`). | Review checklist against each ADR. | No contradiction introduced in any schema model. | Review notes referencing exact schema lines. |

---

## 3. Data-Integrity Acceptance (`S2.1-DATA-*`)

| ID | Requirement | Verification Method | Expected Result | Evidence Required |
|---|---|---|---|---|
| `S2.1-DATA-01` | Orthogonal identity fields: `is_synthetic == (data_origin == "synthetic")`; `temporal_class == "not_applicable"` iff `is_synthetic=True`. | Unit tests for all invalid combinations. | All mismatched combinations raise `ValidationError`. | Passing `pytest` output. |
| `S2.1-DATA-02` | Prices (`open`, `high`, `low`, `close`) and `FxRate.rate` use `Decimal`, strictly positive (`> 0`), and finite (reject `0`, negatives, `NaN`, `Infinity`, `-Infinity`, complex/non-numeric strings). **Bar-geometry violations (e.g., `high < low`) remain representable in `OhlcvObservation` for Step 2.5 quarantine/rejection** *(strict Phase 1 `validate_ohlcv()` remains unchanged)*. | Parameterized unit tests. | Invalid types/non-positive/non-finite rejected with `ValidationError`; positive finite row with `high < low` constructs cleanly in `OhlcvObservation` so Step 2.5 can record its `DataQualityIssue`. | Passing `pytest` output. |
| `S2.1-DATA-03` | Nullable `volume` (`Decimal | None`, finite `>= 0` when present) is consistent with `volume_status` (`present`, `zero`, `declared_null`, `missing_upstream`). | Unit tests across all 4 valid states and mismatched states. | Mismatches (e.g., `volume=None` with `volume_status="present"`, `volume=0` with `present`, `volume=-1`) rejected. | Passing `pytest` output. |
| `S2.1-DATA-04` | Timezone & timestamp invariants: declared IANA timezones validated via `zoneinfo`; `source_timestamp` preserved as raw verbatim `str`; `ts_utc` must be UTC-aware when non-null and may be `None` when daily bar convention is unconfirmed. | Unit tests with valid IANA tz, invalid tz, aware UTC `ts_utc`, naive `ts_utc`, and `ts_utc=None`. | Invalid tz and naive `ts_utc` rejected; raw `source_timestamp` preserved verbatim without reformatting. | Passing `pytest` output. |
| `S2.1-DATA-05` | Immutable/append-only Pydantic models (`Dataset`, `OhlcvObservation`, `DataQualityIssue`, `ProvenanceRecord`, `ValidationResult`) use `frozen=True` so accidental in-memory mutation raises `ValidationError`. | Unit tests attempting attribute reassignment. | Assignment raises `ValidationError`. | Passing `pytest` output. |
| `S2.1-DATA-06` | `content_hash` validates as 64-character hex SHA-256; `source_row_number >= 1`; `version_number >= 1`. | Unit tests for boundary/malformed values. | Malformed hashes and `< 1` values rejected. | Passing `pytest` output. |

---

## 4. Security Acceptance (`S2.1-SEC-*`)

| ID | Requirement | Verification Method | Expected Result | Evidence Required |
|---|---|---|---|---|
| `S2.1-SEC-01` | Rights attestation fields on `ProvenanceRecord` are explicitly documented as user assertions, NOT commercial redistribution licences (`ADR-008`). | Code/docstring inspection. | Clear docstrings/field descriptions distinguishing attestation from licence. | Cited lines from `market_data.py`. |
| `S2.1-SEC-02` | No secrets, credentials, `.env` loading, or `pydantic-settings` introduced into `quantlab.schemas`. | Code inspection + `lint-imports`. | Zero secret-handling or env-loading code in `quantlab.schemas`. | `lint-imports` + diff inspection. |
| `S2.1-SEC-03` | No new dependencies or lockfile modifications. | SHA-256 check on `uv.lock` and `apps/web/package-lock.json`. | Hashes unchanged from baseline (`uv.lock`: `33722549...CF526B`; `package-lock.json`: `E0EEE951...DB905`). | Fresh SHA-256 output. |

---

## 5. Test Acceptance (`S2.1-TEST-*`)

| ID | Requirement | Verification Method | Expected Result | Evidence Required |
|---|---|---|---|---|
| `S2.1-TEST-01` | Full backend suite passes with all 140 existing Phase 1 tests preserved plus all new `tests/unit/test_schemas.py` tests. | `uv run --frozen --extra dev pytest -v` | `0` failed; test count strictly `> 140`. | Complete pytest summary line. |
| `S2.1-TEST-02` | Isolated tests do not rely on `.env` or live database (`SEC-F01` / `SEC-F03`). | Run `pytest tests/unit/test_schemas.py -v` and verify zero DB/env imports. | Passes standalone with zero infrastructure. | `pytest` output + `lint-imports`. |

---

## 6. Documentation Acceptance (`S2.1-DOC-*`)

| ID | Requirement | Verification Method | Expected Result | Evidence Required |
|---|---|---|---|---|
| `S2.1-DOC-01` | Step 2.1 implementation, validation, and audit notes accurately record exact changed files, test counts, `lint-imports` output, and any deferred items (e.g., `routes/instruments.py` ADR-006 alignment in Step 2.7). | Document review against actual commands and diffs. | Zero unsupported claims; exact counts match command outputs. | Links to Step 2.1 validation/audit reports. |
