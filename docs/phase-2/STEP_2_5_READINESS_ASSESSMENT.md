# Phase 2, Step 2.5 — Readiness Assessment

> **Status: `IMPLEMENTED & REMEDIATED (2026-12-22) — AWAITING OWNER ACCEPTANCE`**
> *(All 8 owner decisions plus acceptance remediation implemented and verified; `317/317` tests & `11/11` import-linter contracts pass.)*

## 1. Prerequisites
- **Steps 2.1–2.4:** Implemented & verified (`304/304` tests, `11/11` `.importlinter` contracts).
- **All 5 Phase 2 gating ADRs:** Accepted (`ADR-006`, `ADR-008`, `ADR-010`, `ADR-016`, `ADR-018`).
- **New dependencies required:** None.

## 2. Decisions Requiring Owner Confirmation Before Implementation
1. **Decimal bounds:** Confirm `max_numeric_string_length=64`, `max_significant_digits=28`, `max_scale=18`, `exponent in [-18, +18]` *(recommended)*.
2. **Precision & tick-size mismatch severity:** Confirm `LOW` warning (non-blocking, no silent rounding) *(recommended)* vs. `HIGH`/`CRITICAL`.
3. **Dataset-level rejection threshold:** Confirm **any `CRITICAL` issue → `ValidationOutcome.REJECTED`** *(recommended)* vs. partial-row acceptance mode.
4. **Duplicate-timestamp severity:** Confirm exact duplicate = `HIGH` (`quarantined`), conflicting OHLCV values at same timestamp = `CRITICAL` (`rejected`) *(recommended)*.
5. **Issue accumulation cap:** Confirm `max_issues_recorded=10_000` with explicit `issues_truncated=True` *(recommended)*.
6. **Gap detection policy:** Confirm `INTERVAL_GAP` is `INFORMATIONAL`/`LOW` only on uniform-UTC synthetic series and **never** treated as a defect on real markets without an approved exchange calendar *(recommended)*.
7. **Validator versioning:** Confirm simple semver string constant `VALIDATOR_VERSION = "1.0.0"` on every `ValidationResult`.
8. **Explicit Step 2.5 implementation authorization.**

## 3. Readiness Verdict
**IMPLEMENTED & REMEDIATED — AWAITING OWNER ACCEPTANCE** — `_is_verified_uniform_utc_synthetic()` enforces both explicit `calendar_policy` and verified synthetic classification, all 6 remediation test cases are added and passing (`13/13` focused, `317/317` full backend, `11/11` import-linter contracts), `ohlcv.py` is unchanged, and lockfiles are untouched.
