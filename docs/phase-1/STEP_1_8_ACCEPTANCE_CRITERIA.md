# Phase 1, Step 1.8 — CI Foundation Acceptance Criteria

| Field | Value |
|---|---|
| Date | 2026-12-21 |
| Status | **APPROVED PLANNING BASELINE — IMPLEMENTATION UNDER OWNER REVIEW (`CI-13` PENDING GITHUB EXECUTION)** |

---

| ID | Requirement | Verification Method | Expected Result | Evidence to Capture |
|---|---|---|---|---|
| `CI-01` | Workflow YAML is syntactically valid and adheres to GitHub Actions schema | Parse with `yaml.safe_load` and run checksum-verified `actionlint` (required static validation gate) + GitHub Actions run recognition | Zero syntax or schema errors | Parser output + `actionlint` output + GitHub Actions run page |
| `CI-02` | Triggers cover PRs to `main`, pushes to `main`, and manual `workflow_dispatch` | Inspect `on:` block in `.github/workflows/ci.yml` | Exact three triggers configured; no unintended branch wildcards | Workflow YAML excerpt |
| `CI-03` | Backend dependencies install reproducibly from `uv.lock` | `uv sync --frozen --extra dev` in `backend` job | Exits `0` without regenerating or modifying `uv.lock` | Job log showing frozen sync |
| `CI-04` | Full backend pytest suite executes | `uv run --frozen --extra dev pytest -v` in `backend` job | Exits `0`; all collected tests pass (baseline: `140 passed, 0 failed`) | Pytest summary log |
| `CI-05` | All 11 `import-linter` contracts enforced | `uv run --frozen --extra dev lint-imports` in `backend` job | Exits `0`; `Contracts: 11 kept, 0 broken.` | `lint-imports` job log |
| `CI-06` | Frontend dependencies install reproducibly via `npm ci` | `npm ci` with `working-directory: apps/web` in `frontend` job | Exits `0` using committed `apps/web/package-lock.json` | `npm ci` job log |
| `CI-07` | TypeScript compilation passes | `npx tsc -b` with `working-directory: apps/web` | Exits `0` with zero diagnostics | `tsc -b` step log |
| `CI-08` | Frontend production build succeeds | `npm run build` with `working-directory: apps/web` | Exits `0`; emits `dist/` bundle | Vite build step log |
| `CI-09` | Least-privilege permissions & zero unnecessary secrets | Inspect `permissions:` and `secrets.` references in workflow YAML | `permissions: contents: read`; zero `secrets.*` references | Workflow YAML audit |
| `CI-10` | No deployment, release, or branch-protection side effects | Inspect workflow jobs and steps | Only verification jobs (`backend`, `frontend`); no deploy/publish/release steps | Full workflow file review |
| `CI-11` | Clear failure visibility & concurrency cancellation | Inspect job/step names and `concurrency:` block | Distinct named jobs/steps; `cancel-in-progress: true` on obsolete runs | Workflow YAML excerpt |
| `CI-12` | Documentation accurately reflects CI usage & deferred checks | Review `STEP_1_8_IMPLEMENTATION.md`, `STEP_1_8_VALIDATION.md`, `STEP_1_8_IMPLEMENTATION_AUDIT.md`, and `README.md` | Exact commands, deferred checks (`ruff`/`mypy`/`audit`), and run URL recorded | Docs + audit review |
| `CI-13` | Clean, reproducible execution on fresh GitHub-hosted runner | Actual GitHub Actions run on `ubuntu-latest` | Both `backend` and `frontend` jobs succeed green on clean checkout | GitHub Actions run URL & status |
