# Canonical Market-Data Model

Extends `docs/DATA_DICTIONARY.md §3/§4` (dataset and OHLCV bar entities) with the full field set and
asset-class-aware normalization rules requested for Phase 0 Step 0.3. This is a **specification**, not an
implementation — no migration, model class, or code exists yet (confirmed in
`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md §8`).

## 1. Canonical OHLCV bar — full field set

| Field | Type | Required | Notes |
|---|---|---|---|
| `instrument_id` | UUID | Yes | FK to the instrument registry (`docs/DATA_DICTIONARY.md §2`) |
| `dataset_id` | UUID | Yes | FK to the dataset/provenance record (`docs/DATA_DICTIONARY.md §3`) |
| `provider_id` | str/enum | Yes | e.g. `binance`, `psx`, `twelvedata`, `user_upload`, `synthetic` |
| `source_dataset_id` | str, nullable | No | The provider's own identifier for the batch/file this bar came from (e.g. a CSV upload id, a specific API response page) — distinct from this platform's `dataset_id`, needed to trace a bar back to exactly what was fetched/uploaded |
| `timestamp` (`ts_utc`) | timestamptz | Yes | Bar **open** time, UTC, timezone-aware always |
| `source_timestamp` | timestamptz | Yes | The timestamp as the provider actually returned it, before any UTC conversion — kept so a conversion bug is detectable later |
| `session_date` | date | Yes | Trading date on the instrument's own calendar (derived, not always `ts_utc`'s calendar date) |
| `open`, `high`, `low`, `close` | numeric | Yes | See §3 for asset-class-specific validity rules |
| `volume` | numeric, nullable | No | Null where meaningless (e.g. an OTC gold spot series with no venue volume) — **null is a valid, declared state, never a stand-in for "missing session"** |
| `quote_currency` | ISO-4217-like code | Yes | e.g. `PKR`, `USD`, `USDT` — never assumed from the instrument alone, since a provider could in principle quote the same instrument in a different currency |
| `frequency` | enum | Yes | `1d` for v1; interval enum extensible (ties to Binance's documented interval set in `PROVIDER_RESEARCH.md §A.1` for any future intraday work) |
| `adjustment_method` | enum | Yes | `raw`, `split_adjusted`, `total_return` — see §3.3 |
| `retrieved_at` | timestamptz | Yes | When the platform fetched/received this bar (distinct from `source_timestamp`, the bar's own time) |
| `data_status` | enum | Yes | `pending`, `valid`, `quarantined`, `rejected` — see `docs/market-data/DATA_QUALITY_SPECIFICATION.md §3` |
| `revision_of` | UUID, nullable | No | If a provider issues a corrected historical value, the new row points to the bar it revises; the old row is never deleted (§3.6) |

## 2. Dataset / provenance record

Unchanged in structure from `docs/DATA_DICTIONARY.md §3`; this document adds the **`data_kind`** enum's full
set, required for every dataset without exception: `live`, `delayed`, `historical`, `synthetic`,
`user_supplied`. A dataset's `licence_id` (per `docs/DATA_DICTIONARY.md §3`) must resolve to an entry in
`docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §1`; a dataset with no resolvable licence entry defaults
to `availability = pending_licence` and can never be set `enabled` for non-owner accounts (closing the loop
with that document's §3).

## 3. Normalization rules (asset-class-aware — not one universal rule)

### 3.1 UTC normalization, time zones, DST
- Every `ts_utc` is stored UTC-aware. `source_timestamp` preserves what the provider returned, timezone and
  all, so a normalization bug is independently detectable by re-deriving one from the other.
- **PSX**: Asia/Karachi, **UTC+5 year-round, no daylight saving** (Pakistan does not observe DST) — this
  simplifies PSX timestamp handling relative to markets that do observe DST, and should be stated explicitly
  in code comments when implemented, not left implicit.
- **XAUUSD (OTC)**: daily-close convention is **not yet confirmed from a primary source** in this research pass
  (`docs/market-data/PROVIDER_RESEARCH.md §C`); `docs/DATA_DICTIONARY.md §2.1` proposes 17:00 America/New_York
  as a placeholder, which **does** observe US DST (EST/EDT) — any adapter must track which offset applied on
  which date, not assume a fixed UTC offset.
- **Crypto (Binance)**: UTC day boundaries, no DST, confirmed by the klines endpoint's own UTC-based
  `startTime`/`endTime` semantics (`PROVIDER_RESEARCH.md §A.1`).

### 3.2 Trading calendars and session boundaries
- Each instrument's `calendar_id` (per `docs/DATA_DICTIONARY.md §2`) determines which dates are "expected
  sessions" for missing-bar detection (§4 below). **PSX's exact session hours are not yet confirmed from a PSX
  primary source**; Twelve Data's listing gives one specific session-hours string
  (`PROVIDER_RESEARCH.md §B.6`) that should be treated as a cross-check candidate, not authoritative, until
  PSX's own documentation or `marketdatarequest@psx.com.pk` confirms it.
- OTC gold (XAUUSD) has no single authoritative "exchange calendar" — a 24×5 weekday convention is proposed
  (`docs/DATA_DICTIONARY.md §2.1`), pending the same confirmation.
- Crypto has no calendar gaps by convention (24×7); a missing bar is always either a genuine provider outage or
  an ingestion failure, never an "expected closure."

### 3.3 Corporate actions and adjustment
- `adjustment_method = raw` series must never be overwritten in place by a split/dividend adjustment; a
  `split_adjusted` or `total_return` series is a **separate, linked dataset**, not a mutation of the raw one
  (ties to `docs/DATA_DICTIONARY.md §5`, corporate-action entity).
- PSX corporate actions (bonus/rights issues are common per `docs/PHASE_0_FEASIBILITY.md §2.1` finding F-13's
  context) must be sourced and dated independently of the OHLCV feed itself where possible — **CapitalStake's
  own "End of Day Stocks Adjusted" product (`PROVIDER_RESEARCH.md §B.5`) is a candidate adjusted-series source,
  but its exact adjustment methodology is unconfirmed** — REQUIRES PROVIDER CONFIRMATION before being trusted
  as the sole adjusted series.

### 3.4 Currency conversion
- Never implicit. A multi-currency computation (e.g., a PSX+XAUUSD+crypto portfolio) requires an explicit,
  dated, sourced FX rate record (ties to `docs/product/USER_WORKFLOWS.md` Workflow D) — never a silent
  assumption that, e.g., USDT = USD (ADR-004) or that a stale rate is still current.

### 3.5 Zero/negative prices, invalid OHLC, non-finite values
- **Zero or negative prices are invalid for every asset class in this registry** (equities, gold spot, crypto
  spot) — none of PSO/HBL/OGDC/MEBL/XAUUSD/BTCUSDT/ETHUSDT has a mathematically valid zero-or-negative price
  regime (unlike, e.g., certain futures or rate instruments elsewhere in finance, which this registry does not
  currently include). This is asset-class-aware by being **scoped to the current v1 universe**, not asserted as
  a universal law for every future asset class the registry might one day hold — a future instrument class
  with a valid non-positive price convention (e.g., some rate or spread products) would need its own documented
  exception here, not a silent override of this rule.
- `high ≥ max(open, close, low)` and `low ≤ min(open, close, high)` must hold for every bar, for every asset
  class in this registry — this is a structural identity of OHLC data, not asset-class-dependent.
- Non-finite values (`NaN`, `Inf`) in any required field are **always invalid**, regardless of asset class —
  this directly targets the Step 0.1 audit's confirmed defect (an all-NaN row was accepted by the current
  validator) and is restated here as a canonical-model-level rule, not merely a validator implementation
  detail, so that any future validator implementation is specified against this document.

### 3.6 Duplicates, out-of-order timestamps, historical revisions
- A `(dataset_id, ts_utc)` pair is unique; a duplicate on ingestion is rejected, not silently overwritten.
- Timestamps must be ingested in non-decreasing order per dataset version; an out-of-order bar is flagged
  (§4) rather than silently re-sorted and accepted as if the provider had never sent it out of order — the
  out-of-order event itself is informative about provider reliability.
- A provider-issued correction to a historical value (uncommon but real, e.g., a corrected EOD print) is
  represented as a **new bar row with `revision_of` pointing to the original**, never an in-place update — this
  preserves what was actually seen and used by any past computation (ties directly to ADR-012's
  reproducibility guarantee: a run's manifest references the dataset **version**, which must not change meaning
  retroactively).

## 4. Missing-bar detection (ties to §3.2)
A dataset's completeness is evaluated against its instrument's calendar, not against a naive "no day skipped"
rule: a PSX weekend or confirmed holiday is not a gap; an unexplained missing Tuesday is. Crypto's 24×7
calendar means any missing UTC day is always a gap, never an expected closure.

## 5. Synthetic data (Task 2F) — specification

Synthetic generation reuses the already-specified stochastic conventions in
`docs/MATHEMATICAL_SPECIFICATION.md §3` rather than redefining them. A synthetic dataset generator must support:

| Capability | Basis |
|---|---|
| GBM price series | `docs/MATHEMATICAL_SPECIFICATION.md §3.2/§3.3` |
| Normal/lognormal return or price distributions | Same spec, §1/§3.2 |
| Correlated multi-asset series | Same spec, §3.4 (Cholesky-based) |
| Controlled volatility (including volatility regime changes) | Parameterized `σ` per segment, not a new model |
| Deliberately injected missing observations | For testing the quality framework (§ below) against a known-gap fixture |
| Deliberately injected outliers | For testing outlier detection against a known-outlier fixture |
| Market-stress scenario series | A deterministic shock applied to an otherwise-GBM series, reusing `docs/RISK_REGISTER.md`-adjacent scenario conventions rather than a new stress model |

**Every synthetic dataset is created with `data_kind = synthetic` and cannot be changed to any other value** —
this is a canonical-model-level constraint (§2), not merely a UI label, closing ADR-003/ADR-008's requirement
that synthetic data never be presented as real.

## 6. CSV/Parquet import — provider-independent strategy (Task 2E)

- **Supported formats**: CSV (required for v1) and Parquet (future, same schema). A provider-independent
  importer means the same canonical bar schema (§1) is the import target regardless of file format — the
  importer's job is column mapping and validation, not format-specific business logic.
- **Required user-supplied metadata at upload time**: instrument (existing or newly registered custom
  instrument, `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-010`), quote currency, frequency, a rights
  attestation (the uploader confirms they have the right to use this data in this platform), and optionally an
  adjustment-method declaration (default `raw` if unstated).
- **Column mapping**: the importer must let a user map arbitrary CSV headers to the canonical fields
  (`timestamp`, `open`, `high`, `low`, `close`, `volume`) rather than requiring an exact header match — this is
  a usability requirement, not a new validation rule.
- **Multi-instrument/currency/frequency files**: a single upload may contain more than one instrument only if
  each row's instrument is unambiguous (e.g., a symbol column); the importer splits such a file into one
  dataset per instrument rather than storing a mixed-instrument dataset, keeping §2's provenance model
  (one dataset = one instrument = one provider = one `data_kind`) intact.
- **Validation on import**: the full severity-tiered check set in
  `docs/market-data/DATA_QUALITY_SPECIFICATION.md` applies identically to uploaded data as to any adapter-
  fetched data — there is no reduced validation path for uploads; an uploaded file's `data_kind` is simply
  `user_supplied` rather than `live`/`historical`.

## 7. Coverage check (Task 13: "verify the canonical schema covers all initial markets")

| Market | Covered by this schema? | Notes |
|---|---|---|
| PSX equities (PSO/HBL/OGDC/MEBL) | Yes | PKR quote currency, Asia/Karachi tz, PSX calendar, corporate-action linkage (§3.3) |
| XAUUSD | Yes | USD quote, OTC calendar placeholder, nullable volume (§1) explicitly supports a venue-less spot series |
| BTCUSDT, ETHUSDT | Yes | USDT quote (never silently treated as USD per ADR-004), UTC/24×7 calendar, Binance's documented interval enum compatible with the `frequency` field |
| User CSV/Parquet | Yes | §6 |
| Synthetic | Yes | §5 |
| Future FX/international equities/ETFs/indices | Structurally yes (no schema change needed per `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-011/012`), but their specific calendar/currency conventions are not yet researched (`docs/market-data/PROVIDER_RESEARCH.md §D.3`) |

No gap was found between the canonical schema and the initial v1 universe (pending ADR-006 approval).
