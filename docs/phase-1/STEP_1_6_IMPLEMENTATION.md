# Phase 1, Step 1.6 — Backend Test Reliability and Baseline Repair (Corrected)

| Field | Value |
|---|---|
| Date | 2026-12-21 (timezone-correctness repair → independent audit → defect remediation → second independent re-verification → structural repair → third independent audit → TZ-7 resolution-aware repair — all same day) |
| Scope | Repair pandas-3 timestamp-resolution failure + canonical-contract corrections for nullable volume, out-of-order timestamps, timezone boundary, and complex numeric rejection + timezone-contract enforcement (§2.3-REVISED) + type-specific defect remediation (§2.3-FINAL) + structural, fail-closed timestamp classification repair for Findings TZ-5/TZ-6 (§2.3-STRUCTURAL) + **resolution-aware `numpy.datetime64` classification repair for Finding TZ-7 (§2.3-RESOLUTION below)** |
| Dependencies changed | **None** (`pyproject.toml` and `uv.lock` unchanged) |
| Backend test suite | **140 passed, 0 failed, 2 warnings** (`EXIT_CODE=0`) — updated from `99 passed` after the TZ-7 repair added 41 test items (direct classifier tests plus integration tests) |
| Import-linter | **11 kept, 0 broken** (`EXIT_CODE=0`) |
| Status | **COMPLETE — AWAITING OWNER REVIEW** (a third independent audit's REQUIRES CORRECTION verdict (Finding TZ-7) has been remediated; this document records that remediation, not a new acceptance decision) |

> **Final correction note (2026-12-21, same day)**: an independent review found that §2.3 below, as
> originally written, only *documented* a timezone contract without the function actually *enforcing* it —
> `validate_ohlcv` still called `pd.to_datetime(..., utc=True, errors="raise")` unconditionally, silently
> treating every naive timestamp as UTC regardless of its real source (wrong for PSX, `Asia/Karachi`, UTC+5).
> §2.3 is **superseded by §2.3-REVISED** immediately below, which is what the code did after that pass.

> **Defect-remediation note (2026-12-21, same day, after an independent acceptance audit)**: the independent
> audit (`docs/audits/STEP_1_6_FINAL_INDEPENDENT_ACCEPTANCE_AUDIT.md`) returned **REQUIRES CORRECTION**,
> finding that §2.3-REVISED's own `_element_is_aware` helper had no branch for raw `numpy.datetime64`
> scalars (Finding TZ-1, High) — such a value, hidden in a column alongside at least one detected-aware
> value, was silently treated as UTC. §2.3-REVISED is now **superseded by §2.3-FINAL** immediately below,
> which fixes TZ-1 and documents the disposition of TZ-2/TZ-3/TZ-4. §2.3-REVISED's text is kept for the
> record, not deleted.

> **Structural-repair note (2026-12-21, same day, after a second independent re-verification)**: a fresh,
> independent pass (`docs/audits/STEP_1_6_FINAL_ACCEPTANCE_REVERIFICATION.md`) deliberately went beyond the
> existing test suite and found that §2.3-FINAL's fix was itself type-specific, not structural: a bare
> `datetime.date` bypassed `_element_is_aware` exactly as `numpy.datetime64` had (Finding TZ-5, High) —
> same mechanism, different type, because the design's *default* for an unrecognized type was "unknown"
> rather than "rejected." That review also found TZ-4's resolution attributed `source_timestamp`
> responsibility less precisely than `MARKET_DATA_ARCHITECTURE.md` actually does (Finding TZ-6, Medium).
> §2.3-FINAL is now **superseded by §2.3-STRUCTURAL** immediately below, which replaces the per-type patch
> pattern with a fail-closed classifier and corrects TZ-6's attribution. §2.3-FINAL's text is kept for the
> record, not deleted.

> **Resolution-aware repair note (2026-12-21, same day, after a third independent audit)**: a third,
> independent audit (`docs/audits/STEP_1_6_FINAL_STRUCTURAL_ACCEPTANCE_AUDIT.md`) confirmed TZ-1 through TZ-6
> all genuinely fixed/resolved, but found that §2.3-STRUCTURAL's classifier, while exhaustive over *types*,
> was not exhaustive over the *semantic content* a single type can carry: every `numpy.datetime64` was
> classified `TS_NAIVE` regardless of resolution, so a day-or-coarser-resolution value (e.g.
> `numpy.datetime64("2025-01-15")`, `datetime64[D]` — no time-of-day at all) bypassed the TZ-5 date-only rule
> and could silently acquire an invented midnight during localization (Finding TZ-7, High). §2.3-STRUCTURAL is
> now **superseded by §2.3-RESOLUTION** immediately below, which makes the classifier resolution-aware for
> `numpy.datetime64` specifically. §2.3-STRUCTURAL's text is kept for the record, not deleted.

---

## 1. Original Failure & Root Cause

```text
FAILED tests/unit/test_market_data.py::test_valid_ohlcv - AssertionError: assert 'datetime64[us, UTC]' == 'datetime64[ns, UTC]'
```

1. **Test fragility (pandas 3 default resolution):** pandas 3.1.2 parses ISO-8601 timestamps into `datetime64[us, UTC]` instead of `datetime64[ns, UTC]`.
2. **Production data-integrity defect (Step 0.1 audit):** `validate_ohlcv()` previously relied on comparison operators that evaluate to `False` on `NaN`, allowing null/all-`NaN` rows, non-finite values, and empty datasets to pass silently.

---

## 2. Four Review Corrections Applied (Following Independent Review)

After independent review returned `REQUIRES CORRECTION`, the following four issues were fixed while preserving the pandas 3 fix and previous review bundle (`MONTE_CARLO_QUANTLAB_STEP_1_6_REVIEW.zip`):

### 2.1 Nullable volume semantics (`CANONICAL_DATA_MODEL.md §1`)
- `PRICE_COLS = ["open", "high", "low", "close"]` remain strictly required, real numeric, non-null, finite, and strictly positive.
- `volume` may be explicitly null (`None`, `np.nan`, `pd.NA`), supporting venue-less OTC series (e.g., XAUUSD).
- Non-null `volume` must be real numeric, finite (`inf`/`-inf` rejected), and non-negative (`< 0` rejected).
- Numeric parsing failures (e.g., `"bad"`, `"not-a-number"`) raise `ValueError` via `pd.to_numeric(..., errors="raise")` before any null check and never become valid null volume.
- **Documented DataFrame limitation:** once pandas stores values in a float/nullable Series, `None`, `np.nan`, and `pd.NA` are collapsed to missing markers. The generic DataFrame validator cannot distinguish an upstream *declared* null from an upstream `NaN` that originated before `validate_ohlcv`. The smallest compatible Phase 2 solution is for provider adapters/ingestion schemas to pass an explicit null-volume flag or nullable schema contract.

### 2.2 Out-of-order timestamp handling (`CANONICAL_DATA_MODEL.md §3.6`)
- Removed silent `sort_values("timestamp")` which erased evidence of provider ordering problems.
- Added explicit check: `if not out["timestamp"].is_monotonic_increasing: raise ValueError("Out-of-order timestamps")`.
- Preserved duplicate rejection (including timezone-equivalent instants) and ascending dataset reindexing.
- **Pipeline boundary:** `validate_ohlcv` rejects out-of-order input; the future Phase 2 ingestion service will catch and classify out-of-order events as `HIGH` quality findings (`data_status = quarantined`).

### 2.3 Timestamp timezone contract (`CANONICAL_DATA_MODEL.md §3.1`) — **superseded, see 2.3-REVISED**
- ~~Documented explicit upstream adapter responsibilities in `validate_ohlcv`'s docstring~~ — this is exactly
  the gap the final correction closes: the contract was documented, but the function signature had no
  parameter through which it could ever actually be supplied or enforced, so every naive timestamp was in
  practice silently treated as UTC. Kept here, not deleted, as the honest record of what this step originally
  did (document only) versus what it now does (§2.3-REVISED: enforce).

### 2.3-REVISED — Timestamp timezone contract, now actually enforced (final correction, same day) — **superseded, see 2.3-FINAL**
- `validate_ohlcv(frame, *, source_timezone: str | None = None)` — new keyword-only parameter.
- **Timezone-aware input** (ISO string with an explicit offset/`Z`, or a `datetime`/`Timestamp` with `tzinfo`
  set): converted to UTC; the instant is never reinterpreted; a supplied `source_timezone` is ignored for
  already-aware data by policy (it only disambiguates naive timestamps).
- **Naive input**: **rejected** unless `source_timezone` is explicitly supplied (an IANA zone name, e.g.
  `"Asia/Karachi"` for PSX, `"UTC"` where an adapter has confirmed its naive timestamps are UTC). When
  supplied, the identifier is validated (`zoneinfo.ZoneInfo`, stdlib — no new dependency), the column is
  localized (`tz_localize(source_timezone, ambiguous="raise", nonexistent="raise")`), then converted to UTC.
- **Ambiguous/nonexistent local times** at a DST transition are rejected, never silently guessed through.
- **Per-element awareness pre-check**: required because pandas 3's `pd.to_datetime` refuses to parse a column
  mixing distinct UTC offsets at all unless `utc=True` is passed from the start, even when every value is
  individually aware — checking per raw element, before any whole-column parse, is what makes correctly
  distinguishing "uniformly aware," "uniformly naive," and "a rejected mix of both" possible at all.
- **Gap found by the independent audit (Finding TZ-1, High)**: the per-element check
  (`_element_is_aware`) recognized `str`, `datetime`, and `pandas.Timestamp`, but had **no branch for a raw
  `numpy.datetime64` scalar** — such a value fell through to `return None` ("unknown"), silently excluded
  from the aware/naive/mixed determination. A column mixing one detected-aware value with a hidden
  `np.datetime64` was classified `is_aware=True` and the hidden naive value was reinterpreted as UTC without
  ever consulting `source_timezone` — reproducing, for that one representation, the exact defect this whole
  correction exists to close. See §2.3-FINAL for the fix.

### 2.3-FINAL — Timestamp timezone contract, with the independent audit's findings resolved (defect remediation, same day) — **superseded, see 2.3-STRUCTURAL**

**TZ-1 (High) — fixed.** `_element_is_aware` now has an explicit `isinstance(value, np.datetime64)` branch
that always returns `False` (naive) — a bare `numpy.datetime64` has no timezone concept at all, not even an
implicit UTC, so it can never be mistaken for aware. `np.datetime64("NaT")` is unaffected (still caught by
the pre-existing `pd.isna()` check and deferred to the "missing timestamp" error, not misclassified either
way). The exact adversarial input from the audit report was re-run after the fix and now correctly raises
`"Cannot mix timezone-aware and naive timestamps in one dataset"` instead of silently succeeding. 7 new
tests added (`test_raw_numpy_datetime64_without_source_timezone_rejected`,
`test_raw_numpy_datetime64_localized_to_correct_utc_instant`,
`test_aware_datetime_mixed_with_raw_numpy_datetime64_rejected`,
`test_raw_numpy_datetime64_mixed_with_naive_python_datetime_localized_correctly`,
`test_numpy_datetime64_nat_rejected`,
`test_pandas_timestamp_and_python_datetime_still_behave_correctly_after_tz1_fix`,
`test_aware_data_with_invalid_source_timezone_still_rejected_eagerly`).

**TZ-2 (Low) — documented, behavior unchanged.** The audit found that `source_timezone` is validated eagerly
(before awareness is even determined) rather than only when the data turns out to be naive, undisclosed by
the docstring's per-branch structure. Considered whether to make validation conditional on the naive branch
instead: **kept the eager, fail-fast behavior** — it is strictly safer (a caller's typo is surfaced
immediately rather than only on some inputs) and changing it would be a behavior change to an
already-accepted contract for no safety gain. The docstring now states explicitly that validation is eager
and independent of whether the data is ultimately aware or naive; a test
(`test_aware_data_with_invalid_source_timezone_still_rejected_eagerly`) locks this in.

**TZ-3 (Low, test gap) — fixed.** `test_timestamp_resolutions_preserved_as_utc` now asserts
`result["timestamp"].dtype.unit == unit` directly (not only `DatetimeTZDtype` + `tz == "UTC"`), for every
pandas-3 supported unit (`s`/`ms`/`us`/`ns`). Empirically reconfirmed during remediation: the resolution is
preserved exactly, with no legitimate normalization by pandas to document instead. A second parametrized
test, `test_timestamp_resolutions_preserved_through_naive_localization_path`, extends the same assertion to
the naive-input + `source_timezone` localization path, which the original test did not cover at all.

**TZ-4 (Medium, pre-existing) — resolved by explicit scope documentation, no architecture change.**
Determined, based on `validate_ohlcv`'s actual input contract (`REQUIRED` accepts only a single, already-merged
`timestamp` column — there is no parameter through which a separate `source_timestamp` could ever be supplied),
that this function **is a narrow normalizer**, not the complete canonical data-model boundary: it structurally
cannot preserve a `source_timestamp` it is never given. The docstring now states this explicitly as a "Scope
boundary" paragraph, naming the Phase 2 provider-adapter/ingestion layer (not yet implemented in this
repository) as the party responsible for capturing `source_timestamp` before calling this function and
storing it alongside the `ts_utc` this function produces. No ingestion redesign was implemented — per
instructions, this finding is resolved by making the existing scope boundary explicit, not by building the
missing layer.

