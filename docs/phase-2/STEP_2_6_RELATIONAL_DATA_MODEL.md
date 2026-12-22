# Phase 2, Step 2.6 — Relational Data Model

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
> *Date: 2026-12-22 | Scope: PostgreSQL Persistence & Database Integrity*

## 1. Entity Classification Summary

| # | Table | Maps To | ADR-018 Class | `DELETE` | `UPDATE` |
|---|---|---|---|---|---|
| 1 | `exchanges` | `schemas.Exchange` | Reference (controlled) | Restricted | Controlled |
| 2 | `markets` | `schemas.Market` | Reference (controlled) | Restricted | Controlled |
| 3 | `instruments` | `schemas.Instrument` | Reference (controlled) | Restricted | Controlled |
| 4 | `data_providers` | `schemas.DataProvider` | Reference (controlled) | Restricted | Controlled |
| 5 | `data_sources` | `schemas.DataSource` | Reference (controlled) | Restricted | Controlled |
| 6 | `currency_pairs` | `schemas.CurrencyPair` | Reference (controlled) | Restricted | Prohibited |
| 7 | `datasets` | `schemas.Dataset` | **Immutable** | **Blocked** | **Blocked** |
| 8 | `ohlcv_observations` | `schemas.OhlcvObservation` + disposition | **Immutable** | **Blocked** | **Blocked** |
| 9 | `fx_rates` | `schemas.FxRate` | **Immutable** | **Blocked** | **Blocked** |
| 10 | `data_import_jobs` | `schemas.DataImportJob` | **Controlled mutable** | **Blocked** | **Allowlisted cols + transitions** |
| 11 | `validation_results` | `schemas.ValidationResult` | **Append-only** | **Blocked** | **Blocked** |
| 12 | `validation_run_summaries` | `NormalizationAndValidationReport` extra metadata | **Append-only** | **Blocked** | **Blocked** |
| 13 | `data_quality_issues` | `schemas.DataQualityIssue` | **Immutable** | **Blocked** | **Blocked** |
| 14 | `provenance_records` | `schemas.ProvenanceRecord` | **Immutable** | **Blocked** | **Blocked** |

*(All foreign keys use `ON DELETE RESTRICT` — never `ON DELETE CASCADE` on protected tables.)*

## 2. Detailed Table Specifications

### 2.1 Reference Tables
- **`exchanges`**: `id UUID PK`, `code VARCHAR(32) UNIQUE NOT NULL`, `name TEXT NOT NULL`, `timezone TEXT NOT NULL`, `calendar_id TEXT NOT NULL`.
- **`markets`**: `id UUID PK`, `code VARCHAR(32) UNIQUE NOT NULL`, `exchange_id UUID FK(exchanges.id) NOT NULL`, `trading_convention TEXT NOT NULL`.
- **`instruments`**: `id UUID PK`, `symbol VARCHAR(32) NOT NULL`, `name TEXT NOT NULL`, `asset_class TEXT NOT NULL CHECK (asset_class IN ('equity','crypto','metal','fx','index','fund'))`, `market_id UUID FK(markets.id) NOT NULL`, `quote_currency TEXT NOT NULL`, `price_precision INTEGER NULL CHECK (price_precision >= 0)`, `tick_size NUMERIC(64,18) NULL CHECK (tick_size > 0)`, `exchange_timezone TEXT NULL`, `calendar_id TEXT NULL`, `provider_symbol TEXT NULL`, `availability TEXT NOT NULL CHECK (availability IN ('enabled','pending_licence','disabled')) DEFAULT 'pending_licence'`. `UNIQUE(symbol, market_id)`.
- **`data_providers`**: `id UUID PK`, `code VARCHAR(64) UNIQUE NOT NULL`, `name TEXT NOT NULL`, `default_origin TEXT NOT NULL`, `licence_status TEXT NOT NULL CHECK (licence_status IN ('internal_only','pending','cleared','not_required'))`, `requires_auth BOOLEAN NOT NULL`, `rate_limit_spec JSONB NULL`.
- **`data_sources`**: `id UUID PK`, `provider_id UUID FK(data_providers.id) NOT NULL`, `instrument_id UUID FK(instruments.id) NOT NULL`, `provider_symbol VARCHAR(64) NOT NULL`, `source_timezone TEXT NOT NULL`, `bar_label_convention TEXT NOT NULL`, `bar_convention_status TEXT NOT NULL`. `UNIQUE(provider_id, instrument_id, provider_symbol)`. `CHECK` enforces `(bar_label_convention = 'unconfirmed') = (bar_convention_status = 'unconfirmed')`.
- **`currency_pairs`**: `id UUID PK`, `base_currency TEXT NOT NULL`, `quote_currency TEXT NOT NULL`. `UNIQUE(base_currency, quote_currency)`, `CHECK (base_currency <> quote_currency)`.

