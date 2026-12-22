# Phase 2, Step 2.2 — Error Handling & Retry Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Base Error Class
```python
class ProviderError(Exception):
    error_code: str
    provider_code: str | None
    retryable: bool
    message: str          # safe, secret-free diagnostic summary
    details: dict[str, object]  # sanitized metadata only
```

## 2. Typed Error Matrix
| Exception Class | `error_code` | Retryable? | Backoff Policy | Typical Trigger |
|---|---|---|---|---|
| `AuthenticationError` | `AUTH_FAILED` | **No** | None | Invalid/missing/expired API credentials |
| `EntitlementRestrictedError` | `ENTITLEMENT_RESTRICTED` | **No** | None | Provider is `internal_only` or `pending` licence (`ADR-008`), or account lacks entitlement |
| `UnsupportedInstrumentError` | `UNSUPPORTED_INSTRUMENT` | **No** | None | Unmapped symbol or symbol unavailable on provider |
| `UnsupportedFrequencyError` | `UNSUPPORTED_FREQUENCY` | **No** | None | Requested `Frequency` not in `supported_frequencies` |
| `InvalidSourceMetadataError` | `INVALID_SOURCE_METADATA` | **No** | None | Missing/conflicting timezone, bar-label convention, or invalid `data_origin`/`temporal_class` |
| `MalformedResponseError` | `MALFORMED_RESPONSE` | **No** | None | Unparseable response envelope, non-mapping row, non-JSON-serializable payload value, or record missing required raw timestamp/index *(structurally representable records with invalid financial values or questionable OHLCV geometry are NOT `MalformedResponseError` — they are preserved for Stage 4 validation)* |
| `DataUnavailableError` | `DATA_UNAVAILABLE` | **No** | None | Valid request for which provider explicitly confirms no observations exist for the requested window (e.g., holiday/pre-listing/empty window) — NOT a transient outage. *(If an upstream failure is temporary or ambiguous, raise `ProviderUnavailableError` instead so retries remain honest.)* |
| `RateLimitError` | `RATE_LIMITED` | **Yes** | Exponential + jitter; respect `retry_after_seconds` if provided | HTTP `429` / vendor quota exceeded |
| `NetworkTimeoutError` | `NETWORK_TIMEOUT` | **Yes** | Exponential + jitter (bounded max attempts) | Connect/read timeout |
| `ProviderUnavailableError` | `PROVIDER_UNAVAILABLE` | **Yes** | Exponential + jitter (bounded max attempts) | HTTP `5xx` / temporary upstream outage |

## 3. Security & Determinism Rules
1. **No secret leakage:** Exception messages and `details` must never contain API keys, passwords, tokens, raw `Authorization` headers, or full authenticated URLs.
2. **Deterministic classification:** Every unexpected upstream error must be wrapped in a typed `ProviderError` subclass (defaulting to non-retryable `MalformedResponseError` or retryable `ProviderUnavailableError` only when explicitly known to be transient).
3. **Bounded retries:** Retry execution belongs to the caller/orchestrator (not hidden infinite loops inside adapters), honoring explicit `max_attempts` and `retry_after_seconds`.
4. **No silent fallback:** On `EntitlementRestrictedError`, `DataUnavailableError`, or any failure, never silently fall back to synthetic data, mock bars, or another provider.
