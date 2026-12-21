# Requirements Implementation Mapping

Maps every requirement category to the phase that implements it (per `docs/MASTER_ROADMAP.md` and
`docs/architecture/ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md`), with this validation's gap findings attached at
the point they must close. This is the single place to check "what must be true before Phase N can start,"
combining the product, data, and architecture validation layers.

## Phase-by-phase requirement + gap gate

| Phase | Requirements delivered | Gaps that must close first | Gaps that may close later |
|---|---|---|---|
| 1 | None (foundation) | GAP-003, GAP-012, GAP-013, GAP-014, GAP-006, GAP-022 (all pure documentation fixes, zero engineering dependency — cheapest to close immediately) | — |
| 2 | `PRD-FR-007…028` (instruments, market data, validation) | GAP-011, GAP-020 (acceptance-criteria clarity, affects Phase 2 test-writing directly) | GAP-009 (design-only note can wait) |
| 3 | `PRD-FR-029…034` | — | — |
| 4 | `PRD-FR-035…044` | GAP-008 (resolve the 035/036 overlap before writing Phase 4's benchmark tests, or test ownership is ambiguous) | — |
| 5 | `PRD-FR-045…054` | GAP-002 (tolerance contradiction — **must** close before Phase 5 benchmark tests are written), GAP-004 (Greeks completeness — **must** close before `PRD-FR-048` can be marked `benchmarked`) | GAP-016 (V2 strategy shape, far out) |
| 6 | `PRD-FR-055…062` | GAP-001 (**must** close — this phase cannot deliver `PRD-FR-057` as currently written without it), GAP-010 (tolerance wording) | GAP-009 (Workspace entity is V1, not Phase 6) |
| 7 | `PRD-FR-063…072` | GAP-023 (worked VaR/ES example needed for benchmark tests) | GAP-005 (Student-t, only needed for `PRD-FR-069`) |
| 8 | `PRD-FR-073…078` | — | GAP-007 (data-leakage wording), GAP-016 (strategy shape) |
| 9 | `PRD-FR-091…096` (auditability), `FR-PL-*` | GAP-012 (if not already closed in Phase 1) | — |
| 10/11 | `PRD-FR-079…090` | GAP-013 (workflow-link labels, ideally closed earlier) | GAP-017 (scheduler, V2) |
| 12 | Benchmarking (no new requirements) | — | — |
| 13 | `PRD-FR-004…006`, security NFRs | — | GAP-009 (Workspace entity, build) |
| 14 | QA/model validation sign-off | GAP-004, GAP-023 (both must be closed for `MODEL_VALIDATION.md` sign-offs to be genuine, not merely scheduled) | — |
| 15 | Launch | GAP-018 (report-sufficiency checklist), GAP-019 (maintenance-notice period) | — |

## What blocks what (dependency view, cross-referenced to `docs/architecture/ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md`)

- **GAP-001 blocks Phase 6's `PRD-FR-057`** specifically, not all of Phase 6 — Portfolio analytics for
  single-currency or CSV-substituted instruments can proceed in Phase 6 regardless of GAP-001's resolution.
- **GAP-002 blocks writing (not designing) Phase 5's MC-vs-BSM benchmark tests** — the formula and engine work
  can proceed; only the specific numeric assertion in the test needs the contradiction resolved first.
- **GAP-004 blocks Phase 14's sign-off of `PRD-FR-048`** as `benchmarked`, not its initial implementation —
  Delta/Vega can be implemented and tested now; Gamma/Theta/Rho's *tests* need the missing formulas first.
- **No gap blocks Phase 1, 2 (beyond two clarity items), 3, 8, 9, 10/11, or 12's core engineering work.**

## Dependencies requiring external commercial approval, legal review, or performance benchmarking (cross-
reference only — not re-derived here)

Unchanged from `docs/product/PRODUCT_ROADMAP.md §2`, `docs/market-data/MVP_DATA_SOURCE_DECISION.md §9`, and
`docs/architecture/ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md §§5–7`: PSX/XAUUSD/Binance/FX commercial
confirmations; the five legal questions in `docs/product/COMMERCIAL_STRATEGY.md §5`; and every NFR marked
"(proposed — requires benchmarking)" in `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md`. This validation found
no new item in any of these three categories — only documentation and specification gaps internal to the
requirements themselves.
