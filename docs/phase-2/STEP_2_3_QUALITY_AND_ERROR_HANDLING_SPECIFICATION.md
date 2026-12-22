# Phase 2, Step 2.3 — Data-Quality & Error-Handling Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Stage 1/2 Fail-Fast Errors vs. Stage 4 Quality Issues
| Condition | Stage | Exact Behavior |
|---|---|---|
| Empty file / header-only file (0 data rows) | Stage 1 | Fail with non-retryable `MalformedResponseError` (`"CSV contains no data rows"`) |
| Binary file / null byte / invalid UTF-8 | Stage 1 | Fail with non-retryable `MalformedResponseError` |
| Exceeds `max_file_bytes` or `max_rows` | Stage 1 | Fail with non-retryable `MalformedResponseError` (actionable limit message) |
| Unsupported delimiter / malformed CSV quoting | Stage 1 | Fail with non-retryable `MalformedResponseError` |
| Missing/duplicate normalized header or unmapped required column | Stage 1 | Fail with non-retryable `MalformedResponseError` |
| Row column count != header column count | Stage 1 | Fail with non-retryable `MalformedResponseError` (includes exact `source_row_number`) |
| Empty `source_timestamp` cell in a row | Stage 1 | Fail with non-retryable `MalformedResponseError` (`RawBarRecord.source_timestamp` requires `min_length=1`) |
| Missing or invalid `rights_attestation` | Stage 1 | Fail with non-retryable `EntitlementRestrictedError` |
| Conflicting explicit metadata (`source_timezone`, `bar_label_convention`, `calendar_id`, `frequency`) | Stage 1 | Fail with non-retryable `InvalidSourceMetadataError` |
| Invalid numeric cell (`"abc"`, `"NaN"`), negative/zero price, malformed date | Stage 1 → Stage 3/4 | **Preserve raw string untouched** in `RawBarRecord.payload`; Stage 4 records `DataQualityIssue` and quarantines/rejects |
| Questionable OHLCV geometry (`high < low`) | Stage 1 → Stage 4 | **Preserve raw record untouched**; Stage 4 quarantines/rejects |
| Duplicate rows / duplicate timestamps / out-of-order timestamps | Stage 1 → Stage 4 | **Preserve exact incoming order & `source_row_number`**; Stage 4 flags `HIGH`/`CRITICAL` |
| Formula-prefixed cells (`=`, `+`, `-`, `@`, `\t`, `\r`) | Stage 1 → Stage 3/4 | **Preserve raw string unchanged** (never executed/evaluated); Stage 4 flags invalid mapped numeric values; neutralization is an export-layer responsibility |
| Unmapped columns | Stage 1 → Stage 2 | **Preserve all unmapped columns verbatim** in `RawBarRecord.payload` alongside original header row in `source_metadata` |
| Missing optional `volume` cell (`""`) | Stage 1 → Stage 3/4 | **Preserve raw `""` (or `None` if `declares_no_volume=True`)**; Stage 3/4 assigns explicit `volume_status` |

## 2. No Silent Repair Guarantee
`CsvMarketDataProvider` MUST NEVER:
- Sort rows by timestamp.
- Deduplicate rows or timestamps.
- Fill missing OHLCV cells with previous/interpolated/zero values.
- Coerce malformed numeric strings to `None` or `0`.
- Drop rows that look financially invalid.
- Invent `source_timezone="UTC"`, `frequency="1d"`, or `temporal_class="historical"`.
