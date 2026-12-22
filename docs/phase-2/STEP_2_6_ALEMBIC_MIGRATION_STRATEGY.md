# Phase 2, Step 2.6 — Alembic Migration Strategy

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Current Alembic State (Verified)
- `alembic>=1.13` is declared in `pyproject.toml` and locked in `uv.lock`.
- **No `alembic.ini`, no `alembic/` directory, and no migration head exist yet.** Step 2.6 will bootstrap Alembic from scratch.

## 2. Proposed Alembic Layout
```text
alembic.ini
alembic/
├── env.py                 # Reads DATABASE_URL from Settings (SecretStr) or env MIGRATION_DATABASE_URL
├── script.py.mako
└── versions/
    ├── 0001_initial_market_data_schema.py       # Tables, PKs, FKs (ON DELETE RESTRICT), CHECKs, indexes
    ├── 0002_immutability_triggers_and_guards.py # fn_reject_modification(), fn_guard_data_import_job(), triggers
    └── 0003_role_privileges.py                  # Optional/env-gated GRANT/REVOKE for quantlab_app (OD-2.6-01)
```

## 3. Migration Ordering & Execution Rules
1. **Schema first (`0001`):** Create target schema (if dedicated `quantlab` schema selected in `OD-2.6-02`), reference tables, immutable tables, governance tables, `CHECK` constraints, `UNIQUE`/partial indexes, and `ON DELETE RESTRICT` foreign keys.
2. **Triggers second (`0002`):** Create PL/pgSQL functions `fn_reject_modification()` and `fn_guard_data_import_job()` (plus `validation_run_summaries` truncation guard if SQL-enforced). Attach `BEFORE UPDATE OR DELETE` (and `BEFORE TRUNCATE`) triggers to protected tables.
3. **Privileges third (`0003`):** Grant `SELECT, INSERT` (and `UPDATE` on `data_import_jobs` only) to `quantlab_app` when running in environments with role separation enabled. **Never embed role passwords in migration files** — role creation/credentials are provisioned via infrastructure scripts or secret manager.
4. **Separate migration credential:** `alembic/env.py` uses `MIGRATION_DATABASE_URL` (owned by `quantlab_migrator`) falling back to `Settings.database_url` only in single-role local dev. Never hard-code secrets in `alembic.ini`.

## 4. Rollback & Irreversibility Policy (`OD-2.6-10`)
- **`0001` (`upgrade` / `downgrade`):** Reversible **only on empty/non-production databases** (`DROP TABLE ...` in reverse FK order).
- **`0002` (`upgrade` / `downgrade`):** Reversible during pre-production testing (`DROP TRIGGER ...; DROP FUNCTION ...`). **In production**, downgrading immutability triggers weakens ADR-018 guarantees and is **prohibited** without explicit owner/change-control authorization.
- **Data migrations:** None required in Step 2.6 because no production database exists yet. Future destructive or historical-data migrations must be marked **intentionally irreversible** and preceded by verified backups.

## 5. Environment Behavior
| Environment | Migration Role | `quantlab_app` Grants | Downgrade Policy |
|---|---|---|---|
| **Local dev** (`docker-compose`) | `quantlab` or `quantlab_migrator` | Recommended via init script | Allowed freely |
| **PostgreSQL CI / test** | `quantlab_migrator` (fresh ephemeral DB) | **Always enabled** to prove least-privilege | Test `upgrade -> downgrade -> upgrade` on empty DB |
| **Staging** | `quantlab_migrator` | Mandatory | Owner-approved only |
| **Production** | `quantlab_migrator` (CI/CD step, not app startup) | Mandatory | **Forward-only** after data exists |

## 6. Verification Checklist (Implementation Gate)
- `alembic upgrade head` succeeds on a clean PostgreSQL 16 database.
- `alembic downgrade base` + `alembic upgrade head` succeeds on an empty PostgreSQL 16 test database.
- `alembic check` reports zero drift between SQLAlchemy `Base.metadata` and migrated schema.
- Running `alembic` never executes automatically during FastAPI app import or `/health`.
