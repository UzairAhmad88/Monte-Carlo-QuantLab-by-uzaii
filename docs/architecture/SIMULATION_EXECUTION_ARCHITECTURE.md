# Simulation Execution Architecture

Extends ADR-009 (`docs/DECISIONS.md`: "JobRunner abstraction; defer Celery") with the detail this review's
Task D requires. No execution code exists today — `apps/api/app/services/simulation_service.py` is a single
`NotImplementedError` stub (confirmed, Step 0.1 audit).

## 1. Synchronous vs. asynchronous execution — the deciding rule

A request is executed **synchronously, within the HTTP request/response cycle, in a bounded worker thread with
a timeout**, if and only if it is below a configured small budget (e.g., a provisional threshold such as
≤10⁶ total path-steps — the exact number is a Phase 4 benchmarking output, not invented here, per this step's
instruction not to invent performance figures). Everything else becomes an asynchronous **job**. This
threshold-based rule, not a blanket "everything is async," is recommended because:
- Most of the MVP's interactive workflows (a single option price, a small simulation for the derivatives-
  learner persona, Workflow C in `docs/product/USER_WORKFLOWS.md`) are small enough that forcing them through
  a job-polling UI would hurt the very interactive feel the product needs (`docs/product/NON_FUNCTIONAL_
  REQUIREMENTS.md PRD-NFR-006`), without a performance benefit, since they would complete inside one HTTP
  round trip anyway.
- Larger requests (multi-asset portfolio simulation, a large path-fan for Workflow B/D) genuinely need
  cancellation, progress, and a response that does not hold an HTTP connection open for an unbounded time.

## 2. Job lifecycle (Diagram 5)

```mermaid
stateDiagram-v2
    [*] --> Submitted: Application Services validates spec + resource limits
    Submitted --> Queued: JobRunner.submit()
    Queued --> Running: worker picks up job
    Running --> Progressing: periodic progress update<br/>(e.g., % of paths completed)
    Progressing --> Running
    Running --> Completed: result computed + persisted
    Running --> Failed: exception in Engine or infra
    Running --> Cancelled: JobRunner.cancel() honored
    Queued --> Cancelled: cancelled before it started
    Completed --> [*]
    Failed --> [*]
    Cancelled --> [*]

    note right of Failed
        Failed is NEVER reported as Completed.
        Partial results are discarded, not shown
        as if finished (closes audit risk: a timed-out
        or crashed run must not look successful).
    end note
```

| State | API-visible as | Result persisted? |
|---|---|---|
| Submitted/Queued | `pending` | No |
| Running/Progressing | `running`, with a progress fraction | No (partial arrays are never exposed mid-run) |
| Completed | `completed` | Yes, immutable (ties to ADR-012) |
| Failed | `failed`, with an error category | No partial result; only the failure reason |
| Cancelled | `cancelled` | No |

## 3. Cancellation, progress, timeouts

- **Cancellation**: cooperative, checked at a bounded interval inside the engine's orchestration loop (Layer
  4, `QUANT_ENGINE_ARCHITECTURE.md §2`) — e.g., after every chunk of paths (§6) — so a cancel request takes
  effect within one chunk's duration, not instantly but boundedly.
- **Progress reporting**: the orchestration loop reports "paths completed / total" at the same chunk boundary
  used for cancellation checks and memory chunking (§6) — one mechanism serves three concerns (cancellation,
  progress, memory bounds), rather than three separate ones.
- **Timeouts**: a wall-clock timeout is enforced by the Job Runner around the whole job, independent of the
  engine's own cooperative cancellation — this is a defense-in-depth pairing: cooperative cancellation handles
  the normal case cheaply; the hard timeout handles a pathological case (e.g., an unexpected infinite loop)
  the cooperative check could never reach.

## 4. Resource limits (ties to `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-043`)

Checked by Application Services **before** calling `JobRunner.submit()`, never inside the engine (per
`QUANT_ENGINE_ARCHITECTURE.md §4`): a configured maximum of paths × steps × assets, a configured maximum
estimated memory footprint (computed from the request shape before execution, not measured after a failure),
and a per-user concurrent-job cap. An over-limit request is rejected with a clear reason **before** any compute
resource is allocated — never discovered via an out-of-memory crash or a timeout.

## 5. Failure recovery and retry policy

**Simulation jobs are not retried automatically.** This is a deliberate asymmetry with the market-data
adapters' retry policy (`docs/market-data/PROVIDER_ADAPTER_SPECIFICATION.md §7`, which does retry transient
provider errors): a simulation failure is almost always either a deterministic input problem (which retrying
cannot fix) or a resource/infra problem that a silent automatic retry could mask rather than surface. A failed
job is reported as `Failed` with its error category, and the user/caller decides whether to resubmit — this
keeps failure visible, consistent with `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md PRD-NFR-002` ("a failed
computation never silently returns a partial or stale result as if complete").

## 6. Large workloads and memory management

Large path counts are generated and consumed in **chunks** (e.g., process 50,000 paths at a time, accumulate
running sufficient statistics for the estimator — mean, sum of squares — rather than holding every path in
memory simultaneously), so memory scales with chunk size, not with total path count. This is the same chunk
boundary used for cancellation/progress (§3), kept as one mechanism rather than three. **This is a proposed
technique, not an implemented one** — no chunked estimator exists in the current engine
(`simulate_gbm_terminal` currently materializes the full array at once, fine at its current scale, but the
pattern this review recommends for Phase 4's path-based engine is chunked accumulation from the start, so it
does not need a later rewrite when path counts grow).

## 7. Result persistence

A completed job's result is persisted as an immutable run record (ADR-012): summary statistics (mean, SE, CI)
go to PostgreSQL directly (`DATABASE_AND_PERSISTENCE_ARCHITECTURE.md §3`); the full path array, if retained at
all, goes to file/artifact storage addressed by content hash, **not** as a large PostgreSQL column/row —
confirmed consistent with `docs/ARCHITECTURE.md §5`'s existing guidance ("large arrays belong in efficient
file/object storage, not ordinary relational rows").

## 8. Initial implementation recommendation and scaling trigger

**v1 (Phase 4, MVP)**: an in-process `ProcessPoolExecutor`-based runner, with job state (status, progress,
result reference) persisted in PostgreSQL so a job survives an API-process restart even though its *execution*
does not (a cold-start limitation accepted at this stage, not hidden: a restart during a running job marks it
`Failed`, per §5's "never silently present a partial result" rule, rather than attempting in-process execution
recovery).

**Scaling trigger to Celery+Redis (ADR-009's already-anticipated v2)**: measured evidence, not a calendar
date — specifically, when either (a) concurrent job load exceeds what a single API process's worker pool can
serve within the (eventually benchmarked) latency targets, or (b) true multi-machine horizontal scaling is
needed. This review does not pull that trigger now; no such evidence exists yet (`ARCHITECTURE_OVERVIEW.md
§2.3`).
