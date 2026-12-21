# Phase 1, Step 1.2 — Dependency Validation Evidence

Every result below is from a command actually executed today, in a clean environment separate from the
project directory, except for the lock-file-generation commands themselves (which must run against the
project's manifests to produce the project's lock files).

## 1. Lock-file generation (run once, against the project's manifests)

```
$ cd D:/Quants/Projects/monte-carlo-quantlab
$ uv lock --python 3.12
Using CPython 3.12.14
Resolved 50 packages in 1.40s
```
`uv.lock` created (113,731 bytes, 50 packages recorded).

```
$ cd D:/Quants/Projects/monte-carlo-quantlab/apps/web
$ npm install --no-audit --no-fund
added 391 packages in 53s
```
`package-lock.json` created (192,525 bytes, 391 packages recorded).

## 2. Python — clean, isolated environment validation

A fresh copy of `apps/`, `packages/`, `tests/`, `pyproject.toml`, and `uv.lock` was placed in a scratch
directory outside the project, and a **new, isolated** virtual environment was created there (not reusing any
environment from an earlier step):

```
$ uv sync --frozen --extra dev
 + fastapi==0.168.3
 + numpy==2.5.5
 + pandas==3.1.2
 + pydantic==2.14.4
 ... (50 total packages, exactly matching uv.lock)
 + pytest==9.2.0
 + mypy==2.5.0
 + ruff==0.17.8
```

**Installed-version verification:**
```
python 3.12.14 (main, Aug 25 2026, 14:01:42) [MSC v.1944 64 bit (AMD64)]
pandas 3.1.2
numpy 2.5.5
scipy 1.18.1
fastapi 0.168.3
pydantic 2.14.4
sqlalchemy 2.1.10
```
**Identical to the versions observed resolving before any pinning was applied** (`docs/phase-1/
STEP_1_2_DEPENDENCY_STRATEGY.md §1`) — confirming the lock file reproduces the existing environment exactly,
with no silent upgrade or downgrade.

**Backend test suite, run in this clean environment:**
```
......F...                                                               [100%]
FAILED tests/unit/test_market_data.py::test_valid_ohlcv
AssertionError: assert 'datetime64[us, UTC]' == 'datetime64[ns, UTC]'
1 failed, 9 passed, 1 warning in 5.51s
```
**Reported exactly as observed** — the pre-existing pandas-3 regression is present, unchanged, and was
**not** modified, hidden, or fixed, per this step's explicit restriction.

## 3. Frontend — clean installation validation

A fresh copy of `apps/web/package.json` and the newly-created `package-lock.json`, plus the `src/` tree and
config files, was placed in a separate scratch directory, and installed with `npm ci` (which installs
strictly from the lock file, unlike `npm install`):

```
$ npm ci --no-audit --no-fund
added 391 packages in 22s
```
**391 packages — identical count to the original install that generated the lock file.**

**Available scripts** (read directly from `package.json`, not assumed):
```
{"dev":"vite","build":"tsc -b && vite build","preview":"vite preview"}
```
**No `lint` script and no `test` script exist in this project** — reported honestly as `NONE` for both,
rather than fabricating a result for a script that does not exist.

**Build (the only available build-adjacent script):**
```
$ npm run build
src/App.tsx(3,25): error TS2339: Property 'env' does not exist on type 'ImportMeta'.
```
**The build still fails, with the exact same error identified in every prior step.** This is reported
accurately, per this step's explicit instruction not to claim the build passes.

## 4. Dependency consistency check (Python vs. frontend specifications)

No cross-ecosystem dependency exists between the Python backend and the frontend (confirmed by inspection —
neither manifest references the other). "Consistency" here means each ecosystem's own manifest and lock file
agree with each other, which both clean-install runs above confirm (§2, §3): the lock file's recorded
versions are exactly what each clean install actually produced.

## 5. Security and compatibility observations

- `npm install`/`npm ci` reported 2 packages (`es5-ext`, `esbuild`) with install scripts not yet covered by
  an `allowScripts` policy — an informational `npm warn`, not an error; no action was taken on it in this
  step, since it is outside this step's scope (dependency *vulnerability scanning* is a separate, already-
  planned Phase 1 step per `docs/phase-1/PHASE_1_EXECUTION_PLAN.md` Step 1.8).
- `plotly.js`'s previously-confirmed 2 critical `npm audit` advisories are now captured in the locked
  dependency tree exactly as before — **not remediated in this step** (that is Step 1.7's scope), but now at
  least reproducibly pinned rather than silently drifting to a different vulnerable (or non-vulnerable)
  version on a future install.
- No new security exposure was introduced: no secret, credential, or environment file was created or
  modified (confirmed in §6).

## 6. File-level verification (what changed, exactly)

A hash comparison against the Step 1.1 baseline (the same 61-file application set: `apps/`, `packages/`,
`tests/`, `pyproject.toml`, `docker-compose.yml`, `.env.example`, `.gitignore`), **explicitly excluding the
newly-created `node_modules/` directory** (which was never part of the tracked baseline and is git-ignored),
found **exactly three differences**:

| File | Change |
|---|---|
| `pyproject.toml` | Modified (the three specifier changes + `requires-python`, documented in full in `STEP_1_2_DEPENDENCY_STRATEGY.md §3`) |
| `apps/web/package.json` | Modified (the `engines` field addition only) |
| `apps/web/package-lock.json` | New file |

**No other file in the 61-file baseline set changed.** Specifically confirmed: zero `.py` files changed under
`apps/api` or `packages`; zero test files changed under `tests`; zero `.ts`/`.tsx` files changed under
`apps/web/src`; `docker-compose.yml`, `.env.example`, and `.gitignore` are byte-identical to the baseline.
`uv.lock` is a new file at the project root, outside the originally-defined 61-file set (since it did not
exist to be tracked before), confirmed present and correctly reflecting the resolution in §1/§2.

## 7. Git state after this step

```
$ git status
On branch main
No commits yet
Untracked files: ... (now including uv.lock, apps/web/package-lock.json, apps/web/node_modules/, and the
                      modified pyproject.toml/package.json, all still untracked)
$ git diff --cached --stat
(no output — nothing staged)
$ git remote -v
(no output — no remote)
```
**Nothing was staged or committed at any point in this step**, per its explicit restriction.