- Full detail, exact before/after behavior, and the unified diff against the prior (§2.3-REVISED)
  implementation: this step's review bundle (`MONTE_CARLO_QUANTLAB_STEP_1_6_FINAL_CORRECTED_REVIEW.zip`).
- **Gap found by the second independent re-verification (Finding TZ-5, High)**: the TZ-1 fix above added one
  `isinstance(value, np.datetime64)` branch — a type-specific patch, not a structural one. A bare
  `datetime.date` object (not a `datetime.datetime` — `date` is the *parent* class, not a subtype) matched
  none of `_element_is_aware`'s branches and fell through to the same unsafe `return None` default that had
  let `np.datetime64` through before TZ-1 was fixed. Mixed with a detected-aware value, the bare `date` was
  silently treated as UTC midnight, with `source_timezone` never consulted. See §2.3-STRUCTURAL for the fix.
- **Imprecision found by the same re-verification (Finding TZ-6, Medium)**: TZ-4's resolution attributed
  `source_timestamp` preservation to "the Phase 2 provider-adapter/ingestion layer" alone.
  `docs/architecture/MARKET_DATA_ARCHITECTURE.md` §4 instead assigns that to the **Normalization Service**
  (of which this function is the current, partial implementation), with adapters responsible only for
  preserving it verbatim. See §2.3-STRUCTURAL for the corrected attribution.

