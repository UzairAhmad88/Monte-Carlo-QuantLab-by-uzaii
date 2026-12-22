# Market Data Architecture (Review of Step 0.3, Architectural Framing)

This document reviews and confirms the architecture already specified in
`docs/market-data/MARKET_DATA_STRATEGY.md §2`, `docs/market-data/CANONICAL_DATA_MODEL.md`, and
`docs/market-data/PROVIDER_ADAPTER_SPECIFICATION.md`, adding the system-architecture framing this step
requires (how it fits the rest of the platform) rather than re-deriving the pipeline from scratch.

## 1. Market-data pipeline architecture (**ADR-016 Accepted 2026-12-22**)

*Historical note:* During Step 0.3, `docs/market-data/MARKET_DATA_STRATEGY.md §2` proposed a five-stage
pipeline draft (`adapters → normalization → validation → storage → [entitlement | calculations]`). That
five-stage wording is **superseded** by the owner-approved **ADR-016 six-stage architecture**
(`2026-12-22`, full text in `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md`):

1. **Source acquisition** — CSV uploads, synthetic data, and appropriately licensed market-data providers (`ADR-008`).
2. **Raw ingestion** — preserve original payloads where applicable, source metadata, source timestamps, source identity, and ingestion attribution without silently overwriting source information.
3. **Normalization** — convert incoming data into provider-independent canonical schemas, preserving original source timestamps separately from normalized timestamps and respecting declared timezone, frequency, and bar-label conventions.
4. **Data quality validation** — validate duplicates, missing values, ordering, timestamp integrity, and financial constraints; record outcomes and issues; **never silently repair** invalid or questionable observations; quarantine or reject according to explicit policy.
5. **Persistence and provenance** — use the approved PostgreSQL architecture (`ADR-010`) and entity immutability rules (`ADR-018`) to preserve dataset identity, source attribution, provenance, and validation history.
6. **Historical retrieval for analytics** — supply only analytically eligible observations to quantitative calculations; never expose quarantined or rejected observations as valid market data; preserve dataset identity and provenance.

This preserves the core provider-independence principle established in Step 0.3: exactly **one**
normalization implementation and **one** validation implementation sit between every source (CSV,
synthetic, Binance, any future PSX/XAUUSD vendor) and the canonical model, so a new provider is added by
writing an adapter alone (`docs/market-data/PROVIDER_ADAPTER_SPECIFICATION.md §1`).

## 2. Market-data ingestion flow (Diagram 4)

```mermaid
sequenceDiagram
    participant Src as Source<br/>(Binance adapter / CSV upload / Synthetic generator)
    participant Adapter as Provider Adapter<br/>(PROVIDER_ADAPTER_SPECIFICATION.md)
    participant Norm as Normalization Service
    participant Val as Validation Service<br/>(DATA_QUALITY_SPECIFICATION.md)
    participant Store as Dataset Storage<br/>(PostgreSQL)
    participant Ent as Entitlement Check<br/>(LICENSING_AND_COMMERCIAL_RIGHTS.md)
    participant Engine as Quant Engine / Analytics

    Src->>Adapter: fetch_historical_ohlcv(request)
    Adapter-->>Norm: provider-native rows + capability_notes
    Norm->>Norm: map to canonical bar schema<br/>(UTC ts, source_timestamp, quote_currency, ...)
    Norm->>Val: canonical rows (data_status=pending)
    Val->>Val: run severity-tiered checks<br/>(CRITICAL/HIGH/MEDIUM/LOW/INFORMATIONAL)
    alt CRITICAL finding
        Val-->>Store: reject whole batch, data_status=rejected
    else HIGH finding, no CRITICAL
        Val-->>Store: data_status=quarantined + quality report
    else no CRITICAL/HIGH
        Val-->>Store: data_status=valid + quality report
    end
    Store-->>Store: new dataset version (never mutate in place)

    Note over Ent: Entitlement is a SEPARATE gate,<br/>independent of data_status
    Engine->>Store: request validated bars for instrument X
    Store->>Ent: check availability for (instrument, requesting account)
    Ent-->>Store: enabled / pending_licence
    alt enabled AND data_status=valid
        Store-->>Engine: canonical bars
    else pending_licence OR not valid (no override)
        Store-->>Engine: blocked, with reason
    end
```

**Current implementation state**: none of this flow exists yet — confirmed in
`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md §6` (one abstract adapter interface, one partial validator
with a confirmed defect, no normalization service, no storage). This diagram is the target, not a description
of running code.

## 3. Data-source status preserved end-to-end (explicit confirmation)

The task asks whether data-source status is preserved throughout the *entire* workflow, not only at ingestion.
Confirmed by construction: `data_kind`, `provider_id`, and `data_status` live on the **dataset** record
(`docs/market-data/CANONICAL_DATA_MODEL.md §2`), which every downstream consumer — the quant engine via
Application Services, the API response, the frontend's provenance badge
(`docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-016`), and any exported report
(`PRD-FR-085/087`) — reads from the same record rather than each layer re-deriving or caching its own copy of
"is this real." This is the single mechanism, not four separate ones, that makes the "never silently present
synthetic as real" commitment (ADR-003/ADR-008) architecturally enforceable rather than merely a convention
each layer must remember to honor.

## 4. Timestamp/timezone, missing data, duplicates, corporate actions, currency — architectural framing

Already fully specified at the data-model level in `docs/market-data/CANONICAL_DATA_MODEL.md §3`; this
review's architectural contribution is narrower: **these rules live in the Normalization/Validation services,
never in the quant engine and never in an adapter.** An adapter returns what the provider actually said
(preserving `source_timestamp` verbatim, per `CANONICAL_DATA_MODEL.md §1`); only the shared normalization step
converts to UTC, and only the shared validation step checks calendar completeness. This is what prevents a
future PSX adapter from silently reimplementing (and potentially getting wrong) the same UTC-conversion logic
a Binance adapter already has correct.

## 5. Storage and caching — architectural framing

- **Dataset-level storage** (one row per bar, versioned, never mutated in place) is PostgreSQL, per the
  already-accepted ADR-010, confirmed sufficient at current scale (`DATABASE_AND_PERSISTENCE_ARCHITECTURE.md
  §2`).
- **Caching** of a provider's raw response (before normalization) is explicitly a separate, optional concern
  from dataset storage — it exists only to reduce redundant provider calls within a rate-limit budget
  (`docs/market-data/PROVIDER_ADAPTER_SPECIFICATION.md §7`), and must itself respect whatever the provider's
  (confirmed or still-unresolved, per `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md`) storage/caching
  rights actually are. **This review does not recommend implementing a raw-response cache before Phase 2's
  provider terms are confirmed**, since caching unlicensed data, even transiently, is itself a licensing
  question this project does not have evidence to answer yet (ties to Risk register R-02, strengthened by the
  Step 0.3 finding that Binance's commercial terms remain unconfirmed).

## 6. Supports CSV, synthetic, Binance, PSX vendors, XAUUSD feeds, and future providers without engine coupling — confirmed

Already demonstrated structurally in `docs/market-data/PROVIDER_ADAPTER_SPECIFICATION.md §8`: CSV and
synthetic data are deliberately **not** forced through the network-adapter contract (they have no rate limit,
no third-party auth), but they feed the *same* normalization/validation services and land in the *same*
canonical schema — so the quant engine, which only ever sees validated canonical bars via Application
Services, cannot tell (and does not need to tell) whether a given dataset came from a CSV upload, a synthetic
generator, or a future licensed PSX vendor. **No engine code path exists, or is proposed, that branches on
provider identity.**
