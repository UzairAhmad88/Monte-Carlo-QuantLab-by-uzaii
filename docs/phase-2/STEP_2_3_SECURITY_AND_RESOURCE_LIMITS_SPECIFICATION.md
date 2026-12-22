# Phase 2, Step 2.3 — Security & Resource-Limit Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Resource Limits (`CsvParseOptions`, Configurable with Hard Upper Bounds)
| Limit | Default | Hard Upper Bound (Config Cannot Exceed) | When Measured / Header Rule |
|---|---|---|---|
| `max_file_bytes` | `10 * 1024 * 1024` (**10 MB**) | `50 * 1024 * 1024` (**50 MB**) | Checked **before** decoding or parsing; includes BOM & header bytes |
| `max_rows` | `100_000` data rows | `500_000` data rows | Iteratively enforced while reading; **header row excluded** from data-row count |
| `max_columns` | `64` columns | `256` columns | Checked on **header row** and every data row |
| `max_cell_length` | `1_024` chars | `4_096` chars | Checked on every header and data cell |

Oversized files, rows, columns, or cells fail immediately with non-retryable `MalformedResponseError` (no unbounded buffering). Unmapped columns are preserved inside these bounds.

## 2. CSV Formula-Injection Policy (Owner Decision)
- **Ingestion (`Step 2.3`):** Do **NOT** reject cells solely because they start with formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`). Preserve uploaded source values **unchanged**.
- Invalid mapped numeric values (e.g., `"=SUM(1,2)"` in `close`) are passed untouched to Stage 3/4 data-quality validation.
- QuantLab **never** executes formulas or evaluates spreadsheet expressions.
- **Export layer (future Phase 10/11):** Formula neutralization/escaping is strictly an export-layer responsibility when generating spreadsheet-compatible CSV files. No export implementation is included in Step 2.3.
- `file_name` is still sanitized (strip directory traversal `../`, `/`, `\`, control characters, cap length).

## 3. Binary & Malicious Input Protections
- Reject any raw payload containing null bytes (`\x00`).
- Reject invalid UTF-8 sequences strictly (`errors="strict"`).
- No `eval`, `exec`, dynamic imports, filesystem path reads (`pathlib.Path.open`), or network calls inside `CsvMarketDataProvider` (pure `bytes` in → immutable DTO out).
- **No secret leakage:** `source_metadata` and error messages contain only sanitized metadata (never full raw file contents or sensitive strings).

## 4. Rights Attestation Boundary (`ADR-008` — Owner Decision)
- `CsvRightsAttestation` requires explicit non-empty `scope` (e.g., `"internal_research_only"`), `actor`, `attested_at` (UTC-aware), and optional `note`.
- `LicenceStatus.CLEARED` applies **only** when this attestation is explicitly provided for the uploader's own permitted internal analytical use.
- The attestation is a **user assertion**, not independent legal verification; it does **not** establish commercial redistribution, public display, sublicensing, or resale rights; does **not** override provider restrictions/other licences; and commercial use requires separate rights review.
