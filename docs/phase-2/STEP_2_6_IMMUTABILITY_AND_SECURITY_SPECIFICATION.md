# Phase 2, Step 2.6 — Immutability & Security Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Enforcement Matrix (ADR-018)

| Entity | INSERT | UPDATE | DELETE | Correction Mechanism | Trigger | App Role Grant |
|---|---|---|---|---|---|---|
| `datasets` | Allowed | **Denied** | **Denied** | New `Dataset` row (`parent_dataset_id`, `version_number+1`) | `BEFORE UPDATE OR DELETE` raise exception | `SELECT, INSERT` |
| `ohlcv_observations` | Allowed | **Denied** | **Denied** | New observation in new `Dataset` (`revision_of`) | `BEFORE UPDATE OR DELETE` raise exception | `SELECT, INSERT` |
| `fx_rates` | Allowed | **Denied** | **Denied** | New `FxRate` in new `Dataset` | `BEFORE UPDATE OR DELETE` raise exception | `SELECT, INSERT` |
| `data_quality_issues` | Allowed | **Denied** | **Denied** | New `ValidationResult` + new issues | `BEFORE UPDATE OR DELETE` raise exception | `SELECT, INSERT` |
| `provenance_records` | Allowed | **Denied** | **Denied** | New `ProvenanceRecord` for new `Dataset` | `BEFORE UPDATE OR DELETE` raise exception | `SELECT, INSERT` |
| `validation_results` | Allowed | **Denied** | **Denied** | Append new `ValidationResult` row | `BEFORE UPDATE OR DELETE` raise exception | `SELECT, INSERT` |
| `validation_run_summaries` | Allowed | **Denied** | **Denied** | Append with new `ValidationResult` | `BEFORE UPDATE OR DELETE` raise exception | `SELECT, INSERT` |
| `data_import_jobs` | Allowed | **Allowlisted cols & valid transitions only** | **Denied** | Audit transition; never delete | `BEFORE UPDATE` (immutable cols + `dataset_id` write-once + state machine) & `BEFORE DELETE` raise exception | `SELECT, INSERT, UPDATE` |

## 2. Database Role Separation (`OD-2.6-01`)
**Triggers alone do NOT protect data if the application role owns the tables** (an owner can execute `ALTER TABLE ... DISABLE TRIGGER` or `DROP TRIGGER`).

Proposed least-privilege PostgreSQL role model:
1. **`quantlab_migrator` (owner role):** Used **only** by Alembic migrations/CI schema deployments. Owns tables, functions, triggers, and indexes. Never used by the FastAPI runtime.
2. **`quantlab_app` (runtime role):** `NOINHERIT`, `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`. Does **not** own tables. Cannot alter schema or disable triggers. Receives only:
   - `SELECT, INSERT` on immutable and append-only tables.
   - `SELECT, INSERT, UPDATE` on `data_import_jobs`.
   - `SELECT` on reference tables (or `SELECT, INSERT, UPDATE` on reference tables only if admin flows require it; preferred separate `quantlab_admin` later).
3. **`quantlab_readonly` (future analytics/reporting role, optional):** `SELECT` only.

**Known limit of protection model:** A PostgreSQL `SUPERUSER` or table owner (`quantlab_migrator`) can still bypass triggers/grants. Protection guarantees defend against **application bugs, SQL injection via the app role, and accidental service-layer mutations** — not a compromised cluster superuser.

## 3. Trigger Design Sketches
- **Immutable / Append-only trigger function (`fn_reject_modification()`):**
  - Attached `BEFORE UPDATE OR DELETE` on all 7 immutable/append-only tables.
  - Raises `SQLSTATE '55000'` (`object_not_in_prerequisite_state`) with message identifying table name and operation (`UPDATE`/`DELETE`), referencing ADR-018.
  - Also attach `BEFORE TRUNCATE` (statement-level) where supported, plus revoke `TRUNCATE` from `quantlab_app`.
- **`data_import_jobs` guard trigger (`fn_guard_data_import_job()`):**
  1. Rejects `DELETE`.
  2. Rejects any change to immutable columns: `id`, `provider_id`, `file_name`, `file_hash`, `idempotency_key`, `created_at`.
  3. **Write-once `dataset_id`:**
     - `OLD.dataset_id IS NULL AND NEW.dataset_id IS NOT NULL` → **Allowed** (once).
     - `OLD.dataset_id IS NOT NULL AND NEW.dataset_id IS DISTINCT FROM OLD.dataset_id` (covers both reassignment to another UUID and clearing back to `NULL`) → **Rejected**.
  4. **Lifecycle transition enforcement:** Rejects any `(OLD.status, NEW.status)` pair not in the allowlist below.
  5. Rejects `NEW.completed_at` changes once set, and enforces `completed_at IS NOT NULL` for terminal states (`completed`, `quarantined`, `failed`).

## 4. `DataImportJob` Controlled State Machine
Inspects existing `quantlab.schemas.enums.ImportJobStatus`: `pending`, `running`, `completed`, `quarantined`, `failed`.

| From State | Allowed Next States | Notes |
|---|---|---|
| *(insert)* | `pending` | Initial state on creation only (enforced by `CHECK` / `BEFORE INSERT` trigger). |
| `pending` | `running`, `failed` | Worker claims job or fails pre-run. |
| `running` | `completed`, `quarantined`, `failed` | Terminal completion based on validation outcome or error. |
| `completed` | *(terminal — none)* | No transitions allowed. |
| `quarantined` | *(terminal — none)* | No transitions allowed; retry creates a **new** job linked to new dataset or revalidation. |
| `failed` | *(terminal — none)* | Retry creates a **new** job (`idempotency_key` scoping documented in workflow doc). |

*(Same-state non-terminal heartbeat/counter update `running -> running` is permitted for updating `rows_received`/`rows_accepted`/`rows_rejected` while running.)*

## 5. Security, Privacy & Licensing Controls
- **SQL injection:** SQLAlchemy 2.x parameterized queries exclusively; zero string-formatted SQL with user input.
- **Secrets & credentials:** `DATABASE_URL` held in `pydantic.SecretStr`; never logged, returned by API, or committed. Production rejects dev placeholder passwords and SQLite.
- **TLS:** Production PostgreSQL DSNs must enforce `sslmode=verify-full` (or `require` minimum when managed CA configured) — documented as operational requirement.
- **No accidental redistribution:** Persisting `rights_attestation_*` in `provenance_records` records user assertion of internal-use rights only (ADR-008); does **not** grant commercial display or redistribution rights.
- **Data retention vs. immutability (`OD-2.6-11`):** Immutable historical market-data tables conflict with hard deletion requests if personal data (e.g., uploader `rights_attestation_actor`) is stored directly. Recommendation: store opaque actor ID/hash or document retention policy prior to production multi-user rollout.
- **Uploaded CSV blobs:** Raw CSV bytes are **not** stored inside PostgreSQL rows in Step 2.6; only SHA-256 `file_hash`, metadata, and provider-native observation fields are persisted.
- **Backups & encryption:** Encrypted-at-rest managed PostgreSQL storage and encrypted backups are production operational prerequisites (Phase 15).
