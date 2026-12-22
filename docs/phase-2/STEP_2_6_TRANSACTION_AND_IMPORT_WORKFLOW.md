# Phase 2, Step 2.6 — Transaction & Import Workflow

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Two-Transaction Persistence Workflow (Recommended — `OD-2.6-08`)
To guarantee that **a failure during persistence never leaves a partially eligible dataset** while still preserving an auditable `failed` import job record:

### Transaction 1 — Job Registration (Short)
1. Validate caller request & check `idempotency_key` if supplied.
2. Insert `data_import_jobs` row with `status = 'pending'`, `dataset_id = NULL`, `file_hash`, `file_name`, `provider_id`, `created_at`.
3. `COMMIT`. *(Durable job audit record exists even if subsequent stages crash.)*

### In-Memory Stages 1–4 (Outside DB Transaction)
- Acquire raw data (Step 2.2–2.4) and run `normalize_and_validate()` (Step 2.5).
- No database connection or lock is held during parsing/normalization/validation!

### Transaction 2 — Atomic Dataset Persistence (Single All-or-Nothing Transaction)
1. `UPDATE data_import_jobs SET status='running', started_at=now(), rows_received=:n WHERE id=:job_id AND status='pending'` (verify rowcount = 1 for concurrency safety).
2. `INSERT INTO datasets ...` (immutable identity, `content_hash`, effective conventions, ADR-003 attributes).
3. `INSERT INTO provenance_records ...` (1:1 with `dataset.id`, attestation scope/actor/timestamp).
4. Bulk insert `ohlcv_observations` (in deterministic batches of `1_000–5_000` rows inside the **same** transaction — **no intermediate commits**).
5. `INSERT INTO validation_results ...` (append-only summary).
6. `INSERT INTO validation_run_summaries ...` (`issues_truncated`, `total_issue_count`, `informational_count`, disposition counts, `effective_bar_convention_status`, `normalization_version`).
7. Bulk insert `data_quality_issues` (bounded by `max_issues_recorded=10_000`).
8. **Write-once link & finalize job:** `UPDATE data_import_jobs SET dataset_id=:ds_id, status=:terminal_status, rows_accepted=:a, rows_rejected=:r, completed_at=now() WHERE id=:job_id` where `terminal_status` is `'completed'` (if `outcome == 'valid'`), `'quarantined'` (if `outcome == 'quarantined'`), or `'failed'` (if `outcome == 'rejected'`).
9. `COMMIT`.

### Transaction 3 — Failure Recording (Only if Transaction 2 Rolls Back)
If Transaction 2 raises any exception (DB constraint error, disconnect, deadlock):
- Transaction 2 **rolls back completely**: zero orphaned `datasets`, zero orphaned `ohlcv_observations`, zero partial `validation_results`.
- Open a fresh short session and transition `data_import_jobs`: `status = 'failed'`, `error_code`, `error_message`, `completed_at = now()`, leaving `dataset_id = NULL` (since nothing persisted).
- If connection loss prevents Transaction 3, the job remains `'running'`/`'pending'` for operator/reconciliation recovery.

## 2. Concurrency, Idempotency & Edge Cases

| Scenario | Behavior |
|---|---|
| **Duplicate `idempotency_key`** | `UNIQUE(idempotency_key) WHERE idempotency_key IS NOT NULL` catches concurrent duplicate submission. Second caller receives existing job/dataset status without creating duplicates. |
| **Same `content_hash`, no `idempotency_key`** | Allowed to create a new versioned/attested `Dataset` row (or caller checks existing hash explicitly per `OD-2.6-06`). |
| **Concurrent claim of same `pending` job** | Conditional `UPDATE ... WHERE id=:id AND status='pending'` guarantees exactly one worker transitions to `running`. |
| **Validation succeeds, DB insert fails** | Tx 2 rolls back atomically; Tx 3 records `failed` job with `dataset_id = NULL`. Retry runs safely as a new import job. |
| **Deadlock / serialization failure** | SQLSTATE `40P01` / `40001` triggers bounded exponential retry of Tx 2 (max 3 attempts) because Tx 2 is all-or-nothing. |
| **Large datasets (100k–500k rows)** | Chunked `INSERT` via SQLAlchemy 2.x `execute(insert(model), batch)` (batch size `2_000`) inside single Tx 2. PostgreSQL `COPY` is **deferred** unless benchmarks prove batch `INSERT` insufficient. |
| **Isolation level** | PostgreSQL default `READ COMMITTED` is sufficient for single-writer dataset creation with `UNIQUE` constraints and conditional job-claim `UPDATE`. |
| **Revalidation of existing dataset** | Single transaction inserts new `validation_results` + `validation_run_summaries` + `data_quality_issues` only. Prior validation rows are untouched; `datasets` and `ohlcv_observations` are untouched. |
