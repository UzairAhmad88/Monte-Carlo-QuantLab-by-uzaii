# Phase 2, Step 2.8 — FX CSV Infrastructure Reference & Audit

> **Status: `IMPLEMENTED (2026-12-23) — PENDING PG 16 CI VERIFICATION`**
> *Scope: User-uploaded FX CSV ingestion, validation, PostgreSQL persistence & retrieval.*

## 1. Convention & Format
- **Rate direction (ADR-004):** `rate = quote_currency / base_currency` (e.g., `USD/PKR = 280.00` means 1 USD = 280.00 PKR).
- **Zero silent inversion:** Querying `PKR/USD` against a `USD/PKR` dataset returns empty — never silently inverted.
- **Zero float intermediaries:** Parsed via `parse_exact_decimal()` and stored in PostgreSQL `NUMERIC(64,18)` with `CHECK` rejecting `NaN`/`Infinity`.
- **Example CSV format:**
  ```csv
  base_currency,quote_currency,rate,timestamp
  USD,PKR,280.123456789012345678,2026-12-22T10:00:00Z
  ```
- Column names are configurable via `FxCsvColumnMapping`; formula-like strings are preserved untouched as untrusted data.

## 2. Database Migration (`0004_fx_rate_audit_cols`)
- Revisions: `0004_fx_rate_audit_cols` (22 chars ≤ 32) ← `0003_role_privileges`.
- Adds `source_row_number`, `session_date`, `disposition`, and `issue_codes` to `quantlab.fx_rates`.
- Makes `ts_utc` nullable so unresolved date-only FX rows never fabricate midnight.
- Replaces unconditional `uq_fx_rates_dataset_pair_ts_utc` with non-unique audit indexes + partial unique eligible indexes matching `ohlcv_observations`.

## 3. API Endpoints (`/api/v1/fx`)
| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/v1/fx/upload` | Streaming multipart FX CSV upload (1 MiB chunks, 10 MB cap, safe close) |
| `GET` | `/api/v1/fx/rates` | Cursor-paginated FX rate retrieval (`dataset_id`, `base_currency`, `quote_currency`, `mode=eligible\|validated\|raw`, date/ts bounds, `order_by`, `direction`, `limit`, `cursor`) |

## 4. Security, Licensing & Known Limitations
- User-uploaded FX CSV only; no commercial FX vendor integrated (`ADR-008`).
- Uploader rights attestation does not constitute legal verification or grant redistribution rights.
- Portfolio valuation, currency triangulation, interpolation, and staleness-policy lookup remain deferred to future analytics work.
