# Phase 2, Step 2.5 — OHLCV & Data-Quality Rules

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Rule Catalog
| `rule_code` | Severity (Default) | Condition |
|---|---|---|
| `INVALID_NUMERIC` | `CRITICAL` | Unparseable OHLC/volume string, `NaN`, `Infinity`, complex |
| `DECIMAL_OVERFLOW` | `CRITICAL` | Exceeds max digits/scale/exponent or numeric string length |
| `NON_POSITIVE_PRICE` | `CRITICAL` | `open`, `high`, `low`, or `close <= 0` |
| `MISSING_OHLC_PRICE` | `CRITICAL` | Required OHLC cell empty or null |
| `INVALID_VOLUME` | `CRITICAL` | Negative, non-finite, or unparseable volume |
| `MISSING_VOLUME_UPSTREAM` | `MEDIUM` | Volume column present, cell empty, not declared absent |
| `ZERO_VOLUME_BAR` | `LOW` | Explicit `0` volume (informational/low check) |
| `OHLC_HIGH_BELOW_BODY` | `HIGH` | `high < max(open, close)` |
| `OHLC_LOW_ABOVE_BODY` | `HIGH` | `low > min(open, close)` |
| `OHLC_LOW_ABOVE_HIGH` | `CRITICAL` | `low > high` |
| `INVALID_TIMESTAMP` | `CRITICAL` | Unparseable/overflow timestamp |
| `MISSING_SOURCE_TIMEZONE` | `HIGH` | Naive timestamp with no declared `source_timezone` |
| `MIXED_TIMEZONE_AWARENESS` | `CRITICAL` | Both naive and aware timestamps in same dataset |
| `DST_AMBIGUOUS_OR_NONEXISTENT` | `HIGH` | Ambiguous fold or nonexistent local DST wall-clock time |
| `UNCONFIRMED_DAILY_CONVENTION` | `HIGH` | Daily bar with `bar_label_convention=UNCONFIRMED` (blocks eligibility) |
| `DUPLICATE_TIMESTAMP` | `HIGH` / `CRITICAL` | Exact duplicate (`HIGH`) vs. conflicting OHLCV values at same timestamp (`CRITICAL`) |
| `OUT_OF_ORDER_TIMESTAMP` | `HIGH` | Non-monotonic timestamp relative to prior `source_row_number` (never re-sorted) |
| `INTERVAL_GAP` | `INFORMATIONAL` / `LOW` | Gap on fixed-interval synthetic series; **never** assumed a defect on real market data without an approved exchange calendar |
| `PRECISION_MISMATCH` | `LOW` | More fractional digits than `instrument.price_precision` |
| `TICK_SIZE_MISMATCH` | `LOW` | Price not an exact multiple of `instrument.tick_size` |

## 2. Geometry Principle
Step 2.1's `OhlcvObservation` intentionally permits structurally representable positive finite bars with questionable geometry (`high < low`). Step 2.5 evaluates and classifies those violations **without silently swapping high and low or repairing any bar**.
