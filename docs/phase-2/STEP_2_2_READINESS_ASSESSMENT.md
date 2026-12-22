# Phase 2, Step 2.2 — Readiness Assessment

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Prerequisites & Readiness Summary
- **Step 2.1 status:** Accepted (all 14 canonical entities, 12 enums, 190/190 tests passing, 11/11 `.importlinter` contracts kept).
- **Phase 2 gating ADRs:** All 5 accepted (`ADR-006`, `ADR-008`, `ADR-010`, `ADR-016`, `ADR-018`).
- **New dependencies required:** None.
- **New ADR required:** **No** — all recommendations stay strictly within accepted `ADR-003`, `ADR-006`, `ADR-008`, `ADR-010`, `ADR-016`, and `ADR-018`.

## 2. Owner Decisions Recorded vs. Pending
- **Recorded (2026-12-22):**
  1. **Legacy `MarketDataProvider` ABC:** Cleanly replace with capability-based `BaseDataProvider` + `HistoricalBarFetcher`; **no deprecated alias** (`0` callers in `src/` or `tests/`).
  2. **Classification-invariant helper:** Reuse **one** authoritative implementation (`validate_classification_invariants`) exported publicly from `quantlab.schemas` — **no duplication** in `providers/base.py`.
- **Still pending before implementation:**
  1. Explicit **Step 2.2 implementation authorization** covering `src/quantlab/market_data/providers/`, minimal public export of `validate_classification_invariants` in `src/quantlab/schemas/`, and `tests/unit/test_provider_contracts.py`.

## 3. Items Explicitly Deferred (NOT Blocking Step 2.2)
- CSV ingestion parser & rights attestation endpoint → **Step 2.3**.
- Synthetic GBM fixture generator → **Step 2.4**.
- `daily.py` normalizer & OHLCV geometry quality validation → **Step 2.5**.
- PostgreSQL persistence, immutability triggers, and `SEC-F03` lazy session → **Step 2.6**.
- `routes/instruments.py` `ADR-006` alignment & `API_BIND_HOST` guard → **Step 2.7**.
- FX CSV support & `max_staleness_hours` policy defaults → **Step 2.8**.
- Ingress port enforcement (`SEC-F02`) → **Phase 15**.
- Commercial licensing contracts for Binance / PSX / XAUUSD → external legal/commercial track (`ADR-008`).

## 4. Recommendation
**READY FOR OWNER REVIEW** — technical architecture is complete, minimal, dependency-free, and strictly aligned with all accepted ADRs. Awaiting owner decisions on items 1–3 above before any implementation begins.
