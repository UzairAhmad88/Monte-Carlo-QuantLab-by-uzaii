# Phase 4 Exit Criteria Checklist

| ID | Criterion | Status | Evidence |
|---|---|---|---|
| **P4-AC-01** | Immutable validated `SimulationConfig` rejects invalid paths/grid/seed/chunk/measure | **PASS** | `src/quantlab/engine/simulation/config.py`, `test_config_validation_and_measure_metadata` |
| **P4-AC-02** | Zero global RNG state; explicit `Generator(PCG64)` + `SeedSequence.spawn` | **PASS** | `runner.py`, `correlated.py`, `spawn_rngs` |
| **P4-AC-03** | Chunked execution reproduces bit-identically for same `(root_seed, n_paths, chunk_size)` | **PASS** | `test_chunked_reproducibility_and_manifest_replay` |
| **P4-AC-04** | Process adapters delegate directly to Phase 3 BM/ABM/GBM/OU | **PASS** | `adapters.py`, `test_chunked_reproducibility_and_manifest_replay` |
| **P4-AC-05** | Correlated simulation fails closed on non-PD, singular, asymmetric, non-unit-diag matrices | **PASS** | `correlated.py`, `test_correlated_simulation_matches_target_and_fails_closed` |
| **P4-AC-06** | Empirical correlation matches target within justified sampling tolerance | **PASS** | `test_correlated_simulation_matches_target_and_fails_closed` (`atol=0.02` / `0.03`) |
| **P4-AC-07** | `TerminalSummary` reports estimate, `SE`, CLT CI, `n_paths`, and `ddof` | **PASS** | `summary.py`, `test_terminal_summary_and_ci_coverage` |
| **P4-AC-08** | `ReproducibilityManifest` serializes deterministically and replays identically | **PASS** | `config.py`, `test_chunked_reproducibility_and_manifest_replay` |
| **P4-AC-09** | Memory & runtime sanity benchmark recorded for chunked workload | **PASS** | `test_simulation_performance.py` (`20,000 × 51`, `< 64 MiB` peak) |
| **P4-AC-10** | Import-linter contracts remain `11/11` kept | **PASS** | `lint-imports` |
| **P4-AC-11** | Phase 4 Python files pass Ruff; full backend suite passes | **PASS** | `ruff check`, `pytest -q` |
| **P4-AC-12** | No premature pricing, optimization, VaR/ES, backtesting, DB, API, or UI code | **PASS** | Scope limited to `src/quantlab/engine/simulation/` |
