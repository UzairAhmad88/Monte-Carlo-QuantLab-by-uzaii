# Phase 1, Step 1.1 — Repository Baseline

All evidence below was gathered **today**, in this step, by direct command execution — not copied from a
prior step's report. Execution used the same disposable Python 3.12.14 environment and a fresh disposable
frontend-dependency install, both outside the repository, so this step's own verification touched no
application file (confirmed in §8).

## 1. Local Git initialization result

| Check | Result |
|---|---|
| `.git` existed before this step? | No — confirmed by `ls .git` failing before `git init` was run |
| Action taken | `git init -b main` |
| Result | `Initialized empty Git repository in D:/Quants/Projects/monte-carlo-quantlab/.git/` |
| `git status` | `On branch main`, `No commits yet`, all project files listed as untracked |
| `git branch` | No output (expected: a branch ref does not exist until the first commit; `git status`'s "On branch main" is the authoritative confirmation that `main` is the current branch) |
| `git remote -v` | No output — **no remote configured**, confirmed |
| `git config --local --list` | Only `core.*` defaults (filemode, bare, logallrefupdates, symlinks, ignorecase) — **no `user.*` or `remote.*` entries**, confirming no global config was touched and no remote was added |
| Files staged? | **No** — `git diff --cached --stat` returned no output; `git status` confirms "nothing added to commit" |
| Files committed? | **No** — "No commits yet" |
| Existing files intact? | **Yes** — re-confirmed by the hash comparison in §8 |

**`.gitignore` review before initialization**: read in full before `git init` ran. It already ignores `.env`/
`.env.*` (keeping `.env.example`), `.venv/`/`venv/`, caches, `node_modules/`, logs, databases, and the
data/reports directories' contents (keeping `.gitkeep` markers). **No gap found** — no secret-pattern file
(`*.pem`, `*.key`, anything named `*secret*`) exists anywhere in the tree (confirmed by a repository-wide
search before `git init`), so there was nothing at risk of being tracked.

## 2. Backend startup and health endpoint

**Confirmed, by direct execution today.** `GET /health` → `200 {"status": "ok"}`. `GET /api/v1/instruments` →
`200`, 9 instruments returned. Evidence: live `TestClient` call, this step.

## 3. Frontend production build failure

**Confirmed, by direct execution today**, in a fresh disposable copy with a fresh `npm install` (to rule out
a stale `node_modules`): `src/App.tsx(3,25): error TS2339: Property 'env' does not exist on type
'ImportMeta'.` Root cause unchanged from Step 0.1: no `vite/client` type reference exists in the project.
**Blocks**: any production frontend work; does not block Phase 1's backend-focused deliverables.

## 4. Dependency pinning and reproducibility

**Confirmed, by direct execution today.** A fresh install resolves `pandas==3.1.2`, `numpy==2.5.5`,
`scipy==1.18.1` against `pyproject.toml`'s floor-only constraints (`pandas>=2.2`, `numpy>=2.0`,
`scipy>=1.14`). No lock file exists. **Blocks**: reproducible CI; does not block reading or planning Phase 1
work, but must be fixed before any other Phase 1 test result can be trusted as stable across re-installs.

## 5. Python package and frontend package manifests

`pyproject.toml`: read in full today — unpinned dependency floors (confirmed above), `[tool.setuptools.
packages.find]` still targets `apps*`/`packages*` (pre-ADR-007). `apps/web/package.json`: read in full —
TanStack Query and Zustand declared, confirmed unused by source inspection (`App.tsx` uses raw `fetch`, no
import of either library). No lock file (`package-lock.json`) exists in the repository tree.

## 6. OHLCV all-NaN validation defect

**Confirmed, by direct execution today.** A two-row fixture whose second row is NaN in every required field
is accepted unchanged: `validate_ohlcv` returns 2 rows, the second one entirely NaN. Root cause unchanged:
every NaN comparison (`NaN <= 0`) evaluates `False`, so every existing guard clause silently passes.

## 7. Non-finite data handling

**Confirmed, as a direct consequence of §6's test**: the same mechanism that lets NaN through would equally
let `+Inf`/`-Inf` through, since `Inf <= 0` is also `False` and no `np.isfinite` check exists anywhere in
`validate_ohlcv`. **Not separately executed with an explicit `+Inf` fixture in this step** — recorded as
"Confirmed by direct code inspection, not independently executed with its own fixture" to avoid overstating
what was tested.

## 8. Missing returns tests

**Confirmed.** `grep -rl "analytics.returns" tests/` returns nothing — no test file imports or exercises
`packages/analytics/returns.py`. Coverage for this file is 0% (re-confirmable with `pytest --cov`, not
re-run in this step since the underlying file is unchanged and this exact figure was already captured with
evidence in Step 0.1).

## 9. GBM test tolerance

