# Phase 1, Step 1.3 — Namespace Migration (As Implemented)

ADR-007 approved by the owner on 2026-12-21 with the Option B structure (`core/db/routes/services` nested
under `api/`). This document records what was actually done, with evidence, not merely what was planned.

## 1. Before architecture

```
apps/
  __init__.py
  api/
    __init__.py
    app/
      __init__.py
      main.py
      core/config.py
      db/session.py
      routes/{__init__.py, health.py, instruments.py}
      services/simulation_service.py
  web/                      (unchanged throughout — frontend)
packages/
  __init__.py
  quantlab_engine/{__init__.py, pricing/, processes/, random/, risk/}
  analytics/{__init__.py, returns.py}
  market_data/{__init__.py, normalization/, providers/}
  shared_schemas/{__init__.py, instruments.py}
```

## 2. After architecture (as built)

```
src/
  quantlab/
    __init__.py                     (new — the project had no single unifying root before)
    engine/{__init__.py, pricing/, processes/, random/, risk/}
    analytics/{__init__.py, returns.py}
    market_data/{__init__.py, normalization/, providers/}
    schemas/{__init__.py, instruments.py}
    api/
      __init__.py
      main.py
      core/{__init__.py (new), config.py}
      db/{__init__.py (new), session.py}
      routes/{__init__.py, health.py, instruments.py}
      services/{__init__.py (new), simulation_service.py}
apps/
  web/                              (byte-identical — untouched)
```

**The frontend (`apps/web`) was not touched in any way** — confirmed by a hash comparison against its
pre-migration state (`docs/phase-1/STEP_1_3_MIGRATION_VALIDATION.md §6`).

## 3. Complete file movement table

| Existing file | New location | Import changes | Status |
|---|---|---|---|
| `packages/quantlab_engine/__init__.py` | `src/quantlab/engine/__init__.py` | None | Moved, content unchanged |
| `packages/quantlab_engine/pricing/__init__.py` | `src/quantlab/engine/pricing/__init__.py` | None | Moved |
| `packages/quantlab_engine/pricing/payoff.py` | `src/quantlab/engine/pricing/payoff.py` | None (external-only imports) | Moved, content unchanged |
| `packages/quantlab_engine/processes/__init__.py` | `src/quantlab/engine/processes/__init__.py` | None | Moved |
| `packages/quantlab_engine/processes/gbm.py` | `src/quantlab/engine/processes/gbm.py` | None | Moved, content unchanged |
| `packages/quantlab_engine/random/__init__.py` | `src/quantlab/engine/random/__init__.py` | None | Moved |
| `packages/quantlab_engine/random/generators.py` | `src/quantlab/engine/random/generators.py` | None | Moved, content unchanged |
| `packages/quantlab_engine/risk/__init__.py` | `src/quantlab/engine/risk/__init__.py` | None | Moved |
| `packages/quantlab_engine/risk/metrics.py` | `src/quantlab/engine/risk/metrics.py` | None | Moved, content unchanged |
| `packages/analytics/__init__.py` | `src/quantlab/analytics/__init__.py` | None | Moved |
| `packages/analytics/returns.py` | `src/quantlab/analytics/returns.py` | None | Moved, content unchanged |
| `packages/market_data/__init__.py` | `src/quantlab/market_data/__init__.py` | None | Moved |
| `packages/market_data/normalization/__init__.py` | `src/quantlab/market_data/normalization/__init__.py` | None | Moved |
| `packages/market_data/normalization/ohlcv.py` | `src/quantlab/market_data/normalization/ohlcv.py` | None | Moved, content unchanged |
| `packages/market_data/providers/__init__.py` | `src/quantlab/market_data/providers/__init__.py` | None | Moved |
| `packages/market_data/providers/base.py` | `src/quantlab/market_data/providers/base.py` | None | Moved, content unchanged |
| `packages/shared_schemas/__init__.py` | `src/quantlab/schemas/__init__.py` | None | Moved |
| `packages/shared_schemas/instruments.py` | `src/quantlab/schemas/instruments.py` | None | Moved, content unchanged |
| `apps/api/app/__init__.py` | `src/quantlab/api/__init__.py` | None | Moved |
| `apps/api/app/main.py` | `src/quantlab/api/main.py` | `apps.api.app.routes.*` → `quantlab.api.routes.*` (2 lines) | Moved, **edited** |
| `apps/api/app/core/config.py` | `src/quantlab/api/core/config.py` | None | Moved, content unchanged |
| `apps/api/app/db/session.py` | `src/quantlab/api/db/session.py` | `apps.api.app.core.config` → `quantlab.api.core.config` (1 line) | Moved, **edited** |
| `apps/api/app/routes/__init__.py` | `src/quantlab/api/routes/__init__.py` | None | Moved |
| `apps/api/app/routes/health.py` | `src/quantlab/api/routes/health.py` | None | Moved, content unchanged |
| `apps/api/app/routes/instruments.py` | `src/quantlab/api/routes/instruments.py` | `packages.shared_schemas.instruments` → `quantlab.schemas.instruments` (1 line) | Moved, **edited** |
| `apps/api/app/services/simulation_service.py` | `src/quantlab/api/services/simulation_service.py` | None | Moved, content unchanged |