### 2.2 `datasets` (Immutable)
- `id UUID PK`
- `parent_dataset_id UUID NULL FK(datasets.id)`
- `version_number INTEGER NOT NULL CHECK (version_number >= 1)`
- `instrument_id UUID NOT NULL FK(instruments.id)`
- `provider_id UUID NOT NULL FK(data_providers.id)`
- `source_dataset_id TEXT NULL`
- `data_origin TEXT NOT NULL CHECK (data_origin IN ('user_csv','synthetic','provider_api','licensed_vendor'))`
- `temporal_class TEXT NOT NULL CHECK (temporal_class IN ('historical','delayed','live','not_applicable'))`
- `is_synthetic BOOLEAN NOT NULL`
- `frequency TEXT NOT NULL CHECK (frequency IN ('1m','5m','15m','1h','1d','1w','1mo'))`
- `adjustment_method TEXT NOT NULL CHECK (adjustment_method IN ('raw','split_adjusted','total_return'))`
- `quote_currency TEXT NOT NULL`
- `effective_source_timezone TEXT NOT NULL`
- `effective_calendar_id TEXT NOT NULL`
- `effective_bar_label_convention TEXT NOT NULL`
- `effective_bar_convention_status TEXT NOT NULL`
- `content_hash CHAR(64) NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$')`
- `retrieved_at TIMESTAMPTZ NOT NULL`
- **Checks:**
  - ADR-003 orthogonality: `(data_origin = 'synthetic' AND is_synthetic = TRUE AND temporal_class = 'not_applicable') OR (data_origin <> 'synthetic' AND is_synthetic = FALSE AND temporal_class <> 'not_applicable')`
  - Bar convention pairing: `(effective_bar_label_convention = 'unconfirmed') = (effective_bar_convention_status = 'unconfirmed')`
  - Revision consistency: `(parent_dataset_id IS NULL AND version_number = 1) OR (parent_dataset_id IS NOT NULL AND version_number > 1)`
- **Indexes:** `INDEX(instrument_id, frequency, retrieved_at DESC)`, `INDEX(content_hash)`, `INDEX(parent_dataset_id)` WHERE non-null.
- **Note on content hash uniqueness:** Multiple uploads of identical bytes may create distinct immutable `Dataset` records (e.g., different rights attestation or re-import) or deduplicate via `DataImportJob.idempotency_key` (`OD-2.6-06`).

### 2.3 `ohlcv_observations` (Immutable)
- `id UUID PK`
- `dataset_id UUID NOT NULL FK(datasets.id) ON DELETE RESTRICT`
- `source_row_number INTEGER NOT NULL CHECK (source_row_number >= 1)`
- `ts_utc TIMESTAMPTZ NULL` *(NULL when daily bar convention is unconfirmed)*
- `session_date DATE NULL`
- `source_timestamp TEXT NOT NULL CHECK (length(source_timestamp) >= 1)` *(verbatim raw string)*
- `source_tz TEXT NULL`
- `open NUMERIC(64,18) NOT NULL CHECK (open > 0)` *(see `OD-2.6-04`)*
- `high NUMERIC(64,18) NOT NULL CHECK (high > 0)`
- `low NUMERIC(64,18) NOT NULL CHECK (low > 0)`
- `close NUMERIC(64,18) NOT NULL CHECK (close > 0)`
- `volume NUMERIC(64,18) NULL CHECK (volume >= 0)`
- `volume_status TEXT NOT NULL CHECK (volume_status IN ('present','zero','declared_null','missing_upstream'))`
- `disposition TEXT NOT NULL CHECK (disposition IN ('accepted','warning','quarantined','rejected'))` *(preserves Step 2.5 row disposition; see `OD-2.6-07`)*
- `issue_codes JSONB NOT NULL DEFAULT '[]'::jsonb` *(array of rule code strings)*
- `revision_of UUID NULL FK(ohlcv_observations.id) ON DELETE RESTRICT`
- **Checks:**
  - Volume status consistency:
    - `(volume IS NULL AND volume_status IN ('declared_null','missing_upstream'))`
    - `OR (volume = 0 AND volume_status = 'zero')`
    - `OR (volume > 0 AND volume_status = 'present')`
  - **Intentionally NO `CHECK (high >= low)`** so questionable OHLCV rows remain persistable for diagnostics/quarantine (ADR-016 / Step 2.1 / Step 2.5).
