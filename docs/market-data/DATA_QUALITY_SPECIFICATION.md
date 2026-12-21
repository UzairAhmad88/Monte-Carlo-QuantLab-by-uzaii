# Data Quality Specification

Defines measurable quality checks, a severity model, and accept/quarantine/reject rules, extending
`docs/REQUIREMENTS.md FR-MD-06` and `docs/market-data/CANONICAL_DATA_MODEL.md §3`. This is a **specification
only** — per this step's restrictions, it does not modify `packages/market_data/normalization/ohlcv.py` or any
other source file. It does specify exactly what a future fix of that file's confirmed NaN-acceptance defect
must satisfy (§5).

## 1. Quality dimensions and checks

| Dimension | Check | Applies to |
|---|---|---|
| Completeness | Every required field (`timestamp`, `open`, `high`, `low`, `close`) is present and non-null on every row | All asset classes |
| Completeness | No expected trading session (per the instrument's calendar) is missing without explanation | PSX, XAUUSD (24×5 convention); not applicable the same way to crypto's 24×7 calendar, where *any* missing UTC day is a gap |
| Validity | `open`, `high`, `low`, `close` are finite, positive numbers | All v1 asset classes (per `CANONICAL_DATA_MODEL.md §3.5`) |
| Validity | `volume` is finite and non-negative, or explicitly null | All; null is valid for venue-less OTC series |
| Validity | `high ≥ max(open, close, low)`; `low ≤ min(open, close, high)` | All |
| Uniqueness | No duplicate `(dataset_id, ts_utc)` pair | All |
| Timestamp consistency | Timestamps non-decreasing within a dataset version; UTC-aware; `source_timestamp` present and distinct from `ts_utc` where conversion occurred | All |
| Frequency consistency | The actual spacing between consecutive bars matches the dataset's declared `frequency` (e.g., a `1d` dataset should not contain a bar 2 days after the previous one without that gap being explained by the calendar) | All |
| OHLC integrity | Same as "Validity" OHLC rule above — listed separately because it is checked with its own dedicated test fixture, per `docs/TESTING_STRATEGY.md §5` | All |
| Volume validation | Volume, where present, is not implausibly zero for an actively-traded instrument on a non-holiday session (a flag, not an automatic rejection — see §4) | Equities, crypto (less applicable to OTC gold with null volume) |
| Outlier detection | A return implying an intra-session price move beyond a configurable multiple of the instrument's recent realized volatility is flagged | All, with asset-class-specific thresholds (crypto's baseline volatility is materially higher than PSX equities, so a single universal threshold would either over-flag crypto or under-flag PSX — this must be calibrated per asset class, not applied as one constant) |
| Missing-period detection | Per `CANONICAL_DATA_MODEL.md §4`: evaluated against the instrument's calendar, not a naive date-sequence check | All |
| Provider provenance | Every dataset resolves to a known `provider_id`, `data_kind`, `retrieved_at`, and (for non-synthetic, non-user data) a resolvable licence entry | All |
| Data freshness | A dataset's most recent bar's `session_date` is within the instrument's configured freshness threshold (e.g., "no more than 1 trading session old") | All, threshold is calendar-aware |

## 2. Severity model

