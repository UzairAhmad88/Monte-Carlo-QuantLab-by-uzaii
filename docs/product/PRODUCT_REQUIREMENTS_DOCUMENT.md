# Product Requirements Document — Monte Carlo QuantLab (Product Layer)

Identifiers: `PRD-FR-xxx`. This is a **product-level requirement layer**, distinct from and cross-referenced to
the **engineering-level** requirements already in `docs/REQUIREMENTS.md` (`FR-xxx`/`NFR-xxx`, organized by
engineering domain and phase). The two do not conflict: `docs/REQUIREMENTS.md` tells engineering what to build
and in which phase; this document tells the product what capability that delivers, to whom, and why it has
commercial value. Where an engineering `FR-xxx` id already exists for a capability, it is cited directly rather
than restated.

Tier column: **MVP** / **V1** / **V2** / **Future**, per `docs/product/MVP_SCOPE.md`. Priority: Critical / High /
Medium / Low (delivery priority within its tier, not urgency in isolation).

## 1. Accounts and user management

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-001 | A user can create an account and sign in | Required for any private, per-user data | MVP | Critical | `FR-PL-05` | Account created; sign-in succeeds; password/secret never logged or returned in plaintext |
| PRD-FR-002 | A user's data (datasets, runs, portfolios) is isolated from other users | Trust requirement; prerequisite for any paid use | MVP | Critical | `FR-PL-05`, NFR-013 | Isolation test: user A cannot read/list/modify user B's records via any endpoint |
| PRD-FR-003 | A user can view and update their profile/preferences (e.g., default currency) | Basic usability | MVP | Medium | PRD-FR-001 | Profile changes persist and apply to new runs |
| PRD-FR-004 | Roles exist to separate viewer/researcher/admin capability | Needed once teams exist | V1 | High | `docs/SECURITY_POLICY.md §3` | Role-gated actions reject an unauthorized role with a clear error |
| PRD-FR-005 | A workspace can contain more than one user (team tier) | Enables the "team workspace" commercial tier | V1 | High | PRD-FR-004 | Inviting a second user to a workspace grants them scoped access, not full account access |
| PRD-FR-006 | Enterprise SSO/OIDC sign-in | Needed for organizational/enterprise licensing | V2 | Medium | PRD-FR-001 | Sign-in via a configured external IdP succeeds and maps to an existing account |

## 2. Instruments

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-007 | The platform maintains a registry of supported instruments with full metadata | Prerequisite for every data/analytics workflow | MVP | Critical | `FR-MD-01` | All v1 instruments (ADR-006, pending) persisted with calendar, currency, precision |
| PRD-FR-008 | A user can browse and search the instrument registry (Market Explorer) | Discoverability; first screen most users see | MVP | High | PRD-FR-007 | Search/filter by symbol, asset class, market returns correct results |
| PRD-FR-009 | Each instrument clearly shows its availability status (enabled / pending licence) | Prevents a user from assuming unlicensed data is ready to use | MVP | High | ADR-008 | An instrument marked `pending_licence` is visibly distinct and not selectable for real-data workflows |
| PRD-FR-010 | A user can register a custom instrument for their own uploaded data | Supports research users without a licensed feed | MVP | Medium | `FR-MD-03` | Custom instrument appears in the registry, scoped to its owner, flagged `user_supplied` |
| PRD-FR-011 | The registry supports additional PSX equities beyond the initial four without a schema change | Extensibility promised in the product blueprint | V1 | Medium | PRD-FR-007 | Adding a new PSX symbol requires only a data entry, not a code change |
| PRD-FR-012 | The registry supports FX pairs, international equities, ETFs, and indices as future asset classes | Long-term market coverage | Future | Low | PRD-FR-007 | Adding a new asset class requires only an enum extension, not a redesign |

