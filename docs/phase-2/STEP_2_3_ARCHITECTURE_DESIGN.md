# Phase 2, Step 2.3 — CSV Provider Architecture Design

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Position in the Six-Stage Pipeline (`ADR-016`)
`CsvMarketDataProvider` implements **Stage 1 (Source Acquisition) → Stage 2 (Raw Ingestion)** only:
- Implements `BaseDataProvider` (**NOT** `HistoricalBarFetcher` — `HistoricalBarFetcher` models pull-based remote window queries `fetch_historical_ohlcv(start_utc, end_utc)`, which is inappropriate for caller-supplied uploaded bytes with column mappings and rights attestations).
- **Proposed public ingestion method signature:**
  ```python
  def acquire_from_bytes(
      self,
      request: CsvAcquisitionRequest,
  ) -> HistoricalOhlcvAcquisitionResult: ...
  ```
  `CsvAcquisitionRequest` (`frozen=True`) carries: `raw_bytes: bytes`, `file_name: str`, `mapping: SymbolMapping`, `temporal_class: TemporalClass`, `frequency: Frequency`, `source_timezone: str | None`, `bar_label_convention: BarLabelConvention`, `bar_convention_status: BarConventionStatus`, `calendar_id: str | None`, `column_mapping: CsvColumnMapping`, `parse_options: CsvParseOptions`, `rights_attestation: CsvRightsAttestation`, `declares_no_volume: bool = False`, and `retrieved_at: datetime` (UTC-aware).
- **ADR-016 flow:** Uploaded bytes → `acquire_from_bytes()` → deeply immutable `HistoricalOhlcvAcquisitionResult` (Stages 1–2) → Stage 3 normalization (`Step 2.5`) → Stage 4 quality validation (`Step 2.5`) → Stage 5 PostgreSQL persistence & provenance (`Step 2.6`) → Stage 6 eligible-only retrieval (`Step 2.7`). Future orchestration consumes the standard `HistoricalOhlcvAcquisitionResult` without depending on CSV internals.
- Returns a deeply immutable `HistoricalOhlcvAcquisitionResult` containing:
  - `data_origin = DataOrigin.USER_CSV`
  - `is_synthetic = False`
  - `temporal_class` (explicitly required — **never** defaulted to `historical`)
  - `raw_bars: tuple[RawBarRecord, ...]` preserving exact `source_row_number` (`>= 1` data row order), verbatim `source_timestamp: str`, mapped canonical keys, **and the complete original row including all unmapped columns** in frozen `MappingProxyType` payloads (original raw values untouched).
  - `source_metadata` containing `file_name` (sanitized), `content_sha256` (raw bytes SHA-256), `encoding`, `delimiter`, `header_row_original`, `column_mapping`, `rights_attestation` (explicitly tagged as user assertion — NOT independent legal verification or commercial licence), `row_count`, and `declares_no_volume`.
- **Does NOT:** convert `source_timestamp` into `ts_utc`, run `validate_ohlcv()`, check OHLC bar geometry, sort rows, drop bad rows, discard unmapped columns, execute formulas, or write to PostgreSQL.

## 2. Proposed Module Layout (Zero New Dependencies)
- `src/quantlab/market_data/providers/csv_provider.py` *(new in Step 2.3 implementation)* — `CsvMarketDataProvider`, `CsvColumnMapping`, `CsvParseOptions`, `CsvRightsAttestation`, `CsvAcquisitionRequest`, plus pure stdlib parsing/security helpers.
- `src/quantlab/market_data/providers/__init__.py` — export new public symbols.
- `tests/unit/test_csv_provider.py` *(new)* — comprehensive offline unit/adversarial tests.

## 3. Compatibility & ADR Alignment
- **`ADR-008` (Licensing — Owner Decision):** User CSV uses `LicenceStatus.CLEARED` **only** where the uploader explicitly attests they hold the necessary rights for their own permitted internal analytical use. The attestation is a user assertion (not independent legal verification), does **not** establish commercial redistribution, public display, sublicensing, or resale rights, does **not** override provider restrictions/other licences, must be retained in provenance with its scope, and commercial use requires separate rights review. Step 2.2's entitlement gate and enums remain unchanged.
- **`ADR-003` / Step 2.1:** Orthogonal `(USER_CSV, explicit temporal_class, False)` enforced via shared `validate_classification_invariants()`.
- **`ADR-010` / `ADR-018`:** Zero database code in Step 2.3; output DTOs are deeply immutable for Step 2.6 persistence.
- **No overlap with Step 2.5:** `ohlcv.py` untouched; `daily.py` and quality validation service stay in Step 2.5.
