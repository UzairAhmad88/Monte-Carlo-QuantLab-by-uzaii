# Phase 2, Step 2.4 — Discovery Audit (Synthetic Market Data Provider)

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Repository Facts Verified
- **`src/quantlab/engine/processes/gbm.py` (11 lines):** `simulate_gbm_terminal(spot, drift, volatility, maturity, n_paths, rng) -> np.ndarray` — multi-path terminal distribution only; does **not** generate OHLCV paths or timestamps.
- **`src/quantlab/engine/random/generators.py` (10 lines):** Uses `numpy.random.Generator(PCG64(seed))`.
- **`tests/unit/test_engine.py` (21 lines):** Tests `create_rng(42)` reproducibility and `simulate_gbm_terminal` positivity/mean.
- **Import boundary (`.importlinter` `market_data_isolation`):** **Forbids `quantlab.market_data` from importing `quantlab.engine`!** Therefore Step 2.4 MUST use `numpy` (`Generator(PCG64(seed))`) directly inside `quantlab.market_data.providers.synthetic_provider` and must NOT import `quantlab.engine.processes.gbm` or `quantlab.engine.random.generators`.
- **Reusable foundation (Steps 2.1–2.3):**
  - `quantlab.schemas`: `DataOrigin.SYNTHETIC`, `TemporalClass.NOT_APPLICABLE`, `Frequency`, `BarLabelConvention`, `BarConventionStatus`, `LicenceStatus.NOT_REQUIRED`, `AvailabilityStatus.ENABLED`, `validate_classification_invariants()`.
  - `quantlab.market_data.providers.base`: `BaseDataProvider`, `ProviderCapabilities` (incl. `requires_request_attestation` & `commercial_redistribution_permitted`), `SymbolMapping`, `RawBarRecord`, `HistoricalOhlcvAcquisitionResult`, `check_production_entitlement()`, `serialize_canonical_json()`.
  - `quantlab.market_data.providers.errors`: `ProviderError` hierarchy (`MalformedResponseError`, `InvalidSourceMetadataError`, `EntitlementRestrictedError`, `UnsupportedFrequencyError`).
- **Existing synthetic provider code:** **0** implementations exist in `src/` or `tests/`.
- **Trading calendars:** **0** exchange calendar implementations exist yet (documented limitation; explicit `periods_per_year` parameter required).
- **New dependencies required:** None (`numpy` and `pydantic` already installed).

## 2. Boundary Between Synthetic Data Provider & Quant Engine
| Component | Purpose | Lives In |
|---|---|---|
| **Synthetic market-data provider (Step 2.4)** | Single-path reproducible OHLCV fixture generation with provenance & immutable `HistoricalOhlcvAcquisitionResult` | `quantlab.market_data.providers.synthetic_provider` |
| **Monte Carlo simulation engine (Phases 3–4)** | Multi-path stochastic simulation, option pricing, VaR/ES, scenario analysis | `quantlab.engine` |
