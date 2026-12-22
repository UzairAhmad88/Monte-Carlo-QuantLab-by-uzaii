# Phase 2, Step 2.6 — Repository & Service Design

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Proposed Module Layout (Respects `.importlinter`)

```text
src/quantlab/api/
├── db/                                  # Allowed imports: api.core, schemas ONLY
│   ├── __init__.py
│   ├── base.py                          # SQLAlchemy 2.x DeclarativeBase + naming convention
│   ├── session.py                       # Lazy engine/session factory (SEC-F03)
│   ├── models/                          # Typed Mapped[] ORM models
│   │   ├── __init__.py
│   │   ├── reference.py                 # Exchange, Market, Instrument, DataProvider, DataSource, CurrencyPair
│   │   ├── market_data.py               # Dataset, OhlcvObservation, FxRate
│   │   └── governance.py                # DataImportJob, ValidationResult, ValidationRunSummary, DataQualityIssue, ProvenanceRecord
│   ├── mappers.py                       # Explicit ORM <-> quantlab.schemas pure mappers
│   └── repositories/                    # SQLAlchemy 2.x repositories (NO hidden commits!)
│       ├── __init__.py
│       ├── reference_repo.py            # Exchanges, markets, instruments, providers, sources
│       ├── dataset_repo.py              # Immutable dataset & provenance writes + lookups
│       ├── observation_repo.py          # Chunked bulk inserts + raw/validated/eligible queries
│       ├── validation_repo.py           # Append-only validation results, summaries, issues
│       └── import_job_repo.py           # Job creation, conditional claim, guarded updates
└── services/                            # Allowed imports: api.core, api.db, schemas, market_data
    ├── market_data_persistence.py       # Unit-of-work orchestration (Tx 1 / Tx 2 / Tx 3)
    └── historical_retrieval.py          # 5-gate eligibility + raw/validated/eligible reads
```

## 2. Transaction Ownership & Repository Rules
- **Repositories NEVER call `session.commit()` or `session.rollback()`.** They operate strictly on the injected `Session` passed by the caller (`flush()` only when obtaining generated values or checking constraints within a transaction).
- **Services own transaction boundaries** via explicit `with session_factory() as session: with session.begin(): ...`.
- **No unnecessary abstraction layers:** Use focused concrete PostgreSQL/SQLAlchemy repository classes with clear docstrings rather than speculative generic `IRepository[T]` hierarchies.

## 3. Three Distinct Retrieval Modes (`historical_retrieval.py`)

| Retrieval Mode | Purpose | Filters Applied | Exposure |
|---|---|---|---|
| **Raw historical retrieval** | Inspection, audit, debugging | `dataset_id`, optional keyset cursor (`source_row_number`, `ts_utc`, or `session_date`) | Includes `accepted`, `warning`, `quarantined`, `rejected` rows; explicitly labeled non-eligible |
| **Validated observation retrieval** | Data-quality review | Same + joins latest `validation_results` + `validation_run_summaries` | Returns status/disposition & issue codes; **still checks licensing** before export |
| **Analytically eligible retrieval** | Simulation, risk, VaR, pricing | Enforces **all 5 gates** dynamically (never trusts a cached boolean): (1) latest append-only `ValidationResult.outcome == 'valid'` & `issues_truncated == FALSE`, (2) `effective_bar_convention_status == 'confirmed'`, (3) `check_production_entitlement()` passes, (4) dataset/source enabled, (5) `ohlcv_observations.disposition IN ('accepted', 'warning')` only | Returns pure Pydantic `HistoricalTimeSeries` DTO; **never** SQLAlchemy ORM instances |

## 4. Deterministic Latest-Validation Selection
Matches Step 2.5 `select_latest_validation_result()` identically:
```sql
SELECT vr.*, vrs.*
FROM validation_results vr
LEFT JOIN validation_run_summaries vrs ON vrs.validation_result_id = vr.id
WHERE vr.dataset_id = :dataset_id
ORDER BY vr.checked_at DESC, vr.id DESC
LIMIT 1;
```
- If no `ValidationResult` exists → ineligible (`analytical_eligible = False`).
- If `vrs` row is missing or `vrs.issues_truncated = TRUE` → fail closed (ineligible).

## 5. Import-Boundary Verification
All 11 existing `.importlinter` contracts remain **unchanged and satisfied**:
- `api_db_isolation`: `quantlab.api.db` imports only `quantlab.api.core` and `quantlab.schemas`.
- `market_data_isolation` / `engine_isolation` / `analytics_isolation` / `schemas_is_leaf`: zero `sqlalchemy`/`alembic`/`psycopg` imports.
- `unit_tests_isolation`: zero `quantlab.api`/`sqlalchemy`/`alembic`/`psycopg` imports.
