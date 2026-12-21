# Phase 0 — Step 0.6: Risk Register Consolidation and Formal Acceptance Criteria

| Field | Value |
|---|---|
| Scope | Documentation, analysis, and governance only. No application code, dependencies, database, environment, or Git state changed. |
| Date | 2026-12-21 |
| Documents inspected | All documents named in this step's instructions (audits, all of `docs/product/`, `docs/market-data/`, `docs/architecture/`, `docs/requirements/`, plus `docs/RISK_REGISTER.md`, `docs/TESTING_STRATEGY.md`, `docs/PROJECT_TRACKER.md`, every ADR, `docs/DATA_DICTIONARY.md`) — **all located, none missing** |

## 1. Executive summary

This step consolidated every risk surfaced across Steps 0.1–0.5 into a single 54-risk master register under a
documented scoring methodology, built a formal acceptance-criteria framework across 28 domains plus deep
mathematical and data-quality gates, defined a formal gate for each of the 16 project phases, built a
risk-to-requirement-to-architecture-to-acceptance traceability matrix, and consolidated every open owner
decision from Steps 0.1–0.6 into one register. **A genuine internal-consistency error was caught and
corrected during this step**: an early draft of the risk register computed several residual scores as lower
than their inherent scores on the strength of controls that are only *planned*, not yet implemented — directly
violating this step's own instruction ("do not invent completed controls... distinguish planned controls from
controls already implemented"). The corrected register shows the honest, if less comfortable, result: **53 of
54 risks have residual risk equal to inherent risk**, because almost nothing in this project is built yet.
Only two risks are inherently in the Critical band (17–25): `RISK-MATH-10` (the active VaR/ES convention
defect) and `RISK-SEC-05` (no authentication exists). GAP-001, GAP-002, and GAP-004 were each given a
concrete, specified treatment, none of them marked resolved.

## 2. Documents inspected

Confirmed present and read/cross-checked: 4 prior audits, 8 product documents, 7 market-data documents, 12
architecture documents, 10 requirements documents, `docs/RISK_REGISTER.md`, `docs/TESTING_STRATEGY.md`,
`docs/PROJECT_TRACKER.md`, `docs/DECISIONS.md` (all 21 ADRs), `docs/requirements/ACCEPTANCE_CRITERIA_CATALOG.md`
(the existing acceptance-criteria work from Step 0.5), and `docs/DATA_DICTIONARY.md`. **Zero missing
documents.**

## 3. Risk register findings

54 risks consolidated across 5 categories (13 mathematical, 12 market-data, 10 architecture, 10 security, 9
commercial), each matching the specific sub-risk types this step's instructions named. Every prior-register
risk (`docs/RISK_REGISTER.md` R-01…R-22) is cross-referenced, not duplicated or deleted. Full detail in
`docs/governance/MASTER_RISK_REGISTER.md`.

## 4. Risk scoring methodology

Documented in `docs/governance/RISK_SCORING_METHODOLOGY.md`: 1–5×1–5, bands 1–4/5–9/10–16/17–25 exactly as
specified, with an explicit, stated limitation that likelihood/impact are expert judgment, not measured
frequency, given this project has no operating history yet.

## 5. Critical risks

Exactly **two** risks are inherently Critical-band: `RISK-MATH-10` (VaR/ES — the current prototype already
uses a convention the project's own specification says must be replaced) and `RISK-SEC-05` (no authentication
exists at all). Both remain Critical residually, since neither has an implemented mitigation yet. Full
mitigation plans for both are in `docs/governance/CRITICAL_RISK_MITIGATION_PLAN.md §1`.

## 6. High risks

Eleven risks tie at an inherent score of 15, with three more at 16 — a disclosed tie, not an arbitrarily
broken one (`CRITICAL_RISK_MITIGATION_PLAN.md §1`). Three of these (`RISK-ARCH-03`, `RISK-ARCH-04`,
`RISK-SEC-04`) describe **defects already active today**, not merely future-possible risks, and are flagged as
such.

## 7. Mathematical validation risks

