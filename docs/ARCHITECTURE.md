# Architecture

Status: target architecture proposed in Phase 0 (2026-12-20). Items marked *(current)* exist today; others
are planned. Related decisions: DECISIONS.md ADR-001–013.

## 1. Style

A **modular monolith** (ADR-001): one backend deployable plus one or more compute worker processes sharing the
same codebase, a React SPA, PostgreSQL, and file/object storage for large arrays. Module boundaries are enforced
by import rules (`import-linter` in CI, Phase 1), not by network hops.

## 2. Layers and dependency rule

```
apps/web (React SPA)
      │  HTTPS / JSON (OpenAPI-typed client)
      ▼
quantlab.api.routes    FastAPI routers, request/response schemas, auth, rate limits  (no business logic)
      ▼
quantlab.api.services   use cases: run simulation, price option, import dataset …  (transactions, jobs, authz checks)
      ▼                         ▼                          ▼
quantlab.engine      quantlab.market_data          quantlab.api.db
(NumPy/SciPy only)   (adapters, normalisation,     (SQLAlchemy models, repositories,
                      calendars, quality)            Alembic, artifact store)
      ▲                         ▲
quantlab.analytics (pandas-based statistics on validated series)
quantlab.schemas    shared typed domain objects (Pydantic / dataclasses)
```

Rules:
1. Arrows point down only. `engine` imports nothing from `api` (`api.routes`, `api.services`, `api.db`, `api.core`), `analytics`, or `market_data`.
2. `engine` functions take arrays and typed parameter objects, return typed result objects. No I/O, no globals,
   no hidden RNG: callers pass a `numpy.random.Generator` (runtime purity contract tracked separately under ADR-015; import boundaries enforced under ADR-014).
3. `api.routes` never calls `engine` directly; it calls `api.services`.
4. `market_data` adapters never write to the DB; ingestion services do.

## 3. Domain modules

| Domain | Responsibility | Key entities |
|---|---|---|
| instruments | Registry, calendars, conventions | Instrument, Calendar, ProviderSymbolMap |
| market_data | Adapters, ingestion, normalisation, quality, corporate actions | Dataset, Bar, CorporateAction, QualityReport |
| analytics | Returns, statistics, diagnostics | ReturnSeries, StatsResult |
| simulations | Processes, schemes, estimators, variance reduction | SimulationSpec, RunManifest, MCEstimate |
| derivatives | Payoffs, analytic & MC pricers, Greeks | OptionContract, PriceResult |
| portfolios | Portfolios, FX, aggregation | Portfolio, Position, FxRate |
| risk | VaR, ES, drawdown, stress, attribution, backtests | RiskReport, Scenario |
| backtesting | Strategies, execution model, evaluation | Strategy, BacktestRun |
| reports | Export, rendering | Report |
| identity | Users, roles, tenants, audit | User, Role, AuditEvent |

## 4. Compute & jobs (ADR-009)

- Requests estimated below a small budget (e.g. ≤ 1e6 path-steps) run synchronously in a worker thread with a timeout.
- Larger requests become **jobs** through a `JobRunner` interface: `submit(spec) → job_id`, `status`, `cancel`, `result`.
  - v1: process-pool runner with job state persisted in PostgreSQL.
  - v2: Celery + Redis runner in Linux containers (when concurrency requires it).
- All jobs enforce limits: max paths × steps × assets, max memory (chunked simulation), wall-clock timeout,
  per-user concurrency.
- Parallel RNG streams come from `numpy.random.SeedSequence(entropy).spawn(n)` so results do not depend on the
  worker count.

## 5. Storage (ADR-010, ADR-012)

| Data | Store |
|---|---|
| Instruments, datasets metadata, provenance, runs, manifests, users, audit | PostgreSQL 16 (Alembic migrations) |
| OHLCV bars (daily, v1 universe) | PostgreSQL table indexed on `(instrument_id, dataset_id, ts_utc)` |
| Large results (path arrays, distributions) | Parquet/NPZ files keyed by content hash; local dir in dev, object storage in prod |
| Cache, job broker (v2) | Redis |

Runs are **append-only**: re-running creates a new run that links to its parent.

## 6. API conventions

`/api/v1` prefix; Pydantic schemas; RFC 9457 `application/problem+json` errors with stable `type` codes; cursor
pagination; idempotency keys for job submission; ISO-8601 UTC timestamps; decimal values as JSON numbers with
documented precision. See API_SPECIFICATION.md.

## 7. Frontend

React 18 + TypeScript + Vite *(current)*; to add in Phase 1/10: Tailwind CSS, shadcn/ui, React Router, TanStack
Query *(dependency present)*, Zustand *(present)*, Apache ECharts (ADR-011), an OpenAPI-generated client, Vitest,
Playwright, ESLint. Every screen shows `data_kind`, provider and freshness for the data it displays.

## 8. Cross-cutting

- **Config**: pydantic-settings; startup fails when insecure defaults are used outside `development`.
- **Logging**: structured JSON (request id, user id, run id); no secrets or raw vendor payloads in logs.
- **Observability**: health (liveness) and readiness (DB, storage) endpoints; metrics (Prometheus format); error
  reporting (Sentry or equivalent, decided in Phase 13).
- **Security**: see SECURITY_POLICY.md.

## 9. Deployment (target, Phase 15)

Containers: `web` (static build behind a CDN or reverse proxy), `api`, `worker`, `postgres` (managed in
production), `redis` (v2), object storage. Environments: local, CI, staging, production. Docker is required for
local Postgres/Redis; it is **not installed** on the owner's machine as of Phase 0.

## 10. Current state vs target (Phase 0 snapshot)

| Target element | Current state |
|---|---|
| `quantlab` namespace | `apps.*` / `packages.*` top-level packages (ADR-007 proposes migration) |
| Services layer | One placeholder function |
| Persistence | Engine/session factory only; no models, no migrations |
| Engine | RNG, terminal GBM, European payoffs, historical VaR/ES |
| Market data | Abstract provider + OHLCV validator (NaN defect F-01) |
| Jobs | None |
| Frontend | Single static page; build currently fails (F-04) |
| CI, logging, auth | None |
