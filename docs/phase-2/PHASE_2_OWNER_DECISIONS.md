# Phase 2 — Owner Decisions Required Before Implementation (Revised)

| Field | Value |
|---|---|
| Status | **PENDING OWNER REVIEW (NO ADR APPROVED BY THIS DOCUMENT)** |
| Revision | Correction round (2026-12-22) |

---

## Five Gating Proposed ADRs

| ADR | Current Status | Existing Proposal | Recommended Decision | Consequence of Deferring | Exact Phase 2 Work Blocked |
|---|---|---|---|---|---|
| **ADR-006** | **`Accepted` (2026-12-22)** | v1 universe = `PSO`, `HBL`, `OGDC`, `MEBL` (PSX), `XAUUSD` (vendor OTC spot only, never LBMA), `BTCUSDT`, `ETHUSDT`; registry extensible | **Approved by owner (2026-12-22)** | Resolved | Unblocked for instrument scope *(ADR-008 licensing gate still applies)* |
| **ADR-008** | **`Accepted` (2026-12-22)** | Licence-first policy: user CSV (rights + validation) & synthetic cleared for prod; Binance internal-only pending written commercial rights; PSX authorized provider only; XAUUSD OTC spot only; no LBMA without licence; FX/PKR via user CSV initially | **Approved by owner (2026-12-22)** | Resolved | Unblocked for licensing posture *(specific vendor selection & signed commercial contracts remain open)* |
| **ADR-010** | **`Accepted` (2026-12-22)** | PostgreSQL authoritative initial persistence; standard tables/indexes; SQLAlchemy 2.x + Alembic; DB constraints/triggers/permissions; repository/service boundaries; no SQLAlchemy in `quantlab.engine`; TimescaleDB deferred | **Approved by owner (2026-12-22)** | Resolved | Unblocked for DB engine choice |
| **ADR-016** | **`Accepted` (2026-12-22)** | 6-stage pipeline: (1) Source Acquisition → (2) Raw Ingestion → (3) Normalization → (4) Data Quality Validation (no silent repair; quarantine/reject) → (5) Persistence & Provenance (ADR-010) → (6) Historical Retrieval for Analytics (eligible only). *(Supersedes earlier 5-stage draft wording.)* | **Approved by owner (2026-12-22)** | Resolved | Unblocked for pipeline architecture *(ADR-008 licensing gate still applies)* |
| **ADR-018** | **`Accepted` (2026-12-22)** | Persistence classification: `Dataset`, OHLCV observations, `DataQualityIssue`, `ProvenanceRecord` = Immutable; `ValidationResult` = Append-only; `DataImportJob` = Controlled mutable; `dataset_id` = Restricted write-once update (`NULL` → valid once). Enforced via PostgreSQL triggers/permissions | **Approved by owner (2026-12-22)** | Resolved | Unblocked for entity persistence rules |

---

## Unresolved Trade-Offs Requiring Owner Input (Non-ADR)

1. **Replacement of `data_kind` with `(data_origin, temporal_class, is_synthetic)`:** Confirm whether to keep ADR-003's text untouched (mapping `"synthetic"` view in code, recommended) or issue a follow-up clarifying ADR note later.
2. **Default `max_staleness_hours` FX policy values:** Confirm proposed defaults (`72h` weekday FX, `24h` crypto).
3. **Git disposition of 4 outstanding Phase 1 closure docs** (`STEP_1_8_VALIDATION.md`, `STEP_1_8_IMPLEMENTATION_AUDIT.md`, `PHASE_1_FINAL_CLOSURE_AUDIT.md`, `PHASE_1_EXIT_CRITERIA.md`).
4. **Local PostgreSQL setup for Step 2.6** (native Postgres vs. Docker Desktop vs. CI-only service container).
5. **Frontend test/lint tooling timing** (Vitest + ESLint — recommended at Phase 10 unless owner wants earlier).

## ADR Governance Reminder

- **Accepted:** `ADR-006` (`2026-12-22`), `ADR-007` (`2026-12-21`), `ADR-008` (`2026-12-22`), `ADR-010` (`2026-12-22`), `ADR-016` (`2026-12-22`), `ADR-018` (`2026-12-22`); `ADR-001`–`005` (`Accepted (inherited; confirm)`).
- **Accepted with Conditions:** `ADR-014` (`2026-12-21`).
- **Proposed (NOT approved):** `ADR-009`, `ADR-011`–`013`, `ADR-015`, `ADR-017`, `ADR-019`–`021` *(all five Phase 2 gating ADRs are now `Accepted`)*.
