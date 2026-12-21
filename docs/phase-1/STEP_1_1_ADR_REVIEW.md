# Phase 1, Step 1.1 — ADR Review

Every ADR below was read in full, directly from `docs/DECISIONS.md` (ADR-001–013) or
`docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md` (ADR-014–021) during this step — not inferred from a
number or a prior report's summary. **Recorded status, as read directly from the source file, is preserved
below exactly** (all ten reviewed ADRs are recorded as `Proposed`). The "Reviewer recommendation" column is
this review's independent classification; it is not an approval. No ADR's recorded status is changed by this
document.

## ADR-006 — v1 instrument universe

1. **Identifier and title**: ADR-006 — v1 instrument universe.
2. **Current recorded status**: `Proposed` (`docs/DECISIONS.md` line 14).
3. **Problem addressed**: the original scaffold's README listed a wider, undifferentiated instrument set
   (AAPL, MSFT, NVDA, XAGUSD, EURUSD) alongside the master brief's PSX/gold/crypto universe; each extra market
   adds a calendar, provider, and licence surface.
4. **Proposed decision**: v1 = PSO, HBL, OGDC, MEBL (PSX), XAUUSD, BTCUSDT, ETHUSDT; the registry stays
   extensible, others registered as future instruments, `disabled`.
5. **Alternatives considered** (as recorded): none explicitly listed in the ADR text itself beyond the implied
   alternative of keeping the scaffold's wider README universe.
6. **Technical and product rationale**: smaller licensing surface; matches the owner's stated brief.
7. **Consequences and trade-offs** (as recorded): three calendars to support (PSX, OTC 24×5, crypto 24×7).
8. **Security/mathematical/data/performance/operational implications**: data — this ADR does not itself
   specify *which* XAUUSD source (benchmark vs. vendor OTC spot), leaving that to ADR-008; mathematical —
   three distinct calendar conventions feed directly into annualisation (`MATHEMATICAL_SPECIFICATION.md §2`).
9. **Dependencies on other ADRs**: ADR-008 (licensing posture gates display of any instrument this ADR
   registers); ADR-004 (currency handling for PKR/USD/USDT).
10. **Conflicts or inconsistencies found**: **confirmed by direct re-read**: the ADR's text, as currently
    recorded, does **not** state that "XAUUSD" means a vendor OTC spot price rather than the LBMA benchmark —
    the clarification recommended in Steps 0.3/0.4/0.7 has **not** been applied to this document (consistent
    with "do not silently resolve" — it was never supposed to be applied without owner approval). This is the
    one inconsistency this review found between ADR-006's actual text and what three prior steps recommended
    it should eventually say.
11. **Implementation consequences**: Phase 2's instrument registry is built directly from this ADR's symbol
    list.
