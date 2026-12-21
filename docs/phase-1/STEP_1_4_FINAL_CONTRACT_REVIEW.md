# Phase 1, Step 1.4 — Final Contract Precision Check (`api_main_isolation`)

| Field | Value |
|---|---|
| Date | 2026-12-21 |
| Scope | Precision check and non-weakening fix for `quantlab.api.main` import boundaries |
| Tool | `import-linter 2.18` |
| Status | **COMPLETE — AWAITING OWNER REVIEW** |

---

## 1. Actual Import Graph Findings

Direct inspection of `src/quantlab/api/` modules:

- **`quantlab.api.main`** (`src/quantlab/api/main.py`):
  - `fastapi.FastAPI`
  - `fastapi.middleware.cors.CORSMiddleware`
  - `quantlab.api.routes.health.router`
  - `quantlab.api.routes.instruments.router`
- **`quantlab.api.routes.health`**: `fastapi.APIRouter` only.
- **`quantlab.api.routes.instruments`**: `fastapi.APIRouter`, `quantlab.schemas.instruments.Instrument`.
- **`quantlab.api.services.simulation_service`**: zero imports (stub).

**Transitive chain present today:**
`quantlab.api.main` → `quantlab.api.routes.instruments` → `quantlab.schemas.instruments`

**Future legitimate transitive chain:**
`quantlab.api.main` → `quantlab.api.routes.*` → `quantlab.api.services.*`

---

## 2. `import-linter 2.18` Direct vs. Indirect Behavior

Confirmed directly from `importlinter.contracts.forbidden.ForbiddenContract`:

- Default: `allow_indirect_imports = False` (checks all transitive upstream chains via `graph.find_upstream_modules(...)`).
- With `allow_indirect_imports = True`: checks **only direct imports** (`graph.find_modules_directly_imported_by(...)`).

**Why naive edits would be wrong:**
1. Adding `quantlab.schemas` (or `quantlab.api.services`) to the existing transitive `api_main_isolation` contract would **break** legitimate transitive imports through `quantlab.api.routes`.
2. Setting `allow_indirect_imports = True` on the existing `api_main_isolation` contract would **weaken** the existing transitive ban on `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, and `quantlab.api.db`.

---

## 3. Exact Non-Weakening Correction Applied

Left `api_main_isolation` (and all other 9 existing contracts) completely unchanged, and added a **separate** direct-only contract in `.importlinter`:

```ini
[importlinter:contract:api_main_direct_isolation]
name = API main does not directly import services or schemas
type = forbidden
allow_indirect_imports = True
source_modules =
    quantlab.api.main
forbidden_modules =
    quantlab.api.services
    quantlab.schemas
```

This simultaneously:
- Preserves full **transitive** prohibition of `engine`, `analytics`, `market_data`, and `api.db` from `api.main`.
- Prohibits **direct** imports of `quantlab.api.services` and `quantlab.schemas` from `api.main`.
- Allows legitimate **transitive** imports through `quantlab.api.routes`.

---

## 4. Probe Verification Results

Temporarily probed using byte-exact backup/restore (`System.IO.File::ReadAllBytes`/`WriteAllBytes`):

| Probe | Change Tested | Exit Code | Result |
|---|---|---|---|
| **Probe A (negative)** | `quantlab.api.main` directly imports `quantlab.api.services` | **`1`** | `API main does not directly import services or schemas BROKEN` (`10 kept, 1 broken`) |
| **Probe B (negative)** | `quantlab.api.main` directly imports `quantlab.schemas` | **`1`** | `API main does not directly import services or schemas BROKEN` (`10 kept, 1 broken`) |
| **Probe C (positive transitive)** | `api.main → api.routes._probe_transitive_svc → quantlab.api.services` | **`0`** | `API main does not directly import services or schemas KEPT` (`11 kept, 0 broken`) |

Existing transitive import `api.main → api.routes.instruments → quantlab.schemas.instruments` also passed throughout.

**Restoration verification (`src/quantlab/api/main.py`):**
- Original SHA-256: `7C47C81B05E10F86865E40CBD98EF91D7CD58DA5AAC40E9E4DC0E0BED505AB04`
- Restored SHA-256: `7C47C81B05E10F86865E40CBD98EF91D7CD58DA5AAC40E9E4DC0E0BED505AB04`
- Match: **`True`**

Temporary route probe file `src/quantlab/api/routes/_probe_transitive_svc.py` was removed immediately in `finally`.

---

## 5. Final Clean `lint-imports` Result

```text
EXIT_CODE: 0
Analyzed 46 files, 33 dependencies.
Schemas is a leaf contract package KEPT
Quantitative engine isolation (ADR-002 / ADR-014) KEPT
Analytics isolation (pandas allowed, no API/DB/market_data/engine) KEPT
Market data isolation (no API/DB/engine/analytics) KEPT
API core config is a leaf package KEPT
API db depends only on core and schemas KEPT
API services cannot import routes or main KEPT
API routes must go through services (no direct engine/analytics/market_data/db) KEPT
API main assembles core and routes only KEPT
API main does not directly import services or schemas KEPT
Unit tests remain zero-infrastructure (no api/web/db imports) KEPT
Contracts: 11 kept, 0 broken.
```

---

## 6. Changed-File Inventory

- **Updated:** `.importlinter` (added 1 new contract: `api_main_direct_isolation`; zero changes to any existing contract).
- **Created:** `docs/phase-1/STEP_1_4_FINAL_CONTRACT_REVIEW.md`
- **Untouched:** `src/quantlab/*` (including bit-identical `main.py`), `tests/*`, `pyproject.toml`, `uv.lock`, all ADRs, CI workflows.

---

## 7. Git State

- Branch: `No commits yet on main`
- Staged: none (`git diff --cached --stat` empty)
- Remotes: none (`git remote -v` empty)
- Nothing committed or pushed.