### 2.3-STRUCTURAL — Fail-closed timestamp classification, replacing the type-specific patch pattern (structural repair, same day) — **superseded, see 2.3-RESOLUTION**

**TZ-5 (High) — fixed structurally, not with another isolated type patch.** `_element_is_aware` (which
returned `True`/`False`/`None`, with `None` meaning "unknown — treat as if absent") is **replaced** by
`_classify_timestamp_element`, which returns one of exactly five named categories — `TS_AWARE`, `TS_NAIVE`,
`TS_DATE_ONLY`, `TS_NULL`, `TS_UNSUPPORTED` — with **no implicit default**. Every `return` in the new function
names its category explicitly; a representation the function does not recognize is always `TS_UNSUPPORTED`,
which `validate_ohlcv` now rejects outright, immediately, naming the offending value and its type. This
closes the *pattern*, not just the one instance: any future unrecognized type lands in `TS_UNSUPPORTED` and
is rejected, rather than needing its own discovered-after-the-fact patch.

`datetime.datetime` is checked for before `datetime.date` (required, since `datetime` is a `date` subclass,
not the reverse — checking `date` first would misclassify every full timestamp as date-only). The exact TZ-5
adversarial input (an aware `datetime` + a bare `date` in one column) was re-run after the fix and now
correctly raises `"Bare date-only values..."` instead of silently succeeding.

