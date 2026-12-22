# Phase 2, Step 2.3 — Test Strategy

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Isolation Policy
All Step 2.3 tests live in `tests/unit/test_csv_provider.py` and run **100% offline / zero-infrastructure** (in-memory `bytes` fixtures; zero disk writes, DB, network, API, or `.env` dependencies).

## 2. Required Test Matrix
1. **Valid CSVs:** standard UTF-8 comma CSV; UTF-8 with BOM (recorded in `source_metadata`, raw byte hash includes BOM); `;` and `\t` delimiters; CRLF/LF line endings; custom column mappings (case-insensitive, whitespace-trimmed headers); Decimal-precision strings preserved verbatim; optional `volume` omitted with `declares_no_volume=True`.
2. **Timestamp & metadata rules:** date-only `"2026-12-22"` preserved verbatim (not rejected, not converted); offset `"2026-12-22T15:00:00+05:00"` and `"Z"` preserved verbatim; `source_timezone=None` stays `None`; conflicting explicit metadata raises `InvalidSourceMetadataError`.
3. **Classification & provenance:** `data_origin=USER_CSV`, `is_synthetic=False`, explicit `temporal_class` required (missing rejected); deterministic SHA-256 over exact raw bytes; `rights_attestation` recorded in `source_metadata`; missing attestation rejected with `EntitlementRestrictedError`.
4. **No silent repair / Stage 1 vs. Stage 4 boundary:** invalid numeric strings (`"abc"`, `"NaN"`), negative prices (`"-5.0"`), questionable geometry (`high < low`), duplicate rows/timestamps, out-of-order timestamps, and empty `volume` cell (`""`) are all preserved untouched with original `source_row_number` order.
5. **Malformed / adversarial inputs:** empty file; header-only file; null bytes; invalid UTF-8; unclosed quote; mismatched column count; duplicate normalized headers; missing required mapped column; empty `source_timestamp`; exceeds `max_file_bytes`, `max_rows`, `max_columns`, `max_cell_length` (plus config exceeding hard upper bounds rejected); formula-prefixed values (`=CMD()`, `@SUM(1)`) **preserved unchanged** (not rejected or evaluated); unmapped columns preserved intact; path-traversal `file_name` (`../../etc/passwd`).
6. **Immutability & serialization:** returned `HistoricalOhlcvAcquisitionResult` is deeply immutable (`MappingProxyType`/`tuple`); `serialize_canonical_json` succeeds deterministically without mutating the record.
7. **Contract conformance:** `isinstance(provider, BaseDataProvider)` and `not isinstance(provider, HistoricalBarFetcher)`.
8. **Regression:** all `228` existing tests + new tests pass; `11/11` `.importlinter` contracts kept.
