# Phase 2, Step 2.2 — Adapter Contract Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Proposed Package Layout (Within `src/quantlab/market_data/providers/`)
- `base.py` — `BaseDataProvider`, `HistoricalBarFetcher`, `ProviderCapabilities`, `HistoricalOhlcvRequest`, `HistoricalOhlcvAcquisitionResult`, `RawBarRecord`, `SymbolMapping`.
- `errors.py` — typed provider error hierarchy with explicit `retryable: bool` and `error_code: str`.
- `__init__.py` — public exports.

*(Zero provider implementations in Step 2.2: CSV is Step 2.3; Synthetic is Step 2.4.)*

## 2. Core Data Contracts (Pydantic v2 / Frozen DTOs)

### `ProviderCapabilities` (`frozen=True`)
- `provider_code: str`
- `default_origin: DataOrigin`
- `licence_status: LicenceStatus`
- `supported_frequencies: frozenset[Frequency]`
- `supported_markets: frozenset[str]` *(empty allowed if open-ended like user CSV)*
- `supports_historical_fetch: bool`
- `supports_file_upload: bool`
- `supports_volume: bool`
- `declares_no_volume: bool`
- `requires_auth: bool`
- `max_rows_per_request: int | None`

### `SymbolMapping` (`frozen=True`)
- `instrument_id: UUID`
- `canonical_symbol: str`
- `provider_code: str`
- `provider_symbol: str`
- `declared_source_timezone: str | None` *(IANA validated when present)*
- `bar_label_convention: BarLabelConvention`
- `bar_convention_status: BarConventionStatus`

### `HistoricalOhlcvRequest` (`frozen=True`)
- `mapping: SymbolMapping`
- `start_utc: datetime` *(UTC-aware)*
- `end_utc: datetime` *(UTC-aware, `> start_utc`)*
- `frequency: Frequency`
- `temporal_class: TemporalClass` *(explicit; never defaulted for real data)*
- `max_rows: int | None = None` *(positive when set)*
- `timeout_seconds: float = 30.0` *(positive, bounded)*

### `RawBarRecord` (`frozen=True`, deeply immutable payload)
- `source_row_number: int` (`>= 1`)
- `source_timestamp: str` *(verbatim raw string/value without timezone rewriting)*
- `payload: Mapping[str, JsonValue]` *(recursively frozen into `types.MappingProxyType` for dicts and `tuple` for lists; scalars limited to strict JSON-compatible `None | bool | int | float | str` — zero new dependencies)*
  - **Strict JSON scalar validation (recursive, both `payload` and `source_metadata`):**
    - Explicitly rejects `float("nan")`, `float("inf")`, and `float("-inf")` via `math.isfinite()` at **any** nesting depth (never silently converted to `null`, strings, or defaults).
    - Rejects arbitrary Python objects, `datetime`, functions, non-string dict keys, and `bytes`.
    - Raises non-retryable `MalformedResponseError` when unsupported or non-finite values originate from a provider response.
  - **Numeric strings preserved verbatim:** String values (e.g., `"100.50"`, `"NaN"`, `"Infinity"`, `""`) remain untouched raw `str` values inside `payload` so Stage 3 normalization and Stage 4 quality validation can detect, record, and quarantine/reject them without silent loss.
  - **No normalization during acquisition:** keys, insertion order, casing, and numeric representation are preserved verbatim as received.
- **Serialization boundary (read-only vs. JSON-serializable copy):**
  - Provide a pure stdlib helper `to_json_compatible(value)` (converting `MappingProxyType` → plain `dict` and `tuple` → plain `list` recursively without mutating the immutable acquisition record).
  - Canonical serialization uses `json.dumps(to_json_compatible(...), sort_keys=True, allow_nan=False, separators=(",", ":"))` for deterministic hashing, raw-ingestion persistence, and debugging (while `payload` itself retains original key order for inspection).
  - Any serialization error (e.g., `TypeError`, `ValueError` from `allow_nan=False`) fails loudly as non-retryable `MalformedResponseError` — never silently dropped or approximated.

### `HistoricalOhlcvAcquisitionResult` (`frozen=True`, deeply immutable)
- `provider_code: str`
- `mapping: SymbolMapping`
- `data_origin: DataOrigin`
- `temporal_class: TemporalClass`
- `is_synthetic: bool` *(orthogonal invariant enforced via `quantlab.schemas.validate_classification_invariants`)*
- `frequency: Frequency`
- `retrieved_at: datetime` *(UTC-aware)*
- `source_timezone: str | None` *(IANA validated if non-null; `None` means unknown — never defaulted to UTC)*
- `bar_label_convention: BarLabelConvention`
- `bar_convention_status: BarConventionStatus`
- `declares_no_volume: bool = False`
- `raw_bars: tuple[RawBarRecord, ...]`
- `source_metadata: Mapping[str, JsonValue]` *(recursively frozen with `MappingProxyType`/`tuple`; sanitized — no secrets/tokens/headers)*
- `capability_notes: tuple[str, ...] = ()`

