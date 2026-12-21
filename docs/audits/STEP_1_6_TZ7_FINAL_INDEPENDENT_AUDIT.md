# Step 1.6 — TZ-7 Final Independent Audit

| Field | Value |
|---|---|
| Date | 2026-12-21 |
| Auditor role | Independent senior Python/pandas/NumPy/financial market-data engineer — a fourth audit cycle, not a continuation of the engineer who implemented the TZ-7 repair |
| Subject | The resolution-aware `numpy.datetime64` classification repair for Finding TZ-7 |
| Method | Direct inspection of `src/quantlab/market_data/normalization/ohlcv.py` and `tests/unit/test_market_data.py`; independent, non-persistent adversarial probes beyond the new test suite; independent re-execution of every verification gate; byte comparison of the review ZIP against the live repository |
| **Executive verdict** | **ACCEPT WITH CONDITIONS** |

This audit does not take the implementation report as evidence. Every claim below was independently
re-derived by reading the live source, running fresh probes, and re-executing every gate. The TZ-7 fix is
**genuinely correct and well-tested** for everything it was built to address, and introduces **no regression**
anywhere this audit probed. No new defect was found. The verdict is ACCEPT WITH CONDITIONS rather than an
unconditional ACCEPT because three related findings (TZ-1, TZ-5, TZ-7) have now recurred across three audit
cycles in the same function, each caught only after adversarial probing of the prior fix — a pattern the
project owner should weigh before treating this classifier's exposure to every realistic input as fully
closed, even though this specific audit found nothing further.

---

## 1. Classifier Verification — `src/quantlab/market_data/normalization/ohlcv.py` (read in full, fresh)

| Required property | Verified | Evidence |
|---|---|---|
| Checks NumPy `NaT` before classifying resolution | ✅ | Lines 76–81: `value is pd.NaT` and `pd.isna(value)` both checked before the `isinstance(value, np.datetime64)` branch (line 96) is ever reached |
| Uses NumPy's actual dtype-resolution metadata, not string parsing | ✅ | Line 106: `unit, _count = np.datetime_data(value.dtype)` — confirmed by direct read, not merely by the implementation report's claim |
| `Y`, `M`, `W`, `D` → `TS_DATE_ONLY` | ✅ | Line 23 (`_NP_DATE_ONLY_UNITS`), line 108 |
| `h`, `m`, `s`, `ms`, `us`, `ns`, `ps`, `fs`, `as` → `TS_NAIVE` | ✅ | Line 26 (`_NP_TIME_BEARING_UNITS`), line 110 |
| Unsupported/unexpected resolutions → `TS_UNSUPPORTED` | ✅ | Lines 111–115: explicit fallback, with a comment stating it is "never defaulted to naive" |
| Never defaults an unrecognized value to `TS_NAIVE` | ✅ | Confirmed for every branch in the function: `date` → `TS_DATE_ONLY`, unrecognized `np.datetime64` unit → `TS_UNSUPPORTED`, unparseable `str` → `TS_UNSUPPORTED`, anything else → `TS_UNSUPPORTED` (line 122). No implicit `TS_NAIVE` default exists anywhere. |
| `datetime` checked before `date` | ✅ | Lines 83–87, with the inheritance rationale stated in a comment; independently re-verified `isinstance(datetime(...), date)` is `True` |
| `pandas.Timestamp` aware/naive handling preserved | ✅ | Line 87 (`Timestamp` is a `datetime` subclass, one branch covers both) |
| No regression in null/unsupported handling | ✅ | Re-verified directly: `None`, `pd.NaT`, `np.nan`, `np.datetime64("NaT")` at four resolutions, and `np.datetime64("NaT")` with no explicit unit all still return `TS_NULL`; `object()`, a raw int epoch, `bytes`, `float`, and `bool` all still return `TS_UNSUPPORTED` |

### Can NumPy produce a valid, non-`NaT` datetime64 scalar with the "generic" unit?

