# Phase 1, Step 1.6 — Validation Evidence (Corrected → Timezone-Enforcement → Defect Remediation → Structural Repair → TZ-7 Resolution-Aware Repair)

All verification gates executed on 2026-12-21 with frozen lockfile resolution (`uv run --frozen --extra dev`).

---

## 1. Historical progression

- **Initial Step 1.6 pass**: 27 market-data tests, 59 total passed (0 failed). Preserved in
  `D:\Quants\Projects\ReviewBundles\MONTE_CARLO_QUANTLAB_STEP_1_6_REVIEW.zip`.
- **Corrected Step 1.6 pass**: 36 market-data tests, 68 total passed (0 failed).
- **Final timezone-correctness repair**: the corrected pass's own timezone handling was found to document a
  contract it did not enforce — this is the regression it closes. 44 market-data tests, 76 total passed.
- **Independent acceptance audit**: verdict **REQUIRES CORRECTION** — one reproducible High-severity defect
  (TZ-1) found, plus three lower-severity findings (TZ-2/TZ-3/TZ-4). See
  `docs/audits/STEP_1_6_FINAL_INDEPENDENT_ACCEPTANCE_AUDIT.md`.
- **Defect remediation pass**: TZ-1 fixed (type-specific patch) and independently re-verified; TZ-3 fixed;
  TZ-2 and TZ-4 resolved by documentation. 55 market-data tests, 87 total passed.
- **Second independent re-verification**: verdict **REQUIRES CORRECTION** again — a fresh adversarial pass
  found the TZ-1 fix was type-specific, not structural, and the same mechanism let a bare `datetime.date`
  through (Finding TZ-5, High); also found TZ-4's responsibility attribution was imprecise relative to
  `MARKET_DATA_ARCHITECTURE.md` (Finding TZ-6, Medium). See
  `docs/audits/STEP_1_6_FINAL_ACCEPTANCE_REVERIFICATION.md`.
- **Structural repair**: `_element_is_aware` replaced with a fail-closed `_classify_timestamp_element` (five
  named categories, no implicit default); TZ-5 fixed structurally, not with another type patch; TZ-6 resolved
  with corrected, three-way responsibility attribution. 67 market-data tests, 99 total passed.
- **Third independent audit**: verdict **REQUIRES CORRECTION** again — TZ-1 through TZ-6 all confirmed
  genuinely fixed/resolved, but a fresh adversarial pass found the classifier, while exhaustive over *types*,
  was not exhaustive over the *semantic content* one type (`numpy.datetime64`) can carry at different
  resolutions: a day-or-coarser-resolution value bypassed the TZ-5 date-only rule and could silently acquire
  an invented midnight (Finding TZ-7, High). See `docs/audits/STEP_1_6_FINAL_STRUCTURAL_ACCEPTANCE_AUDIT.md`.
- **TZ-7 resolution-aware repair (this pass, same day)**: `_classify_timestamp_element`'s `numpy.datetime64`
  branch now inspects resolution via `np.datetime_data`, routing `Y`/`M`/`W`/`D` to `TS_DATE_ONLY` and
  `h` through `as` to `TS_NAIVE`; an unrecognized unit is `TS_UNSUPPORTED`, never defaulted to `TS_NAIVE`.
  **108 market-data tests, 140 total passed (0 failed).**

---

## 2. Post-TZ-7-repair verification gates (re-run fresh for this pass)

