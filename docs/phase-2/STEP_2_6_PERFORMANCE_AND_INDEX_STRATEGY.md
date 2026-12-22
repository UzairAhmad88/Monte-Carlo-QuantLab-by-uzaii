# Phase 2, Step 2.6 — Performance & Index Strategy

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Guiding Constraint (ADR-010)
Standard PostgreSQL 16 tables and B-tree indexes only. **TimescaleDB, hypertables, and declarative table partitioning are explicitly deferred** until workload benchmarks justify added operational complexity.

## 2. Expected Query Patterns & Supporting Indexes

| Query Pattern | Table | Proposed Index | Type |
|---|---|---|---|
| Dataset lookup by ID | `datasets` | `(id)` | PK B-tree |
| Dataset history per instrument/frequency | `datasets` | `(instrument_id, frequency, retrieved_at DESC)` | Composite B-tree |
| Content-hash lookup / dedup check | `datasets` | `(content_hash)` | B-tree |
| Revision tree traversal | `datasets` | `(parent_dataset_id) WHERE parent_dataset_id IS NOT NULL` | Partial B-tree |
| Observation raw order & pagination | `ohlcv_observations` | `(dataset_id, source_row_number)` | Unique B-tree |
| Observation time-range (eligible) | `ohlcv_observations` | `(dataset_id, ts_utc) WHERE ts_utc IS NOT NULL AND disposition IN ('accepted','warning')` | Partial Unique B-tree |
| Daily session lookup | `ohlcv_observations` | `(dataset_id, session_date) WHERE session_date IS NOT NULL` | Partial B-tree |
| Latest validation result per dataset | `validation_results` | `(dataset_id, checked_at DESC, id DESC)` | Composite B-tree |
| Issues by validation run & severity | `data_quality_issues` | `(validation_result_id, severity, row_number)` | Composite B-tree |
| Provenance lookup per dataset | `provenance_records` | `(dataset_id)` | Unique B-tree |
| Import job status / ops queue | `data_import_jobs` | `(status, created_at DESC)` | Composite B-tree |
| Import job idempotency | `data_import_jobs` | `(idempotency_key) WHERE idempotency_key IS NOT NULL` | Partial Unique B-tree |
| FX rate lookup by pair & time | `fx_rates` | `(dataset_id, currency_pair_id, ts_utc)` | Unique B-tree |

## 3. Foreign-Key Indexing
PostgreSQL does **not** automatically create indexes on FK columns. Ensure every FK used in joins or `ON DELETE RESTRICT` checks has an index (covered by leading columns above or explicit single-column index on `dataset_id`, `provider_id`, `validation_result_id`, `revision_of`).

## 4. Pagination, Bulk Inserts & Pooling
- **Keyset pagination:** Use deterministic composite cursors matching Step 2.0 API design:
  - `source_row`: `(source_row_number)`
  - `ts_utc`: `(ts_utc, source_row_number)`
  - `session_date`: `(session_date, source_row_number)`
  Avoid `OFFSET` on large historical datasets.
- **Bulk inserts:** SQLAlchemy 2.x batched `execute(insert(OhlcvObservationModel), chunk)` with chunk size `2_000` rows inside Transaction 2. For `100k` rows (50 batches), this avoids excessive memory overhead while keeping one atomic transaction. PostgreSQL `COPY` is deferred unless benchmarked latency exceeds SLOs.
- **Connection pooling:** Default SQLAlchemy `QueuePool` (`pool_size=5`, `max_overflow=10`, `pool_pre_ping=True`, `pool_timeout=30`). Revisit if multi-worker deployment grows.
