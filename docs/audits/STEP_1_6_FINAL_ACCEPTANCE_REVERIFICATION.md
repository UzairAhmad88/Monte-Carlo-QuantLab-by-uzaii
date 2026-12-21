# Step 1.6 — Final Acceptance Re-Verification

| Field | Value |
|---|---|
| Date | 2026-12-21 |
| Auditor role | Independent senior Python engineer / quantitative-data integrity auditor — a fresh review, not a continuation of the engineer who performed the remediation being checked |
| Subject | The TZ-1–TZ-4 remediation applied to `validate_ohlcv` after the first independent audit |
| Method | Direct inspection of on-disk files; independent re-execution of all gates; adversarial inputs constructed beyond the existing test suite, deliberately probing for the *same class* of defect in forms the remediation did not anticipate |
| **Executive verdict** | **REQUIRES CORRECTION** |

This review does not take the remediation's own report, or the first audit's disposition notes, on faith.
Every claim below was independently re-derived. The remediation's claimed fixes for TZ-1, TZ-2, and TZ-3 are
**confirmed genuine** — but adversarial testing beyond the existing suite surfaced **one new, reproducible,
High-severity defect of the same class as TZ-1** (a different Python type bypassing the same detector), which
the remediation did not close. For that reason this review cannot return ACCEPT or ACCEPT WITH CONDITIONS.

---

## 1. Source Audit — `src/quantlab/market_data/normalization/ohlcv.py` (inspected fresh, in full)

Confirmed present, exactly as claimed: `_element_is_aware` (lines 21–56) now has an explicit
`isinstance(value, np.datetime64)` branch (lines 46–50) returning `False`. The docstring (lines 57–139)
states the per-element check "explicitly covers every timestamp representation this function accepts —
`str`, `datetime`, `pandas.Timestamp`, and `numpy.datetime64`" and documents TZ-2's eager-validation policy
and TZ-4's scope boundary in the terms the remediation report describes.

**This claim is narrower than it reads.** "Every timestamp representation this function accepts" is true only
for the four enumerated types; the function itself places **no type restriction at its boundary** — any
object that survives `pd.to_datetime` parsing or the naive-default fallback is, in practice, "accepted" by
the function whether or not it appears in that list. §2 demonstrates a fifth representation that is accepted
in this practical sense, is not recognized by `_element_is_aware`, and is not safe.

## 2. Adversarial Execution — independently constructed, not limited to the existing test suite

### 2a. Re-confirmed: the original TZ-1 adversarial case is fixed
```python
frame = one timezone-aware datetime + one raw np.datetime64 (naive PSX wall-clock 05:00), no source_timezone
validate_ohlcv(frame)
# -> ValueError("Cannot mix timezone-aware and naive timestamps in one dataset")  — CORRECT, re-verified directly.
```

### 2b. **NEW Finding TZ-5 (High) — `datetime.date` bypasses `_element_is_aware` exactly as `numpy.datetime64` did before the fix**

`_element_is_aware` branches on `isinstance(value, (datetime, pd.Timestamp))`, `isinstance(value,
np.datetime64)`, and `isinstance(value, str)`. A bare `datetime.date` object (not a `datetime.datetime` —
`date` is the *parent* class of `datetime`, not a subtype of it, so `isinstance(date_obj, datetime)` is
`False`) matches none of these branches and falls through to `return None` ("unknown"), exactly as
`numpy.datetime64` did before this remediation.

**Independently reproduced:**
```python
from datetime import date, datetime, timezone
frame = pd.DataFrame({"timestamp": pd.Series([
    datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc),   # detected aware
    date(2025, 1, 2),                                      # bare date, UNDETECTED
], dtype=object), "open": [10.0, 10.0], "high": [12.0, 12.0], "low": [9.0, 9.0],
    "close": [11.0, 11.0], "volume": [100.0, 100.0]})

validate_ohlcv(frame)   # source_timezone not even passed
# -> NO ERROR. Result:
#    [Timestamp('2025-01-01 00:00:00+0000', tz='UTC'), Timestamp('2025-01-02 00:00:00+0000', tz='UTC')]
# The bare date(2025, 1, 2) — which carries no time-of-day and no timezone at all — was silently
# treated as midnight UTC on that date, with source_timezone never consulted and no error raised.
```

