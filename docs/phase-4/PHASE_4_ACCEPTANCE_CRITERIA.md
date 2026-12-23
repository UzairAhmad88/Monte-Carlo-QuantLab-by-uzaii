# Phase 4 Acceptance Criteria (Proposed Baseline)

| ID | Criterion | Verification Method |
|---|---|---|
| **P4-AC-01** | Immutable, validated `SimulationConfig` rejects invalid paths/grid/seed/chunk size | Unit tests |
| **P4-AC-02** | Zero global RNG state; explicit `Generator(PCG64)` + `SeedSequence.spawn` throughout | Code inspection + tests |
| **P4-AC-03** | Single-path and multi-path chunked execution reproduces bit-identically for same seed & chunk size | Determinism regression tests |
| **P4-AC-04** | Process adapters match Phase 3 BM/ABM/GBM/OU transitions identically | Parity tests |
| **P4-AC-05** | Correlated multivariate simulation validates symmetry & PD via Phase 3 `diagnose_matrix`/`cholesky_lower`, failing closed on non-PD (zero silent repair) | Unit + adversarial tests |
| **P4-AC-06** | Simulated empirical covariance/correlation matches target matrix within justified sampling error | Ensemble statistical tests |
| **P4-AC-07** | Simulation summary reports estimate, `SE`, `CI`, `n_paths`, and seed (no false precision) | Unit tests |
| **P4-AC-08** | Run manifest records config, seed, BitGenerator, time grid, Python/NumPy/SciPy versions and enables exact replay | Replay test |
| **P4-AC-09** | Memory/throughput benchmarks recorded on declared hardware for representative path counts | Benchmark report |
| **P4-AC-10** | Import-linter contracts remain `11/11` kept (zero API/DB/pandas deps inside `quantlab.engine.simulation`) | `lint-imports` |
| **P4-AC-11** | New/modified Phase 4 Python files pass Ruff with 0 findings; full backend suite passes | `ruff check`, `pytest -q` |
| **P4-AC-12** | No premature option pricing, portfolio optimization, VaR/ES, backtesting, DB, API, or UI code added | Scope review |
