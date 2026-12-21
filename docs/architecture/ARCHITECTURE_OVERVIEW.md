# Architecture Overview — Monte Carlo QuantLab

Phase 0, Step 0.4. Index and top-level architecture statement for `docs/architecture/*`, analogous to
`docs/PROJECT_BLUEPRINT.md` for the project as a whole. **This document describes a recommended architecture
for the owner's approval — it is not a description of what is currently implemented.** Where it states a fact
about the existing repository, that fact was verified by inspection (cross-referencing
`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md`, which itself verified every claim by reading or executing
the code on 2026-12-20); nothing here is assumed from documentation alone.

## 1. Where to find what

| Topic | Document |
|---|---|
| System context and component diagrams | `SYSTEM_CONTEXT_AND_COMPONENTS.md` |
| Quant engine boundaries and computation flow | `QUANT_ENGINE_ARCHITECTURE.md` |
| Market-data pipeline (builds on Step 0.3) | `MARKET_DATA_ARCHITECTURE.md` |
| Job/simulation execution model | `SIMULATION_EXECUTION_ARCHITECTURE.md` |
| Persistence model and storage classification | `DATABASE_AND_PERSISTENCE_ARCHITECTURE.md` |
| API organization | `API_ARCHITECTURE.md` |
| Frontend structure | `FRONTEND_ARCHITECTURE.md` |
| Security boundaries | `SECURITY_ARCHITECTURE.md` |
| Testing/validation architecture | `TESTING_AND_VALIDATION_ARCHITECTURE.md` |
| New architectural decisions (ADR-014 onward) + ADR-006/ADR-008 relationship review | `ARCHITECTURAL_DECISION_REGISTER.md` |
| Dependency-aware build order | `ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md` |
| Full audit for this step | `../audits/PHASE_0_STEP_0_4_ARCHITECTURE_REVIEW.md` |

This folder **extends** `docs/ARCHITECTURE.md` (the Phase 0 architecture draft already written and still
current) rather than replacing it. Where the two could be read as disagreeing, this folder's documents are the
more detailed, Step-0.4-reviewed version; `docs/ARCHITECTURE.md §1–§10` remains valid background and is cited,
not restated, throughout.

## 2. Overall system architecture decision (Task A)

### 2.1 Modular monolith, confirmed, not revised

ADR-001 (`docs/DECISIONS.md`) already chose a modular monolith over microservices. **This review confirms that
choice is still correct for the current product stage**, for concrete, re-examined reasons:

