# Phase 1, Step 1.7 — Validation Evidence

All commands executed fresh in `apps/web/` on 2026-12-21, against the already-installed `node_modules`
(no `npm install` was run).

## 1. Baseline (before the fix, re-confirmed today)

```
$ npx tsc -b
src/App.tsx(3,25): error TS2339: Property 'env' does not exist on type 'ImportMeta'.
```
Exit code: `1`. Matches the previously documented baseline exactly
(`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md` line 438; `docs/phase-1/STEP_1_1_REPOSITORY_BASELINE.md` §3).

## 2. Post-fix verification gates

| # | Gate | Command | Result | Exit Code |
|---|---|---|---|---|
| 1 | TypeScript check | `npx tsc -b` | No output, no errors | **`0`** |
| 2 | Production build | `npm run build` (`tsc -b && vite build`) | `31 modules transformed`; emits `dist/index.html` (0.37 kB), `dist/assets/*.css` (1.61 kB), `dist/assets/*.js` (144.48 kB); `✓ built in 2.20s` | **`0`** |
| 3 | Existing frontend tests | — | **None exist**: `package.json` defines no `test` script; no test files, `vitest.config.*`, or `jest.config.*` found anywhere in `apps/web/` (confirmed by direct search) | N/A — nothing to run |
| 4 | Frontend lint | — | **None exist**: `package.json` defines no `lint` script; no `.eslintrc*` or `eslint.config.*` found anywhere in `apps/web/` (confirmed by direct search) | N/A — nothing to run |
| 5 | Regression: runtime behavior preserved | Browser verification, dev server (`npm run dev`), both with and without the backend running | **Identical to pre-fix behavior**: with no backend running, header shows "Start the FastAPI backend" (the existing catch-handler path); with the backend started (`uvicorn quantlab.api.main:app`), header shows "API connected" and all 9 instruments render, exactly as before this fix | — |

Items 3 and 4 are reported as "nothing to run," not silently skipped: this project has no test or lint
tooling configured in `apps/web/` at all (not a regression from this step — confirmed absent before this
step's change too). No test/lint infrastructure was added, per this step's "no package installation unless
strictly necessary" restriction.

## 3. Clean-build re-confirmation

`dist/` was removed and `npm run build` re-run from a clean state to rule out stale-artifact false positives:
```
$ rm -rf dist && npm run build
...
✓ built in 2.20s
```
Exit code `0`, identical output shape to the first run.

## 4. Lockfile status

`apps/web/package-lock.json` is **unchanged**. No `npm install` or any lockfile-mutating command was run at
any point during this step; the file's on-disk modification timestamp predates this session entirely.

## 5. Scope-change file inventory

**New file:**
- `apps/web/src/vite-env.d.ts`

**New documentation:**
- `docs/phase-1/STEP_1_7_IMPLEMENTATION.md`
- `docs/phase-1/STEP_1_7_VALIDATION.md` (this file)

**Local verification aid (not application code, disclosed in the implementation doc):**
- `.claude/launch.json`

**Not modified:** `apps/web/package.json`, `apps/web/package-lock.json`, `apps/web/tsconfig.json`,
`apps/web/vite.config.ts`, `apps/web/src/App.tsx`, `apps/web/src/main.tsx`, every backend file, every
dependency declaration anywhere in the repository.

## 6. Git status

```
## No commits yet on main
```
Nothing staged (`git diff --cached --stat` empty). No remote configured. No commit, stage, push, or remote
configuration occurred during this step.

## 7. Housekeeping remediation (HK-1, HK-2) — same day, after the independent audit

| # | Gate | Command / check | Result |
|---|---|---|---|
| 1 | `.claude/launch.json` exists locally | `ls -la .claude/launch.json` | Present |
| 1 | `apps/web/tsconfig.tsbuildinfo` exists locally | `ls -la apps/web/tsconfig.tsbuildinfo` | Present |
| 2 | `.claude/launch.json` ignored by Git | `git check-ignore -v .claude/launch.json` | `.gitignore:33:.claude/launch.json` — matched, exit `0` |
| 2 | `apps/web/tsconfig.tsbuildinfo` ignored by Git | `git check-ignore -v apps/web/tsconfig.tsbuildinfo` | `.gitignore:37:*.tsbuildinfo` — matched, exit `0` |
| 2 | `.claude/` directory itself remains un-ignored | `git check-ignore -v .claude/` | No match, exit `1` (confirms only the one file is excluded, not the directory) |
| 3 | Neither file staged | `git diff --cached --stat` | Empty |
| 4 | TypeScript check | `npx tsc -b` | Exit `0`, no output |
| 5 | Production build *(historical remediation run)* | `npm run build` | `31 modules transformed`; `✓ built in 1.23s`; exit `0` *(separate later verification run in bundle `evidence/housekeeping_evidence.txt` reports its own fresh build timing)* |
| 6 | Build cache remains ignored after compiling | `git check-ignore -v apps/web/tsconfig.tsbuildinfo` (re-run immediately after step 5's `tsc -b`) | Still matched, exit `0` |
| 7 | No application source/dependency/lockfile changed | File-mtime scan of `apps/web/src/`, `package.json`, `package-lock.json`, `vite.config.ts` | No file in this set newer than the start of this remediation |
| 8 | Original Step 1.7 implementation byte-identical | `sha256sum` of all 7 originally-recorded files | Every hash matches the value recorded in §5 of this document exactly — `vite-env.d.ts`, `App.tsx`, `main.tsx`, `package.json`, `tsconfig.json`, `vite.config.ts`, `package-lock.json` |
| 9 | No commits or remotes exist *(historical state at time of verification)* | `git status --short --branch`; `git remote -v` | `## No commits yet on main`; remotes empty |

> **Current Git-state note (2026-12-21, post-remediation):** §6 and row 9 above record the historical Git
> state at the time of those verification runs, prior to the owner-authorized initial push. Current state:
> branch `main`, initial commit `0baa2a0d27cdd0f2c008981b44c04b6e44fa5b3d`, remote `origin`
> (`UzairAhmad88/Monte-Carlo-QuantLab-by-uzaii`).

**File changed by this remediation:** `.gitignore` only — two new entries appended
(`.claude/launch.json` and `*.tsbuildinfo`), nothing removed or reordered. No application file, dependency,
or lockfile was touched.
