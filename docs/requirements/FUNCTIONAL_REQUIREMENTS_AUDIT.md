# Functional Requirements Audit

Validates every functional requirement in `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md` (`PRD-FR-001…096`)
and, where relevant, the engineering-level requirements in `docs/REQUIREMENTS.md` (`FR-xxx`). **No requirement
is rewritten here** — findings are recorded as gaps in `docs/requirements/REQUIREMENTS_GAP_REGISTER.md`, with
proposed corrections kept separate from the approved text, per this step's explicit instruction.

## 1. Method

Each of the 96 PRD-FRs was checked against: unique ID (present by construction — `PRD-FR-001…096`, no
collisions found); description; business/user justification; priority; target release (tier); acceptance
criteria; dependencies; and, where applicable, data/API/UI/security/testing implications, which are mostly
implicit in the "Dependencies" and "Acceptance criteria" columns rather than stated as separate columns in the
source document (a structural observation, not itself a defect — see GAP-015 below for the one place this
implicitness caused a real ambiguity).

## 2. Requirements found ambiguous, duplicated, contradictory, infeasible, or under-specified

| Finding | Requirement(s) | Category | Detail | Gap ID |
|---|---|---|---|---|
| F-FR-01 | PRD-FR-057 | **Technically infeasible as currently scoped** | Tagged MVP/Critical, requires "a sourced, recorded FX rate," but `docs/market-data/MVP_DATA_SOURCE_DECISION.md §1` classifies **any FX pair as FUTURE SCOPE** with no confirmed source, even for development. The MVP data strategy (CSV + synthetic + Binance-internal) has no stated FX path. The requirement does not identify user-uploaded CSV as a fallback, though that path *could* technically satisfy it (`PRD-FR-010`) | GAP-001 |
| F-FR-02 | PRD-FR-035, PRD-FR-036 | **Overlapping / potentially duplicated** | PRD-FR-035 ("exact-terminal GBM") and PRD-FR-036 ("full price paths on an arbitrary time grid") both cite the same engineering dependency, `FR-SIM-01`. Once path simulation (PRD-FR-036) exists, a terminal value is simply the path's last grid point — PRD-FR-035 is a special case, not an independent capability, yet both are listed as separate MVP/Critical requirements | GAP-008 |
| F-FR-03 | PRD-FR-069 | **Not supported by the mathematical specification** | Requires Student-t parametric VaR/ES; `docs/MATHEMATICAL_SPECIFICATION.md §6` specifies only the **normal** parametric formula. No Student-t formula exists anywhere in the project's documentation | GAP-005 |
| F-FR-04 | PRD-FR-048 | **Not fully supported by the mathematical specification or its benchmark evidence** | Requires all five core Greeks (Delta, Gamma, Vega, Theta, Rho) "available analytically." `docs/MATHEMATICAL_SPECIFICATION.md §5` gives no closed-form Greek formulas at all (only `d1`, `d2`, call/put value); `docs/MODEL_VALIDATION.md §3`'s reference table has computed values for only **2 of 5** Greeks (Delta, Vega) — Gamma, Theta, Rho have neither a formula nor a reference value anywhere | GAP-004 |
| F-FR-05 | PRD-FR-073 | **Too broad to implement and test as stated** | "A user can define a simple systematic strategy" does not specify what a strategy's representation looks like (a DSL? a fixed set of signal types? arbitrary code?) — not acceptance-testable until that shape is defined. Low severity: V2-tier, not due for a long time | GAP-016 |
| F-FR-06 | PRD-FR-077 (and engineering `FR-BT-03`) | **Narrower than the specified topic** | The master brief for this review explicitly lists "data leakage" as a topic distinct from look-ahead/survivorship bias; the requirement names only the latter two | GAP-007 |
| F-FR-07 | PRD-FR-056, PRD-FR-059 | **Acceptance criteria insufficiently specific** (see also `ACCEPTANCE_CRITERIA_CATALOG.md`) | "Agree/match within tolerance" without naming the tolerance, unlike the sibling requirement PRD-FR-046, which explicitly says "a stated multiple of SE" | GAP-010 |
| F-FR-08 | PRD-FR-008 | **Acceptance criterion is a rejected vague pattern** | "Returns correct results" is exactly the kind of unmeasurable phrasing this review's own Task 9 was asked to reject | GAP-011 |

**No outright contradiction was found between two PRD-FRs.** One contradiction **was** found between an
engineering requirement and an already-approved testing policy (`FR-DV-02` vs. `docs/TESTING_STRATEGY.md
§3.2`) — recorded in §3 below, since it is not a PRD-FR-to-PRD-FR conflict but a cross-document one.

