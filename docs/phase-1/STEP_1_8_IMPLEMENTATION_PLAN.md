# Phase 1, Step 1.8 — CI Foundation Implementation Plan

| Field | Value |
|---|---|
| Date | 2026-12-21 |
| Status | **PLANNING ONLY — NOT IMPLEMENTED — AWAITING OWNER APPROVAL** |
| Target repository | `UzairAhmad88/Monte-Carlo-QuantLab-by-uzaii` (branch `main`) |
| Prerequisite steps | Steps 1.1–1.7 (see `docs/audits/STEP_1_8_REPOSITORY_READINESS_AUDIT.md`) |

---

## 1. Objective

Introduce a minimal, deterministic, least-privilege GitHub Actions CI workflow (`.github/workflows/ci.yml`) that runs all currently verified backend and frontend quality gates on every pull request targeting `main`, push to `main`, and manual `workflow_dispatch`.

**Out of scope for Step 1.8:** deployment, releases, Docker image builds, branch-protection rule changes, GitHub secrets, third-party SaaS integrations, or adding unsupported lint/test tools.

---

## 2. Proposed Workflow Architecture (`.github/workflows/ci.yml`)

### 2.1 Triggers
```yaml
on:
  pull_request:
    branches: [main]
  push:
    branches: [main]
  workflow_dispatch:
```

### 2.2 Permissions & Concurrency
```yaml
permissions:
  contents: read

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
```

### 2.3 Two Independent Parallel Jobs

| Job | Runner | Setup & Lockfile Install | Verification Commands | Cache Strategy |
|---|---|---|---|---|
| **`backend`** | `ubuntu-latest` | Python `3.12` + `uv` (`astral-sh/setup-uv`, pinned version/SHA); `uv sync --frozen --extra dev` | 1. `uv run --frozen --extra dev pytest -v` <br> 2. `uv run --frozen --extra dev lint-imports` | `astral-sh/setup-uv` built-in cache keyed on `uv.lock` |
| **`frontend`** | `ubuntu-latest` | Node `22` LTS (satisfies `engines: >=20`); `npm ci` (`working-directory: apps/web`) | 1. `npx tsc -b` <br> 2. `npm run build` | `actions/setup-node` `cache: 'npm'` with `cache-dependency-path: apps/web/package-lock.json` |

### 2.4 Action Pinning Policy
- Pin every external action (`actions/checkout`, `actions/setup-python`, `actions/setup-node`, `astral-sh/setup-uv`) to an explicit full commit SHA with an inline version tag comment (e.g., `# v4.2.2`) so upstream tag movement cannot silently alter CI execution.
- Zero repository secrets required (`GITHUB_TOKEN` read-only `contents: read` only).

---

## 3. Why `ruff`, `mypy`, `npm test`, `npm lint`, and Security Audits Are Deferred

- **`apps/web/package.json`** has **no** `test` or `lint` script (only `dev`, `build`, `preview`). Adding fake/no-op steps would misrepresent coverage.
- **`ruff` and `mypy`** are installed in `dev`, but Phase 0 baseline reported pre-existing style warnings (`ruff`) and untyped `pandas` imports (`mypy`). Enabling them as blocking gates belongs in a dedicated cleanup step rather than breaking the initial CI foundation.
- **`pip-audit` / `npm audit`** are better added as a dedicated security-audit step once the known unused `plotly.js` advisories are resolved.

---

## 4. Implementation Sequence (Once Owner Approves)

1. Owner decides whether to commit the 4 currently uncommitted Step 1.7 documentation updates before or separately from Step 1.8.
2. Create `.github/workflows/ci.yml` matching §2.
3. Validate YAML syntax locally (e.g., Python `yaml.safe_load` / `actionlint` if installed).
4. Push on a PR or authorized commit to `main` (only with explicit owner approval) and verify both `backend` and `frontend` jobs pass on GitHub Actions.
5. Capture run URL, job logs, durations, and exit codes in `docs/phase-1/STEP_1_8_VALIDATION.md` and `docs/audits/STEP_1_8_IMPLEMENTATION_AUDIT.md`.

---

## 5. Rollback & Maintenance

- Fully reversible: delete `.github/workflows/ci.yml` (zero impact on application code or lockfiles).
- When upgrading `uv`, Python, Node, or GitHub Actions SHAs, update via PR and verify both CI jobs pass.