A **pure** `date`-only column (no aware value mixed in) happens to be handled safely by accident: since every
element returns `None` from `_element_is_aware`, the `awareness_flags` set is empty, `is_aware = True in
set()` evaluates `False`, and the naive branch is taken by default — correctly requiring `source_timezone`.
Independently verified:
```python
frame = pd.DataFrame({"timestamp": pd.Series([date(2025,1,1), date(2025,1,2)], dtype=object), ...})
validate_ohlcv(frame)
# -> ValueError("Naive timestamps require an explicit source_timezone...")   -- correct, by the same
#    "empty set defaults to naive" mechanism, not because date is actually recognized.
validate_ohlcv(frame, source_timezone="Asia/Karachi")
# -> ACCEPTED, midnight local correctly shifted to 2024-12-31 19:00:00 UTC.   -- correct instant.
```
It is only the **mixed** case — a `date` sharing a column with at least one value the detector *does*
recognize as aware — that silently reproduces the exact defect class TZ-1 was meant to eliminate. This is the
same mechanism as TZ-1, for a different, plausible representation: daily-bar OHLCV data (which is explicitly
this platform's PSX/XAUUSD/daily-crypto use case) is a realistic place for an adapter to represent a bar's
date as a bare `datetime.date` rather than a `datetime`.

**Severity rationale:** High, not Critical — it requires an object-dtype column mixing a `date` with at least
one detected-aware value, which is not demonstrated in any adapter code (none exists yet). But it is the
identical failure mode the whole Step 1.6 effort exists to close, is trivially reproducible, produces no
exception, and silently stores wrong data. It also directly undercuts the remediation's own docstring claim
("explicitly covers every timestamp representation this function accepts") and the first audit's test
recommendation (§3 below) that a table-driven test over representative input types would catch this class of
gap — the remediation added such tests only for the one type the first audit happened to name
(`numpy.datetime64`), not for the general pattern.

### 2c. Other adversarial cases constructed and found **correctly handled** (no defect)

| Case | Result | Assessment |
|---|---|---|
| `numpy.datetime64('NaT')` alone | `ValueError("Missing or invalid timestamps")` | Correct — already caught by the pre-existing `pd.isna()` check |
| Three *distinct* aware offsets (UTC, `+05:00`, `+05:30`) representing the same instant | `ValueError("Duplicate timestamps")` | Correct — UTC math and duplicate detection independently verified across 3 offsets, not only 2 |
| `numpy.datetime64` values at mixed internal resolutions (`us` and `ns`) in one object column, localized | Correct UTC instants, sub-second precision preserved exactly | No defect |
| DST ambiguous (`2025-11-02 01:30`) expressed as `numpy.datetime64`, not `datetime` | Rejected, same message as the `datetime`-typed case | Correct — DST handling is not type-specific |
| DST nonexistent (`2025-03-09 02:30`) expressed as `numpy.datetime64` | Rejected, same message | Correct |
| `pd.NaT` mixed with one aware value | `ValueError("Missing or invalid timestamps")`, not misclassified either way | Correct |
| Raw integer nanosecond-epoch value (`1735776000000000000`) mixed with one aware `datetime` | Accepted, correctly resolved to `2025-01-02T00:00:00Z` | **Not a defect**: an epoch integer is inherently UTC-referenced (unambiguous by construction), unlike a naive wall-clock value — there is no "source timezone" question to silently skip here, so treating it as already-UTC is mathematically correct, not a silent assumption of the kind TZ-1/TZ-5 are |

---

## 3. Test Audit — `tests/unit/test_market_data.py` (inspected fresh, in full, 475 lines)

- Confirmed: every UTC-instant assertion in the file is a literal, independently-stated `pd.Timestamp(...)`
  value (e.g., `test_raw_numpy_datetime64_localized_to_correct_utc_instant` asserts
  `pd.Timestamp("2025-01-01T00:00:00Z")` against a 05:00 Asia/Karachi input — computed by hand, not by
  calling the function and reading back its own output).
- Confirmed: `test_timestamp_resolutions_preserved_as_utc` and the new
  `test_timestamp_resolutions_preserved_through_naive_localization_path` (lines 75–121) now assert
  `result["timestamp"].dtype.unit == unit` directly — TZ-3's fix claim is genuine, not merely re-described.
- Confirmed: `test_aware_data_with_invalid_source_timezone_still_rejected_eagerly` (lines 337–343) exists and
  locks in the documented TZ-2 behavior.
- Confirmed gap: `from datetime import date` does not appear anywhere in this file's imports (line 1 imports
  only `datetime, timedelta, timezone`), and no test constructs a bare `date` object. This is exactly the
  missing high-value case this review identified in §2b — the remediation's 6 new `np.datetime64` tests are
  well-constructed for the type they target, but the test suite still has no case for the general "an
  unrecognized-type value shares a column with a detected-aware value" pattern beyond that one type.
