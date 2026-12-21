# Provider Adapter Specification (Contract Only — Not Implemented)

Per this step's restrictions, this is a **proposed contract**, not code. It extends the existing abstract
interface already in the repository (`packages/market_data/providers/base.py`, confirmed in
`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md §6` to have **zero concrete implementations**), which today
only defines `fetch_ohlcv(provider_symbol, start, end, interval) -> pd.DataFrame` with untyped `str` dates and
a free-form `interval` string — both addressed below.

## 1. Design goal

**The quantitative engine (`packages/quantlab_engine`) must never see a provider-specific response shape.** It
consumes only the canonical model (`docs/market-data/CANONICAL_DATA_MODEL.md §1`), already validated
(`DATA_QUALITY_SPECIFICATION.md §3`: `data_status = valid`) and entitlement-checked
(`LICENSING_AND_COMMERCIAL_RIGHTS.md §3`: `availability = enabled` for the requesting account). A future PSX or
XAUUSD adapter is therefore introduced by implementing this contract alone — **no change to the simulation
engine, the statistics package, or any downstream consumer is required**, which is the explicit requirement
this task set out.

## 2. Operations

| Operation | Purpose |
|---|---|
| `get_supported_instruments()` | Returns the set of `provider_symbol`s this adapter can serve, with enough metadata to map them onto the platform's own instrument registry |
| `get_historical_ohlcv(request)` | The core data-retrieval operation |
| `get_latest_quote(provider_symbol)` *(optional capability)* | Where a provider supports a cheap "latest price" call distinct from a full historical fetch; **not all providers need to implement this** — see §5 |
| `get_provider_metadata()` | Static facts about the provider: name, supported frequencies, rate-limit parameters, whether it requires authentication, its licence/data-kind defaults |
| `check_provider_health()` | A cheap, side-effect-free call (e.g., a documented lightweight endpoint, or a cached last-success timestamp) used for freshness monitoring and failure isolation (`docs/REQUIREMENTS.md FR-MD-09/10`) — **never** a full historical fetch used merely to "check if it's up" |

## 3. Request schema — `HistoricalOhlcvRequest`

| Field | Type | Notes |
|---|---|---|
| `provider_symbol` | str | The provider's own symbol, already resolved from the platform's instrument registry — the adapter is never responsible for symbol resolution itself |
| `start` | typed UTC datetime (not a bare `str`) | Closing the current interface's untyped-date weakness (`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md §6`) |
| `end` | typed UTC datetime | |
| `frequency` | enum (ties to `docs/market-data/CANONICAL_DATA_MODEL.md §1`'s `frequency` field, which in turn is compatible with Binance's documented interval set, `docs/market-data/PROVIDER_RESEARCH.md §A.1`) — **never** a free-form string, closing the current interface's second untyped weakness | |
| `max_rows` | int, optional | Caller-side guard against an unexpectedly large response, independent of whatever pagination the provider itself requires |

## 4. Response schema — `HistoricalOhlcvResponse`

| Field | Type | Notes |
|---|---|---|
| `bars` | list of provider-native rows, **not yet** the canonical model | The adapter's output is normalized **outside** the adapter, by a separate normalization step (`docs/ARCHITECTURE.md §1`'s module boundary: `market_data` adapters never write to the DB and are not solely responsible for the canonical shape either — normalization is its own step, so one normalization implementation serves every adapter rather than each adapter reimplementing it) |
| `provider_request_metadata` | dict | Whatever the provider itself reports (e.g., actual rows returned vs. requested, a provider-side request id) — kept for `source_dataset_id` traceability (`CANONICAL_DATA_MODEL.md §1`) |
| `capability_notes` | list of str | e.g., "this provider does not supply volume for this instrument" — lets the normalization step make an informed null-vs-missing decision (`DATA_QUALITY_SPECIFICATION.md §4`) rather than guessing |

## 5. Capabilities declaration (not every provider supports every operation)

`get_provider_metadata()` must declare which optional operations (`get_latest_quote`, specific frequencies,
etc.) this adapter actually supports. **Calling an unsupported operation raises a specific, typed
`UnsupportedOperationError`, never a generic exception and never a silent no-op** — a caller (e.g., a freshness
monitor) must be able to distinguish "this provider doesn't do that" from "that call failed."

