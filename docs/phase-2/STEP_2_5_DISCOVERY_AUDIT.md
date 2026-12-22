# Phase 2, Step 2.5 — Discovery Audit

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Existing Normalization & Test Baseline
- **`src/quantlab/market_data/normalization/ohlcv.py` (381 lines):** Strict Phase 1 `validate_ohlcv()` with fail-closed 5-category timestamp classifier (`TS_AWARE`, `TS_NAIVE`, `TS_DATE_ONLY`, `TS_NULL`, `TS_UNSUPPORTED`). Rejects bare dates, mixed naive/aware, missing `source_timezone` on naive timestamps, DST ambiguous/nonexistent local times, complex values, non-finite/negative volume, duplicates, out-of-order rows, non-positive prices, and `high`/`low` geometry errors by raising `ValueError`. **Must remain unchanged.**
- **`src/quantlab/market_data/normalization/__init__.py`:** Empty.
- **`tests/unit/test_market_data.py` (766 lines):** Thoroughly tests Phase 1 `validate_ohlcv()`.
- **Reusable Steps 2.1–2.4 components:**
  - `quantlab.schemas`: `OhlcvObservation`, `ValidationResult`, `DataQualityIssue`, `HistoricalTimeSeries`, `Dataset`, `Instrument`, `VolumeStatus`, `QualitySeverity`, `ValidationOutcome`, `BarLabelConvention`, `BarConventionStatus`, `Frequency`.
  - `quantlab.market_data.providers`: `HistoricalOhlcvAcquisitionResult`, `RawBarRecord`, `resolve_explicit_metadata()`, `check_production_entitlement()`, `ProviderError` hierarchy.
  - Producers: `CsvMarketDataProvider` (Step 2.3) and `SyntheticMarketDataProvider` (Step 2.4) both output immutable `HistoricalOhlcvAcquisitionResult`.
- **Import boundaries (`.importlinter` `market_data_isolation`):** Forbids `quantlab.api`, `quantlab.engine`, `quantlab.analytics`, web/DB/settings packages. Permits `quantlab.schemas` and stdlib (`decimal`, `datetime`, `zoneinfo`).

## 2. Gaps Addressed by Step 2.5
1. No `Decimal`-native parser preserving exact string precision without `float64` routing.
2. No separate `daily.py` normalization path for date-only `1d` bars (`ohlcv.py` intentionally rejects bare dates).
3. No service converting `HistoricalOhlcvAcquisitionResult` → immutable `OhlcvObservation` + append-only `ValidationResult` + immutable `DataQualityIssue[]`.
4. No per-row quarantine vs. dataset-level rejection engine (current `validate_ohlcv()` raises on first defect).
5. No analytical-eligibility evaluator combining all 5 required gates.
6. No instrument `price_precision` / `tick_size` alignment diagnostic.