12. **Independent recommendation**: **APPROVE WITH CONDITIONS.** Condition: add one sentence stating XAUUSD
    means a vendor OTC spot price, never the LBMA benchmark (per ADR-008's own posture) — a zero-cost,
    zero-risk textual addition that removes a documented ambiguity.
13. **Exact owner decision required**: approve the instrument list as-is, and separately approve the one-
    sentence XAUUSD clarification (or decline it and accept the ambiguity as acceptable, which this review
    does not recommend).

## ADR-007 — `quantlab` namespace

1. **Identifier/title**: ADR-007 — `quantlab` namespace with `src/` layout.
2. **Status**: `Proposed`.
3. **Problem**: top-level import packages `apps`/`packages` are generic names that risk colliding with other
   installed Python distributions.
4. **Decision**: move to `src/quantlab/{engine,analytics,market_data,schemas,api}` in Phase 1; frontend stays
   in `apps/web`.
5. **Alternatives**: keep as-is (cheap now, costly later); use multiple distributions (judged premature).
6. **Rationale**: a mechanical refactor is cheap now (≈110 statements) and expensive later.
7. **Consequences**: every import path in the ~110 existing statements changes once.
8. **Implications**: architectural only — no security, mathematical, data, or performance dimension; purely
   structural/maintainability.
9. **Dependencies**: ADR-014 (boundary enforcement) is most naturally configured against this new layout, not
   the old one — confirmed consistent in `ARCHITECTURAL_DECISION_REGISTER.md §0` ("Not revisited
   substantively here; still awaiting owner approval").
10. **Conflicts found**: **none.** This review checked ADR-007's text against the current actual repository
    structure (`find . -iname src` returns nothing — confirmed live in this step) and against every later
    document that assumes it (`QUANT_ENGINE_ARCHITECTURE.md`, `ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md`) —
    all consistently describe it as not-yet-done, matching reality exactly.
11. **Implementation consequences**: every later architecture document (`docs/architecture/*`) already
    assumes this namespace exists; delaying it would make every subsequent document's file-path references
    stale.
12. **Independent recommendation**: **APPROVE.** No condition needed — the decision is unambiguous and its
    cost/benefit is already fully stated.
13. **Owner decision required**: approve or decline the migration; if declined, every later architecture
    document referencing `quantlab.*` paths would need a corresponding correction (not performed by this
    step).

## ADR-008 — Market-data licensing posture

1. **Identifier/title**: ADR-008 — Market-data licensing posture and sourcing strategy.
2. **Status**: `Proposed`.
3. **Problem**: no data source has confirmed commercial rights yet; the project needs a posture that lets
   engineering proceed without assuming rights that don't exist.
4. **Decision** (5 numbered points, read verbatim from `docs/DECISIONS.md`): internal/research use only until
   licences are signed (synthetic/CSV/Binance public klines); no PSX Data Portal scraping; no LBMA/IBA
   benchmark without a licence, XAUUSD from a vendor OTC spot series instead; signed licences + written
   Binance confirmation + counsel review required before any external user; exports carry derived analytics
   and raw vendor data only where permitted.
5. **Alternatives**: none explicitly recorded in the ADR text.
6. **Rationale**: avoids assuming rights that three rounds of primary-source research (Step 0.3) found are
   not confirmed.
7. **Consequences** (as recorded): "External launch has a legal/commercial dependency on the critical path
   (RISK R-01)."
8. **Implications**: commercial/legal (primary); data (which sources are usable when); security (export
   filtering must enforce this, per `SECURITY_ARCHITECTURE.md §9`).
9. **Dependencies**: ADR-006 (which instruments exist to be gated); ADR-003/004 (inherited, data-kind and
   currency handling).
10. **Conflicts found**: **none**, re-confirmed by this review's own cross-read against
    `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md` (built directly from this ADR's posture) and
    against ADR-006 (§0.1 of `ARCHITECTURAL_DECISION_REGISTER.md`, re-verified here, not merely cited). ADR-006
    and ADR-008 remain distinct, composable decisions on direct re-reading of both full texts in this step.
11. **Implementation consequences**: every provider adapter built in Phase 2 must check this posture before
    being wired to a non-owner-visible path.
12. **Independent recommendation**: **APPROVE.** No condition needed.
13. **Owner decision required**: approve the posture; separately, decide whether/when to send the drafted
    vendor confirmation requests (`docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §4`) — a timing
    decision, not part of this ADR's own approval.

## ADR-014 — Mechanical enforcement of module dependency direction

1–4. **Identifier/status/problem/decision**: `Proposed`; the documented dependency rule
(`docs/ARCHITECTURE.md §2`) is currently unenforced; decision: an automated import-boundary CI check.
5. **Alternatives considered** (read verbatim): (a) documentation only, (b) code-review discipline alone, (c)
an automated checker [recommended], (d) physically separate distributions per layer.
6. **Rationale**: cheapest option that catches a violation automatically, "including when the developer is
the only reviewer of their own PR."
7. **Consequences/trade-offs**: zero runtime cost; one more CI check to maintain; a legitimate architectural
change requires updating the rule file too.
8. **Implications**: maintainability (primary) — makes the engine-independence claim (ADR-002/ADR-015)
verifiable rather than asserted. No direct security/mathematical/data/performance implication.
9. **Dependencies**: ADR-007 (the rule is cheapest to configure once the namespace is settled).
10. **Conflicts found**: **none.** Re-checked against `docs/ARCHITECTURE.md §2`'s existing rule text — this
    ADR formalizes it, does not contradict it.
11. **Implementation consequences**: Phase 1's own first deliverable, per `docs/governance/
    PHASE_ACCEPTANCE_GATES.md` Phase 1 gate.
12. **Independent recommendation**: **APPROVE.**
13. **Owner decision required**: approve the mechanism (an import-linter-style CI tool); no specific tool
    name is committed in the ADR text, so the owner may also simply approve the *principle* and leave tool
    selection to implementation.

## ADR-015 — Quant engine purity contract

1–4. **Identifier/status/problem/decision**: `Proposed`; ADR-002 states independence as a principle without a
checkable contract; decision: formalize no-I/O, explicit-RNG-injection, named exception types, standard-
logging-only as the exact contract.
5. **Alternatives**: (a) leave ADR-002 as principle only, (b) formalize [recommended].
6. **Rationale**: ADR-012's bit-identical reproducibility guarantee *depends* on explicit RNG injection
specifically.
7. **Consequences/trade-offs**: slightly more verbose function signatures; every Phase 3–8 engine function
must follow this from the start.
8. **Implications**: mathematical (reproducibility, directly) and testing (enables the zero-infrastructure
test tiers in `TESTING_AND_VALIDATION_ARCHITECTURE.md §1`).
9. **Dependencies**: ADR-012 (reproducibility manifest), ADR-002 (the principle this formalizes).
10. **Conflicts found**: **none.** Confirmed consistent with the existing prototype functions' actual
    signatures (`create_rng(seed)`/`standard_normal(n, rng)` already separate seeding from drawing, re-checked
    live in this step by reading the source files).
11. **Implementation consequences**: every new engine function from Phase 3 onward is reviewed against this
    contract.
12. **Independent recommendation**: **APPROVE.**
13. **Owner decision required**: approve the contract as a binding rule for all future engine code.

## ADR-016 — Market-data pipeline stage separation

1–4. **Identifier/status/problem/decision**: `Proposed`; Step 0.3's five-stage pipeline (adapter→normalize→
validate→store→[entitlement|calculations]) had not been recorded as a numbered decision; decision: promote it.
5. **Alternatives**: (a) record as an ADR [recommended], (b) leave only in the Step 0.3 strategy document.
6. **Rationale**: traceability parity with ADR-009/010.
7. **Consequences/trade-offs**: none material (recorded as such).
8. **Implications**: data (primary) — ensures CSV/synthetic/future-vendor adapters share one normalization/
validation path, confirmed in `MARKET_DATA_ARCHITECTURE.md §1/§6`.
9. **Dependencies**: `PROVIDER_ADAPTER_SPECIFICATION.md`'s contract (provider-agnostic by design).
10. **Conflicts found**: **none.**
11. **Implementation consequences**: Phase 2 implementation reviewed against this ADR.
12. **Independent recommendation**: **APPROVE.**
13. **Owner decision required**: approve the pipeline shape as binding for Phase 2.

## ADR-017 — Job execution model v1

1–4. **Identifier/status/problem/decision**: `Proposed`; ADR-009 left the sync/async threshold and memory
pattern undefined; decision: a provisional, benchmark-adjustable threshold plus chunked accumulation.
5. **Alternatives**: (a) leave undefined until Phase 4, (b) define now [recommended].
6. **Rationale**: a provisional rule beats an undefined one each future endpoint would decide inconsistently.
7. **Consequences/trade-offs** (read verbatim): "the exact threshold number is a placeholder pending Phase 4
benchmarking — must not be mistaken for a committed performance figure."
8. **Implications**: performance (the threshold itself) and security (resource-exhaustion mitigation,
`RISK-ARCH-08`).
9. **Dependencies**: ADR-009 (refines, does not replace).
10. **Conflicts found**: **none** — explicitly designed as a refinement, not a contradiction, confirmed by
    direct comparison of both ADRs' text.
11. **Implementation consequences**: Phase 4's engine is written chunk-first from the start.
12. **Independent recommendation**: **APPROVE WITH CONDITIONS.** Condition: the threshold must remain a
    configuration value, never hard-coded, and must be explicitly labelled provisional in code comments until
    Phase 12 benchmarking sets a measured figure — exactly as the ADR's own text already requires, stated here
    as a condition so it is not lost at implementation time.
13. **Owner decision required**: approve the mechanism; no specific number is being approved (none is
    proposed yet).

## ADR-018 — Persistence classification per entity group

1–4. **Identifier/status/problem/decision**: `Proposed`; ADR-010 chose the database engine but not which
entities are relational/JSON/artifact-file; decision: record the full classification now.
5. **Alternatives**: (a) decide ad hoc per entity as implemented, (b) record now [recommended].
6. **Rationale**: prevents an inconsistent pattern (e.g., a large array in a JSON column) emerging across
Phases 2–9.
7. **Consequences/trade-offs**: a genuinely novel future entity type may not fit cleanly — extend the ADR
rather than inventing an inconsistent one-off.
8. **Implications**: data/performance (keeps large arrays out of relational rows, per `ARCHITECTURE.md §5`).
9. **Dependencies**: ADR-010 (database engine), ADR-012 (run records specifically).
10. **Conflicts found**: **none.**
11. **Implementation consequences**: migrations in Phases 2, 4, 6, 7, 9 follow this classification directly.
12. **Independent recommendation**: **APPROVE.**
13. **Owner decision required**: approve the classification as the binding reference for all future schema
    design.

## ADR-019 — API error and versioning contract

1–4. **Identifier/status/problem/decision**: `Proposed`; `API_SPECIFICATION.md §1`'s conventions existed but
were not a numbered ADR; decision: promote them.
5. **Alternatives**: (a) leave as a specification only, (b) promote [recommended].
6. **Rationale**: same traceability reason as ADR-016.
7. **Consequences/trade-offs**: every new endpoint from Phase 2 onward is reviewed against this ADR.
8. **Implications**: API consistency (primary); security (error responses must never leak secrets/stack
traces, per `SECURITY_ARCHITECTURE.md`).
9. **Dependencies**: none beyond the already-drafted `API_SPECIFICATION.md`.
10. **Conflicts found**: **none.**
11. **Implementation consequences**: Phase 1 fixes the conventions before the first real endpoint beyond
`/health` (already confirmed live in this step: only `/health` and a static `/api/v1/instruments` exist
today).
12. **Independent recommendation**: **APPROVE.**
13. **Owner decision required**: approve the conventions as binding from the first new endpoint onward.

## ADR-020 — Frontend data-fetching and state-management split

1–4. **Identifier/status/problem/decision**: `Proposed`; TanStack Query and Zustand are declared but unused
(confirmed live: `App.tsx` makes raw `fetch` calls, imports neither library — re-verified by reading the
source file in this step); decision: server state → TanStack Query, local UI state → Zustand, never
duplicated.
5. **Alternatives**: (a) Zustand for everything, (b) a single Redux-style store, (c) the split [recommended].
6. **Rationale**: avoids rebuilding caching/refetch logic TanStack Query already provides, without a heavier
framework than the project needs.
7. **Consequences/trade-offs**: two libraries' mental models instead of one.
8. **Implications**: frontend architecture only; no new infrastructure.
9. **Dependencies**: none beyond already-declared `package.json` entries (confirmed live in this step).
10. **Conflicts found**: **none.**
11. **Implementation consequences**: every feature folder follows the same pattern from Phase 10.
12. **Independent recommendation**: **APPROVE.**
13. **Owner decision required**: approve the split as the binding frontend-state rule for Phase 10 — not
    blocking Phase 1, since no frontend feature work occurs in Phase 1.

## ADR-021 — Clarify (not alter) the ADR-006/ADR-008 relationship

1–4. **Identifier/status/problem/decision**: `Proposed`; the two ADRs' relationship was not stated anywhere
explicitly; decision: add a one-line cross-reference note to each, plus a note on `availability`'s dual use in
`docs/DATA_DICTIONARY.md §2` — a clarifying addition, not a change to either ADR's decision.
5. **Alternatives**: (a) leave implicit, (b) add the notes [recommended].
6. **Rationale**: prevents a future reader from thinking one ADR supersedes the other.
7. **Consequences/trade-offs**: none material; documentation-only.
8. **Implications**: none beyond documentation clarity.
9. **Dependencies**: ADR-006, ADR-008 (the two ADRs it clarifies).
10. **Conflicts found**: **none** — and this review's own direct re-read of both full ADR texts (above)
    reconfirms no conflict exists between them, independently of ADR-021's own finding.
11. **Implementation consequences**: none.
12. **Independent recommendation**: **APPROVE.**
13. **Owner decision required**: approve adding the two clarifying notes — zero engineering cost either way.

## Missing/duplicated/incomplete/inconsistent-ADR check (explicit, per this step's instructions)

- **Missing**: none — all eleven ADRs this step named (006, 007, 008, 014–021) were located and read in full.
- **Duplicated**: none — each ADR number appears exactly once across both source documents.
- **Incomplete**: none — every ADR has all the fields this review's template requires, read directly from the
  source.
- **Inconsistent with another document**: the one finding is ADR-006's text not yet carrying the XAUUSD
  clarification three later documents recommend (§ADR-006 point 10 above) — a known, already-disclosed gap,
  not a new contradiction.

## Special-attention checklist (per this step's instructions)

| Check | Finding |
|---|---|
| ADR-006 distinguishes instrument universe from data-source eligibility, and includes the XAUUSD clarification | Distinguishes correctly (confirmed, §0.1 of the architectural register, re-verified here); **does NOT yet include the XAUUSD clarification in its own text** — confirmed by direct read |
| ADR-007 consistent with actual architecture/requirements | Yes — every later document assumes the `src/quantlab` layout consistently |
| ADR-008 remains distinct from ADR-006 | Yes — confirmed again by this review's own independent re-read, not only by citing ADR-021's prior finding |
| ADR-014–021 reviewed individually | Yes — each above |
| No ADR introduces unnecessary infrastructure or premature complexity | Confirmed — ADR-017 explicitly defers Celery; ADR-010 (inherited) defers TimescaleDB; no new database, broker, or framework proposed anywhere in 014–021 |
| No ADR contradicts the modular-monolith direction | Confirmed — all ten operate within the existing monolith/engine/adapter boundaries, none proposes a separate service |
| No ADR silently authorizes commercial data usage | Confirmed — ADR-008 explicitly requires signed licences before any external display; ADR-006 does not authorize display, only registry inclusion |
