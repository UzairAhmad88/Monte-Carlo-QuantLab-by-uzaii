# Data Quality Acceptance Gates

Full-depth acceptance criteria covering every item this step's instructions explicitly list, extending
`docs/market-data/DATA_QUALITY_SPECIFICATION.md §1-§3` with concrete, testable criteria. Every rule states its
disposition (`Accepted`/`Accepted with warning`/`Quarantined`/`Rejected`), per that specification's existing
severity model (CRITICAL→Rejected, HIGH→Quarantined, MEDIUM/LOW→Accepted with warning, INFORMATIONAL→Accepted).

| ID | Rule | Test input | Disposition | Pass/fail rule | Verification method | Severity if failed | Phase |
|---|---|---|---|---|---|---|---|
| AC-DQ-01 | **Entirely missing records** (an expected session has no row at all) | A fixture missing one known non-holiday PSX session | Accepted with warning (MEDIUM — reported as a gap, not rejected, since the dataset may still be usable with the gap disclosed) | Fail if the gap is undetected or silently filled | Fixture-based unit test | High | 2 |
| AC-DQ-02 | **NaN values** in any required field | A row with `open=NaN` (one field, not all) | **Rejected** (CRITICAL) — **this is the regression test for the confirmed all-NaN defect, generalized to partial-NaN, per `docs/market-data/DATA_QUALITY_SPECIFICATION.md §5` point 2** | Fail if accepted or silently dropped while the rest of the batch proceeds | Unit test, must fail before the fix exists and pass after | **Critical** | 2 |
| AC-DQ-03 | **Positive and negative infinity** | A row with `close=+Inf` | **Rejected** (CRITICAL) | Fail if accepted | Unit test | Critical | 2 |
| AC-DQ-04 | **Duplicate timestamps** | Two rows with the same `(dataset_id, ts_utc)` | **Rejected** (HIGH→ actually the uniqueness violation is structural, so the second row is rejected outright, not merely quarantined — this is the one rule in this table where the severity model's HIGH band is treated as a hard rejection rather than quarantine, because a duplicate key is not "usable with a caveat," it is ambiguous which row is correct) | Fail if both rows are stored | Unit test + DB uniqueness constraint | High | 2 |
| AC-DQ-05 | **Out-of-order timestamps** | A batch where timestamp N+1 precedes timestamp N | Accepted with warning (MEDIUM — flagged as an informative signal about provider reliability, per `CANONICAL_DATA_MODEL.md §3.6`) but **not silently re-sorted and presented as if the provider had sent it in order** | Fail if the out-of-order event is not flagged, or is silently re-sorted with no record | Unit test | Medium | 2 |
| AC-DQ-06 | **Invalid OHLC relationships** (`high < max(open,close,low)`) | A fixture with `high=9` where `open=10` | **Rejected** (HIGH) | Fail if accepted | Unit test (already exists as a prototype) | High | 2 |
| AC-DQ-07 | **Negative prices where invalid for the instrument** | A row with `close=-5` for an equity/commodity/crypto spot (the only asset classes in v1) | **Rejected** (CRITICAL) | Fail if accepted | Unit test | Critical | 2 |
| AC-DQ-08 | **Invalid volume** (negative, or non-finite where a value is expected) | A row with `volume=-100` | **Rejected** (CRITICAL for non-finite/negative; a **null** volume is explicitly **not** this case — see AC-DQ-08b) | Fail if a genuinely invalid (negative/non-finite) volume is accepted | Unit test | Critical | 2 |
| AC-DQ-08b | **Null volume, intentional (OTC gold)** | A row with `volume=null` for an XAUUSD bar | **Accepted** (INFORMATIONAL — null is a valid, declared state per `CANONICAL_DATA_MODEL.md §1`) | Fail if a null volume is rejected or flagged as an error | Unit test (distinguishing this from AC-DQ-08) | Medium (a false rejection here would wrongly block valid data) | 2 |
| AC-DQ-09 | **Missing bars** (a run of several consecutive missing sessions, distinct from a single gap) | A fixture missing 5 consecutive PSX sessions | Accepted with warning (MEDIUM/HIGH depending on run length — a longer run is weighted more severely) | Fail if the run length is not reported, or is reported as a single undifferentiated "gap" with no length | Fixture test | High | 2 |
| AC-DQ-10 | **Timezone ambiguity** (a timestamp near a DST transition for a DST-observing market, or an unclear convention for XAUUSD's close) | A fixture bar timestamped at a XAUUSD DST-transition boundary (once the close convention is confirmed, per `CANONICAL_DATA_MODEL.md §3.1`) | **Quarantined** until the instrument's close convention is confirmed from a primary source — this directly addresses `docs/requirements/REQUIREMENTS_GAP_REGISTER.md` GAP-020 | Fail if a DST-ambiguous bar is silently accepted as unambiguous | Fixture test | Medium-High | 2 |
| AC-DQ-11 | **Stale observations** | A dataset whose latest bar is older than its instrument's freshness threshold | Accepted with warning, UI/API shows a `stale` badge (`PRD-FR-021`) | Fail if a stale dataset is shown without the badge | Integration test | Medium | 2 |
| AC-DQ-12 | **Inconsistent currencies** (a dataset's declared `quote_currency` disagrees with a provider-returned value) | A fixture where the adapter returns `quote_currency=USD` but the instrument registry says `PKR` | **Rejected** (CRITICAL — a currency mismatch could silently corrupt every downstream calculation) | Fail if accepted without at least a HIGH-severity flag | Fixture test | Critical | 2 |
| AC-DQ-13 | **Inconsistent frequencies** (a `1d`-declared dataset contains a bar spaced 2 days apart with no calendar explanation) | A fixture with an unexplained 2-day gap | Accepted with warning (MEDIUM, overlaps with AC-DQ-01/09 but checked independently as a frequency-consistency rule, per `docs/market-data/DATA_QUALITY_SPECIFICATION.md §1`) | Fail if the spacing anomaly is undetected | Fixture test | Medium | 2 |
| AC-DQ-14 | **Corporate actions** (a known split/bonus is not reflected in the adjusted series) | A fixture with a known PSX bonus issue and its correct adjusted return (`PRD-FR-019`) | **Rejected for the adjusted series specifically** (CRITICAL for that series; the raw series is unaffected and remains `Accepted`) if the adjustment is wrong or missing | Fail if the adjusted return disagrees with the hand-computed example | Fixture test (hand-checked) | High | 2 |

## Cross-check against the Step 0.1 audit's confirmed defect

AC-DQ-02 is this project's single most load-bearing data-quality test: it is the one regression test this
step's instructions explicitly require ("The existing all-NaN OHLCV defect must have a specific regression
acceptance criterion"). It is written as a test-first criterion — it must demonstrably **fail against the
current, unfixed validator** before the fix is written, and **pass after**, per
`docs/market-data/DATA_QUALITY_SPECIFICATION.md §5`'s already-specified test-first discipline. **This
criterion is not satisfied by documentation alone** — it requires an actual failing-then-passing test run,
which has not yet happened (confirmed: no code has been written for Phase 2 yet).

## Disposition summary (per this step's explicit instruction to state Accepted/Accepted-with-warning/
Quarantined/Rejected for every rule)

| Disposition | Rules |
|---|---|
| Rejected | AC-DQ-02, 03, 04, 06, 07, 08, 12, 14 (adjusted-series only) |
| Quarantined | AC-DQ-10 |
| Accepted with warning | AC-DQ-01, 05, 09, 11, 13 |
| Accepted (no warning needed) | AC-DQ-08b |

No rule in this table was left without an explicit disposition.
