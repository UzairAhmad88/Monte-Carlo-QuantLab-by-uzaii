# Phase 4 Implementation Summary — Monte Carlo Simulation Engine

All Phase 4 modules reside under `src/quantlab/engine/simulation/` (pure NumPy/SciPy, zero pandas/API/DB/provider dependencies; ADR-002 / ADR-014).

- **Step 4.1 (`config.py`)**: Immutable `SimulationConfig`, `MeasureLabel` (`"P"`, `"Q"`, `"unspecified"` — metadata only), strict validation, deterministic `to_dict()` / `from_dict()`.
- **Step 4.2 (`runner.py`)**: Chunked execution engine `run_simulation(config)` returning `SimulationResult(paths, manifest)`. Each chunk `i` receives `spawn_rngs(root_seed, n_chunks)[i]`. Exact path-wise replay requires matching `(root_seed, n_paths, chunk_size)`.
- **Step 4.3 (`adapters.py`)**: Thin `build_process_adapter()` delegating directly to Phase 3 `BrownianMotion`, `ArithmeticBrownianMotion`, `GeometricBrownianMotion`, and `OrnsteinUhlenbeckProcess` with zero duplicated math.
- **Step 4.4 (`correlated.py`)**: `simulate_correlated_normals` and `simulate_correlated_gbm` using Phase 3 `validate_symmetric_matrix` and jitter-free `cholesky_lower`. Strictly fails closed on asymmetric, non-unit-diagonal, singular PSD, or indefinite matrices.
- **Step 4.5 (`summary.py`)**: `summarize_terminal_values` reusing Phase 3 `engine.math.statistics`, returning `TerminalSummary` with `n_paths`, `mean`, `variance`, `std`, `min`, `max`, `q05`, `q50`, `q95`, `standard_error`, `confidence_level`, `ci_low`, `ci_high`, and explicit `ddof`.
- **Step 4.6 (`config.py`)**: `ReproducibilityManifest` (`schema_version="1.0"`, `bit_generator="PCG64"`, dependency/platform versions, canonical sorted JSON `to_json()` / `from_json()`). Follows proposed ADR-012 without introducing database persistence.
- **Step 4.7 (`test_simulation_engine.py`, `test_simulation_performance.py`)**: Deterministic, statistical, fail-closed, replay, and `tracemalloc` memory/runtime sanity tests.
