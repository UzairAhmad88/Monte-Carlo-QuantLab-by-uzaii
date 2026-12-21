# Step 1.6 — Final Structural Acceptance Audit

| Field | Value |
|---|---|
| Date | 2026-12-21 |
| Auditor role | Independent, adversarial acceptance audit — third audit cycle on this step, not a continuation of the engineer who built the structural classifier |
| Subject | The fail-closed `_classify_timestamp_element` structural repair (TZ-5/TZ-6 remediation) |
| Method | Direct inspection of on-disk files; independent re-execution of every gate; adversarial inputs constructed specifically to probe for a *third* occurrence of the defect class already found twice (TZ-1, TZ-5) |
| **Executive verdict** | **REQUIRES CORRECTION** |

TZ-1 through TZ-4 are confirmed, independently, still fixed/resolved. **TZ-5 is confirmed genuinely fixed**
for the bare-`datetime.date` case it was built to close, including the specific "never invent midnight even
with `source_timezone`" guarantee. **TZ-6 is confirmed resolved** with accurate architecture attribution.
However, adversarial testing beyond the existing suite found **one new, reproducible, High-severity defect
of the same underlying class, inside the very type the TZ-1 fix already covers**: a `numpy.datetime64` value
at day-or-coarser resolution (`datetime64[D]`, `[W]`, `[M]`, `[Y]`) is still classified `TS_NAIVE`, not
`TS_DATE_ONLY`, and silently acquires an invented midnight when `source_timezone` is supplied — exactly the
harm the date-only rule exists to prevent, reached through numpy's own resolution system rather than through
an unrecognized Python type. This is why the verdict is REQUIRES CORRECTION rather than ACCEPT WITH
CONDITIONS.

---

## 1. Structural Classifier Assessment — `src/quantlab/market_data/normalization/ohlcv.py` (inspected fresh, in full)

`_classify_timestamp_element` (lines 30–87) returns exactly one of five named constants
(`TS_AWARE`/`TS_NAIVE`/`TS_DATE_ONLY`/`TS_NULL`/`TS_UNSUPPORTED`) for every branch; there is no bare
`return None` or implicit fall-through left anywhere in the function — confirmed by reading every line, not
by trusting the implementation report's description of it.

| Required coverage item | Verified against source | Result |
|---|---|---|
| `datetime.datetime` vs `datetime.date` inheritance | Lines 63–75: `datetime`/`Timestamp` checked *before* `date`, with a comment explaining why (`datetime` is a `date` subclass) | Correct order, confirmed by direct test: `isinstance(datetime(...), date)` is `True` but `isinstance(date(...), datetime)` is `False` |
| `pandas.Timestamp` and `pd.NaT` | Line 67 (`Timestamp` is a `datetime` subclass, one branch covers both); line 56 (`value is pd.NaT`) | Correct |
| `numpy.datetime64` and `numpy.datetime64('NaT')` | Line 76 (always `TS_NAIVE`); `NaT` caught earlier by `pd.isna()` at line 59 | **Partially correct — see Finding TZ-7 below**: correct for `NaT` and for standard-resolution values, incorrect for day-or-coarser resolution |
| ISO strings with `Z`/explicit offset vs naive strings | Lines 81–86: parsed via `pd.Timestamp`, classified by `.tzinfo` | Correct, re-verified with `"2025-01-01T00:00:00Z"` → aware, `"2025-01-01T00:00:00"` → naive |
| Malformed strings | Lines 82–85: parse failure → `TS_UNSUPPORTED` | Correct, re-verified with `"not-a-timestamp"` |
| Python `datetime`/`date` subclasses | `isinstance` checks respect inheritance by construction | Correct in principle; not separately adversarially tested with a custom subclass in this audit beyond confirming the mechanism, since Python's own `isinstance` semantics make this a non-issue |
| Mixed object-dtype columns | Lines 235–263 (classify every element, then decide) | Correct, re-verified with 3-, 4-, and 5-element heterogeneous mixes |
| Mixed UTC offsets | Line 273 (`pd.to_datetime(..., utc=True)` unification) | Correct, re-verified with three distinct offsets representing the same instant → duplicate correctly detected |
| Null values | Lines 56–61 | Correct |
| Unsupported objects (`object()`, raw `int`, `bytes`, `float`) | Line 87 (default `TS_UNSUPPORTED`) | Correct, re-verified for all four |

