# Phase 1, Step 1.3 — Migration Plan (Proposed, Not Executed)

## 1. File-by-file migration mapping

Every existing Python source file, mapped 1:1 — no file is split, merged, or newly invented beyond the
`__init__.py` markers a new directory structurally requires.

| Existing file | Proposed destination | Import changes | Reason | Risk |
|---|---|---|---|---|
| `apps/__init__.py` | *(removed — no longer a package root)* | N/A | `src/` layout has one top package, `quantlab` | Low |
| `apps/api/__init__.py` | *(removed)* | N/A | Same | Low |
| `apps/api/app/__init__.py` | `src/quantlab/api/__init__.py` | None (empty file) | Direct move | Low |
| `apps/api/app/core/config.py` | `src/quantlab/api/core/config.py` | None (no internal project import) | Direct move | Low |
| `apps/api/app/db/session.py` | `src/quantlab/api/db/session.py` | `from apps.api.app.core.config import settings` → `from quantlab.api.core.config import settings` | Direct move + path rename | Low — unused by any caller today, so a missed edit here would not surface as a test failure; **extra manual verification required precisely because nothing currently exercises this file** |
| `apps/api/app/main.py` | `src/quantlab/api/main.py` | Two `from apps.api.app.routes.*` → `from quantlab.api.routes.*` | Direct move + path rename | Medium — this file is exercised by `tests/integration/test_api.py`; a missed edit surfaces immediately as an import error |
| `apps/api/app/routes/__init__.py` | `src/quantlab/api/routes/__init__.py` | None | Direct move | Low |
| `apps/api/app/routes/health.py` | `src/quantlab/api/routes/health.py` | None (no internal project import) | Direct move | Low |
| `apps/api/app/routes/instruments.py` | `src/quantlab/api/routes/instruments.py` | `from packages.shared_schemas.instruments import Instrument` → `from quantlab.schemas.instruments import Instrument` | Direct move + path rename | Medium — exercised by `tests/integration/test_api.py` |
| `apps/api/app/services/simulation_service.py` | `src/quantlab/api/services/simulation_service.py` | None (no internal project import) | Direct move | Low — unused by any caller today |
| `packages/__init__.py` | *(removed)* | N/A | Same reasoning as `apps/__init__.py` | Low |
| `packages/analytics/__init__.py` | `src/quantlab/analytics/__init__.py` | None | Direct move | Low |
| `packages/analytics/returns.py` | `src/quantlab/analytics/returns.py` | None (no internal project import) | Direct move | Low — **but note: zero tests exercise this file today (confirmed, every prior step)**, so a migration mistake here would not be caught by the existing suite at all |
| `packages/market_data/__init__.py` | `src/quantlab/market_data/__init__.py` | None | Direct move | Low |
| `packages/market_data/normalization/__init__.py` | `src/quantlab/market_data/normalization/__init__.py` | None | Direct move | Low |
| `packages/market_data/normalization/ohlcv.py` | `src/quantlab/market_data/normalization/ohlcv.py` | None (no internal project import) | Direct move | Medium — exercised by `tests/unit/test_market_data.py` |
| `packages/market_data/providers/__init__.py` | `src/quantlab/market_data/providers/__init__.py` | None | Direct move | Low |
| `packages/market_data/providers/base.py` | `src/quantlab/market_data/providers/base.py` | None (no internal project import) | Direct move | Low — no test exercises this abstract class today |
| `packages/quantlab_engine/__init__.py` | `src/quantlab/engine/__init__.py` | None | Direct move | Low |
| `packages/quantlab_engine/pricing/__init__.py` | `src/quantlab/engine/pricing/__init__.py` | None | Direct move | Low |
| `packages/quantlab_engine/pricing/payoff.py` | `src/quantlab/engine/pricing/payoff.py` | None (no internal project import) | Direct move | Medium — exercised by `tests/unit/test_engine.py` |
| `packages/quantlab_engine/processes/__init__.py` | `src/quantlab/engine/processes/__init__.py` | None | Direct move | Low |
| `packages/quantlab_engine/processes/gbm.py` | `src/quantlab/engine/processes/gbm.py` | None (no internal project import) | Direct move | Medium — exercised by `tests/unit/test_engine.py` |
| `packages/quantlab_engine/random/__init__.py` | `src/quantlab/engine/random/__init__.py` | None | Direct move | Low |
| `packages/quantlab_engine/random/generators.py` | `src/quantlab/engine/random/generators.py` | None (no internal project import) | Direct move | Medium — exercised by `tests/unit/test_engine.py` |
| `packages/quantlab_engine/risk/__init__.py` | `src/quantlab/engine/risk/__init__.py` | None | Direct move | Low |
| `packages/quantlab_engine/risk/metrics.py` | `src/quantlab/engine/risk/metrics.py` | None (no internal project import) | Direct move | Medium — exercised by `tests/unit/test_risk.py` |
| `packages/shared_schemas/__init__.py` | `src/quantlab/schemas/__init__.py` | None | Direct move | Low |
| `packages/shared_schemas/instruments.py` | `src/quantlab/schemas/instruments.py` | None (no internal project import) | Direct move | Medium — imported by `routes/instruments.py` |