Independently tested: **no**, in this project's NumPy version.
```python
>>> np.datetime64(5)
ValueError: Converting an integer to a NumPy datetime requires a specified unit
```
A `datetime64` with the "generic" unit only arises from `np.datetime64("NaT")` with no explicit unit
supplied — and that value is itself `NaT`, caught by the pre-existing `pd.isna()` check before resolution is
ever inspected. The `TS_UNSUPPORTED` fallback for an unrecognized resolution unit (lines 111–115) is
therefore defensive against a value NumPy cannot currently construct for the non-`NaT` case — correct,
fail-closed design even though this exact path is not reachable today; it is the right guard against a
hypothetical future NumPy unit this project has not enumerated.

---

## 2. Adversarial Probes (independently constructed, non-persistent — no repository file was altered)

| Probe | Result |
|---|---|
| All four coarse resolutions (`Y`/`M`/`W`/`D`) | Classified `TS_DATE_ONLY`; rejected by `validate_ohlcv` both with and without `source_timezone` |
| All nine time-bearing resolutions (`h` through `as`) | Classified `TS_NAIVE`; correctly localized when `source_timezone` is supplied, correctly rejected when it is not |
| `NaT` at representative resolutions (`D`, `h`, `ns`, `Y`, and the no-unit "generic" form) | All `TS_NULL` |
| Generic-unit, non-`NaT` `datetime64` | Not constructible in this NumPy version (see §1) — confirmed, not merely assumed |
| Object-dtype column containing a raw `numpy.datetime64` scalar | Confirmed the scalar survives unchanged: `pd.Series([np.datetime64("2025-01-15","D")], dtype=object).iloc[0]` has identical `dtype`, identical Python `type`, and compares equal to the original value — the classifier genuinely receives the raw scalar, not a pandas-coerced substitute |
| Mixed `numpy.datetime64` (date-only) + `numpy.datetime64` (time-bearing) | Rejected as date-only (the date-only rule fires before the mixed-aware/naive check) |
| Mixed `numpy.datetime64` (date-only) + aware Python `datetime` | Rejected as date-only |
| Mixed aware + naive (Python `datetime`/`str`) | Rejected: `"Cannot mix timezone-aware and naive timestamps..."` |
| Bare Python `date` alone, no `source_timezone` | Rejected as date-only |
| Bare Python `date` mixed with an aware `datetime` | Rejected as date-only |
| Invalid string (`"not-a-timestamp"`) | Rejected: `"Unsupported or unparseable timestamp value..."` |
| `numpy.datetime64` subclass (`class MyDT(np.datetime64): pass`) | Classified correctly (`TS_DATE_ONLY` for a `D`-resolution instance) — `isinstance` respects the subclass, no bypass |
| `datetime.date` / `datetime.datetime` subclasses | Classified correctly (`TS_DATE_ONLY` / `TS_NAIVE` respectively) — no bypass |
| **The exact TZ-7 reproduction**, with and without `source_timezone="Asia/Karachi"` | **Both rejected**, identically: `"Bare date-only values (datetime.date, or numpy.datetime64 at Y/M/W/D resolution — neither carries a time-of-day) are rejected: ..."` — confirmed the midnight-inventing defect does not recur in either form |

No bypass, misclassification, or unexpected coercion was found in any of these probes.

---

## 3. Integration and Mathematical Correctness — independently recomputed

