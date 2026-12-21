# Phase 1, Step 1.4 — Independent Review & Evidence Package

| Field | Value |
|---|---|
| Package date | 2026-12-21 |
| Purpose | Evidence package for independent acceptance review of **Phase 1, Step 1.4 — Import-Boundary Enforcement** |
| Decision maker | ChatGPT / Project Owner (this document's recommendation is **not** owner approval) |
| Task type | Read-only evidence collection & verification (no code/config/ADR/lockfile changes) |
| Recommendation | **`ACCEPT`** (with two minor non-blocking notes documented in §9–§10) |

---

## 1. Inspected Repository Files (Read Fresh from Disk)

All eight required files were read directly from disk in this pass:

| # | Path | Key Verified Content |
|---|---|---|
| 1 | `.importlinter` | 166 lines. `root_packages = quantlab, tests`; `include_external_packages = True`. 10 `forbidden` contracts (9 production, 1 unit-test). |
| 2 | `docs/phase-1/STEP_1_4_IMPLEMENTATION.md` | 98 lines. Documents ADR-014 approval, `import-linter==2.18` dev dep, 5 new locked packages, all 10 contracts, `docs/ARCHITECTURE.md` fixes, CI handoff (`uv run --frozen --extra dev lint-imports`), and known limitations. |
| 3 | `docs/phase-1/STEP_1_4_VALIDATION.md` | 107 lines. Records `uv lock`, `uv sync`, clean `lint-imports` (`10 kept, 0 broken`), 5 negative probes (all exit `1`), post-cleanup clean re-check (exit `0`), `pytest -v` (`9 passed, 1 failed`), and API smoke tests. |
| 4 | `docs/audits/PHASE_1_STEP_1_4_IMPLEMENTATION_AUDIT.md` | 61 lines. 15-item acceptance checklist (all `PASS`), exact file inventory, zero deviations, status `STEP 1.4 COMPLETE — AWAITING OWNER REVIEW`. |
| 5 | `pyproject.toml` | 29 lines. `requires-python = ">=3.12,<3.13"`. `"import-linter>=2.0"` appears **only** in `[project.optional-dependencies].dev` (line 17). Runtime `dependencies` (lines 10–15) contain no import-linter or test tooling. |
| 6 | `uv.lock` | `121999` bytes; SHA-256 `337225499E24943891EF5BFCD4E5A190012BE0AF1F96754E3BCD768066CF526B`. `uv lock --check` exited `0` (`Resolved 55 packages in 50ms`). |
| 7 | `docs/DECISIONS.md` | 117 lines. Row 22 records `014 | Mechanical enforcement of module dependency direction (...) | **Accepted with Conditions** | 2026-12-21`. |
| 8 | `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md` | 234 lines. Line 80 records ADR-014 `**Accepted with Conditions (2026-12-21)**` with all 6 conditions. Summary table row 210 matches. **ADR-015** (row 211) and **ADR-019** (row 215) remain **`Proposed`**. |

---

## 2. Contract-by-Contract Verification (`.importlinter`)

All 10 contracts use `type = forbidden` with `root_packages = quantlab, tests` and `include_external_packages = True`.

| # | Contract ID | Contract Name | Source Module(s) | Forbidden Modules | Live Result |
|---|---|---|---|---|---|
| 1 | `schemas_is_leaf` | Schemas is a leaf contract package | `quantlab.schemas` | `quantlab.api`, `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings`, `pandas`, `numpy`, `scipy` | KEPT |
| 2 | `engine_isolation` | Quantitative engine isolation (ADR-002 / ADR-014) | `quantlab.engine` | `quantlab.api`, `quantlab.analytics`, `quantlab.market_data`, `quantlab.schemas`, `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings`, `pandas`, `httpx`, `requests`, `urllib`, `socket`, `subprocess`, `sqlite3` | KEPT |
| 3 | `analytics_isolation` | Analytics isolation (pandas allowed, no API/DB/market_data/engine) | `quantlab.analytics` | `quantlab.api`, `quantlab.market_data`, `quantlab.engine`, `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings` | KEPT |
| 4 | `market_data_isolation` | Market data isolation (no API/DB/engine/analytics) | `quantlab.market_data` | `quantlab.api`, `quantlab.engine`, `quantlab.analytics`, `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings` | KEPT |
| 5 | `api_core_isolation` | API core config is a leaf package | `quantlab.api.core` | `quantlab.api.db`, `quantlab.api.routes`, `quantlab.api.services`, `quantlab.api.main`, `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, `quantlab.schemas` | KEPT |
| 6 | `api_db_isolation` | API db depends only on core and schemas | `quantlab.api.db` | `quantlab.api.routes`, `quantlab.api.services`, `quantlab.api.main`, `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data` | KEPT |
| 7 | `api_services_isolation` | API services cannot import routes or main | `quantlab.api.services` | `quantlab.api.routes`, `quantlab.api.main` | KEPT |
| 8 | `api_routes_isolation` | API routes must go through services (no direct engine/analytics/market_data/db) | `quantlab.api.routes` | `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, `quantlab.api.db`, `quantlab.api.main` | KEPT |
| 9 | `api_main_isolation` | API main assembles core and routes only | `quantlab.api.main` | `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, `quantlab.api.db` | KEPT |
| 10 | `unit_tests_isolation` | Unit tests remain zero-infrastructure (no api/web/db imports) | `tests.unit` | `quantlab.api`, `fastapi`, `starlette`, `sqlalchemy`, `alembic`, `psycopg` | KEPT |

*Note on `tests.integration`:* Intentionally unrestricted so integration tests may import the full API/DB stack.

---

## 3. Live `lint-imports` Execution Evidence

```text
$ uv run --frozen --extra dev lint-imports
Analyzed 46 files, 33 dependencies.
-----------------------------------
Schemas is a leaf contract package KEPT
Quantitative engine isolation (ADR-002 / ADR-014) KEPT
Analytics isolation (pandas allowed, no API/DB/market_data/engine) KEPT
Market data isolation (no API/DB/engine/analytics) KEPT
API core config is a leaf package KEPT
API db depends only on core and schemas KEPT
API services cannot import routes or main KEPT
API routes must go through services (no direct engine/analytics/market_data/db)KEPT
API main assembles core and routes only KEPT
Unit tests remain zero-infrastructure (no api/web/db imports) KEPT

Contracts: 10 kept, 0 broken.
EXIT_CODE=0
```

---

## 4. Five Negative-Probe Results (Documented Evidence)

Recorded in `docs/phase-1/STEP_1_4_VALIDATION.md §3`:

| # | Case | Probe File | Import | Exit Code | Contract Reported Broken | Left on Disk? |
|---|---|---|---|---|---|---|
| 1 | `engine → fastapi` | `src/quantlab/engine/_probe_neg_1.py` | `import fastapi` | `1` | `Quantitative engine isolation (ADR-002 / ADR-014)` | No |
| 2 | `engine → pandas` | `src/quantlab/engine/_probe_neg_2.py` | `import pandas` | `1` | `Quantitative engine isolation (ADR-002 / ADR-014)` | No |
| 3 | `market_data → engine` | `src/quantlab/market_data/_probe_neg_3.py` | `import quantlab.engine` | `1` | `Market data isolation (no API/DB/engine/analytics)` | No |
| 4 | `api.routes → engine` | `src/quantlab/api/routes/_probe_neg_4.py` | `import quantlab.engine` | `1` | `API routes must go through services (no direct engine/analytics/market_data/db)` | No |
| 5 | `tests.unit → quantlab.api` | `tests/unit/test_probe_neg_5.py` | `import quantlab.api` | `1` | `Unit tests remain zero-infrastructure (no api/web/db imports)` | No |

**Live probe-file absence check (run in this pass):**
```text
Get-ChildItem -Path src, tests -Recurse -Filter "*probe*" -ErrorAction SilentlyContinue
(no output — zero probe files remain)
```

---

## 5. Dependency & Lockfile Verification

- `pyproject.toml` line 17:
  `dev = ["pytest>=8.3", "pytest-cov>=5", "httpx>=0.27", "ruff>=0.6", "mypy>=1.11", "import-linter>=2.0"]`
- Runtime `dependencies` (lines 10–15): unchanged; `import-linter` is strictly development-only.
- Live lockfile check:
  ```text
  $ uv lock --check
  Resolved 55 packages in 50ms
  UV_LOCK_CHECK_EXIT=0
  ```
- Size & SHA-256 of `uv.lock`:
  - Size: `121999` bytes (matches `STEP_1_4_IMPLEMENTATION.md §2`).
  - SHA-256: `337225499E24943891EF5BFCD4E5A190012BE0AF1F96754E3BCD768066CF526B` (matches `STEP_1_4_IMPLEMENTATION.md §2`).

---

## 6. Backend Test Results & Known Baseline Failure

Executed fresh in this pass:

```text
$ uv run --frozen --extra dev pytest
platform win32 -- Python 3.12.14, pytest-9.2.0, pluggy-1.7.0
rootdir: D:\Quants\Projects\monte-carlo-quantlab
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, cov-7.1.0
collected 10 items

tests\integration\test_api.py ..                                         [ 20%]
tests\unit\test_engine.py ....                                           [ 60%]
tests\unit\test_market_data.py F.                                        [ 80%]
tests\unit\test_risk.py ..                                               [100%]

FAILED tests\unit\test_market_data.py::test_valid_ohlcv - AssertionError: assert 'datetime64[us, UTC]' == 'datetime64[ns, UTC]'
1 failed, 9 passed, 1 warning in 1.62s
EXIT_CODE=1
```

Warning: `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.`

The single failure (`test_valid_ohlcv`) is **identical** to the pre-existing pandas-3 timestamp-resolution baseline failure.

---

## 7. API Smoke-Test Results

Executed fresh via `TestClient(app)` against `quantlab.api.main:app`:

- `GET /health` → `200` `{'status': 'ok'}`
- `GET /api/v1/instruments` → `200`, count `9` (first item: `{'symbol': 'PSO', 'name': 'Pakistan State Oil', 'asset_class': 'equity', 'market': 'PSX', 'quote_currency': 'PKR', 'exchange_timezone': None, 'calendar_id': None, 'provider_symbol': None}`)
- `GET /` → `200` `{'name': 'Monte Carlo QuantLab API', 'docs': '/docs'}`

---

## 8. Git State Verification

Executed fresh in this pass (prior to writing this review package):

```text
$ git status --short --branch
## No commits yet on main
?? .env.example
?? .gitignore
?? .importlinter
?? CHANGELOG.md
?? README.md
?? apps/
?? docker-compose.yml
?? docs/
?? infrastructure/
?? packages/
?? pyproject.toml
?? research/
?? scripts/
?? src/
?? tests/
?? uv.lock

$ git remote -v
(empty — no remote)

$ git diff --cached --stat
(empty — nothing staged)
```

No files staged, no commits created, no remote configured, nothing pushed.

---

## 9. Discrepancies Found

- **None material.** Contract names, source/forbidden modules, `uv.lock` size & SHA-256, `pyproject.toml` dev-only placement, ADR-014 status (`Accepted with Conditions`), ADR-015/ADR-019 status (`Proposed`), pytest baseline, and API responses all match across `.importlinter`, `STEP_1_4_IMPLEMENTATION.md`, `STEP_1_4_VALIDATION.md`, `PHASE_1_STEP_1_4_IMPLEMENTATION_AUDIT.md`, and live disk inspection.

---

## 10. Limitations & Unverified Claims in This Pass

1. **Negative probes not re-run during this read-only pass:** Because this evidence-collection task explicitly forbids modifying repository files (even temporarily), the 5 negative-probe results in §4 rely on the recorded outputs in `STEP_1_4_VALIDATION.md §3` rather than re-creating probe files.
2. **Minor contract strictness observation (`api_main_isolation`):** Contract #9 forbids `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, and `quantlab.api.db`, but does not explicitly forbid `quantlab.api.services` or `quantlab.schemas`. Today `quantlab/api/main.py` imports only `fastapi` and `quantlab.api.routes.*`.
3. **Inherent static-analysis limits (by design):** `import-linter` does not detect `importlib.import_module()` dynamic imports. Runtime I/O (`open()`) and RNG purity belong to **ADR-015** (`Proposed`), and CI wiring belongs to **Step 1.8**.

---

## 11. Recommendation

> **Post-review update (2026-12-21):** The historical sections above accurately reflect the original **10-contract** review snapshot taken prior to the contract precision check. Following independent review of observation #2 in §10, an **11th contract** (`api_main_direct_isolation`, `allow_indirect_imports = True`) was added to `.importlinter` without weakening `api_main_isolation` or modifying any other contract. All 3 precision-check probes passed their expected outcomes (Probes A & B exit `1`, transitive Probe C exit `0`), and the final clean run reports **`11 kept, 0 broken`**. See `docs/phase-1/STEP_1_4_FINAL_CONTRACT_REVIEW.md` and `docs/phase-1/STEP_1_4_FINAL_ACCEPTANCE_EVIDENCE.md`.

**Recommendation:** **`ACCEPT`** (non-binding — ChatGPT / project owner makes the final acceptance decision).

Step 1.4 satisfies every ADR-014 condition and acceptance criterion with verified live evidence, consistent lockfile, zero regressions, zero unrelated changes, and clean ADR governance state.