**Date-only semantics are handled as their own category, not as "naive."** A bare `datetime.date` is
**always rejected**, unconditionally — even when `source_timezone` is supplied, and even as the only value in
the column (this is a deliberate behavior *change* from the TZ-1-era code, which accidentally accepted a
pure-date column via the "empty awareness set defaults to naive" fallback; disclosed here, not hidden). The
reason, per the task's own instruction: `source_timezone` alone does not establish the correct convention for
turning a daily bar's date label into a specific instant — it might be the session open, the session close,
or an exchange-local midnight, and this generic normalizer must never invent one. See the docstring's
"Date-only semantics" note and the "Scope boundary" paragraph (TZ-6, below) for where that interpretation
responsibility belongs instead.

**Unsupported types are now also explicit, fail-closed, and disclosed as a behavior change.** A raw
numeric epoch value (e.g., nanoseconds-since-epoch as a Python `int`) was, before this repair, silently
accepted via `pd.to_datetime`'s own numeric-timestamp interpretation — not a defect, since an epoch value is
inherently UTC-unambiguous, but never a feature this project explicitly decided to support either. It is now
`TS_UNSUPPORTED` and rejected with a clear error, consistent with the fail-closed design: every accepted
representation is now an explicit, named category, not an accident of what pandas happens to parse.

