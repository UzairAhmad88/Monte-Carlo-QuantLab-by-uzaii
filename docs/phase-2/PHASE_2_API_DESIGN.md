# Phase 2 — Market Data API Design (Revised)

| Field | Value |
|---|---|
| Status | **PROPOSED — NOT IMPLEMENTED** |
| Revision | Correction round (2026-12-22) per independent architecture review |
| Prefix | `/api/v1` (ADR-019 Proposed: RFC 9457 `application/problem+json` errors, cursor pagination) |
| Exposure boundary | **Local-only / single-owner MVP** — NOT suitable for external multi-user exposure (enforceable loopback + startup guard; auth deferred to Phase 13) |

---

## 1. Proposed Endpoint Matrix

| Method | Path | Request | Response | Key Validation & Error Cases | Pagination |
|---|---|---|---|---|---|
| `GET` | `/api/v1/instruments` | Optional: `asset_class`, `market`, `availability` | `CursorPage[InstrumentDTO]` *(currently flat list of 9)* | `422` invalid filter | Cursor |
| `GET` | `/api/v1/instruments/{instrument_id}` | Path UUID | `InstrumentDetailDTO` | `404` unknown | N/A |
| `POST` | `/api/v1/datasets/csv/preview` | Multipart CSV + column mapping + `source_timezone` + optional `bar_label_convention` | `ImportPreviewDTO` (first 20 rows + structural/quality issues; **no DB write**) | `400/413/422` bad encoding, missing column, size limit | N/A |
| `POST` | `/api/v1/datasets/csv/validate` | Multipart CSV + metadata + `Idempotency-Key` | `ValidationResultDTO` + `DataQualityIssue[]` (**no DB write**) | `422` structural error; returns `outcome`, `analytical_eligible` | N/A |
| `POST` | `/api/v1/datasets/csv/import` | Multipart CSV + `instrument_id`, **`temporal_class`** (explicit: `historical`\|`delayed`\|`live`), `quote_currency`, `frequency`, `calendar_id`, `source_timezone`, `bar_label_convention`, `rights_attestation` (`scope`, `actor`, `note`), `volume_nullable_declared`, `parent_dataset_id` (for revisions), `Idempotency-Key` | `201` (or `200` idempotent replay) `DataImportJobDTO` + `DatasetDTO` | `400` missing attestation; `409` conflicting key; `422` `CRITICAL` rejection or conflicting metadata declarations | N/A |
| `POST` | `/api/v1/datasets/synthetic` | `SyntheticDatasetRequest` (`instrument_id`, `starting_price`, **`mu_annual`** [GBM arithmetic drift], **`sigma_annual`**, `wick_vol_ratio`, `periods_per_year`, `n_bars`, `start_ts_utc`, `frequency`, `seed`) | `201` `DatasetDTO` (`data_origin="synthetic"`, `temporal_class="not_applicable"`, `is_synthetic=True` **immutable**) | `422` invalid params or overflow/underflow | N/A |
| `GET` | `/api/v1/datasets` | Query: `instrument_id`, `data_origin`, `temporal_class`, `is_synthetic`, `current_data_status`, `analytical_eligible` | `CursorPage[DatasetDTO]` | `422` invalid filter | Cursor |
| `GET` | `/api/v1/datasets/{dataset_id}` | Path UUID | `DatasetDetailDTO` (incl. `ProvenanceRecord`, `parent_dataset_id`, `version_number`, `effective_*` convention, **derived** `current_data_status` & `analytical_eligible`) | `404` unknown; `403` `pending_licence` (ADR-008) | N/A |
| `GET` | `/api/v1/datasets/{dataset_id}/observations` | Query: `start_utc`, `end_utc`, `session_date_start`, `session_date_end`, `order_by` (`source_row` \| `ts_utc` \| `session_date`), `direction` (`asc` \| `desc`, default `asc`), `limit` (max 5000), `cursor` *(opaque base64url JSON)* | `CursorPage[OhlcvObservationDTO]` (incl. `source_row_number`, `ts_utc` nullable if unconfirmed, `session_date`, `source_timestamp`, `volume_status`, `revision_of`, `next_cursor`) | `404` unknown; `403` `pending_licence`; `422` invalid range, `order_by=ts_utc` when any `ts_utc IS NULL`, or mismatched/invalid cursor | Deterministic composite cursor (§3 below) |
| `GET` | `/api/v1/datasets/{dataset_id}/quality-report` | Path UUID | `ValidationResultDTO` + `DataQualityIssue[]` (**inspection access even if quarantined/unconfirmed**) | `404` unknown | Cursor for issues |
| `POST` | `/api/v1/fx/import` | Multipart FX CSV + `source_timezone`, `rights_attestation` | `201` `DatasetDTO` + `ValidationResultDTO` | `400` missing attestation; `422` invalid/negative/duplicate rate | N/A |
| `GET` | `/api/v1/fx/rates` | Query: `base_currency`, `quote_currency`, `as_of_utc`, `max_staleness_hours` *(policy param)*, `allow_invert=false` | `FxRateDTO` (`rate` = quote per 1 base, `is_inverted`, `age_hours`, `source_timestamp`) | `404` missing pair; `422` stale rate or inversion disallowed | Optional range |

