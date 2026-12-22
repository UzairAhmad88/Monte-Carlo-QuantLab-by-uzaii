# Phase 2, Step 2.5 — Normalization Architecture

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Position in `ADR-016` Six-Stage Pipeline
Step 2.5 owns **Stage 3 (Normalization)** and **Stage 4 (Data-Quality Validation)** — completely provider-independent, zero DB/API/engine imports:
```mermaid
flowchart LR
    ACQ["HistoricalOhlcvAcquisitionResult<br/>(Steps 2.2–2.4)"] --> NUM["decimal_parser.py<br/>(Exact Decimal + VolumeStatus)"]
    ACQ --> TS["timestamps.py & daily.py<br/>(UTC instant / session_date)"]
    NUM --> NORM["normalizer.py<br/>(Stage 3: OhlcvObservation candidates)"]
    TS --> NORM
    NORM --> VAL["quality_validator.py<br/>(Stage 4: Geometry, Dupes, Order, Gaps, Precision)"]
    VAL --> OUT["NormalizationAndValidationReport<br/>(observations, ValidationResult, DataQualityIssue[], decisions)"]
```

## 2. Nine Distinct Concepts Kept Separate
1. Original source representation (`RawBarRecord.payload["columns"]` / raw `str`).
2. Parsed raw values.
3. Canonical `Decimal` values.
4. Original verbatim `source_timestamp`.
5. Normalized UTC instant `ts_utc` (`None` when unconfirmed daily date-only).
6. Daily-bar session semantics (`session_date`, `bar_label_convention`, `bar_convention_status`, `calendar_id`).
7. Structural validity (parseable, finite, positive, schema-representable).
8. Financial OHLCV geometry validity (`low <= min(open, close)`, `high >= max(open, close)`).
9. Analytical eligibility (5-gate evaluation — never collapsed into schema validity).

## 3. Proposed Package Layout (`src/quantlab/market_data/normalization/`)
- `ohlcv.py` — **UNCHANGED** (existing strict Phase 1 `validate_ohlcv()`).
- `decimal_parser.py` *(new)* — exact `Decimal` parsing, scale/exponent guards, `VolumeStatus` classification.
- `timestamps.py` *(new)* — full-timestamp parsing, IANA localization, DST strictness, metadata precedence.
- `daily.py` *(new)* — separate `normalize_daily_date_only_bars()` for `frequency == "1d"` date-only inputs.
- `quality_validator.py` *(new)* — geometry, duplicate, ordering, gap, precision/tick checks, `DataQualityIssue` generation, row/dataset decisioning.
- `service.py` *(new)* — orchestrates Stage 3 → Stage 4 from `HistoricalOhlcvAcquisitionResult` → immutable `NormalizationAndValidationReport` + append-only `ValidationResult` + analytical-eligibility helper.
- `__init__.py` — clean public exports.
