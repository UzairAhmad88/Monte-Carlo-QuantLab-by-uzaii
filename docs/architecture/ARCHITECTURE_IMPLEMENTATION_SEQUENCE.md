# Architecture Implementation Sequence

Dependency-aware build order for Phases 1–15, extending `docs/MASTER_ROADMAP.md` (phase deliverables) and
`docs/product/PRODUCT_ROADMAP.md` (product-capability lens) with the **architecture-specific** build-order
detail: what structural decision must exist before what code can safely be written. No implementation is
started by this document.

## 1. What must be established first (Phase 1, architecture-blocking)

| Item | Blocks |
|---|---|
| ADR-007 namespace migration (`src/quantlab`) | Everything else — later code is written once, into the right layout, not migrated twice |
| ADR-014 dependency-direction CI check | Should exist **before** Phase 3's first real engine code, so the boundary is enforced from the first real module, not retrofitted |
| ADR-015 quant engine purity contract (documented) | Phase 3 engine work — a contributor needs the contract before writing to it |
| ADR-019 API error/versioning contract | Phase 2's first real endpoint beyond `/health` |
| Dependency locking (ADR-013) + fixed test/build (Step 0.1 findings F-02/F-03/F-04) | Everything — an unreproducible build undermines confidence in every later phase's test results |
| Git initialization (owner-authorized) | Everything — no later phase's work is safely reviewable/revertible without it |

## 2. What can be developed independently (parallelizable)

- **Phase 3 (mathematics foundation)** and **Phase 2 (market data)** can proceed in parallel once Phase 1
  closes, confirmed again by this review: Phase 3's statistical functions need only synthetic/fixture data
  (`docs/MASTER_ROADMAP.md`'s own ordering note), not a live adapter.
- **ADR-016's market-data pipeline stages** (adapter / normalization / validation) can be built and unit-tested
  independently of each other, since each has a narrow, typed contract to the next (`MARKET_DATA_ARCHITECTURE.md
  §2`) — a developer could write the Binance adapter and the validation service in either order, or in
  parallel, as long as the canonical schema (`CANONICAL_DATA_MODEL.md §1`) is fixed first.
- **Frontend feature folders** (`FRONTEND_ARCHITECTURE.md §1`) can be scaffolded in parallel with backend
  domain work, once the OpenAPI contract for that feature's endpoints exists — the typed client (§3 there)
  is what lets frontend and backend work proceed without waiting on each other end-to-end.

## 3. What blocks other work (critical path, architecture view)

1. **ADR-007 + ADR-014** (namespace + enforcement) block clean Phase 2–9 implementation.
2. **Phase 4's path-based simulation engine** (closing the audit's confirmed terminal-value-only gap) blocks
   Phase 5 (option pricing needs real path/estimator machinery) and Phase 6's multi-asset portfolio simulation.
3. **Phase 2's canonical model + validation fix** (the NaN-defect remediation specified test-first in
   `docs/market-data/DATA_QUALITY_SPECIFICATION.md §5`) blocks any downstream analytics from trusting ingested
   data at all — this is the single highest-leverage early fix, since every later phase's data correctness
   depends on it.
4. **ADR-009/ADR-017's JobRunner interface** blocks Phase 9's async API endpoints for simulation/portfolio
   workloads — the API layer needs something to submit a job *to*.
5. **Phase 13's accounts/isolation (ADR-014's authorization placement, `SECURITY_ARCHITECTURE.md §3/§4`)**
   blocks any non-owner external exposure, confirmed consistent with
   `docs/product/PRODUCT_ROADMAP.md §2` item 4.

## 4. What can be deferred

