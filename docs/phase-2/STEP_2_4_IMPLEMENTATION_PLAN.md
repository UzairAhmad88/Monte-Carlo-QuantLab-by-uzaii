# Phase 2, Step 2.4 — Implementation Plan

> **Status: `IMPLEMENTED & VERIFIED (2026-12-22) — AWAITING OWNER ACCEPTANCE`**
> *(Historical planning baseline preserved below; all 5 substeps implemented in `synthetic_provider.py`, `providers/__init__.py`, and `tests/unit/test_synthetic_provider.py`.)*

## Substep Sequence (When Authorized)
| Substep | Scope | Files | Depends On | Primary Risk | Gate |
|---|---|---|---|---|---|
| **2.4.1** | `SyntheticGenerationRequest` frozen DTO + bounds/UTC/seed validators | `synthetic_provider.py` | Steps 2.1–2.3 | Invalid param accepted | DTO unit tests |
| **2.4.2** | Pure GBM (`Option A`), `PCG64`, half-normal wick, & overflow/underflow guards | `synthetic_provider.py` | 2.4.1 | Drift-convention error / non-finite output | Math & numerical unit tests |
| **2.4.3** | Deterministic UTC timestamp generation (`1m`–`1w`, reject `1mo`) & `volume=None` (`declares_no_volume=True`) | `synthetic_provider.py` | 2.4.2 | Invented calendar | Timestamp tests |
| **2.4.4** | `SyntheticMarketDataProvider(BaseDataProvider)`, `generate_ohlcv(...)`, provenance metadata, & exports | `synthetic_provider.py`, `providers/__init__.py` | 2.4.3 | Wrong `licence_status` or mutable metadata | Contract & entitlement tests |
| **2.4.5** | Comprehensive test suite & full regression | `tests/unit/test_synthetic_provider.py` | 2.4.4 | Missed edge case | `pytest`, `lint-imports` (`11/11`), `git diff --check`, lockfile hashes |

**Explicitly excluded:** `quantlab.engine` edits, `ohlcv.py` edits, DB/API/frontend, Step 2.5 normalization, multi-path Monte Carlo simulation, dependencies, and lockfiles.