---

## 2. Dataset Eligibility Enforcement at Service Layer

- **Inspection / quality-report endpoints** may return `quarantined` or `unconfirmed` datasets for diagnostics.
- **Analytical consumption** (future simulation/pricing/risk services) **must** call `DatasetService.require_analytical_eligible(dataset_id)` checking `data_status == "valid"`, `bar_convention_status == "confirmed"`, and licence cleared.
- Rights attestation metadata is **NOT** treated as a commercial redistribution licence (ADR-008).

---

## 3. Deterministic Cursor Pagination Contract (Proposed — Not Implemented)

- **Default `order_by` when omitted:** `ts_utc` (`asc`) when `Dataset.effective_bar_convention_status == "confirmed"` (all `ts_utc IS NOT NULL`); otherwise `source_row` (`asc`).
- **Cursor key by ordering mode:**
  - `order_by = "source_row"`: cursor stores `{last_source_row_number}`.
  - `order_by = "ts_utc"`: cursor stores `{last_ts_utc, last_source_row_number}` (`source_row_number` breaks ties deterministically). Rejected with `422` if the dataset contains any `ts_utc IS NULL`.
  - `order_by = "session_date"`: cursor stores `{last_session_date, last_source_row_number}` (`source_row_number` breaks ties when multiple observations share a session date).
- **Continuation semantics:** Strict lexicographic tuple comparison — `(sort_key, source_row_number) > (cursor_key, cursor_source_row)` for `direction="asc"` and `<` for `direction="desc"` — guaranteeing zero skipped or duplicated rows across pages.
- **Cursor binding & validation:** Every opaque cursor also embeds `(dataset_id, order_by, direction, filter_hash)`. Reusing a cursor with a different dataset ID, sort order, direction, or query filters returns **`422`**.
- **Null handling:** `order_by="ts_utc"` refuses datasets with null `ts_utc` (`422`); `session_date` is required for `1d` bars; `source_row_number` is always `NOT NULL` and unique per `dataset_id`.

---

## 4. Network-Binding Boundary Note

`TRUSTED_HOSTS` validates HTTP `Host` headers only — it does **NOT** control which network interface the ASGI server binds to (nor does `API_BIND_HOST` satisfy `SEC-F02` port enforcement, which remains deferred to Phase 15). See `PHASE_2_ARCHITECTURE_PROPOSAL.md §3` for the proposed `API_BIND_HOST` contract (unset → `127.0.0.1`; explicit empty/malformed rejected; literal loopback IPs `127.0.0.1`/`::1` preferred; non-loopback refused without auth) and the external process-manager bypass limitation.