| Check | Independently computed expectation | Result |
|---|---|---|
| Coarse date-only `numpy.datetime64` never becomes invented UTC midnight | Rejected outright, no instant produced | ✅ |
| Hour-and-finer naive values localize only with explicit `source_timezone` | `h`-resolution value with no `source_timezone` → rejected with `"Naive timestamps require an explicit source_timezone..."` | ✅ |
| Aware timestamps convert without reinterpretation | Confirmed across multiple tests | ✅ |
| Asia/Karachi conversion (UTC+5, no DST) | `05:00` local → `00:00Z` | ✅ |
| Multiple aware offsets normalize correctly | UTC `00:00` and `+05:00` `05:00` (same instant) → correctly unified and flagged duplicate | ✅ |
| DST ambiguous/nonexistent rejection | `2025-03-09 02:30` (spring-forward gap) and `2025-11-02 01:30` (fall-back repeat), both real 2025 `America/New_York` transition dates — both rejected with a clear explanation | ✅ |
| Out-of-order detection after normalization | Rejected, not re-sorted | ✅ |
| Duplicate detection | Rejected | ✅ |
| Resolution preservation | `s`/`ms`/`us`/`ns` all preserved exactly through the aware-path re-parse | ✅ |
| Legitimate full-timestamp daily bars remain supported | A `17:00+05:00` session-close convention validates and converts correctly | ✅ |

No incorrect UTC math, and no regression in any previously-established guarantee, was found.

---

## 4. Test Quality and Warning Review

**Direct classifier tests** (`tests/unit/test_market_data.py`, read in full): every one of the 8 new test
functions asserts `_classify_timestamp_element(value) == TS_X` directly — a genuine exact-category assertion,
not an indirect check of whether `validate_ohlcv` happens to raise. Coverage confirmed complete against the
implementation's own unit sets: all 4 coarse units, all 9 time-bearing units, `NaT` at 4 representative
resolutions plus the no-explicit-unit form, 5 unsupported-type cases, the `datetime`/`date` inheritance
ordering, and `pandas.Timestamp` aware/naive.

**The new NumPy `DeprecationWarning`**, investigated directly: it is raised by NumPy itself, unconditionally,
the moment `np.datetime64("NaT")` is constructed with no explicit unit — independently confirmed with
`warnings.catch_warnings(record=True)`, which shows the warning fires at construction time regardless of
context. There is **no way to test this exact input shape** (a caller constructing a NaT without specifying a
unit, which is valid, uncontrived Python) **without triggering it** — passing an explicit unit would avoid
the warning but would then be testing a different input shape than the one this test exists to cover. The
test's own docstring/comment already states this reasoning; this audit independently confirms it is accurate,
not a convenient excuse. Accepting this one, well-understood, test-only warning is the correct trade-off.

