# Phase 1 Entry Criteria

A crisp, standalone checklist derived from everything in `docs/feasibility/*`. **This is the one document in
this step meant to be read alone**, by the owner, to decide whether Phase 1 may begin. Every item below is
restated from the fuller review documents, cited, not invented fresh here.

## Entry criteria (all must be true)

| # | Criterion | Satisfied? | Source |
|---|---|---|---|
| 1 | Phase 0's product, market-data, architecture, requirements, and governance documentation exists, is internally consistent, and contains no undisclosed gap | **Yes** — verified across Steps 0.1–0.7; every gap found is disclosed with an ID, not hidden | This document set |
| 2 | The MVP can be demonstrated end-to-end without unlicensed external data | **Yes, conditionally on decision #5 below** | `FINAL_PRODUCT_FEASIBILITY_REVIEW.md §6` |
| 3 | No Critical-band risk sits on Phase 1's own critical path | **Confirmed** — both Critical-band risks (`RISK-MATH-10`, `RISK-SEC-05`) are scoped to Phases 7 and 13 | `FINAL_TECHNICAL_FEASIBILITY_REVIEW.md Part C.2` |
| 4 | Active, confirmed engineering defects (unpinned deps, broken build, insecure config, boundary drift) have a specified fix, to be executed **as** Phase 1's own work | **Yes** — specified in `docs/architecture/ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md §1` and `docs/governance/PHASE_ACCEPTANCE_GATES.md` Phase 1 gate | Both documents |
| 5 | The owner has approved ADR-006 (with its XAUUSD clarification), ADR-007, and ADR-014–021 | **Not yet — OD-01, OD-02** | `CONSOLIDATED_OWNER_DECISION_REGISTER.md` |
| 6 | The owner has authorized `git init` (and a remote choice, or confirmed local-only) | **Not yet — OD-03** | Same |
| 7 | The owner has approved this consolidated Phase 0 governance package as the Phase 1 baseline | **Not yet — OD-04** | Same |

## What is explicitly **not** required to enter Phase 1

- GAP-001's resolution (needed before Phase 6, not Phase 1)
- GAP-002's documentation fix (needed before Phase 5's tests are written; trivial to do now, but not a gate)
- GAP-004's Greeks formulas (needed before Phase 5)
- Any market-data vendor confirmation (needed before Phase 15's launch, not Phase 1)
- Any legal review (same)
- A validated commercial model (same)
- Any security control beyond the baseline already required by Phase 1's own gate (dependency scanning) —
  authentication, RBAC, and isolation are Phase 13 work

**This list exists specifically to prevent the common failure mode this step's instructions warn against:
treating every open item in Phase 0's documentation as a Phase 1 blocker.** Only items #5, #6, #7 above are
genuine Phase 1 gates; everything else is correctly scoped to a later phase.

## Recommended owner action

Review and respond to `CONSOLIDATED_OWNER_DECISION_REGISTER.md`'s five "MUST DECIDE BEFORE PHASE 1" items
(OD-01, OD-02, OD-03, OD-04, OD-25). Once those five are resolved, entry criteria #5–#7 above are satisfied,
and — combined with #1–#4, already satisfied — **all seven entry criteria are met and Phase 1 may begin.**
