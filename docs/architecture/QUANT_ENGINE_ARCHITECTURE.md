# Quantitative Engine Architecture

This is the most critical domain in the review, per the task's own emphasis. It extends, and does not
loosen, ADR-002 (`docs/DECISIONS.md`: "independent Python quant engine"). **No mathematical function is
implemented in this document** — this is a boundary and orchestration specification only.

## 1. The independence boundary (restated precisely)

**The quant engine must not import FastAPI, Starlette, SQLAlchemy, or any HTTP/DB object, and must perform no
I/O of any kind** (no file access, no network calls, no database queries). This is already stated as a
principle in `docs/ARCHITECTURE.md §2` ("The numerical engine must not import FastAPI or database code") and
is **reaffirmed, not changed**, by this review — with one addition: this review recommends the boundary be
**mechanically enforced** (`ARCHITECTURAL_DECISION_REGISTER.md ADR-014`) with an import-linter-style contract
rule checked in CI, because a documentation-only boundary has already shown signs of drift in this project (an
unused DB session module exists with no caller, `docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md §3`) — not
itself a boundary violation, but evidence that intention alone is not sufficient discipline for a single-
developer project under time pressure.

**Why this matters concretely, not just as a principle**: a pure engine can be (a) unit-tested with zero
infrastructure (no running database, no HTTP server) — directly enabling the "test-first" NaN-defect-fix
requirement already specified in `docs/market-data/DATA_QUALITY_SPECIFICATION.md §5`'s sibling concern for
validation code; (b) reused unchanged from a notebook, the API, or a future worker process; (c) given a
property-based/statistical test suite (`TESTING_AND_VALIDATION_ARCHITECTURE.md §4`) without needing to mock a
database.

## 2. Internal layering within the engine (Task B's ten items, grouped)

```mermaid
graph TB
    subgraph L1["Layer 1 — Mathematical primitives"]
        RNG["RNG wrapper (PCG64 + SeedSequence streams)"]
        Dist["Probability distributions / sampling"]
        Stats["Descriptive statistics"]
    end
    subgraph L2["Layer 2 — Stochastic processes"]
        GBM["GBM (exact, Euler–Maruyama)"]
        Corr["Correlated multi-asset (Cholesky)"]
    end
    subgraph L3["Layer 3 — Domain models (consume Layer 1+2)"]
        Payoff["Derivative payoffs / Black–Scholes / Greeks"]
        Port["Portfolio aggregation"]
        RiskM["VaR / ES / drawdown"]
        Backt["Backtesting primitives"]
    end
    subgraph L4["Layer 4 — Simulation orchestration (still inside the engine boundary)"]
        Orchestrator["Multi-step run orchestration:<br/>builds a time grid, applies variance reduction,<br/>assembles the estimator result (mean/SE/CI)"]
    end

    L1 --> L2 --> L3
    L1 --> L3
    L2 --> L4
    L3 --> L4

    classDef proposed fill:#eef,stroke:#446,stroke-dasharray: 3 3;
    class RNG,Dist,Stats,GBM,Corr,Payoff,Port,RiskM,Backt,Orchestrator proposed;
```

| Layer | Contains | Existing today? |
|---|---|---|
| 1 — Mathematical primitives | `packages/quantlab_engine/random/generators.py` (exists, basic); distribution sampling (not yet built) | Partially (RNG only) |
| 2 — Stochastic processes | `packages/quantlab_engine/processes/gbm.py` (exists, **terminal-value only** — confirmed gap, Step 0.1 audit) | Partially |
| 3 — Domain models | `packages/quantlab_engine/pricing/payoff.py` (exists, basic), `risk/metrics.py` (exists, basic); portfolio and backtesting modules are README-only stubs | Partially |
| 4 — Simulation orchestration | Does not exist; `apps/api/app/services/simulation_service.py` is a `NotImplementedError` stub | Not implemented |

**Boundary between orchestration (Layer 4) and Application Services (outside the engine)**: Layer 4
orchestrates *one* run given a fully-specified, already-validated `SimulationSpec` (parameters, time grid,
seed, variance-reduction choice) and returns a typed result. It does **not** decide whether a user is allowed
to run it, does **not** persist the result, and does **not** know about job queues — those are Application
Services' job (§3).

## 3. Boundary between pure functions, orchestration, application services, API, and workers