| Severity | Meaning | Example |
|---|---|---|
| **CRITICAL** | Data is unsafe to use in any computation; the dataset cannot be marked `valid` | All-null required fields on a row (the audit's confirmed defect); non-finite values; a price ≤ 0 |
| **HIGH** | Data is structurally inconsistent in a way that could silently distort a result | OHLC inconsistency (`high < max(...)`); duplicate timestamps; out-of-order timestamps |
| **MEDIUM** | Data is usable but has a disclosed gap or irregularity a user must see before relying on it | A missing expected session; a frequency-consistency mismatch |
| **LOW** | Data is usable; an irregularity is noted for context, not action | A single-session outlier flag that resolves on inspection (e.g., corresponds to a known market event) |
| **INFORMATIONAL** | No action implied; recorded for audit/traceability only | A corporate action was applied; a provider revision was received (`CANONICAL_DATA_MODEL.md §3.6`) |

## 3. Accept / quarantine / reject rule

| Outcome | `data_status` | When |
|---|---|---|
| **Rejected** | `rejected` | Any CRITICAL finding on any row. The entire ingestion batch containing that row is rejected — **a CRITICAL row is never silently dropped while the rest of the batch is accepted**, because that would itself be a silent, undisclosed data loss, which this specification treats as a quality failure in its own right, not a quality fix. (The ingestion pipeline may, after rejection, offer the uploader/operator a choice to resubmit without the offending rows — that is a distinct, explicit, logged action, not an automatic silent drop.) |
| **Quarantined** | `quarantined` | Any HIGH finding, with no CRITICAL finding. The dataset is stored but `data_status = quarantined`, and per `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-027`, cannot be used in a computation without an explicit, logged user override. |
| **Accepted with warnings** | `valid` (with an attached quality report containing MEDIUM/LOW/INFORMATIONAL findings) | No CRITICAL or HIGH finding. The dataset is usable; its quality report is always visible alongside it (`PRD-FR-026`). |

This directly operationalizes the product-level requirement already set in
`docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-023…027` and `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md
PRD-NFR-022`.

## 4. Volume-validation nuance (not a universal rule)

A zero-volume bar is CRITICAL-adjacent only if the asset class and session imply trading should have occurred;
for OTC gold with no venue, volume is routinely null and this is not a finding at all (per
`CANONICAL_DATA_MODEL.md §1`). This specification deliberately avoids the trap the audit instructions warned
against: applying one validation rule uniformly across asset classes without considering their conventions.

## 5. Requirements for correcting the confirmed NaN-acceptance defect — specified, not implemented here

Per the Step 0.1 audit (`docs/audits/PHASE_0_STEP_0_1_REPOSITORY_AUDIT.md §6/§11`), the existing
`validate_ohlcv` function accepts a row whose `open/high/low/close/volume` are all `NaN`, because every
NaN comparison (`NaN <= 0`, `NaN < x`) evaluates to `False` in NumPy/pandas, so none of the function's existing
guard conditions catch it.

**A future fix (to be implemented in Phase 2, per `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-023`,
not in this step) must satisfy all of the following, verifiable by test**:

1. **Explicit non-finite check before any comparison-based check runs.** Any row where any required field
   (`open, high, low, close`) is `NaN` or `Inf` is rejected with severity CRITICAL, by an explicit
   `pandas.isna()` / `numpy.isfinite()` check — never by relying on a comparison operator's NaN behavior to
   "happen" to catch it, which is exactly the mechanism that failed before.
2. **Partial-null rows are rejected, not just all-null rows.** A row with `open` present but `high` missing
   must also be CRITICAL — the current defect was demonstrated with an all-NaN row in the audit, but the fix
   must not be narrowly scoped to that exact case.
3. **`volume` being null is explicitly distinguished from `volume` being NaN-as-a-missing-required-field.**
   Per `CANONICAL_DATA_MODEL.md §1`, a deliberately-null volume (OTC gold) is valid; a NaN that arose from a
   parsing failure on a field the schema expects to be numeric is not the same state and must not be conflated
   with it — the fix's test suite must include a case that distinguishes "intentionally null" from "failed to
   parse."
4. **A regression test fixture exists for exactly the case the audit found** (a row with every required field
   NaN) and must fail before the fix and pass after it, per `docs/TESTING_STRATEGY.md §2` ("every bug fix adds
   a regression test that fails before the fix").
5. **The fix changes `data_status`, not silent row removal.** Per §3 above, a CRITICAL row causes the batch to
   be `rejected` (or, if the pipeline later supports it, an explicit, logged partial-resubmission) — it must
   never be the case that the row is quietly filtered out and the remaining rows are reported as if nothing had
   been found.

This section is intentionally a **test-first specification**: Phase 2 implementation is expected to write the
fixture and the failing test described in point 4 before touching the validator's code.

## 6. When a dataset should never reach "accepted" regardless of findings

A dataset with **no resolvable licence** (per `docs/market-data/LICENSING_AND_COMMERCIAL_RIGHTS.md §3`) is a
**commercial-availability** gate, not a data-quality gate — it can be `data_status = valid` from a pure
data-quality standpoint while still being `availability = pending_licence` and therefore unusable for any
non-owner account. These two gates are deliberately kept separate (data quality vs. commercial permission),
per `docs/ARCHITECTURE.md §1`'s separation of market-data validation from commercial display entitlements.
