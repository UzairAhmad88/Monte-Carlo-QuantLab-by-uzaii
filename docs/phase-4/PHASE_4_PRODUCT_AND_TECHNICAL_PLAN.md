# Phase 4 â€” Product & Technical Plan: Monte Carlo Simulation Engine

**Status:** **PROPOSED PLANNING BASELINE** (no Phase 4 code implemented)
**Prerequisite:** Phase 3 (`quantlab.engine.{math,random,processes}`) accepted & integrated.

---

## 1. Objective
Build a reproducible, memory-aware, mathematically validated Monte Carlo simulation engine on top of Phase 3 primitives â€” strictly independent of FastAPI, SQLAlchemy, market-data providers, and frontend components (ADR-002 / ADR-014).

## 2. Scope & Exclusions
- **In scope:** simulation configuration & run contracts, chunked execution engine, process adapters (BM, ABM, GBM, OU), correlated multivariate simulation using Phase 3 Cholesky/PSD checks, path/terminal statistics & MC standard errors/CIs, reproducibility run manifests (aligned with proposed ADR-012), validation & performance benchmarks.
- **Out of scope (deferred):** option pricing & Greeks (Phase 5), portfolio optimization (Phase 6), VaR/ES & stress testing (Phase 7), backtesting (Phase 8), REST APIs & job endpoints (Phase 9), UI dashboards (Phase 10), Celery/Redis/GPU/distributed execution (Phase 12 unless benchmark-justified).

## 3. Proposed Package Structure (All New Interfaces Are Proposed)
```text
src/quantlab/engine/simulation/    # PROPOSED Phase 4 package (pure NumPy/SciPy)
â”œâ”€â”€ __init__.py
â”œâ”€â”€ config.py          # Immutable SimulationConfig, RunMetadata, ReproducibilityManifest
â”œâ”€â”€ adapters.py        # Thin wrappers over Phase 3 BM / ABM / GBM / OU
â”œâ”€â”€ correlated.py      # Multivariate correlated driver using Phase 3 cholesky_lower
â”œâ”€â”€ runner.py          # Chunked execution orchestration & deterministic seed/chunk policy
â””â”€â”€ summary.py         # Path/terminal statistics, MC SE, CLT CIs (using Phase 3 math.statistics)
```

## 4. Implementation Sequence (Steps 4.0â€“4.7)

| Step | Name | Scope | Exit Gate |
|---|---|---|---|
| **4.0** | Planning & Architecture | This document + `PHASE_4_ACCEPTANCE_CRITERIA.md` | Owner approves baseline & proposed ADRs |
| **4.1** | Simulation Config & Run Contracts | `config.py` (paths, grid, model, explicit seed, chunk size, validation) | Immutable typed DTOs; invalid configs rejected |
| **4.2** | Simulation Execution Engine | `runner.py` (chunked allocation, memory budget, deterministic chunk seeding) | Chunked vs unchunked determinism verified |
| **4.3** | Process Adapters | `adapters.py` wrapping Phase 3 BM/ABM/GBM/OU | Exact parity with Phase 3 direct calls |
| **4.4** | Correlated Multivariate Simulation | `correlated.py` using `cholesky_lower` / `diagnose_matrix` | Fail-closed on non-PD; empirical corr matches target within $k\cdot\mathrm{SE}$ |
| **4.5** | Simulation Stats & CIs | `summary.py` (mean, var, quantiles, `SE = s/âˆšN`, two-sided CLT CI) | Never presents MC estimates as exact values |
| **4.6** | Reproducibility & Run Manifest | Serializable manifest (config, seed, BitGenerator, package versions, Python/NumPy) | Bit-identical replay from manifest (same env) |
| **4.7** | Validation & Performance Gate | Reference benchmarks, memory/throughput profile, Phase 4 closure audit | All Phase 4 acceptance criteria PASS |

## 5. Architecture & Reproducibility Principles
1. **Correctness before speed.** No silent matrix repair, jitter, or clipping.
2. **Explicit RNG ownership:** root seed + `SeedSequence.spawn` per chunk/asset stream; zero global RNG state.
3. **Chunking semantics:** deterministic child stream per chunk ensures identical results independent of worker count (under identical chunk size).
4. **Memory awareness:** preallocate or stream chunks to avoid unbounded allocations for large `n_paths * n_steps`.
5. **No false precision:** every MC estimate reports estimate, `SE`, `CI`, `n_paths`, and seed.

## 6. Key Risks & Proposed ADRs
- **Risks:** memory exhaustion on high-dim/long-horizon grids; chunk-size reproducibility drift; non-PD empirical correlation inputs; confusion between physical (`P`) and risk-neutral (`Q`) drift.
- **Proposed ADRs (owner approval required, none accepted here):**
  - Accept/finalize **ADR-012** (immutable run manifest schema).
  - New ADR for chunk-seed determinism contract and fail-closed PSD policy in correlated simulation.
  - New ADR for `P`/`Q` measure labeling on simulation configs.
