# Phase 1, Step 1.2 — Dependency Locking Strategy

Documents the strategy applied, and why, before any change was made — inspection first, per this step's
explicit instruction.

## 1. Inspection performed before any change

| Item | Finding |
|---|---|
| Existing Python requirements files | Only `pyproject.toml`'s `[project.dependencies]`/`[project.optional-dependencies.dev]`; **no `requirements.txt`, no lock file existed** before this step |
| Existing frontend lock file | **None existed** — `apps/web/package.json` had no accompanying `package-lock.json` |
| Current installed versions (re-confirmed live before any edit) | `pandas 3.1.2`, `numpy 2.5.5`, `scipy 1.18.1`, `fastapi 0.168.3`, `pydantic 2.14.4`, `sqlalchemy 2.1.10` — all resolved from `pyproject.toml`'s floor-only specifiers |
| Python version compatibility declared | `requires-python = ">=3.12"` (no upper bound) |
| Node/npm versions available | `node v24.18.0`, `npm 11.16.0` |
| Dev vs. runtime separation | **Already separated** in `pyproject.toml` via `[project.optional-dependencies] dev = [...]` — no change needed here, noted as an existing good practice |
| Direct vs. transitive dependencies | `pyproject.toml` lists 11 direct runtime + 5 direct dev dependencies; `uv lock` resolved **50 total packages**, confirming ~34 transitive dependencies previously unpinned and untracked anywhere |
| Frontend direct vs. transitive | `package.json` lists 6 direct runtime + 6 direct dev dependencies; a clean install resolves **391 total packages** in `node_modules`, confirming a large, previously unpinned transitive tree |

## 2. Dependency strategy applied

1. **Reproducibility mechanism**: a committed lock file for each ecosystem (`uv.lock` for Python,
   `package-lock.json` for the frontend) is the primary reproducibility guarantee — it pins every resolved
   package, direct and transitive, to an exact version. This is the standard, idiomatic mechanism for both
   `uv` and `npm`, and matches ADR-013's own stated decision ("managed with `uv` and a committed `uv.lock`").
2. **Manifest-level guard rails, in addition to the lock file**: per ADR-013's specific instruction
   ("Upper-bound major versions of numerically sensitive libraries [NumPy, SciPy, pandas] … upgrade them
   deliberately with the regression suite"), `pyproject.toml`'s specifiers for exactly these three libraries
   were changed from floor-only (`>=X`) to floor-and-ceiling (`>=X,<Y+1`), where `Y` is the major version
   **already resolved today** — this prevents a *future* `pip install`/resolution (e.g., if the lock file is
   ever bypassed or deleted) from silently crossing another major-version boundary, exactly as already
   happened once with pandas 2→3. **No other direct dependency's specifier was changed** — their exact-version
   reproducibility comes entirely from the lock file, and touching them would be an unnecessary change this
   step's own principle ("prefer existing compatible versions over unnecessary upgrades") argues against.
3. **Python version pinning**: `requires-python` narrowed from `>=3.12` to `>=3.12,<3.13`, matching ADR-013's
   "Python 3.12 baseline" and the exact interpreter version (`3.12.14`) used throughout every prior Phase 0/1
   verification step in this project, recorded here for the first time as an explicit compatibility
   requirement rather than an implicit assumption.
4. **Node/npm compatibility**: an `"engines": {"node": ">=20"}` field was added to `apps/web/package.json`,
   matching the range already stated in `README.md` ("Frontend (Node 20+)"); validation in this step was
   performed on Node v24.18.0/npm 11.16.0, which satisfies that range.
5. **No new framework or infrastructure was introduced.** `uv` and `npm` were already the project's chosen
   tools (per ADR-013 and the existing `package.json`); this step only adds the lock files and manifest
   guard rails those tools already support.
6. **No major version was silently changed.** Every version now locked (`pandas 3.1.2`, `numpy 2.5.5`,
   `scipy 1.18.1`, and all 391 frontend packages) is **exactly** the version that was already resolving before
   this step's changes — confirmed by comparing the pre-change live-resolved versions (§1 above) against the
   post-lock resolved versions (`docs/phase-1/STEP_1_2_DEPENDENCY_VALIDATION.md §2/§3`): identical in every
   case. Pinning is a *freeze*, not a *change*, of what the project was already running.
7. **The pandas 3.1.2 compatibility issue specifically**: per this step's explicit instruction, **pandas was
   not downgraded** to avoid the known test failure — doing so would itself be "fixing the pandas test
   regression" through a dependency change, which this step is explicitly told not to do, and would also
   violate the "do not downgrade without documenting a reason" rule, since the only reason to downgrade would
   be to dodge a test, not a genuine compatibility need. Pandas 3.1.2 is kept, locked exactly, with an upper
   bound of `<4` so it cannot silently become pandas 4 later without a deliberate decision.
8. **Dev-only tools** (pytest, pytest-cov, httpx, ruff, mypy): kept in the existing `[project.optional-
   dependencies] dev` group, unchanged; their resolved versions are captured in `uv.lock` without any added
   manifest-level upper bound, since they are not "numerically sensitive" in ADR-013's sense and adding bounds
   to them would be an unjustified extra change.

## 3. Exact manifest changes made (and why each one, specifically)

| File | Change | Reason |
|---|---|---|
| `pyproject.toml` | `requires-python`: `>=3.12` → `>=3.12,<3.13` | Records the actually-targeted Python minor version explicitly (ADR-013) |
| `pyproject.toml` | `numpy>=2.0` → `numpy>=2.0,<3` | ADR-013's numerically-sensitive-library guard rail; does not change the resolved version (still 2.5.5) |
| `pyproject.toml` | `scipy>=1.14` → `scipy>=1.14,<2` | Same reasoning; resolved version unchanged (still 1.18.1) |
| `pyproject.toml` | `pandas>=2.2` → `pandas>=2.2,<4` | Same reasoning; resolved version unchanged (still 3.1.2) — **explicitly not downgraded, per this step's instruction** |
| `uv.lock` | **Created** | Pins all 50 resolved packages (direct + transitive) exactly |
| `apps/web/package.json` | Added `"engines": {"node": ">=20"}` | Records Node compatibility explicitly, matching `README.md` |
| `apps/web/package-lock.json` | **Created** | Pins all 391 resolved packages (direct + transitive) exactly |

**No application source file (`*.py` under `apps/api`, `packages`, `tests`; `*.ts`/`*.tsx` under `apps/web/
src`) was touched.** Confirmed in `docs/phase-1/STEP_1_2_DEPENDENCY_VALIDATION.md §6`.

## 4. What this strategy deliberately does not do

- It does not fix the pandas-3 test regression (explicitly out of scope; already recorded in
  `docs/governance/PHASE_ACCEPTANCE_GATES.md` Phase 1 as a separate step).
- It does not fix the frontend TypeScript build error (same — a separate, already-planned step).
- It does not remove `plotly.js` (planned for a later Phase 1 step per `docs/phase-1/
  PHASE_1_EXECUTION_PLAN.md` Step 1.7, not this one).
- It does not introduce CI (a separate, already-planned step).
- It does not change any ADR's status.