| # | Gate | Command | Result | Exit Code |
|---|---|---|---|---|
| 1 | Focused market-data tests | `uv run --frozen --extra dev pytest tests/unit/test_market_data.py -v` | **`108 passed, 1 warning in 2.85s`** | **`0`** |
| 2 | Complete backend suite | `uv run --frozen --extra dev pytest -v` | **`140 passed, 2 warnings in 5.25s`** | **`0`** |
| 3 | Config & security tests | `uv run --frozen --extra dev pytest tests/integration/test_config_security.py -v` | **`24 passed, 1 warning in 2.28s`** | **`0`** |
| 4 | Import boundaries (ADR-014) | `uv run --frozen --extra dev lint-imports` | **`Analyzed 53 files, 50 dependencies. Contracts: 11 kept, 0 broken.`** | **`0`** |
| 5 | API smoke tests | `TestClient(app)` | `/health` `200 {'status': 'ok'}`, `/api/v1/instruments` `200` (9 items), `/` `200 {'name': 'Monte Carlo QuantLab API', 'docs': '/docs'}` | **`0`** |
| 6 | Lockfile integrity vs. baseline | `sha256sum uv.lock` | `337225499e24943891ef5bfcd4e5a190012be0af1f96754e3bcd768066cf526b` — case-insensitively identical to the established baseline `337225499E24943891EF5BFCD4E5A190012BE0AF1F96754E3BCD768066CF526B` (**unchanged**) | **`0`** |
| 7 | Git status | `git status --short --branch`, `git diff --cached --stat`, `git remote -v` | `main`, no commits, nothing staged, no remote | — |

Two warnings, both investigated, neither a failure, neither concealed:
1. The pre-existing `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated;
   install httpx2 instead` — unrelated to this change, present before any Step 1.6 work.
2. A new, test-only `DeprecationWarning` from numpy itself
   (`"The 'generic' unit for NumPy timedelta is deprecated..."`), raised by
   `test_classify_plain_numpy_nat_no_explicit_unit_as_null` constructing `numpy.datetime64("NaT")` with no
   explicit unit — numpy's own deprecation notice about that specific construction, not a defect in this
   project's code; the test's assertion (`TS_NULL`) passes correctly regardless, and the construction is
   deliberately exercised because callers are not required to specify a unit when building a NaT.

**Independent reproduction of the TZ-7 fix** (the exact adversarial input from the third audit's report,
re-run by hand):
```
value = np.datetime64("2025-01-15")  # datetime64[D] — day resolution, no time-of-day
Before this pass: ACCEPTED, Timestamp('2025-01-14 19:00:00+0000', tz='UTC') — midnight invented.
After this pass:  ValueError("Bare date-only values (datetime.date, or numpy.datetime64 at Y/M/W/D ...)")
```
Y/M/W resolutions were also independently re-verified rejected the same way; `h` through `ns` resolutions
were independently re-verified to remain valid and correctly localized.

