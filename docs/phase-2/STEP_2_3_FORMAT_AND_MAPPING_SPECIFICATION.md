# Phase 2, Step 2.3 — CSV Format & Column-Mapping Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Supported File Format
- **Input type:** Raw `bytes` (bounded; API multipart handling deferred to Step 2.7).
- **Encoding:** UTF-8 strict (optional leading UTF-8 BOM `\xef\xbb\xbf` stripped explicitly and recorded in `source_metadata`). Reject UTF-16/Latin-1/binary payloads (null bytes `\x00` or invalid UTF-8) with `MalformedResponseError`.
- **Line endings:** Universal `\r\n`, `\n`, or `\r` handled by stdlib `csv.reader`.
- **Delimiter:** Explicit allowlist: `,` (default), `;`, `\t` (tab). No silent heuristic guessing that could mis-split values.
- **Quoting:** Standard RFC 4180 double-quote escaping (`"`). Unclosed quotes / malformed CSV syntax fail with `MalformedResponseError`.

## 2. Required & Optional Columns (`CsvColumnMapping`)
- **Required logical fields (must each map to a unique existing column header):**
  - `timestamp` (mapped to `RawBarRecord.source_timestamp`)
  - `open`
  - `high`
  - `low`
  - `close`
- **Optional logical fields:**
  - `volume` (may be omitted when `declares_no_volume=True`, e.g., OTC spot gold)
- **Unmapped CSV columns (Owner Decision):** The complete original header and **all** row values — including unmapped columns — **MUST be preserved** in each `RawBarRecord.payload` (immutable provider-native mapping alongside the mapped canonical raw keys). Source information is never silently discarded. Memory/size bounds are enforced by `max_file_bytes`, `max_rows`, `max_columns`, and `max_cell_length`.

## 3. Header Normalization Rules
- Strip leading/trailing whitespace and optional UTF-8 BOM on header names for matching.
- Case-insensitive matching **only** when unambiguous; duplicate normalized headers (e.g., `"Close"` and `"close"`) fail loudly with `MalformedResponseError`.
- Store original unmodified header list in `source_metadata["header_row_original"]`.
- Missing required mapped column or ambiguous match raises `MalformedResponseError` with actionable field name.

## 4. Instrument, Frequency & Classification Requirements
- Explicit `SymbolMapping` (canonical `instrument_id`/`canonical_symbol`, `provider_symbol`).
- Explicit `frequency: Frequency` — **never** inferred from row spacing.
- Explicit `temporal_class` (`historical` | `delayed` | `live`) — **never** defaulted to `historical`.
- Explicit `source_timezone: str | None` (`None` allowed = unknown; **never** defaulted to `"UTC"`).
- Explicit `bar_label_convention` + `bar_convention_status` (`UNCONFIRMED` stays `UNCONFIRMED`).
- Deterministic content hash: `hashlib.sha256(raw_bytes).hexdigest()` computed over exact unmodified input bytes (before BOM stripping or line-ending normalization).
