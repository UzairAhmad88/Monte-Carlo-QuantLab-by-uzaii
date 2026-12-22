# Phase 2, Step 2.6 — Risk Register

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

| ID | Risk | Likelihood | Impact | Mitigation | Status |
|---|---|---|---|---|---|
| `R2.6-01` | App role owns tables and can bypass/disable immutability triggers | Medium | Critical | Separate `quantlab_migrator` (owner) and `quantlab_app` (non-owner, least privilege); test directly as `quantlab_app` | Mitigated in design (`OD-2.6-01`) |
| `R2.6-02` | `NUMERIC(28,18)` or `(38,18)` overflows valid Step 2.5 decimals (`exp=+18`) | High | High | Use `NUMERIC(64,18)` + SQL `CHECK` blocking `NaN`/`Infinity` | Mitigated in design (`OD-2.6-04`) |
| `R2.6-03` | Hard `UNIQUE(dataset_id, ts_utc)` blocks persisting quarantined duplicate timestamps | High | High | Use `UNIQUE(dataset_id, source_row_number)` + partial unique index on `disposition IN ('accepted','warning')` | Mitigated in design (`OD-2.6-05`) |
| `R2.6-04` | Validation report metadata (`issues_truncated`, dispositions) lost on persist | High | High | Add append-only `validation_run_summaries` companion table + `disposition`/`issue_codes` on `ohlcv_observations` | Mitigated in design (`OD-2.6-07`) |
| `R2.6-05` | Partial dataset left eligible after mid-import crash | Medium | Critical | Single atomic Tx 2 for dataset + provenance + observations + validation + write-once job link | Mitigated in design (`OD-2.6-08`) |
| `R2.6-06` | SQLite tests falsely appear to verify PostgreSQL triggers/roles/types | High | High | Require real PostgreSQL 16 Tier 3 integration suite; never claim SQLite verifies PG guarantees | Mitigated in design (`OD-2.6-09`) |
| `R2.6-07` | Immutable records conflict with GDPR/privacy deletion if PII stored verbatim | Low | High | Store opaque actor ID/hash in `rights_attestation_actor` or document retention policy before multi-user launch | Open (`OD-2.6-11`) |
| `R2.6-08` | `api_db_isolation` broken if persistence service imports `market_data` inside `api.db` | Medium | Medium | Place orchestration service in `quantlab.api.services`, leaving `api.db` strictly `core + schemas` | Mitigated in design |
| `R2.6-09` | Large CSV bulk inserts (`100k–500k` rows) cause long Tx 2 locks or timeouts | Medium | Medium | Chunked `INSERT` batches (`2_000` rows), no lock held during Stages 1–4; benchmark before considering `COPY` | Accepted / monitored |
| `R2.6-10` | Production Alembic downgrade accidentally drops immutability triggers | Low | Critical | Forward-only production migration policy; downgrades restricted to empty/ephemeral DBs | Mitigated in design (`OD-2.6-10`) |
| `R2.6-11` | `SEC-F02` (port enforcement) confused with `SEC-F03` (lazy engine) | Low | Medium | Track separately: `SEC-F03` in Step 2.6, `SEC-F02` deferred to Phase 15 ingress | Mitigated in docs |
| `R2.6-12` | No PostgreSQL instance available in offline dev environment | Medium | Medium | `docker-compose.yml` provides `postgres:16` locally; CI service container runs Tier 3 automatically; skip cleanly when `TEST_DATABASE_URL` unset | Open (`OD-2.6-09`) |