**Confirmed, by direct inspection today.** `tests/unit/test_engine.py` line 14:
`rel=.012` on `prices.mean() == pytest.approx(spot*np.exp(drift*maturity), rel=.012)` — unchanged from Step
0.1's finding (≈23 standard errors wide at N=150,000).

## 10. Incomplete simulation service

**Confirmed, by direct inspection today.** `apps/api/app/services/simulation_service.py`'s entire content is
one function raising `NotImplementedError`.

## 11. Database session and migration foundation

**Confirmed, by direct inspection today.** `apps/api/app/db/session.py` creates an `engine`/`SessionLocal`
with no model classes anywhere in the tree. **Confirmed, by a fresh search today**: no caller of this module
exists anywhere in `apps/`, `packages/`, or `tests/` (`grep -rln "db.session"` finds only the module's own
file). No `alembic.ini`, no `migrations/` directory, no model class exists anywhere.

## 12. Secret-key defaults and configuration handling

**Confirmed, by direct inspection today.** `apps/api/app/core/config.py`: `secret_key: str =
"development-only-change-me"`, used unconditionally regardless of `app_env`. No fail-fast check exists.

## 13. CORS configuration

**Confirmed, by direct inspection today.** `apps/api/app/main.py` line 9: `allow_origins=
["http://localhost:5173"]`, hard-coded; the `CORS_ORIGINS` variable `.env.example` defines is never read
anywhere in the codebase (confirmed by a fresh `grep` for `CORS_ORIGINS` across `apps/`: zero matches outside
`.env.example` and `.env.example`'s own web counterpart).

## 14. Module boundaries and proposed CI enforcement

**Confirmed, by direct inspection today**: no current import in `packages/quantlab_engine/` violates the
documented boundary (no `fastapi`, `sqlalchemy`, or `apps.api` import found in that package) — the engine's
four small prototype functions are, today, already compliant with ADR-002/ADR-015's contract, simply because
they are small and were written carefully; this is a fact about the current four functions, not a guarantee
that will hold once more are added, which is exactly ADR-014's justification. **No import-linter
configuration or equivalent CI enforcement exists anywhere in the repository** (confirmed by a fresh search
for `.importlinter`/`importlinter` configuration: none found). `src/quantlab` does not exist (ADR-007 not yet
implemented, confirmed by `ls src` failing).

## 15. Existing test results (today's run, verbatim)

```
...F...                                                               [100%]
1 failed, 9 passed, 1 warning in 8.22s
FAILED tests/unit/test_market_data.py::test_valid_ohlcv
AssertionError: assert 'datetime64[us, UTC]' == 'datetime64[ns, UTC]'
```

Identical in substance to Step 0.1/0.4/0.5's findings: the failure is the pandas-3 resolution mismatch, a
direct symptom of unpinned dependencies (§4), not a new defect. **`ruff check`**: 16 findings, all
auto-fixable style/import-order issues (re-run today, same count as previously recorded — confirmed
unchanged).

## Summary table (status per item, per this step's required format)

| Issue | Status | Evidence | Proposed phase/step | Blocks subsequent work? |
|---|---|---|---|---|
| Backend startup/health | Confirmed working | §2 | N/A | No |
| Frontend build failure | **Confirmed** | §3 | Step 1.2 or later (frontend foundation) | Blocks frontend work only |
| Dependency pinning | **Confirmed** | §4 | Step 1.1-adjacent (lock files), early in Phase 1 | Blocks reproducible CI |
| Package manifests pre-ADR-007 | **Confirmed** | §5 | Phase 1 (ADR-007 migration) | Blocks the namespace move, not other work |
| All-NaN OHLCV defect | **Confirmed** | §6 | Phase 2 (per the already-written test-first spec) | Blocks only Phase 2 ingestion, not Phase 1 |
| Non-finite handling | **Confirmed by inspection, not independently executed** | §7 | Phase 2 | Same as above |
| Missing returns tests | **Confirmed** | §8 | Phase 3 | Blocks only Phase 3's confidence in that module |
| GBM test tolerance | **Confirmed** | §9 | Phase 4 | Blocks only Phase 4's benchmark discipline |
| Simulation service stub | **Confirmed** | §10 | Phase 4 | Blocks only simulation feature work |
| DB session/migrations absent | **Confirmed** | §11 | Phase 2 (first models) | Blocks only persistence-dependent work |
| Secret-key default | **Confirmed** | §12 | Phase 1 (config hardening) | Blocks nothing structurally; a security gap if left past owner-only use |
| CORS hard-coded | **Confirmed** | §13 | Phase 1 | Same |
| Boundary enforcement absent | **Confirmed** | §14 | Phase 1 (ADR-014/007) | Does not block Phase 1 itself — it **is** Phase 1 work |
| Test suite (9 pass/1 fail) | **Confirmed, executed today** | §15 | Phase 1 (fix via tz-awareness assertion, not resolution string) | No |

**No item above is labelled "passing" or "fixed" without an actual execution recorded against it today.**
