# Phase 2, Step 2.6 — Test & Verification Strategy

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Three-Tier Test Separation

### Tier 1 — Unit Tests (Zero Infrastructure; `tests/unit/`)
Must remain zero-infrastructure per `.importlinter` (`unit_tests_isolation` forbids `quantlab.api`, `sqlalchemy`, `alembic`, `psycopg`).
- Existing 317-test baseline preserved untouched (Steps 2.1–2.5 + Phase 1).

### Tier 2 — Database Logic & Lazy-Lifecycle Tests (`tests/integration/`, no Postgres required)
- `test_lazy_engine.py` — Proves all 8 `SEC-F03` requirements (no engine at import, no engine on `/health`, single-instance creation, `dispose_engine()`, isolated injection, missing URL behavior).
- `test_persistence_mappers.py` — Round-trip pure mapping tests between every `quantlab.schemas` DTO and `quantlab.api.db.models` ORM class (exact `Decimal`, UTC `TIMESTAMPTZ`, verbatim `source_timestamp`, `VolumeStatus`, `disposition`, `issue_codes`, ADR-003 attributes).
- `test_import_job_transitions.py` — Application-level state-machine tests matching the SQL trigger rules.

### Tier 3 — Real PostgreSQL 16 Integration Tests (`tests/integration/postgres/`, gated by `TEST_DATABASE_URL`)
**SQLite MUST NOT be used to claim proof of PostgreSQL triggers, role grants, `NUMERIC` precision, partial unique indexes, or concurrency.**

Required PostgreSQL 16 test suite:
1. **Migrations:** `alembic upgrade head`, `alembic check` (zero drift), `alembic downgrade base` → `upgrade head` on empty DB.
2. **Decimal precision:** Insert and read back exact boundary values from `decimal_parser.py` (`28` significant digits, `scale=18`, `exponent=+18` and `-18`) — assert zero rounding. Reject `NaN`/`Infinity` via SQL `CHECK`.
3. **Timestamps & conventions:** Persist `ts_utc=NULL` for unconfirmed `1d` date-only bars alongside verbatim `source_timestamp` and `session_date`. Assert zero invented midnight.
4. **Immutability triggers (`ADR-018`):** Attempt `UPDATE` and `DELETE` on all 7 immutable/append-only tables (`datasets`, `ohlcv_observations`, `fx_rates`, `data_quality_issues`, `provenance_records`, `validation_results`, `validation_run_summaries`) — assert PostgreSQL raises exception (`SQLSTATE 55000`).
5. **Least-privilege role enforcement:** Connect specifically as `quantlab_app` (non-owner). Attempt `ALTER TABLE ... DISABLE TRIGGER`, `DROP TRIGGER`, `TRUNCATE`, `UPDATE`, `DELETE` on protected tables — assert PostgreSQL rejects with insufficient privilege / trigger error.
6. **`DataImportJob` write-once `dataset_id`:** Assert `NULL -> valid UUID` succeeds once; `valid UUID -> other UUID` fails; `valid UUID -> NULL` fails; changing `provider_id`/`file_hash`/`created_at` fails; invalid status transitions (e.g., `completed -> running`, `pending -> completed`, `failed -> running`) fail.
7. **Cascading deletion blocked:** Attempt `DELETE FROM datasets` with child observations/validation results — assert `RESTRICT`/trigger blocks it.
8. **Transaction atomicity & failure recovery:** Inject failure mid-Tx-2 (e.g., constraint violation after `datasets` insert) — assert Tx 2 rolls back completely (0 orphaned datasets/observations) and Tx 3 records `failed` job with `dataset_id=NULL`.
9. **Concurrency & idempotency:** Two concurrent transactions submitting same `idempotency_key` produce exactly one job/dataset. Two concurrent workers claiming same `pending` job: exactly one succeeds.
10. **Append-only validation & 5-gate eligibility:** Revalidate dataset (`valid -> quarantined -> valid`); verify all 3 `ValidationResult` rows remain intact; verify latest selection picks deterministically; verify `issues_truncated=TRUE`, unconfirmed bar convention, or restricted entitlement blocks eligible retrieval; verify quarantined/rejected rows never appear in eligible query results while valid rows remain retrievable where permitted.
11. **Duplicate timestamps:** Verify quarantined dataset containing duplicate `ts_utc` persists cleanly under partial unique index while eligible rows enforce uniqueness.

## 2. CI & Local Environment Requirements (`OD-2.6-09`)
- Add a GitHub Actions `postgres:16` service container in a dedicated integration job (Step 2.6 implementation phase, **not** modified now) running `alembic upgrade head`, provisioning `quantlab_migrator` + `quantlab_app`, and executing Tier 3 tests.
- Never run destructive tests against a user's existing or production database. Tests require an explicit disposable `TEST_DATABASE_URL` and skip cleanly when unset during offline dev.

## 3. Regression Gate
- Full existing backend suite (`pytest -q`: `317+` passed, 0 failed)
- `uv run --frozen --extra dev lint-imports` (`11 kept, 0 broken`)
- `git diff --check` clean
- `uv.lock` and `apps/web/package-lock.json` hashes unchanged
