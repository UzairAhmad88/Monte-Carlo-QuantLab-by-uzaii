# Phase 1, Step 1.8 — Validation Evidence (Corrected)

Executed locally on 2026-12-21 after updating all four actions to verified latest stable release commit SHAs.

---

## 1. `actionlint` Official Release Validation

Downloaded temporarily outside the repository from `rhysd/actionlint` `releases/latest` (`v1.7.12`), SHA-256 verified against the official `actionlint_1.7.12_checksums.txt`, executed, and discarded automatically with `tempfile.TemporaryDirectory()`:

```text
ACTIONLINT_TAG: v1.7.12
ACTIONLINT_ZIP_SHA256_VERIFIED: 6e7241b51e6817ea6a047693d8e6fed13b31819c9a0dd6c5a726e1592d22f6e9
ACTIONLINT_VERSION: 1.7.12
ACTIONLINT_EXIT: 0
ACTIONLINT_STDOUT: (no errors)
ACTIONLINT_STDERR: (none)
```

---

## 2. YAML & Security Policy Check

```text
YAML_VALID: True
PINNED_ACTIONS: 5
```

Confirmed: exact 3 triggers (`pull_request`/`main`, `push`/`main`, `workflow_dispatch`), `permissions: contents: read`, `persist-credentials: false`, `cancel-in-progress: true`, zero `secrets.`, zero `continue-on-error`, zero `|| true`, and all 5 `uses:` lines pinned to 40-char commit SHAs with version comments.

---

## 3. Local Verification Gates

| Gate | Command | Result | Exit Code |
|---|---|---|---|
| Backend pytest | `uv run --frozen --extra dev pytest -q` | **`140 passed, 2 warnings in 3.87s`** | **`0`** |
| Import-linter | `uv run --frozen --extra dev lint-imports` | **`Analyzed 53 files, 50 dependencies. Contracts: 11 kept, 0 broken.`** | **`0`** |
| Frontend tsc | `npx tsc -b` (`apps/web`) | *(no errors)* | **`0`** |
| Frontend build | `npm run build` (`apps/web`) | `31 modules transformed` (production bundle built) | **`0`** |
| `uv.lock` SHA-256 | `Get-FileHash uv.lock -Algorithm SHA256` | `337225499E24943891EF5BFCD4E5A190012BE0AF1F96754E3BCD768066CF526B` (unchanged) | **`0`** |
| `package-lock.json` SHA-256 | `Get-FileHash apps\web\package-lock.json -Algorithm SHA256` | `E0EEE951092C2E0C603D1372066F6EF7502256D937A939718167C0BAB80DB905` (unchanged) | **`0`** |

Warnings observed in pytest (pre-existing, non-fatal):
1. `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.`
2. `DeprecationWarning` in `tests/unit/test_market_data.py:679` (`np.datetime64("NaT")` generic unit).

---

## 4. GitHub-Hosted Execution (`CI-13`)

**Status: PENDING.** No push or PR has been authorized yet; live `ubuntu-latest` GitHub Actions execution remains pending owner authorization to commit and push.