- **Team size**: one developer (per `docs/RISK_REGISTER.md` R-16), for whom the operational overhead of
  multiple deployables (service discovery, inter-service contracts, distributed tracing, N deployment
  pipelines) would consume time that should go to mathematical correctness — the project's own stated top
  priority (`PRODUCT_VISION.md §7`; the master brief's "CORRECTNESS > RELIABILITY > SECURITY >
  MAINTAINABILITY > PERFORMANCE > DEVELOPMENT SPEED" ordering).
- **Load profile**: the MVP serves a single user (owner) and, at R1, a small private beta
  (`docs/product/MVP_SCOPE.md`). Nothing in `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md §3/§4` establishes a
  measured load that a monolith cannot serve — those targets are explicitly marked "proposed — requires
  benchmarking," not a known constraint that forces distribution.
- **Coupling risk is managed by module boundaries, not by network boundaries**: the quant engine's
  independence (ADR-002, reaffirmed in `QUANT_ENGINE_ARCHITECTURE.md`) is enforced by import rules and
  dependency-direction discipline, which cost nothing to establish now and can be extracted into a separate
  service later **without a rewrite**, if (and only if) load evidence later justifies it (§2.3).
- Microservices would be premature per the master brief's own explicit instruction ("avoid premature
  microservices... use the simplest architecture that meets the demonstrated requirements") and per Quality
  Requirement #10 in this step's instructions.

### 2.2 Domain boundaries and dependency direction

Reaffirms `docs/ARCHITECTURE.md §2/§3`'s layering (`api → services → engine/market_data/persistence`) with one
addition made explicit in this review: **the dependency rule is not merely documented, it must be
mechanically enforced** (ADR-014, `ARCHITECTURAL_DECISION_REGISTER.md`), because a documented-only rule has
already drifted once in this project's own history — the current scaffold's `apps.api.app.db.session` module
exists with no caller anywhere (`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md §3`), which is a symptom of
boundaries existing in intention but not yet in enforceable structure.

Ten domains are confirmed from `docs/ARCHITECTURE.md §3`: instruments, market_data, analytics, simulations,
derivatives, portfolios, risk, backtesting, reports, identity. No new domain is added by this review; the
quant-engine-specific sub-boundaries (mathematical primitives vs. orchestration vs. services) are detailed in
`QUANT_ENGINE_ARCHITECTURE.md §2`.

### 2.3 Upgrade path (addressing Quality Requirement #12: "clear upgrade paths as usage grows")

| Trigger (evidence-based, not calendar-based) | Upgrade |
|---|---|
| Measured concurrent simulation load exceeds what the in-process job runner can serve within the NFR targets, once those targets are benchmarked (`docs/product/NON_FUNCTIONAL_REQUIREMENTS.md §3/§4`) | Adopt the Celery+Redis job runner already anticipated by ADR-009, without changing the `JobRunner` interface callers depend on (`SIMULATION_EXECUTION_ARCHITECTURE.md §2`) |
| Measured OHLCV query/aggregation load exceeds plain PostgreSQL's comfortable range | Evaluate TimescaleDB per ADR-010, already scheduled for Phase 12 — not before, since no workload evidence exists yet |
| A domain's compute or team-ownership needs genuinely diverge from the monolith's deployment cadence (not anticipated before V2/Future per `docs/product/MVP_SCOPE.md`) | Extract that domain into its own service, made possible *because* the dependency direction was mechanically enforced from Phase 1, not because of any change made now |

### 2.4 Shared models and contracts

`packages/shared_schemas` (confirmed existing, currently one `Instrument` model,
`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md §3`) is the correct existing pattern to extend: typed
Pydantic models shared between the API layer and (read-only, as data, never as behavior) the services layer,
so the API's request/response shapes and the services' domain objects do not silently diverge. The quant
engine itself does **not** depend on `shared_schemas` or any Pydantic model (`QUANT_ENGINE_ARCHITECTURE.md
§1`) — it takes plain typed parameters (dataclasses or simple objects) and NumPy arrays, by design, so it has
no FastAPI/Pydantic dependency at all, reaffirming ADR-002 rather than loosening it.

### 2.5 Configuration, error handling, observability, deployment — pointers

Configuration hardening (fail-fast on insecure defaults) is specified in `SECURITY_ARCHITECTURE.md §2`, not
repeated here. Error handling (problem+json shape) is specified in `API_ARCHITECTURE.md §3`. Observability
(structured logging, metrics) is specified in `SECURITY_ARCHITECTURE.md §7` and cross-referenced from
`TESTING_AND_VALIDATION_ARCHITECTURE.md`. Deployment architecture (containers, environments) is specified in
`ARCHITECTURE_IMPLEMENTATION_SEQUENCE.md §5`, since it is primarily a sequencing/readiness question (Phase 15)
rather than a structural one at this stage.

## 3. Why this is the simplest reliable architecture for this stage

Every component recommended across this folder already exists as a dependency in `pyproject.toml` /
`apps/web/package.json`, or is an already-accepted/proposed ADR (`docs/DECISIONS.md` ADR-001 through
ADR-013) — this review does not introduce a new database engine, a new message broker, a new frontend
framework, or a new language. The one new structural element this review adds is **mechanical enforcement of
boundaries already intended but not yet enforced** (ADR-014) — a documentation/tooling decision, not new
runtime infrastructure. This satisfies Quality Requirement #10 ("no unnecessary microservices or premature
infrastructure") directly.
