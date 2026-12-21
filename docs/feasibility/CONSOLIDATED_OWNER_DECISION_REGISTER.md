# Consolidated Owner Decision Register (Final, Phase 0)

Supersedes nothing — `docs/governance/OWNER_DECISION_REGISTER.md` (Step 0.6) remains valid; this is its final
consolidation with the 4-way classification this step requires. Every decision below is listed with a unique
ID, its source, options, a recommendation, and — critically — **no decision is marked approved or decided by
this document.** All 25 decisions carry forward from Step 0.6; none has been resolved between Steps 0.6 and
0.7 (confirmed by the unbroken file-hash chain).

## Classification key

**MUST DECIDE BEFORE PHASE 1** / **MUST DECIDE BEFORE AFFECTED FEATURE** / **MUST DECIDE BEFORE COMMERCIAL
LAUNCH** / **CAN BE DEFERRED.**

## Register

| ID | Source phase | Description | Options | Recommended option | Consequences | Dependencies | Required by | Status | Classification |
|---|---|---|---|---|---|---|---|---|---|
| OD-01 | 0.2/0.3/0.4 | Approve ADR-006 (v1 universe), with the XAUUSD-wording clarification | Approve as-is / Approve with the clarification / Reject and revise | Approve with the clarification | Unblocks Phase 2's registry build | None | Phase 1 start | Open | **MUST DECIDE BEFORE PHASE 1** |
| OD-02 | 0.2, 0.4 | Approve ADR-007, 014–021 | Approve each / Reject / Request revision | Approve all (Part A.2 of `FINAL_TECHNICAL_FEASIBILITY_REVIEW.md` recommends each) | Unblocks Phase 1's namespace/boundary work | None | Phase 1 start | Open | **MUST DECIDE BEFORE PHASE 1** |
| OD-03 | 0.2 | Authorize `git init` and choose a remote (or local-only) | Init now / Defer | Init now, local-only acceptable | Enables version control for all Phase 1+ work | None | Phase 1 start | Open | **MUST DECIDE BEFORE PHASE 1** |
| OD-04 | 0.6/0.7 | Approve the consolidated Phase 0 governance package as the Phase 1 baseline | Approve / Approve with changes / Hold | Approve (pending OD-01…03) | Establishes the baseline every later phase is measured against | OD-01…03 | Phase 1 start | Open | **MUST DECIDE BEFORE PHASE 1** |
| OD-05 | 0.5/0.6 | **GAP-001**: FX conversion — adopt user-uploaded FX CSV as the MVP path, and decide whether Workflow D's multi-currency example is restated or narrowed | Adopt FX-CSV / Narrow Workflow D to single-currency / Introduce a commercial FX vendor now (not recommended) | Adopt FX-CSV | Determines whether Workflow D/E can demonstrate multi-currency portfolios in the MVP | None | Phase 6 | Open | **MUST DECIDE BEFORE AFFECTED FEATURE** (Phase 6) |
| OD-06 | 0.5/0.6 | **GAP-002**: Correct `FR-DV-02`'s "3·SE" to "k·SE, k=4" | Correct to 4·SE / Keep 3·SE with a new justification / Leave inconsistent | Correct to 4·SE (no justification for 3 was found anywhere) | Determines the exact benchmark-test assertion for Phase 5 | None | Phase 5 (but zero-cost to decide now) | Open | **MUST DECIDE BEFORE AFFECTED FEATURE** (Phase 5), trivially approvable now |
| OD-07 | 0.5/0.6 | **GAP-004**: Approve the proposed Greek formulas/conventions and the plan to compute Gamma/Theta/Rho reference values | Approve / Request revision | Approve | Unblocks Phase 5's full Greeks benchmark work; without it, Phase 5 exits with Delta/Vega/parity only | None | Phase 5 | Open | **MUST DECIDE BEFORE AFFECTED FEATURE** (Phase 5) |
| OD-08 | 0.5 | Correct `FR-RK-01`'s citation from §5 to §6 | Correct / Leave | Correct | Trivial documentation fix | None | Any time | Open | **CAN BE DEFERRED** (zero cost, but harmless to leave briefly) |
| OD-09 | 0.5 | Add LLN sentence to `MATHEMATICAL_SPECIFICATION.md §4` | Add / Leave | Add | Completeness only | None | Any time | Open | **CAN BE DEFERRED** |
| OD-10 | 0.5 | Relabel `FR-PL-02`'s "1 s" threshold as proposed/benchmarking-pending | Relabel / Leave / Tie to ADR-017 | Tie to ADR-017's threshold mechanism | Removes an uncaveated performance number | ADR-017 approval (OD-02) | Phase 9 | Open | **MUST DECIDE BEFORE AFFECTED FEATURE** (Phase 9) |
| OD-11 | 0.5 | Add workflow-tier labels to `USER_WORKFLOWS.md`; link visualization/auditability FRs to workflows | Add / Leave | Add | Improves traceability, no functional change | None | Any time | Open | **CAN BE DEFERRED** |
| OD-12 | 0.5 | Add cross-cutting note for Accounts/Auditability in PRD §15 | Add / Leave | Add | Documentation clarity | None | Any time | Open | **CAN BE DEFERRED** |
| OD-13 | 0.5 | Add a note to Workflow A on PSX/XAUUSD's registry-visible-but-not-usable status in MVP | Add / Leave | Add | Prevents a false expectation | None | Phase 10 (UI) | Open | **CAN BE DEFERRED** |
| OD-14 | 0.3/0.6 | Decide which of the drafted vendor confirmation requests (Binance, PSX, CapitalStake, Twelve Data, IBA, SBP, OANDA) to send now vs. later | Send all now / Send a subset / Defer all | Send the PSX and Twelve Data ones first (critical path to any licensed data at all); defer FX vendors (Future Scope regardless) | Starts the clock on commercial-approval timelines that engineering does not control | None | Phase 15 (final answers needed) | Open | **MUST DECIDE BEFORE COMMERCIAL LAUNCH**, though starting the outreach early is recommended |
| OD-15 | 0.2 | Decide the commercial model (two-tier subscription + usage limits, as recommended, or an alternative) | Approve recommendation / Choose an alternative / Defer | Approve as a working hypothesis, revisit after R1 beta | Shapes Phase 13's account/billing design | OD-01…04 | Before Phase 13 design finalizes | Open | **MUST DECIDE BEFORE COMMERCIAL LAUNCH** |
| OD-16 | 0.2 | Route the five open legal questions to counsel | Route now / Route before launch / Skip (not recommended) | Route before Phase 13 begins, so answers are available before security/account design finalizes | Avoids redesigning account/billing/export logic after the fact | None | Before Phase 13 | Open | **MUST DECIDE BEFORE COMMERCIAL LAUNCH** |
| OD-17 | 0.2/0.6 | Decide the data-retention period | Pick a period now / Defer to counsel input | Defer to counsel input (OD-16), then decide | Determines the retention-enforcement job's parameters | OD-16 | Phase 13 | Open | **MUST DECIDE BEFORE COMMERCIAL LAUNCH** |
| OD-18 | 0.6 | Approve PROP-MATH-01 (Student-t VaR/ES formula) | Approve / Request revision | Approve | Unblocks `PRD-FR-069` in Phase 7 | None | Phase 7 | Open | **MUST DECIDE BEFORE AFFECTED FEATURE** (Phase 7) |
| OD-19 | 0.6 | Approve PROP-MATH-04 (broaden data-leakage wording) | Approve / Leave as-is | Approve | Completeness for Phase 8's backtesting guards | None | Phase 8 | Open | **CAN BE DEFERRED** (Phase 8 itself may be deferred) |
| OD-20 | 0.6 | Define the systematic-strategy representation shape (GAP-016) | Define a fixed signal-type set / Allow arbitrary code (not recommended) / Defer the whole feature | Defer — this is V2, no need to decide now | No impact before Phase 8 | None | Phase 8 | Open | **CAN BE DEFERRED** |
| OD-21 | 0.6 | Decide the Workspace/Team persistence design (GAP-009) | Design now / Design at Phase 13 | Design at Phase 13, when team features are actually built | No impact before then | None | Phase 13 | Open | **CAN BE DEFERRED** |
| OD-22 | 0.6 | Approve a scheduler component for recurring reports (GAP-017) | Approve a design / Defer | Defer — V2 feature | None | 12+ | Open | **CAN BE DEFERRED** |
| OD-23 | 0.6 | Set a maintenance-notice period (GAP-019) | Pick a period (e.g., ≥24h) / Defer | Defer to Phase 15 | Minor | None | Phase 15 | Open | **CAN BE DEFERRED** |
| OD-24 | 0.6 | Approve the Phase 5/6 partial-exit allowance (ship without complete Greeks/FX if GAP-004/001 are not closed by those phases) | Approve the allowance / Require full completion before any exit | Approve the allowance — it is a safety valve, not a quality reduction (both gaps remain tracked either way) | Prevents a single unresolved decision from blocking an otherwise-ready phase | OD-05, OD-07 | Phase 5/6 | Open | **MUST DECIDE BEFORE AFFECTED FEATURE** |
| OD-25 | 0.7 | Final Phase 0 recommendation itself (this step's Option A/B/C/D) | See `docs/audits/PHASE_0_STEP_0_7_FINAL_FEASIBILITY_AUDIT.md §16` | Option B (Approve Phase 1 with conditions) | Determines whether Phase 1 work may begin | OD-01…04 | Now | Open | **MUST DECIDE BEFORE PHASE 1** |

## Summary count

25 decisions, each in exactly one category:

| Classification | Count | IDs |
|---|---|---|
| MUST DECIDE BEFORE PHASE 1 | 5 | OD-01, OD-02, OD-03, OD-04, OD-25 |
| MUST DECIDE BEFORE AFFECTED FEATURE | 6 | OD-05, OD-06, OD-07, OD-10, OD-18, OD-24 |
| MUST DECIDE BEFORE COMMERCIAL LAUNCH | 4 | OD-14, OD-15, OD-16, OD-17 |
| CAN BE DEFERRED | 10 | OD-08, OD-09, OD-11, OD-12, OD-13, OD-19, OD-20, OD-21, OD-22, OD-23 |
| **Total** | **25** | — |

5 + 6 + 4 + 10 = 25. Confirmed: no decision appears in two categories, no decision is missing.