**Independent reproduction of the TZ-5 fix** (not merely "tests pass" — the exact adversarial input from the
second re-verification's report was re-run by hand):
```
frame = one aware datetime + one bare datetime.date, no source_timezone passed
Before this pass: NO ERROR — the bare date silently stored as 2025-01-02 00:00:00+00:00 (UTC).
After this pass:  ValueError("Bare date-only values (datetime.date with no time-of-day) are rejected: ...")
```
Also re-confirmed in the same pass: a *pure* date-only column, which the TZ-1-era code had accepted (with
`source_timezone`) via an accidental "empty awareness set defaults to naive" fallback, is now **also
rejected unconditionally** — a deliberate, disclosed behavior change (§2.3-STRUCTURAL in
`STEP_1_6_IMPLEMENTATION.md`), not a regression.

---

## 3. Suite breakdown (140 passed, 0 failed)

- `tests/integration/test_api.py`: 2 passed
- `tests/integration/test_config_security.py`: 24 passed
- `tests/unit/test_engine.py`: 4 passed
- `tests/unit/test_market_data.py`: **108 passed** (67 prior + 41 new test items for the TZ-7 repair: see §3d below)
- `tests/unit/test_risk.py`: 2 passed

## 3a. New/strengthened tests for the TZ-1/TZ-2/TZ-3 remediation pass (11 new test items, prior pass)

| Test | Finding | What it proves |
|---|---|---|
| `test_raw_numpy_datetime64_without_source_timezone_rejected` | TZ-1 | A bare `np.datetime64` alone, no `source_timezone` → rejected, not silently UTC |
| `test_raw_numpy_datetime64_localized_to_correct_utc_instant` | TZ-1 | `np.datetime64` 05:00 + `source_timezone="Asia/Karachi"` → independently computed `00:00Z` |
| `test_aware_datetime_mixed_with_raw_numpy_datetime64_rejected` | TZ-1 | The exact adversarial input from the audit — aware value + hidden `np.datetime64` → rejected as mixed |
| `test_raw_numpy_datetime64_mixed_with_naive_python_datetime_localized_correctly` | TZ-1 | Two different naive representations (not a rejected mix) both localize correctly under one `source_timezone` |
| `test_numpy_datetime64_nat_rejected` | TZ-1 | `np.datetime64("NaT")` → "Missing or invalid timestamps," never misclassified as aware or naive-valid |
| `test_pandas_timestamp_and_python_datetime_still_behave_correctly_after_tz1_fix` | TZ-1 (regression guard) | The np.datetime64 fix does not disturb pre-existing `pd.Timestamp`/`datetime` handling |
| `test_aware_data_with_invalid_source_timezone_still_rejected_eagerly` | TZ-2 | Locks in the documented eager-validation policy |
| `test_timestamp_resolutions_preserved_as_utc` (strengthened, not new) | TZ-3 | Now asserts `dtype.unit == unit` directly, not only tz-awareness |
| `test_timestamp_resolutions_preserved_through_naive_localization_path[s/ms/us/ns]` | TZ-3 | Extends the same resolution assertion to the naive+localize path, previously uncovered |

Every new UTC-instant assertion above was independently computed by hand from the stated IANA offset, never
derived by calling `validate_ohlcv` and reading back its own output.

## 3b. New tests added for the structural repair (12 new test items, this pass)

| Test | Finding | What it proves |
|---|---|---|
| `test_bare_date_mixed_with_aware_datetime_rejected` | TZ-5 | The exact adversarial input from the second re-verification — aware value + hidden bare `date` → rejected |
| `test_bare_date_alone_rejected_without_source_timezone` | TZ-5 | A pure date-only column is rejected even alone, not only when mixed |
| `test_bare_date_never_silently_becomes_utc_midnight_even_with_source_timezone` | TZ-5 | Supplying `source_timezone` does **not** make a bare date acceptable — the critical date-only semantics guarantee |
| `test_datetime_remains_distinguishable_from_bare_date` | TZ-5 (inheritance regression guard) | `datetime.datetime` (a `date` subclass) is never misclassified as date-only |
| `test_unsupported_timestamp_types_rejected_with_useful_error[...]` (4 cases: raw int epoch, `object()`, `bytes`, `float`) | Structural (new, fail-closed design) | Any representation outside the explicit allow-list is rejected with a useful error, not silently parsed |
| `test_unsupported_type_mixed_with_aware_value_rejected` | Structural | An unsupported type cannot hide behind a detected-aware value either |
| `test_four_aware_representations_str_datetime_timestamp_unify_and_detect_duplicate` | Regression guard | Three distinct aware representations (`str`, `datetime`, `pd.Timestamp`) of the same instant still unify and duplicate-detect deterministically |
| `test_aware_representations_plus_naive_numpy_datetime64_rejected_deterministically` | Regression guard | Adding one naive `np.datetime64` into an otherwise-aware mix of `str`/`datetime` is still deterministically rejected |
| `test_null_and_nat_values_remain_rejected_after_structural_change` (4 cases: `None`, `pd.NaT`, `np.nan`, `np.datetime64("NaT")`) | Regression guard | Null/NaT handling is unaffected by the classifier rewrite |

Every new UTC-instant assertion above was independently computed by hand; none is derived from
`validate_ohlcv`'s own output. The `test_unsupported_timestamp_types_rejected_with_useful_error` cases
document a deliberate, disclosed behavior change: a raw numeric epoch value, previously accepted by
accident (pandas' own numeric-timestamp parsing, never an explicitly supported feature), is now rejected
as `TS_UNSUPPORTED`, consistent with the fail-closed design — see `STEP_1_6_IMPLEMENTATION.md`
§2.3-STRUCTURAL.

## 3c. Structural repair: required coverage explicitly confirmed

Per this step's instructions — every supported type classified correctly (✓, `_classify_timestamp_element`
re-read directly against `datetime.datetime`, `datetime.date`, `str`, `pd.Timestamp`, `pd.NaT`,
`np.datetime64`, `np.datetime64("NaT")`, mixed object-dtype columns, mixed UTC offsets, null, and malformed
values — all re-verified in §2 above and by the new tests in §3b); `datetime` checked before `date` (✓,
confirmed directly in source, line comment explains why); no unknown type silently aware/UTC (✓, `TS_UNSUPPORTED`
is the only fallback and it is always rejected); bare date never silently midnight-UTC (✓,
`test_bare_date_never_silently_becomes_utc_midnight_even_with_source_timezone`); aware+naive, aware+date,
unsupported+aware all rejected (✓, §3b); naive+source_timezone still localizes correctly (✓, prior `np.datetime64`
and Asia/Karachi tests re-confirmed passing); DST ambiguous/nonexistent still rejected (✓, re-confirmed
passing, unaffected by the classifier rewrite); duplicate/out-of-order after normalization still enforced (✓,
re-confirmed passing); resolution preservation still asserted on the unit itself (✓, both parametrized tests
re-confirmed passing); nullable volume, invalid/negative/infinite volume, complex-number rejection, and
positive-finite OHLC checks all re-confirmed passing, unmodified by this pass.

## 3d. New tests added for the TZ-7 resolution-aware repair (41 new test items, this pass)

**Direct classifier tests** (call `_classify_timestamp_element` directly, asserting the exact category, not
merely whether `validate_ohlcv` raises):

| Test | Cases | What it proves |
|---|---|---|
| `test_classify_coarse_resolution_numpy_datetime64_as_date_only` | `Y`, `M`, `W`, `D` (4) | Each coarse resolution unit classifies as `TS_DATE_ONLY` |
| `test_classify_time_bearing_resolution_numpy_datetime64_as_naive` | `h`, `m`, `s`, `ms`, `us`, `ns`, `ps`, `fs`, `as` (9) | Every time-bearing resolution unit classifies as `TS_NAIVE` |
| `test_classify_numpy_nat_as_null_at_representative_resolutions` | `D`, `h`, `ns`, `Y` (4) | `NaT` is `TS_NULL` regardless of resolution |
| `test_classify_plain_numpy_nat_no_explicit_unit_as_null` | 1 | A bare `np.datetime64("NaT")` with no explicit unit is still `TS_NULL` |
| `test_classify_unsupported_input_types` | `object()`, raw int epoch, `bytes`, `float`, `bool` (5) | Every one of these remains `TS_UNSUPPORTED` |
| `test_classify_none_and_pd_nat_as_null` | 1 | `None`, `pd.NaT`, `np.nan` all `TS_NULL` |
| `test_classify_datetime_date_inheritance_distinguished_correctly` | 1 | Naive `datetime` → `TS_NAIVE`; aware `datetime` → `TS_AWARE`; bare `date` → `TS_DATE_ONLY` — the inheritance ordering holds |
| `test_classify_pandas_timestamp_aware_and_naive` | 1 | `pd.Timestamp` aware/naive classify correctly |

**Integration tests** (through `validate_ohlcv` end-to-end):

| Test | Cases | What it proves |
|---|---|---|
| `test_day_or_coarser_numpy_datetime64_rejected_without_source_timezone` | `Y`, `M`, `W`, `D` (4) | Rejected as date-only even without `source_timezone` |
| `test_day_or_coarser_numpy_datetime64_rejected_even_with_source_timezone` | `Y`, `M`, `W`, `D` (4) | The exact TZ-7 adversarial case — rejected even *with* `source_timezone`, never invents midnight |
| `test_hour_and_finer_numpy_datetime64_remains_valid_with_source_timezone` | `h`, `m`, `s`, `ms`, `us`, `ns` (6) | Legitimate time-bearing resolutions still localize correctly; each test asserts `value.dtype == np.dtype(f"datetime64[{unit}]")` first, confirming the fixture actually retains the intended resolution before relying on it |
| `test_existing_aware_timestamp_and_daily_bar_behavior_unaffected_by_tz7_fix` | 1 | A legitimate full aware daily-bar (session-close convention) timestamp is unaffected |

Total: 8 direct-classifier test functions (26 parametrized cases) + 4 integration test functions (15
parametrized cases) = 41 new test items. Every UTC-instant assertion was independently computed by hand
(e.g. `05:00` Asia/Karachi → `00:00Z`); none is derived from `validate_ohlcv`'s own output.

## 4. New tests added for the timezone correction (8) — historical record, first timezone-correction pass

| Test | What it proves |
|---|---|
| `test_naive_timestamp_without_source_timezone_rejected` | The regression test for the confirmed defect — a naive timestamp with no `source_timezone` is rejected, not silently assumed UTC |
| `test_naive_psx_timestamp_localized_to_correct_utc_instant` | A naive 05:00 local + `source_timezone="Asia/Karachi"` (UTC+5) correctly becomes `00:00Z` |
| `test_naive_timestamp_with_explicit_utc_source_timezone_accepted` | A naive timestamp + `source_timezone="UTC"` is accepted, unchanged instant |
| `test_timezone_aware_timestamp_ignores_conflicting_source_timezone` | An already-aware instant is never reinterpreted even if a differing `source_timezone` is also supplied |
| `test_invalid_source_timezone_identifier_rejected` | A garbage `source_timezone` string is rejected immediately |
| `test_nonexistent_local_time_at_dst_spring_forward_rejected` | `2025-03-09 02:30` in `America/New_York` (the DST spring-forward gap) is rejected, not guessed |
| `test_ambiguous_local_time_at_dst_fall_back_rejected` | `2025-11-02 01:30` in `America/New_York` (the DST fall-back repeat) is rejected, not guessed |
| `test_naive_out_of_order_timestamps_rejected_after_localization` | Out-of-order detection still applies after the new naive→localize→UTC path, not only to already-aware input |
| `test_mixed_naive_and_aware_timestamps_in_one_dataset_rejected` | Mixing a naive and an aware representation in one column is rejected outright, not guessed at |

(9 listed; one more than the "8 new tests" headline figure because
`test_mixed_naive_and_aware_timestamps_in_one_dataset_rejected` was added alongside the originally-requested
set as a direct consequence of the per-element detection design — disclosed here, not hidden.)

## 5. Required test categories explicitly covered

Per this step's instructions: naive Asia/Karachi → correct UTC instant (✓, row 2 above); naive + explicit UTC
→ accepted (✓, row 3); naive without declared timezone → rejected (✓, row 1); existing timezone-aware offset
conversion remains correct (✓ — `test_timestamp_python_datetimes_and_offsets_normalized_to_utc`, a pre-
existing test, still passes unchanged, confirmed in the full run above); invalid timezone identifier →
rejected (✓, row 5); ambiguous/nonexistent local timestamps → handled safely (✓, rows 6–7); duplicate
instants in different timezones remain duplicates (✓ — `test_duplicate_timestamps_rejected_including_
timezone_equivalents`, a pre-existing test using two different *aware* representations of the same instant,
still passes unchanged; a naive-vs-aware duplicate was not additionally tested because that combination is
rejected outright as a mixed dataset, per row 9 — this is a deliberate, documented design choice, not an
omission); out-of-order timestamps remain rejected after normalization (✓, row 8, specifically exercising the
new naive→localize path, complementing the pre-existing aware-path test).