## 3. Contract Invariants, Malformed-Record Policy & Timestamp Semantics
1. **Single authoritative classification helper (Owner Decision):** Reuse `validate_classification_invariants` exported publicly from `quantlab.schemas` (no duplicated rule inside `providers/base.py`). Orthogonal `(data_origin, temporal_class, is_synthetic)` consistency enforced identically to Step 2.1.
2. **Metadata precedence (evaluated independently per dimension):**
   - `source_timezone` *(IANA declaration hierarchy only)*: request/dataset explicit declaration > provider `DataSource` declaration > canonical `Exchange` > `Instrument`. *(Embedded timestamp offsets and `Z` are **observation-level timestamp information**, NOT `source_timezone` declarations.)*
   - `bar_label_convention`: request/dataset explicit declaration > provider `DataSource` declaration *(never inferred from UTC offset or generic `Instrument` default)*.
   - `calendar_id`: request/dataset explicit declaration > provider `DataSource` declaration > `Exchange` > `Instrument`.
   - `frequency`: request/dataset explicit declaration > provider `DataSource` declaration *(never inferred silently from row spacing)*.
3. **Conflict rule (fail loudly):** If two **explicit** declarations disagree (e.g., `SymbolMapping` declares `Asia/Karachi` while source payload/request declares `UTC` without an explicit override flag, or conflicting `bar_label_convention`), raise `InvalidSourceMetadataError` rather than silently overriding.
4. **Timestamp & timezone semantics (5 distinct concepts — never conflated):**
   - **Verbatim `source_timestamp`:** exact raw text received from source (e.g., `"2026-12-22"`, `"2026-12-22T15:00:00+05:00"`), preserved unchanged.
   - **Embedded UTC offset:** an explicit offset or `Z` present inside `source_timestamp`. **Never** silently overwritten by a declared `source_timezone`; if both are explicit and disagree for the bar's instant/source, raise `InvalidSourceMetadataError`. An offset alone does **not** identify an IANA `source_timezone` (e.g., `+05:00` is ambiguous across zones/DST).
   - **Declared `source_timezone`:** explicit IANA timezone identifier (e.g., `"Asia/Karachi"`), or `None` when genuinely unknown — adapters must **never** silently substitute `"UTC"`.
   - **Normalized `ts_utc`:** computed strictly outside adapters in **Stage 3 Normalization** (`Step 2.5`), never during Stage 1 acquisition.
   - **Market calendar & session interpretation:** separate from timezone conversion; unconfirmed daily-bar conventions (`UNCONFIRMED`) never invent open/close instants even when a timezone is known.
5. **Deterministic malformed-record policy (no silent repair, sort, discard, or synthesis):**

| Record / Response Category | Stage | Exact Behavior |
|---|---|---|
| Transport failure (timeout, HTTP `5xx`, `429`) or unparseable response envelope (invalid JSON/CSV structure) | Stage 1 (Acquisition) | **Fail acquisition** with typed `ProviderError` (`NetworkTimeoutError`, `ProviderUnavailableError`, `RateLimitError`, or `MalformedResponseError`). |
| Record cannot be structurally represented (non-mapping row, non-JSON-serializable value, missing raw timestamp/row index) | Stage 1 (Acquisition) | **Fail acquisition** with non-retryable `MalformedResponseError` (no partial silent drop). |
| Structurally representable record with invalid financial values (e.g., negative price, malformed numeric string) or questionable OHLCV geometry (`high < low`) | Stage 1 → Stage 3/4 | **Preserve raw record** in `raw_bars` untouched; **Stage 4** records `DataQualityIssue` and quarantines/rejects per policy (never silently repaired, never `analytical_eligible=True`). |
| Valid record with missing optional fields (e.g., nullable `volume` / OTC gold) | Stage 1 → Stage 3/4 | **Preserve raw record** untouched; Stage 3/4 assigns explicit `volume_status` (`declared_null` / `missing_upstream`). |

6. `end_utc` must be strictly greater than `start_utc`.
7. Errors and `source_metadata` must never include API keys, bearer tokens, cookies, or raw `Authorization` headers.

## 4. Compatibility with Existing `MarketDataProvider` (Owner Decision)
Because repository inspection confirmed `MarketDataProvider` has **0 implementations and 0 callers** across `src/` and `tests/`, it is **replaced cleanly** with `BaseDataProvider` + `HistoricalBarFetcher`. No deprecated alias will be retained.
