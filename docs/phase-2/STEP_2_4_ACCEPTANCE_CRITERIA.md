# Phase 2, Step 2.4 — Acceptance Criteria

> **Status: `IMPLEMENTED & VERIFIED (2026-12-22) — AWAITING OWNER ACCEPTANCE`**
> *(All 10 criteria evaluated against actual implementation and test output.)*

| ID | Category | Requirement | Verification | Expected Outcome | Status |
|---|---|---|---|---|---|
| `S2.4-AC-01` | GBM math | Exact Option A arithmetic-drift discrete step $\ln(C_t/C_{t-1}) = (\mu - \tfrac{1}{2}\sigma^2)\Delta t + \sigma\sqrt{\Delta t}\,Z_t$ with $O_1=S_0$, $O_t=C_{t-1}$ | `test_exact_option_a_arithmetic_drift_and_independent_half_normal_wicks`, `test_zero_volatility_deterministic_path_and_zero_wicks` | Drift & zero-vol exact match | **PASS** |
| `S2.4-AC-02` | OHLC & wicks | Independent half-normal multiplicative wicks (default `0.25`); $L_t > 0$, $H_t \ge \max(O_t,C_t)$, $L_t \le \min(O_t,C_t)$ | `test_exact_option_a_arithmetic_drift_and_independent_half_normal_wicks`, `test_zero_volatility_deterministic_path_and_zero_wicks` | Zero OHLC geometry violations | **PASS** |
| `S2.4-AC-03` | Reproducibility | Explicit `seed` drives isolated `Generator(PCG64(seed))`; zero global RNG state | `test_reproducibility_and_global_rng_isolation` | Identical seed → identical output | **PASS** |
| `S2.4-AC-04` | Numerical safety | Non-finite, overflow, underflow (`<= 0`), or out-of-range params fail loudly (`ValidationError` / `MalformedResponseError`) | `test_invalid_request_parameters_rejected`, `test_overflow_raises_malformed_response_without_clipping`, `test_underflow_raises_malformed_response_without_clipping` | Zero silent clipping/repair | **PASS** |
| `S2.4-AC-05` | Classification & entitlement | `SYNTHETIC`, `NOT_APPLICABLE`, `is_synthetic=True`, `LicenceStatus.NOT_REQUIRED`, `AvailabilityStatus.ENABLED`; passes `check_production_entitlement()` | `test_classification_entitlement_and_capabilities` | Never uses `CLEARED`; never relabelled real | **PASS** |
| `S2.4-AC-06` | Provenance | `source_metadata` records model, version, drift convention, all params, `seed`, `PCG64`, `numpy_version`, `calendar_policy`, `volume_policy`, `synthetic_notice` | `test_classification_entitlement_and_capabilities`, `test_immutability_and_json_safe_serialization` | Frozen JSON-safe metadata complete | **PASS** |
| `S2.4-AC-07` | Timestamps & frequencies | Uniform UTC `Z` bar-open stepping for `1m`/`5m`/`15m`/`1h`/`1d`/`1w`; `1mo` raises `UnsupportedFrequencyError`; naive `start_ts_utc` rejected | `test_supported_frequencies_uniform_utc_bar_open` (6 cases), `test_monthly_frequency_rejected_with_unsupported_frequency_error` | No invented exchange calendar | **PASS** |
| `S2.4-AC-08` | Capabilities & contract | Implements `BaseDataProvider` (not `HistoricalBarFetcher`); `supports_historical_fetch=False`, `commercial_redistribution_permitted=False`, `declares_no_volume=True` | `test_classification_entitlement_and_capabilities` | Accurate runtime capabilities | **PASS** |
| `S2.4-AC-09` | Boundaries & isolation | Zero `market_data → engine` import; `11/11` `.importlinter` contracts kept; zero DB/API/network/filesystem calls | `lint-imports` (`72` files, `134` deps) | `11 kept, 0 broken` | **PASS** |
| `S2.4-AC-10` | Regression | All `260` existing tests + `44` new Step 2.4 tests pass; zero dependency/lockfile changes | `pytest -q`: `304 passed, 2 warnings in 7.22s`; lockfile SHA-256 unchanged | `0` failures; lockfiles unchanged | **PASS** |
