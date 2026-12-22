# Phase 2, Step 2.7 — Market Data API Reference & Implementation Audit

> **Status: `IMPLEMENTED (2026-12-23) — AWAITING OWNER ACCEPTANCE`**
> *Scope: FastAPI integration layer over accepted Steps 2.1–2.6.*

## 1. Endpoint Reference (`/api/v1`)

| Method | Endpoint | Purpose | Key Params / Body | Response / Status |
|---|---|---|---|---|
| `GET` | `/api/v1/instruments` | List instruments from authoritative ADR-006 registry | Optional: `asset_class`, `exchange`, `market`, `availability`, `is_active` | `200` list of `InstrumentRegistryEntry` (`PSO`, `HBL`, `OGDC`, `MEBL`, `XAUUSD`, `BTCUSDT`, `ETHUSDT`; `AAPL`/`EURUSD` removed) |
| `GET` | `/api/v1/instruments/{identifier}` | Retrieve single instrument by UUID or case-insensitive symbol | Path `identifier` | `200` `InstrumentRegistryEntry` / `404` unknown |
| `POST` | `/api/v1/datasets/csv/upload` | **Primary** multipart/form-data CSV upload (`UploadFile`, chunked 1 MiB streaming read capped at 10 MB, safe close) | `file` + form fields + optional `Idempotency-Key` | `201` `ImportDatasetResponse` / `403`/`409`/`413`/`422`/`500`/`503` |
| `POST` | `/api/v1/datasets/csv/import` | JSON compatibility wrapper delegating to the exact same `import_csv_bytes()` path | JSON `CsvImportRequest` + optional `Idempotency-Key` | `201` `ImportDatasetResponse` / `403`/`409`/`413`/`422`/`500`/`503` |
| `POST` | `/api/v1/datasets/synthetic` | Generate, validate, and persist deterministic GBM synthetic OHLCV | JSON `SyntheticDatasetApiRequest` (explicit integer `seed`, `starting_price`, `mu_annual`, `sigma_annual`, `periods_per_year`, `n_bars`, `frequency`, `start_ts_utc`, `wick_vol_ratio`) | `201` `ImportDatasetResponse` (`is_synthetic=True`, `synthetic_notice`) |
| `GET` | `/api/v1/datasets` | List immutable datasets with metadata filters | `instrument_id`, `frequency`, `data_origin`, `temporal_class`, `is_synthetic`, `limit` (1–200) | `200` `DatasetPageDTO` |
| `GET` | `/api/v1/datasets/{dataset_id}` | Dataset detail incl. provenance & derived 5-gate eligibility | Path UUID `dataset_id` | `200` `DatasetDetailDTO` / `404` |
| `GET` | `/api/v1/datasets/{dataset_id}/quality-report` | Latest append-only validation result, summary & issues (inspection access) | Path UUID `dataset_id` | `200` `QualityReportDTO` / `404` |
| `GET` | `/api/v1/datasets/{dataset_id}/validation-history` | Full append-only validation run history for a dataset | Path UUID `dataset_id` | `200` `list[ValidationHistoryItemDTO]` / `404` |
| `GET` | `/api/v1/import-jobs` | List `DataImportJob` records with status/provider filters | `status`, `provider_id`, `limit` (1–200) | `200` `ImportJobPageDTO` |
| `GET` | `/api/v1/import-jobs/{job_id}` | Controlled-mutable `DataImportJob` status & lifecycle metadata | Path UUID `job_id` | `200` `ImportJobDTO` / `404` |
| `GET` | `/api/v1/datasets/{dataset_id}/observations` | 3-mode cursor-paginated OHLCV retrieval | `mode` (`eligible` default \| `validated` \| `raw`), `start_utc`, `end_utc`, `session_date_start`, `session_date_end`, `order_by` (`source_row` \| `ts_utc` \| `session_date`), `direction` (`asc` \| `desc`), `limit` (1–5000), `cursor` | `200` `ObservationPageDTO` / `404` / `422` |
| `GET` | `/api/v1/instruments/{identifier}/observations` | Instrument-scoped historical retrieval delegating to latest matching dataset for `(instrument, frequency)` | Path `identifier` + `frequency` + same mode/filter/cursor params | `200` `ObservationPageDTO` / `404` / `422` |

## 2. Cursor Pagination Contract
- Opaque URL-safe base64 JSON token (`v=1`) embedding `(scope_id, order_by, direction, filter_hash, last_source_row_number)` plus `last_ts_utc` or `last_session_date` when applicable.
- Strict lexicographic tie-breaking with `source_row_number`.
- Reusing a cursor with different dataset, ordering, direction, or query filters returns **`422 INVALID_CURSOR`**.
- `order_by=ts_utc` returns **`422 NULL_TIMESTAMP_ORDERING_NOT_ALLOWED`** when the dataset contains any `NULL ts_utc`.

## 3. Error Conventions
All service errors map to clean HTTP responses with `{"error_code": "...", "message": "..."}` — zero internal stack traces, credentials, or raw DB DSNs exposed.

## 4. Security, Licensing & Deferred Items
- **Authentication boundary:** Authentication/RBAC is **not** yet implemented (deferred to Phase 13). Keep local-only / loopback exposure boundary (`ADR-008` / Phase 2 design).
- **Multipart uploads:** `python-multipart` (`>=0.0.12`) is installed and locked in `uv.lock`. `POST /api/v1/datasets/csv/upload` streams chunks capped at `10 MB` (`413` on overflow) and closes `UploadFile` in `finally`; both multipart and JSON routes share one `import_csv_bytes()` path.
- **Data licensing (`ADR-008`):** Binance API remains internal dev/test only; PSX and commercial XAUUSD feeds require authorized providers; `XAUUSD` is explicitly OTC spot (never LBMA Gold Price); `USDT` is distinct from `USD`.
- **Immutable semantics (`ADR-018`):** Zero `PUT`/`PATCH`/`DELETE` endpoints exposed on datasets, observations, quality issues, or provenance records.
