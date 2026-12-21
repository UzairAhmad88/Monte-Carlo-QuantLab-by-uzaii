# Phase 1, Step 1.3 — ADR Dependency Analysis and Target Package Structure

> **Status update (2026-12-21, recorded after this document was first written)**: the owner has since
> approved ADR-007 with the exact package organization proposed in §2 below, including this document's
> §2.3 interpretive judgment call (`core/db/routes/services` nested under `api/`). ADR-007's status in
> `docs/DECISIONS.md` and `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md` is now **Accepted**. The
> analysis below is preserved exactly as originally written — as the honest record of this document's
> assessment *before* that approval — rather than rewritten as if the approval had already happened when
> this document was produced. The implementation itself is recorded in
> `docs/phase-1/STEP_1_3_NAMESPACE_MIGRATION.md`.

## 1. ADR dependency table (as assessed before the owner's approval — preserved for the record)

| ADR | Subject | Current status (re-verified today, directly from source) | Step 1.3 dependency | Required owner decision |
|---|---|---|---|---|
| ADR-006 | v1 instrument universe | `Proposed` | None — instrument scope is unrelated to package layout | None for this step |
| ADR-007 | `quantlab` namespace, `src/` layout | `Proposed` | **Direct — this is the ADR Step 1.3 would implement** | **Yes — this step cannot be implemented until ADR-007 is approved** |
| ADR-008 | Market-data licensing posture | `Proposed` | None — a data-governance decision, orthogonal to package structure | None for this step |
| ADR-014 | Mechanical boundary enforcement | `Proposed` | Indirect — cheapest to configure *after* ADR-007's layout exists, but **not part of this step's scope** (explicitly excluded: "do not add import-boundary enforcement") | Needed before ADR-014 itself is implemented, not before Step 1.3 |
| ADR-015 | Quant engine purity contract | `Proposed` | Indirect — the contract's module paths (`quantlab.engine.*`) depend on ADR-007's layout naming, but the contract's *substance* (no I/O, explicit RNG) is unaffected by where the files live | Needed before new Phase 3+ engine code is written under the contract, not before Step 1.3's file moves |
| ADR-016 | Market-data pipeline stage separation | `Proposed` | None — a Phase 2 data-flow decision | None for this step |
| ADR-017 | Job execution model v1 | `Proposed` | None — a Phase 4 decision | None for this step |
| ADR-018 | Persistence classification | `Proposed` | None — a Phase 2+ schema decision | None for this step |
| ADR-019 | API error/versioning contract | `Proposed` | None — an API-conventions decision, independent of where files live | None for this step |
| ADR-020 | Frontend data-fetching/state split | `Proposed` | None — frontend-only; `apps/web` is explicitly unchanged by ADR-007 | None for this step |
| ADR-021 | ADR-006/008 relationship clarification | `Proposed` | None | None for this step |

### 1.1 Classification (per this step's explicit categories)

- **Owner-approved decisions**: **none.** Every ADR reviewed remains recorded `Proposed`. This review does
  not assume otherwise, regardless of any prior step's recommendation.
