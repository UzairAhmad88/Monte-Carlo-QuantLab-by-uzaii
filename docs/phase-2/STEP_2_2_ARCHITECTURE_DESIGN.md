# Phase 2, Step 2.2 — Adapter Architecture Design

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Six-Stage Pipeline Alignment (`ADR-016`)
```mermaid
flowchart LR
    S1["Stage 1: Source Acquisition<br/>(Step 2.2 Contract + Steps 2.3/2.4 Adapters)"] --> S2["Stage 2: Raw Ingestion<br/>(Raw payload + source_timestamp + metadata)"]
    S2 --> S3["Stage 3: Normalization<br/>(Step 2.5 Canonical Schemas)"]
    S3 --> S4["Stage 4: Data Quality Validation<br/>(Step 2.5 No silent repair; quarantine/reject)"]
    S4 --> S5["Stage 5: Persistence & Provenance<br/>(Step 2.6 PostgreSQL ADR-010 / ADR-018)"]
    S5 --> S6["Stage 6: Historical Retrieval<br/>(Step 2.7 Eligible only)"]
```

Step 2.2 governs **Stage 1 → Stage 2 boundaries only**:
- **Provider adapter:** Executes source acquisition and returns a **deeply immutable** `HistoricalOhlcvAcquisitionResult` (recursively frozen `MappingProxyType`/`tuple` strict JSON-compatible payloads; `NaN`/`Inf`/`-Inf` floats rejected) containing raw records, verbatim `source_timestamp`, declared metadata, and capability notes. A separate pure stdlib serialization helper (`to_json_compatible` + `json.dumps(..., sort_keys=True, allow_nan=False)`) produces deterministic JSON-serializable copies for Stage 2/5 persistence and debugging without mutating the acquisition record. No `ts_utc` conversion or payload rewriting occurs during acquisition.
- **Acquisition result ≠ Canonical observation:** Adapters do **not** construct `OhlcvObservation`, run data-quality quarantine logic, or write to PostgreSQL.
- **Normalization (`Step 2.5`):** Single provider-independent normalization path consumes acquisition results.
- **Validation (`Step 2.5`):** Detects bar geometry, ordering, duplicate, and missing-data issues without silent repair.
- **Persistence (`Step 2.6`):** PostgreSQL repositories enforce `ADR-018` immutability.

## 2. Source-by-Source Availability & Licensing Treatment (`ADR-008`)
| Source | Adapter Role | `data_origin` | `temporal_class` | `is_synthetic` | Licence Status | Step 2.2 Status |
|---|---|---|---|---|---|---|
| **User CSV** | First-class sibling adapter (`Step 2.3`) | `user_csv` | Explicitly required | `False` | User rights attestation (NOT commercial redistribution licence) | **MVP — Contract defined** |
| **Synthetic** | First-class sibling adapter (`Step 2.4`) | `synthetic` | `not_applicable` | `True` (immutable) | `not_required` | **MVP — Contract defined** |
| **Binance public klines** | Optional future `HistoricalFetchAdapter` | `provider_api` | Explicit (`historical`/`delayed`/`live`) | `False` | `internal_only` — pending written commercial rights | **Disabled for prod** |
| **PSX** | Future authorized vendor adapter | `licensed_vendor` | Explicit | `False` | `pending` — no scraping | **Disabled** |
| **XAUUSD** | Future OTC spot vendor adapter | `licensed_vendor` | Explicit | `False` | `pending` — OTC spot only, **never LBMA** | **Disabled** |
| **FX/PKR** | User-uploaded CSV initially (`Step 2.8`) | `user_csv` | Explicit | `False` | User rights attestation | **MVP via CSV** |

## 3. Capability-Based Interface Split (No Forced Irrelevant Methods)
Rather than one monolithic ABC forcing every source to implement HTTP fetch, pagination, and streaming:
- **`BaseDataProvider` (minimal shared identity/capability contract):**
  - `provider_code`, `default_origin`, `licence_status`, `describe_capabilities()`.
- **`HistoricalBarFetcher` (optional protocol/ABC for pull-based historical sources):**
  - `fetch_historical_ohlcv(request: HistoricalOhlcvRequest) -> HistoricalOhlcvAcquisitionResult`.
- **Sibling ingestion entrypoints (Steps 2.3 / 2.4):**
  - CSV adapter (`parse_csv(...)`) and Synthetic adapter (`generate_bars(...)`) implement `BaseDataProvider` for identity, capability, and provenance metadata **without** faking a remote `fetch_historical_ohlcv(start, end)` API.

## 4. Explicit Instrument Mapping Strategy
- Provider-specific symbols (e.g., Binance `BTCUSDT` vs vendor `XAU/USD` vs PSX `PSO`) live solely inside `DataSource.provider_symbol` and an explicit `SymbolMapping` DTO / resolver passed into the adapter layer.
- `quantlab.engine` and canonical `OhlcvObservation` records never see provider-specific symbols.
- Unmapped or ambiguous symbols raise `UnsupportedInstrumentError` (non-retryable) — never guessed or fuzzy-matched.

## 5. Technical Capability vs. Commercial Entitlement (`ADR-008`)
- **Strict separation:** `ProviderCapabilities` describes **only** what an adapter can do technically (e.g., `supports_historical_fetch=True`, `supported_frequencies={1d}`, `supported_markets={"BINANCE"}`).
- **Entitlement is independent:** A provider can technically support an instrument/frequency while remaining **blocked for production use** because its `licence_status` is `INTERNAL_ONLY` or `PENDING`, or because the requesting account lacks entitlement.
- **Interaction table:**

| `licence_status` | Instrument `availability` | Production Eligible? | Behavior |
|---|---|---|---|
| `CLEARED` | `enabled` | **Yes** *(subject to quality/convention gates)* | Normal acquisition permitted |
| `NOT_REQUIRED` *(synthetic)* | `enabled` | **Yes** *(always `is_synthetic=True`)* | Permitted; never shown as real market data |
| `INTERNAL_ONLY` *(e.g. Binance)* | `enabled` (dev/test only) | **No** | Blocked in production (`EntitlementRestrictedError`); internal dev/test only |
| `PENDING` *(e.g. PSX/XAUUSD vendor)* | `pending_licence` / `disabled` | **No** | Blocked (`EntitlementRestrictedError`) |

- **No implicit rights:** Neither a capability flag nor a successful HTTP fetch implies commercial display or redistribution rights (`ADR-008`).

## 6. Configuration & Security Boundaries (Planning Only)
- Zero secrets, API keys, `.env` loading, or `pydantic-settings` inside `quantlab.market_data` (enforced by `.importlinter`).
- Future authenticated providers receive credentials via injected configuration objects from `quantlab.api.services` / `core` (never logged, never serialized in error messages or `provider_request_metadata`).
- Timeouts, max rows, and rate-limit budgets are explicit bounded request/config fields (no unbounded remote loops).
- Unlicensed providers (`licence_status in {PENDING, INTERNAL_ONLY}`) fail closed with `EntitlementRestrictedError` when invoked in production mode.
