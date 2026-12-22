# Phase 2, Step 2.6 — Implementation Plan

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Sequenced Substeps

| Substep | Scope | Expected Modules / Files | Depends On | Verification Gate |
|---|---|---|---|---|
| **2.6.0** | Final discovery & owner decision sign-off *(current planning phase)* | `docs/phase-2/STEP_2_6_*.md` | Steps 2.0–2.5 | Owner approves `OD-2.6-01`–`OD-2.6-13` |
| **2.6.1** | SQLAlchemy 2.x base, ORM models & explicit Pydantic mappers | `api/db/base.py`, `api/db/models/{reference,market_data,governance}.py`, `api/db/mappers.py` | 2.6.0 | Mapper round-trip tests; `lint-imports` `11/11` |
| **2.6.2** | Lazy engine/session lifecycle (`SEC-F03`) + FastAPI lifespan disposal | `api/db/session.py`, `api/main.py` (lifespan hook only) | 2.6.0 | All 8 `SEC-F03` tests pass |
| **2.6.3** | Bootstrap Alembic & initial schema migration (`0001`) | `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/0001_*.py` | 2.6.1, 2.6.2 | `upgrade head`, `downgrade base`, `upgrade head`, `alembic check` on PG 16 |
| **2.6.4** | Immutability triggers, `DataImportJob` guard, write-once `dataset_id`, & role grants | `alembic/versions/0002_*.py`, `alembic/versions/0003_*.py`, dev PG init script (optional) | 2.6.3 | PG 16 trigger & `quantlab_app` least-privilege tests |
| **2.6.5** | Concrete SQLAlchemy repositories (no hidden commits) | `api/db/repositories/{reference,dataset,observation,validation,import_job}_repo.py` | 2.6.1, 2.6.4 | Repo unit/integration tests + `lint-imports` |
| **2.6.6** | Atomic import persistence service (Tx 1 / Tx 2 / Tx 3, idempotency, retry) | `api/services/market_data_persistence.py` | 2.6.5 | Atomicity rollback, idempotency, & concurrency PG tests |
| **2.6.7** | Append-only validation history & 5-gate retrieval service (raw/validated/eligible) | `api/services/historical_retrieval.py` | 2.6.5, 2.6.6 | Revalidation, truncation-block, & exclusion PG tests |
| **2.6.8** | Full PostgreSQL 16 integration, CI service wiring (optional), & regression suite | `tests/integration/test_lazy_engine.py`, `tests/integration/test_persistence_mappers.py`, `tests/integration/postgres/*` | 2.6.1–2.6.7 | `317+` existing tests + new PG suite + `lint-imports` + lockfile check |

## 2. Explicit Exclusions (Must Remain Unchanged)
- `src/quantlab/market_data/normalization/ohlcv.py` (Phase 1 validator)
- Steps 2.1–2.5 modules & unit tests
- Accepted ADRs (`ADR-006`, `ADR-007`, `ADR-008`, `ADR-010`, `ADR-014`, `ADR-016`, `ADR-018`)
- `pyproject.toml`, `uv.lock`, `apps/web/package-lock.json`
- Historical HTTP API routes (`Step 2.7`) and FX CSV upload pipeline (`Step 2.8`)
- `SEC-F02` ingress port enforcement (deferred to Phase 15)
- TimescaleDB & partitioning (deferred per `ADR-010`)
