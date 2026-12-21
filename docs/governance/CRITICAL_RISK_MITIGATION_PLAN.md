# Critical Risk Mitigation Plan

Builds on `docs/governance/MASTER_RISK_REGISTER.md`. Per the band definitions in
`docs/governance/RISK_SCORING_METHODOLOGY.md §2`, **only two risks are inherently in the Critical band
(17–25)**: `RISK-MATH-10` and `RISK-SEC-05`, both scoring 20. This distinction is stated precisely rather than
loosely calling many High-band (10–16) risks "critical," which the brief's own terminology would otherwise
blur.

## 1. Top 10 highest inherent risks

Eleven risks tie at the inherent score of 15, immediately below the five risks scoring 16–20 — a tie disclosed
here rather than broken arbitrarily and hidden. The methodology document (§5) already notes cross-category
ranking below the clear top tier is judgment-dependent; the selection below applies the project's own stated
priority order (correctness > reliability > security > maintainability > ...) and favors risks that are
**already active today**, not merely future-possible, as tie-breakers.

| Rank | Risk | Inherent score | Why it ranks here |
|---|---|---|---|
| 1 | RISK-MATH-10 (VaR/ES convention) | 20 | True Critical band; the *current prototype code* already uses the wrong convention — an active defect, not a future risk |
| 2 | RISK-SEC-05 (no authentication) | 20 | True Critical band; zero authentication exists at all |
| 3 | RISK-ARCH-01 (engine coupling) | 16 | A symptom (unused, uncalled DB module) is already observed |
| 4 | RISK-ARCH-08 (resource exhaustion) | 16 | No limit exists today; any single request is currently uncapped |
| 5 | RISK-MATH-11 (backtesting bias) | 16 | Deferred to V2, but scores high because an undisciplined backtest is *expected*, not merely possible, without guards |
| 6 | RISK-ARCH-03 (dependency vulnerabilities) | 15 | Active, confirmed defect today (`plotly.js`, 2 critical advisories) |
| 7 | RISK-ARCH-04 (unreproducible environments) | 15 | Active, confirmed defect today (the pandas-3 test failure already occurred) |
| 8 | RISK-SEC-04 (secret exposure) | 15 | Active defect today (insecure default secret in unconditional use) |
| 9 | RISK-DATA-06 (currency conversion / FX) | 15 | Blocks an MVP-Critical requirement outright (`PRD-FR-057`, GAP-001) — not merely risky, currently undeliverable |
| 10 | RISK-MATH-01 (stochastic-process correctness) | 15 | Core to every downstream mathematical claim the product makes |

**Also tied at 15, equally deserving attention**: RISK-MATH-02, RISK-MATH-05, RISK-DATA-01, RISK-SEC-01,
RISK-SEC-02, RISK-SEC-06 — all carried forward with full mitigation plans in `MASTER_RISK_REGISTER.md`; none
is deprioritized by being outside this top-10 list.

## 2. Top 10 highest residual risks

Because the register's correction (§ "Correction note" in `MASTER_RISK_REGISTER.md`) found almost no genuinely
operative control in place yet, **the residual top 10 is nearly identical to the inherent top 10** — the one
meaningful change is RISK-SEC-04, whose residual score drops to 10 (dropping out of this list) precisely
*because* it has one real, verified, partial control today (`.env` hygiene). This is the correct, intended
behavior of the scoring model: it rewards the one place real progress already exists, and nowhere else.

| Rank | Risk | Residual score | Note |
|---|---|---|---|
| 1 | RISK-MATH-10 | 20 | Unchanged — no mitigation implemented |
| 2 | RISK-SEC-05 | 20 | Unchanged |
| 3 | RISK-ARCH-01 | 16 | Unchanged |
| 4 | RISK-ARCH-08 | 16 | Unchanged |
| 5 | RISK-MATH-11 | 16 | Unchanged |
| 6 | RISK-ARCH-03 | 15 | Unchanged |
| 7 | RISK-ARCH-04 | 15 | Unchanged |
| 8 | RISK-DATA-06 | 15 | Unchanged — **cannot improve until the owner resolves GAP-001** (§3 below) |
| 9 | RISK-MATH-01 | 15 | Unchanged |
| 10 | RISK-SEC-01 | 15 | Unchanged (replaces RISK-SEC-04, which improved) |