## 6. Error categories

| Category | Meaning | Caller-visible behavior |
|---|---|---|
| `AuthenticationError` | Credentials missing/invalid/expired | Surfaced immediately; never silently retried, since retrying won't fix bad credentials |
| `RateLimitError` | Provider signaled a rate limit (e.g., Binance's documented `429`, `docs/market-data/PROVIDER_RESEARCH.md §A.2`) | Triggers the retry/backoff policy (§7); if retries are exhausted, surfaced as a distinct error, not conflated with a generic failure |
| `TransientProviderError` | A 5xx-class or network-level failure, presumed temporary | Retried per §7 |
| `InvalidRequestError` | The request itself is malformed for this provider (e.g., an unsupported frequency) | Never retried — retrying an invalid request wastes rate-limit budget for no benefit |
| `UnsupportedOperationError` | Per §5 | Never retried |
| `DataUnavailableError` | The provider is healthy and the request was valid, but no data exists for the requested range (e.g., before an instrument's listing date) | Distinct from an error — an empty, successfully-fetched result, not a failure, so it must not trigger retry/backoff logic |

## 7. Retry, rate-limit, and timeout behavior

- **Retry** applies only to `RateLimitError` and `TransientProviderError`, with exponential backoff and a
  capped number of attempts — never to `AuthenticationError`, `InvalidRequestError`, or
  `UnsupportedOperationError` (§6), which are deterministic failures that retrying cannot fix.
- **Rate-limit awareness is provider-specific**, declared via `get_provider_metadata()` (e.g., Binance's
  documented IP-based weighting, `PROVIDER_RESEARCH.md §A.2`) rather than hard-coded in a shared retry utility —
  the shared utility reads the provider's declared budget, it does not assume a universal one.
- **Timeouts** are configured per adapter, since a bulk historical fetch and a cheap health check have very
  different reasonable timeout budgets; a single global timeout constant is explicitly not proposed.
- **A single provider's failure must not block ingestion from any other provider** (`docs/REQUIREMENTS.md
  FR-MD-09`) — this is an architectural requirement on the ingestion service that calls adapters, not solely an
  adapter-internal concern, and is restated here so the adapter contract's error categories (§6) are designed
  to make that isolation possible (a caller can tell, from the error category alone, whether to mark just this
  provider as degraded).

## 8. Example adapters this contract must support without modification (illustrative, not implemented)

- A **Binance** adapter: typed `start`/`end` map directly onto `startTime`/`endTime` (ms, UTC, per
  `PROVIDER_RESEARCH.md §A.1`); `frequency` maps onto Binance's documented interval enum; no authentication
  needed for the public klines endpoint; `get_latest_quote` could be supported (Binance has ticker endpoints)
  or simply omitted — either is valid under §5.
- A **Twelve Data** adapter (for PSX/XAUUSD, once licensed): requires an `AuthenticationError`-capable
  credential check; `get_provider_metadata()` would declare the business-plan rate-limit budget; EOD-only
  frequency for PSX per the confirmed listing (`PROVIDER_RESEARCH.md §B.6`).
- A **CSV import "adapter"**: notably, user CSV upload is specified in `CANONICAL_DATA_MODEL.md §6` as its own
  path, not forced through this network-adapter contract — a file upload has no rate limit, no
  authentication-to-a-third-party, and no retry semantics, so treating it as a degenerate "adapter" would
  strain this contract rather than fit it. This is a deliberate design choice, not an oversight: CSV import and
  provider adapters are siblings under the same normalization/validation pipeline, not the same interface.
- A **synthetic generator "adapter"**: similarly kept as its own path (`CANONICAL_DATA_MODEL.md §5`), for the
  same reason.

## 9. What this specification deliberately does not do

It does not pick a concrete serialization format, a specific HTTP client library, or a specific retry library —
those are Phase 2 implementation decisions, out of scope for a contract specification, and doing so here would
risk "introducing unnecessary technologies" ahead of actual implementation need, which this step's instructions
explicitly warn against.