### Finding TZ-7 (High, NEW) — coarse-resolution `numpy.datetime64` values bypass the date-only rule

**Location:** `_classify_timestamp_element`, line 76 — `if isinstance(value, np.datetime64): return TS_NAIVE`.
This branch does not inspect the value's resolution (`value.dtype`); every `numpy.datetime64`, regardless of
whether it carries a genuine time-of-day or not, is classified identically.

A `numpy.datetime64` constructed from a bare date string — `np.datetime64("2025-01-15")` — has **day
resolution** (`dtype('datetime64[D]')`) and carries **no time-of-day at all**, exactly the same semantic gap
`datetime.date` has (which the date-only rule exists specifically to reject). But because this value's
*type* is `numpy.datetime64`, not `datetime.date`, it is classified `TS_NAIVE` rather than `TS_DATE_ONLY`,
and — when `source_timezone` is supplied — is silently given an invented midnight exactly as the pre-TZ-5
code invented one for bare dates.

**Independently reproduced:**
```python
value = np.datetime64("2025-01-15")             # the single most natural way to construct one from a
print(value.dtype)                                # bare date string — dtype('datetime64[D]')
frame = pd.DataFrame({"timestamp": pd.Series([value], dtype=object), ...})
validate_ohlcv(frame, source_timezone="Asia/Karachi")
# -> ACCEPTED: Timestamp('2025-01-14 19:00:00+0000', tz='UTC')
# Midnight 2025-01-15 in Asia/Karachi (UTC+5) was invented, then converted to UTC — the day-resolution
# value never had a time-of-day in the first place, and source_timezone alone cannot establish one, by
# the exact same reasoning the "Date-only semantics" docstring section gives for bare `datetime.date`.
```
Without `source_timezone`, the same value is rejected — but with the generic `"Naive timestamps require an
explicit source_timezone"` message, not the more specific (and, per the project's own stated policy, more
correct) `"Bare date-only values..."` rejection. The function's behavior is therefore inconsistent across
two representations of the identical semantic situation (a date with no time-of-day): a Python `date` is
always rejected, even with `source_timezone`; a day-resolution `numpy.datetime64` is *accepted* with
`source_timezone`, with an invented midnight.

