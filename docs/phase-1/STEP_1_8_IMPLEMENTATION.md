# Phase 1, Step 1.8 — GitHub Actions CI Foundation Implementation (Corrected)

| Field | Value |
|---|---|
| Date | 2026-12-21 |
| Workflow file | `.github/workflows/ci.yml` |
| Triggers | `pull_request` (`main`), `push` (`main`), `workflow_dispatch` |
| Permissions | `contents: read` (least privilege; `persist-credentials: false` on checkout) |
| Concurrency | `${{ github.workflow }}-${{ github.ref }}` with `cancel-in-progress: true` |
| Static validation | **`actionlint 1.7.12` PASS (exit `0`, zero errors)** |
| Status | **LOCALLY IMPLEMENTED & VALIDATED — `CI-13` (GitHub-hosted run) PENDING AUTHORIZED PUSH** |

---

## 1. Pinned GitHub Actions (Verified Official Release Commits)

Verified via both `git ls-remote --tags` and the GitHub REST API (`/git/ref/tags/<tag>` + `/releases/tags/<tag>`), confirming every tag is a lightweight tag pointing directly to the release commit (not an annotated tag object) and a stable non-prerelease:

| Action | Version Comment | Tag Type | Full Commit SHA | Previous (Superseded) | Job(s) |
|---|---|---|---|---|---|
| `actions/checkout` | `# v7.0.1` | lightweight (commit) | `3d3c42e5aac5ba805825da76410c181273ba90b1` | `v4.4.0` | `backend`, `frontend` |
| `actions/setup-python` | `# v7.1.0` | lightweight (commit) | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | `v5.6.0` | `backend` |
| `astral-sh/setup-uv` | `# v10.4.2` | lightweight (commit) | `36300bab3f61b84e19f32b6bd26b7897f3c7e951` | `v7.6.0` | `backend` |
| `actions/setup-node` | `# v7.2.0` | lightweight (commit) | `8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce` | `v4.4.0` | `frontend` |

*Note on `astral-sh/setup-uv`:* Both `v10.3.1` (`18d369b23da25a81e9458561248e1aafff6a70fa`) and the newer latest stable `v10.4.2` (`36300bab3f61b84e19f32b6bd26b7897f3c7e951`, `prerelease=False`, `draft=False`) were verified; `v10.4.2` is pinned.

Python `3.12`, Node.js `22`, and `uv` `0.12.7` were left unchanged. Zero floating action tags and zero repository secrets are used.

---

## 2. Jobs & Exact Commands

### `backend` (`ubuntu-latest`)
- Python `3.12`
- `uv` pinned to `0.12.7` with `enable-cache: true` and `cache-dependency-glob: "uv.lock"`
- `uv sync --frozen --extra dev`
- `uv run --frozen --extra dev pytest -v`
- `uv run --frozen --extra dev lint-imports`

### `frontend` (`ubuntu-latest`, `working-directory: apps/web`)
- Node.js `22` with `cache: npm` and `cache-dependency-path: apps/web/package-lock.json`
- `npm ci`
- `npx tsc -b`
- `npm run build`

---

## 3. Security & Failure Policy

- `permissions: contents: read`; `persist-credentials: false` on both checkouts.
- `concurrency` cancels obsolete runs per workflow + ref.
- No `continue-on-error: true`, no `|| true`, no skipped/ignored failures, no fake test/lint steps.
- No deployment, release, publishing, or branch-protection steps.
- Pre-existing Step 1.7 doc edits and Step 1.8 planning docs preserved untouched.
