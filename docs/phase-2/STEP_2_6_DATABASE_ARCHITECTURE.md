# Phase 2, Step 2.6 — Database Architecture

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Architectural Principles
Aligned strictly with accepted ADRs:
- **ADR-010:** PostgreSQL 16 (standard relational tables and B-tree indexes), SQLAlchemy 2.x typed ORM, Alembic migrations. **TimescaleDB deferred.**
- **ADR-007 / ADR-014:** All ORM, engine, session, Alembic, and repository code lives under `src/quantlab/api/db/` (and orchestration services under `src/quantlab/api/services/`). Zero SQLAlchemy/psycopg imports in `quantlab.schemas`, `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, or `tests/unit/`.
- **ADR-016:** Persistence implements Stage 5 (*Persistence and Provenance*) and provides query primitives for Stage 6 (*Historical Retrieval*).
- **ADR-018:** Database triggers and least-privilege role grants enforce immutability, append-only validation history, write-once `DataImportJob.dataset_id`, and controlled job transitions.
- **ADR-006 / ADR-008:** Venue/instrument metadata preserves `USDT != USD`, `XAUUSD` as OTC spot (never LBMA), and licensing/entitlement fields without implying commercial redistribution rights.

## 2. Layer Separation Diagram

```text
quantlab.api.routes          (HTTP only; Step 2.7)
        │
        ▼
quantlab.api.services        (MarketDataPersistenceService, Transaction/UoW owner)
   │            │
   ▼            ▼
quantlab.market_data    quantlab.api.db.repositories
(Stage 1-4 pure Python) (SQLAlchemy 2.x query/write adapters)
   │            │
   │            ▼
   │       quantlab.api.db.models   (ORM DeclarativeBase tables)
   │            │
   │            ▼
   │       quantlab.api.db.session  (Lazy engine/session factory; SEC-F03)
   │            │
   ▼            ▼
quantlab.schemas        PostgreSQL 16 (constraints, triggers, roles)
(Pure Pydantic leaf)
```

## 3. Domain vs. Persistence Boundary
- Pydantic models in `quantlab.schemas` are **never** used directly as SQLAlchemy ORM classes.
- Explicit pure mapping functions convert between `quantlab.schemas` DTOs and `quantlab.api.db.models` ORM entities inside `quantlab.api.db.mappers`.
- SQLAlchemy entities never escape the `api.db` / `api.services` boundary into `quantlab.engine`, `quantlab.analytics`, or `quantlab.market_data`.
- Note on `.importlinter`: `api_db_isolation` currently forbids `quantlab.api.db` from importing `quantlab.market_data`. Therefore, `MarketDataPersistenceService` (which bridges `NormalizationAndValidationReport` from `quantlab.market_data` to repositories in `quantlab.api.db`) **must live in `quantlab.api.services`**, keeping `api_db_isolation` intact without weakening any contract!

## 4. Schema Layout & Naming Convention
- **Proposed schema:** Single PostgreSQL schema `quantlab` (recommended) or default `public` (see `OD-2.6-02`). Using `public` initially minimizes Alembic friction; using a dedicated `quantlab` schema isolates app tables cleanly from extensions and admin objects.
- **Table naming:** `snake_case`, plural nouns (e.g., `exchanges`, `markets`, `instruments`, `data_providers`, `data_sources`, `datasets`, `ohlcv_observations`, `currency_pairs`, `fx_rates`, `data_import_jobs`, `validation_results`, `validation_run_summaries`, `data_quality_issues`, `provenance_records`).
- **Primary keys:** UUID v4 (`postgresql.UUID(as_uuid=True)`), matching `quantlab.schemas` (`id: UUID`) — see `OD-2.6-03`.
- **Timestamps:** All normalized/audit instants stored as `TIMESTAMPTZ` in UTC. Original raw timestamps stored separately as `TEXT`.
- **Enums:** PostgreSQL native `ENUM` vs `TEXT` + `CHECK` constraints. `TEXT` + `CHECK` constraints are recommended in Step 2.6 because adding a new enum value in PostgreSQL migrations is safer and cleanly reversible compared to `ALTER TYPE ... ADD VALUE` transaction limitations.

## 5. Out of Scope for Step 2.6
- Historical HTTP API endpoints (`Step 2.7`)
- FX CSV upload workflow (`Step 2.8`)
- TimescaleDB / table partitioning (`ADR-010` deferred)
- Multi-tenant auth/RBAC user tables (Phase 13)
- Raw uploaded CSV blob/object-store retention implementation (documented as risk/decision `OD-2.6-11`)