- **Proposed decisions**: all eleven listed above.
- **Decisions requiring conditions** (per Step 1.1's own review, restated, not re-decided here): ADR-006
  (XAUUSD wording) and ADR-017 (threshold provisionality) — **neither is relevant to Step 1.3's package
  structure**, so neither condition affects this step.
- **Decisions irrelevant to Step 1.3**: ADR-006, 008, 016, 017, 018, 019, 020, 021 (8 of 11).
- **Decisions this step directly depends on**: ADR-007 (direct), ADR-014/015 (indirect, not blocking this
  step itself but relevant to what happens immediately after it).

### 1.2 The central finding of this review

**ADR-007 — the specific decision this step would implement — is itself still `Proposed`, not approved.**
Per this step's own instruction ("If an ADR has not been approved, do not treat it as an implementation
instruction"), **this readiness review treats ADR-007 as a proposal to design against, not an authorization
to act on.** The target structure and migration mapping below are therefore a **design for the owner's
approval**, not a plan already cleared to execute. No conflict was found between ADR-007 and any other ADR —
this is a *readiness* gap (an un-approved prerequisite), not a *consistency* problem.

## 2. Proposed target package structure

```
src/
  quantlab/
    __init__.py
    engine/                  # from packages/quantlab_engine/*  — pure, no I/O (ADR-002/015)
      __init__.py
      pricing/
      processes/
      random/
      risk/
    analytics/                # from packages/analytics/*
      __init__.py
      returns.py
    market_data/              # from packages/market_data/*
      __init__.py
      normalization/
      providers/
    schemas/                  # from packages/shared_schemas/*
      __init__.py
      instruments.py
    api/                      # from apps/api/app/*
      __init__.py
      main.py
      core/
        config.py
      db/
        session.py
      routes/
        __init__.py
        health.py
        instruments.py
      services/
        simulation_service.py
apps/
  web/                         # UNCHANGED — ADR-007 explicitly keeps the frontend here
```

### 2.1 Directory responsibilities

| Directory | Responsibility |
|---|---|
| `src/quantlab/engine/` | Pure mathematical/stochastic functions; no FastAPI, no SQLAlchemy, no I/O (ADR-002, ADR-015) |
| `src/quantlab/analytics/` | pandas-based statistics on already-validated series (per `docs/ARCHITECTURE.md §2`, pandas is permitted here, unlike in `engine/`) |
| `src/quantlab/market_data/` | Provider adapters, normalization, validation — independent of the quant engine (ADR-016) |
| `src/quantlab/schemas/` | Shared typed domain objects (Pydantic models) used by both the API layer and, as plain data, by services |
| `src/quantlab/api/` | FastAPI app, routers, request/response wiring, configuration loading, the (currently unused) DB session, and the (currently stubbed) application-services layer |
| `apps/web/` | The React/TypeScript frontend — unchanged, unaffected by this migration |

### 2.2 Why this satisfies the required architectural properties

- **Modular monolith preserved**: one `src/quantlab` package, no new deployable, no new service boundary.
- **Quant engine stays independent of FastAPI**: `engine/` contains no FastAPI/SQLAlchemy import today and
  this structure does not add one — moving files does not change their contents.
- **Market-data providers cannot leak into quant calculations**: `market_data/` and `engine/` remain sibling
  packages with no import relationship between them in either direction (none exists today; the move does not
  create one).
- **API/services/domain/infrastructure/configuration separated**: `api/routes` (HTTP), `api/services`
  (use-case orchestration, currently a stub), `api/core` (configuration), `api/db` (infrastructure) are kept
  as distinct subpackages under `api/`, mirroring the existing separation rather than inventing a new one.
- **No microservices, no premature abstraction**: a single `src/` package; no new top-level domain directory
  is proposed beyond the five ADR-007 already names plus the sub-structure `api/` already has today.
- **Existing functionality preserved**: every file's *content* is unchanged in this proposal — only its
  *path* and *import statements* change.
- **Migration risk minimized**: the mapping (next document) is a 1:1 file move for every existing file, with
  no file split, merged, or newly invented beyond the required `__init__.py` markers for the new directories.

### 2.3 One interpretive judgment call, flagged explicitly (not resolved unilaterally)

ADR-007's text names five subpackages (`engine, analytics, market_data, schemas, api`) but does not itself
specify where today's `core/`, `db/`, `routes/`, `services/` subdirectories nest. This proposal places them
**under `api/`**, exactly mirroring their current nesting under `apps/api/app/`, since that is the smallest,
most risk-minimizing interpretation consistent with "preserve existing functionality" and "avoid premature
abstraction." **This is this review's proposed interpretation, not a restatement of something ADR-007 itself
decided** — flagged here so the owner can confirm or redirect it specifically, separately from approving
ADR-007's five-subpackage decision itself.
