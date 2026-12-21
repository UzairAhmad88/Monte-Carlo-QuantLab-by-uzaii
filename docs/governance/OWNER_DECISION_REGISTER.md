# Owner Decision Register

Consolidates every decision awaiting the project owner across all of Phase 0 (Steps 0.1–0.6), in one place,
so none is lost across six separate step reports. Organized by urgency, not by step number.

## 1. Decisions that gate Phase 1 from starting

| # | Decision | Source | Status |
|---|---|---|---|
| 1 | Approve ADR-006 (v1 instrument universe), with the XAUUSD-wording clarification recommended in Step 0.3/0.4 | Steps 0.2–0.4 | Open |
| 2 | Approve ADR-007 through ADR-021 (new architectural decisions) | Steps 0.2, 0.4 | Open |
| 3 | Authorize `git init` and choose a remote (or confirm local-only for now) | Step 0.2 | Open |
| 4 | Approve this Phase 0 governance package (risk register, acceptance criteria, phase gates) as the baseline for Phase 1 | Step 0.6 | Open |

## 2. Decisions with a mathematical/requirements dimension (GAP-001, GAP-002, GAP-004 — mandatory special
review items for this step)

| # | Decision | Recommended direction | Source |
|---|---|---|---|
| 5 | **GAP-001**: Resolve the MVP FX-conversion gap | Adopt user-uploaded FX-rate CSV as the MVP path (specified in `CRITICAL_RISK_MITIGATION_PLAN.md §3.1`); explicitly **not** a commercial FX provider for MVP | Steps 0.5, 0.6 |
| 6 | **GAP-001 (continued)**: Decide whether MVP's Workflow D keeps its multi-currency (PSX+XAUUSD+crypto) example, restated to use uploaded-FX, or is narrowed to single-currency for MVP with multi-currency moved to V1 | Either is defensible; owner's call | Steps 0.5, 0.6 |
| 7 | **GAP-002**: Correct `FR-DV-02`'s acceptance criterion from "3·SE" to "k·SE (k=4, per `docs/TESTING_STRATEGY.md §3.2`)" | Recommended as stated; this is a documentation fix with zero engineering cost | Steps 0.5, 0.6 |
| 8 | **GAP-004**: Approve the proposed Greek formulas, sign/unit conventions, and the plan to add Gamma/Theta/Rho reference values to `MODEL_VALIDATION.md §3` | Recommended as specified in `CRITICAL_RISK_MITIGATION_PLAN.md §3.3`; **not yet populated with actual computed values** — approval unblocks that work, it does not complete it | Steps 0.5, 0.6 |

## 3. Other documentation-only fixes with zero engineering dependency (safe to batch-approve)

| # | Decision | Gap ref |
|---|---|---|
| 9 | Correct `FR-RK-01`'s citation from `MATHEMATICAL_SPECIFICATION §5` to `§6` | GAP-003 |
| 10 | Add Law of Large Numbers sentence to `MATHEMATICAL_SPECIFICATION.md §4` | GAP-006 |
| 11 | Relabel `FR-PL-02`'s "1 s" threshold as proposed/benchmarking-pending, or tie it to ADR-017 | GAP-012 |
| 12 | Add tier labels to each workflow in `USER_WORKFLOWS.md`; add workflow links to visualization/auditability FRs | GAP-013 |
| 13 | Add a cross-cutting note for Accounts/Auditability in `PRODUCT_REQUIREMENTS_DOCUMENT.md §15` | GAP-014 |
| 14 | Add a note to Workflow A that PSX/XAUUSD are registry-visible but not data-usable in MVP | GAP-022 |

## 4. Decisions requiring vendor/external action (not purely internal)

| # | Decision | Notes |
|---|---|---|
| 15 | Send the exact confirmation requests already drafted to Binance, PSX, CapitalStake, Twelve Data, IBA, SBP, OANDA | `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §4`; owner must decide which to send now vs. defer |
| 16 | Decide the commercial model (Individual/Professional subscription + usage-based limits, as recommended) or an alternative | `docs/product/COMMERCIAL_STRATEGY.md §3` |
| 17 | Route the five open legal questions to counsel (cross-border PSX licensing, advice-perception risk, billing/tax, upload-attestation liability, BYO-key liability) | `docs/product/COMMERCIAL_STRATEGY.md §5` |
| 18 | Decide the data-retention period | `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md PRD-NFR-014`; RISK-SEC-09 |

## 5. Decisions that can wait until their named phase

| # | Decision | Phase |
|---|---|---|
| 19 | Approve PROP-MATH-01 (Student-t VaR/ES formula) | 7 |
| 20 | Approve PROP-MATH-04 (broaden data-leakage wording) | 8 |
| 21 | Define the systematic-strategy representation shape (GAP-016) | 8 |
| 22 | Decide the Workspace/Team persistence design (GAP-009) | 13 (design can start earlier) |
| 23 | Approve a scheduler component for recurring reports (GAP-017) | 12+ (V2) |
| 24 | Set a maintenance-notice period (GAP-019) | 15 |
| 25 | Approve the Phase 5/6 "partial exit" allowance (ship without complete Greeks/FX if GAP-004/001 are not yet closed by those phases) | 5/6 |

## 6. Decisions already made and not reopened here

For completeness, decisions already given in this conversation are **not** re-listed as open: the 0–15 phase
roadmap (confirmed in Step 0.2), BTCUSDT/ETHUSDT quote-currency convention (confirmed in Step 0.2). These are
recorded in `docs/PROJECT_TRACKER.md §2a` and are not part of this register.

## 7. Summary count

25 open decisions: 4 phase-1-gating, 4 GAP-001/002/004-related, 6 documentation-only, 4 external/vendor-or-
legal, 7 phase-deferred (including GAP-025's dual-phase item). None of the 25 has been decided by this
document — it is an index of what awaits the owner, not a substitute for the owner's decision.
