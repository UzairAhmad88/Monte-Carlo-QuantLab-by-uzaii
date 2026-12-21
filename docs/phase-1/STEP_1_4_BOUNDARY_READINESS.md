# Phase 1, Step 1.4 — Import-Boundary Enforcement Readiness

| Field | Value |
|---|---|
| Review date | 2026-12-21 |
| Prerequisite | Step 1.3 verified (`docs/phase-1/STEP_1_3_FINAL_REVIEW.md`) |
| Governing ADR | ADR-014 (`docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md`) — currently **`Proposed`** |
| Status | **READINESS ONLY — NOT IMPLEMENTED — AWAITING OWNER APPROVAL** |

---

## 1. Objective

Define the exact, enforceable import-boundary contract protecting the ADR-007 Option B modular monolith before Step 1.4 is authorized. Step 1.4 must **not** be implemented until the owner explicitly approves ADR-014 (with or without conditions).

---

## 2. Critical Path Alignment Warning (ADR-007 vs. `docs/ARCHITECTURE.md`)

`docs/ARCHITECTURE.md §2` depicts `quantlab.services` and `quantlab.persistence` as top-level subpackages. **ADR-007 Option B (Accepted 2026-12-21)** actually placed those concerns under `quantlab.api`:

```
src/quantlab/
  engine/          # Pure numerical & stochastic library
  analytics/       # pandas-based statistical analysis
  market_data/     # Provider adapters, normalization, validation
  schemas/         # Shared domain DTOs (Pydantic)
  api/
    core/          # Configuration (pydantic-settings)
    db/            # SQLAlchemy engine/session (future models/repos)
    routes/        # FastAPI HTTP routers
    services/      # Application use-case orchestration
```

**Requirement:** ADR-014 rules in Step 1.4 MUST reference the actual ADR-007 Option B module paths (`quantlab.api.core`, `quantlab.api.db`, `quantlab.api.routes`, `quantlab.api.services`), never hypothetical `quantlab.services` or `quantlab.persistence` paths.

---

## 3. Proposed Import Dependency Matrix

### 3.1 Internal package dependency rules (`src/quantlab/*`)

