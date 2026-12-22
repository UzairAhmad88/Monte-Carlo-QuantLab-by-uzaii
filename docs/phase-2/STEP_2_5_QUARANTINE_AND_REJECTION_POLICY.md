# Phase 2, Step 2.5 — Quarantine & Rejection Policy

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Five Distinct Outcomes (No Silent Repair or Drop)
1. **Accepted observation:** Passes structural, numeric, timestamp, and geometry checks (may carry `LOW`/`INFORMATIONAL` notes).
2. **Warning-only issue:** `LOW`/`INFORMATIONAL` (or non-blocking `MEDIUM` such as `ZERO_VOLUME_BAR`, `PRECISION_MISMATCH`, `TICK_SIZE_MISMATCH`).
3. **Quarantined observation:** Row retained with original `source_row_number` & `source_timestamp` for inspection/audit, flagged `HIGH`, **excluded from analytics**.
4. **Rejected observation:** Row cannot safely form a canonical `OhlcvObservation` (e.g., `CRITICAL` unparseable price, non-positive price, `low > high`); raw record preserved for audit, excluded from analytics.
5. **Rejected dataset (`ValidationOutcome.REJECTED`):** Dataset-level failure when any structural `CRITICAL` rule triggers beyond threshold (default proposed: **any `CRITICAL` issue → `REJECTED`**; pending owner confirmation if partial-row acceptance is preferred).

## 2. Dataset Outcome Rollup (Using Existing `ValidationOutcome`)
- Any `CRITICAL` issue → `ValidationOutcome.REJECTED`.
- No `CRITICAL`, ≥ 1 `HIGH` issue → `ValidationOutcome.QUARANTINED`.
- No `CRITICAL` or `HIGH` issues → `ValidationOutcome.VALID` *(note: `VALID` alone does **not** grant analytical eligibility — see Eligibility Spec!)*.

*(No new `ValidationOutcome` enum values required.)*
