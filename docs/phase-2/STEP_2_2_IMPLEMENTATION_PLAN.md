# Phase 2, Step 2.2 — Implementation Plan

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Objective & Strict Scope
Replace the insufficient 9-line `MarketDataProvider` stub with the provider-independent adapter contract and typed error hierarchy inside `src/quantlab/market_data/providers/`, plus zero-infrastructure contract unit tests in `tests/unit/test_provider_contracts.py`.

### In Scope (When Authorized)
1. `src/quantlab/schemas/market_data.py` & `src/quantlab/schemas/__init__.py` *(minimal export only, per Owner Decision)* — expose existing `_validate_classification_invariants` as public `validate_classification_invariants` (zero behavior change; eliminates duplication).
2. `src/quantlab/market_data/providers/errors.py` *(new)* — `ProviderError` base class + 10 typed subclasses with `error_code` and `retryable`.
3. `src/quantlab/market_data/providers/base.py` *(modified)* — cleanly replace unused `MarketDataProvider` (no deprecated alias, per Owner Decision) with `BaseDataProvider`, `HistoricalBarFetcher`, `ProviderCapabilities`, `SymbolMapping`, `HistoricalOhlcvRequest`, `RawBarRecord`, `HistoricalOhlcvAcquisitionResult`.
4. `src/quantlab/market_data/providers/__init__.py` *(modified)* — clean public exports.
5. `tests/unit/test_provider_contracts.py` *(new)* — zero-infrastructure contract, DTO, classification, metadata-precedence, error/retry, and licensing-gate tests.

### Out of Scope
- CSV adapter implementation → **Step 2.3**.
- Synthetic generator implementation → **Step 2.4**.
- `daily.py` normalizer or Data Quality Validation service → **Step 2.5**.
- Modifying `src/quantlab/market_data/normalization/ohlcv.py` → **MUST remain unchanged**.
- SQLAlchemy models, migrations, triggers, or repos (`SEC-F03`) → **Step 2.6**.
- API routes (`routes/instruments.py`), Binance/PSX/XAUUSD adapters, frontend, dependencies, lockfiles, or CI.

## 2. Implementation Sequence (Once Authorized)
1. Expose `validate_classification_invariants` publicly in `quantlab.schemas` (no logic change).
2. Create `src/quantlab/market_data/providers/errors.py`.
3. Implement DTOs and capability-split interfaces in `src/quantlab/market_data/providers/base.py` (clean replacement of unused `MarketDataProvider`).
4. Export public symbols in `src/quantlab/market_data/providers/__init__.py`.
5. Write `tests/unit/test_provider_contracts.py`.
6. Run `uv run --frozen --extra dev pytest -v`, `uv run --frozen --extra dev lint-imports`, `git diff --check`, and lockfile SHA-256 verification.

## 3. Rollback Strategy
Step 2.2 touches only `src/quantlab/market_data/providers/` and `tests/unit/test_provider_contracts.py`, with zero DB/API/dependency changes. Rollback is a clean revert of those 4 files (restoring the original 9-line `base.py`).

## 4. Dependencies & Blockers
- **Hard prerequisite satisfied:** Step 2.1 accepted (`quantlab.schemas` models & enums available).
- **Zero new Python dependencies needed** (`pydantic` + Python 3.12 stdlib only).
- **No external vendor/licence blocker** (no live provider adapter implemented in Step 2.2).