- No other missing high-value case was identified beyond TZ-5's. Mixed-UTC-offset coverage (2 and, as of this
  review, 3 distinct offsets), nullable/invalid volume, complex-number rejection (including zero imaginary
  part), duplicate/out-of-order-after-normalization, and DST ambiguous/nonexistent are all still covered and
  were re-confirmed passing in §5 below.

---

## 4. TZ-4 Architecture Determination

The remediation's docstring states this function "is a narrow normalizer, not the complete canonical
data-model boundary" and assigns `source_timestamp` capture to "the (not yet implemented) Phase 2
provider-adapter/ingestion layer." This review checked that claim against the actual architecture documents
rather than accepting it as self-evidently correct.

**`docs/architecture/MARKET_DATA_ARCHITECTURE.md` §4** states explicitly: *"these rules live in the
Normalization/Validation services, never in the quant engine and never in an adapter. An adapter returns
what the provider actually said (preserving `source_timestamp` verbatim...); only the shared normalization
step converts to UTC..."* and its sequence diagram (§2, line 31) shows the **Normalization Service** itself
producing `"map to canonical bar schema (UTC ts, source_timestamp, quote_currency, ...)"` — i.e., the
architecture assigns `source_timestamp` **passthrough into the canonical schema** to the Normalization
Service, with the adapter's role limited to *preserving it verbatim* as input to that service, not to
independently producing the canonical record.

### Finding TZ-6 (Medium, new) — TZ-4's responsibility attribution is imprecise relative to the documented architecture

`validate_ohlcv`'s own docstring literally opens with "Validate and **normalize** a canonical OHLCV
DataFrame," and `docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md` (confirmed by this review, line 375)
already characterized this exact function as the project's one existing piece of "OHLCV validation" — and
`MARKET_DATA_ARCHITECTURE.md` (line 55) confirms no other normalization code exists anywhere in this
repository. This function is therefore not merely "upstream of" the Normalization Service — it **is the
current, partial implementation of it**. The architecture assigns `source_timestamp` passthrough to that
service, not to "Phase 2 adapters" as an independent concern; `docs/REQUIREMENTS.md` FR-MD-05 ("Normalisation
to canonical OHLCV in UTC with source timestamps kept") corroborates the same attribution.

The remediation's docstring is **not fabricating an assumption** — it correctly observes that this function
currently has no `source_timestamp` parameter and does not implement dual-timestamp storage, and the
instruction not to expand Step 1.6's scope is correctly honored (no ingestion layer was built). But by naming
"the Phase 2 provider-adapter/ingestion layer" as *the* responsible party, it understates that the
architecture places at least part of that responsibility — the passthrough into the canonical schema —
on Normalization itself, i.e., on this function's own documented future scope, not solely on adapters. This
is a documentation-precision finding, not a code defect, and does **not** require expanding Step 1.6: the
architecture does not require implementing dual-timestamp storage *now*, only accurately naming who will
eventually own it.

**Conclusion for the task's specific question:** `source_timestamp` preservation is a **clearly assigned**
architectural responsibility (split between the adapter, which preserves it verbatim, and the Normalization
Service, which carries it into the canonical schema) — it is not an undocumented assumption. It is not,
however, assigned the way the current docstring states (purely "Phase 2 provider-adapter/ingestion").

---

## 5. Fresh Execution Gates (independently re-run, 2026-12-21)

| # | Gate | Command | Result | Exit |
|---|---|---|---|---|
| 1 | Focused market-data tests | `uv run --frozen --extra dev pytest tests/unit/test_market_data.py -v` | `55 passed in 2.25s` | `0` |
| 2 | Full backend suite | `uv run --frozen --extra dev pytest -v` | `87 passed, 1 warning in 3.87s` | `0` |
| 3 | Security/config tests | `uv run --frozen --extra dev pytest tests/integration/test_config_security.py -v` | `24 passed, 1 warning in 1.99s` | `0` |
| 4 | Import-linter | `uv run --frozen --extra dev lint-imports` | `Analyzed 53 files, 50 dependencies. Contracts: 11 kept, 0 broken.` | `0` |
| 5 | API smoke tests | `TestClient(app)` | `/health` 200 `{'status': 'ok'}`; `/api/v1/instruments` 200 (9 items); `/` 200 | `0` |

Single warning: the pre-existing, unrelated `StarletteDeprecationWarning` (httpx/starlette `TestClient`) —
present before any Step 1.6 work, not a new regression.

**Lockfile / dependencies:** `sha256sum uv.lock` → `337225499e24943891ef5bfcd4e5a190012be0af1f96754e3bcd768066cf526b`,
identical to every prior Step 1.6 pass. `pyproject.toml` dependency lists inspected directly: unchanged.

**Git status:** `## No commits yet on main`; `git diff --cached --stat` empty (nothing staged); `git remote
-v` empty (no remote). No staging, commit, remote configuration, or push occurred before or during this
review.

---

## 6. Documentation and Diff Audit

- **Historical findings preserved:** confirmed in both `docs/audits/PHASE_1_STEP_1_6_IMPLEMENTATION_AUDIT.md`
  and `docs/audits/STEP_1_6_FINAL_INDEPENDENT_ACCEPTANCE_AUDIT.md` — original §0–§3 / §1–§9 content is intact
  verbatim; the remediation's updates are additive sections (`§4`, a "Finding Disposition" table, an
  addendum under "Final Status"), not rewrites of the original record.
