# Product Roadmap

Maps **product capability** delivery onto the existing 16 engineering phases (0–15) in
`docs/MASTER_ROADMAP.md`, which remains the authoritative source for each phase's engineering deliverables and
gate criteria. This document adds the product lens: what a user can actually *do* after each phase, and which
dependency (engineering, data, mathematical, or commercial) is the limiting factor at each step.

## 1. Phase-by-phase product view

| Phase | Engineering deliverable (per MASTER_ROADMAP) | Product capability unlocked | Limiting dependency |
|---|---|---|---|
| 0 | Discovery, feasibility, this product-discovery step | None yet — planning only | None (in progress) |
| 1 | Foundation: Git, pinned deps, fixed tests/build, config hardening | None user-visible; removes the audit's CRITICAL blockers | **Engineering** |
| 2 | Market data infrastructure | A user can upload a CSV or use synthetic data with a real quality report (PRD-FR-013/014/023-027) | **Engineering**, partly **Data** (one real adapter — Binance — unblocks without licensing) |
| 3 | Mathematics foundation | Return/volatility/correlation analytics on validated data (PRD-FR-029-032) | **Mathematical** + Phase 2's data |
| 4 | Monte Carlo engine | Full path simulation, correlated multi-asset, SE/CI, variance reduction, reproducible runs (PRD-FR-035-044) | **Mathematical/Engineering** |
| 5 | Derivatives & option pricing | Black–Scholes benchmark + MC European pricing + Greeks (PRD-FR-045-050) — **this is the first workflow that can prove the product's core trust claim end to end** | **Mathematical/Engineering** |
| 6 | Portfolio analytics | Multi-asset, multi-currency portfolio construction (PRD-FR-055-060) | **Engineering** + an FX source (**Data**, open item) |
| 7 | Risk management | VaR/ES across methodologies, drawdown (PRD-FR-063-068) | **Mathematical/Engineering** |
| 8 | Research & backtesting | Deferred past MVP (V2); no MVP capability gated here | **Engineering** (V2-only) |
| 9 | Backend APIs & services | Hardened, versioned API surface for everything above | **Engineering** |
| 10 | Frontend & dashboard | All MVP workflows (A–E) become usable through an actual UI, not just an API | **Engineering** |
| 11 | Visualization & reporting | Path-fan/convergence/risk charts, CSV/JSON export with licence filtering (PRD-FR-079-087) | **Engineering** |
| 12 | Performance & scalability | Confidence the MVP holds up under real concurrent use; informs whether usage-based limits (commercial strategy §3) are set correctly | **Engineering**, informs **Commercial** |
| 13 | Security & commercial readiness | Accounts, RBAC, audit logging — the product becomes safe to open to real external users (PRD-FR-001-002, 091-096) | **Engineering** + **Commercial** (billing/account requirements) |
| 14 | QA & model validation | Every MVP model reaches `validated` status (`docs/MODEL_VALIDATION.md`) — the trust claim is no longer just architectural, it is evidenced | **Mathematical/QA** |
| 15 | Production deployment & launch | R1 private beta can actually go live | **Commercial** (licences, ToS, billing) is now the binding constraint, not engineering |

## 2. Critical-path features

The product cannot reach a commercially meaningful MVP without, in order:
1. **Phase 1 closing the audit's CRITICAL findings** (no version control, unpinned deps, NaN defect, broken
   frontend build) — everything downstream inherits these risks otherwise.
2. **Phase 4's path-based simulation with SE/CI** — without it, Workflows B and D/E cannot exist in their
   specified form (the current scaffold only has terminal-value GBM, per the Step 0.1 audit).
3. **Phase 5's Black–Scholes benchmark** — the product's single clearest, cheapest-to-build trust proof; no
   other MVP feature demonstrates "the maths is right" as directly.
4. **Phase 13's accounts/isolation** — the product cannot be shown to any external user, even a paying
   Individual-tier subscriber, before this exists (PRD-NFR-010).
5. **Data licensing (ADR-008), running in parallel, not sequentially, with Phases 1–12** — this is the one
   critical-path item that is **not** primarily an engineering phase. It can and should proceed concurrently,
   but R1 (private beta with real PSX/XAUUSD data) cannot launch until it closes. The MVP's design
   deliberately avoids blocking on it (Binance + CSV + synthetic data suffice for Phases 1–12).

## 3. Critical-path risks (cross-referenced to `docs/RISK_REGISTER.md`)

| Risk | Why it is critical-path | Register ref |
|---|---|---|
| PSX licensing cost/terms unresolved | Blocks R1 launch of the Pakistan-market segment specifically, even if all engineering is done | R-01 |
| Vendor terms forbid commercial display (XAUUSD/crypto) | Blocks R1 launch generally, not just one instrument | R-02 |
| Non-reproducible builds | Already causing real failures (Step 0.1 audit); compounds every later phase if not fixed in Phase 1 | R-09 |
| Weak statistical tests hide bugs | If not fixed before Phase 5/7, a wrong pricing or risk number could ship as "validated" | R-04, R-05 |
| Single-developer/learning-curve bottleneck | Affects the pace of every phase, not one in particular | R-16 |
| Scope creep | Most likely to manifest as MVP growing beyond `docs/product/MVP_SCOPE.md §1`'s stated design | R-17 |

## 4. Dependency-type separation (explicit, per Task 9)

- **Engineering dependencies**: version control, dependency pinning, the job runner, the frontend build,
  persistence layer — all phase-gated per `docs/MASTER_ROADMAP.md`, independent of market conditions.
- **Data dependencies**: at least one real adapter (Binance, Phase 2) for MVP; licensed PSX/XAUUSD adapters
  for V1; an FX source for PKR/USD portfolios (currently unresearched, flagged in
  `docs/PHASE_0_FEASIBILITY.md §5.1`).
- **Mathematical dependencies**: the sequence Phase 3 (stats) → 4 (simulation) → 5 (pricing) → 7 (risk) is
  strictly ordered, because each later phase's correctness tests depend on the previous phase's validated
  primitives (e.g., option pricing's MC estimator depends on the simulation engine's SE/CI being trustworthy).
- **Commercial dependencies**: the two-tier subscription model and usage-based limits
  (`docs/product/COMMERCIAL_STRATEGY.md §3`) can be designed in parallel with engineering, but billing/account
  infrastructure is only needed starting Phase 13; data licensing is needed only for R1, not R0.

## 5. What does not change

This roadmap does not alter the phase sequence, gate criteria, or any accepted/proposed ADR in
`docs/MASTER_ROADMAP.md` and `docs/DECISIONS.md`. It is a product-capability lens layered on top of an
unchanged engineering plan.