## 3. Special review: GAP-001, GAP-002, GAP-004 (mandatory, per this step's instructions)

### 3.1 GAP-001 — Multi-currency FX conversion

**Recommended MVP direction, as instructed: user-uploaded FX CSV data.** This section specifies requirements
for that path; **nothing below is implemented** — it is a proposal for owner approval, and a commercial FX
provider is explicitly **not** introduced into the MVP by this document.

| Requirement | Specification (proposed) |
|---|---|
| Base and quote currencies | Every FX-rate row states an explicit base and quote currency pair (e.g., base `PKR`, quote `USD`), using the same ISO-4217-like codes already required for every instrument (`docs/DATA_DICTIONARY.md §2`); USDT remains its own code, never conflated with USD (ADR-004, unchanged) |
| Exchange-rate convention | The rate is specified as "quote per 1 base unit" (e.g., `0.0036` USD per 1 PKR), stated explicitly on the uploaded dataset's metadata so a later reader cannot misread the direction — this directly targets RISK-DATA-06's "wrong direction" failure mode |
| Timestamp alignment | Each FX rate carries its own `ts_utc`/`session_date`, aligned to the portfolio's valuation date using the same calendar-alignment method already specified for mixed-calendar instrument returns (`MATHEMATICAL_SPECIFICATION.md §2`) — no FX rate is used for a date it was not recorded for without an explicit, logged "nearest available" rule |
| Stale observations | The same freshness-flagging mechanism already specified for market data (`PRD-FR-021`) applies to FX rates: an FX rate older than a configured threshold is flagged, not silently used |
| Missing rates | A portfolio calculation requiring an FX pair with no uploaded rate for the needed date is **blocked with an explicit error**, never defaulted to 1:1 or to the nearest available rate without the user's explicit instruction — this is already `PRD-FR-057`'s stated behavior; this section only specifies how the CSV path satisfies it |
| Data provenance | An uploaded FX-rate file is a dataset like any other (`docs/DATA_DICTIONARY.md §3`): `data_kind = user_supplied`, with the uploader's rights attestation (`PRD-FR-013`'s mechanism, reused — no new upload pathway is proposed, only a new *content type* for the existing one) |
| Validation | The same quality-check framework (`docs/market-data/DATA_QUALITY_SPECIFICATION.md`) applies: a non-positive rate, a non-finite value, or a duplicate timestamp for the same pair is rejected under the existing severity model, not a new, FX-specific one |
| Explicit user-supplied status | The FX rate is visibly labelled `user_supplied` everywhere it is used in a computation or report, exactly as any other user-uploaded series is (`PRD-FR-016`) — a user must never see a converted portfolio value without being able to see that the conversion rate came from their own upload, not a vendor |

**What this resolves and what it does not**: this path makes `PRD-FR-057` and Workflow D **implementable within
the MVP without a licensed FX vendor**, closing the feasibility half of GAP-001. It does **not** by itself
decide whether the MVP's own stated workflow example (a PSX+XAUUSD+crypto portfolio) should be restated to
use this path explicitly, or whether MVP's Workflow D should instead be narrowed — that choice remains the
owner's, exactly as `docs/requirements/REQUIREMENTS_GAP_REGISTER.md`'s GAP-001 entry already states. **GAP-001
is not resolved by this document** — it is given a concrete, approvable direction. RISK-DATA-06's residual
score stays at 15 until the owner approves this direction **and** it is implemented and tested.

### 3.2 GAP-002 — Statistical tolerance conflict

**Recommended default, as instructed: 4 standard errors (4·SE), consistent with `docs/TESTING_STRATEGY.md
§3.2`.** Engineering requirement `FR-DV-02`'s "3·SE" is the outlier and should be corrected to match this
default, not the other way around — `TESTING_STRATEGY.md §3.2` is the project's general, previously-reasoned
policy (false-failure probability ≈6.3e-5 at k=4), and `FR-DV-02`'s "3" has no stated derivation of its own.

