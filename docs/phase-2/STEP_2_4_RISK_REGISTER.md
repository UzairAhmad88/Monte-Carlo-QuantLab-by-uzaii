# Phase 2, Step 2.4 — Risk Register

> **Status: `IMPLEMENTED & VERIFIED (2026-12-22) — ALL 8 MITIGATIONS IN PLACE`**

| ID | Risk | Severity | Mitigation |
|---|---|---|---|
| `S2.4-R-01` | Arithmetic drift confused with log-return drift | High | Explicit Option A formula with $-\tfrac{1}{2}\sigma^2\Delta t$ term + drift-moment unit test |
| `S2.4-R-02` | Synthetic data mistaken for real market observations | Critical | Immutable `is_synthetic=True`, `data_origin=SYNTHETIC`, `temporal_class=NOT_APPLICABLE`, `licence_status=NOT_REQUIRED`, explicit `synthetic_notice` |
| `S2.4-R-03` | Importing `quantlab.engine.processes.gbm` violates `.importlinter` `market_data_isolation` | High | Self-contained `numpy` implementation inside `synthetic_provider.py` |
| `S2.4-R-04` | Overflow/underflow with extreme `mu_annual`/`sigma_annual`/`n_bars` | High | Strict parameter bounds + post-generation `np.isfinite(x) & (x > 0)` check raising `MalformedResponseError` |
| `S2.4-R-05` | Uniform UTC timestamps mistaken for real PSX/OTC trading calendars | Medium | Explicit `calendar_policy="uniform_utc_no_exchange_calendar"` recorded in `source_metadata` |
| `S2.4-R-06` | Global NumPy RNG mutation breaks test isolation | Medium | Dedicated `Generator(PCG64(seed))` per request; zero `np.random.*` globals |
| `S2.4-R-07` | Synthetic provider drifts into duplicating Phase 3/4 Monte Carlo engine | Medium | Strictly single-path (`n_paths=1`) historical OHLCV fixture generation only |
| `S2.4-R-08` | Unbounded `n_bars` causes memory spike | Medium | Hard cap `n_bars <= 100_000` |
