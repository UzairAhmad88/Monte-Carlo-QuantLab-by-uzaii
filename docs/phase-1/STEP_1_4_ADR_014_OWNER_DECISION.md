# Phase 1, Step 1.4 — ADR-014 Owner Decision Sheet

| Field | Value |
|---|---|
| ADR | ADR-014 — Mechanical enforcement of module dependency direction |
| Source record | `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md` (lines 58–79) |
| Current recorded status | **`Proposed`** (not modified by this review) |
| Independent recommendation | **APPROVE WITH CONDITIONS** |
| Owner decision | **PENDING** (awaiting explicit owner sign-off) |

> **Governance note:** This recommendation is an independent architectural assessment only. It is **not** owner approval. ADR-014 remains `Proposed` until the owner explicitly approves, modifies, or rejects it.

---

## 1. Summary of ADR-014 Proposal

ADR-014 proposes enforcing module dependency direction automatically via an import-boundary checker (e.g., `import-linter`) run in CI rather than relying on documentation or manual code review alone.

## 2. Independent Assessment

- **Does it protect ADR-007?** Yes, **provided** the rules target the actual ADR-007 Option B paths (`quantlab.api.{core,db,routes,services}` nested inside `api/`), not the older `quantlab.services` / `quantlab.persistence` labels in `docs/ARCHITECTURE.md §2`.
- **Is the enforcement mechanism right?** Yes — a dedicated static import-graph checker (`import-linter`) catches transitive leaks and aliased imports that regex/grep or `ruff TID251` alone cannot catch.
- **Is now the right time?** Yes — the repository is small (14 non-`__init__.py` modules, zero existing violations), so introducing enforcement now prevents architectural drift before Phase 2 (market-data ingestion/DB) and Phase 3+ (engine growth).

## 3. Recommended Conditions for Approval

1. **Target ADR-007 Option B paths explicitly** — configure contracts against `quantlab.api.{core,db,routes,services}`, `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, and `quantlab.schemas`.
2. **Authorize one `dev`-only dependency (`import-linter`)** — add to `[project.optional-dependencies] dev` in `pyproject.toml` and update `uv.lock` in Step 1.4 per ADR-013.
3. **Adopt the full dependency matrix** documented in `docs/phase-1/STEP_1_4_BOUNDARY_READINESS.md §3`, covering both production (`src/quantlab/*`) and test-tier boundaries (`tests/unit` isolated from `quantlab.api`, `fastapi`, `sqlalchemy`).
4. **Verify negative cases** — Step 1.4 acceptance requires demonstrating (temporarily, without committing violations) that deliberate violations fail `lint-imports` with non-zero exit status.
5. **Keep CI pipeline wiring in Step 1.8** — Step 1.4 delivers the rule file, locked tool, passing check, and documented CLI command (`uv run --frozen --extra dev lint-imports`). Full CI workflow creation stays in Step 1.8.
6. **Keep ADR-015 separate** — do not conflate import-boundary enforcement (ADR-014) with runtime purity rules (open/RNG/I/O, ADR-015).

## 4. Decision Options for Owner

- [ ] **Approve** ADR-014 as originally written
- [ ] **Approve with conditions** (Conditions 1–6 above) — *recommended*
- [ ] **Request revision** (specify changes)
- [ ] **Reject / Defer**

Owner signature / date: `__________________________`