- TimescaleDB evaluation (ADR-010) — deferred to Phase 12, pending workload evidence; confirmed, not changed.
- Celery+Redis job runner (ADR-009/017's v2) — deferred until the in-process runner's limits are actually
  measured.
- Team workspaces, enterprise SSO, API access (`docs/product/COMMERCIAL_STRATEGY.md §2`'s V1/V2/Future tiers)
  — no architectural decision in this review blocks deferring them; their eventual design (not undertaken
  here) would extend, not restructure, the identity/authorization boundary in `SECURITY_ARCHITECTURE.md §3`.
- Backtesting module (Phase 8) — architecturally independent enough (its own domain,
  `docs/ARCHITECTURE.md §3`) to be deferred past the MVP's other phases without blocking them, confirmed
  consistent with `docs/product/MVP_SCOPE.md`'s existing V2 placement.

## 5. What requires external commercial approval (not an engineering blocker, but a launch blocker)

Per `docs/market-data/MVP_DATA_SOURCE_DECISION.md §9` and `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md
§2`: PSX display, XAUUSD vendor display, Binance commercial display, any FX pair — none of these block Phases
1–12's *engineering* work, which is deliberately sequenced to not depend on them (MVP uses CSV + synthetic +
Binance-internal-only). They **do** block R1's external launch (Phase 15), confirmed consistent with
`docs/product/PRODUCT_ROADMAP.md §2`'s existing critical-path analysis — this review does not change that
conclusion, only reconfirms it from the architecture side.

## 6. What requires legal review (not an engineering blocker, but a launch blocker)

Per `docs/product/COMMERCIAL_STRATEGY.md §5`'s five open questions — unchanged by this architecture review;
restated here only to confirm none of Phases 1–14's architecture work depends on their resolution, while
Phase 15 (launch) does.

## 7. What requires performance benchmarking (before a number, not a structure, is committed)

- The sync/async job threshold (ADR-017) — the *mechanism* (threshold + chunking) is decided now; the
  *number* is a Phase 4/12 output.
- `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md PRD-NFR-006/007/008`'s performance targets — already marked
  "proposed — requires benchmarking" and unchanged by this review.
- The TimescaleDB evaluation trigger (ADR-010/§2 above) — a measured query-performance threshold, not a date.

## 8. Consolidated phase-by-phase architecture checklist

| Phase | Architecture item due |
|---|---|
| 1 | ADR-007 migration; ADR-014 CI enforcement; ADR-015 contract documented; ADR-019 conventions fixed; dependency locks; Git init (owner-authorized) |
| 2 | ADR-016 pipeline stages implemented; ADR-018 persistence classification applied to instrument/dataset/bar entities; NaN-defect fix (test-first, per `DATA_QUALITY_SPECIFICATION.md §5`) |
| 3 | ADR-015 contract applied to first real statistics functions |
| 4 | ADR-017 threshold + chunking implemented; path-based engine (closes terminal-value-only gap); ADR-012 manifest in place |
| 5 | Black–Scholes benchmark wired to `docs/MODEL_VALIDATION.md §3`'s recorded reference values |
| 6 | ADR-018 applied to portfolio/position entities |
| 7 | ADR-018 applied to risk-result entities |
| 8 | Backtesting domain, architecturally isolated per §4 above |
| 9 | ADR-019 applied to the full endpoint surface; ADR-009/017 JobRunner wired to real endpoints |
| 10 | ADR-020 frontend split implemented; `FRONTEND_ARCHITECTURE.md §1` feature folders populated |
| 11 | Chart components (§5 there) wired to Phase 4/5/7's real outputs |
| 12 | TimescaleDB/Celery triggers evaluated against real measurements (§7 above) |
| 13 | `SECURITY_ARCHITECTURE.md §2–§6` fully implemented |
| 14 | `TESTING_AND_VALIDATION_ARCHITECTURE.md`'s full layer set exercised; `docs/MODEL_VALIDATION.md` sign-offs completed |
| 15 | Deployment architecture (containers, environments) finalized; commercial/legal gates (§§5–6) closed |

## 9. What this document does not change

No phase is reordered, skipped, or merged relative to `docs/MASTER_ROADMAP.md`; this is the architecture-detail
layer within that unchanged sequence.
