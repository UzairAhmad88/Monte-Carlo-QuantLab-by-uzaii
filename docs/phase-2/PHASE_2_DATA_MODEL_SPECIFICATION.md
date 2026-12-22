# Phase 2 — Canonical Market-Data Model Specification (Revised)

| Field | Value |
|---|---|
| Status | **PROPOSED — ADR-006, ADR-010 & ADR-018 ACCEPTED (`2026-12-22`); PENDING IMPLEMENTATION AUTHORIZATION** |
| Revision | Correction round (2026-12-22) per independent architecture review |
| Companion doc | `docs/market-data/CANONICAL_DATA_MODEL.md` (Phase 0 baseline, preserved untouched) |
| Persistence target | PostgreSQL 16 + Alembic migrations (plain relational; no TimescaleDB) |

---

## 1. Origin vs. Temporal Classification vs. Synthetic Identity

Replaces the overloaded Phase 0 `data_kind` field with three orthogonal concepts (without modifying ADR-003 text; maps cleanly to ADR-003's *"synthetic data is always labelled"* rule):

| Concept | Field | Allowed Values | Rules |
|---|---|---|---|
| **Data origin** | `data_origin` | `user_csv`, `synthetic`, `provider_api`, `licensed_vendor` | Identifies *where* the data came from. |
| **Temporal class** | `temporal_class` | `historical`, `delayed`, `live`, `not_applicable` | Identifies *timeliness*. Must be `not_applicable` when `is_synthetic = True`. |
| **Synthetic identity** | `is_synthetic` | `bool` (immutable) | **Must be `True` iff `data_origin == "synthetic"`.** Enforced by Pydantic invariant + PostgreSQL `CHECK` constraint so synthetic data can never be relabelled as real market data (ADR-003). |

*Compatibility mapping to ADR-003:* Any consumer or UI displaying legacy `data_kind` derives `"synthetic"` whenever `is_synthetic=True`; otherwise displays `(data_origin, temporal_class)` explicitly.

---

## 2. Entity Inventory & MVP Persistence Decision

| # | Entity | Purpose | PK / Key Fields | Uniqueness / FKs | MVP Persisted? |
|---|---|---|---|---|---|
| 1 | `Exchange` | Trading venue metadata (`PSX`, `OTC`, `BINANCE`) | `id` (UUID), `code`, `name`, `timezone` (IANA), `calendar_id` | Unique(`code`) | Yes |
| 2 | `Market` | Market segment / asset grouping | `id` (UUID), `code`, `exchange_id` (FK), `trading_convention` | Unique(`code`), FK(`exchange_id`) | Yes |
| 3 | `Instrument` | Tradeable/tracked symbol metadata | `id` (UUID), `symbol`, `name`, `asset_class`, `market_id` (FK), `quote_currency`, `price_precision`, `tick_size`, `exchange_timezone`, `calendar_id`, `availability` (`enabled`/`pending_licence`/`disabled`) | Unique(`symbol`, `market_id`) | Yes |
| 4 | `DataProvider` | Source definition (`csv_upload`, `synthetic`, `binance`, future vendors) | `id` (UUID), `code`, `name`, `default_origin`, `licence_status`, `requires_auth`, `rate_limit_spec` (JSONB) | Unique(`code`) | Yes |
| 5 | `DataSource` | Provider-specific feed & symbol mapping | `id` (UUID), `provider_id` (FK), `instrument_id` (FK), `provider_symbol`, `source_timezone`, `bar_label_convention` (`open`/`close`/`unconfirmed`), `bar_convention_status` (`confirmed`/`unconfirmed`) | Unique(`provider_id`, `instrument_id`, `provider_symbol`) | Yes |
| 6 | `Dataset` | **Immutable** provenance-tracked dataset version (identity, source metadata, and conventions **never mutated in place** — enforced via DB triggers / no `UPDATE`/`DELETE` grants; a `CHECK` constraint alone is NOT an immutability mechanism) | `id` (UUID), `parent_dataset_id` (nullable self-FK), `version_number` (int ≥ 1), `instrument_id` (FK), `provider_id` (FK), `source_dataset_id` (nullable str), `data_origin`, `temporal_class`, `is_synthetic` (immutable bool), `frequency` (`1d`), `adjustment_method` (`raw`/`split_adjusted`/`total_return`), `quote_currency`, `effective_source_timezone`, `effective_calendar_id`, `effective_bar_label_convention`, `effective_bar_convention_status` (`confirmed`/`unconfirmed`), `content_hash` (SHA-256), `retrieved_at` (timestamptz) | FK(`instrument_id`, `provider_id`, `parent_dataset_id`), `CHECK (is_synthetic = (data_origin = 'synthetic'))`, **plus DB immutability trigger** blocking `UPDATE`/`DELETE` on immutable columns | Yes |
| 7 | `OhlcvObservation` | Single historical bar within an immutable `Dataset` version | `id` (UUID), `dataset_id` (FK), **`source_row_number` (int ≥ 1, immutable raw input sequence)**, `ts_utc` (nullable timestamptz — **null when daily bar convention is unconfirmed**), `session_date` (date — required for `1d`), `source_timestamp` (str — **raw verbatim**), `source_tz` (nullable str), `open`/`high`/`low`/`close` (`NUMERIC > 0`), `volume` (nullable `NUMERIC >= 0`), `volume_status` (`present`/`zero`/`declared_null`/`missing_upstream`), `revision_of` (nullable UUID self-FK pointing to an observation in `Dataset.parent_dataset_id` with matching `instrument_id` and `frequency`) | **Unique(`dataset_id`, `source_row_number`)**, **Unique(`dataset_id`, `ts_utc`)** (when `ts_utc IS NOT NULL`), **Unique(`dataset_id`, `session_date`)** (for `1d`), Index(`dataset_id`, `ts_utc`), Index(`dataset_id`, `session_date`) | Yes |
| 8 | `HistoricalTimeSeries` | Read-only logical DTO over `Dataset` + ordered observations + **derived** lifecycle status | `dataset_id`, `instrument_id`, `data_origin`, `temporal_class`, `is_synthetic`, `current_data_status` *(derived from latest append-only `ValidationResult`)*, `analytical_eligible` *(derived)*, `bars` | Derived DTO | **No** |
| 9 | `CurrencyPair` | FX conversion pair definition | `id` (UUID), `base_currency`, `quote_currency` (`rate = units of quote per 1 unit of base`) | Unique(`base_currency`, `quote_currency`), `CHECK (base_currency <> quote_currency)` | Yes |
| 10 | `FxRate` | Dated, provenance-tagged FX rate observation | `id` (UUID), `dataset_id` (FK), `currency_pair_id` (FK), `ts_utc` (timestamptz), `source_timestamp` (str), `source_tz` (nullable str), `rate` (`NUMERIC > 0`), `is_inverted` (bool, default `False`) | Unique(`dataset_id`, `currency_pair_id`, `ts_utc`) | Yes |
| 11 | `DataImportJob` | Tracks CSV / synthetic / adapter ingestion run | `id` (UUID), `dataset_id` (nullable FK), `provider_id` (FK), `status` (`pending`/`running`/`completed`/`quarantined`/`failed`), `file_name` (nullable), `file_hash` (nullable SHA-256), `rows_received`, `rows_accepted`, `rows_rejected`, `idempotency_key`, `created_at`, `completed_at` | Unique(`idempotency_key`) where non-null | Yes |
| 12 | `ValidationResult` | Summary outcome of validating a `Dataset` | `id` (UUID), `dataset_id` (FK), `validator_version`, `outcome` (`valid`/`quarantined`/`rejected`), `critical_count`, `high_count`, `medium_count`, `low_count`, `checked_at` | FK(`dataset_id`) | Yes |
| 13 | `DataQualityIssue` | Individual validation finding row | `id` (UUID), `validation_result_id` (FK), `severity` (`CRITICAL`/`HIGH`/`MEDIUM`/`LOW`/`INFORMATIONAL`), `rule_code`, `row_number` (nullable), `field_name` (nullable), `message`, `raw_value` (truncated str, nullable) | FK(`validation_result_id`) | Yes |
| 14 | `ProvenanceRecord` | Immutable lineage & rights-attestation record | `id` (UUID), `dataset_id` (FK, unique), `data_origin`, `temporal_class`, `is_synthetic`, `provider_id`, `source_reference`, `licence_id` (nullable), `rights_attested_at` (nullable timestamptz), `rights_attestation_scope` (nullable str — e.g. `internal_research_only`), `rights_attestation_actor` (nullable str), `rights_attestation_note` (nullable str), `content_hash`, `created_at` | Unique(`dataset_id`) | Yes |

> **Rights attestation note:** Recording `rights_attestation_*` documents a user's assertion of internal-use rights — it is **NOT** proof of a commercial redistribution licence. ADR-008's unresolved commercial licensing gates remain fully intact.

---

## 3. Immutable Dataset, Audit & Job Lifecycle Semantics (Resolved)

- **Strictly immutable after insert** (enforced via PostgreSQL immutability triggers **and** revoked `UPDATE`/`DELETE` grants — a `CHECK` constraint alone only validates row invariants, **not** immutability):
  - `Dataset` (identity, source metadata, `is_synthetic`, resolved `effective_*` conventions, `content_hash`)
  - `OhlcvObservation` (`source_row_number`, `ts_utc`, `session_date`, `source_timestamp`, OHLCV, `volume_status`, `revision_of`)
  - `DataQualityIssue` (bound permanently to its `ValidationResult`)
  - `ProvenanceRecord` (`data_origin`, `temporal_class`, `is_synthetic`, `rights_attestation_*`, `content_hash`)
- **Append-only:**
  - `ValidationResult` (no `UPDATE`/`DELETE`; lifecycle status `current_data_status` and `analytical_eligible` are **derived** from the latest append-only `ValidationResult` + `Dataset.effective_bar_convention_status` + current licence check). If snapshotted for query speed, snapshots must be versioned append-only records.
- **Controlled mutable lifecycle (`DataImportJob` only):**
  - *Mutable while running:* `status`, `rows_received`, `rows_accepted`, `rows_rejected`, `completed_at`.
  - *Write-once foreign key (`dataset_id`):* May initially be `NULL`; may transition from `NULL` to a valid `Dataset.id` **exactly once**. Once assigned, any subsequent reassignment to another ID or clearing back to `NULL` **must be rejected by a PostgreSQL trigger**.
  - *Immutable after insert (DB trigger):* `id`, `provider_id`, `file_name`, `file_hash`, `idempotency_key`, `created_at`.
- **Cross-version revisions:** Every correction creates a **new `Dataset` version** (`parent_dataset_id`, `version_number = parent.version_number + 1`). Any `OhlcvObservation.revision_of` must reference an observation inside **`Dataset.parent_dataset_id`** with matching **`instrument_id` and `frequency`** (validated in service layer and enforced in DB). `UNIQUE(dataset_id, ts_utc)` holds cleanly without conflict.
- **Original input order:** `source_row_number` (`>= 1`, unique per `dataset_id`) preserves the exact raw incoming row sequence even when a dataset is quarantined for out-of-order timestamps.

---

## 4. Separate Metadata Precedence & Conflict Resolution

Precedence and conflict rules are evaluated **independently per dimension**, then snapshotted onto `Dataset.effective_*`:

1. **`source_timezone` *(IANA declaration hierarchy only)*:** `Dataset` explicit declaration > `DataSource` > `Exchange` > `Instrument`. *(Embedded timestamp offsets and `Z` are **observation-level timestamp information**, NOT `source_timezone` declarations.)*
2. **`bar_label_convention`:** `Dataset` explicit declaration > `DataSource` > *(never inferred from UTC offset or generic `Instrument` default!)*.
3. **`calendar_id`:** `Dataset` explicit declaration > `DataSource` > `Exchange` > `Instrument`.
4. **`frequency`:** `Dataset` explicit declaration > `DataSource` *(never inferred silently from row spacing alone)*.

- **Conflict rule:** If two **explicit** declarations disagree (e.g., `DataSource` declares `Asia/Karachi` while caller supplies `UTC` without an explicit override flag, or declares conflicting `bar_label_convention`), fail loudly (`422` / `ValueError`) rather than silently overriding provider metadata with a generic instrument default.

---

## 5. FX Rate Convention

- **`rate = units of quote_currency per 1 unit of base_currency`** (e.g., `USD/PKR = 278.50` means `1 USD = 278.50 PKR`).
- `max_staleness_hours` is **removed from `FxRate`** — staleness is a **query/policy configuration**, not an intrinsic attribute of a historical rate observation.