**Every Monte Carlo test, without exception, must define:**

| Element | Requirement |
|---|---|
| The estimated quantity | Stated explicitly (e.g., "the Monte Carlo price of a European call under Q") |
| The reference value | Stated explicitly, with its own source (closed form, or another independently-validated estimate) |
| Standard error calculation | `SE = s/√N` with `s` the sample standard deviation (`ddof=1`), exactly as `MATHEMATICAL_SPECIFICATION.md §4` already specifies — no test may use a different SE formula without a stated reason |
| Number of simulation paths | Stated explicitly and fixed for the test (not "however many happen to run") |
| Acceptance threshold | `|estimate − reference| ≤ k·SE`, k=4 by default; **any different k requires a mathematical justification recorded in the test itself** (§3.2.1 below) |
| Reproducibility requirement | A fixed seed, recorded in the test, so the test is deterministic despite being a Monte Carlo estimate — per `docs/TESTING_STRATEGY.md §4` |

#### 3.2.1 When a different tolerance may be justified (and how it must be documented)

A test may use a `k` other than 4 **only** with a stated mathematical reason, recorded as a comment in the
test itself (per `TESTING_STRATEGY.md §3.5`, already existing policy), for example:
- **A family of related assertions in one test** (e.g., checking several Greeks at once) should use a
  Bonferroni-adjusted `k` so the *family-wise* false-failure rate stays below the same ≈1e-3 bound
  `TESTING_STRATEGY.md §3.3` already specifies — this *raises* `k` for each individual check, it does not
  lower it.
- **A convergence-rate test** (checking the slope of `log SE` vs. `log N`) uses the slope tolerance
  (`−0.5±0.05`) already specified in `TESTING_STRATEGY.md §3.4`, which is a different statistic from a single
  point estimate's `k·SE` check and is not governed by the same `k` at all.
- **No test may use a *looser* `k` than 4 merely because a tighter one is inconvenient** — this is the exact
  failure mode the Step 0.1 audit found in the scaffold's original GBM test (effectively ~23·SE) and the exact
  thing GAP-002 exists to prevent from recurring at the requirement-specification level.

**This gap closes once `FR-DV-02`'s AC is corrected to cite k=4 and `docs/TESTING_STRATEGY.md §3.2`
explicitly** — a documentation-only fix, recorded as GAP-002 with no engineering dependency, and recommended
for immediate owner approval.

### 3.3 GAP-004 — Greeks reference benchmarks

**Requirement, as instructed: independent benchmark coverage for Delta, Gamma, Vega, Theta, and Rho**, with
explicit conventions for units, sign, time, interest rates, and volatility. Today, `docs/MODEL_VALIDATION.md
§3` has reference values for only Delta and Vega, computed for 3 parameter sets via SciPy's `norm.cdf`. **This
gap is not resolved until the full specification and acceptance tests below are approved and populated with
actual values — not merely scheduled.**

