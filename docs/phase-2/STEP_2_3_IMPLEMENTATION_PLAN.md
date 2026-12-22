# Phase 2, Step 2.3 — Implementation Plan

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Exact Scope (When Authorized)
- **New:** `src/quantlab/market_data/providers/csv_provider.py` — `CsvColumnMapping`, `CsvParseOptions`, `CsvRightsAttestation`, `CsvAcquisitionRequest`, `CsvMarketDataProvider`, and pure stdlib helpers (byte hash, UTF-8/BOM decoding, header normalization, formula-injection check, filename sanitization).
- **Modified:** `src/quantlab/market_data/providers/__init__.py` — export public Step 2.3 classes.
- **New:** `tests/unit/test_csv_provider.py` — offline unit/adversarial test suite.

## 2. Out of Scope
- `src/quantlab/market_data/normalization/ohlcv.py` (MUST stay unchanged).
- `daily.py` date-only normalizer & quality validation service → **Step 2.5**.
- Synthetic generator → **Step 2.4**.
- PostgreSQL models, migrations, repositories, `DataImportJob` persistence (`SEC-F03`) → **Step 2.6**.
- Multipart upload API / preview / validate endpoints → **Step 2.7**.
- FX CSV support → **Step 2.8**.
- Dependencies, lockfiles, frontend, CI, accepted ADRs.

## 3. Controlled Substep Sequence (Once Authorized)
| Substep | Scope | Files | Dependencies | Primary Risk | Verification Gate |
|---|---|---|---|---|---|
| **2.3.1** | DTOs (`CsvColumnMapping`, `CsvParseOptions` w/ hard caps, `CsvRightsAttestation`, `CsvAcquisitionRequest`) | `csv_provider.py` | Steps 2.1 & 2.2 | Over-cap config accepted | DTO validation unit tests |
| **2.3.2** | Pure helpers (SHA-256 pre-BOM, UTF-8/BOM decode, null-byte check, header normalization, filename sanitize, bounded row iteration) | `csv_provider.py` | 2.3.1 | Encoding/memory DoS | Helper & adversarial unit tests |
| **2.3.3** | `CsvMarketDataProvider(BaseDataProvider)` & `acquire_from_bytes(...)` preserving mapped + all unmapped columns & formula strings | `csv_provider.py`, `providers/__init__.py` | 2.3.2 | Silent mutation/drop/repair | Contract & immutability tests |
| **2.3.4** | Comprehensive offline test suite & full regression gate | `tests/unit/test_csv_provider.py` | 2.3.3 | Missed edge case | `pytest`, `lint-imports` (`11/11`), `git diff --check`, lockfile hashes |

## 4. Rollback
Clean revert of 2 new files and 1 `__init__.py` edit; zero DB/API/dependency impact.
