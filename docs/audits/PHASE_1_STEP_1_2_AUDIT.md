# Phase 1, Step 1.2 — Dependency Locking and Reproducible Development Environments

| Field | Value |
|---|---|
| Scope | Dependency manifest and lock-file updates only. No application source code, database schema/migration, environment file, or CI change. No Git staging/commit/push. |
| Date | 2026-12-21 |

## 1. Executive summary

Reproducible dependency environments were established for both the Python backend and the frontend, without
changing any application behavior. `pyproject.toml` received three numerically-sensitive-library upper
bounds (NumPy, SciPy, pandas, per ADR-013) and a narrowed Python version range; `uv.lock` (50 packages) was
generated and is now committable (not yet committed). `apps/web/package.json` received an `engines` field;
`apps/web/package-lock.json` (391 packages) was generated. Every resolved version is **identical** to what
was already resolving before this step — confirmed by direct comparison, not assumed — so no silent major
upgrade, and no downgrade of pandas to dodge its known test failure, occurred. Clean, isolated-environment
installs from both new lock files reproduce the exact same versions and the exact same known test/build
results (9/10 backend tests passing with the unchanged pandas-3 regression; the frontend build still failing
with its unchanged TypeScript error) — neither was fixed, per this step's explicit restriction.

## 2. Dependency inventory

**Python**: 11 direct runtime dependencies + 5 direct dev dependencies (unchanged in count); `uv.lock`
resolves **50 total packages**, meaning ~34 transitive dependencies are now pinned for the first time.
**Frontend**: 6 direct runtime + 6 direct dev dependencies (unchanged in count); `package-lock.json` resolves
**391 total packages**.

## 3. Version-pinning decisions

| Decision | Detail |
|---|---|
| Primary mechanism | Committed lock files (`uv.lock`, `package-lock.json`) — pin every resolved package exactly |
| Manifest guard rails | Upper bounds added only to NumPy, SciPy, pandas in `pyproject.toml` (ADR-013's specific instruction) |
| Python range | `>=3.12` → `>=3.12,<3.13` |
| Node range | New `engines: {node: ">=20"}` in `package.json`, matching `README.md` |
| pandas | **Kept at 3.1.2** (not downgraded) — explicitly not "fixing" the known test regression via a dependency change |
| Dev tools | Left unbounded beyond the lock file (not "numerically sensitive" per ADR-013) |

Full reasoning for each in `docs/phase-1/STEP_1_2_DEPENDENCY_STRATEGY.md`.

## 4. Python installation evidence

`uv lock --python 3.12` → 50 packages resolved. A clean, isolated environment built from `uv.lock` via `uv
sync --frozen --extra dev` installs the identical 50 packages and reports `pandas 3.1.2, numpy 2.5.5, scipy
1.18.1, fastapi 0.168.3, pydantic 2.14.4, sqlalchemy 2.1.10, python 3.12.14` — matching the pre-pinning
baseline exactly. Full command transcripts in `docs/phase-1/STEP_1_2_DEPENDENCY_VALIDATION.md §1/§2`.

## 5. Frontend installation evidence

`npm install` (to generate the lock file) → 391 packages. A separate, clean `npm ci` (strict lock-file
install) in an isolated copy → 391 packages, identical count. Full transcripts in
`docs/phase-1/STEP_1_2_DEPENDENCY_VALIDATION.md §1/§3`.

## 6. Test, lint, and build results

| Check | Result | Changed from baseline? |
|---|---|---|
| Backend `pytest` (clean env) | 9 passed, 1 failed (`test_valid_ohlcv`, the known pandas-3 regression) | No — identical to every prior step's result |
| Frontend `npm run build` (clean env) | Fails: `TS2339: Property 'env' does not exist on type 'ImportMeta'` | No — identical error, unfixed |
| Frontend lint | **No `lint` script exists** in `package.json` — reported as `NONE`, not fabricated | N/A |
| Frontend test | **No `test` script exists** — reported as `NONE` | N/A |

## 7. Known unresolved failures (explicitly not fixed in this step)

The pandas-3 timestamp-resolution test assertion, and the frontend's missing `vite-env.d.ts` type reference —
both reproduced exactly, both explicitly left for their own designated later steps
(`docs/phase-1/PHASE_1_EXECUTION_PLAN.md` Steps 1.6 and 1.7).

## 8. Security and compatibility observations

`npm install` flagged 2 packages (`es5-ext`, `esbuild`) with install scripts not yet covered by an
allow-list policy — informational only, not acted on (dependency *scanning* is Step 1.8's scope). `plotly.js`
and its previously-confirmed 2 critical advisories are now reproducibly pinned (not remediated — Step 1.7's
scope). No secret, credential, or `.env` file was created, read, or modified.

## 9. Files created and modified

**Created**: `uv.lock` (project root), `apps/web/package-lock.json`, plus the three deliverable documents and
this audit. **Modified**: `pyproject.toml` (3 specifier changes + 1 Python-range change, detailed in full in
`STEP_1_2_DEPENDENCY_STRATEGY.md §3`), `apps/web/package.json` (1 field addition). **No other file changed** —
confirmed by a hash comparison against the Step 1.1 baseline (61-file application set, `node_modules`
correctly excluded since it was never part of that tracked set): exactly these three differences found, zero
others.

## 10. Git-state verification

`git status` still shows "On branch main, No commits yet." `git diff --cached --stat` returns nothing
(nothing staged). `git remote -v` returns nothing (no remote). **Confirmed: no file was staged or committed
at any point in this step**, consistent with "local Git initialization has already been authorized, but
staging and committing have not."

## 11. Quality-control evidence

| Check | Result |
|---|---|
| Exact dependency versions recorded | Confirmed — `uv.lock` (50 packages) and `package-lock.json` (391 packages), both generated and inspected |
| Clean installation succeeds | Confirmed — both ecosystems, in isolated environments separate from the ones used to generate the lock files |
| No unintended major upgrade | Confirmed — every version identical to the pre-pinning baseline (§4/§5) |
| No unintended downgrade | Confirmed — pandas remained at 3.1.2 |
| Python/frontend specs consistent with their own lock files | Confirmed by the clean-install results matching the lock files exactly |
| No application source file changed | Confirmed by hash comparison (§9) |
| No environment file or secret created/modified | Confirmed — no `.env` exists; none was created |
| Git has no remote | Confirmed |
| No files staged or committed | Confirmed |
| Existing application source hashes unchanged | Confirmed — zero `.py`/`.ts`/`.tsx` file hash differences found |

**Note on methodology**: an initial hash-comparison command was run across the full `apps/` tree including
the newly-created `node_modules/` directory; this took an extended time (tens of thousands of small files)
and was superseded by a correctly-scoped re-run that explicitly excludes `node_modules` (which was never
part of the tracked 61-file baseline and is git-ignored) — the superseded run's eventual result (differences
found, exit code 1) is consistent with, not contradictory to, the faster, correctly-scoped result reported
above.

## 12. Explicit list of actions not performed

No application source file was modified. No database schema or migration was touched. No environment file or
secret was created or modified. No CI/CD was implemented. The pandas test regression was not fixed. The
frontend build was not fixed. No ADR status was changed. No Git remote was connected. No file was staged,
committed, or pushed.

## Final status

**STEP 1.2 COMPLETE — AWAITING OWNER REVIEW.**
