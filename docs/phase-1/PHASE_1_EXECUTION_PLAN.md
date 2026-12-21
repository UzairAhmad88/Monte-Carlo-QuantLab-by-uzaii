# Phase 1 Execution Plan (Proposed — Not Started)

A detailed, dependency-ordered Phase 1 sequence, each step scoped to one coherent unit of work, per this
step's explicit instruction not to combine unrelated work. No step below has been executed; this is a plan
for the owner's review, to be actioned only after the Step 1.1 ADR decisions are made.

## Step 1.2 — Dependency reproducibility

1. **Objective**: make the Python and Node builds reproducible across machines and time.
2. **Scope**: add `uv.lock` (Python) and `package-lock.json` (Node); narrow `pyproject.toml`'s floors to
   explicit upper bounds for numerically sensitive libraries (NumPy, SciPy, pandas), per ADR-013.
3. **Expected deliverables**: two committed lock files; a documented upgrade procedure.
4. **Dependencies**: none (can start immediately once Git exists, which it now does).
5. **Acceptance criteria**: `AC-DEP-01` (`docs/governance/ACCEPTANCE_CRITERIA_MASTER.md`) — two installs, 7+
   days apart, produce identical resolved versions.
6. **Tests/verification**: a documented two-install comparison; CI re-install check once CI exists (Step 1.8).
7. **Evidence required**: install logs, lock-file diffs (should be empty between the two installs).
8. **Explicit exclusions**: does not fix the pandas-3 test failure itself (Step 1.6); does not touch
   application logic.

## Step 1.3 — Namespace migration (ADR-007)

1. **Objective**: move to `src/quantlab/{engine,analytics,market_data,schemas,api}`.
2. **Scope**: mechanical move of existing files; update all import statements; update `pyproject.toml`'s
   package-finder configuration; mirror the layout in `tests/`.
3. **Expected deliverables**: `src/quantlab/*` exists; `apps/` and `packages/` (Python side) are removed;
   `apps/web` is untouched.
4. **Dependencies**: Step 1.2 (so the moved code is tested against a stable, locked environment); owner
   approval of ADR-007.
5. **Acceptance criteria**: `AC-REPO-01` (clean build/test).
6. **Tests/verification**: full `pytest` run, unchanged pass/fail count (same 9/1 split, since this step
   does not fix any defect, only moves files).
7. **Evidence required**: before/after file listing; CI (or manual) test run log.
8. **Explicit exclusions**: does not fix any confirmed defect; a pure, behavior-preserving move.

## Step 1.4 — Module boundary enforcement (ADR-014)

1. **Objective**: make the engine/API/DB dependency direction mechanically checked.
2. **Scope**: add an import-boundary rule configuration (e.g., import-linter) covering `quantlab.engine`
   (forbidding `fastapi`/`sqlalchemy`/`apps.api` imports) and the other domain boundaries in
   `docs/ARCHITECTURE.md §2/§3`; wire it into a CI step placeholder (actual CI pipeline is Step 1.8).
3. **Expected deliverables**: a rule file; a passing check against the current (already-compliant) codebase.
4. **Dependencies**: Step 1.3 (the rule is configured against the new namespace); owner approval of ADR-014.
5. **Acceptance criteria**: `AC-REPO-02`.
6. **Tests/verification**: a deliberately-introduced test violation (in a throwaway branch, not committed)
   confirmed to be caught, then reverted.
7. **Evidence required**: the rule file; a log showing the deliberate-violation test caught it.
8. **Explicit exclusions**: does not add any new engine functionality.

## Step 1.5 — Configuration hardening

1. **Objective**: close the confirmed insecure-default-secret and hard-coded-CORS defects.
2. **Scope**: fail-fast at startup if the default secret is in effect outside `app_env=development`; read
   `CORS_ORIGINS` from configuration instead of a hard-coded literal.
3. **Expected deliverables**: updated `apps/api/app/core/config.py` and `main.py` (or their `src/quantlab`
   equivalents, if Step 1.3 has landed first — sequencing TBD by the owner/implementer).
4. **Dependencies**: Step 1.3 (so the fix lands in the final namespace, not a soon-to-be-moved one).
5. **Acceptance criteria**: `AC-SEC-01`-adjacent (no numbered AC yet specifically for this — a gap disclosed
   in `docs/governance/RISK_TRACEABILITY_MATRIX.md §2`; this step should add one).