| Source Package | MAY Import (Internal) | MUST NOT Import (Internal) | Rationale |
|---|---|---|---|
| `quantlab.schemas` | *(none — leaf contract package)* | `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, `quantlab.api` | Shared typed domain objects; zero upward/cyclic dependencies. |
| `quantlab.engine` | *(none — pure numeric leaf; `schemas` forbidden by default unless explicitly widened)* | `quantlab.api` (all subpackages), `quantlab.market_data`, `quantlab.analytics` | ADR-002 / ADR-015 purity: engine is independent of HTTP, DB, data providers, and pandas analytics. |
| `quantlab.analytics` | `quantlab.schemas` *(optional/future)* | `quantlab.api` (all subpackages), `quantlab.market_data` | Statistical analytics operates on validated series, never HTTP/DB or provider adapters. |
| `quantlab.market_data` | `quantlab.schemas` *(optional/future)* | `quantlab.api` (all subpackages), `quantlab.engine`, `quantlab.analytics` | Providers/normalization cannot couple to quant pricing or API/DB layers. |
| `quantlab.api.core` | *(none — leaf config)* | `quantlab.api.db`, `quantlab.api.routes`, `quantlab.api.services`, `quantlab.engine`, `quantlab.market_data`, `quantlab.analytics`, `quantlab.schemas` | Configuration must be importable anywhere inside `api` without cycles. |
| `quantlab.api.db` | `quantlab.api.core`, `quantlab.schemas` | `quantlab.api.routes`, `quantlab.api.services`, `quantlab.engine`, `quantlab.market_data` | Infrastructure layer reads config and maps domain schemas; never calls routes or engine. |
| `quantlab.api.services` | `quantlab.api.core`, `quantlab.api.db`, `quantlab.schemas`, `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data` | `quantlab.api.routes`, `quantlab.api.main` | Use-case orchestration sits directly above engine, analytics, market_data, and db. |
| `quantlab.api.routes` | `quantlab.api.core`, `quantlab.api.services`, `quantlab.schemas` | `quantlab.engine` *(target rule — routes call services, not engine directly)*, `quantlab.api.db` *(target rule — no raw DB sessions in routes)* | Enforces thin HTTP handlers (`docs/ARCHITECTURE.md §2`). |
| `quantlab.api.main` | `quantlab.api.core`, `quantlab.api.routes` | `quantlab.engine`, `quantlab.market_data` | App factory wires config and routers only. |

### 3.2 External library restrictions (`src/quantlab/*`)

| Source Package | Explicitly Forbidden External Libraries | Permitted Today |
|---|---|---|
| `quantlab.engine` | `fastapi`, `starlette`, `uvicorn`, `httpx`, `requests`, `urllib`, `socket`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings`, `pandas`, `subprocess`, `sqlite3` | `numpy`, `scipy`, Python stdlib math/typing/dataclasses/`logging` |
| `quantlab.analytics` | `fastapi`, `starlette`, `uvicorn`, `httpx`, `requests`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings` | `numpy`, `scipy`, `pandas`, stdlib |
| `quantlab.market_data` | `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pydantic_settings` | `pandas`, `numpy`, stdlib (`abc`, etc.); future adapter HTTP clients scoped to `market_data.providers` only |
| `quantlab.schemas` | `fastapi`, `starlette`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg`, `pandas`, `numpy`, `scipy` | `pydantic`, stdlib (`typing`, `datetime`, `decimal`, `uuid`) |

> **Current codebase compatibility:** Checking the verified live import inventory (`STEP_1_3_FINAL_REVIEW.md §4`), **zero** existing files violate any rule in §3.1 or §3.2.

### 3.3 Test package boundaries (`tests/*`)

| Test Tier | MAY Import | MUST NOT Import | Rationale |
|---|---|---|---|
| `tests/unit` | `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, `quantlab.schemas`, `numpy`, `scipy`, `pandas`, `pytest` | `quantlab.api`, `fastapi`, `starlette`, `sqlalchemy`, `alembic`, `psycopg` | Guarantees zero-infrastructure unit tests (`TESTING_AND_VALIDATION_ARCHITECTURE.md §1`). |
| `tests/integration` | All `quantlab.*` packages, `fastapi.testclient`, `httpx`, `pytest` | *(none beyond standard test hygiene)* | Exercises full API/DB/adapter wiring with test doubles/ephemeral DB. |

---

## 4. Enforcement Mechanism Evaluation

| Option | Transitive Graph Check? | Maintenance Cost | Dependency Impact | Assessment |
|---|---|---|---|---|
| **A. `import-linter` (`lint-imports`)** | **Yes** (full static import graph, catches indirect/transitive leaks) | Low (declarative config in `.importlinter` or `pyproject.toml`) | Adds 1 `dev`-only package + `uv.lock` update | **Recommended** — industry-standard Python boundary checker; exact fit for ADR-014 and `AC-REPO-02`. |
| **B. Custom AST Python script** | Only if manually reimplemented | Medium–High (fragile relative-import / re-export handling) | Zero new dependencies | Not recommended — reinvents `import-linter` with higher false-negative risk. |
| **C. `ruff` `TID251` (`banned-api`)** | **No** (single-file syntactic check only; misses transitive leaks) | Very low | Zero new dependencies | Useful *complement*, insufficient alone for architectural layering. |

---

## 5. False-Positive, Maintenance, and Scope Risks

1. **`TYPE_CHECKING` imports:** Type-only imports under `if TYPE_CHECKING:` should be reviewed explicitly. `import-linter` supports `include_external_packages = True` and `ignore_imports`; default should keep rules strict rather than ignoring `TYPE_CHECKING` leaks blindly.
2. **Dynamic/lazy imports:** Function-local `import` statements inside functions are caught by `import-linter`'s AST parser; `importlib.import_module()` is not. Documented as a residual risk for code review.
3. **ADR-014 vs. ADR-015 separation:** Import-boundary enforcement **cannot** catch built-in `open()`, hidden `np.random.default_rng()` calls, or network calls via stdlib `http.client` if not listed. Those purity invariants belong to **ADR-015** (still `Proposed`), not ADR-014.
4. **Placeholder legacy directories:** `packages/` and `apps/api/` remain on disk with `README.md`-only placeholders. `import-linter` must be configured with `root_package = quantlab` (reading from `src/quantlab`) so it does not waste effort scanning empty scaffold directories.
5. **External-package contract support:** When enforcing forbidden external packages (e.g., `fastapi`, `sqlalchemy`, `pandas` in `quantlab.engine`), confirm `import-linter` `include_external_packages = True` works cleanly in the locked Python 3.12 environment during Step 1.4 validation.

---

## 6. Step 1.4 Implementation Scope (Once Owner Approves ADR-014)

**In scope:**
1. Add `import-linter` to `[project.optional-dependencies] dev` in `pyproject.toml` and regenerate `uv.lock` (per ADR-013 locking discipline).
2. Add `.importlinter` (or `[tool.importlinter]` in `pyproject.toml`) encoding §3.1, §3.2, and §3.3 rules against the ADR-007 Option B layout.
3. Run `uv run --frozen --extra dev lint-imports` against the clean repository and verify 100% pass.
4. Perform **negative verification**: temporarily introduce deliberate test violations (e.g., `quantlab.engine` importing `fastapi`, `quantlab.market_data` importing `quantlab.engine`, `tests/unit` importing `quantlab.api`), confirm `lint-imports` exits non-zero with clear contract failure output, then revert immediately (never commit violations).
5. Document exact CI command (`uv run --frozen --extra dev lint-imports`) for Step 1.8 CI pipeline wiring.

**Explicitly out of scope for Step 1.4:**
- No application source code changes in `src/quantlab/`.
- No full CI pipeline setup (Step 1.8).
- No configuration hardening (Step 1.5), pandas-3 test fix (Step 1.6), or frontend build fix (Step 1.7).
- No ADR-015 purity rules implementation (separate ADR, still `Proposed`).
- No deletion/relocation of the 13 legacy placeholder directories.

---

## 7. Step 1.4 Acceptance Criteria (`AC-REPO-02`)

1. Owner has explicitly approved ADR-014 (recorded in `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md` before implementation begins).
2. Boundary rule configuration exists and targets actual ADR-007 Option B paths (`quantlab.api.*`, `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, `quantlab.schemas`).
3. `uv run --frozen --extra dev lint-imports` exits `0` on the clean repository.
4. Deliberate violation tests prove each critical contract fails loudly (exit non-zero) — including at least: `engine → fastapi`, `engine → pandas`, `market_data → engine`, `api.routes → engine`, and `tests/unit → quantlab.api`.
5. `pytest` baseline remains unchanged (no regressions introduced; known pandas-3 failure untouched).
6. Step 1.8 CI integration command is documented and verified runnable locally on Windows.
