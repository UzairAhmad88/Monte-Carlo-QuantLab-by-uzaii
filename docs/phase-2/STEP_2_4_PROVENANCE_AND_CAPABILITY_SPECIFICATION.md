# Phase 2, Step 2.4 — Provenance, Classification & Capability Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Exact Classification & Entitlement (`ADR-003` / `ADR-008` / Step 2.2)
| Field | Value |
|---|---|
| `provider_code` | `"synthetic_gbm"` |
| `data_origin` | `DataOrigin.SYNTHETIC` |
| `temporal_class` | `TemporalClass.NOT_APPLICABLE` |
| `is_synthetic` | `True` *(immutable)* |
| `availability` | `AvailabilityStatus.ENABLED` |
| `licence_status` | `LicenceStatus.NOT_REQUIRED` *(never `CLEARED`, so real-market rights are never implied)* |

Verified against `check_production_entitlement()` ([base.py](file:///d:/Quants/Projects/monte-carlo-quantlab/src/quantlab/market_data/providers/base.py#L190-L241)): synthetic data passes **only** when `availability=ENABLED`, `licence_status=NOT_REQUIRED`, and `validate_classification_invariants(SYNTHETIC, NOT_APPLICABLE, True)` succeeds.

## 2. `ProviderCapabilities` Reported
- `provider_code = "synthetic_gbm"`
- `default_origin = DataOrigin.SYNTHETIC`
- `licence_status = LicenceStatus.NOT_REQUIRED`
- `supported_frequencies = frozenset({M1, M5, M15, H1, D1, W1})` (`MO1` excluded)
- `supported_markets = frozenset()`
- `supports_historical_fetch = False`
- `supports_file_upload = False`
- `supports_volume = False`
- `declares_no_volume = True`
- `requires_auth = False`
- `max_rows_per_request = 100_000`
- `requires_request_attestation = False`
- `commercial_redistribution_permitted = False` *(does not grant real-market-data redistribution rights)*

## 3. Provenance Metadata Recorded in `source_metadata`
All values strictly JSON-compatible and recursively frozen (`MappingProxyType`/`tuple`):
- `model_name = "gbm_half_normal_wick"`
- `model_version = "1.0.0"`
- `drift_convention = "arithmetic_annual"`
- `starting_price`, `mu_annual`, `sigma_annual`, `wick_vol_ratio`, `periods_per_year`, `n_bars`
- `seed`, `rng_algorithm = "PCG64"`, `numpy_version`
- `start_ts_utc` (ISO-8601 `Z`), `frequency`, `bar_label_convention`
- `calendar_policy = "uniform_utc_no_exchange_calendar"`
- `volume_policy = "omitted_declared_null"`
- `synthetic_notice = "Generated synthetic OHLCV data — NOT real market observations."`
- `canonical_instrument_id`, `canonical_symbol`