- **Resolution claims checked against actual code:** TZ-1, TZ-2, and TZ-3's disposition entries in
  `STEP_1_6_FINAL_INDEPENDENT_ACCEPTANCE_AUDIT.md` were each independently re-verified against the live code
  and found accurate. TZ-4's disposition is accurate as far as it goes but is refined by Finding TZ-6 above.
- **No false acceptance claim found:** every document's status line reads "COMPLETE — AWAITING OWNER REVIEW"
  or equivalent; `STEP_1_6_FINAL_INDEPENDENT_ACCEPTANCE_AUDIT.md`'s addendum explicitly states it "does not
  mark Step 1.6 accepted" and recommends a fresh independent pass — which this document *is*, and which found
  a new defect, confirming that recommendation was warranted rather than pro forma.
- **Diff scope:** `diff/ohlcv_tz1_remediation.diff` (in the prior review bundle) was re-inspected directly
  and contains exactly two things — the 7-line `np.datetime64` branch in `_element_is_aware`, and docstring
  prose documenting TZ-2's eager-validation policy and TZ-4's scope boundary. No unrelated code changes. The
  test-file changes (8 new functions / 11 new test items) were reviewed directly in §3 and are all additive;
  nothing pre-existing was weakened.

---

## 7. Findings Summary (this review)

| ID | Severity | Status | Summary |
|---|---|---|---|
| TZ-1 | High | **Confirmed FIXED** (re-verified by independent re-execution of the original adversarial case) | `np.datetime64` now correctly classified naive |
| TZ-2 | Low | **Confirmed RESOLVED** (documented, locked in by test) | Eager validation is intentional and now disclosed |
| TZ-3 | Low | **Confirmed FIXED** | Resolution-unit assertion is genuine, extended to the naive-localization path too |
| TZ-4 | Medium | **Resolved with a precision gap** → see TZ-6 | Scope boundary is now explicit but attributes responsibility less precisely than the architecture docs do |
| **TZ-5** | **High, NEW** | **Open — not fixed** | `datetime.date` bypasses `_element_is_aware` exactly as `numpy.datetime64` did before the fix; silently treated as UTC when mixed with a detected-aware value in the same column |
| TZ-6 | Medium, new | Open (documentation only) | TZ-4's "Phase 2 adapter/ingestion" attribution should instead (or also) name the Normalization Service — i.e., this function's own future scope — per `MARKET_DATA_ARCHITECTURE.md` §4 and `REQUIREMENTS.md` FR-MD-05 |

---

## 8. Remaining Phase 2 Obligations

- **Finding TZ-5 should be fixed before TZ-1's own condition is considered satisfied** — ideally by a
  structural change (e.g., defaulting any value of an unrecognized type to "naive" rather than "unknown" in
  `_element_is_aware`, or validating the column's element types at the function boundary and rejecting
  anything outside an explicit allow-list) rather than another type-specific patch, since the pattern has now
  recurred once.
- Explicit adapter timezone declaration (PSX `Asia/Karachi`, Binance `UTC`, XAUUSD unconfirmed) remains a
  Phase 2 obligation; no adapter code exists yet.
- `source_timestamp` dual-storage (TZ-4/TZ-6): per `MARKET_DATA_ARCHITECTURE.md` §4, this is jointly an
  adapter responsibility (preserve verbatim) and a Normalization Service responsibility (carry into the
  canonical schema) — the latter is this function's own eventual scope, not purely an external adapter's.
  Should be scoped explicitly into whichever step builds out the Normalization Service, not silently assumed
  to be solved by adapters alone.