**12 new tests added**: `test_bare_date_mixed_with_aware_datetime_rejected`,
`test_bare_date_alone_rejected_without_source_timezone`,
`test_bare_date_never_silently_becomes_utc_midnight_even_with_source_timezone`,
`test_datetime_remains_distinguishable_from_bare_date`,
`test_unsupported_timestamp_types_rejected_with_useful_error` (parametrized: raw int epoch, `object()`,
`bytes`, `float`), `test_unsupported_type_mixed_with_aware_value_rejected`,
`test_four_aware_representations_str_datetime_timestamp_unify_and_detect_duplicate`,
`test_aware_representations_plus_naive_numpy_datetime64_rejected_deterministically`,
`test_null_and_nat_values_remain_rejected_after_structural_change` (parametrized: `None`, `pd.NaT`, `np.nan`,
`np.datetime64("NaT")`).

**TZ-6 (Medium) — resolved with corrected attribution, not scope expansion.** The docstring's "Scope
boundary" paragraph now names three distinct responsibilities instead of collapsing them into one: (1) this
function — the narrow timestamp/OHLC normalizer; (2) the Normalization Service
(`MARKET_DATA_ARCHITECTURE.md` §2/§4) — the architecturally-assigned owner of producing the full canonical
bar schema (`"UTC ts, source_timestamp, ..."`) by combining this function's UTC conversion with a
`source_timestamp` an adapter supplies, of which this function is the current, partial implementation,
confirmed by `docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md`; (3) provider adapters — responsible for
preserving the provider's original timestamp/date label verbatim and supplying a correctly-interpreted full
timestamp, per each provider's own confirmed convention. No dual-timestamp storage, Normalization Service, or
adapter was implemented — this is a documentation-attribution correction only, as instructed.

- Full detail, exact before/after behavior, and the unified diff against the prior (§2.3-FINAL)
  implementation: this step's review bundle (`MONTE_CARLO_QUANTLAB_STEP_1_6_STRUCTURAL_TIMESTAMP_REVIEW.zip`).
- **Gap found by a third independent audit (Finding TZ-7, High)**: `_classify_timestamp_element`'s
  `numpy.datetime64` branch returned `TS_NAIVE` unconditionally, without inspecting the value's resolution.
  A day-or-coarser-resolution value — `numpy.datetime64("2025-01-15")` is `datetime64[D]`, with no
  time-of-day at all, semantically identical to `datetime.date` — was therefore treated as an ordinary naive
  timestamp and silently given an invented midnight when `source_timezone` was supplied, bypassing the TZ-5
  date-only rule through a different representation of the same underlying type the TZ-1 fix had already
  covered. See §2.3-RESOLUTION for the fix.

### 2.3-RESOLUTION — Resolution-aware `numpy.datetime64` classification (TZ-7 repair, same day)

**TZ-7 (High) — fixed, and scoped to the specific gap, not a new unrelated mechanism.**
`_classify_timestamp_element`'s `numpy.datetime64` branch now reads the value's resolution unit via
`np.datetime_data(value.dtype)` — the numpy-supported inspection mechanism, never by parsing a string
representation — and classifies it explicitly:

| Resolution unit | Classification |
|---|---|
| `Y`, `M`, `W`, `D` (year/month/week/day — no time-of-day at all) | `TS_DATE_ONLY` |
| `h`, `m`, `s`, `ms`, `us`, `ns`, `ps`, `fs`, `as` (carries a real, even if coarse, time-of-day) | `TS_NAIVE` |
| Any other/unrecognized unit | `TS_UNSUPPORTED` — **never** defaulted to `TS_NAIVE` |

`NaT` at any resolution, including the deprecated "generic" unit a bare `numpy.datetime64("NaT")` carries
with no explicit unit, continues to be caught by the pre-existing `pd.isna()` check *before* this resolution
logic ever runs, so it is `TS_NULL` regardless of resolution — confirmed by a dedicated test, not merely
assumed from the `NaT` singleton's identity check alone.