**New files created** (did not exist before, required by the approved target tree):
`src/quantlab/__init__.py` (the project had no single top-level package root before — `apps` and `packages`
were two separate roots); `src/quantlab/api/core/__init__.py`, `src/quantlab/api/db/__init__.py`,
`src/quantlab/api/services/__init__.py` (these three subdirectories were implicit namespace packages before —
reachable via dotted import because Python 3 allows this even without an `__init__.py`, but not regular
packages; the approved target tree explicitly shows each with its own `__init__.py`, converting them to
regular packages, which is also more reliably discovered by setuptools' package finder).

**Test files updated (not moved — `tests/` stays at the project root):**

| File | Import change |
|---|---|
| `tests/integration/test_api.py` | `from apps.api.app.main import app` → `from quantlab.api.main import app` |
| `tests/unit/test_engine.py` | 3 import lines: `packages.quantlab_engine.*` → `quantlab.engine.*` |
| `tests/unit/test_market_data.py` | `packages.market_data.normalization.ohlcv` → `quantlab.market_data.normalization.ohlcv` |
| `tests/unit/test_risk.py` | `packages.quantlab_engine.risk.metrics` → `quantlab.engine.risk.metrics` |

**Non-Python files updated:**

| File | Change |
|---|---|
| `pyproject.toml` | `[tool.setuptools.packages.find]`: `where=["."]`,`include=["apps*","packages*"]` → `where=["src"]`,`include=["quantlab*"]`; added `[tool.setuptools.package-dir] ""="src"`; `[tool.pytest.ini_options] pythonpath`: `["."]` → `["src"]` |
| `README.md` | Quick-start command: `uvicorn apps.api.app.main:app --reload` → `uvicorn quantlab.api.main:app --reload` |

## 4. Packaging configuration changes

Exact `pyproject.toml` diff (3 sections):
```toml
[tool.setuptools.packages.find]
-where = ["."]
-include = ["apps*", "packages*"]
+where = ["src"]
+include = ["quantlab*"]
+[tool.setuptools.package-dir]
+"" = "src"
[tool.pytest.ini_options]
testpaths = ["tests"]
-pythonpath = ["."]
+pythonpath = ["src"]
```

**`uv.lock` regeneration: checked, found not necessary.** Re-running `uv lock` against the updated
`pyproject.toml` in an isolated scratch copy produced a **byte-identical** `uv.lock` to the one already
committed in Step 1.2 — this packaging-layout change does not affect the resolved dependency graph in any
way, since `uv.lock` records external package resolutions and a path reference to the local project, not the
local project's own internal file layout. Evidence in
`docs/phase-1/STEP_1_3_MIGRATION_VALIDATION.md §2`. **`uv.lock` itself was not modified.**

## 5. Deviation from the approved plan — explicitly disclosed (per the rollback safeguards)

**Finding**: `packages/{analytics,market_data,quantlab_engine}` and `apps/api/app/` each contained one or
more subdirectories holding only a Phase-0 "planned module" `README.md` placeholder (zero code): `packages/
analytics/{correlation,distributions,volatility}/`, `packages/market_data/{ingestion,quality,storage}/`,
`packages/quantlab_engine/{portfolio,simulation,validation,variance_reduction}/`, `apps/api/app/
{repositories,schemas,workers}/`. **None of these appears in the owner-approved target tree**, and none had
any code for this migration to move.

**Decision taken**: per the rollback safeguards' explicit instruction ("stop if unexpected source files or
ambiguous mappings are discovered" and "avoid destructive bulk deletion"), these 13 placeholder directories
were **left exactly where they are**, under their original paths (`packages/*`, `apps/api/app/*`), rather
than deleted or relocated to a guessed-at destination. They contain no importable code, so they create **no
duplicate implementation** and **no import-boundary risk** — confirmed by the repo-wide stale-import search
in §3 finding zero remaining `.py` references to any old path. The two now-otherwise-empty root markers,
`packages/__init__.py` and `apps/api/__init__.py` (both already empty, both pre-dating this step, timestamps
unchanged), were likewise left in place for the same non-destructive reasoning, since removing them would
not recover any functional benefit while their parent directories still legitimately exist for the
not-yet-migrated placeholder content.

**This is a deviation from the plan's literal before/after trees** (which implied `apps/api/` and `packages/`
would disappear entirely) **and is reported here explicitly**, not silently resolved. **Recommendation for
the owner**: decide, in a future phase, where each of these 13 placeholder modules' eventual code should live
under `src/quantlab/` (most plausibly: `analytics/correlation`, `analytics/distributions`,
`analytics/volatility`; `market_data/ingestion`, `market_data/quality`, `market_data/storage`; `engine/
portfolio`, `engine/simulation`, `engine/validation`, `engine/variance_reduction`; and, for the API-level
stubs, `api/repositories`, `api/schemas` [distinct from the domain-level `quantlab/schemas`], `api/workers`) —
**this document proposes that mapping for future reference only; it was not applied.**

## 6. What was not done (explicitly out of scope, confirmed not touched)

ADR-014 import-boundary enforcement tooling — not added. ADR-015 enforcement beyond what already existed —
not added. No database model or migration created. No authentication added. No new API endpoint added. No
simulation engine functionality added. No new quantitative model added. No market-data provider integration
added. No Redis/Celery/new infrastructure added. The frontend was not redesigned or touched at all. The
pandas-3 test regression was **not** fixed. The frontend TypeScript build error was **not** fixed.