- **Uniqueness (`OD-2.6-05`):**
  - `UNIQUE(dataset_id, source_row_number)` — **mandatory** (always true for valid raw input ordering).
  - **Recommended:** **Partial** unique index `UNIQUE(dataset_id, ts_utc) WHERE ts_utc IS NOT NULL AND disposition IN ('accepted','warning')` so **eligible/valid** rows are unique by timestamp while **quarantined/rejected** duplicate timestamps remain persistable for audit!

### 2.4 `fx_rates` (Immutable)
- `id UUID PK`, `dataset_id UUID NOT NULL FK(datasets.id)`, `currency_pair_id UUID NOT NULL FK(currency_pairs.id)`, `ts_utc TIMESTAMPTZ NOT NULL`, `source_timestamp TEXT NOT NULL`, `source_tz TEXT NULL`, `rate NUMERIC(64,18) NOT NULL CHECK (rate > 0)`, `is_inverted BOOLEAN NOT NULL DEFAULT FALSE`.
- `UNIQUE(dataset_id, currency_pair_id, ts_utc)`.

### 2.5 `data_import_jobs` (Controlled Mutable)
- `id UUID PK`
- `dataset_id UUID NULL FK(datasets.id) ON DELETE RESTRICT` *(**write-once**: `NULL -> valid UUID` permitted once)*
- `provider_id UUID NOT NULL FK(data_providers.id)`
- `status TEXT NOT NULL CHECK (status IN ('pending','running','completed','quarantined','failed'))`
- `file_name TEXT NULL`
- `file_hash CHAR(64) NULL CHECK (file_hash IS NULL OR file_hash ~ '^[0-9a-f]{64}$')`
- `rows_received INTEGER NOT NULL DEFAULT 0 CHECK (rows_received >= 0)`
- `rows_accepted INTEGER NOT NULL DEFAULT 0 CHECK (rows_accepted >= 0)`
- `rows_rejected INTEGER NOT NULL DEFAULT 0 CHECK (rows_rejected >= 0)`
- `idempotency_key TEXT NULL`
- `error_code TEXT NULL` *(failure metadata for `failed` state)*
- `error_message TEXT NULL`
- `created_at TIMESTAMPTZ NOT NULL`
- `started_at TIMESTAMPTZ NULL`
- `completed_at TIMESTAMPTZ NULL`
- **Checks:** `completed_at IS NULL OR completed_at >= created_at`; `started_at IS NULL OR started_at >= created_at`.
- **Unique index:** `UNIQUE(idempotency_key) WHERE idempotency_key IS NOT NULL`.

### 2.6 `validation_results` (Append-Only)
- `id UUID PK`
- `dataset_id UUID NOT NULL FK(datasets.id) ON DELETE RESTRICT`
- `validator_version TEXT NOT NULL CHECK (length(validator_version) >= 1)`
- `outcome TEXT NOT NULL CHECK (outcome IN ('valid','quarantined','rejected'))`
- `critical_count INTEGER NOT NULL CHECK (critical_count >= 0)`
- `high_count INTEGER NOT NULL CHECK (high_count >= 0)`
- `medium_count INTEGER NOT NULL CHECK (medium_count >= 0)`
- `low_count INTEGER NOT NULL CHECK (low_count >= 0)`
- `checked_at TIMESTAMPTZ NOT NULL`

