# Phase 2, Step 2.6 — Discovery Audit

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Purpose
Establish the verified repository baseline before designing Step 2.6 persistence, database integrity, Alembic migrations, and lazy SQLAlchemy engine initialization (`SEC-F03`).

## 2. Actual Repository Inventory

| Area | Path | Current State |
|---|---|---|
| Dependencies | `pyproject.toml` | `sqlalchemy>=2.0`, `psycopg[binary]>=3.2`, `alembic>=1.13`, `pydantic>=2.8`, `pydantic-settings>=2.4` already declared and locked in `uv.lock`. **No new dependencies required.** |
| Database package | `src/quantlab/api/db/__init__.py`, `src/quantlab/api/db/session.py` | Only 14-line `session.py`. **No ORM models, no base metadata, no repositories, no unit-of-work.** |
| Engine init (`SEC-F03`) | `src/quantlab/api/db/session.py:13-14` | **Defect confirmed:** `engine = create_engine(_get_database_url(), pool_pre_ping=True)` and `SessionLocal = sessionmaker(...)` execute eagerly at module import time. |
| Config | `src/quantlab/api/core/config.py` | `Settings.database_url: SecretStr \| None` with dev default (`postgresql+psycopg://quantlab:quantlab_dev_password@localhost:5432/quantlab`), test default (`sqlite:///:memory:`), strict production validation (rejects SQLite & dev password). |
| Alembic | Repository root | **Absent.** No `alembic.ini`, no `alembic/` directory, no migration head. (`alembic.exe` is installed in `.venv`.) |
| Local Postgres | `docker-compose.yml` | `postgres:16` service (`quantlab` DB/user/dev password on port `5432`, healthcheck via `pg_isready`). |
| Import boundaries | `.importlinter` | 11/11 contracts kept. `api_db_isolation` permits `quantlab.api.db` to import `quantlab.api.core` and `quantlab.schemas` only. `market_data`, `engine`, `analytics`, `schemas`, and `tests.unit` cannot import `sqlalchemy`/`alembic`/`psycopg`. |
| API routes | `src/quantlab/api/routes/{health,instruments}.py` | `/health` returns static `{"status": "ok"}`; `/api/v1/instruments` returns in-memory `INSTRUMENTS` list. Neither touches DB yet. |
| Integration tests | `tests/integration/{test_api,test_config_security}.py` | Zero DB or PostgreSQL integration tests exist today. |
| Infra docs | `infrastructure/database/README.md` | Placeholder README only. |

## 3. Accepted Upstream Components (Must Remain Unchanged)
- **Step 2.1 (`src/quantlab/schemas/`):** `enums.py`, `instruments.py`, `market_data.py` — 12 enums and 12 Pydantic domain models (`Exchange`, `Market`, `Instrument`, `DataProvider`, `DataSource`, `Dataset`, `OhlcvObservation`, `HistoricalTimeSeries`, `CurrencyPair`, `FxRate`, `DataImportJob`, `ValidationResult`, `DataQualityIssue`, `ProvenanceRecord`).
- **Step 2.2 (`src/quantlab/market_data/providers/base.py`, `errors.py`):** Capability-split contracts, `HistoricalOhlcvAcquisitionResult`, `RawBarRecord`, `check_production_entitlement()`, `resolve_explicit_metadata()`, strict JSON freezing.
- **Step 2.3 (`csv_provider.py`):** Pre-BOM SHA-256, raw payload & unmapped column preservation, strict `PERMITTED_ATTESTATION_SCOPES`.
- **Step 2.4 (`synthetic_provider.py`):** Deterministic `PCG64`, `is_synthetic=True`, `volume=None` (`DECLARED_NULL`), `LicenceStatus.NOT_REQUIRED`.
- **Step 2.5 (`normalization/`):** `decimal_parser.py`, `timestamps.py`, `daily.py`, `quality_validator.py`, `service.py` (`NormalizationAndValidationReport`, `EligibilityDecision`, `_is_verified_uniform_utc_synthetic`). Phase 1 `ohlcv.py` strictly unchanged.

## 4. Key Gaps & Conflicts Identified
1. **No persistence layer exists:** Zero ORM models, repositories, or Alembic migrations.
2. **Eager engine creation (`SEC-F03`):** Importing `quantlab.api.db.session` immediately calls `create_engine()`.
3. **Report-to-table metadata gap:** `NormalizationAndValidationReport` carries fields **not** on `schemas.ValidationResult`: `informational_count`, `issues_truncated`, `total_issue_count`, `accepted_count`, `warning_count`, `quarantined_count`, `rejected_count`, `effective_bar_convention_status`, and `normalization_version`. Also, `NormalizedObservationRecord` carries per-row `disposition` (`accepted`/`warning`/`quarantined`/`rejected`) and `issue_codes`. Step 2.6 must persist these without losing data (see `OD-2.6-07`).
4. **Decimal precision mismatch risk:** `decimal_parser.py` accepts up to `28` significant digits, `scale <= 18`, `exponent in [-18, +18]`, which cannot fit in naive `NUMERIC(28, 18)` (see `OD-2.6-04`).
5. **Uniqueness conflict risk:** `PHASE_2_DATA_MODEL_SPECIFICATION.md` sketches `UNIQUE(dataset_id, ts_utc)` and `UNIQUE(dataset_id, session_date)`, which would block storing quarantined datasets containing duplicate timestamps or conflicting duplicate rows! See `OD-2.6-05`.
6. **Single-role `docker-compose.yml`:** Local Postgres uses a single `quantlab` superuser role; it does not yet separate migration/owner role from least-privilege app role (see `OD-2.6-01`).
7. **Deferred security finding `SEC-F02`:** `TrustedHostMiddleware` strips port numbers; port enforcement remains deferred to Phase 15 ingress/reverse-proxy controls and is **distinct** from `SEC-F03`.

## 5. What Must Remain Untouched
- `src/quantlab/market_data/normalization/ohlcv.py` (Phase 1 validator)
- Steps 2.1–2.5 modules and tests
- Accepted ADRs (`ADR-006`, `ADR-007`, `ADR-008`, `ADR-010`, `ADR-014`, `ADR-016`, `ADR-018`)
- `pyproject.toml`, `uv.lock`, `apps/web/package-lock.json`
- Phase 1 closure docs (`PHASE_1_FINAL_CLOSURE_AUDIT.md`, `PHASE_1_EXIT_CRITERIA.md`)
