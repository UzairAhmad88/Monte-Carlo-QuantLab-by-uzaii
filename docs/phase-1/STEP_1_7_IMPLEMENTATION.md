# Phase 1, Step 1.7 — Frontend TypeScript / Vite Build Reliability

| Field | Value |
|---|---|
| Date | 2026-12-21 |
| Scope | Fix the long-standing frontend TypeScript build failure (`ImportMeta.env`), first confirmed in `docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md` and re-confirmed in `docs/phase-1/STEP_1_1_REPOSITORY_BASELINE.md` §3 |
| Dependencies changed | **None** (`apps/web/package.json` and `apps/web/package-lock.json` unchanged; no `npm install` was run) |
| TypeScript check | **PASS, exit 0** (was: `exit 1`, `TS2339: Property 'env' does not exist on type 'ImportMeta'`) |
| Production build | **PASS, exit 0** — `tsc -b && vite build` completes, emits `dist/index.html`, `dist/assets/*.css`, `dist/assets/*.js` |
| Status | **COMPLETE — AWAITING OWNER REVIEW** (Step 1.6 was accepted with conditions per the owner's instruction opening this step; this document does not itself mark Step 1.7 accepted) |

> **Housekeeping-remediation note (2026-12-21, same day, after the independent audit)**: the independent
> audit (`docs/audits/STEP_1_7_FINAL_INDEPENDENT_AUDIT.md`) found two low-severity findings — HK-1
> (`.claude/launch.json` not covered by `.gitignore`) and HK-2 (`apps/web/tsconfig.tsbuildinfo` likewise not
> covered) — neither a defect in the TypeScript/Vite fix itself. Both are now resolved; see §6 below. The
> audit's own findings table is unchanged and not retroactively rewritten.

---

## 1. Root Cause — confirmed by direct inspection, not assumed

**The exact compiler error, reproduced fresh before any change:**
```
$ npx tsc -b
src/App.tsx(3,25): error TS2339: Property 'env' does not exist on type 'ImportMeta'.
```
This matches the baseline exactly as previously documented (`PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md` line 438,
`STEP_1_1_REPOSITORY_BASELINE.md` §3) — no drift, no new error introduced since those passes.

**Root cause, verified by inspecting every relevant file rather than assumed:**
- `apps/web/src/App.tsx:3` is the **only** use of `import.meta.env` in the project (confirmed by a
  project-wide grep): `const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";`
- `apps/web/tsconfig.json` has `"include": ["src"]` and no `types` array naming `vite/client`.
- **No `src/vite-env.d.ts` (or any `.d.ts` file) existed anywhere in `apps/web/`** — confirmed by a direct
  filesystem search before making any change. Vite's own type declarations for `import.meta.env`
  (`ImportMetaEnv`, the `ImportMeta.env` augmentation) live in `node_modules/vite/client.d.ts` (confirmed
  present and correct in the installed `vite` package — this is not a missing-dependency problem), but
  nothing in the project ever references that file, so TypeScript never loads the augmentation and treats
  `ImportMeta` as the bare DOM-lib type with no `env` property.
- `apps/web/vite.config.ts` is unrelated to this error — it configures the Vite dev/build process itself, not
  TypeScript's view of `import.meta`.
- This was **not** assumed to be "just a missing declaration" without verification: the exact compiler error
  was reproduced first, the installed `vite` package was inspected directly to confirm its client types exist
  and are well-formed, and a project-wide search confirmed no existing (perhaps misplaced or misnamed)
  environment declaration file was being silently ignored by `tsconfig.json`'s `include`.

## 2. The Fix — minimal, standards-compliant

**One new file**, `apps/web/src/vite-env.d.ts`:
```ts
/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL?: string;
}
```

This is the fix Vite's own documentation and official project scaffolding (`npm create vite`) ships by
default for every TypeScript template — not a project-specific workaround. Why each part is
standards-compliant and minimal:

- **`/// <reference types="vite/client" />`** is the one-line, officially documented way to bring in Vite's
  `ImportMeta`/`ImportMetaEnv` type augmentation (`node_modules/vite/types/importMeta.d.ts`). It requires no
  `tsconfig.json` change: `vite-env.d.ts` is inside `src/`, which `tsconfig.json`'s existing
  `"include": ["src"]` already covers, so TypeScript picks it up automatically.
- **The `ImportMetaEnv` interface block** augments (via TypeScript's documented declaration-merging — not a
  redeclaration or override) the base `ImportMetaEnv` interface vite/client already defines. The base
  interface already carries `[key: string]: any`, so `VITE_API_URL` was already implicitly `any`; this
  augmentation gives it its own explicit, correct type (`string | undefined`, matching the "an env var that
  may be unset, falling back to a default" usage at `App.tsx:3`) instead. No conflicting or duplicate
  declaration is introduced: this is the single declaration for `VITE_API_URL`, and the merge with
  vite/client's own `ImportMetaEnv` was verified to produce no TypeScript error (confirmed by the passing
  `tsc -b` run below).
- **No `interface ImportMeta { readonly env: ImportMetaEnv }` redeclaration was added.** Vite's own
  documentation example includes one, but it is redundant here: `vite/client.d.ts` already declares
  `ImportMeta.env: ImportMetaEnv`, and since `ImportMetaEnv` is itself augmented by name, that existing
  declaration already resolves to the richer, merged interface. Adding a second, identical `ImportMeta`
  declaration would add nothing and was deliberately left out to avoid an unnecessary duplicate declaration
  (per this step's explicit instruction).
- **No `@ts-ignore`, no broad `any`, no suppression.** `import.meta.env.VITE_API_URL` is now correctly and
  precisely typed as `string | undefined`, matching its actual runtime nullability.
- **No server-side secret is exposed.** `VITE_API_URL` is a public, client-side base-URL setting (the
  frontend's own backend endpoint address) — exactly the kind of value Vite's `VITE_`-prefixed env-var
  convention is designed for public exposure. No other environment variable is referenced anywhere in
  `apps/web/src/`, so nothing else was typed or exposed.
- **No dependency was installed or upgraded.** `vite/client.d.ts` ships inside the already-installed `vite`
  package; the fix only adds a reference to a file that was already present in `node_modules`.

## 3. Scope Discipline

Confirmed, by direct inspection, that the fix touches exactly one new file and introduces no other change:
- No change to `apps/web/package.json` or `apps/web/package-lock.json` (verified: lockfile's on-disk
  modification time predates this entire session; no `npm install` was run at any point).
- No change to `apps/web/tsconfig.json` or `apps/web/vite.config.ts`.
- No change to `apps/web/src/App.tsx` or `apps/web/src/main.tsx` (application behavior untouched).
- No backend file touched.
- No new dependency added.
- No frontend redesign, new feature, or unrelated refactor.

## 4. A local verification aid added outside `apps/web/` (disclosed, not hidden)

To visually confirm the fix preserves the app's existing runtime behavior (not only that it compiles), a
`.claude/launch.json` was added at the repository root so this session's browser tooling could start the Vite
dev server. This file is **not part of the application** — it is a local development-tool convenience for
this review, analogous to a developer's own IDE run-configuration, and contains no secrets or behavior
changes. It is called out explicitly here rather than silently left in the tree; the project owner may keep
it (useful for future frontend verification) or remove it.

## 5. Deferred / Out of Scope

Per this step's explicit restrictions: no test or lint tooling exists yet in `apps/web/` (no `test`/`lint`
script in `package.json`, no ESLint config, no test files or test runner config anywhere in the project) —
this is a pre-existing gap, not something this step's narrow TypeScript-build-reliability objective covers,
and none was installed or configured here per the "no package installation unless strictly necessary"
restriction. Setting up frontend testing/linting, if desired, belongs to a future, explicitly-scoped step.

## 6. Housekeeping Remediation (HK-1, HK-2) — same day, after the independent audit

The independent audit (`docs/audits/STEP_1_7_FINAL_INDEPENDENT_AUDIT.md`) found two low-severity gaps, both
now resolved. Neither required touching any application file.

**HK-1 — `.claude/launch.json` was not covered by `.gitignore`.** It is a local dev-tool convenience (§4
above), not application code, but was untracked only because nothing in the repository had been committed
yet — not because Git would actually exclude it. Resolved by adding a single, specific `.gitignore` entry,
`.claude/launch.json`, rather than ignoring the whole `.claude/` directory: no justification exists for the
broader exclusion, and a future file placed there (e.g. a shared command or skill config) may be intended to
be tracked. The local configuration itself was **preserved**, not deleted — only its Git visibility changed.
Verified: `git check-ignore -v .claude/launch.json` now reports a match against this new rule (exit `0`);
`git check-ignore -v .claude/` still reports no match (exit `1`), confirming the directory itself remains
un-ignored.

**HK-2 — `apps/web/tsconfig.tsbuildinfo` (TypeScript's own incremental-build cache, produced by `tsc -b`,
pre-existing behavior not introduced by this step's fix) was likewise uncovered.** Checked first whether an
existing general rule already covered it: no — `dist/`, `build/`, and `node_modules/` are ignored, but
nothing matched a `.tsbuildinfo` file. Checked whether other such files exist anywhere in the project
(excluding `node_modules/`): only this one, since `apps/web` has a single, non-composite `tsconfig.json` with
no project references. Resolved by adding `*.tsbuildinfo` — scoped to the exact, TypeScript-specific
extension (not a broad wildcard that could match unrelated files), and written without a path prefix so it
also covers any future `.tsbuildinfo` file at any depth, should the project later add more `tsconfig.json`
project references.

**Verification, fresh:**
| # | Check | Result |
|---|---|---|
| 1 | Both files exist locally | `.claude/launch.json` and `apps/web/tsconfig.tsbuildinfo` both present on disk |
| 2 | Both ignored by Git | `git check-ignore -v` matches both, against the two new rules respectively |
| 3 | Neither staged | `git diff --cached --stat` empty |
| 4 | TypeScript compilation | `npx tsc -b` → exit `0` |
| 5 | Production build | `npm run build` → exit `0`, `✓ built in 1.23s` |
| 6 | Build cache remains ignored after compiling | Re-ran `git check-ignore -v apps/web/tsconfig.tsbuildinfo` *after* the fresh `tsc -b` run above — still matches |
| 7 | No application source/dependency/lockfile changed | File-mtime scan of `apps/web/src/`, `package.json`, `package-lock.json`, `vite.config.ts` — none touched by this remediation |
| 8 | Original Step 1.7 implementation byte-identical | `sha256sum` of `vite-env.d.ts`, `App.tsx`, `main.tsx`, `package.json`, `tsconfig.json`, `vite.config.ts`, `package-lock.json` — every hash matches the value recorded in the original Step 1.7 evidence exactly |
| 9 | No commits or remotes *(historical state at time of remediation)* | `## No commits yet on main`; `git remote -v` empty |

> **Current Git-state note (2026-12-21, post-remediation):** Row 9 above reflects the historical Git state
> before the owner-authorized initial push. Current state: branch `main`, initial commit
> `0baa2a0d27cdd0f2c008981b44c04b6e44fa5b3d`, remote `origin`
> (`UzairAhmad88/Monte-Carlo-QuantLab-by-uzaii`).

**File changed by this remediation:** `.gitignore` only (two new entries appended). No other file was
modified.
