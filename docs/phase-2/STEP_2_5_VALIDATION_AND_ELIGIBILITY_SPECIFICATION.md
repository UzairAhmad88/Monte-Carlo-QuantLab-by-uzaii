# Phase 2, Step 2.5 — Validation Result & Analytical Eligibility Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Append-Only `ValidationResult` (`ADR-018`)
- Every validation run produces a **new frozen `ValidationResult`** (`id`, `dataset_id`, `validator_version`, `outcome`, `critical_count`, `high_count`, `medium_count`, `low_count`, `checked_at`) + immutable `DataQualityIssue[]` linked via `validation_result_id`.
- **Revalidation** appends a new `ValidationResult`; prior results are **never** overwritten.
- **Latest applicable result selection (proposed default):** highest `checked_at` UTC instant for the given `dataset_id` (tie-breaker: deterministic UUID/insert sequence when persisted in Step 2.6).

## 2. Five-Gate Analytical Eligibility Check
Implemented as a pure evaluator function `evaluate_analytical_eligibility(...) -> EligibilityDecision` (mirroring Step 2.1 `HistoricalTimeSeries` contract; enforced authoritatively in Step 2.7 service layer):
1. Latest applicable append-only `ValidationResult.outcome == ValidationOutcome.VALID`.
2. Dataset `bar_convention_status == BarConventionStatus.CONFIRMED` (all `ts_utc` non-null).
3. Source entitlement/licensing permits analytical use (`ADR-008`, reusing Step 2.2 `check_production_entitlement()`).
4. Dataset/source status permits use (not disabled/revoked).
5. Quarantined and rejected observations are strictly excluded.

**Never:** acquisition success ≠ data-quality validity ≠ analytical eligibility.