- Explicit nullable-volume provenance: unchanged, still an accurately-documented limitation; this review
  found no new issue here.

---

## 9. Final Recommendation to the Project Owner

**Do not accept Step 1.6 as complete yet.** The remediation genuinely fixed the specific defect the first
audit found (TZ-1's `numpy.datetime64` case) and genuinely resolved TZ-2 and TZ-3. But this review — by
deliberately constructing adversarial inputs beyond the existing test suite, as instructed, rather than
trusting that "the previous audit's defect is now fixed" implied the underlying pattern was closed — found
that the same class of defect recurs for a different, plausible timestamp representation (`datetime.date`),
not previously considered. The fix pattern so far has been type-specific (one `isinstance` branch per
discovered gap) rather than structural, which is why it recurred. The project owner should require either a
structural fix to `_element_is_aware` (safe-by-default for unrecognized types) or an explicit, enforced
allow-list of supported timestamp representations at the function's boundary, plus a test that exercises that
allow-list directly (not only indirectly through `validate_ohlcv`), before treating the timezone-correctness
work as closed. TZ-6 is a lower-priority documentation refinement that can be folded into whichever step
formally designs the Normalization Service.

This document does not change Step 1.6's acceptance status. No code was modified, and no commit, stage,
push, or remote configuration occurred during this review.

---

## 10. Finding Disposition — TZ-1 through TZ-6 (added 2026-12-21, same day, after a structural repair pass)

This section updates status only; §7's findings above are preserved verbatim as this review's historical
record and are not rewritten. The structural repair this table describes was carried out in direct response
to this review's §9 recommendation.

| ID | Severity | Disposition | Evidence |
|---|---|---|---|
| TZ-1 | High | **FIXED** (confirmed by this review, §2a, before the structural pass even began) | `np.datetime64` correctly classified naive |
| TZ-2 | Low | **RESOLVED** (confirmed by this review, unchanged by the structural pass) | Eager validation documented, locked in by test |
| TZ-3 | Low | **FIXED** (confirmed by this review, unchanged by the structural pass) | `dtype.unit` genuinely asserted |
| TZ-4 | Medium | **Superseded by TZ-6's resolution** | See TZ-6 |
| TZ-5 | **High** | **FIXED — structurally, not with another type-specific patch** | `_element_is_aware` (which defaulted an unrecognized type to "unknown," the root cause shared by TZ-1 and TZ-5) is replaced by `_classify_timestamp_element`, which returns one of five explicit categories with no implicit default; any representation it does not recognize is `TS_UNSUPPORTED` and is rejected outright. The exact TZ-5 adversarial input (aware `datetime` + bare `date`) was re-run after the fix and now correctly raises `"Bare date-only values..."`. A bare date is rejected *unconditionally* — even alone, even with `source_timezone` supplied — per the explicit "date-only semantics" requirement, not merely added to the same localization path `numpy.datetime64` uses. 12 new tests added (`docs/phase-1/STEP_1_6_VALIDATION.md` §3b), including a direct regression guard for the `datetime`-is-a-`date`-subclass inheritance pitfall this finding turned on. |
| TZ-6 | Medium | **RESOLVED with corrected attribution** | The docstring's "Scope boundary" paragraph now names three distinct responsibilities — this function, the Normalization Service (`MARKET_DATA_ARCHITECTURE.md` §2/§4, of which this function is confirmed the current partial implementation), and provider adapters — instead of collapsing `source_timestamp` preservation into "Phase 2 adapters" alone. No ingestion redesign was implemented; this is an attribution correction, not scope expansion. |

Full remediation detail: `docs/phase-1/STEP_1_6_IMPLEMENTATION.md` §2.3-STRUCTURAL; review bundle
`MONTE_CARLO_QUANTLAB_STEP_1_6_STRUCTURAL_TIMESTAMP_REVIEW.zip`.

**This disposition table is this reviewer's own follow-up note on a remediation of this reviewer's own
findings — it is not a third, independent audit.** Having now found the same defect class recur twice across
two different fix attempts (TZ-1 then TZ-5), the project owner should weigh commissioning one further,
genuinely independent pass — ideally by inspecting `_classify_timestamp_element` for completeness against an
explicit, enumerated list of every Python/pandas/numpy timestamp-like type this project might plausibly
encounter, rather than continuing to rely on adversarial testing to discover gaps one at a time — before
treating the timezone-correctness work as closed. This addendum does **not** mark Step 1.6 accepted.
