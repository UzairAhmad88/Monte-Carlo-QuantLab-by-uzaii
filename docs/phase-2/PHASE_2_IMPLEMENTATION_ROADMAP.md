# Phase 2 — Sequenced Implementation Roadmap (Revised)

| Field | Value |
|---|---|
| Status | **PROPOSED — NOT STARTED (AWAITING OWNER APPROVAL OF STEP 2.0 & REQUIRED ADRs)** |
| Revision | Correction round (2026-12-22): aligned with `P2-AC-01a/01b`, immutable versions, `daily.py`, and local-only guard |

---

## Sequence Overview

| Step | Title | Depends On | Primary ACs | ADRs Required Before Implementation |
|---|---|---|---|---|
| **2.0** | Discovery, Architecture Review & Planning *(current)* | Phase 1 closed | Planning gate | None (planning only) |
| **2.1** | Canonical Domain Models & Pydantic Schemas | 2.0 | `P2-AC-01a` | **ADR-006**, **ADR-018** |
| **2.2** | Provider Adapter Contracts & Typed Errors | 2.1 | `P2-AC-02` | **ADR-008**, **ADR-016** |
| **2.3** | CSV Ingestion Parser, Mapping & Attestation Provenance | 2.2 | `P2-AC-06`, `P2-AC-07` | **ADR-008**, **ADR-016** |
| **2.4** | Synthetic Market-Data Fixture Generator (`is_synthetic=True`) | 2.1, 2.2 | `P2-AC-08` | **ADR-016** (ADR-003 inherited) |
| **2.5** | Normalization (`daily.py` + `source_timestamp`) & Quality Service | 2.2, 2.3, 2.4 | `P2-AC-03`, `P2-AC-04`, `P2-AC-05`, `P2-AC-06` | **ADR-016** |
| **2.6** | PostgreSQL Persistence, Lazy Session (`SEC-F03`), Alembic & Repos | 2.1, 2.5 | `P2-AC-01b`, `P2-AC-09`, `P2-AC-10` | **ADR-010**, **ADR-018** |
| **2.7** | Historical Data APIs, Eligibility Gate & Local-Only Guard | 2.6 | `P2-AC-07`, `P2-AC-11`, `P2-AC-14` | **ADR-006**, **ADR-008**, **ADR-019** *(optional)* |
| **2.8** | User-Uploaded FX CSV Support (`rate = quote / base`) | 2.5, 2.6, 2.7 | `P2-AC-12` | **ADR-004** (inherited), **ADR-008** |
| **2.9** | End-to-End Integration & Independent Phase 2 Acceptance Audit | 2.1–2.8 | `P2-AC-13`, `P2-AC-14` | All above |

*Each step maintains the scope, exclusions, tests, security notes, evidence, and rollback boundaries defined in the Step 2.0 specification documents; Phase 1 `validate_ohlcv` remains strictly unchanged throughout.*

---

## Formal Phase 2 Exit Gate

1. Steps 2.1–2.9 implemented and independently reviewed.
2. Owner approvals recorded for ADR-006, ADR-008, ADR-010, ADR-016, ADR-018 *(status as of `2026-12-22`: all five Phase 2 gating ADRs are **Accepted**)*.
3. Both CSV (including daily date-only via `daily.py`) and synthetic generators work end-to-end with immutable `Dataset` versions, verbatim `source_timestamp`, and `is_synthetic` identity.
4. PostgreSQL migrations, `CHECK`/`UNIQUE` constraints (`P2-AC-01b`), and lazy session lifecycle (`SEC-F03`) verified.
5. `analytical_eligible` gate prevents quarantined/rejected/unconfirmed/unlicensed datasets from entering analytics.
6. FX CSV lookup enforces `rate = quote / base`, query-time `max_staleness_hours`, backward-only `as_of`, and no silent inversion.
7. Local-only exposure boundary enforced (`P2-AC-14`).
8. All 140 Phase 1 tests + Phase 2 tests + `lint-imports` + frontend build + GitHub Actions CI pass.