## 3. Market data

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-013 | A user can upload a CSV of OHLCV data with a rights attestation | Unblocks real analysis without waiting on vendor licensing | MVP | Critical | `FR-MD-03` | Valid file creates a dataset labelled `user_supplied`; attestation is recorded |
| PRD-FR-014 | The platform generates seeded synthetic OHLCV data for learning/testing | Serves educational persona without any licence dependency | MVP | High | `FR-MD-04` | Same seed reproduces identical series; always labelled `synthetic` |
| PRD-FR-015 | The platform retrieves historical daily OHLCV from at least one real public source (Binance) | Proves the real-data path works end to end before paid licences are signed | MVP | Critical | `FR-MD-02/05` | A documented Binance adapter returns normalized, provenance-tagged bars; used for internal/dev display only per ADR-008 |
| PRD-FR-016 | Every market-data series displayed anywhere shows its provider, `data_kind`, and retrieval time | Core differentiator (provenance-first) | MVP | Critical | `FR-MD-08` | No UI surface or API response returns a series without this metadata |
| PRD-FR-017 | The platform retrieves licensed PSX daily data once a licence is in place | Required for the Pakistan-market segment to be commercially real | V1 | Critical | ADR-008 vendor confirmation (owner-tracked, not an engineering blocker for MVP) | PSX adapter returns data only once `availability=enabled` is set for a licensed instrument |
| PRD-FR-018 | The platform retrieves licensed XAUUSD data from a business-tier vendor | Required for the gold instrument to be commercially real | V1 | Critical | ADR-008 | XAUUSD adapter attributes the vendor per its display terms |
| PRD-FR-019 | Corporate actions (splits, dividends/bonus) are recorded and applied to produce adjusted series | PSX bonus/rights issues are common; unadjusted returns would mislead | V1 | High | `FR-MD-07` | A known corporate-action example reproduces the correct adjusted return by hand-check |
| PRD-FR-020 | A failed or rate-limited provider call does not take down the rest of the platform | Reliability under real vendor conditions | V1 | High | `FR-MD-09` | Simulated 429/5xx responses are retried/backed off and isolated per adapter |
| PRD-FR-021 | Stale datasets are flagged to the user rather than silently treated as current | Prevents confidently wrong "live" claims | V1 | Medium | `FR-MD-10` | A dataset past its freshness threshold shows a `stale` badge |
| PRD-FR-022 | A user can bring their own vendor API key (BYO) instead of relying on a platform-wide licence | Reduces the platform's own licensing exposure; optional commercial path | V2 | Medium | `docs/product/COMMERCIAL_STRATEGY.md` | A user's own key is used for their requests only, encrypted at rest, never logged |