The exact TZ-7 adversarial input from the audit report was re-run after the fix:
```python
value = np.datetime64("2025-01-15")       # datetime64[D] — the natural result of
                                            # constructing from a bare date string
validate_ohlcv(frame, source_timezone="Asia/Karachi")
# Before this fix: ACCEPTED, Timestamp('2025-01-14 19:00:00+0000', tz='UTC') — midnight invented.
# After this fix:  ValueError("Bare date-only values (datetime.date, or numpy.datetime64 at
#                   Y/M/W/D resolution ...) are rejected: ...")
```
Y/M/W resolutions were independently re-verified to be rejected the same way, and `h` through `ns`
resolutions were independently re-verified to remain valid and correctly localized when `source_timezone`
is supplied (e.g. an `h`-resolution `05:00` Asia/Karachi value correctly resolves to `00:00Z`, matching the
existing UTC+5 math).

**This does not change the public function signature.** No new parameter was added or considered necessary;
the fix is entirely internal to `_classify_timestamp_element`.

**41 new test items added** (8 new test functions, one of which is parametrized across 9 resolution units):
direct, table-driven classifier tests asserting the exact category returned —
`test_classify_coarse_resolution_numpy_datetime64_as_date_only` (`Y`/`M`/`W`/`D`),
`test_classify_time_bearing_resolution_numpy_datetime64_as_naive` (`h`/`m`/`s`/`ms`/`us`/`ns`/`ps`/`fs`/`as`),
`test_classify_numpy_nat_as_null_at_representative_resolutions`,
`test_classify_plain_numpy_nat_no_explicit_unit_as_null`,
`test_classify_unsupported_input_types`, `test_classify_none_and_pd_nat_as_null`,
`test_classify_datetime_date_inheritance_distinguished_correctly`,
`test_classify_pandas_timestamp_aware_and_naive` — plus integration tests through `validate_ohlcv`:
`test_day_or_coarser_numpy_datetime64_rejected_without_source_timezone`,
`test_day_or_coarser_numpy_datetime64_rejected_even_with_source_timezone` (both parametrized `Y`/`M`/`W`/`D`),
`test_hour_and_finer_numpy_datetime64_remains_valid_with_source_timezone` (parametrized `h`/`m`/`s`/`ms`/`us`/`ns`,
with an explicit `assert value.dtype == np.dtype(f"datetime64[{unit}]")` confirming the test fixture actually
retains the intended scalar resolution before relying on it), and
`test_existing_aware_timestamp_and_daily_bar_behavior_unaffected_by_tz7_fix` (regression guard for a
legitimate full aware daily-bar timestamp).

**One new, disclosed test-only warning**: `test_classify_plain_numpy_nat_no_explicit_unit_as_null` triggers a
`DeprecationWarning` from numpy itself (`"The 'generic' unit for NumPy timedelta is deprecated..."`) because
constructing `numpy.datetime64("NaT")` with no explicit unit uses numpy's deprecated generic-unit path. This
is numpy's own deprecation notice, not a defect in this project's code; the assertion the test makes
(`TS_NULL`) still passes correctly, and the test deliberately exercises this exact construction because it
is a real input shape (callers are not required to specify a unit when constructing a NaT) that must still be
classified safely.

- Full detail, exact before/after behavior, and the unified diff against the prior (§2.3-STRUCTURAL)
  implementation: this step's review bundle (`MONTE_CARLO_QUANTLAB_STEP_1_6_TZ7_RESOLUTION_REVIEW.zip`).

### 2.4 Real-valued numeric validation (reject complex numbers)
- Added `_has_complex_values(series)` checked **before** `pd.to_numeric` or `to_numpy(dtype=float)` so complex dtypes (`complex128`) and object-dtype `complex` elements (e.g., `10+1j`, `12+0j`, `100+2j`) raise `ValueError` instead of silently discarding imaginary components.

---

## 3. Deferred Issues (Out of Scope for Step 1.6)

- Frontend `ImportMeta.env` TypeScript build error (Step 1.7).
- CI workflow wiring (Step 1.8).
- SEC-F01, SEC-F02 (Phase 15), SEC-F03 (Phase 2).
- Phase 2 ingestion pipeline (`data_status = quarantined` classification and explicit adapter null-volume flag/schema).
