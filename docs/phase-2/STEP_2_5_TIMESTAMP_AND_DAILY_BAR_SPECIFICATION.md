# Phase 2, Step 2.5 — Timestamp & Daily-Bar Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Metadata Precedence (Aligned With Accepted Step 2.2)
- `source_timezone` *(IANA declaration hierarchy only)*: `request/dataset > provider DataSource > Exchange > Instrument`. Embedded offsets and `Z` are **observation-level timestamp information**, NOT `source_timezone` declarations.
- `bar_label_convention`: `request/dataset > provider DataSource` *(no Exchange/Instrument fallback)*.
- `calendar_id`: `request/dataset > provider DataSource > Exchange > Instrument`.
- `frequency`: `request/dataset > provider DataSource` *(never inferred from row spacing)*.
- Conflicting explicit declarations fail loudly with `InvalidSourceMetadataError`. Missing `source_timezone` remains `None`.

## 2. Full-Timestamp Behavior Matrix
| Case | Behavior |
|---|---|
| UTC-aware (`Z` or `+00:00`) | Convert directly to UTC-aware `ts_utc`; preserve verbatim `source_timestamp` |
| Offset-aware (`+05:00`, `-04:00`) | Convert exact instant to UTC `ts_utc`; preserve verbatim `source_timestamp` |
| Naive + explicit valid IANA `source_timezone` | Localize via `zoneinfo.ZoneInfo`; reject ambiguous/nonexistent DST local times (`ambiguous="raise"`, `nonexistent="raise"` — never guess fold) |
| Naive + missing `source_timezone` (`None`) | **Never** assume UTC; record `MISSING_SOURCE_TIMEZONE` (`HIGH`/`CRITICAL`), `ts_utc=None`, `analytical_eligible=False` |
| Mixed naive and aware in one dataset | Record `MIXED_TIMEZONE_AWARENESS` (`CRITICAL`) — reject/quarantine |
| Invalid string / overflow / unsupported date | Record `INVALID_TIMESTAMP` (`CRITICAL`) |
| Duplicate UTC instants | Flag `DUPLICATE_TIMESTAMP` (never silently drop) |
| Out-of-order timestamps | Flag `OUT_OF_ORDER_TIMESTAMP` (`HIGH` → `quarantined`; never silently re-sort) |

## 3. Separate Daily Date-Only Path (`daily.py`)
- Phase 1 `ohlcv.py::validate_ohlcv()` **remains unchanged** and continues rejecting bare dates.
- `normalize_daily_date_only_bars()` requires all four explicit inputs: `frequency == "1d"`, `calendar_id`, valid IANA `source_timezone`, and `bar_label_convention` (`open` | `close` | `unconfirmed`).
- Always preserves verbatim `source_timestamp` and `session_date` (`datetime.date`).
- When `bar_label_convention == "unconfirmed"` (or no approved calendar session time exists): stores `ts_utc = None`, sets `bar_convention_status = UNCONFIRMED`, and sets `analytical_eligible = False` — **never** invents midnight or session open/close times.
- Step 2.4 synthetic bars carry explicit `source_timezone="UTC"`, `bar_label_convention=OPEN`, and `calendar_policy="uniform_utc_no_exchange_calendar"`.