**Realistic likelihood:** This is not a contrived edge case. `np.datetime64(date_string)` on a bare
`"YYYY-MM-DD"` string — exactly the shape a CSV or JSON daily-bar field is likely to contain — **defaults to
day resolution automatically**, with no special effort required to construct it. This is, if anything, a
more natural trigger than the bare `datetime.date` case TZ-5 fixed. It is scoped to object-dtype columns
specifically: a **native** pandas `DataFrame` column cannot actually hold `datetime64[D]` dtype in this
project's pandas version (`pd.array([...], dtype="datetime64[D]")` itself raises `ValueError:
datetime64 ... resolutions other than 's', 'ms', 'us', and 'ns' are no longer supported` — independently
confirmed during this audit), and assigning a raw day-resolution numpy array as a DataFrame column causes
pandas to silently upconvert it to `datetime64[s]` *before* this function ever sees it, which already bakes
in a midnight assumption pandas itself makes, not something `validate_ohlcv` could detect or prevent. The
gap is real and reachable specifically through an **object-dtype** column carrying individual
`numpy.datetime64` scalars constructed directly (not through a native pandas array) — a realistic shape for
hand-assembled or heterogeneous adapter code, same as the TZ-1 and TZ-5 triggers were.

**Pattern note:** This is the third occurrence of the same underlying defect class (TZ-1: unrecognized type
defaulted to "unknown"; TZ-5: a different unrecognized type, same mechanism; TZ-7: a *recognized* type whose
*value-level property* — resolution — the classifier does not inspect). The fix for TZ-5 correctly closed the
"unrecognized type" failure mode structurally, but a classifier that is exhaustive over *types* is not
automatically exhaustive over *values within a type* that carry different semantic content. `np.datetime64`
is not a single semantic category; `datetime64[D]`/`[W]`/`[M]`/`[Y]` lack time-of-day entirely, while
`datetime64[h]`/`[m]`/`[s]`/`[ms]`/`[us]`/`[ns]` have one (even if coarse, an hour-resolution value still
names an hour). `_classify_timestamp_element` should inspect `value.dtype` for `numpy.datetime64` values and
return `TS_DATE_ONLY` for day-or-coarser resolutions, exactly as it already does for `datetime.date`.

---

## 2. Adversarial Date-Only Verification

| Check | Result |
|---|---|
| Bare `date` alone, no `source_timezone` | Rejected: `"Bare date-only values..."` — confirmed |
| Bare `date` mixed with an aware `datetime` | Rejected: `"Bare date-only values..."` — confirmed (date-only check runs before the mixed-aware/naive check) |
| Bare `date` with `source_timezone` supplied | **Still rejected**, unconditionally — confirmed; this is the core TZ-5 guarantee and it holds |
| No date-only value becomes midnight UTC implicitly | True **for `datetime.date`** — false for coarse-resolution `numpy.datetime64` (Finding TZ-7) |
| Legitimate daily bars remain supported | Confirmed — a full aware timestamp (e.g. a `17:00+05:00` session-close convention) and a full naive timestamp with `source_timezone` both validate correctly; the date-only rule does not reject any input that actually carries a time-of-day |

---

## 3. Timezone and Financial-Data Correctness — independently recomputed

| Scenario | Independently computed expected UTC | Actual result | Match |
|---|---|---|---|
| `05:00` Asia/Karachi (UTC+5, no DST) | `00:00Z` | `2025-01-01 00:00:00+0000` | ✅ |
| `12:30` explicit UTC | `12:30Z` (unchanged) | `2025-01-01 12:30:00+0000` | ✅ |
| Three distinct aware offsets (`+00:00`, `+05:00`, `+05:30`) all representing `2025-01-01T00:00:00Z` | Same instant → duplicate | `ValueError("Duplicate timestamps")` | ✅ |
| Naive + aware mixed in one column | Rejected | `ValueError("Cannot mix timezone-aware and naive timestamps...")` | ✅ |
| `2025-03-09 02:30` `America/New_York` | Nonexistent (US spring-forward gap, confirmed real 2025 DST date) | Rejected, correctly explained | ✅ |
| `2025-11-02 01:30` `America/New_York` | Ambiguous (US fall-back repeat, confirmed real 2025 DST date) | Rejected, correctly explained | ✅ |
| Out-of-order after localization | Rejected, not re-sorted | `ValueError("Out-of-order timestamps")` | ✅ |
| Resolution `s`/`ms`/`us`/`ns` round-trip | Unit preserved exactly | All four confirmed `dtype.unit == unit` | ✅ |
| Already-aware instants | Never reinterpreted, regardless of `source_timezone` | Confirmed: an aware `Z` timestamp with a conflicting `source_timezone="Asia/Karachi"` still resolves to its own, unchanged instant | ✅ |

No incorrect UTC-math result was found anywhere in this re-verification.

---

## 4. TZ-6 Architecture Consistency — `docs/architecture/MARKET_DATA_ARCHITECTURE.md` re-read in full

The docstring's "Scope boundary" paragraph (`ohlcv.py` lines 169–203) now distinguishes exactly the three
layers the architecture document specifies:
1. **This function** — explicitly called "the existing, narrow OHLCV timestamp/numeric normalizer," stated to
   receive no `source_timestamp` input and return none.
2. **The Normalization Service** — explicitly identified, citing `MARKET_DATA_ARCHITECTURE.md` §2's sequence
   diagram and §4, as the architecturally-assigned owner of producing the full canonical schema
   (`"UTC ts, source_timestamp, ..."`), with this function named as its "current, partial implementation" —
   not its complete one.
3. **Provider adapters** — explicitly assigned the responsibility of preserving the original
   timestamp/date label verbatim and supplying a correctly-interpreted full timestamp.

The paragraph closes with: *"No code implementing the Normalization Service's `source_timestamp`
passthrough, or any provider adapter, exists in this repository yet."* — **this is not a claim that the full
canonical behavior is already implemented**; it is an explicit disclaimer that it is not. Checked directly:
no code anywhere in `src/` implements `source_timestamp` passthrough or a provider adapter. This finding is
confirmed resolved, consistent with the architecture document, and does not overclaim completeness.

---

## 5. Fresh Execution Gates (independently re-run, 2026-12-21)

| # | Gate | Command | Result | Exit |
|---|---|---|---|---|
| 1 | Focused market-data tests | `uv run --frozen --extra dev pytest tests/unit/test_market_data.py -v` | `67 passed in 2.50s` | `0` |
| 2 | Full backend suite | `uv run --frozen --extra dev pytest -v` | `99 passed, 1 warning in 4.71s` | `0` |
| 3 | Security/config tests | `uv run --frozen --extra dev pytest tests/integration/test_config_security.py -v` | `24 passed, 1 warning in 2.56s` | `0` |
| 4 | Import-linter | `uv run --frozen --extra dev lint-imports` | `Analyzed 53 files, 50 dependencies. Contracts: 11 kept, 0 broken.` | `0` |
| 5 | API smoke tests | `TestClient(app)` | `/health` 200; `/api/v1/instruments` 200 (9); `/` 200 | `0` |

Single warning: the pre-existing, unrelated `StarletteDeprecationWarning` — present before any Step 1.6
work, not a regression.

**Nullable volume, complex-number rejection, OHLC validation, duplicates, out-of-order** — all independently
re-confirmed still passing within the 67/99-passed totals above (not merely assumed from the count): directly
observed `test_nullable_volume_accepted[None/nan/null_volume2]`, `test_complex_values_rejected[...]`,
`test_complex_dtype_column_rejected`, `test_non_positive_price_and_negative_volume_rejected`,
`test_duplicate_timestamps_rejected_including_timezone_equivalents`, and
`test_out_of_order_timestamps_rejected` all reporting `PASSED` in the fresh run's own output.

**Lockfile / git:** `sha256sum uv.lock` → `337225499e24943891ef5bfcd4e5a190012be0af1f96754e3bcd768066cf526b`,
unchanged from every prior Step 1.6 pass. `git status --short --branch` → `## No commits yet on main`;
`git diff --cached --stat` empty; `git remote -v` empty. No staging, commit, remote, or push occurred before
or during this audit.

