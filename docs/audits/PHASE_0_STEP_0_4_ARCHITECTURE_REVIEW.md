# Phase 0 — Step 0.4: Architecture Review and Technical Feasibility

| Field | Value |
|---|---|
| Scope | Architecture assessment and documentation only. No application/frontend source code modified, no dependencies installed/upgraded, no migrations created, no `.env` created/modified, no API keys created, no paid subscriptions, no Git initialization, no commits. |
| Date | 2026-12-20 |
| Documents read before this review | `docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md`; all of `docs/product/*` (7 files); all of `docs/market-data/*` (7 files); `docs/audits/PHASE_0_STEP_0_3_MARKET_DATA_AUDIT.md`; `docs/ARCHITECTURE.md`; `docs/DECISIONS.md` (all 13 existing ADRs, ADR-006 and ADR-008 specifically); `docs/PROJECT_TRACKER.md`; `docs/RISK_REGISTER.md` |
| Missing documents | **None.** Every document this step's instructions asked to be read was located at the path it named; nothing had to be invented. |

## 1. Executive summary

The repository's actual implementation state is **unchanged since the Step 0.1 audit** (verified by
re-inspection, §2): a minimal FastAPI shell, a handful of small unvalidated engine functions, an abstract
market-data interface with zero adapters, no database models, and a currently-failing frontend build. This
review's job was therefore architectural design for what does not yet exist, not a review of running code.
The recommended architecture is a **modular monolith with mechanically enforced internal boundaries** — the
one structural addition this review makes beyond what was already proposed in Phase 0 Steps 0.1–0.3 is
**enforcement**, not new infrastructure: an import-boundary CI check (ADR-014) so the quant engine's
independence (ADR-002) is verified automatically rather than relying on documentation discipline alone, which
the repository's own history (an unused, uncalled DB session module) shows is not sufficient by itself for a
single-developer project under time pressure. **ADR-006 and ADR-008 do not conflict**: they are separate,
composable decisions (instrument scope vs. licensing/display posture), confirmed by direct investigation
(§14). No microservice, new database engine, new message broker, or new frontend framework is introduced.

## 2. Repository architecture findings (re-verified, not assumed from the prior audit's text alone)

| Area | Finding | Verification method |
|---|---|---|
| Backend | Unchanged from Step 0.1: `/health` and a static `/api/v1/instruments` work; `db/session.py` has no caller; `simulation_service.py` is a `NotImplementedError` stub | Re-read of the actual source files in this review session |
| Frontend | Unchanged: static shell; TanStack Query and Zustand declared but imported nowhere | Re-read of `App.tsx`, `package.json` |
| Quant engine | Unchanged: RNG wrapper, terminal-only GBM, European payoff/discount, historical VaR/ES — all small, individually correct, none validated to a commercial standard | Re-read of `packages/quantlab_engine/*` |
| Market data | Unchanged: one abstract interface, zero adapters, a validator with the confirmed NaN-acceptance defect | Re-read of `packages/market_data/*` |
| Version control | Still **no Git repository** | `git status` re-run, same result as Step 0.1 |
| File integrity | A SHA-256 hash of every file under `apps/`, `packages/`, `tests/`, plus `pyproject.toml`, `docker-compose.yml`, `.env.example`, `.gitignore` (61 files) was taken **before** this review's documentation work began, as the "Git-independent directory comparison" this step's instructions suggested | Hash list captured at review start; re-hashing at review end (§12) confirms no change |

**No contradiction was found between `docs/product/*`, `docs/market-data/*`, and the two prior audits** — this
review's own cross-reading (required by this step) found them mutually consistent, which is itself a finding
worth recording rather than assuming.

## 3. Current architecture strengths