| Greek | Formula (call; put by symmetry, per `MATHEMATICAL_SPECIFICATION.md §5`'s existing `d1`/`d2`) | Units/sign convention (proposed) |
|---|---|---|
| Delta | `Δ_call = e^{-qT}N(d1)`, `Δ_put = -e^{-qT}N(-d1)` | Dimensionless, ∂price/∂spot; call Δ ∈ [0,1], put Δ ∈ [-1,0] |
| Gamma | `Γ = e^{-qT}φ(d1) / (S σ √T)` (same for call and put) | ∂²price/∂spot², always ≥ 0, units of price per unit spot² |
| Vega | `ν = S e^{-qT} φ(d1) √T` | ∂price/∂σ, conventionally reported **per unit** of volatility (not per 1 percentage point) unless explicitly stated otherwise — this exact convention must be stated next to every reported Vega value |
| Theta | `Θ_call = -\frac{Sσe^{-qT}φ(d1)}{2√T} - rKe^{-rT}N(d2) + qSe^{-qT}N(d1)` (put: adjust the N(·) terms to N(-·) and sign per standard put Theta) | ∂price/∂t, conventionally reported **per year** (not per day) unless explicitly stated; the sign convention (time decay as `t` increases vs. time-to-maturity `T` decreasing) must be stated explicitly, since this is the single most common Greek sign error |
| Rho | `ρ_call = KTe^{-rT}N(d2)`, `ρ_put = -KTe^{-rT}N(-d2)` | ∂price/∂r, conventionally reported per unit (not per 1 percentage point) of rate — same unit-convention caveat as Vega |

**Analytical reference values required** (to be computed independently, the same way the existing Delta/Vega
values in `MODEL_VALIDATION.md §3` were — via an independent tool, not the formula being tested): Gamma,
Theta, and Rho for the same three parameter sets already in `MODEL_VALIDATION.md §3`
(`(S,K,r,q,σ,T) = (100,100,0.05,0,0.20,1.0)`, `(42,40,0.10,0,0.20,0.5)`, `(100,110,0.03,0.02,0.25,0.5)`), so
the existing Call/Put/Delta/Vega rows simply gain three more columns rather than requiring a new benchmark
set.

**Numerical verification requirement**: each new Greek must additionally be checked against a **finite-
difference approximation** of the already-validated price function (a standard, independent cross-check
distinct from the closed-form derivation itself) — e.g., `Δ ≈ (Price(S+ε) − Price(S−ε)) / 2ε` for a small
`ε`, agreeing with the closed form to a tolerance appropriate to the finite-difference step size. This gives
two independent lines of evidence for each Greek, consistent with RISK-MATH-13's mitigation (≥2 independent
sources per benchmark).

**This gap is marked `Open`, not `Mitigated`, until**: (1) the formulas above are reviewed and approved, (2)
actual numeric reference values are computed and entered into `MODEL_VALIDATION.md §3`, and (3) a passing
benchmark test exists for all five Greeks on all three parameter sets. None of the three has happened yet.

## 4. Risks that block implementation (Phase 1 cannot be considered closed without these)

RISK-ARCH-01, RISK-ARCH-02 (boundary enforcement), RISK-ARCH-03, RISK-ARCH-04 (both active, confirmed defects)
— all four are already named as Phase 1 "MUST HAVE BEFORE IMPLEMENTATION" items in
`docs/audits/PHASE_0_STEP_0_4_ARCHITECTURE_REVIEW.md`'s classification; this plan does not add a new
Phase-1-blocking risk beyond what Step 0.4 already found, but confirms it with a formal score.

## 5. Risks that block commercial launch (Phase 15)

RISK-DATA-01 (licensing), RISK-DATA-06 (FX, pending GAP-001 resolution — blocks only the multi-currency claim,
not a single-currency MVP), RISK-SEC-01/02/05/06 (authn/authz/isolation), RISK-SEC-09 (retention),
RISK-COM-01/02/05 (licensing cost/terms, regulatory perception).

## 6. Risks requiring external legal or licensing advice

RISK-DATA-01, RISK-COM-01, RISK-COM-02, RISK-COM-05, RISK-SEC-09 — unchanged from the open legal questions
already recorded in `docs/product/COMMERCIAL_STRATEGY.md §5`; this plan does not add a new legal question.

## 7. Risks requiring mathematical validation

All of RISK-MATH-01 through RISK-MATH-13, with RISK-MATH-06 (Greeks) and RISK-MATH-10 (VaR/ES) singled out
above as the two with a concrete, named open gap (GAP-004 and F-07 respectively) rather than only a general
validation-procedure requirement.

## 8. Risks that can be deferred

RISK-MATH-11, RISK-MATH-12 (backtesting, V2 by design), RISK-COM-07, RISK-COM-08 (adoption/support, cannot be
meaningfully acted on before any user exists), RISK-DATA-07 (stale FX, only matters once an FX source exists
at all), RISK-SEC-07 (API abuse, low priority before any external exposure exists).

## 9. A risk is not resolved merely because it is documented — restated as a standing rule

Every mitigation above is a **plan**, not a completed action. `docs/governance/MASTER_RISK_REGISTER.md`'s
Status column reflects this: 53 of 54 risks are `Open`; none is `Mitigated` or `Closed`. This plan does not
change that — it only makes the top-priority subset and the three mandated special-review gaps explicit and
concrete for the owner's decision.