### 1.1 Test files (updated, not moved — `tests/` keeps its own top-level location)

| Existing file | Import changes required | Risk |
|---|---|---|
| `tests/integration/test_api.py` | `from apps.api.app.main import app` → `from quantlab.api.main import app` | Medium — this is the test that would catch a missed `main.py` edit |
| `tests/unit/test_engine.py` | `from packages.quantlab_engine.*` → `from quantlab.engine.*` (3 import lines) | Medium |
| `tests/unit/test_market_data.py` | `from packages.market_data.normalization.ohlcv import validate_ohlcv` → `from quantlab.market_data.normalization.ohlcv import validate_ohlcv` | Medium |
| `tests/unit/test_risk.py` | `from packages.quantlab_engine.risk.metrics import ...` → `from quantlab.engine.risk.metrics import ...` | Medium |

### 1.2 Non-Python files requiring a change

| File | Change | Reason |
|---|---|---|
| `pyproject.toml` | `[tool.setuptools.packages.find]`: `where=["."]`, `include=["apps*","packages*"]` → `where=["src"]`, `include=["quantlab*"]` (standard `src`-layout packaging); `[tool.pytest.ini_options]`: `pythonpath=["."]` → `pythonpath=["src"]` (or rely on an editable install resolving `quantlab` without a `pythonpath` hack — both are standard options, to be decided at implementation time) | Required for the package to be importable/discoverable at all under the new layout |
| `README.md` | Quick-start command `uvicorn apps.api.app.main:app --reload` → `uvicorn quantlab.api.main:app --reload` | The documented command would otherwise be wrong after the move |

**Neither file above was edited by this review** — both are listed here as required changes *for the
eventual implementation step*, not made now, per this step's explicit restriction.

## 2. Migration risks and mitigations

| Risk | Detail | Mitigation |
|---|---|---|
| Circular import | None exists today (confirmed, `STEP_1_3_NAMESPACE_READINESS.md §2.3`); the move preserves the same one-directional `api → {engine,analytics,market_data,schemas}` relationship | Verify with an explicit `import quantlab.api.main` smoke test after the move (§3) |
| Runtime initialization | `db/session.py`'s module-level `create_engine` call is currently never triggered (unused). The move must not accidentally cause it to be imported (e.g., via an `__init__.py` that eagerly imports submodules) | Keep every `__init__.py` empty, exactly as today, during the move — do not add convenience re-exports as part of this migration |
| Test discovery | `pytest`'s `pythonpath=["."]` would no longer resolve `quantlab` under a `src/` layout without a corresponding change | Update `pythonpath` (or use an editable install) **as part of the same migration commit** that moves the files — the two cannot be split, since neither works without the other |
| Import path breakage | Any import statement not updated breaks immediately and loudly (an `ImportError` at test collection or app startup) — confirmed there are exactly 9 internal-project import statements to update (3 in `apps/api/app/*`, plus the 6 across the 4 test files counted individually) | A full-suite test run immediately after the move catches every missed edit — no silent breakage is possible given this project's current size |
| Deployment/entry-point | The documented `uvicorn` command changes | Update `README.md` in the same commit |
| Database initialization | No actual database is connected in any test today; moving `db/session.py` cannot regress anything that currently runs | None needed beyond the move itself |
| Compatibility | No change to any third-party dependency or its version — this migration touches only first-party file paths | None needed |

## 3. Tests needed to verify the migration (exact acceptance criteria)

| Test | Exact criterion |
|---|---|
| Backend unit tests | `pytest tests/unit` — **must show the identical 9 pass results** it shows today (and the identical, unchanged `test_valid_ohlcv` failure — this migration does not fix it) |
| Integration test | `pytest tests/integration` — `test_health` and `test_instruments` both pass, identical to today |
| Application startup test | `python -c "from quantlab.api.main import app"` succeeds with no `ImportError` |
| API health test | A `TestClient(app).get("/health")` call returns `200 {"status": "ok"}`, identical to today |
| Import-boundary check (manual, since ADR-014's automated tool is explicitly out of this step's scope) | `grep -rn "fastapi\|sqlalchemy\|quantlab.api" src/quantlab/engine src/quantlab/analytics src/quantlab/market_data src/quantlab/schemas` returns **nothing** — confirming the migration did not introduce a boundary violation |
| Circular import check | `python -c "import quantlab.api.main"` completes without a circular-import error |
| Test discovery check | `pytest --collect-only` discovers **exactly 10 tests** (the same count as today) |
| Regression test | A full before/after comparison of `pytest -v` output shows **zero** test outcome changed from pass→fail or fail→pass — this migration must be behavior-preserving in both directions |

**Overall acceptance criterion for the migration step itself**: the full test suite's pass/fail pattern is
byte-for-byte identical before and after (9 passed, 1 failed, the same one), and the frontend build result is
completely unaffected (this migration does not touch `apps/web` at all).

## 4. What this plan does not include

No file has been moved. No import statement has been edited. No `pyproject.toml` or `README.md` edit has been
made. No test has been run against a moved file (there is no moved file yet). This is a design document only.