## 3. Contradiction found between an engineering requirement and the approved testing policy

`docs/REQUIREMENTS.md` `FR-DV-02` ("MC European pricing under Q") states its acceptance criterion as **"Within
3·SE of BSM over parameter grid."** `docs/TESTING_STRATEGY.md §3.2` (the project's general Monte Carlo
tolerance policy, approved in Phase 0) sets **k = 4** as the standard multiplier for "Monte Carlo estimates
vs. known truth," and explicitly says a *different*, looser or tighter ad hoc number should not be used ("...
are not allowed for MC tests," referring to the scaffold's old 23·SE case, but the same policy section frames
k=4 as *the* standard, not *a* standard). **FR-DV-02's "3·SE" is therefore inconsistent with the project's own
general policy.** This is GAP-002 in the gap register (High severity: it is a real, already-approved-document
contradiction, not merely an ambiguity, and it directly affects how Phase 5's benchmark tests must be written).

## 4. Requirement-by-requirement connection to a user workflow (summary; full detail in
`REQUIREMENTS_TRACEABILITY_MATRIX.md`)

| PRD-FR range | Connected to a Workflow (A–F)? |
|---|---|
| 001–006 (Accounts) | **Cross-cutting** — supports every workflow's precondition (a signed-in, isolated user), not tied to one specific workflow. Not previously stated explicitly in the PRD itself (GAP-014) |
| 007–028 (Instruments, Market data, Data validation) | Yes — Workflow A |
| 029–034 (Statistical analytics) | Yes — Workflow A |
| 035–044 (Monte Carlo simulation) | Yes — Workflow B |
| 045–054 (Derivative pricing) | Yes — Workflow C |
| 055–062 (Portfolio analytics) | Yes — Workflow D |
| 063–072 (Risk management) | Yes — Workflow E (and F, for the subset F reuses) |
| 073–078 (Backtesting) | **No workflow among A–F covers backtesting** — expected and correct, since backtesting is V2/deferred and was never one of the six specified workflows; not a gap |
| 079–084 (Visualization) | Inferable from each row's own "Dependencies" column (e.g., PRD-FR-079 depends on PRD-FR-036 → Workflow B) but **not explicitly labelled by workflow** in the source document | Flagged (GAP-013-adjacent; see traceability matrix) |
| 085–090 (Reporting) | Yes — Workflow F explicitly; also implicitly needed by every workflow's "export" aspiration | |
| 091–096 (Auditability) | **Cross-cutting**, same as Accounts | Not previously stated explicitly (GAP-014) |

## 5. Requirements checked against the architecture (not supported / orphaned)

| PRD-FR | Architecture support found? | Finding |
|---|---|---|
| PRD-FR-005 (team workspace) | **Partial** — `docs/architecture/SECURITY_ARCHITECTURE.md §3` covers role-based authorization in principle, but the persistence ER diagram (`docs/architecture/DATABASE_AND_PERSISTENCE_ARCHITECTURE.md §3`) has **no Workspace/Team entity** | GAP-009 |
| PRD-FR-089 (scheduled/recurring reports) | **Not found** — no architecture document describes a scheduler/cron component; `SIMULATION_EXECUTION_ARCHITECTURE.md` covers one-shot jobs only | GAP-017 (new, Low, V2-tier) |
| Every other PRD-FR checked | Supported | Each of the remaining 94 requirements has a traceable architecture component (engine layer, market-data pipeline stage, API/job/persistence/frontend component), confirmed by cross-reading `docs/architecture/*` against each requirement's domain |

**Reverse check (architecture components without a clear requirement)**: none of the proposed architecture
components in `docs/architecture/SYSTEM_CONTEXT_AND_COMPONENTS.md §2`'s component table were found to lack a
traceable requirement — every box in that diagram serves at least one PRD-FR or engineering FR, confirmed by
cross-reading.

## 6. Unnecessary scope found

**None found at the PRD-FR level beyond what is already correctly tiered V1/V2/Future.** No MVP-tier
requirement was found whose removal would not break an MVP workflow (A–E); this confirms
`docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md §16`'s own "MVP realism check" rather than contradicting it.

## 7. Summary count

| Category | Count |
|---|---|
| Requirements fully validated, no finding | 85 of 96 |
| Requirements with a finding (ambiguous/overlapping/infeasible/under-specified/vague AC) | 8 (§2) + 1 cross-document contradiction (§3) + 2 architecture-support gaps (§5) = 11 distinct findings across the 96 |
| Requirements rewritten in this audit | **0** — per this step's explicit instruction, all corrections are proposed separately in `REQUIREMENTS_GAP_REGISTER.md` |
