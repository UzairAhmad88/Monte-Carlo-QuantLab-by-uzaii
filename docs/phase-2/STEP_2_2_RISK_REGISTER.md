# Phase 2, Step 2.2 — Risk Register

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

| ID | Risk | Severity | Existing Ref | Mitigation |
|---|---|---|---|---|
| `S2.2-R-01` | Monolithic adapter ABC forces fake `fetch_ohlcv()` methods on CSV/synthetic sources | Medium | `ADR-016` | Split minimal `BaseDataProvider` from optional `HistoricalBarFetcher` |
| `S2.2-R-02` | Secret/token leakage into `source_metadata`, logs, or exception messages | High | Security hygiene | Explicitly require sanitized metadata and secret-free `ProviderError.message`/`details`; forbid `pydantic-settings`/`.env` in `quantlab.market_data` |
| `S2.2-R-03` | Unlicensed provider (`internal_only` Binance or `pending` vendor) invoked in production | Critical | `ADR-008`, `P2-R-01` | Fail closed with non-retryable `EntitlementRestrictedError`; no silent fallback |
| `S2.2-R-04` | Missing `source_timezone` silently defaulted to UTC, or embedded offset treated as an IANA zone | High | `P2-R-02` | Keep `source_timezone: str | None = None`; never infer IANA zone from offset; never overwrite embedded offset; compute `ts_utc` only in Stage 3 |
| `S2.2-R-05` | Silent re-sorting, in-place mutation, or non-finite JSON (`NaN`/`Inf`) corrupting raw payloads | High | `P2-R-03` | Preserve incoming `source_row_number` order; recursively freeze nested payloads with `MappingProxyType`/`tuple`; reject non-finite floats with `MalformedResponseError`; serialize via `to_json_compatible` + `allow_nan=False` |
| `S2.2-R-06` | Unbounded retries or missing timeouts cause resource exhaustion | Medium | `R-10` | Explicit `timeout_seconds` and `max_rows` on `HistoricalOhlcvRequest`; retry orchestration outside adapter |
| `S2.2-R-07` | Duplicating Step 2.1 classification helper logic across `schemas` and `market_data` | Low | Maintainability | **Resolved (Owner Decision):** expose and reuse `validate_classification_invariants` publicly from `quantlab.schemas` |
| `S2.2-R-08` | Retiring `MarketDataProvider` breaks an unknown external caller | Low | Repo audit | **Resolved (Owner Decision):** confirmed `0` usages in `src/` and `tests/`; clean replacement with no deprecated alias |
