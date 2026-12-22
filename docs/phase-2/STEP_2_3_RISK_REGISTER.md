# Phase 2, Step 2.3 — Risk Register

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

| ID | Risk | Severity | Existing Ref | Mitigation |
|---|---|---|---|---|
| `S2.3-R-01` | Memory exhaustion from unbounded CSV upload, wide rows, or huge cell | High | `P2-R-07`, `R-10` | Enforce `max_file_bytes` (10 MB) before decode; iterate row-by-row with `max_rows` (100k), `max_columns` (64), `max_cell_length` (1024) |
| `S2.3-R-02` | CSV formula injection executes when data is later exported to spreadsheets | High | Security | Preserve verbatim at ingestion (never execute/evaluate); neutralize/escape at the **future export layer** (Phase 10/11) |
| `S2.3-R-03` | Rights attestation mistaken for a commercial redistribution licence | Critical | `ADR-008`, `P2-R-01` | Explicit docstring/metadata tag distinguishing user attestation from commercial licence |
| `S2.3-R-04` | Binary precision loss from parsing prices through `float()` | High | `DATA_QUALITY_SPECIFICATION.md` | Keep all cell values as verbatim `str` in Stage 1/2; parse strictly with `Decimal` in Stage 3 |
| `S2.3-R-05` | Silent coercion collapses omitted volume, empty cell `""`, and `"0"` | Medium | `P2-R-04` | Preserve distinct `None` (`declares_no_volume=True`), `""` (missing cell), and `"0"` |
| `S2.3-R-06` | Silent sorting/deduplication hides provider ordering or duplicate defects | High | `P2-R-03` | Preserve exact incoming `source_row_number` order for Stage 4 validation |
| `S2.3-R-07` | BOM stripping alters raw content hash across re-uploads | Medium | Reproducibility | Compute `content_sha256` on exact unmodified input `bytes` before stripping BOM |
| `S2.3-R-08` | User CSV `licence_status` policy ambiguity with `check_production_entitlement()` | High | `ADR-008`, Step 2.2 | **Resolved (Owner Decision):** `LicenceStatus.CLEARED` applies only with explicit uploader attestation for permitted internal analytical use (never redistribution/resale/public display) |
