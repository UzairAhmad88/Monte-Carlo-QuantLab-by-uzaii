# Phase 2, Step 2.5 — Security & Resource Limits

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

| Limit | Proposed Default | Behavior When Exceeded |
|---|---:|---|
| `max_observations` | `100_000` (hard cap `500_000`) | Reject before allocation (`MalformedResponseError`) |
| `max_numeric_string_length` | `64` chars | Record `DECIMAL_OVERFLOW` (`CRITICAL`) without invoking slow decimal parse |
| `max_timestamp_string_length` | `64` chars | Record `INVALID_TIMESTAMP` (`CRITICAL`) |
| `max_issues_recorded` | `10_000` | Stop appending detail rows, **explicitly set `issues_truncated=True`** and keep accurate total counts (never silently truncate!) |
| `Decimal` precision / scale / exponent | `28` sig digits / `18` scale / `[-18, +18]` | Record `DECIMAL_OVERFLOW` (`CRITICAL`) |

- **No network, DB, filesystem, or `eval`/`exec` access.**
- **Truncated `raw_value`:** Cap `DataQualityIssue.raw_value` at `128` chars to avoid echoing huge cells into error reports.
- **Synchronous execution only** (no premature async/Celery orchestration).
