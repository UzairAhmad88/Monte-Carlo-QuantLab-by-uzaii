# Phase 1, Step 1.4 — Validation Evidence

Every command below was executed on 2026-12-21 against the live workspace.

---

## 1. Lockfile & Sync

```text
$ uv lock
Resolved 55 packages in 1.27s
Added grimp v3.21
Added import-linter v2.18
Added markdown-it-py v4.4.0
Added mdurl v0.1.2
Added rich v15.0.0

$ uv sync --frozen --extra dev
Installed 6 packages in 261ms (including monte-carlo-quantlab editable)

$ uv run --frozen --extra dev lint-imports --version
import-linter 2.18
```

Diff of locked `name==version` pairs before vs. after `uv lock`: **only** the 5 packages above added; **zero** unrelated upgrades.

---

## 2. Clean Repository Import-Linter Check (Initial 10-Contract Baseline)

> *Historical record:* The initial Step 1.4 run below verified the original 10 contracts. See §2.1 for the final 11-contract verification after adding `api_main_direct_isolation`.

```text
$ uv run --frozen --extra dev lint-imports
(exit code 0)
Analyzed 46 files, 33 dependencies.
-----------------------------------
Schemas is a leaf contract package KEPT
Quantitative engine isolation (ADR-002 / ADR-014) KEPT
Analytics isolation (pandas allowed, no API/DB/market_data/engine) KEPT
Market data isolation (no API/DB/engine/analytics) KEPT
API core config is a leaf package KEPT
API db depends only on core and schemas KEPT
API services cannot import routes or main KEPT
API routes must go through services (no direct engine/analytics/market_data/db) KEPT
API main assembles core and routes only KEPT
Unit tests remain zero-infrastructure (no api/web/db imports) KEPT

Contracts: 10 kept, 0 broken.
```

### 2.1 Final 11-Contract Update (`api_main_direct_isolation`)

Following independent review, `api_main_direct_isolation` (`allow_indirect_imports = True`, forbidding direct imports of `quantlab.api.services` and `quantlab.schemas` from `quantlab.api.main`) was added without weakening `api_main_isolation`'s transitive bans. Three additional probes confirmed behavior (`docs/phase-1/STEP_1_4_FINAL_CONTRACT_REVIEW.md §4`):

| Probe | Case | Exit Code | Result |
|---|---|---|---|
| A (negative) | `api.main` directly imports `quantlab.api.services` | `1` | `api_main_direct_isolation` BROKEN (`10 kept, 1 broken`) |
| B (negative) | `api.main` directly imports `quantlab.schemas` | `1` | `api_main_direct_isolation` BROKEN (`10 kept, 1 broken`) |
| C (positive transitive) | `api.main → api.routes._probe_transitive_svc → quantlab.api.services` | `0` | `api_main_direct_isolation` KEPT (`11 kept, 0 broken`) |

Final clean run: **`EXIT_CODE: 0` — `Analyzed 46 files, 33 dependencies. Contracts: 11 kept, 0 broken.`**

---

## 3. Negative Architectural Tests (All 5 Required Cases)

Each probe file was created temporarily, tested with `uv run --frozen --extra dev lint-imports`, and removed immediately in a `finally` block.

| # | Case | Temporary Probe File | Import | Exit Code | Broken Contract Reported | Removed? |
|---|---|---|---|---|---|---|
| 1 | `engine → fastapi` | `src/quantlab/engine/_probe_neg_1.py` | `import fastapi` | **`1`** | `Quantitative engine isolation (ADR-002 / ADR-014)` (`quantlab.engine is not allowed to import fastapi`) | Yes |
| 2 | `engine → pandas` | `src/quantlab/engine/_probe_neg_2.py` | `import pandas` | **`1`** | `Quantitative engine isolation (ADR-002 / ADR-014)` (`quantlab.engine is not allowed to import pandas`) | Yes |
| 3 | `market_data → engine` | `src/quantlab/market_data/_probe_neg_3.py` | `import quantlab.engine` | **`1`** | `Market data isolation (no API/DB/engine/analytics)` (`quantlab.market_data is not allowed to import quantlab.engine`) | Yes |
| 4 | `api.routes → engine` | `src/quantlab/api/routes/_probe_neg_4.py` | `import quantlab.engine` | **`1`** | `API routes must go through services (no direct engine/analytics/market_data/db)` (`quantlab.api.routes is not allowed to import quantlab.engine`) | Yes |
| 5 | `tests.unit → quantlab.api` | `tests/unit/test_probe_neg_5.py` | `import quantlab.api` | **`1`** | `Unit tests remain zero-infrastructure (no api/web/db imports)` (`tests.unit is not allowed to import quantlab.api`) | Yes |

Post-cleanup re-check:
```text
EXIT_CODE: 0
Analyzed 46 files, 33 dependencies.
Contracts: 10 kept, 0 broken.
```

---

## 4. Backend Test Suite Regression Check

```text
$ uv run --frozen --extra dev pytest -v
(exit code 1 — unchanged baseline)
platform win32 -- Python 3.12.14, pytest-9.2.0, pluggy-1.7.0
collected 10 items

tests/integration/test_api.py::test_health PASSED                        [ 10%]
tests/integration/test_api.py::test_instruments PASSED                   [ 20%]
tests/unit/test_engine.py::test_rng_reproducible PASSED                  [ 30%]
tests/unit/test_engine.py::test_gbm_positive_and_mean PASSED             [ 40%]
tests/unit/test_engine.py::test_call_payoff PASSED                       [ 50%]
tests/unit/test_engine.py::test_discounted_mean PASSED                   [ 60%]
tests/unit/test_market_data.py::test_valid_ohlcv FAILED                  [ 70%]
tests/unit/test_market_data.py::test_invalid_high PASSED                 [ 80%]
tests/unit/test_risk.py::test_var_es_ordering PASSED                     [ 90%]
tests/unit/test_risk.py::test_empty_rejected PASSED                      [100%]

FAILED tests/unit/test_market_data.py::test_valid_ohlcv - AssertionError: assert 'datetime64[us, UTC]' == 'datetime64[ns, UTC]'
1 failed, 9 passed, 1 warning in 1.74s
```

Baseline preserved identically. Not suppressed, not weakened, not fixed in this step.

---

## 5. Package Import & API Startup Check

```text
quantlab.__file__: D:\Quants\Projects\monte-carlo-quantlab\src\quantlab\__init__.py
/health: 200 {'status': 'ok'}
/api/v1/instruments: 200 9
/: 200 {'name': 'Monte Carlo QuantLab API', 'docs': '/docs'}
```
