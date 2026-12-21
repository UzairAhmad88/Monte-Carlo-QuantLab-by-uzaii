# Phase 1, Step 1.4 — Import-Boundary Enforcement Implementation

| Field | Value |
|---|---|
| Date | 2026-12-21 |
| Governing ADRs | ADR-007 (`Accepted`, Option B), ADR-014 (`Accepted with Conditions`, 2026-12-21) |
| Enforcement tool | `import-linter==2.18` (development-only dependency) |
| Config file | `.importlinter` |
| Runnable command | `uv run --frozen --extra dev lint-imports` |
| CI wiring | Deferred to Step 1.8 (no CI workflow created or modified) |

---

## 1. Owner Approval Recorded

- `docs/DECISIONS.md`: Added ADR-014 summary row with status **`Accepted with Conditions`** (`2026-12-21`).
- `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md`: Updated ADR-014 status in both the decision block and the summary table to **`Accepted with Conditions (2026-12-21)`**, documenting all six owner conditions.
- **ADR-015** and **ADR-019** were **not modified** and remain **`Proposed`**.

---

## 2. Dependency & Lockfile Changes

Added to `[project.optional-dependencies].dev` in `pyproject.toml` (development-only; zero runtime dependency changes):

```toml
dev = ["pytest>=8.3", "pytest-cov>=5", "httpx>=0.27", "ruff>=0.6", "mypy>=1.11", "import-linter>=2.0"]
```

`uv lock` resolved 55 packages and added **only** `import-linter` and its transitive development dependencies (zero unrelated upgrades):

| Package | Version | Role |
|---|---|---|
| `import-linter` | `2.18` | Import-boundary contract runner (`lint-imports`) |
| `grimp` | `3.21` | Import-graph builder (transitive dep of `import-linter`) |
| `rich` | `15.0.0` | Console formatting (transitive dep of `import-linter`) |
| `markdown-it-py` | `4.4.0` | Transitive dep of `rich` |
| `mdurl` | `0.1.2` | Transitive dep of `markdown-it-py` |

`uv.lock`: `121999` bytes, SHA-256 `337225499E24943891EF5BFCD4E5A190012BE0AF1F96754E3BCD768066CF526B`.

---

## 3. `.importlinter` Contracts (ADR-007 Option B)

Configuration root: `root_packages = quantlab, tests` with `include_external_packages = True`.

### Production contracts (`src/quantlab/*`)

| Contract ID | Name | Source | Forbidden |
|---|---|---|---|
| `schemas_is_leaf` | Schemas is a leaf contract package | `quantlab.schemas` | `quantlab.{api,engine,analytics,market_data}`, `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings`, `pandas`, `numpy`, `scipy` |
| `engine_isolation` | Quantitative engine isolation (ADR-002 / ADR-014) | `quantlab.engine` | `quantlab.{api,analytics,market_data,schemas}`, `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings`, `pandas`, `httpx`, `requests`, `urllib`, `socket`, `subprocess`, `sqlite3` |
| `analytics_isolation` | Analytics isolation (pandas allowed, no API/DB/market_data/engine) | `quantlab.analytics` | `quantlab.{api,market_data,engine}`, `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings` |
| `market_data_isolation` | Market data isolation (no API/DB/engine/analytics) | `quantlab.market_data` | `quantlab.{api,engine,analytics}`, `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings` |
| `api_core_isolation` | API core config is a leaf package | `quantlab.api.core` | `quantlab.api.{db,routes,services,main}`, `quantlab.{engine,analytics,market_data,schemas}` |
| `api_db_isolation` | API db depends only on core and schemas | `quantlab.api.db` | `quantlab.api.{routes,services,main}`, `quantlab.{engine,analytics,market_data}` |
| `api_services_isolation` | API services cannot import routes or main | `quantlab.api.services` | `quantlab.api.{routes,main}` |
| `api_routes_isolation` | API routes must go through services | `quantlab.api.routes` | `quantlab.{engine,analytics,market_data}`, `quantlab.api.{db,main}` |
| `api_main_isolation` | API main assembles core and routes only | `quantlab.api.main` | `quantlab.{engine,analytics,market_data}`, `quantlab.api.db` *(transitive enforcement retained)* |
| `api_main_direct_isolation` *(added in final contract precision check)* | API main does not directly import services or schemas | `quantlab.api.main` | `quantlab.api.services`, `quantlab.schemas` (`allow_indirect_imports = True`) |

### Test contracts (`tests/*`)

| Contract ID | Name | Source | Forbidden |
|---|---|---|---|
| `unit_tests_isolation` | Unit tests remain zero-infrastructure | `tests.unit` | `quantlab.api`, `fastapi`, `starlette`, `sqlalchemy`, `alembic`, `psycopg` |

`tests/integration` is intentionally unrestricted so integration tests may exercise the full API/DB stack.

---

## 4. Architecture Documentation Corrections

Updated `docs/ARCHITECTURE.md` §2 to replace obsolete top-level references with the accepted ADR-007 Option B paths:
- `quantlab.api` → `quantlab.api.routes`
- `quantlab.services` → `quantlab.api.services`
- `quantlab.persistence` → `quantlab.api.db`
- Clarified Rule 2: runtime I/O and RNG purity contract is tracked separately under **ADR-015**, while import boundaries are enforced under **ADR-014**.

---

## 5. CI Integration Handoff (Step 1.8)

No CI workflow was created in Step 1.4. When Step 1.8 creates the CI pipeline, run:

```bash
uv run --frozen --extra dev lint-imports
```

Exit code `0` indicates all **11** contracts are kept (9 original production + 1 original unit-test + 1 direct-only `api_main_direct_isolation` added during the final contract precision check); exit code `1` indicates one or more broken contracts.

> **Historical note:** The initial Step 1.4 implementation delivered 10 contracts (9 production + 1 unit-test). Following independent review of `api_main_isolation`, an 11th contract (`api_main_direct_isolation`, `allow_indirect_imports = True`) was added to forbid *direct* imports of `quantlab.api.services` and `quantlab.schemas` from `quantlab.api.main` without weakening the original contract's transitive restrictions or breaking legitimate transitive imports through `quantlab.api.routes`. See `docs/phase-1/STEP_1_4_FINAL_CONTRACT_REVIEW.md`.

---

## 6. Known Limitations

- Dynamic imports via `importlib.import_module()` are not statically detected by `import-linter`.
- Built-in `open()` calls, hidden RNG creation (`np.random.default_rng()`), and runtime side effects are outside ADR-014 scope and remain under **ADR-015** (`Proposed`).
- `tests/` works as an implicit namespace package under `import-linter 2.18` (verified by negative test case 5 without adding `__init__.py` files to `tests/`).
