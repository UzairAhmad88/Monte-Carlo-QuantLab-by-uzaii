# Phase 2, Step 2.5 — Acceptance Criteria

> **Status: `IMPLEMENTED & REMEDIATED (2026-12-22) — AWAITING OWNER ACCEPTANCE`**
> *(All 10 criteria evaluated against actual implementation, remediation hardening, and test runs.)*

| ID | Category | Requirement | Verification | Expected Outcome | Status |
|---|---|---|---|---|---|
| `S2.5-AC-01` | Exact Decimal | Financial strings parsed directly via `Decimal` (zero `float()` routing); bounds enforced; no silent rounding | `test_exact_decimal_parsing_and_bounds` | Exact values preserved; >28 sig digits / scale / exponent rejected | **PASS** |
| `S2.5-AC-02` | Volume semantics | Distinct `PRESENT`, `ZERO`, `DECLARED_NULL`, `MISSING_UPSTREAM`, and `CRITICAL` invalid volume | `test_volume_status_distinctions` | Zero missing→zero conversion | **PASS** |
| `S2.5-AC-03` | Timestamp strictness | Naive w/o tz rejected/ineligible; mixed naive/aware rejected; DST ambiguous/nonexistent rejected; metadata precedence enforced | `test_timestamp_parsing_strict_dst_and_no_implicit_utc`, `test_mixed_timezone_aware_and_naive_timestamps_rejected` | Zero silent UTC assumption or DST guess | **PASS** |
| `S2.5-AC-04` | Daily-bar separation | Phase 1 `ohlcv.py` unchanged; `daily.py` handles `1d` date-only; unconfirmed sets `ts_utc=None` & ineligible | `test_daily_date_only_bars_fail_closed_without_inventing_midnight`; `git diff` on `ohlcv.py` empty | No invented midnight or session time | **PASS** |
| `S2.5-AC-05` | OHLCV geometry | `high < max(open,close)`, `low > min(open,close)`, `low > high` flagged accurately without swapping/repairing | `test_geometry_duplicates_ordering_and_dispositions` | Zero silent repair | **PASS** |
| `S2.5-AC-06` | Duplicates & ordering | Exact vs. conflicting duplicates flagged; duplicate `source_row_number` rejected; out-of-order flagged `HIGH` → `quarantined`; incoming order preserved | `test_geometry_duplicates_ordering_and_dispositions`, `test_duplicate_source_row_number_rejected`, `test_gap_detection_runs_only_on_verified_synthetic_uniform_utc` | Zero silent sort/drop; gap detection guarded by verified synthetic classification | **PASS** |
| `S2.5-AC-07` | Quarantine/rejection | Clear row-level & dataset-level rollup (`VALID`, `QUARANTINED`, `REJECTED`) matching severity policy | `test_geometry_duplicates_ordering_and_dispositions` | Accurate counts & outcomes | **PASS** |
| `S2.5-AC-08` | Append-only & eligibility | Frozen `ValidationResult` + `DataQualityIssue[]`; revalidation appends; all 5 eligibility gates enforced | `test_append_only_latest_selection_and_five_eligibility_gates` | Quarantined/unconfirmed/unlicensed blocked | **PASS** |
| `S2.5-AC-09` | Resource limits | Max observations (configured & hard cap), numeric/ts string caps, `max_issues_recorded` w/ explicit `issues_truncated=True` | `test_issue_collector_truncation_prevents_false_valid`, `test_exact_decimal_parsing_and_bounds`, `test_max_observations_configured_and_hard_cap_enforced` | Zero silent truncation or DoS | **PASS** |
| `S2.5-AC-10` | Regression & boundaries | Works end-to-end on Step 2.3 CSV & Step 2.4 synthetic outputs; `304` existing + `13` Step 2.5 tests pass; `11/11` `lint-imports` | `test_end_to_end_csv_and_synthetic_providers`; `pytest -q`: `317 passed, 2 warnings in 4.50s`; `lint-imports`: `11 kept, 0 broken` | `0` failures; lockfiles unchanged | **PASS** |
