# Architectural Decision Register (ADR-014 onward)

Continues the numbering in `docs/DECISIONS.md` (ADR-001–013; the last-numbered, ADR-013, is "Dependency
locking"). **No existing ADR's decision is edited or overwritten here** — ADR-001 through ADR-013 remain
exactly as recorded in `docs/DECISIONS.md`; this register only adds ADR-014 onward and reviews, without
silently approving, the existing ones relevant to this step.

## 0. Review of existing ADRs relevant to this step

| ADR | Status | This review's finding |
|---|---|---|
| ADR-001 (modular monolith) | Accepted (inherited) | Confirmed still correct (`ARCHITECTURE_OVERVIEW.md §2.1`) |
| ADR-002 (independent quant engine) | Accepted (inherited) | Confirmed and detailed (`QUANT_ENGINE_ARCHITECTURE.md §1`) |
| ADR-007 (quantlab namespace) | **Accepted (2026-12-21, Phase 1 Step 1.3)** | Owner-approved with the Option B package organization (`core/db/routes/services` nested under `api/`); implemented in `docs/phase-1/STEP_1_3_NAMESPACE_MIGRATION.md`. This status update reflects only ADR-007's own approval — ADR-014, ADR-015, and ADR-019 below remain `Proposed`, unaffected by this change |
| ADR-009 (JobRunner; defer Celery) | Proposed | Detailed and confirmed (`SIMULATION_EXECUTION_ARCHITECTURE.md §8`); see also ADR-017 below, which refines rather than replaces it |
| ADR-010 (PostgreSQL first; evaluate TimescaleDB) | **Accepted (2026-12-22)** | Owner-approved in `docs/DECISIONS.md`; standard PostgreSQL + SQLAlchemy 2.x + Alembic, TimescaleDB deferred. *(ADR-016 and ADR-018 were subsequently accepted separately on 2026-12-22)* |
| ADR-011 (ECharts) | Proposed | Confirmed (`FRONTEND_ARCHITECTURE.md §5`) |
| ADR-012 (reproducibility manifest) | Proposed | Confirmed and extended with model-versioning detail (`QUANT_ENGINE_ARCHITECTURE.md §6`) |

### 0.1 ADR-006 and ADR-008: explicit relationship review (required by this step)

**ADR-006** (`docs/DECISIONS.md`): decides **what instruments** are in the v1 universe (PSO, HBL, OGDC, MEBL,
XAUUSD, BTCUSDT, ETHUSDT) and which are deferred as "future, disabled by default."

**ADR-008** (`docs/DECISIONS.md`): decides **what data may be used, and shown to whom**, for any instrument —
the licensing posture (synthetic/CSV/Binance-internal now; signed licences before external display; never the
LBMA benchmark).

**Finding: these are separate decisions that compose correctly, not duplicate or override each other, and no
conflicting assumption was found between them.**
- ADR-006 answers "which seven instruments does the registry contain." ADR-008 answers "for any instrument in
  that registry, under what conditions may its data actually be shown to a user." A given instrument can be
  `true` under ADR-006 (it's in the v1 universe) while simultaneously `pending_licence` under ADR-008's
  resulting `availability` gate (`docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §3`) — this is not a
  contradiction, it is exactly the intended composition: ADR-006 scopes the registry, ADR-008 gates display.
- The one place a reader could mistake them for overlapping is XAUUSD: ADR-006 says "v1 includes XAUUSD"
  without specifying *which* XAUUSD source, while ADR-008 is the decision that actually rules out the LBMA
  benchmark specifically. `docs/market-data/MARKET_DATA_STRATEGY.md §3.5` already recommended, in Step 0.3,
  that ADR-006 be **modified** to state explicitly that "XAUUSD" means a vendor OTC spot price, never the LBMA
  benchmark — this review **reaffirms that same recommendation**, rather than proposing a new, conflicting
  one, specifically so ADR-006 does not read as if it were silently relying on ADR-008 to supply a constraint
  ADR-006 itself should state for its own instrument-definition clarity.
- **No instrument or data-sourcing assumption in ADR-006 contradicts ADR-008's posture.** ADR-006's "the
  registry stays extensible, others disabled by default" and ADR-008's `availability = pending_licence`
  default use the same underlying mechanism (the `availability` field, `docs/DATA_DICTIONARY.md §2`) for two
  different purposes (registry-inclusion vs. licence-gating) — this is a deliberate, confirmed-consistent
  reuse of one field for two related but distinct questions, not an accidental conflation. This review
  recommends the `docs/DATA_DICTIONARY.md §2` documentation make that dual-purpose use explicit in a one-line
  note, to prevent a future reader from assuming `availability=enabled` alone means "licensed" rather than
  "registered and licensed."
- **This review's conclusion**: ADR-006 and ADR-008 should both remain, unmodified in their core decisions,
  with ADR-006 receiving the already-recommended (Step 0.3) textual clarification about XAUUSD's source, and
  `docs/DATA_DICTIONARY.md §2` receiving a one-line clarifying note about `availability`'s dual use. Neither
  change is a reversal of either ADR's decision.

---

## ADR-014 — Mechanical enforcement of module dependency direction

- **Problem**: `docs/ARCHITECTURE.md §2`'s dependency rule ("Web → API → services → engine/adapters/
  repositories," engine never imports API/DB code) is currently documentation-only, and the repository already
  shows a mild symptom of unenforced boundaries (an unused DB session module with no caller, Step 0.1 audit).
- **Context**: a single developer, time-constrained (R-16), is the most likely person to accidentally violate
  their own documented rule under deadline pressure — exactly when enforcement matters most.
- **Options considered**: (a) documentation only (status quo); (b) code review discipline alone; (c) an
  automated import-boundary checker (e.g., an import-linter-style tool) run in CI; (d) physically separate
  Python packages/distributions per layer.
- **Recommended option**: (c).
- **Reasons**: cheapest option that actually catches a violation automatically, every time, including when the
  developer is the only reviewer of their own PR.
- **Advantages**: zero runtime cost; fails CI loudly and specifically ("engine imported fastapi") rather than
  being discovered later as a subtle bug; cheap to configure once the module layout (ADR-007) is settled.
- **Disadvantages**: one more CI check to maintain; a legitimate architectural change requires updating the
  rule file, not just the code (a minor, acceptable friction).
- **Consequences**: makes `QUANT_ENGINE_ARCHITECTURE.md §1`'s boundary claim verifiable, not merely asserted.
- **Risks**: a too-strict rule set could block legitimate refactors; mitigated by keeping the rule set small and
  reviewing it alongside any ADR-007 namespace change.
- **Reversibility**: fully reversible (remove the CI check); low-risk to adopt.
- **Implementation phase**: Phase 1 (alongside ADR-007's namespace migration, since both touch module layout).
- **Status**: **Accepted with Conditions (2026-12-21)** — owner-approved for Phase 1 Step 1.4 with the following conditions: (1) rules target the actual ADR-007 Option B package paths (`quantlab.api.{core,db,routes,services}`, `quantlab.engine`, `quantlab.analytics`, `quantlab.market_data`, `quantlab.schemas`); (2) `import-linter` is added as a development-only dependency locked in `uv.lock`; (3) production and test import contracts are defined separately; (4) deliberate architectural violations are verified to fail; (5) CI workflow wiring is deferred to Step 1.8; (6) runtime I/O and RNG purity enforcement remains separate under ADR-015. ADR-015 and ADR-019 remain `Proposed`.

## ADR-015 — Quant engine purity contract (formalizing ADR-002)

- **Problem**: ADR-002 states the engine must be independent at a principle level; this review needs a
  concrete, checkable contract for what "independent" means precisely (I/O, randomness, exceptions).
- **Context**: `QUANT_ENGINE_ARCHITECTURE.md §1/§4/§5` already derived the needed rules from first principles
  during this review.
- **Options considered**: (a) leave ADR-002 as a principle only; (b) formalize the exact contract (no I/O,
  explicit RNG injection, named exception types, standard-logging-only) as its own ADR.
- **Recommended option**: (b).
- **Reasons**: ADR-012's bit-identical reproducibility guarantee *depends* on the explicit-RNG-injection rule
  specifically — without formalizing it, a future contributor could add a function with an internal default
  seed and silently break reproducibility.
- **Advantages**: makes the engine trivially unit-testable without infrastructure; directly enables
  `TESTING_AND_VALIDATION_ARCHITECTURE.md §1`'s zero-infrastructure test tiers.
- **Disadvantages**: slightly more verbose function signatures (every stochastic function takes a `Generator`
  parameter) — an accepted, small cost.
- **Consequences**: every new engine function added in Phases 3–8 must be written against this contract from
  the start, not refactored into it later.
- **Risks**: low; this mostly formalizes patterns the existing prototype functions already follow.
- **Reversibility**: reversible per function, but reversing it after Phase 4 would break stored run manifests'
  reproducibility guarantee for runs made under the old, non-compliant version — so in practice, not revisited
  once Phase 4 ships.
- **Implementation phase**: Phase 1 (contract documented and enforced by code review/tests), applied from
  Phase 3 onward (first real engine code beyond the current prototypes).

## ADR-016 — Market-data pipeline stage separation (**Accepted — 2026-12-22**)

- **Status**: **Accepted (2026-12-22)** — owner-approved six-stage market-data pipeline architecture.
- **Problem**: `docs/market-data/MARKET_DATA_STRATEGY.md §2` proposed a five-stage pipeline during Step 0.3; it had not yet been recorded as an accepted architectural decision.
- **Approved six-stage architecture (owner-approved 2026-12-22)**:
  1. **Source Acquisition**
     - CSV uploads.
     - Synthetic data.
     - Appropriately licensed market-data providers.
     - Provider activation remains subject to **ADR-008** licensing restrictions.
  2. **Raw Ingestion**
     - Preserve original payloads where applicable.
     - Preserve source metadata, source timestamps, source identity, and ingestion attribution.
     - Do not silently overwrite original source information.
  3. **Normalization**
     - Convert incoming data into provider-independent canonical schemas.
     - Preserve original source timestamps separately from normalized timestamps.
     - Respect declared timezone, frequency, and bar-label conventions.
     - Provider-specific response shapes must not leak into the quantitative engine.
  4. **Data Quality Validation**
     - Validate duplicates, missing values, ordering, timestamp integrity, and financial-data constraints.
     - Record validation outcomes and issues.
     - **Never silently repair** invalid or questionable observations.
     - **Quarantine or reject** observations according to explicit validation policy.
  5. **Persistence and Provenance**
     - Use the approved PostgreSQL architecture from **ADR-010**.
     - Preserve dataset identity, source attribution, provenance, and validation history.
     - Maintain traceable dataset and validation records.
  6. **Historical Retrieval for Analytics**
     - Only analytically eligible observations may be supplied to quantitative calculations.
     - Quarantined and rejected observations must never be exposed as valid market data.
     - Retrieval must preserve dataset identity and provenance.
- **Non-negotiable boundaries**:
  - This is a documentation and architecture decision only — **not** implementation authorization.
  - No pipeline code, tests, dependencies, lockfiles, or CI changes are authorized by this approval.
  - **ADR-006**, **ADR-007**, **ADR-008**, **ADR-010** remain `Accepted`; **ADR-014** remains `Accepted with Conditions`. *(ADR-018 was subsequently accepted separately on 2026-12-22.)*
- **Consequences**: Phase 2 implementation is reviewed against this six-stage contract and ADR-010/ADR-008. Earlier references to a five-stage draft pipeline are superseded by this approved six-stage architecture.
- **Risks**: none beyond the already-assessed market-data risks (R-01/R-02/R-03/R-22).
- **Reversibility**: fully reversible; low cost to revisit via a superseding ADR if a provider's constraints demand a different shape (unlikely, since the contract is provider-agnostic by design).
- **Implementation phase**: Phase 2 (pending implementation authorization).

## ADR-017 — Job execution model v1 (refines ADR-009 with a concrete threshold rule and chunking pattern)

- **Problem**: ADR-009 established "sync for small, async job runner for large," without a concrete deciding
  rule or a memory-management pattern.
- **Context**: `SIMULATION_EXECUTION_ARCHITECTURE.md §1/§6` derived both during this review.
- **Options considered**: (a) leave the sync/async boundary undefined until Phase 4; (b) define a
  provisional, benchmarking-adjustable threshold now, plus a chunked-accumulation pattern for large runs.
- **Recommended option**: (b).
- **Reasons**: having *a* rule, even a provisional one explicitly marked as benchmark-adjustable, is better
  than an undefined boundary that each future endpoint would otherwise decide ad hoc and inconsistently.
- **Advantages**: the chunking pattern (cancellation + progress + memory bound, one mechanism) avoids a
  redesign when path counts grow past what a single in-memory array comfortably holds.
- **Disadvantages**: the exact threshold number is a placeholder pending Phase 4 benchmarking — must not be
  mistaken for a committed performance figure.
- **Consequences**: Phase 4's engine implementation is written chunk-first from the start, not retrofitted.
- **Risks**: a poorly chosen initial threshold could make small requests feel slow (too low) or let a too-large
  request run synchronously (too high) — mitigated by making the threshold a configuration value, not a
  hard-coded constant, so it can be tuned without a code change once real data exists.
- **Reversibility**: fully reversible (it's a config value).
- **Implementation phase**: Phase 4.

## ADR-018 — Persistence classification per entity group (**Accepted — 2026-12-22**)

- **Status**: **Accepted (2026-12-22)** — owner-approved persistence classification and immutability rules.
- **Problem**: ADR-010 decided the *database engine* (PostgreSQL + SQLAlchemy 2.x + Alembic); it did not define the entity-group storage/mutability classifications or database-level immutability rules.
- **Approved classifications (owner-approved 2026-12-22)**:

| Entity | Classification | Approved rule |
|---|---|---|
| `Dataset` | Immutable | Identity and original metadata cannot be rewritten |
| OHLCV observations | Immutable | Persisted observations cannot be updated or deleted |
| `DataQualityIssue` | Immutable | Original recorded quality issues remain auditable |
| `ProvenanceRecord` | Immutable | Source attribution cannot be rewritten |
| `ValidationResult` | Append-only | New results are appended; historical results are never overwritten |
| `DataImportJob` | Controlled mutable | Lifecycle state changes through explicitly defined transitions |
| Dataset relationships (`dataset_id`) | Restricted update | `NULL`-to-valid assignment is permitted once; write-once thereafter |

- **Mandatory enforcement principles**:
  1. PostgreSQL triggers and permissions enforce protected-record immutability, not merely application conventions.
  2. Current validation status and analytical eligibility are derived from validation results, convention status, and entitlement.
  3. Historical validation outcomes remain preserved after revalidation.
  4. Import-job lifecycle changes are auditable and restricted to approved mutable fields.
  5. Cascading deletion must not silently destroy protected financial-data records.
  6. Corrections create traceable replacement records or dataset revisions instead of rewriting historical observations.
- **Consistency & boundaries**:
  - Fully aligned with **ADR-010** (PostgreSQL storage architecture) and **ADR-016** (six-stage market-data pipeline separation).
  - Documentation-only decision — **not** implementation authorization. No database models, migrations, triggers, repositories, or application code are authorized by this approval.
  - All five Phase 2 gating ADRs (`ADR-006`, `ADR-008`, `ADR-010`, `ADR-016`, `ADR-018`) are now `Accepted`; unrelated ADRs remain unchanged.
- **Consequences**: Migrations and repositories written in Phase 2 (and extended in Phases 4, 6, 7, 9) must follow this classification and enforce immutability at the PostgreSQL layer.
- **Risks**: low.
- **Reversibility**: a misclassified entity can be changed later only via a superseding ADR and controlled migration, preserving historical audit integrity.
- **Implementation phase**: Phase 2 (pending implementation authorization), extended in Phases 4, 6, 7, 9 as those domains add entities.

## ADR-019 — API error and versioning contract (formalizes existing `docs/API_SPECIFICATION.md` conventions)

- **Problem**: `docs/API_SPECIFICATION.md §1` already specifies RFC 9457 errors, `/api/v1`, cursor pagination,
  and job-submission conventions, but these had not been recorded as an accepted ADR, unlike comparably
  load-bearing decisions (ADR-009/010).
- **Context**: confirmed appropriate by this review (`API_ARCHITECTURE.md §1–§6`).
- **Options considered**: (a) leave as a specification document only; (b) promote to an ADR.
- **Recommended option**: (b), for the same traceability reason as ADR-016.
- **Reasons/Advantages/Disadvantages**: as ADR-016's reasoning, applied to the API layer.
- **Consequences**: every new endpoint added from Phase 2 onward is reviewed against this ADR.
- **Risks**: none beyond normal API-design risk; mitigated by the error-type mapping table being centrally
  maintained (`API_ARCHITECTURE.md §3`).
- **Reversibility**: a version bump (`/api/v2`) is the designed escape hatch if a breaking change is ever
  needed — reversibility was designed in, not assumed.
- **Implementation phase**: Phase 1 (conventions fixed before the first real endpoint beyond `/health`).

## ADR-020 — Frontend data-fetching and state-management split

- **Problem**: TanStack Query and Zustand are both already declared dependencies but unused, with no recorded
  decision on which owns what kind of state.
- **Context**: `FRONTEND_ARCHITECTURE.md §3/§4` derived the split (server state → TanStack Query; local UI
  state → Zustand; never duplicated) during this review.
- **Options considered**: (a) Zustand for everything (simpler mental model, but loses caching/refetch
  behavior TanStack Query provides for free); (b) Redux-style single store for everything (more ceremony than
  this project's scale justifies); (c) the recommended split.
- **Recommended option**: (c).
- **Reasons**: avoids rebuilding caching/refetch logic TanStack Query already solves, without introducing a
  heavier state-management framework than the project needs.
- **Advantages**: clear ownership rule prevents state drift between the two systems.
- **Disadvantages**: a developer must learn two libraries' mental models instead of one — accepted as a small
  cost relative to the alternative of hand-rolling caching logic in Zustand.
- **Consequences**: every feature folder (`FRONTEND_ARCHITECTURE.md §1`) follows the same pattern.
- **Risks**: low; both libraries are already chosen and present in `package.json`.
- **Reversibility**: moderate — migrating away from either library later would touch every feature folder, but
  the clear ownership split limits the blast radius to "find every TanStack Query hook" or "every Zustand
  store," not an intermingled mess.
- **Implementation phase**: Phase 10 (first real frontend features).

## Summary table

| ADR | Title | Status | Phase |
|---|---|---|---|
| 014 | Mechanical dependency-direction enforcement | **Accepted with Conditions (2026-12-21)** | 1 |
| 015 | Quant engine purity contract | Proposed | 1, applied from 3 |
| 016 | Market-data pipeline stage separation (6 stages) | **Accepted (2026-12-22)** | 2 |
| 017 | Job execution model v1 (threshold + chunking) | Proposed | 4 |
| 018 | Persistence classification per entity group | **Accepted (2026-12-22)** | 2, extended 4/6/7/9 |
| 019 | API error and versioning contract | Proposed | 1 |
| 020 | Frontend data-fetching/state split | Proposed | 10 |
| 021 | See below — ADR-006/ADR-008 relationship clarification | Proposed | 0 (documentation only) |

## ADR-021 — Clarify (not alter) the ADR-006/ADR-008 relationship

- **Problem**: §0.1 above found the two ADRs do not conflict, but their relationship is not currently stated
  anywhere, risking a future misreading.
- **Context**: this review's own investigation (§0.1), required explicitly by this step's instructions.
- **Options considered**: (a) leave implicit; (b) add a one-line cross-reference note to each of ADR-006 and
  ADR-008 in `docs/DECISIONS.md`, plus the `availability` dual-use note in `docs/DATA_DICTIONARY.md §2`.
- **Recommended option**: (b) — a clarifying addition, **not** a change to either ADR's decision text.
- **Reasons**: prevents a future reader from thinking one ADR supersedes or duplicates the other.
- **Advantages**: near-zero cost, removes a real (if minor) ambiguity.
- **Disadvantages**: none.
- **Consequences**: none to implementation; documentation-only.
- **Risks**: none.
- **Reversibility**: trivial (it's a documentation note).
- **Implementation phase**: can be done immediately alongside Phase 0 documentation, or deferred to Phase 1 —
  not blocking.
