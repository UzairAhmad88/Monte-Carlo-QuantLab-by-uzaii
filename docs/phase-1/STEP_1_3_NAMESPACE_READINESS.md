# Phase 1, Step 1.3 — Namespace Migration Readiness

> **Status update (2026-12-21)**: the owner has since approved ADR-007 (now `Accepted` in
> `docs/DECISIONS.md`), including this document's proposed structure and its one flagged interpretive
> judgment call. The migration itself was then implemented — see
> `docs/phase-1/STEP_1_3_NAMESPACE_MIGRATION.md` for the as-built result. This document is preserved exactly
> as originally written, as the honest record of this review's assessment *before* that approval.

Planning only, as originally written. **No file was moved, renamed, or modified by this document's
production** (confirmed in the companion audit's file-hash check, at the time this document was written).

## 1. Step 1.2 closure verification (fresh evidence, today)

| Check | Result |
|---|---|
| `uv.lock` exists | Yes — 113,731 bytes, at project root |
| `apps/web/package-lock.json` exists | Yes — 192,525 bytes |
| Python dependency versions (from `uv.lock`) | `pandas==3.1.2`, `numpy==2.5.5`, `scipy==1.18.1` — unchanged since Step 1.2 |
| Backend test results (re-run today, clean locked environment) | **9 passed, 1 failed** — `test_valid_ohlcv`, the known pandas-3 timestamp-resolution regression, unchanged |
| Frontend build result (re-run today) | **Fails**: `src/App.tsx(3,25): error TS2339: Property 'env' does not exist on type 'ImportMeta'` — unchanged |
| `git status --short --branch` | `## No commits yet on main` |
| `git status --porcelain=v1` | 13 untracked top-level entries (`.env.example`, `.gitignore`, `CHANGELOG.md`, `README.md`, `apps/`, `docker-compose.yml`, `docs/`, `infrastructure/`, `packages/`, `pyproject.toml`, `research/`, `scripts/`, `tests/`, `uv.lock`) — all untracked, none staged |
| `git remote -v` | No output — no remote configured |
| Files staged or committed? | **No** |

**One incidental note, corrected immediately, not left in place**: an initial fresh-environment test run in
this step accidentally created a `.venv/` directory inside the real project directory (a side effect of
running `uv run` directly against the project instead of a scratch copy). This was **noticed and removed**
before any further work, and confirmed removed; `.venv/` was already git-ignored, so it was never at risk of
being tracked, and its brief presence did not affect any application file. All subsequent verification in
this step used the already-validated scratch copies from Step 1.2 instead.

## 2. Current package architecture (inspected fresh today)

16 Python source files (excluding `__init__.py` markers and an incidental, irrelevant `download_google_fonts.py`
that appeared only inside the newly-installed `apps/web/node_modules/plotly.js/`, a third-party file, not a
project file):

```
apps/api/app/core/config.py
apps/api/app/db/session.py
apps/api/app/main.py
apps/api/app/routes/health.py
apps/api/app/routes/instruments.py
apps/api/app/services/simulation_service.py
packages/analytics/returns.py
packages/market_data/normalization/ohlcv.py
packages/market_data/providers/base.py
packages/quantlab_engine/pricing/payoff.py
packages/quantlab_engine/processes/gbm.py
packages/quantlab_engine/random/generators.py
packages/quantlab_engine/risk/metrics.py
packages/shared_schemas/instruments.py
```
(plus 3 test files under `tests/unit` and `tests/integration`.)

### 2.1 Existing namespaces

Two top-level import roots: `apps.api.app.*` and `packages.{analytics,market_data,quantlab_engine,
shared_schemas}.*`. No `src/` layout exists.

### 2.2 Current import patterns (every import statement, re-grepped today)

- `apps/api/app/db/session.py` → `apps.api.app.core.config`
- `apps/api/app/main.py` → `apps.api.app.routes.health`, `apps.api.app.routes.instruments`
- `apps/api/app/routes/instruments.py` → `packages.shared_schemas.instruments`
- `packages/quantlab_engine/*`, `packages/analytics/*`, `packages/market_data/*` → **only external libraries**
  (`numpy`, `pandas`, `abc`) — **zero imports of `apps.*` from any engine, analytics, or market-data file**,
  confirmed by a fresh repository-wide grep today
- `tests/integration/test_api.py` → `apps.api.app.main`
- `tests/unit/test_engine.py`, `test_risk.py` → `packages.quantlab_engine.*`
- `tests/unit/test_market_data.py` → `packages.market_data.normalization.ohlcv`

### 2.3 Circular import risk

**None found today.** The dependency direction is strictly one-way: `apps.api.*` depends on `packages.*`;
no `packages.*` module imports anything from `apps.*`. This confirms `docs/architecture/
QUANT_ENGINE_ARCHITECTURE.md §1`'s independence claim is **already true in practice**, not merely a documented
aspiration — though, as ADR-014 already notes, nothing currently *enforces* this staying true as more code is
added.

### 2.4 Application initialization responsibilities

`apps/api/app/main.py` constructs the `FastAPI()` instance, adds `CORSMiddleware`, and includes two routers.
No startup/shutdown event handlers exist. No dependency-injection container exists.

### 2.5 Database and extension initialization

`apps/api/app/db/session.py` calls `create_engine(settings.database_url)` **at module import time** — a
module-level side effect. **No file anywhere imports this module** (confirmed by a fresh repository-wide
search today), so this side effect currently never actually executes in any test or the running app. This is
a pre-existing characteristic, not something this migration should fix or worsen — noted for the migration
plan's risk section.

### 2.6 API router organization

Two routers (`health`, `instruments`), both included directly in `main.py` with no prefix grouping beyond
`/api/v1` for `instruments`. No versioning module, no dependency on a services layer yet (the one service
file, `simulation_service.py`, is not imported by any route).

### 2.7 Domain/service boundaries

Four `packages/*` domains exist today (`analytics`, `market_data`, `quantlab_engine`, `shared_schemas`); the
fuller ten-domain model in `docs/ARCHITECTURE.md §3` (instruments, market_data, analytics, simulations,
derivatives, portfolios, risk, backtesting, reports, identity) is **not yet reflected in the file structure**
— only a small subset of those domains has any code at all today.

### 2.8 Quantitative engine boundaries

`packages/quantlab_engine/{pricing,processes,random,risk}` — confirmed today to import only `numpy`, nothing
from `apps.*`, `fastapi`, or `sqlalchemy`. Already compliant with ADR-002/ADR-015's contract, as a fact about
these four small functions specifically — not a guarantee for future additions.

### 2.9 Market-data boundaries

`packages/market_data/{normalization,providers}` — confirmed today to import only `pandas`/`abc`. The
`providers/base.py` abstract class has zero concrete implementations (confirmed, matching every prior step's
finding).

### 2.10 Configuration boundaries

`apps/api/app/core/config.py` is the only configuration module; it is imported only by `apps/api/app/db/
session.py` (and, transitively, nothing imports that). `main.py` does **not** import `settings` directly
(confirmed today) — it hard-codes its CORS origin instead, consistent with every prior step's finding.

### 2.11 Test import assumptions

All three test files import directly from `packages.*` or `apps.api.app.main`, relying on
`pyproject.toml`'s `[tool.pytest.ini_options] pythonpath = ["."]` to resolve those as importable from the
project root. **This specific configuration line will need to change for a `src/` layout** — flagged in the
migration plan's risk section, not changed here.

## 3. Files that would need modification during migration (complete list)

Every one of the 14 non-test Python source files listed in §2 above, plus their 7 `__init__.py` markers, plus
3 test files' import statements, plus `pyproject.toml`'s `[tool.setuptools.packages.find]` and
`[tool.pytest.ini_options]` sections, plus `README.md`'s quick-start `uvicorn` command. **Full mapping in
`docs/phase-1/STEP_1_3_MIGRATION_PLAN.md`.**

## 4. No existing document required a factual correction

Every Phase 0/1 document already correctly describes `src/quantlab` as **not yet existing** and ADR-007 as
**Proposed, not yet implemented**. This readiness review did not find any document stating otherwise, so no
correction was made.