| Concern | Lives in | Example |
|---|---|---|
| Pure mathematical function | Engine, Layers 1–3 | `simulate_gbm_terminal(spot, drift, vol, T, n, rng) -> ndarray` |
| Single-run orchestration | Engine, Layer 4 | Given a `SimulationSpec`, build the grid, call Layer 2/3 functions, compute SE/CI, return a `SimulationResult` |
| Use-case orchestration (authz, persistence, job submission) | Application Services | "Handle a user's request to run a simulation": validate the user owns the referenced dataset, check resource limits, submit to the JobRunner, persist the manifest |
| HTTP concerns | API (Routes/Schemas) | Parse the request body into a `SimulationSpec`-shaping DTO, map a `ValueError` from the engine into an HTTP 422 problem+json |
| Background execution | Job Runner / Worker | Calls Application Services' orchestration function inside a worker process/thread, reports status back |

This directly answers the task's required boundary split (pure functions / simulation orchestration /
application services / API endpoints / background workers) with a concrete ownership for each.

## 4. Numerical errors, invalid parameters, reproducibility, seeds, resource limits

- **Invalid parameters**: the engine raises `ValueError` (or a small set of named exceptions, e.g.
  `InvalidParameterError`) with a specific, parameter-naming message — never a silent clamp or a `NaN` result.
  This is already the existing pattern in `simulate_gbm_terminal`/`european_call_payoff`
  (`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md §5`) and this review recommends **keeping it**, extended
  consistently to every new function.
- **Numerical errors** (e.g., a near-singular correlation matrix in Cholesky decomposition): the engine
  surfaces a specific, named exception (`NonPositiveSemidefiniteError`) rather than letting a raw NumPy
  `LinAlgError` propagate unexplained — already anticipated in `docs/MATHEMATICAL_SPECIFICATION.md §3.4`
  ("the run fails with a diagnostic").
- **Reproducibility and seeds**: every stochastic engine function takes an explicit `numpy.random.Generator`
  argument — **the engine never creates its own default-seeded generator internally**. Application Services is
  responsible for generating (or accepting a user-supplied) seed, constructing the `Generator` (via
  `SeedSequence` for parallel-safe stream spawning, per ADR-012's reproducibility manifest requirement), and
  passing it in. This is the existing pattern (`create_rng(seed)` is already a separate function from
  `standard_normal(n, rng)`) and this review recommends it as a **hard rule**, not merely a convention, because
  it is what makes ADR-012's bit-identical reproduction guarantee possible at all.
- **Resource limits**: the engine itself does **not** enforce path-count/memory/time limits — that is an
  Application Services (or Job Runner submission-time) responsibility, checked **before** calling into the
  engine (`SIMULATION_EXECUTION_ARCHITECTURE.md §4`), so the engine stays a pure function library with no
  knowledge of "who is allowed to ask for how much."

## 5. What the engine may use (clarifying the "no I/O" rule's one necessary exception)

The engine may use Python's standard `logging` module for low-level diagnostic messages (e.g., a convergence
warning), but **never** for business-event logging (audit trail, user attribution) — that distinction matters
because the former is a pure-function-compatible side channel with no external dependency, while the latter
would require knowing about users/requests, which is explicitly outside the engine's concern (§1).

## 6. Versioning of mathematical models

Per `docs/MODEL_VALIDATION.md §1`, every model has a `validation_status`. This review adds the architectural
requirement that **enables** that: each engine function/model that is user-facing carries an explicit
`model_name` and `model_version` constant (e.g., `"exact_gbm_terminal", "1.0.0"`), referenced by
`ADR-012`'s run manifest — so a stored run's manifest can state exactly which version of which model produced
it, even after the engine's implementation changes later. This is a new, concrete requirement this review adds
(not previously specified at this level of detail in `docs/MATHEMATICAL_SPECIFICATION.md`), connecting directly
to Quality Requirement #6 ("testable and versioned mathematical models").

## 7. Testability (cross-reference)

Full detail in `TESTING_AND_VALIDATION_ARCHITECTURE.md §3`; the architectural point made here is narrower: the
independence boundary (§1) is *what makes* a mathematical-benchmark or property-based test suite possible
without spinning up a database or an HTTP server — the boundary is a testing-architecture enabler, not only a
code-cleanliness preference.
