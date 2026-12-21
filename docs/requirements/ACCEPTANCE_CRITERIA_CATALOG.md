# Acceptance Criteria Catalog

Inspects every acceptance criterion in `docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md` against the five
quality bars this step requires (specific, measurable, testable, observable, unambiguous), rejects the
patterns the master brief explicitly names, and proposes measurable replacements **where evidence supports
doing so** — proposals only, the approved PRD is not edited.

## 1. Rejected-pattern scan

The master brief explicitly names four example anti-patterns: *"Works correctly," "Fast performance,"
"Professional interface," "Accurate results."* A literal string search across all 96 acceptance criteria found
**none of these four exact phrases**. However, three criteria use **functionally equivalent** vague language
that fails the same test:

| PRD-FR | Current AC | Which anti-pattern it matches | Proposed measurable replacement |
|---|---|---|---|
| PRD-FR-008 | "Search/filter by symbol, asset class, market returns correct results" | Equivalent to "works correctly" | "For a fixed fixture set of N instruments, a search for each instrument's exact symbol returns exactly that instrument; a filter by `asset_class=equity` returns exactly the equity-class subset, with zero false positives and zero false negatives, verified by an automated test over the fixture set" |
| PRD-FR-056 | "Analytic and simulated portfolio variance agree within tolerance on a worked example" | "Tolerance" unstated — equivalent to "accurate results" | "Simulated portfolio variance (100,000+ paths) is within k·SE of the analytically computed variance on a documented worked example, with k=4 per `docs/TESTING_STRATEGY.md §3.2`" |
| PRD-FR-059 | "Simulated distribution's moments match the analytic portfolio statistics" | Same as above | "Simulated mean and variance are each within k·SE (k=4) of their analytic counterparts, on a documented worked example with a fixed seed" |

No criterion was found using "fast performance" or "professional interface" language — the product-layer NFRs
(`docs/product/NON_FUNCTIONAL_REQUIREMENTS.md`) already correctly route every performance claim through the
"proposed — requires benchmarking" discipline instead (confirmed in
`NON_FUNCTIONAL_REQUIREMENTS_AUDIT.md §1`), and no PRD-FR makes a standalone UI-quality claim without a
specific, testable behavior attached.

## 2. Good acceptance criteria — confirmed examples (for calibration)

To show the catalog is not only finding faults, these criteria **pass** the five-point test as written and
are recorded as the house style to match:

- **PRD-FR-045**: "Matches published reference values to 1e-8" — specific, measurable, testable, observable,
  unambiguous.
- **PRD-FR-046**: "MC price within a stated multiple of its own SE of the BSM price, across a parameter grid"
  — correctly accounts for sampling error rather than demanding exact equality (the explicit instruction for
  Monte Carlo outputs).
- **PRD-FR-064**: "ES ≥ VaR holds on every test case; matches a worked example" — a coherent-risk-measure
  property plus a concrete worked example.
- **PRD-FR-002**: "Isolation test: user A cannot read/list/modify user B's records via any endpoint" —
  specific, observable, and names the exact test.

## 3. Criteria with a missing numerical tolerance for a quantitative output (Monte Carlo accounted for)

Every Monte Carlo acceptance criterion **does** phrase its check in terms of a tolerance or a statistical
property rather than exact equality — confirmed project-wide in
`MATHEMATICAL_AND_FINANCIAL_REQUIREMENTS.md §3`. The three criteria flagged in §1 above are not missing the
*sampling-error framing* (they are all comparisons to a simulated or analytic quantity, correctly not exact
equality) — they are missing the **specific multiplier**, which is the narrower, already-established k=4
policy. This distinction matters: these are not naive "exact equality" mistakes, they are under-specified
applications of an otherwise-correct policy.

## 4. Criteria referencing an independent reference case — coverage check

| Requirement category | Independent reference case present? |
|---|---|
| Black–Scholes pricing (045, 048, 050) | ✅ `MODEL_VALIDATION.md §3`, independently computed via SciPy, with one case matching the published Hull textbook example |
| MC pricing (046) | ✅ Benchmarked against the same BSM reference values |
| Historical VaR/ES (063, 064) | ✅ "Matches a worked textbook example" — stated, though the specific textbook example itself is not yet published in `MODEL_VALIDATION.md` (only the BSM ones are) — **Low-severity gap**: propose adding a worked VaR/ES example to `MODEL_VALIDATION.md §3` before Phase 7 (GAP-023) |
| Portfolio variance (056, 059) | ⚠ "A worked example" referenced but not yet published anywhere, and the tolerance is unstated (§1) |
| Greeks beyond Delta/Vega (048) | ✗ No reference case exists (GAP-004) |

## 5. Criteria quality summary

| Quality bar | Pass rate (of 96) | Notes |
|---|---|---|
| Specific | 93/96 | 3 flagged in §1 |
| Measurable | 93/96 | Same 3 |
| Testable | 96/96 | Even the 3 flagged criteria are testable once a tolerance is chosen — the gap is specificity, not testability in principle |
| Observable | 96/96 | Every criterion describes an externally checkable outcome |
| Unambiguous | 93/96 | Same 3, for the same reason |

## 6. Proposed replacements — consolidated (not applied to the approved PRD)

See the "Proposed measurable replacement" column in §1. All three are also recorded as GAP-010 and GAP-011 in
`REQUIREMENTS_GAP_REGISTER.md`, where they carry severity, phase, and owner-approval fields.
