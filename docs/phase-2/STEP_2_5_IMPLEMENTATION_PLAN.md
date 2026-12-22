# Phase 2, Step 2.5 — Implementation Plan

> **Status: `IMPLEMENTED & REMEDIATED (2026-12-22) — AWAITING OWNER ACCEPTANCE`**
> *(All 6 substeps plus acceptance remediation implemented cleanly with `ohlcv.py` untouched; `317/317` tests & `11/11` `.importlinter` contracts pass.)*

| Substep | Scope | Expected Files | Depends On | Verification Gate |
|---|---|---|---|---|
| **2.5.1** | Exact `Decimal` parser, numeric bounds, & `VolumeStatus` classifier | `normalization/decimal_parser.py` | Steps 2.1–2.4 | Decimal & volume unit tests |
| **2.5.2** | Full-timestamp parser (IANA, DST strictness, mixed aware/naive, metadata precedence) | `normalization/timestamps.py` | Step 2.2 | Timestamp unit tests |
| **2.5.3** | Separate `normalize_daily_date_only_bars()` (`ohlcv.py` untouched) | `normalization/daily.py` | 2.5.2 | Daily-bar & unconfirmed tests |
| **2.5.4** | Geometry, duplicate, ordering, gap, precision/tick quality validator | `normalization/quality_validator.py` | 2.5.1–2.5.3 | Geometry & quality rule tests |
| **2.5.5** | Stage 3–4 orchestration service, verified synthetic uniform-UTC gap-detection guard (`_is_verified_uniform_utc_synthetic`), append-only `ValidationResult`, `issues_truncated`, & 5-gate eligibility evaluator | `normalization/service.py`, `normalization/__init__.py` | 2.5.4 | Integration w/ CSV & synthetic results |
| **2.5.6** | Comprehensive offline test suite (13 tests including 6 acceptance-remediation cases) & full regression | `tests/unit/test_normalization_quality.py` | 2.5.5 | `pytest` (`317 passed`), `lint-imports` (`11/11`), `git diff --check`, lockfile hashes |

**Explicitly excluded:** Modifying Phase 1 `ohlcv.py`, DB models/migrations (`Step 2.6`), API routes (`Step 2.7`), FX normalization (`Step 2.8`), dependencies, lockfiles, ADRs.