**Fresh gate re-execution** (`uv run --frozen --extra dev`, this audit's own run, 2026-12-21):
| Gate | Command | Result | Exit |
|---|---|---|---|
| Focused market-data | `pytest tests/unit/test_market_data.py -v` | `108 passed, 1 warning in 1.81s` | `0` |
| Full backend | `pytest -v` | `140 passed, 2 warnings in 4.01s` | `0` |
| Security/config | `pytest tests/integration/test_config_security.py -v` | `24 passed, 1 warning in 1.23s` | `0` |
| Import-linter | `lint-imports` | `Analyzed 53 files, 50 dependencies. Contracts: 11 kept, 0 broken.` | `0` |
| API smoke | `TestClient(app)` | `/health` 200; `/api/v1/instruments` 200 (9); `/` 200 | `0` |

---

## 5. Documentation and Bundle Integrity

- `docs/phase-1/STEP_1_6_IMPLEMENTATION.md` §2.3-RESOLUTION and `docs/phase-1/STEP_1_6_VALIDATION.md` §2/§3d
  were read directly and accurately describe the final classifier behavior, the exact test counts (108
  market-data / 140 total, matching this audit's own fresh run), and the resolution-unit table — no
  discrepancy found between the documents and the live code.
- `docs/audits/STEP_1_6_FINAL_STRUCTURAL_ACCEPTANCE_AUDIT.md`: confirmed §7's original findings table still
  lists TZ-7 as **"Open — not fixed"**, verbatim, unmodified. A separate §10 "Finding Disposition" section,
  added after it, marks TZ-7 **"FIXED"** with evidence. The historical record is preserved, not retroactively
  erased — the disposition is additive, exactly as the task requires.
- `MONTE_CARLO_QUANTLAB_STEP_1_6_TZ7_RESOLUTION_REVIEW.zip`, opened and checked directly:
  - `zipfile.testzip()` → `None` (all CRCs valid); 10 files, matching the implementation report's claimed
    count and contents (source, tests, three docs, the diff, a change summary, and evidence files).
  - `src/ohlcv.py` and `tests/test_market_data.py` inside the ZIP are **byte-identical** to the live
    repository files (direct binary comparison performed by this audit, not assumed from a hash string).
  - No unrelated file, and no `.venv`/`node_modules`/cache/build artifact, found in the archive.
- **Lockfile hash vs. established baseline**: `sha256sum uv.lock` →
  `337225499e24943891ef5bfcd4e5a190012be0af1f96754e3bcd768066cf526b`, case-insensitively identical to
  `337225499E24943891EF5BFCD4E5A190012BE0AF1F96754E3BCD768066CF526B`. Unchanged.

---

## 6. Git and Change-Scope Verification

- `git status --short --branch` → `## No commits yet on main`.
- `git diff --cached --stat` → empty (nothing staged).
- `git remote -v` → empty (no remote configured).
- File-modification-time scan of `src/`, `tests/`, `docs/`, `pyproject.toml`, `uv.lock`, `.importlinter`
  confirms this remediation pass touched exactly: `src/quantlab/market_data/normalization/ohlcv.py`,
  `tests/unit/test_market_data.py`, `docs/phase-1/STEP_1_6_IMPLEMENTATION.md`,
  `docs/phase-1/STEP_1_6_VALIDATION.md`, and `docs/audits/STEP_1_6_FINAL_STRUCTURAL_ACCEPTANCE_AUDIT.md` —
  no other file, and specifically not `pyproject.toml`, `uv.lock`, or `.importlinter`. Step 1.7 has not been
  started (no corresponding code, docs, or branch exist).

---

## 7. Findings

**No new defect was found by this audit.** This is itself worth stating plainly, given the prior three
cycles each found one: this pass's adversarial probing — including generic-unit construction attempts,
scalar subclassing, pandas-coercion verification, and every mixed-representation combination the task listed
— turned up nothing.

## 8. Remaining Phase 2 Obligations (unchanged by this audit)

- `source_timestamp` dual-storage and its correct three-way attribution (Normalization Service / provider
  adapter / this narrow normalizer) remains exactly as documented in `ohlcv.py`'s "Scope boundary" paragraph
  and the prior audits — no code implementing it exists yet.
- Explicit provider-adapter timezone and date-convention declarations (PSX `Asia/Karachi`, crypto `UTC`,
  XAUUSD unconfirmed) remain a Phase 2 obligation.
- Explicit nullable-volume provenance remains the same, previously-documented limitation.

## 9. Verdict and Recommendation

**ACCEPT WITH CONDITIONS.** The TZ-7 fix is correct, thoroughly and honestly tested (direct classifier
assertions, not just end-to-end), introduces no regression this audit could find across an extensive,
independently-constructed adversarial battery, and its documentation accurately reflects its behavior without
overclaiming. The condition is not a specific remaining defect — none was found — but a process
recommendation given the pattern across three cycles (TZ-1, TZ-5, TZ-7, all in the same function, each found
by adversarial probing rather than a priori enumeration): before the project owner treats this classifier as
definitively closed, a one-time, explicit sign-off that its five-category model (`TS_AWARE`, `TS_NAIVE`,
`TS_DATE_ONLY`, `TS_NULL`, `TS_UNSUPPORTED`) and its handling of `datetime`, `date`, `str`, `pd.Timestamp`,
and `np.datetime64` (at every resolution) is believed to be a complete enumeration of every timestamp
representation this project's adapters will ever produce — not merely of every representation an auditor has
thought to try — would close the loop this pattern has left open. No further fix is required by this audit.

This document does not modify any implementation file and does not change Step 1.6's acceptance status. No
commit, stage, push, or remote configuration occurred during this audit.