### 2.7 `validation_run_summaries` (Append-Only Companion — Recommended, `OD-2.6-07`)
Preserves every `NormalizationAndValidationReport` field absent from `schemas.ValidationResult` without altering Step 2.1's `ValidationResult` schema:
- `validation_result_id UUID PK FK(validation_results.id) ON DELETE RESTRICT`
- `informational_count INTEGER NOT NULL CHECK (informational_count >= 0)`
- `issues_truncated BOOLEAN NOT NULL`
- `total_issue_count INTEGER NOT NULL CHECK (total_issue_count >= 0)`
- `accepted_count INTEGER NOT NULL CHECK (accepted_count >= 0)`
- `warning_count INTEGER NOT NULL CHECK (warning_count >= 0)`
- `quarantined_count INTEGER NOT NULL CHECK (quarantined_count >= 0)`
- `rejected_count INTEGER NOT NULL CHECK (rejected_count >= 0)`
- `effective_bar_convention_status TEXT NOT NULL CHECK (effective_bar_convention_status IN ('confirmed','unconfirmed'))`
- `normalization_version TEXT NOT NULL`
- `CHECK (issues_truncated = FALSE OR outcome_not_valid_enforced_in_service)` *(enforced via trigger/service: if `issues_truncated=TRUE`, linked `validation_results.outcome` must not be `'valid'`).*

### 2.8 `data_quality_issues` (Immutable)
- `id UUID PK`, `validation_result_id UUID NOT NULL FK(validation_results.id) ON DELETE RESTRICT`, `severity TEXT NOT NULL CHECK (severity IN ('CRITICAL','HIGH','MEDIUM','LOW','INFORMATIONAL'))`, `rule_code TEXT NOT NULL`, `row_number INTEGER NULL CHECK (row_number >= 1)`, `field_name TEXT NULL`, `message TEXT NOT NULL`, `raw_value TEXT NULL`.

### 2.9 `provenance_records` (Immutable)
- `id UUID PK`, `dataset_id UUID UNIQUE NOT NULL FK(datasets.id) ON DELETE RESTRICT`, `data_origin TEXT NOT NULL`, `temporal_class TEXT NOT NULL`, `is_synthetic BOOLEAN NOT NULL`, `provider_id UUID NOT NULL FK(data_providers.id)`, `source_reference TEXT NOT NULL`, `licence_id TEXT NULL`, `rights_attested_at TIMESTAMPTZ NULL`, `rights_attestation_scope TEXT NULL`, `rights_attestation_actor TEXT NULL`, `rights_attestation_note TEXT NULL`, `content_hash CHAR(64) NOT NULL`, `created_at TIMESTAMPTZ NOT NULL`.
- Same ADR-003 `CHECK` constraint as `datasets`.

## 3. Decimal Precision Analysis (`OD-2.6-04`)
Step 2.5 `decimal_parser.py` accepts:
- `MAX_NUMERIC_STRING_LENGTH = 64`
- `MAX_SIGNIFICANT_DIGITS = 28`
- `MAX_SCALE = 18`
- `MIN_EXPONENT = -18`, `MAX_EXPONENT = 18`

A value with 28 significant digits and exponent `+18` (e.g., `9.99...9e+45` boundary) has up to `28 + 18 = 46` integer digits! Combined with `scale = 18`, **naive `NUMERIC(28, 18)` (only 10 integer digits) or `NUMERIC(38, 18)` (20 integer digits) will silently overflow valid inputs.**
- **Recommended:** `NUMERIC(64, 18)` — accommodates all 46 integer digits and all 18 fractional digits accepted by Step 2.5 with **zero rounding and zero overflow**.
- **Alternative:** Unconstrained `NUMERIC` (arbitrary precision) with application validation + `CHECK (isfinite_not_needed_for_pg_numeric)`. Note: PostgreSQL `NUMERIC` allows `NaN`/`Infinity` in PG 14+ unless blocked by `CHECK (col <> 'NaN'::numeric AND col <> 'Infinity'::numeric AND col <> '-Infinity'::numeric)`! Step 2.6 must explicitly block `NaN`/`Inf` in SQL `CHECK` constraints regardless of precision choice.