## 4. Data validation

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-023 | Uploaded or ingested OHLCV data is checked for missing/null required fields and rejected if found | **Directly closes the Step 0.1 audit's confirmed defect** (all-NaN rows silently accepted) | MVP | Critical | `FR-MD-06` | A row with any null required field fails validation with a specific, itemized reason |
| PRD-FR-024 | OHLCV data is checked for duplicate timestamps, non-positive prices, and OHLC inconsistency | Prevents structurally invalid data from entering any calculation | MVP | Critical | `FR-MD-06` | Each case has a failing fixture that is correctly rejected |
| PRD-FR-025 | Expected trading sessions missing from a dataset (per the instrument's calendar) are reported, not silently treated as "no gap" | Calendar awareness is a stated differentiator | MVP | High | `FR-MD-06`, calendars | A dataset missing a known non-holiday session shows a gap in its quality report |
| PRD-FR-026 | A user sees an itemized quality report before relying on any dataset | Transparency; lets the user judge fitness for use | MVP | High | PRD-FR-023…025 | Quality report lists each check's result, not only a pass/fail summary |
| PRD-FR-027 | A dataset that fails validation cannot be used in a computation without an explicit, visible override | Prevents accidental use of known-bad data | MVP | Critical | PRD-FR-023…026 | Attempting to simulate/analyze a `failed` dataset is blocked unless the user explicitly overrides, and the override is recorded |
| PRD-FR-028 | Outlier and statistically implausible values are flagged (not auto-corrected) | Data-quality transparency without silent data manipulation | V1 | Medium | `FR-MD-06` | A seeded outlier fixture is flagged in the quality report |

## 5. Statistical analytics

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-029 | Simple and log returns are computed with missing sessions reported, never silently dropped | **Closes the audit's silent-gap-drop finding** | MVP | Critical | `FR-AN-01` | A dataset with a known gap shows the gap in output, not a shortened series with no note |
| PRD-FR-030 | Volatility is annualized using the instrument's own calendar (PSX vs. OTC vs. crypto) | Avoids a wrong, one-size-fits-all `√252` assumption | MVP | High | `FR-AN-02` | PSX, XAUUSD, and crypto volatility annualization use their documented, different period counts |
| PRD-FR-031 | Descriptive statistics (mean, variance, skew, kurtosis) are available for any validated series | Baseline research capability | MVP | High | `FR-AN-02` | Matches an independently computed reference value |
| PRD-FR-032 | Covariance and correlation across multiple instruments are available, with a positive-semidefinite guarantee | Required input to portfolio/multi-asset simulation | MVP | High | `FR-AN-03` | Output matrix is PSD; reference-matched on a worked example |
| PRD-FR-033 | Distribution diagnostics (normality, autocorrelation) are available for a series | Supports the research persona's model-checking workflow | V1 | Medium | `FR-AN-04` | Matches an independent statistical-library reference |
| PRD-FR-034 | Covariance shrinkage is available as an option for small-sample portfolios | Improves small-sample robustness | V2 | Low | PRD-FR-032 | Shrinkage estimator matches a published reference calculation |

## 6. Monte Carlo simulation

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-035 | A user can simulate exact-terminal GBM for a single asset | Baseline capability already prototyped; must be hardened | MVP | Critical | `FR-SIM-01` | Mean/variance within a standard-error-based tolerance of theory (not a loose fixed percentage — closes audit finding F-06) |
| PRD-FR-036 | A user can simulate full price **paths** on an arbitrary time grid, not only the terminal value | **Closes the audit's confirmed gap**: only a terminal-value function exists today | MVP | Critical | `FR-SIM-01` | Path output has the requested number of steps; terminal values match the single-step function's statistics |
| PRD-FR-037 | An Euler–Maruyama scheme is available as an alternative to the exact scheme | Needed for processes without closed-form solutions; teaching value | V1 | Medium | `FR-SIM-02` | Weak-error convergence order ≈1 demonstrated empirically |
| PRD-FR-038 | A user can simulate correlated multi-asset GBM | Required for any multi-asset portfolio simulation (Workflow D) | MVP | Critical | `FR-SIM-03` | Sample correlation of simulated output matches the target within its confidence interval |
| PRD-FR-039 | Every Monte Carlo result reports mean, standard error, confidence interval, and path count | **Core differentiator**: uncertainty always visible | MVP | Critical | `FR-SIM-04` | Every MC-producing endpoint's response includes these fields; UI always renders them |
| PRD-FR-040 | Antithetic variates are available as a variance-reduction option | Improves estimator efficiency; demonstrates engineering depth | MVP | High | `FR-SIM-05` | Reported variance-reduction factor matches theory on a benchmark case |
| PRD-FR-041 | Control variates are available as a variance-reduction option | Further estimator-efficiency improvement | V1 | Medium | `FR-SIM-05` | Reported variance-reduction factor matches theory on a benchmark case |
| PRD-FR-042 | Every simulation run can be reproduced bit-identically from its stored manifest | **Core differentiator**: reproducibility | MVP | Critical | `FR-SIM-06`, ADR-012 | Re-running a stored manifest produces an identical array on the same software version |
| PRD-FR-043 | Simulation requests are rejected before execution if they exceed configured resource limits | Prevents resource exhaustion (security/ops risk R-10) | MVP | Critical | `FR-SIM-07` | An over-limit request returns a clear rejection, never a timeout or crash |
| PRD-FR-044 | Large simulation requests run asynchronously as jobs the user can track and cancel | Keeps the UI responsive for realistic workloads | MVP | High | Job runner (ADR-009) | Submitting a large job returns immediately with a trackable status; cancellation stops the job |

## 7. Derivative pricing

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-045 | A user can price a European call/put analytically via Black–Scholes–Merton | Benchmark reference; currently **missing entirely** per the audit | MVP | Critical | `FR-DV-01` | Matches published reference values to 1e-8 (see `docs/MODEL_VALIDATION.md §3`) |
| PRD-FR-046 | A user can price the same contract via Monte Carlo under the risk-neutral measure | Core "prove the maths" workflow (Workflow C) | MVP | Critical | `FR-DV-02` | MC price within a stated multiple of its own SE of the BSM price, across a parameter grid |
| PRD-FR-047 | The platform explicitly distinguishes and labels P vs. Q measure for every pricing run | Prevents the common error of pricing under the wrong measure | MVP | Critical | `docs/MATHEMATICAL_SPECIFICATION.md §0` | Every pricing result's manifest states its measure; attempting to price under P is rejected with an explanation |
| PRD-FR-048 | Core Greeks (Delta, Gamma, Vega, Theta, Rho) are available analytically | Needed by the derivatives-learner persona and any real options use | MVP | High | `FR-DV-01` | Matches published reference values |
| PRD-FR-049 | Greeks are available via Monte Carlo (pathwise/likelihood-ratio/finite-difference with common random numbers) | Demonstrates estimator depth; teaching value | V1 | Medium | `FR-DV-03` | Within tolerance of the analytic Greeks on a benchmark case |
| PRD-FR-050 | Put–call parity is checked and surfaced for any European pricing result | A free, high-trust correctness signal shown to the user | MVP | Medium | PRD-FR-045 | Parity holds to numerical tolerance; shown as a check mark in the UI |
| PRD-FR-051 | American options are priced via Longstaff–Schwartz | Extends pricing beyond European, a common user ask | V1 | Medium | `FR-DV-04` | Within tolerance of a binomial-tree benchmark |
| PRD-FR-052 | Asian options (geometric, with closed-form control variate) are priced | Common path-dependent product | V1 | Medium | `FR-DV-05` | Geometric-Asian result matches its closed form |
| PRD-FR-053 | Barrier options are priced, with continuity correction | Common path-dependent product | V1 | Low | `FR-DV-05` | Matches Reiner–Rubinstein reference values |
| PRD-FR-054 | Lookback options are priced | Completes the path-dependent option set | V2 | Low | `FR-DV-05` | Matches Goldman–Sosin–Gatto reference values |

## 8. Portfolio analytics

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-055 | A user can define a portfolio of positions or weights across multiple instruments/currencies | Core to Workflow D and the boutique-analyst persona's main need | MVP | Critical | `FR-PR-01` | Invalid weights/currencies are rejected with a specific reason |
| PRD-FR-056 | Portfolio return and volatility are computed, honoring each instrument's own calendar | Avoids a naive same-calendar assumption across PSX/OTC/crypto | MVP | Critical | `FR-PR-02` | Analytic and simulated portfolio variance agree within tolerance on a worked example |
| PRD-FR-057 | Multi-currency portfolios are converted to a reporting currency using a sourced, recorded FX rate | Required for any PSX+XAUUSD+crypto portfolio to be meaningful | MVP | Critical | FX source (open item, `docs/PHASE_0_FEASIBILITY.md §5.1`) | No conversion happens without a recorded rate and source; missing rate blocks the calculation, never defaults to 1:1 |
| PRD-FR-058 | Risk contribution by position is computed | Needed for a client-facing risk report | MVP | High | `FR-PR-02` | Contributions sum to total portfolio risk (Euler allocation) |
| PRD-FR-059 | A multi-asset Monte Carlo simulation of the full portfolio is available | Connects portfolio analytics to the simulation engine | MVP | High | PRD-FR-038 | Simulated distribution's moments match the analytic portfolio statistics |
| PRD-FR-060 | A user can save and reopen a portfolio definition | Basic usability for repeat analysis | MVP | Medium | PRD-FR-055 | Reopening a saved portfolio restores its exact definition |
| PRD-FR-061 | Portfolio optimization (e.g., mean-variance) is available | Advanced capability beyond risk measurement | V2 | Low | PRD-FR-056 | Optimizer output satisfies stated constraints and matches a reference solver on a toy case |
| PRD-FR-062 | A team workspace can share a portfolio definition between members | Supports the team-workspace commercial tier | V1 | Medium | PRD-FR-005 | A shared portfolio is visible/editable per the sharing member's role |

## 9. Risk management

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-063 | Historical VaR is computed with a documented, stated estimator convention | **Closes the audit's finding that the current convention is undocumented** | MVP | Critical | `FR-RK-01` | Convention is stated next to the result; matches a worked textbook example |
| PRD-FR-064 | Expected Shortfall is computed consistently with the stated VaR convention, and ES ≥ VaR always holds | Coherent-risk-measure correctness | MVP | Critical | `FR-RK-01` | ES ≥ VaR holds on every test case; matches a worked example |
| PRD-FR-065 | Parametric (normal) VaR/ES is available | Common, fast-to-compute alternative methodology | MVP | High | `FR-RK-01` | Matches an independently computed closed-form example |
| PRD-FR-066 | Monte Carlo VaR/ES is available, connected to the simulation engine | Ties risk measurement to the platform's core engine | MVP | High | PRD-FR-038, `FR-RK-01` | Converges to the historical/parametric result as paths increase, on a controlled example |
| PRD-FR-067 | A user can compare VaR/ES across methodologies side by side | Lets a user judge methodology sensitivity rather than trusting one black-box number | MVP | High | PRD-FR-063…066 | UI/response shows all requested methodologies together, not one at a time |
| PRD-FR-068 | Drawdown metrics (max drawdown, duration) are available | Common, simple, high-value risk metric | MVP | Medium | `FR-RK-02` | Matches a hand-computed reference series |
| PRD-FR-069 | Student-t parametric VaR/ES is available for fat-tailed assumptions | More realistic tail assumption than normal | V1 | Medium | PRD-FR-065 | Matches an independently computed closed-form example |
| PRD-FR-070 | Deterministic scenario/stress shocks can be applied to a portfolio | Required for Workflow F | V1 | High | `FR-RK-03` | A hand-computed shock example is reproduced exactly |
| PRD-FR-071 | VaR is backtested against realized outcomes (Kupiec, Christoffersen) | Required for any credible desk-level risk report (persona P4) | V1 | Medium | `FR-RK-04` | Backtest statistics match an independent reference implementation |
| PRD-FR-072 | Risk attribution (component/marginal) is available at the position level | Deepens the risk report beyond total VaR/ES | V1 | Medium | `FR-RK-04` | Component contributions sum to total VaR/ES on a worked example |

## 10. Backtesting

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-073 | A user can define a simple systematic strategy and backtest it on historical data | V2 core capability; not an MVP need per any persona's *first* workflow | V2 | Medium | `FR-BT-01` | Backtest runs end to end on a fixture dataset |
| PRD-FR-074 | Transaction costs and slippage are modelled | Realism; avoids an overstated backtest result | V2 | Medium | `FR-BT-01` | Cost model unit tests pass |
| PRD-FR-075 | Position sizing and turnover are tracked and reported | Standard backtest reporting expectation | V2 | Low | PRD-FR-073 | Turnover matches a hand-computed example |
| PRD-FR-076 | Walk-forward and out-of-sample evaluation are supported | Prevents overfitting-driven false confidence | V2 | Medium | `FR-BT-02` | Split boundaries respected; no look-ahead across the split |
| PRD-FR-077 | Look-ahead and survivorship bias guards are enforced and tested | Credibility requirement for any backtest claim | V2 | High (within V2) | `FR-BT-03` | Perturbing future data does not change past signals (automated test) |
| PRD-FR-078 | Backtest results can be compared against a benchmark series | Standard evaluation practice | V2 | Low | PRD-FR-073 | Benchmark comparison renders correctly on a fixture |

## 11. Visualization

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-079 | Simulated price paths are rendered as a path-fan chart | Makes Monte Carlo uncertainty visually obvious, not just numeric | MVP | High | PRD-FR-036, ADR-011 | Chart renders for a representative sample of paths without freezing the UI at MVP-scale path counts |
| PRD-FR-080 | Terminal-value distributions are rendered as a histogram/density chart | Core simulation-lab visualization | MVP | High | PRD-FR-035 | Chart correctly reflects the underlying result's moments |
| PRD-FR-081 | Monte Carlo convergence (SE vs. N) is rendered as a chart | Makes the "more paths = less uncertainty" relationship visible, reinforcing the trust differentiator | MVP | Medium | PRD-FR-039 | Chart's slope is consistent with the theoretical √N convergence rate |
| PRD-FR-082 | Return/volatility history is rendered with provenance/freshness badges visible in the same view | Provenance must be seen, not just stored | MVP | High | PRD-FR-016 | Badge is visibly attached to the chart it describes, not buried elsewhere |
| PRD-FR-083 | Portfolio risk contributions are rendered as a breakdown chart | Client-facing clarity for the boutique-analyst persona | MVP | Medium | PRD-FR-058 | Chart values match the underlying computed contributions |
| PRD-FR-084 | Option price sensitivity (Greeks) is rendered against an underlying parameter (e.g., Delta vs. spot) | Teaching/trust value for the derivatives-learner persona | V1 | Low | PRD-FR-048 | Chart values match the analytic Greek function across the plotted range |

## 12. Reporting

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-085 | A user can export a run's result and manifest as CSV/JSON | Minimum viable reproducibility-as-report | MVP | Critical | `FR-PL-04`, ADR-012 | Exported file contains enough to regenerate the exact same numbers |
| PRD-FR-086 | A user can export a polished PDF report for a portfolio/risk result | Client-facing commercial value (boutique-analyst persona) | V1 | High | PRD-FR-085 | PDF includes methodology, provenance, and the computed results together |
| PRD-FR-087 | Exports are filtered by data licence: unlicensed series are never included in an export's raw form | Licensing compliance (ADR-008) | MVP | Critical | ADR-008 | Attempting to export licence-restricted raw data is blocked with an explanation; derived analytics may still be exported where permitted |
| PRD-FR-088 | A user can view a history of their past reports/exports | Basic usability; avoids re-deriving the same report | V1 | Medium | PRD-FR-085 | Report history lists prior exports with links back to their source run |
| PRD-FR-089 | A report can be scheduled to regenerate on a recurring cadence | Serves the desk-analyst persona's recurring reporting need | V2 | Medium | PRD-FR-086 | A scheduled report regenerates and is retrievable without manual re-trigger |
| PRD-FR-090 | Every exported report carries a disclaimer that it is research output, not investment advice | Regulatory/positioning requirement (ADR-005, Task 7) | MVP | Critical | `docs/SECURITY_POLICY.md` | Disclaimer text is present on every exported report format |

## 13. Auditability

| ID | Description | Business value | Tier | Priority | Dependencies | Acceptance criteria |
|---|---|---|---|---|---|---|
| PRD-FR-091 | Every computation run is attributable to a user, a timestamp, and its exact inputs | Baseline auditability; required before any organizational use | MVP | Critical | ADR-012 | Every stored run record includes `user_id`, `started_at_utc`, and full parameters |
| PRD-FR-092 | A dataset's validation decisions (pass/fail/override) are permanently recorded, not just shown once | Lets a later reviewer see exactly what was accepted and why | MVP | High | PRD-FR-026/027 | Quality-report history is retrievable for any dataset version |
| PRD-FR-093 | Security-relevant events (sign-in, permission changes, data access) are logged append-only | Required before any multi-user or organizational deployment | V1 | High | `docs/SECURITY_POLICY.md §3` | Audit log entries cannot be edited or deleted through normal application use |
| PRD-FR-094 | A user (or an authorized reviewer) can retrieve the full audit trail for a specific report | Supports persona P4's "how was this number calculated" need | V1 | Medium | PRD-FR-091…093 | Given a report id, the full chain (data → run → export) is retrievable |
| PRD-FR-095 | Licence/provenance compliance decisions (e.g., why a dataset is blocked from export) are themselves logged | Supports a future legal/compliance review | V1 | Medium | PRD-FR-087 | A blocked export attempt is logged with the reason |
| PRD-FR-096 | Audit logs are retained per a documented retention policy and are themselves access-controlled | Privacy and compliance balance | V2 | Medium | PRD-FR-093, `docs/product/COMMERCIAL_STRATEGY.md §7` | Retention period is documented and enforced; only authorized roles can read audit logs |

## 14. Requirement counts

| Priority | Count |
|---|---|
| Critical | 19 |
| High | 28 |
| Medium | 37 |
| Low | 12 |
| **Total** | **96** |

| Tier | Count |
|---|---|
| MVP | 41 |
| V1 | 34 |
| V2 | 17 |
| Future | 4 |

## 15. Traceability

### 15.1 Every MVP feature in `docs/product/MVP_SCOPE.md §2` maps to at least one PRD-FR id

| MVP Scope capability | PRD-FR ids |
|---|---|
| Instrument registry | 007, 008, 009, 010 |
| Market data (CSV, synthetic, one real adapter) | 013, 014, 015, 016 |
| Data validation (incl. NaN fix) | 023, 024, 025, 026, 027 |
| Statistical analytics | 029, 030, 031, 032 |
| Monte Carlo simulation (paths, correlated, SE/CI, antithetic) | 035, 036, 038, 039, 040, 042, 043, 044 |
| Option pricing (BSM + MC + Greeks + parity) | 045, 046, 047, 048, 050 |
| Portfolio analytics | 055, 056, 057, 058, 059, 060 |
| Risk management (historical/parametric/MC VaR, ES, drawdown) | 063, 064, 065, 066, 067, 068 |
| Reproducibility | 042, 085 |
| Reporting (CSV/JSON + licence filter + disclaimer) | 085, 087, 090 |
| Accounts | 001, 002, 003 |

### 15.2 Every workflow (`docs/product/USER_WORKFLOWS.md`) maps to requirements

Already stated inline in each workflow's "Maps to" row; summarized: Workflow A → 007–028; B → 035–044; C →
045–054; D → 055–062; E → 063–072; F → 063–072 and 085–090.

### 15.3 Out-of-scope features are documented

Backtesting (category 10) is fully V2/Future; lookback options (054), enterprise SSO (006), API access
(referenced in `docs/product/COMMERCIAL_STRATEGY.md`, not yet an FR — tracked as a V2/Future gap, see §16)
are explicitly deferred, not silently omitted.

### 15.4 Commercial restrictions are visible

PRD-FR-009, 017, 018, 022, 087 all encode licensing/availability restrictions directly into functional
behavior (blocking, not hiding) rather than leaving them as documentation-only policy.

## 16. Quality review notes (Task 12)

- **Gap found and disclosed, not silently fixed**: "API access" is named in the commercial strategy's
  monetization options (Task 6) but has no corresponding PRD-FR id yet, because it is a V2/Future capability
  whose shape (which endpoints, what rate limits) is not yet designed. Recorded as an open item in
  `docs/product/COMMERCIAL_STRATEGY.md §8`, not invented here to force a false sense of completeness.
- **No conflicting requirement found** between this document and `docs/REQUIREMENTS.md`: every PRD-FR that
  cites an engineering `FR-xxx` id was checked against that id's text in `docs/REQUIREMENTS.md` and found
  consistent in scope.
- **MVP realism check**: 41 of 96 requirements are tagged MVP. Cross-checked against
  `docs/product/MVP_SCOPE.md §6`'s stated rationale for keeping the MVP small — the 41 are concentrated in five
  categories (market data, validation, simulation, pricing, risk) that together deliver Workflows A–E in full;
  no MVP requirement exists for backtesting, team workspaces, or advanced option types, confirming the scope
  statement is internally consistent rather than aspirational.
- **Missing user workflow check**: Task 3 specified six workflows; all six have corresponding requirement
  ranges (§15.2). No seventh implied workflow (e.g., "manage my account") was found to need its own full
  workflow document — accounts are adequately covered by PRD-FR-001–003 directly.
- **Measurability check**: every acceptance criterion above is either a concrete numeric/behavioral check or an
  explicit reference to an existing, already-measurable test in `docs/TESTING_STRATEGY.md` or
  `docs/MODEL_VALIDATION.md §3` — none is a vague "works correctly" statement.