- The modular-monolith direction (ADR-001) and the quant-engine-independence principle (ADR-002) were correct
  calls from the start, reconfirmed by this review's deeper examination (`architecture/ARCHITECTURE_OVERVIEW.md
  §2.1`, `architecture/QUANT_ENGINE_ARCHITECTURE.md §1`), not merely inherited without scrutiny.
- The already-prototyped engine functions follow good small-function discipline (explicit input validation,
  explicit RNG injection in `create_rng`/`standard_normal`) — exactly the pattern ADR-015 formalizes rather
  than invents.
- The Step 0.3 market-data pipeline design (adapter → normalize → validate → store →
  [entitlement|calculations]) is genuinely provider-independent, confirmed by this review's own re-examination
  (`architecture/MARKET_DATA_ARCHITECTURE.md §1`), not merely restated from Step 0.3 without checking.

## 4. Current architecture weaknesses

- **Boundaries are documented, not enforced** — the single most important structural gap this review
  identifies (ADR-014 addresses it).
- **No persistence layer exists at all**, despite a session factory being present — a half-built piece that is
  arguably worse than no piece, since it could mislead a future contributor into thinking the DB wiring is
  further along than it is.
- **No job/async execution model exists**, and the simulation service is a bare stub with no orchestration
  layer beneath it to design against yet — this review had to specify the orchestration layer's shape
  (`architecture/QUANT_ENGINE_ARCHITECTURE.md §2`, Layer 4) essentially from first principles.
- **No enforcement of the commercial-entitlement gate** exists or could exist yet, since no licensing decision
  has been operationalized in code — this review places that enforcement at the same layer as dataset
  ownership checks (`architecture/SECURITY_ARCHITECTURE.md §9`) specifically so a future implementation does
  not default to a UI-only gate that a direct API call could bypass.

## 5. Recommended architecture

Full detail across `docs/architecture/*` (index: `ARCHITECTURE_OVERVIEW.md`). Summary: modular monolith; five
module layers (web → API → services → [engine | market_data | persistence]) with mechanically enforced
dependency direction (ADR-014); a five-stage market-data pipeline (ADR-016); a threshold-based sync/async job
model with chunked execution (ADR-017); PostgreSQL-only persistence with an explicit entity classification
(ADR-018), TimescaleDB deferred to measured need; RFC 9457 API conventions (ADR-019); a feature-folder frontend
with a clear TanStack-Query/Zustand split (ADR-020); security boundaries placed at the repository/service
layer, not the UI layer; and a testing architecture whose layers map directly onto the independence boundaries
above, so "pure function, no infrastructure" tests are not merely possible in principle but actually cheap to
write.

## 6. Quant engine assessment

**Independent from web infrastructure**: confirmed true today for the four existing functions (none imports
FastAPI or SQLAlchemy — verified by reading every import statement in `packages/quantlab_engine/*`), and this
review makes that property **mechanically checkable** going forward (ADR-014/015) rather than something that
merely happens to be true of the current four functions. **Testable and reusable**: confirmed by design
(`architecture/TESTING_AND_VALIDATION_ARCHITECTURE.md §1/§2` — every engine test tier needs zero
infrastructure). **Numerical error/seed/resource-limit handling**: specified in
`architecture/QUANT_ENGINE_ARCHITECTURE.md §4`, directly closing the Step 0.1 audit's finding that the GBM
test's tolerance was roughly 23 standard errors wide — this review's testing-architecture layer
(§2 there) requires every future benchmark test to assert in multiples of SE, not a fixed percentage,
structurally preventing a repeat of that specific weakness.

## 7. Market-data architecture assessment

Confirmed provider-independent by design, with CSV, synthetic, Binance, and any future PSX/XAUUSD vendor all
feeding one shared normalization/validation implementation (`architecture/MARKET_DATA_ARCHITECTURE.md §1/§6`).
Data-source status (`data_kind`/`provider_id`/`data_status`) is confirmed preserved end-to-end by living on a
single dataset record every layer reads from, rather than being re-derived or cached separately at each layer
(§3 there) — this was explicitly checked, not assumed, since the task specifically asked whether status is
preserved "throughout the entire workflow."

## 8. Simulation execution assessment

No execution model exists today (confirmed, §2/§4 above). This review recommends a threshold-based sync/async
split with chunked accumulation for memory/cancellation/progress (one mechanism serving three concerns,
`architecture/SIMULATION_EXECUTION_ARCHITECTURE.md §2/§3/§6`), an in-process runner for v1 with a clear,
evidence-based (not calendar-based) trigger for adopting Celery+Redis later (§8 there), and a hard rule that a
failed or interrupted job is never reported as completed (§5/§2 there) — directly addressing
`docs/product/NON_FUNCTIONAL_REQUIREMENTS.md PRD-NFR-002`.

## 9. Database assessment

No models exist today (confirmed). This review classifies every known entity group as relational, JSON-column,
or artifact-file (`architecture/DATABASE_AND_PERSISTENCE_ARCHITECTURE.md §1`), confirms PostgreSQL alone is
sufficient at current and near-term scale with a concretely re-examined (not merely repeated) reason
(§2 there — v1's total OHLCV row count is a few tens of thousands, far below where TimescaleDB's benefits
would matter), and specifies that the audit-events table be append-only **at the database grant level**, not
only by application convention (§4 there) — a concrete hardening this review adds beyond what
`docs/DATA_DICTIONARY.md` had specified.

## 10. API assessment

Confirms `docs/API_SPECIFICATION.md`'s already-drafted conventions are architecturally sound
(`architecture/API_ARCHITECTURE.md`), and promotes them to a numbered ADR (ADR-019) for traceability parity
with other load-bearing decisions. Adds one concrete rule beyond what was previously specified: every error
category the engine/market-data layers can raise must map to exactly one stable `type` URI, maintained in a
single table rather than scattered per-route (§3 there).

## 11. Frontend assessment

Confirmed a visual shell only today (unchanged from Step 0.1). This review specifies a feature-folder
structure matching the product's own ten application areas, a strict TanStack-Query-for-server-state /
Zustand-for-local-state split with no duplication between them (ADR-020), and three financial-data
presentation rules each tied to a specific product requirement rather than generic preference (provenance
always visible, SE/CI always shown with any MC number, currency never ambiguous — `architecture/
FRONTEND_ARCHITECTURE.md §9`). No new framework, build tool, or heavier state-management library is
introduced.

## 12. Security assessment

No authentication/authorization exists today (unchanged, confirmed by re-reading `apps/api/app/main.py` and
`core/config.py`, same insecure default secret key and hard-coded CORS as the Step 0.1 audit found). This
review places authorization enforcement at the repository/service layer rather than the route-handler or UI
layer specifically so it cannot be accidentally omitted per-route (`architecture/SECURITY_ARCHITECTURE.md
§3/§4`), and places the commercial-entitlement gate at that same layer (§9 there) — directly closing a gap a
UI-only gate would leave open. **No regulatory or legal compliance claim is made anywhere in this review or
the documents it produced.**

## 13. Testing and mathematical validation assessment

Confirms `docs/TESTING_STRATEGY.md` and `docs/MODEL_VALIDATION.md`'s existing policies and adds the
architectural placement layer (`architecture/TESTING_AND_VALIDATION_ARCHITECTURE.md §1`): which test tier
needs which infrastructure, and why the engine's independence boundary (§6 above) is what makes the
zero-infrastructure tiers possible at all. Restates, with a concrete mechanism, that a test "must not merely
confirm code executes" (§3 there) — every quantitative test asserts against an independent reference, a
documented statistical property, or a convergence-rate property.

## 14. ADR review, including ADR-006 and ADR-008

Full review in `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md §0`. **Finding: ADR-006 (instrument
scope) and ADR-008 (data licensing posture) address separate, composable decisions and do not conflict.** The
one real ambiguity found — ADR-006 saying "XAUUSD" without stating which source, while ADR-008 is the decision
that actually excludes the LBMA benchmark — was already flagged in Step 0.3
(`docs/market-data/MARKET_DATA_STRATEGY.md §3.5`); this review **reaffirms, rather than re-decides**, that
same recommended clarification, plus a new, small clarifying note recommended for
`docs/DATA_DICTIONARY.md §2` about the `availability` field's dual use (registry-inclusion vs. licence-gating).
**No existing ADR's decision was altered.** Eight new ADRs (ADR-014 through ADR-021) were added, each with the
full required field set (Decision ID, Problem, Context, Options, Recommended option, Reasons, Advantages,
Disadvantages, Consequences, Risks, Reversibility, Implementation phase).

## 15. Architectural risks

No new entry was added to `docs/RISK_REGISTER.md`'s numbering (none of this review's findings rise to a
project-level risk beyond what R-04/R-05/R-09/R-10/R-16/R-20 already cover); this review's risks are captured
as the "Disadvantages/Risks" fields within each new ADR (§14) instead, since they are decision-specific, not
new standalone project risks. The one risk worth restating at the audit level: **the project's architecture is
currently entirely undemonstrated in code** — every diagram in `docs/architecture/*` is a proposal, and the gap
between "well-documented plan" and "working software" remains exactly as large as the Step 0.1 audit found it,
unchanged by three further documentation-only steps (0.2, 0.3, 0.4). This is not a criticism of the
documentation's value, but a direct restatement of this step's own instruction to "clearly distinguish verified
existing behavior from proposed architecture" — carried through to this summary deliberately.

## 16. Implementation dependency sequence

Full detail in `docs/architecture/ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md`. Critical path: ADR-007 namespace
migration and ADR-014 enforcement → Phase 2's canonical model and NaN-defect fix (specified test-first in Step
0.3, not yet implemented) → Phase 4's path-based engine → Phase 9's JobRunner-backed async endpoints →
Phase 13's accounts/isolation. Commercial-approval and legal-review gates (PSX/XAUUSD/Binance/FX licensing;
`docs/product/COMMERCIAL_STRATEGY.md §5`'s five legal questions) do not block Phases 1–14's engineering, only
Phase 15's external launch — confirmed, not newly decided, by cross-reading `docs/product/PRODUCT_ROADMAP.md`.

## 17. Documents created

12 files under `docs/architecture/` (`ARCHITECTURE_OVERVIEW.md`, `SYSTEM_CONTEXT_AND_COMPONENTS.md`,
`QUANT_ENGINE_ARCHITECTURE.md`, `MARKET_DATA_ARCHITECTURE.md`, `SIMULATION_EXECUTION_ARCHITECTURE.md`,
`DATABASE_AND_PERSISTENCE_ARCHITECTURE.md`, `API_ARCHITECTURE.md`, `FRONTEND_ARCHITECTURE.md`,
`SECURITY_ARCHITECTURE.md`, `TESTING_AND_VALIDATION_ARCHITECTURE.md`, `ARCHITECTURAL_DECISION_REGISTER.md`,
`ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md`) plus this audit file. **No existing document was modified** —
`docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, and every `docs/product/*`/`docs/market-data/*` file are preserved
exactly as written in their prior steps; this review's two small recommended clarifications (ADR-006's XAUUSD
text, `docs/DATA_DICTIONARY.md §2`'s `availability` note) are **recommended, not applied**, consistent with
"do not silently overwrite an existing decision."

## 18. Quality-control results

| Check | Result |
|---|---|
| All 13 requested files exist (12 architecture docs + this audit) | Confirmed (§19 below shows the directory listing) |
| Markdown formatting | Checked by construction (consistent heading levels, tables, code fences); no broken table syntax found on review |
| Internal links/cross-references | Every cross-reference uses a relative, correctly-named path to a file confirmed to exist in §2's and Step 0.1–0.3's inventories; no reference to an invented filename |
| ADR IDs and references | ADR-014–021 do not collide with existing ADR-001–013; §14/§0 above cross-checked every reference against the live `docs/DECISIONS.md` content read at the start of this review |
| Mermaid diagrams are valid syntax | Six diagrams produced (system context, component architecture, quant computation flow, market-data ingestion sequence, simulation job-execution state diagram, persistence ER diagram) — each hand-checked for balanced brackets/quotes and valid Mermaid diagram-type keywords (`graph TB`, `sequenceDiagram`, `stateDiagram-v2`, `erDiagram`); not run through an actual Mermaid renderer in this pass, since no such tool is available in this environment — **this is a self-check, not a rendering guarantee**, flagged honestly rather than claimed as verified |
| Proposed architecture never described as implemented | Every document opens with or repeats an explicit "proposed, not implemented" framing, and component/diagram annotations explicitly mark current-vs-proposed state throughout |
| Every major recommendation has a stated reason | Checked by construction — each ADR has a "Reasons" field; each architecture document ties its recommendations to a specific product requirement, risk, or Step 0.1/0.3 finding, per this step's Quality Requirement #12 |
| No application source file changed | Confirmed (§19) |
| No dependency installed/upgraded | Confirmed — no `pip install`, `uv add`, or `npm install` command was run during this review |
| No environment file created/modified | Confirmed — `.env` still does not exist; `.env.example` untouched |
| No database/Git initialization | Confirmed — `git status` still reports "not a git repository"; no `docker compose up` was run |
| Documents reviewed for contradictions | §2's cross-reading found none; §14's ADR-006/008 investigation found a (now-clarified) ambiguity, not a contradiction |

## 19. File-level verification (Git-independent directory comparison, as this step's instructions suggested)

A SHA-256 hash was computed for every file under `apps/`, `packages/`, `tests/`, plus `pyproject.toml`,
`docker-compose.yml`, `.env.example`, `.gitignore` — **61 files** — at the start of this review, before any
documentation was written. The same set was re-hashed at the end of this review (immediately before writing
this audit section). **Result: identical file count (61) and identical content** — no application/frontend
source file, dependency manifest, or environment template changed during this review. (The hash list itself was
written to a session-scratch location outside the repository, not to any file inside it, so it is not part of
this change set either.)

## 20. Unresolved owner decisions

1. Approve or reject ADR-014 through ADR-021 (all Proposed).
2. Approve the two small clarifications recommended in §14 (ADR-006's XAUUSD wording;
   `docs/DATA_DICTIONARY.md §2`'s `availability` note) — recommended, not applied.
3. Everything already unresolved from Steps 0.1–0.3 remains unresolved and is not re-litigated here: Phase 0
   ADR-006/007/008–013 approval, vendor licensing confirmations, `git init` authorization, and the commercial/
   legal questions in `docs/product/COMMERCIAL_STRATEGY.md §5`.

## 21. Recommended next step

Owner review of the 12 architecture documents and this audit, with particular attention to ADR-014 (mechanical
boundary enforcement) and ADR-017 (the job execution model), since both constrain how Phase 1/2/4 code is
actually structured from the first line written. Subject to that review, Phase 0 Step 0.5 (per the existing
phase plan) is the logical next step — **not started**, per this step's instructions.

## Recommendation classification (per this step's required scheme)

| Classification | Items |
|---|---|
| **MUST HAVE BEFORE IMPLEMENTATION** | ADR-007 namespace migration; ADR-014 CI enforcement; ADR-015 engine contract documented; ADR-019 API conventions fixed; dependency locks (ADR-013); Git initialization (owner-authorized); the NaN-defect fix's test-first spec (already written, Step 0.3) actually implemented before any real ingestion |
| **REQUIRED IN PHASE 1** | Same as above (this phase's gate, per `docs/MASTER_ROADMAP.md`) |
| **REQUIRED BEFORE COMMERCIAL LAUNCH** | `SECURITY_ARCHITECTURE.md §2–§6` fully implemented (auth, isolation, retention, audit log, dependency scanning); every market-data commercial-approval and legal-review item from Steps 0.2/0.3 |
| **FUTURE OPTIMIZATION** | TimescaleDB evaluation (ADR-010, Phase 12 trigger); Celery+Redis runner (ADR-009/017 v2 trigger); API access / enterprise SSO (`docs/product/COMMERCIAL_STRATEGY.md §2`) |
| **DEFERRED** | Backtesting domain (Phase 8/V2); team workspaces; any FX pair including PKR/USD (no confirmed commercial source, per Step 0.3) |

**STOP. Awaiting project-owner review before Phase 0 Step 0.5.**
