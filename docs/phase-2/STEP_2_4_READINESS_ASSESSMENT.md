# Phase 2, Step 2.4 — Readiness Assessment

> **Status: `IMPLEMENTED & VERIFIED (2026-12-22) — AWAITING OWNER ACCEPTANCE`**
> *(Owner approved all 5 decisions and implementation on 2026-12-22; `304/304` tests and `11/11` import-linter contracts pass.)*

## 1. Prerequisites
- **Steps 2.1, 2.2, 2.3:** Implemented & verified (`260/260` tests, `11/11` `.importlinter` contracts).
- **Gating ADRs:** All 5 accepted (`ADR-006`, `ADR-008`, `ADR-010`, `ADR-016`, `ADR-018`) + `ADR-003`.
- **Dependencies:** None new (`numpy`, `pydantic`, stdlib already installed).

## 2. Decisions Requiring Owner Confirmation Before Implementation
1. **Explicit `seed` required vs. optional random seed:** **Recommended:** require explicit integer `seed` (`0 <= seed < 2**63`) for guaranteed deterministic reproducibility.
2. **Volume policy:** **Recommended:** omit synthetic volume in Step 2.4 MVP (`declares_no_volume=True`, `volume=None`) rather than inventing uncalibrated synthetic volume.
3. **Supported frequencies:** **Recommended:** `1m`, `5m`, `15m`, `1h`, `1d`, `1w` via uniform UTC stepping (reject `1mo` with `UnsupportedFrequencyError`); record `calendar_policy="uniform_utc_no_exchange_calendar"`.
4. **Public method signature:** Confirm `SyntheticMarketDataProvider(BaseDataProvider)` exposing `generate_ohlcv(request: SyntheticGenerationRequest) -> HistoricalOhlcvAcquisitionResult` (not `HistoricalBarFetcher`).
5. **Explicit Step 2.4 implementation authorization** for `src/quantlab/market_data/providers/synthetic_provider.py`, `src/quantlab/market_data/providers/__init__.py`, and `tests/unit/test_synthetic_provider.py`.

## 3. Readiness Verdict
**READY WITH OWNER DECISIONS REQUIRED** — mathematical specification, interface, provenance, and safeguards are complete and aligned with all accepted ADRs and Steps 2.1–2.3. Awaiting confirmation on items 1–5 above before implementation.
