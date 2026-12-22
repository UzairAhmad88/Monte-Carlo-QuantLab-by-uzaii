# Phase 2, Step 2.4 — Test Strategy

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

Expected test file (when authorized): `tests/unit/test_synthetic_provider.py` (100% offline, zero DB/network/API).

## Test Matrix
1. **Mathematical tests:** Exact arithmetic-drift vs. log-return drift check (`E[log(C_t/C_{t-1})] ≈ (mu - 0.5*sigma^2)*dt`, `E[C_t/C_{t-1}] ≈ exp(mu*dt)` over large sample); zero-volatility exact exponential path $C_t = S_0 e^{\mu t \Delta t}$ with zero wicks; `high >= max(open, close)`, `low <= min(open, close)`, `low > 0` for every bar; half-normal wick ratio behavior (`wick_vol_ratio=0` vs `0.25` vs `1.0`).
2. **Reproducibility tests:** Identical seed + inputs → identical bars & identical `serialize_canonical_json`; different seeds → distinct paths; independent calls do not share/perturb global `np.random` state; `rng_algorithm="PCG64"` and `numpy_version` recorded.
3. **Contract, classification & entitlement tests:** `isinstance(provider, BaseDataProvider)` and `not isinstance(provider, HistoricalBarFetcher)`; `data_origin=SYNTHETIC`, `temporal_class=NOT_APPLICABLE`, `is_synthetic=True`, `licence_status=NOT_REQUIRED`; `check_production_entitlement` passes; `commercial_redistribution_permitted=False`; frozen DTO mutation rejected (`TypeError`/`ValidationError`).
4. **Timestamp & convention tests:** `1m`, `5m`, `15m`, `1h`, `1d`, `1w` exact uniform UTC stepping (`Z` suffix); `MO1` rejected with `UnsupportedFrequencyError`; naive/non-UTC `start_ts_utc` rejected; `bar_label_convention` preserved (`open`/`close`/`unconfirmed`); `calendar_policy="uniform_utc_no_exchange_calendar"` recorded.
5. **Numerical & resource boundary tests:** `starting_price <= 0`, `sigma_annual < 0`, `sigma_annual > 5`, `mu_annual` out of `[-10, 10]`, `wick_vol_ratio` out of `[0, 2]`, `n_bars=0`, `n_bars=100_001`, `NaN`/`Inf`, `bool` seed, overflow/underflow triggering `MalformedResponseError` (no silent clipping).
6. **Regression:** Existing GBM tests (`test_engine.py`), Step 2.1 (`50`), Step 2.2 (`38`), Step 2.3 (`32`), full backend (`260` + new), and `lint-imports` (`11/11`, zero `market_data → engine` import).
