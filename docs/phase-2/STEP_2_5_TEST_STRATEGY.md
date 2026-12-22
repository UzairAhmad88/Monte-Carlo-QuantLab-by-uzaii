# Phase 2, Step 2.5 — Test Strategy

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

Proposed test file (when authorized): `tests/unit/test_normalization_quality.py` (100% offline, zero DB/network/API).

## Coverage Matrix
1. **Decimal tests:** exact string conversion, integers, precision/scale/exponent limits, `NaN`/`sNaN`/`Infinity`, malformed strings, negative/zero prices, negative zero (volume only), huge strings, no silent rounding, precision & tick-size mismatch warnings.
2. **Volume tests:** positive, zero, omitted + `declares_no_volume=True` (`DECLARED_NULL`), empty cell (`MISSING_UPSTREAM`), invalid string (`CRITICAL`), synthetic `volume=None`.
3. **Timestamp & daily tests:** UTC, offset-aware, naive + explicit tz, naive without tz, mixed naive/aware, date-only via `daily.py` (`open`/`close`/`unconfirmed`), DST ambiguous/nonexistent rejection, invalid/overflow timestamps, duplicates, out-of-order, metadata conflicts, Phase 1 `ohlcv.py` unchanged.
4. **OHLCV geometry tests:** valid bar, `high < open`, `high < close`, `low > open`, `low > close`, `low > high`, non-positive, non-finite, no silent swap/repair.
5. **Quality, quarantine & eligibility tests:** exact vs. conflicting duplicates, interval gaps (synthetic vs. real), row-level quarantine vs. dataset-level rejection, warning-only issues, append-only revalidation, accurate counters, `issues_truncated` flag, all 5 analytical eligibility gates.
6. **Immutability & regression:** frozen DTOs, source attribution, version tags, `test_market_data.py` (unchanged), `test_schemas.py`, `test_provider_contracts.py`, `test_csv_provider.py`, `test_synthetic_provider.py`, `test_engine.py`, full backend (`304` + new), `lint-imports` (`11/11`).
