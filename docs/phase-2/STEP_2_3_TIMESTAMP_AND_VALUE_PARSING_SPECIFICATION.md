# Phase 2, Step 2.3 — Timestamp & Financial-Value Parsing Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Stage Boundary: Raw Strings Preserved in Stage 1/2
Because `CsvMarketDataProvider` operates at **ADR-016 Stage 1 → Stage 2**, raw CSV cell text is **preserved verbatim as `str`** (trimmed only? **NO** — keep exact cell text in `source_timestamp` and `payload` so audit/provenance never silently alters upstream formatting; whitespace-only checks occur in validation/normalization).

## 2. Timestamp Semantics
- **Verbatim `source_timestamp`:** exact string from the mapped `timestamp` column (e.g., `"2026-12-22"`, `"2026-12-22T15:00:00+05:00"`, `"2026-12-22T10:00:00Z"`).
- **No `ts_utc` computation in Step 2.3:** deferred to **Step 2.5** (`ohlcv.py` for full timestamps; `daily.py` for explicit date-only `1d` bars).
- **Declared `source_timezone`:** follows the approved 4-layer declaration hierarchy (`request/dataset > provider DataSource > Exchange > Instrument`); missing stays `None`. Embedded offsets/`Z` are observation-level info only, never declarations.
- **No frequency or daily-bar inference:** `frequency` and `bar_label_convention` must be explicitly provided.

## 3. Financial-Value & Decimal Parsing Contract (Stage 3/4 Prep)
- **In Step 2.3 (Acquisition):** OHLCV cell strings (including `"100.50"`, `"123.456789012345"`, `"1.25e2"`, `"NaN"`, `"Infinity"`, `"abc"`, `""`, `"-5"`, `"0"`, excessive-precision or overflow-length strings) are stored verbatim as `str` inside `RawBarRecord.payload` — **never** converted via Python `float()` (avoiding binary rounding loss and strict-JSON `NaN`/`Inf` rejection).
- **In Step 2.5 (Normalization):** Parsed strictly using `Decimal` (Step 2.1 `OhlcvObservation` contract); positive finite values accepted (including valid scientific notation like `"1.25e2"` → `Decimal("125")`), while zero/negative prices, `""`, `"NaN"`, `"Infinity"`, invalid strings, excessive precision beyond configured bounds, and decimal overflow are rejected/flagged without silent repair.

## 4. Nullable Volume & `volume_status` Contract
- **Case 1 — Column omitted + `declares_no_volume=True`:** `volume` stored as `None` (`declares_no_volume=True` in `source_metadata`) → Stage 3/4 maps to `VolumeStatus.DECLARED_NULL`.
- **Case 2 — Column present, empty cell `""`:** preserved verbatim as `""` → Stage 3/4 maps to `VolumeStatus.MISSING_UPSTREAM`.
- **Case 3 — Column present, explicit `"0"`:** preserved verbatim as `"0"` → Stage 3/4 maps to `VolumeStatus.ZERO`.
- **Case 4 — Column present, invalid content (e.g., `"abc"`, `"-1"`, `"NaN"`):** preserved verbatim as `str` → Stage 3/4 flags as invalid volume without filling or dropping.
- No silent filling of missing volume with `0`.
