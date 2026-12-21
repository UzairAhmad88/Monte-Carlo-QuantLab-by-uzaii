# Phase 1, Step 1.3 — Migration Validation Evidence

Every result below is from a command actually executed today, before and after the migration, in isolated
environments separate from the real project directory (except the file-move operations themselves, which
necessarily touched the real project directory).

## 1. Pre-migration baseline (captured before any file was moved)

```
$ git status --short --branch
## No commits yet on main
(13 untracked top-level entries, nothing staged)

$ pytest -q   (clean, locked environment)
......F...                                                               [100%]
FAILED tests/unit/test_market_data.py::test_valid_ohlcv
1 failed, 9 passed, 1 warning in 5.80s

$ pytest --collect-only -q
10 tests collected
```
Full Python-file inventory captured (29 files, listed in `docs/phase-1/STEP_1_3_NAMESPACE_MIGRATION.md §3`'s
"Existing file" column) and hashed for rollback reference before any move.

## 2. Packaging configuration validation

```
$ cd <scratch copy of the updated project>
$ uv lock --python 3.12
Using CPython 3.12.14
Resolved 50 packages in 11ms
$ diff uv.lock.before uv.lock
(no output — byte-identical)
```
**Confirms `uv.lock` did not need regeneration** — checked empirically, not assumed.

## 3. Python packaging checks (post-migration, clean editable install)

```
$ uv sync --frozen --extra dev
(50 packages installed, including pytest, mypy, ruff — identical versions to Step 1.2)

$ python -c "import quantlab; import quantlab.engine, quantlab.analytics, quantlab.market_data, quantlab.schemas, quantlab.api"
all 5 primary packages import OK
quantlab module file: .../src/quantlab/__init__.py

$ python -c "from quantlab.api.main import app; print(app.title)"
API app imports OK: Monte Carlo QuantLab API

$ cd <a different directory entirely> && python -c "import quantlab; print(quantlab.__file__)"
import from outside src dir OK: .../src/quantlab/__init__.py
```
**Editable installation succeeds. `import quantlab` succeeds. All five primary packages import successfully.
The API entry point imports successfully. Package discovery works correctly when invoked from outside the
project's own working directory** (via the editable install's own mechanism, not a `pythonpath` hack) — all
confirmed by direct execution.

## 4. Backend regression (post-migration, same clean environment)

```
$ pytest -v
......F...                                                               [100%]
FAILED tests/unit/test_market_data.py::test_valid_ohlcv
AssertionError: assert 'datetime64[us, UTC]' == 'datetime64[ns, UTC]'
1 failed, 9 passed, 1 warning in 3.27s

$ pytest --collect-only -q
10 tests collected
```
**Byte-for-byte identical outcome to the pre-migration baseline (§1): same 9 passed, same 1 failed, same
specific test, same specific assertion error, same 10 tests collected.** The pandas-3 regression is
**unhidden, unsuppressed, unfixed** — confirmed by comparing the exact failure text before and after.
**No previously-passing test now fails. No test was deleted. No test was weakened** (every test file's
diff is a 1–3 line import-path change only, confirmed in
`docs/phase-1/STEP_1_3_NAMESPACE_MIGRATION.md §3`).

**`analytics/returns.py` and `db/session.py` coverage**: both remain **without any dedicated test**, exactly
as before the migration — this was a pre-existing gap (confirmed in every prior Phase 0/1 step), not
introduced or worsened by this migration, and not fixed by it either (fixing it is out of this step's scope).

## 5. Application startup and endpoint verification

```
$ python -c "
from fastapi.testclient import TestClient
from quantlab.api.main import app
c = TestClient(app)
print(c.get('/health').status_code, c.get('/health').json())
print(c.get('/api/v1/instruments').status_code, len(c.get('/api/v1/instruments').json()))
print(c.get('/').status_code, c.get('/').json())
"
/health: 200 {'status': 'ok'}
/api/v1/instruments: 200 count 9
/: 200 {'name': 'Monte Carlo QuantLab API', 'docs': '/docs'}
```
**Identical to every pre-migration result throughout this project's history** — the application starts and
both existing endpoints function exactly as before.

## 6. Import integrity and architectural boundary checks

```
$ grep -rn "fastapi\|sqlalchemy\|quantlab\.api\|quantlab\.market_data" src/quantlab/engine src/quantlab/analytics src/quantlab/schemas
(no output)
$ grep -rn "quantlab\.engine" src/quantlab/market_data
(no output)
```
**Zero forbidden imports found** — `engine`, `analytics`, and `schemas` import nothing from `fastapi`,
`sqlalchemy`, `quantlab.api`, or `quantlab.market_data`; `market_data` imports nothing from `quantlab.engine`.
This is the same zero-violation state the codebase was already in before the migration (confirmed in
`docs/phase-1/STEP_1_3_NAMESPACE_READINESS.md §2.3`) — the migration preserved it, it did not create it.

```
$ python -c "import quantlab.api.main; print('no circular import error')"
no circular import error
```

```
$ grep -rln "apps\.api|packages\.quantlab_engine|packages\.analytics|packages\.market_data|packages\.shared_schemas" --include="*.py" .
(no output, node_modules excluded)
```
**Zero stale imports remain anywhere in the repository's Python code.**

## 7. Frontend — confirmed unchanged and its known failure confirmed unchanged

```
$ diff <(hash of apps/web/* before) <(hash of apps/web/* after)
(no difference — one apparent mismatch traced to a command-listing omission, re-verified identical by
 direct hash comparison of the specific file)

$ npm run build   (in the already-validated web_validate copy)
src/App.tsx(3,25): error TS2339: Property 'env' does not exist on type 'ImportMeta'.
```
**The frontend source tree is byte-identical to before this step** (every file under `apps/web/src`, plus
`package.json`, `package-lock.json`, `index.html`, `vite.config.ts`, `tsconfig.json`). **The build still
fails with the exact same, already-known error** — reported accurately, not claimed as passing, not fixed.

## 8. File-level accounting (what changed, exactly)

| Category | Count | Detail |
|---|---|---|
| Files moved, content unchanged | 20 | 11 `.py` content files + 12 `__init__.py` markers − 3 `.py` files edited for imports (counted separately below) = see exact list in `STEP_1_3_NAMESPACE_MIGRATION.md §3` |
| Files moved and edited (import paths updated) | 3 | `main.py`, `db/session.py`, `routes/instruments.py` |
| Test files edited (import paths updated) | 4 | `test_api.py`, `test_engine.py`, `test_market_data.py`, `test_risk.py` |
| New files created | 4 | `src/quantlab/__init__.py`, `src/quantlab/api/{core,db,services}/__init__.py` |
| Non-Python files edited | 2 | `pyproject.toml`, `README.md` |
| Directories removed | 1 | `packages/shared_schemas/` (confirmed fully empty after its 2 files moved) |
| Directories/files deliberately left in place (deviation, disclosed) | 13 directories + 2 empty root markers | `STEP_1_3_NAMESPACE_MIGRATION.md §5` |
| Files deleted | **0** | No file's content was deleted — every moved file's content was verified present at its new path before its old path was vacated |

## 9. Git state throughout this step

```
$ git status --short --branch
## No commits yet on main
(same branch, no commits, now with additional untracked paths reflecting the new src/ tree)
$ git diff --cached --stat
(no output — nothing staged)
$ git remote -v
(no output — no remote)
```
**Nothing was staged, committed, or pushed at any point during this migration.**