All 13 `RISK-MATH-xx` risks are carried through to concrete acceptance criteria in
`docs/governance/MATHEMATICAL_VALIDATION_GATES.md`, using all seven verification approaches this step's
instructions named (known analytical values, limiting cases, mathematical invariants, statistical hypothesis
checks, convergence studies, independent implementation comparisons, numerical stability tests) — confirmed by
the coverage table at the end of that document, not merely asserted.

## 8. Data and licensing risks

All 12 `RISK-DATA-xx` risks and the commercial/licensing risks (`RISK-COM-01/02/03`) are traced to the
Step 0.3 licensing matrix and the Step 0.3/0.4 research, with the data-quality-specific risks additionally
given 14 numbered acceptance gates in `docs/governance/DATA_QUALITY_ACCEPTANCE_GATES.md`, explicitly including
the mandated regression criterion for the confirmed all-NaN defect (`AC-DQ-02`).

## 9. Security risks

All 10 `RISK-SEC-xx` risks are recorded; the one genuinely partial existing control found in the entire
register (`.env` hygiene, `RISK-SEC-04`) is named precisely, including the specific pathway it does **not**
cover (the insecure default secret's unconditional use), rather than letting one real control overstate the
risk's overall mitigation.

## 10. Commercial risks

All 9 `RISK-COM-xx` risks are recorded, each correctly attributed to the project owner (not engineering) as
the responsible role, consistent with `docs/product/COMMERCIAL_STRATEGY.md`'s own framing.

## 11. GAP-001/002/004 treatment

Full detail in `docs/governance/CRITICAL_RISK_MITIGATION_PLAN.md §3`. **GAP-001**: a complete, specified
user-uploaded-FX-CSV requirement set (base/quote currency, rate convention, timestamp alignment, staleness,
missing-rate blocking, provenance, validation, explicit labelling) is proposed; no commercial FX provider is
introduced; the gap is explicitly **not** marked resolved — it awaits the owner's choice between narrowing
Workflow D or adopting this path. **GAP-002**: k=4 is recommended as the default, with the exact documentation
fix specified (`FR-DV-02`'s AC) and the three legitimate circumstances under which a different `k` is
justified, each tied to an existing policy (`TESTING_STRATEGY.md §3.3/§3.4`), not invented fresh. **GAP-004**:
closed-form formulas and sign/unit conventions for all five Greeks are specified, with the exact three-case
reference-value extension needed to `MODEL_VALIDATION.md §3`, plus a required finite-difference numerical
cross-check — **explicitly not marked resolved**, since no actual value has been computed or approved yet.

## 12. Acceptance criteria coverage

28 of 28 domains covered in `docs/governance/ACCEPTANCE_CRITERIA_MASTER.md`, with full 11-field criteria;
domains 9–19 (mathematical) and 4–7 (data quality) point to their dedicated deep-coverage documents rather
than duplicating content. Two criteria (`AC-GREEKS-01`, `AC-FX-01`) are explicitly marked **PENDING**, not
given a fabricated pass/fail result, because their underlying gaps (GAP-004, GAP-001) are not yet closed —
directly satisfying this step's instruction not to invent a benchmark where none exists.

## 13. Phase acceptance gates

All 16 phases gated in `docs/governance/PHASE_ACCEPTANCE_GATES.md`, each with all 9 required fields. No
later-phase requirement was found pulled into an earlier phase without a genuine dependency — checked
explicitly against `docs/architecture/ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md`. Two deliberate **partial-exit
allowances** are named (Phase 5's Greeks, Phase 6's FX), so an unresolved owner decision on a narrow point does
not silently block an entire phase's otherwise-ready scope.

## 14. Traceability findings

Full matrix in `docs/governance/RISK_TRACEABILITY_MATRIX.md`. **This report does not claim full
traceability**: 91% of risks have a traced requirement, 93% have a traced architecture component, but only
about 72% (39 of 54) have a dedicated, numbered acceptance criterion today — the remaining ~15 are mitigated
in principle (a strategy exists) but not yet pinned to a specific, testable criterion, disclosed explicitly as
a follow-up item rather than papered over with an inferred or invented criterion.

## 15. Documents created

9 files under `docs/governance/` (`RISK_SCORING_METHODOLOGY.md`, `MASTER_RISK_REGISTER.md`,
`CRITICAL_RISK_MITIGATION_PLAN.md`, `ACCEPTANCE_CRITERIA_MASTER.md`, `MATHEMATICAL_VALIDATION_GATES.md`,
`DATA_QUALITY_ACCEPTANCE_GATES.md`, `PHASE_ACCEPTANCE_GATES.md`, `RISK_TRACEABILITY_MATRIX.md`,
`OWNER_DECISION_REGISTER.md`) plus this audit. **No approved product or architecture document was modified** —
`docs/RISK_REGISTER.md`, every `docs/product/*`, `docs/market-data/*`, `docs/architecture/*`, and
`docs/requirements/*` document is preserved exactly as written in its originating step.

## 16. Quality-control results

| Check | Result |
|---|---|
| All 9 requested files + audit exist | Confirmed (§19 below) |
| Risk IDs checked for duplicates | None found within the 54; none collide with existing `R-xx`/`GAP-xxx` IDs (direct string comparison) |
| Requirement references checked | Every `PRD-FR-xxx`/`FR-xxx` cited in the risk register and traceability matrix was checked against its source document |
| Acceptance criterion IDs checked | All `AC-<AREA>-NN` IDs are unique within and across the three acceptance documents; none collides with any other identifier scheme in the project |
| Phase references checked | Every phase number cited (0–15) matches `docs/MASTER_ROADMAP.md`'s phase list exactly |
| Scoring calculations verified | Every `Inh`/`Res` value recomputed as `L×I` and confirmed correct after the correction described in §1 |
| Unresolved risks not marked resolved | Confirmed — 53 of 54 risks are `Open`; the one exception (`RISK-SEC-04`) is `Open` with an explicitly partial, not full, mitigation note |
| Planned controls not presented as implemented | **This was the specific error caught and corrected during this step** (§1) — confirmed fixed in the final register |
| Consistency with the existing testing strategy | Confirmed — GAP-002's recommendation (k=4) is the existing `docs/TESTING_STRATEGY.md §3.2` policy, not a new number |
| GAP-001/002/004 represented accurately | Confirmed — none is marked resolved; each has a specific, bounded, approvable next step stated |
| Cross-references checked | Every `docs/...` path cited across the 9 new documents was checked against the confirmed-present file list (§2) |
| No application code changed | Confirmed by file-hash comparison (§19) |
| No dependency installed | Confirmed — no package-manager command was run |
| No environment file changed | Confirmed — `.env` still does not exist |
| No database change | Confirmed — no migration or model file exists |
| No Git initialization, commit, or push | Confirmed — `git status` still reports "not a git repository" |

## 17. Unresolved owner decisions

All 25 are consolidated in `docs/governance/OWNER_DECISION_REGISTER.md`, organized by urgency rather than by
originating step. The four most time-sensitive are: approving ADR-006/007–021 and authorizing `git init`
(gates Phase 1); and the GAP-001/GAP-004 directional choices (gate Phases 5/6's full exit, though not their
partial exit).

## 18. Recommended next step

Owner review of the consolidated risk register and acceptance-criteria framework, with priority attention to
the two Critical-band risks (`RISK-MATH-10`, `RISK-SEC-05`) and the `OWNER_DECISION_REGISTER.md`'s
Phase-1-gating section. Subject to that review, Phase 0 Step 0.7 (per the existing phase plan) is the logical
next step — **not started**, per this step's instructions.

## 19. File-level verification

A fresh SHA-256 hash of the same 61-file set (`apps/`, `packages/`, `tests/`, `pyproject.toml`,
`docker-compose.yml`, `.env.example`, `.gitignore`) verified in every prior step was taken at the start and
end of this step: **identical, no change.** `git status` still reports no repository. No `.env` exists.

**STOP. Awaiting project-owner review before Phase 0 Step 0.7.**