---

## 6. Review Bundle and Documentation Audit

`MONTE_CARLO_QUANTLAB_STEP_1_6_STRUCTURAL_TIMESTAMP_REVIEW.zip` was opened and checked directly against the
live repository, not assumed correct from its own file listing:
- `zipfile.testzip()` → `None` (all CRCs valid); 14 files, matching the implementation report's claimed
  count.
- `src/ohlcv.py` and `tests/test_market_data.py` inside the ZIP are **byte-identical** to the corresponding
  files in the repository as of this audit (direct binary comparison, not a hash-string comparison alone).
- All four Step 1.6 documents (`STEP_1_6_IMPLEMENTATION.md`, `STEP_1_6_VALIDATION.md`,
  `PHASE_1_STEP_1_6_IMPLEMENTATION_AUDIT.md`, and both independent-audit documents) were inspected for
  historical-finding preservation: confirmed each superseded section is marked superseded in place, with the
  prior text retained, not deleted, consistent with every previous pass.
- **No false acceptance claim found**: every occurrence of "accepted" in these five documents is a negation
  (`"not marked accepted"`, `"does not mark Step 1.6 accepted"`) — confirmed by direct text search, not
  sampling.
- The unified diff (`diff/ohlcv_structural_repair.diff`) was re-inspected and found to contain exactly the
  classifier replacement and the docstring's Scope-boundary rewrite — no unrelated edits.

---

## 7. Findings Summary — TZ-1 through TZ-7

| ID | Severity | Status |
|---|---|---|
| TZ-1 | High | **Confirmed FIXED** |
| TZ-2 | Low | **Confirmed RESOLVED** |
| TZ-3 | Low | **Confirmed FIXED** |
| TZ-4 | Medium | **Superseded by TZ-6's resolution** |
| TZ-5 | High | **Confirmed FIXED** |
| TZ-6 | Medium | **Confirmed RESOLVED**, architecture-consistent |
| **TZ-7** | **High, NEW** | **Open — not fixed**: day-or-coarser-resolution `numpy.datetime64` values are classified `TS_NAIVE` instead of `TS_DATE_ONLY` and can silently acquire an invented midnight when `source_timezone` is supplied |

---

## 8. Remaining Phase 2 Obligations

