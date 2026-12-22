# Phase 2, Step 2.6 — Acceptance Criteria

> **Status: `IMPLEMENTED (2026-12-22) — LIVE POSTGRESQL 16 RUNTIME TESTS BLOCKED IN OFFLINE ENV`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

| ID | Category | Criterion | Objective Evidence Required | Status |
|---|---|---|---|---|
| `S2.6-AC-01` | ORM Mapping | All accepted Step 2.1 domain entities have typed SQLAlchemy 2.x ORM models and pure round-trip mappers | `test_persistence_mappers.py`: all 14 tables & round-trips passing | **PASS** |
| `S2.6-AC-02` | Decimal Integrity | `NUMERIC(64,18)` stores every Step 2.5 valid `Decimal` without rounding; `NaN`/`Inf` rejected by SQL `CHECK` | DDL/ORM implemented; PG 16 test written (`test_decimal_64_18_exact_round_trip_and_nan_rejected`), **skipped** (no PG 16 in env) | **PARTIAL** |
| `S2.6-AC-03` | Timestamp Integrity | `source_timestamp` (verbatim `TEXT`), `ts_utc` (nullable `TIMESTAMPTZ`), and `session_date` remain distinct; unconfirmed `1d` keeps `ts_utc=NULL` | Mapper test PASS; PG 16 runtime test **skipped** | **PARTIAL** |
| `S2.6-AC-04` | Dataset Revisions | Immutable `Dataset` versions preserve `parent_dataset_id`, `version_number`, `content_hash`, and ADR-003 orthogonality | ORM/migration `CHECK`s implemented; PG 16 runtime test pending | **PARTIAL** |
| `S2.6-AC-05` | DB Immutability | All 7 immutable/append-only tables reject `UPDATE` and `DELETE` at PostgreSQL level (`SQLSTATE 55000`) | Trigger migration `0002` implemented; PG 16 test **skipped** | **PARTIAL** |
| `S2.6-AC-06` | Least-Privilege Role | Non-owner `quantlab_app` role cannot `UPDATE`/`DELETE` protected tables, `TRUNCATE`, or disable/drop triggers | Migration `0003` + `bootstrap_roles.sql` implemented; PG 16 test **skipped** | **PARTIAL** |
| `S2.6-AC-07` | Append-Only Validation | Revalidation appends new `ValidationResult` + `ValidationRunSummary` without altering historical rows | `append_validation_report()` implemented; PG 16 runtime test pending | **PARTIAL** |
| `S2.6-AC-08` | Report Completeness | `issues_truncated`, `total_issue_count`, `informational_count`, disposition counts, `effective_bar_convention_status`, and `normalization_version` persist losslessly | `ValidationRunSummaryModel` + service mapping implemented; PG 16 round-trip pending | **PARTIAL** |
| `S2.6-AC-09` | Job Lifecycle | `DataImportJob` enforces initial `pending`, allowlisted state transitions, immutable metadata cols, and no `DELETE` | `test_import_job_lifecycle.py` PASS + trigger `0002` implemented; PG 16 trigger test pending | **PARTIAL** |
| `S2.6-AC-10` | Write-Once `dataset_id` | `DataImportJob.dataset_id` permits `NULL -> valid UUID` once; rejects `UUID -> other UUID` and `UUID -> NULL` | Trigger `0002` + `finalize_with_dataset()` implemented; PG 16 trigger test pending | **PARTIAL** |
| `S2.6-AC-11` | No Cascade Loss | All protected FKs use `ON DELETE RESTRICT`; deleting parent cannot destroy protected children | `test_all_protected_foreign_keys_use_restrict` PASS; PG 16 FK runtime test pending | **PARTIAL** |
| `S2.6-AC-12` | Observation Uniqueness | Duplicate `source_row_number` & quarantined duplicate timestamps persist; partial unique indexes protect eligible rows (incl. `ts_utc IS NULL` daily bars) | `test_no_unconditional_unique_on_source_row_number_or_ts_utc` PASS; PG 16 test **skipped** | **PARTIAL** |
| `S2.6-AC-13` | 5-Gate Eligibility | `historical_retrieval` enforces all 5 gates dynamically, blocks `issues_truncated=TRUE`, and excludes quarantined/rejected rows | Service implemented reusing `evaluate_analytical_eligibility()`; PG 16 test **skipped** | **PARTIAL** |
| `S2.6-AC-14` | Transaction Atomicity | Mid-Tx-2 failure leaves 0 orphaned datasets/observations/results and records `failed` job with `dataset_id=NULL` | Tx 1/2/3 implemented; PG 16 fault-injection test **skipped** | **PARTIAL** |
| `S2.6-AC-15` | Idempotency & Concurrency | Duplicate `idempotency_key` creates at most 1 job/dataset; concurrent claim of `pending` job succeeds exactly once | Partial unique index + conditional `try_claim()` implemented; PG 16 concurrency test pending | **PARTIAL** |
| `S2.6-AC-16` | `SEC-F03` Lazy Engine | Importing `api.main`/`api.db.session` or calling `/health` creates no engine; first DB use creates 1; shutdown disposes | `test_lazy_engine.py`: 4/4 tests passing | **PASS** |
| `S2.6-AC-17` | Migrations | `alembic upgrade head`, `downgrade base` → `upgrade head` (empty DB), and `alembic check` succeed cleanly on PG 16 | Chain check PASS (`0001`→`0002`→`0003`); live PG 16 run **blocked** | **PARTIAL** |
| `S2.6-AC-18` | Boundaries & Regressions | `317+` existing tests pass, `lint-imports` `11/11` kept, `ohlcv.py` unchanged, zero new deps, lockfiles unchanged | Full suite + `lint-imports` + lockfile hashes verified | **PASS** |
| `S2.6-AC-19` | Documentation | All 15 Step 2.6 planning docs consistent with implementation & decisions | Updated status & evidence summary | **PASS** |
