# Step 1.6 — Final Independent Acceptance Audit

| Field | Value |
|---|---|
| Audit date | 2026-12-21 |
| Auditor role | Independent senior Python quantitative-finance architect / code auditor (not the implementer's own self-report) |
| Subject | The timezone-correctness repair applied to `validate_ohlcv` on 2026-12-21 |
| Method | Direct inspection of on-disk files, independent re-execution of all verification gates, independent recomputation of expected UTC instants, independent construction of adversarial inputs not in the existing test suite |
| **Executive verdict** | **ACCEPT WITH CONDITIONS** |

This audit was performed independently of, and did not rely on, the prior implementation/validation/audit
reports' claimed results — every claim below was re-derived from the repository as it exists on disk today,
or from commands re-run during this audit.

---

## 1. Executive Verdict

**ACCEPT WITH CONDITIONS.**

The core defect this step set out to fix — naive timestamps being silently assumed UTC — **is genuinely
fixed** for every realistic, tested input shape, and the fix is independently verified correct by
recomputing expected UTC instants by hand (§3). All 76 backend tests, 24 security tests, and the 11
import-linter contracts pass under independent re-execution (§6). The diff is scoped exactly to the intended
files (§7).

However, this audit discovered **one genuine, reproducible residual defect** that was not caught by the
existing test suite: a narrow but real path through which a value can still be **silently treated as UTC
without ever being checked against `source_timezone`**, reintroducing the exact defect class this correction
was meant to eliminate (Finding TZ-1, High). This is why the verdict is not an unconditional ACCEPT. The
condition for acceptance is that Finding TZ-1 be fixed, or explicitly accepted as a documented residual risk
by the project owner, before Phase 2 ingestion adapters begin constructing DataFrames from heterogeneous
sources. Findings TZ-2 through TZ-4 are lower-severity and do not block acceptance on their own.

---

## 2. Source-Code Findings — `src/quantlab/market_data/normalization/ohlcv.py`

### Finding TZ-1 (High) — `_element_is_aware` does not recognize raw `numpy.datetime64` scalars, allowing a hidden naive value to be silently assumed UTC when mixed with at least one detected-aware value

**Location:** `_element_is_aware`, lines 21–51; consumed at lines 120–135.

`_element_is_aware` explicitly branches on `isinstance(value, (datetime, pd.Timestamp))` and
`isinstance(value, str)`. A raw `numpy.datetime64` scalar matches neither branch and falls through to the
final `return None` (line 51) — meaning its awareness is **invisible** to the per-element detector and it is
silently excluded from both the "is this column aware" determination and the "is this a rejected mix of
naive and aware" check (line 124).

If such a value appears in the same object-dtype column as at least one value the detector *does* recognize
as aware, the column is classified `is_aware = True` (line 126), and the whole column — including the
undetected `np.datetime64` value — is passed through `pd.to_datetime(raw_values, utc=True, errors="raise")`
(line 135). Pandas' own `utc=True` semantics treat a naive value in that call as **already UTC**. The result:
the hidden naive value is silently assumed UTC, `source_timezone` is never applied to it, and no error is
raised — precisely the defect this step was created to eliminate, now relocated to a corner the test suite
does not reach.

**Independently reproduced during this audit** (not taken on faith):

```python
frame = pd.DataFrame({
    "timestamp": pd.Series([
        datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc),   # detected aware
        np.datetime64("2025-01-02T05:00:00"),                  # naive PSX wall-clock, UNDETECTED
    ], dtype=object),
    "open": [10.0, 10.0], "high": [12.0, 12.0], "low": [9.0, 9.0],
    "close": [11.0, 11.0], "volume": [100.0, 100.0],
})
validate_ohlcv(frame)   # source_timezone not even passed
# -> NO ERROR. Row 1 timestamp becomes 2025-01-02 05:00:00+00:00 — i.e. the naive
#    05:00 PSX wall-clock value was silently stored as if it were 05:00 UTC.
```

**Likelihood in practice:** Requires an object-dtype column that mixes a raw `np.datetime64` scalar with at
least one recognizably-aware value. A column built directly from a native pandas dtype (`datetime64[ns]` or
`datetime64[ns, tz]`) does **not** trigger this — iterating such a column yields boxed `pd.Timestamp` objects,
which `_element_is_aware` handles correctly. The gap only bites on hand-assembled or heterogeneous
object-dtype input (e.g., concatenating frames from different adapters without normalizing scalar types
first) — plausible in a future multi-source ingestion pipeline, not demonstrated in any current adapter code
(none exists yet).

**Recommendation (not implemented by this audit, per instructions):** add an explicit `np.datetime64` branch
to `_element_is_aware` — a bare `numpy.datetime64` is always naive (it carries no timezone concept at all) —
returning `False` rather than falling through to `None`.

### Finding TZ-2 (Low) — `source_timezone` is validated eagerly, even when the data turns out to be timezone-aware and the parameter is never actually used

**Location:** Lines 114–118 (eager validation) vs. the docstring at lines 67–74 (places the "invalid
identifier rejected immediately" behavior under the **naive**-input bullet specifically).

**Independently reproduced:**
```python
frame = pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z"], ...})  # fully aware
validate_ohlcv(frame, source_timezone="Not/AZone")
# -> ValueError: Invalid source_timezone identifier: 'Not/AZone'
# ...even though source_timezone is documented as ignored entirely for aware input (lines 62-66).
```

This is arguably the *safer* failure direction (fail fast on bad caller input rather than silently ignore
it), and it does not corrupt data — but the docstring's structure does not disclose that validation happens
unconditionally regardless of whether the data is aware or naive. A caller that always passes a
`source_timezone` (e.g., a PSX adapter hard-coding `"Asia/Karachi"`) would have otherwise-valid, already-aware
upstream data rejected on a typo in a parameter that would never have been applied. Not a data-integrity
defect; a documentation-precision gap.

### Finding TZ-3 (informational, no defect) — resolution-unit preservation empirically confirmed correct

Independently verified (not merely asserted) that the aware-branch re-parse at line 135 preserves the input
`datetime64` resolution unit exactly:

| Input unit | Output dtype |
|---|---|
| `s` | `datetime64[s, UTC]` |
| `ms` | `datetime64[ms, UTC]` |
| `us` | `datetime64[us, UTC]` |
| `ns` | `datetime64[ns, UTC]` |

No defect here. (The corresponding test's assertion gap is Finding TZ-4 below.)

---

## 3. Timezone Correctness Analysis — independently recomputed

| Scenario | Input | Independently computed expected UTC | Test assertion | Match |
|---|---|---|---|---|
| PSX localization | naive `2025-01-01 05:00:00`, `source_timezone="Asia/Karachi"` (UTC+5, no DST, confirmed via `zoneinfo`) | `05:00 − 5h = 2025-01-01T00:00:00Z` | `pd.Timestamp("2025-01-01T00:00:00Z")` | ✅ |
| Explicit UTC | naive `2025-01-01 12:30:00`, `source_timezone="UTC"` | `2025-01-01T12:30:00Z` (no shift) | `pd.Timestamp("2025-01-01T12:30:00Z")` | ✅ |
| Aware offset conversion (row 1) | `2025-01-01 05:00:00+05:00` | `05:00 − 5h = 2025-01-01T00:00:00Z` | `pd.Timestamp("2025-01-01T00:00:00Z")` | ✅ |
| Aware offset conversion (row 2) | `2025-01-02 00:00:00+00:00` | `2025-01-02T00:00:00Z` | `pd.Timestamp("2025-01-02T00:00:00Z")` | ✅ |
| Duplicate across offsets | `"2025-01-01T00:00:00Z"` vs. `2025-01-01 05:00:00+05:00` | Same instant (`00:00Z`) → duplicate | `ValueError("Duplicate timestamps")` | ✅ |
| DST nonexistent | naive `2025-03-09 02:30:00`, `America/New_York` | US spring-forward 2025: clocks jump `02:00→03:00` on Sun 2025-03-09 (second Sunday of March) — `02:30` local does not exist that day | `ValueError` matching `"ambiguous or nonexistent"` | ✅ |
| DST ambiguous | naive `2025-11-02 01:30:00`, `America/New_York` | US fall-back 2025: clocks repeat `01:00–02:00` on Sun 2025-11-02 (first Sunday of November) — `01:30` local occurs twice | `ValueError` matching `"ambiguous or nonexistent"` | ✅ |

All timezone-math assertions in the test suite were independently recomputed from first principles (IANA
UTC offsets and the actual 2025 US DST transition dates, not taken from the implementation's own output) and
confirmed correct. No incorrect UTC-math test was found.

---

## 4. Test Coverage Assessment — `tests/unit/test_market_data.py`

Tests genuinely assert independently-known expected values (literal `pd.Timestamp(...)` comparisons, not
round-trips through the function under test), which is the correct design — confirmed by direct inspection,
not assumed.

| Required coverage item | Covered? | Test |
|---|---|---|
| Naive, no declaration | ✅ | `test_naive_timestamp_without_source_timezone_rejected` |
| Explicit UTC localization | ✅ | `test_naive_timestamp_with_explicit_utc_source_timezone_accepted` |
| Asia/Karachi localization | ✅ | `test_naive_psx_timestamp_localized_to_correct_utc_instant` |
| Aware, multiple UTC offsets | ✅ | `test_timestamp_python_datetimes_and_offsets_normalized_to_utc` (offsets +05:00 and +00:00) |
| Mixed naive/aware | ✅ (for the representations tested) | `test_mixed_naive_and_aware_timestamps_in_one_dataset_rejected` — **but see Finding TZ-1: this coverage does not extend to `np.datetime64` scalars, which bypass the mix-detector entirely** |
| Invalid timezone name | ✅ | `test_invalid_source_timezone_identifier_rejected` — **only exercised against naive data; Finding TZ-2's aware+invalid-zone path is untested** |
| DST ambiguous / nonexistent | ✅ | `test_ambiguous_local_time_at_dst_fall_back_rejected`, `test_nonexistent_local_time_at_dst_spring_forward_rejected` |
| Duplicate instants, different offsets | ✅ | `test_duplicate_timestamps_rejected_including_timezone_equivalents` |
| Out-of-order after localization | ✅ | `test_naive_out_of_order_timestamps_rejected_after_localization` |
| Nullable / invalid volume | ✅ | `test_nullable_volume_accepted[None/nan/pd.NA]`, `test_infinite_volume_rejected`, `test_non_positive_price_and_negative_volume_rejected` |
| Complex values, including zero imaginary part | ✅ | `test_complex_values_rejected[high-(12+0j)]` — explicitly includes a zero-imaginary-component case, confirmed by direct inspection of line 285 |

**Missing high-value tests identified by this audit** (none implemented, per instructions not to fix):
1. A test with an object-dtype column mixing a raw `np.datetime64` scalar and an aware value, asserting
   rejection — would have caught Finding TZ-1 directly.
2. A test for `source_timezone` invalid **and** the data fully aware — would have caught/documented Finding
   TZ-2.
3. `test_timestamp_resolutions_preserved_as_utc` asserts only `DatetimeTZDtype` + `tz == "UTC"`
   (`_assert_utc_datetime_dtype`, lines 21–23) — it never asserts `series.dtype.unit`, so despite its name it
   does not actually verify resolution preservation. The behavior itself is correct (§2, TZ-3), but the test
   would not catch a future regression that silently changed the output resolution.
4. No direct unit test of `_element_is_aware` itself — it is only exercised indirectly through
   `validate_ohlcv`. A direct table-driven test over representative inputs (`str`, `datetime`, `pd.Timestamp`,
   `np.datetime64`, `None`, `pd.NaT`, `np.nan`) would have surfaced Finding TZ-1 immediately.

---

## 5. Specification Consistency

Compared against `CANONICAL_DATA_MODEL.md` §3.1/§3.6, `DATA_QUALITY_SPECIFICATION.md`, and the three Step 1.6
documents.

### Finding TZ-4 (Medium, pre-existing — not a regression introduced by this correction)

`CANONICAL_DATA_MODEL.md` §3.1 states: *"Every `ts_utc` is stored UTC-aware. `source_timestamp` preserves
what the provider returned, timezone and all, so a normalization bug is independently detectable by
re-deriving one from the other."* `DATA_QUALITY_SPECIFICATION.md`'s Timestamp-consistency criterion
similarly requires: *"`source_timestamp` present and distinct from `ts_utc` where conversion occurred."*

`validate_ohlcv`'s `REQUIRED` column set (`ohlcv.py` line 9) is `["timestamp", "open", "high", "low",
"close", "volume"]` — there is no `source_timestamp` column anywhere in this function's contract, input, or
output. The dual-timestamp auditability requirement from the canonical spec is **entirely unimplemented** at
this layer.

This is not a regression from this timezone correction — it predates it and was never implemented in any
prior Step 1.6 pass either. But the docstring's framing ("Timestamp & timezone contract...— **enforced
here**", lines 57–58) risks being read as full §3.1 compliance, when in fact only the UTC-conversion/DST-safety
portion of §3.1 is enforced by this function; the dual-storage/auditability portion is not, and none of
`STEP_1_6_IMPLEMENTATION.md`, `STEP_1_6_VALIDATION.md`, or `PHASE_1_STEP_1_6_IMPLEMENTATION_AUDIT.md`
explicitly flags this as an out-of-scope gap rather than a non-issue. This is most plausibly a Phase 2
adapter/ingestion-layer responsibility (an adapter would capture `source_timestamp` before calling this
per-batch validator), but that allocation of responsibility is not stated anywhere in the current
documentation set and should be made explicit.

No other contradiction was found between the implementation, the tests, and the specifications on the
distinctions the audit was asked to examine (localization vs. conversion vs. declaration vs. storage vs.
adapter responsibility) — the docstring's own distinctions (lines 59–77) are internally consistent and match
the code's actual behavior, aside from Findings TZ-1/TZ-2 above.

---

## 6. Actual Test Execution Evidence (independently re-run during this audit, 2026-12-21)

| # | Gate | Command | Result | Exit |
|---|---|---|---|---|
| 1 | Focused market-data tests | `uv run --frozen --extra dev pytest tests/unit/test_market_data.py -v` | `44 passed in 1.94s` | `0` |
| 2 | Full backend suite | `uv run --frozen --extra dev pytest -v` | `76 passed, 1 warning in 3.66s` | `0` |
| 3 | Security/config tests | `uv run --frozen --extra dev pytest tests/integration/test_config_security.py -v` | `24 passed, 1 warning in 2.28s` | `0` |
| 4 | Import-linter | `uv run --frozen --extra dev lint-imports` | `Analyzed 53 files, 50 dependencies. Contracts: 11 kept, 0 broken.` | `0` |
| 5 | API smoke tests | `TestClient(app)` | `/health` 200 `{'status': 'ok'}`; `/api/v1/instruments` 200 (9 items); `/` 200 | `0` |

The single warning is the pre-existing, unrelated `StarletteDeprecationWarning` (httpx/starlette
`TestClient`) — present before this correction, explained, not a new regression.

## 7. Dependency and Lockfile Verification

- `uv.lock` SHA-256: `337225499e24943891ef5bfcd4e5a190012be0af1f96754e3bcd768066cf526b` — matches every
  prior Step 1.6 pass's recorded hash exactly; **unchanged**.
- `pyproject.toml` `[project.dependencies]` and `[project.optional-dependencies].dev` inspected directly:
  identical to the previously recorded set (`fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`,
  `numpy<3`, `scipy<2`, `pandas<4`, `sqlalchemy`, `psycopg[binary]`, `alembic`, `python-dotenv`;
  dev: `pytest`, `pytest-cov`, `httpx`, `ruff`, `mypy`, `import-linter`). No new, removed, or re-pinned
  dependency.
- File-modification-time scan of `src/`, `tests/`, `docs/`, `pyproject.toml`, `uv.lock`, `.importlinter`
  confirms the only files changed by this correction are: `src/quantlab/market_data/normalization/ohlcv.py`,
  `tests/unit/test_market_data.py`, `docs/phase-1/STEP_1_6_IMPLEMENTATION.md`,
  `docs/phase-1/STEP_1_6_VALIDATION.md`, `docs/audits/PHASE_1_STEP_1_6_IMPLEMENTATION_AUDIT.md` (plus
  harmless `__pycache__/*.pyc` bytecode, not source). No unrelated edits found.
- The stored unified diff (`ohlcv_timezone_fix.diff`, carried in the review bundle) was independently
  re-diffed against the current on-disk `ohlcv.py` and found byte-identical — the implementation has not
  drifted since the diff was produced.

## 8. Git-State Verification

```
## No commits yet on main
```
- No commits exist on `main`.
- `git diff --cached --stat` — empty (nothing staged).
- `git remote -v` — empty (no remote configured).
- `git log` — fails with "your current branch 'main' does not have any commits yet" (expected, confirms no
  commit history at all).

No staging, commit, remote configuration, or push occurred, before or during this audit.

---

## 9. Findings Summary

| ID | Severity | Summary | File:Function |
|---|---|---|---|
| TZ-1 | **High** | `_element_is_aware` has no branch for raw `numpy.datetime64` scalars; such a value hidden in a column alongside a detected-aware value is silently treated as UTC, with `source_timezone` never applied and no error raised | `src/quantlab/market_data/normalization/ohlcv.py:21-51` (`_element_is_aware`), consumed at `:120-135` |
| TZ-4 | Medium (pre-existing) | `CANONICAL_DATA_MODEL.md` §3.1 / `DATA_QUALITY_SPECIFICATION.md` require a `source_timestamp` kept distinct from `ts_utc`; `validate_ohlcv` implements no such dual-timestamp storage, and no Step 1.6 document discloses this as an explicit out-of-scope item | `src/quantlab/market_data/normalization/ohlcv.py:9` (`REQUIRED`); `docs/market-data/CANONICAL_DATA_MODEL.md` §3.1; `docs/market-data/DATA_QUALITY_SPECIFICATION.md` (Timestamp consistency row) |
| TZ-2 | Low | `source_timezone` is validated unconditionally even when the data is aware and the parameter would never be used, undisclosed by the docstring's per-branch structure | `ohlcv.py:114-118` vs. docstring `:67-74` |
| TZ-3 | Low (test gap, no implementation defect) | `test_timestamp_resolutions_preserved_as_utc` does not assert the preserved resolution unit, despite its name; behavior itself independently confirmed correct | `tests/unit/test_market_data.py:21-23` (`_assert_utc_datetime_dtype`), `:75-90` |

> ### Finding Disposition (added 2026-12-21, same day, after a remediation pass — this section updates
> > status only; the findings above are preserved verbatim as the historical audit record and are not
> > rewritten)
>
> | ID | Disposition | Evidence |
> |---|---|---|
> | TZ-1 | **FIXED** | `_element_is_aware` now has an explicit `isinstance(value, np.datetime64)` branch returning `False` (naive). The exact adversarial input quoted in §2 above was re-run after the fix and now correctly raises `ValueError("Cannot mix timezone-aware and naive timestamps in one dataset")` instead of silently succeeding. 6 new adversarial tests added (see `docs/phase-1/STEP_1_6_VALIDATION.md` §3a). This disposition is an independent-audit follow-up note, not a re-audit by a disinterested third party — the project owner may wish to commission a fresh independent pass to confirm. |
> | TZ-2 | **DOCUMENTED, behavior unchanged (by design decision)** | Considered making `source_timezone` validation conditional on the naive branch; kept it eager because eager/fail-fast is strictly safer and changing it would alter an already-accepted contract for no safety gain. The docstring now states this explicitly; `test_aware_data_with_invalid_source_timezone_still_rejected_eagerly` locks the behavior in. |
> | TZ-3 | **FIXED (test strengthened)** | `test_timestamp_resolutions_preserved_as_utc` now asserts `dtype.unit == unit`; a new parametrized test extends the same assertion to the naive-localization path. No implementation change was needed — the behavior was already correct. |
> | TZ-4 | **DOCUMENTED (scope boundary made explicit, no architecture change)** | `validate_ohlcv`'s docstring now states explicitly that it is a narrow normalizer — it receives only a single, already-merged `timestamp` column and has no parameter through which a `source_timestamp` could be supplied or preserved — and names the (not yet implemented) Phase 2 provider-adapter/ingestion layer as responsible for capturing and linking `source_timestamp` to `ts_utc`. No dual-timestamp storage was implemented in this pass; per the remediation task's own instructions, this finding is resolved by making the existing scope boundary explicit, not by building the missing ingestion layer. |
>
> Full remediation detail: `docs/phase-1/STEP_1_6_IMPLEMENTATION.md` §2.3-FINAL; review bundle
> `MONTE_CARLO_QUANTLAB_STEP_1_6_FINAL_CORRECTED_REVIEW.zip`.

---

## 10. Remaining Phase 2 Obligations

- **Finding TZ-1** should be fixed (add an explicit `np.datetime64 → naive` branch to `_element_is_aware`)
  before any Phase 2 adapter constructs DataFrames by concatenating or hand-assembling timestamp columns from
  multiple source representations.
- **Explicit adapter timezone declaration**: per the docstring's own reference table, PSX adapters must pass
  `source_timezone="Asia/Karachi"`, Binance/crypto adapters `source_timezone="UTC"`, and XAUUSD's convention
  remains unconfirmed (`PROVIDER_RESEARCH.md §C`) — no adapter code exists yet to carry this obligation
  forward; it is a Phase 2 responsibility, not discharged by this validator alone.
- **`source_timestamp` dual-storage** (Finding TZ-4): the canonical model's requirement to retain the
  provider's original timestamp alongside `ts_utc`, for independent normalization-bug detection, remains
  entirely unimplemented and should be explicitly scoped into Phase 2 ingestion design, not silently dropped.
- **Explicit nullable-volume provenance**: unchanged, still-documented limitation — this DataFrame-only
  interface cannot distinguish an adapter-declared null volume from an upstream `NaN` once pandas has coerced
  the column; Phase 2 adapters should pass an explicit schema/flag where that distinction must be audited.
  This audit found no new issue here beyond what is already documented in `STEP_1_6_IMPLEMENTATION.md`.

---

## Final Status

This document records an **independent audit opinion**: **ACCEPT WITH CONDITIONS** (condition: resolve or
explicitly risk-accept Finding TZ-1 before Phase 2 ingestion work depends on this function's mixed-input
handling). **Step 1.6 is not marked accepted by this audit.** The final acceptance decision belongs to the
project owner.

> **Addendum (2026-12-21, same day):** the condition above has been acted on — see the Finding Disposition
> table in §9 and `docs/phase-1/STEP_1_6_IMPLEMENTATION.md` §2.3-FINAL for the remediation that followed this
> audit. This addendum reports what was done; it is not itself a re-audit, and **does not mark Step 1.6
> accepted.** The project owner may wish to commission a fresh independent verification pass over the
> remediation before making that decision.

> **Second addendum (2026-12-21, same day):** that recommended fresh independent pass was in fact carried
> out — `docs/audits/STEP_1_6_FINAL_ACCEPTANCE_REVERIFICATION.md` — and confirmed TZ-1/TZ-2/TZ-3 genuinely
> fixed, but found the TZ-1 fix was type-specific rather than structural and that the same mechanism let a
> bare `datetime.date` through (Finding TZ-5, High), plus a documentation-attribution gap in TZ-4's
> resolution (Finding TZ-6, Medium). Both are now resolved — see that document's own §10 Finding Disposition
> table (covering TZ-1 through TZ-6) and `docs/phase-1/STEP_1_6_IMPLEMENTATION.md` §2.3-STRUCTURAL. This
> audit's own §9 findings above remain the unmodified historical record of what this specific audit found;
> they did not yet include TZ-5/TZ-6, which surfaced only on the later, independent re-verification pass.
> **Step 1.6 is still not marked accepted.**