- **Finding TZ-7 should be fixed** by having `_classify_timestamp_element` inspect `value.dtype` for
  `numpy.datetime64` values and return `TS_DATE_ONLY` whenever the resolution is day or coarser (`D`, `W`,
  `M`, `Y`), consistent with the existing `datetime.date` rule — not by adding yet another one-off branch for
  a newly discovered type, since this is not a new type, but an unexamined property of an already-handled
  one. A direct, table-driven unit test of `_classify_timestamp_element` itself (not only indirectly through
  `validate_ohlcv`), parametrized over every `numpy.datetime64` resolution unit, would make this class of gap
  far less likely to recur a fourth time.
- `source_timestamp` dual-storage, explicit provider-adapter timezone/date-convention declarations (PSX,
  crypto, XAUUSD), and explicit nullable-volume provenance remain exactly as previously documented Phase 2
  obligations — this audit found no change to their status.

---

## 9. Verdict and Recommendation to the Project Owner

**REQUIRES CORRECTION.** TZ-1 through TZ-6 are all genuinely, independently confirmed fixed or resolved —
the structural classifier is a real, substantial improvement over the type-specific patches it replaced, and
its core design (five explicit categories, no implicit default, fail-closed on anything unrecognized) is
sound. But this audit's adversarial testing — directed specifically at finding a third occurrence of the
exact defect class already found twice, per this task's own instructions — found that the classifier is
exhaustive over *types* but not yet over the *semantic content* a single type can carry: `numpy.datetime64`
is treated as one category when it should be split, by resolution, the same way `datetime.date` was
correctly singled out from `datetime.datetime`. The project owner should require this resolution-based
split before accepting the timezone-correctness work as closed, and should weigh the recurring pattern
(three audit cycles, three related findings) as a signal that a systematic enumeration of this classifier's
input space — not further one-at-a-time adversarial probing — is the more efficient path to actually closing
it.

This document does not modify any implementation file and does not change Step 1.6's acceptance status. No
commit, stage, push, or remote configuration occurred during this audit.

---

## 10. Finding Disposition — TZ-7 (added 2026-12-21, same day, after a resolution-aware repair pass)

This section updates status only; §7's findings table above is preserved verbatim as this audit's historical
record and is not rewritten — at the time this audit was written, TZ-7 was an open finding, not a fixed one.

| ID | Disposition | Evidence |
|---|---|---|
| TZ-7 | **FIXED** | `_classify_timestamp_element`'s `numpy.datetime64` branch now reads the value's resolution via `np.datetime_data(value.dtype)` and classifies `Y`/`M`/`W`/`D` as `TS_DATE_ONLY`, `h` through `as` as `TS_NAIVE`, and any unrecognized unit as `TS_UNSUPPORTED` (never defaulted to `TS_NAIVE`). The exact adversarial input quoted in §1 above (`numpy.datetime64("2025-01-15")` with `source_timezone="Asia/Karachi"`) was re-run after the fix and now correctly raises `"Bare date-only values..."` instead of silently inventing a midnight. 41 new test items added, including direct, table-driven tests of `_classify_timestamp_element` itself across all 9 resolution units plus `NaT` — exactly the kind of direct classifier coverage this audit's §8 recommended, to make this class of gap "far less likely to recur a fourth time." |

Full remediation detail: `docs/phase-1/STEP_1_6_IMPLEMENTATION.md` §2.3-RESOLUTION; review bundle
`MONTE_CARLO_QUANTLAB_STEP_1_6_TZ7_RESOLUTION_REVIEW.zip`.

**This disposition note is this audit's own follow-up on a remediation of its own finding — it is not a
fourth, independent audit.** Three audit cycles have now each found one related defect in this classifier
(TZ-1, TZ-5, TZ-7), each fixed promptly but each found only after the previous fix was adversarially probed
rather than by a systematic a-priori enumeration of the classifier's input space. The project owner should
weigh whether a fourth independent pass — or, more efficiently, a direct audit of `_classify_timestamp_element`
against an explicitly enumerated, exhaustive list of every Python/pandas/numpy timestamp-like representation
this project might plausibly encounter (rather than further adversarial probing one case at a time) — is
warranted before treating the timezone-correctness work as closed. **This note does not mark Step 1.6
accepted.**
