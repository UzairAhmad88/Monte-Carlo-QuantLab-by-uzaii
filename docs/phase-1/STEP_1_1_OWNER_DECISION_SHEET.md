# Phase 1, Step 1.1 — Owner Decision Sheet

One row per ADR. **"Current status" is the exact value recorded in the source document, read directly in this
step** — no status has been changed. "Recommendation" is this review's independent classification, not an
approval.

| ADR | Current status | Recommendation | Main reason | Conditions | Owner action |
|---|---|---|---|---|---|
| ADR-006 — v1 instrument universe | Proposed | APPROVE WITH CONDITIONS | Sound instrument list; XAUUSD-source wording missing from the ADR's own text | Add one sentence: "XAUUSD" means a vendor OTC spot price, never the LBMA benchmark | Approve with the one-sentence addition, or discuss |
| ADR-007 — `quantlab` namespace | **Accepted (2026-12-21)** — owner approved with the Option B structure (`core/db/routes/services` under `api/`); implemented in `docs/phase-1/STEP_1_3_NAMESPACE_MIGRATION.md` | APPROVE | Removes a real name-collision risk; cheap now, costly later | None | **Approved and implemented** |
| ADR-008 — Market-data licensing posture | Proposed | APPROVE | Internally consistent; independently reconfirmed by primary research; no new condition found | None | Approve |
| ADR-014 — Mechanical boundary enforcement | Proposed | APPROVE | Makes an already-documented rule actually checkable; closes an observed symptom | None | Approve |
| ADR-015 — Quant engine purity contract | Proposed | APPROVE | Required for ADR-012's reproducibility guarantee; formalizes the existing prototype's own pattern | None | Approve |
| ADR-016 — Market-data pipeline stage separation | Proposed | APPROVE | Promotes an already-sound Step 0.3 design to a traceable decision | None | Approve |
| ADR-017 — Job execution model v1 | Proposed | APPROVE WITH CONDITIONS | Sound mechanism; the specific threshold number is a placeholder | Threshold stays a config value, explicitly labelled provisional until Phase 12 benchmarking | Approve with the condition |
| ADR-018 — Persistence classification | Proposed | APPROVE | Prevents an inconsistent storage pattern emerging across phases | None | Approve |
| ADR-019 — API error/versioning contract | Proposed | APPROVE | Promotes already-sound, already-drafted conventions | None | Approve |
| ADR-020 — Frontend data-fetching/state split | Proposed | APPROVE | Clear ownership rule; uses only already-declared dependencies | None | Approve (not Phase-1-blocking either way) |
| ADR-021 — ADR-006/008 relationship clarification | Proposed | APPROVE | Zero-cost documentation clarity; independently reconfirmed no conflict exists | None | Approve |

## Decisions that block Phase 1 implementation

ADR-007 (namespace) and ADR-014 (boundary enforcement) are both scheduled as Phase 1's own first deliverables
— engineering work on them cannot meaningfully start without an owner decision, since the *shape* of the
work (which namespace, which enforcement mechanism) depends on the decision. ADR-015 and ADR-019 are also
Phase 1-scoped but are contracts/conventions rather than structural moves — they can be documented and
applied incrementally even before a formal sign-off, though a sign-off removes any ambiguity.

## Decisions that can remain open until a later phase

ADR-016 (Phase 2), ADR-017 (Phase 4), ADR-018 (Phase 2, extended later), ADR-020 (Phase 10). None of these
blocks any Phase 1 work.

## Decisions that affect only commercial launch

None of the eleven ADRs reviewed here is itself a commercial-launch-only decision — ADR-008 affects when
*licensed* data may be shown, which is a Phase 15 concern for external users, but the ADR's *approval* (the
posture itself) is useful to have settled before Phase 1, since Phase 2's adapters are built against it.

## Decisions requiring external legal, licensing, or vendor confirmation

None of the eleven ADRs themselves requires external confirmation to be *approved* — ADR-008's *consequences*
(signing actual licences) do, but that is downstream of approving the posture, not a precondition for
approving it.

## Explicit note: these ADRs are not presented as a bundle requiring one yes/no

Per this step's instruction not to pressure the owner into approving all ADRs together: each row above is a
separate decision. The owner may approve any subset, defer any subset to a later phase (for the four
correctly non-Phase-1-blocking ones), or request revision of any one without affecting the others' standing.