6. **Tests/verification**: a unit test asserting the app refuses to start with the default secret and
   `app_env != development`; a unit test asserting `CORS_ORIGINS` is actually read.
7. **Evidence required**: both tests' pass logs.
8. **Explicit exclusions**: does not add authentication (Phase 13); this is configuration-loading hygiene
   only.

## Step 1.6 — Fix the pandas-3 test regression

1. **Objective**: make `test_valid_ohlcv` assert what it actually means (UTC-aware), not a dtype-resolution
   string.
2. **Scope**: change the assertion from `str(dtype) == "datetime64[ns, UTC]"` to a check of timezone-
   awareness (e.g., `dtype.tz is not None` or equivalent).
3. **Expected deliverables**: the test passes on the currently-installed pandas 3.1.2 without weakening what
   it verifies.
4. **Dependencies**: Step 1.2 (so the fix is tested against the locked environment).
5. **Acceptance criteria**: `AC-DEP-02`.
6. **Tests/verification**: full suite run, 10/10 passing.
7. **Evidence required**: test run log.
8. **Explicit exclusions**: does not touch the NaN-acceptance defect (that is Step 1.7/Phase 2's test-first
   fix, not this step's).

## Step 1.7 — Remove the unused, vulnerable frontend dependency

1. **Objective**: close the confirmed `plotly.js` dependency-vulnerability finding.
2. **Scope**: remove `plotly.js` from `apps/web/package.json` (confirmed unused by source inspection); add
   `src/vite-env.d.ts` to fix the frontend production-build failure (§3 of the baseline report) in the same
   pass, since both are small, independent frontend-manifest fixes.
3. **Expected deliverables**: `npm run build` succeeds; `npm audit` reports zero critical/high findings.
4. **Dependencies**: none (independent of the Python-side steps).
5. **Acceptance criteria**: `AC-REPO-01`'s frontend half; `AC-SEC-01`.
6. **Tests/verification**: `npm run build` exit 0; `npm audit --omit=dev` clean.
7. **Evidence required**: build log; audit log.
8. **Explicit exclusions**: does not add ECharts (ADR-011) or any new chart — that is Phase 11 work; this
   step only removes dead weight and fixes the build.

## Step 1.8 — CI pipeline

1. **Objective**: run Steps 1.2–1.7's checks automatically on every push.
2. **Scope**: a CI configuration running `uv sync && pytest`, the import-boundary check, `npm ci && npm run
   build`, `ruff check`, `mypy`, `npm audit`/`pip-audit`.
3. **Expected deliverables**: a passing CI run on the Phase 1 branch.
4. **Dependencies**: Steps 1.2–1.7 (CI enforces what they build).
5. **Acceptance criteria**: `AC-REPO-01`, `AC-SEC-01`.
6. **Tests/verification**: the CI run itself.
7. **Evidence required**: CI log.
8. **Explicit exclusions**: does not add deployment automation (Phase 15).

## Step 1.9 — Documentation and developer setup

1. **Objective**: keep `docs/README.md`/`docs/PROJECT_TRACKER.md` synchronized with what Phase 1 actually
   closed.
2. **Scope**: update the tracker's open-findings table (F-02 through F-05, F-10 through F-12, F-15) to
   `Resolved`, each with a link to the evidence (the specific commit/PR and test run); update `README.md`'s
   "Known issues" section.
3. **Expected deliverables**: tracker and README reflect reality.
4. **Dependencies**: Steps 1.2–1.8 (nothing to document as closed before they land).
5. **Acceptance criteria**: `PRD-NFR-016` ("documentation stays synchronized with what is shipped").
6. **Tests/verification**: manual review — a reader can reproduce every "resolved" claim.
7. **Evidence required**: the updated documents themselves.
8. **Explicit exclusions**: does not write new Phase 2+ documentation (already exists from Phase 0).

## What this plan deliberately does not include

No mathematical model work (Phase 3+), no market-data adapter work (Phase 2+), no GAP-001/002/004 resolution
(each scoped to a later phase, per `docs/feasibility/CONSOLIDATED_PROJECT_ROADMAP.md`), no authentication or
account work (Phase 13), no commercial or licensing action. This is purely the engineering-foundation
sequence `docs/governance/PHASE_ACCEPTANCE_GATES.md`'s Phase 1 gate already specifies, broken into
single-purpose steps.
