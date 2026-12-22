# Phase 2, Step 2.4 — Architecture Design

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Interface Choice: `SyntheticMarketDataProvider(BaseDataProvider)`
- Implements **`BaseDataProvider`** (**NOT** `HistoricalBarFetcher`), mirroring Step 2.3 `CsvMarketDataProvider`.
- **Rationale:** Synthetic fixture generation takes model/RNG parameters (`starting_price`, `mu_annual`, `sigma_annual`, `n_bars`, `seed`, `periods_per_year`, `wick_vol_ratio`), not a remote provider time-window query.
- **Proposed public method signature:**
  ```python
  def generate_ohlcv(
      self,
      request: SyntheticGenerationRequest,
  ) -> HistoricalOhlcvAcquisitionResult: ...
  ```

## 2. Clean Internal Separation (Single Module, Pure Functions)
1. **Parameter DTO (`SyntheticGenerationRequest`, frozen Pydantic v2):** Validates all bounds, finiteness, UTC-aware `start_ts_utc`, explicit `frequency`, `periods_per_year`, `seed`, and `bar_label_convention`.
2. **RNG creation:** Independent `np.random.Generator(np.random.PCG64(seed))` per call — zero global NumPy random state.
3. **GBM path generation:** Exact discrete-time arithmetic-drift step equation (`Option A`).
4. **OHLCV bar construction:** Independent half-normal multiplicative upper/lower wicks (default `wick_vol_ratio = 0.25`); volume policy explicit (omitted/`None` by default with `declares_no_volume=True` — see Owner Decisions).
5. **Timestamp generation:** Deterministic UTC timestamps (`Z` suffix) per explicit `frequency` and bar-label convention (no invented exchange calendar).
6. **Raw-record & provenance construction:** Deeply immutable `RawBarRecord` objects (stringified numeric values, verbatim `source_timestamp`) + `source_metadata` capturing exact model, version, parameters, seed, bit generator, `periods_per_year`, and NumPy version.
7. **Acquisition result:** Standard `HistoricalOhlcvAcquisitionResult` (`data_origin=SYNTHETIC`, `temporal_class=NOT_APPLICABLE`, `is_synthetic=True`).
8. **Downstream boundary:** Normalization, `Decimal` parsing, and quality validation stay strictly in **Step 2.5** (`ADR-016`).

## 3. Proposed Files (Zero New Dependencies)
- `src/quantlab/market_data/providers/synthetic_provider.py` *(new in Step 2.4 implementation)*
- `src/quantlab/market_data/providers/__init__.py` *(export new public symbols)*
- `tests/unit/test_synthetic_provider.py` *(new)*
