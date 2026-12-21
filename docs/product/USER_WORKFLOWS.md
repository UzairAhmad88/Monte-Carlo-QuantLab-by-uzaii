# User Workflows

Six core workflows, as specified in Phase 0 Step 0.2. Each maps forward to functional requirements in
`docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md` (PRD-FR-xxx ids, noted inline) and backward to the engine-level
requirements already defined in `docs/REQUIREMENTS.md` (FR-xxx ids) and mathematical conventions in
`docs/MATHEMATICAL_SPECIFICATION.md`. None of these workflows exist in working form today — the Step 0.1 audit
confirms the simulation service is a placeholder and no market-data adapter exists.

## Workflow A — Select an instrument, retrieve data, validate, analyze returns

| Field | Detail |
|---|---|
| Persona | P1 (Hamza), P2 (Ayesha) |
| User objective | Understand a chosen instrument's historical return behavior before building anything on top of it |
| Required inputs | Instrument symbol (from registry); date range; frequency (`1d` for v1); OR an uploaded CSV with a rights attestation |
| Processing steps | 1. Select instrument or upload CSV → 2. System fetches/ingests OHLCV with provenance → 3. Automated quality checks run (gaps, duplicates, NaN, OHLC consistency, calendar coverage) → 4. User reviews quality report → 5. System computes returns, volatility (calendar-aware), and distribution diagnostics → 6. Results rendered with provenance and `data_kind` badge |
| Expected output | Return/volatility chart and statistics table, each visibly tagged with provider, `data_kind`, and validation status |
| Error states | Vendor unavailable (adapter failure isolated, user told the dataset is stale/unavailable, not silently substituted); CSV fails validation (itemized report, nothing stored — closes audit finding re: NaN rows); instrument not yet licensed for display (`availability = pending_licence`, request blocked with explanation) |
| Data dependencies | Instrument registry (`DATA_DICTIONARY.md §2`); at least one working provider adapter or CSV ingestion (`FR-MD-02/03/05/06`) |
| Mathematical dependencies | Returns (`FR-AN-01`), calendar-aware annualized volatility (`FR-AN-02`), diagnostics (`FR-AN-04`) |
| Reproducibility requirement | The dataset version and quality-report result are recorded; re-opening the same analysis later shows the same numbers unless the user explicitly refreshes the data |
| Maps to | PRD-FR-013…028 |

## Workflow B — Configure and analyze a Monte Carlo simulation

| Field | Detail |
|---|---|
| Persona | P1, P3 |
| User objective | See how an asset's simulated price distribution behaves under stated assumptions, with visible uncertainty |
| Required inputs | Instrument or manual parameters (spot, drift, volatility); measure (P or Q); time horizon and step count; number of paths; seed (optional — system generates and records one if omitted); variance-reduction method (optional) |
| Processing steps | 1. User sets parameters → 2. System validates against configured limits (path×step×asset budget) → 3. Small requests run synchronously; larger ones become a job → 4. Engine simulates (exact GBM or Euler, correlated if multi-asset) → 5. System computes terminal distribution, path fan, and convergence diagnostics (SE vs. N) → 6. Result stored as an immutable run with full manifest |
| Expected output | Path-fan chart, terminal-distribution histogram, mean/SE/CI, and a convergence plot; a `run_id` the user can reopen |
| Error states | Request exceeds resource limits (rejected before execution, not after a timeout); non-PSD correlation matrix for multi-asset runs (rejected with a diagnostic, not silently repaired unless explicitly requested); job fails mid-run (status recorded as `failed`, partial results discarded, not shown as complete) |
| Data dependencies | None required (can run fully on user-specified parameters) or an instrument's estimated drift/volatility (Workflow A output) |
| Mathematical dependencies | Exact/Euler GBM (`FR-SIM-01/02`), correlated multi-asset (`FR-SIM-03`), estimator statistics (`FR-SIM-04`), variance reduction (`FR-SIM-05`) |
| Reproducibility requirement | Re-running from the stored manifest reproduces the result bit-identically (ADR-012; `FR-SIM-06`) |
| Maps to | PRD-FR-035…044 |

## Workflow C — Configure a European option, compare Monte Carlo pricing to Black–Scholes

| Field | Detail |
|---|---|
| Persona | P3 (primary), P1 |
| User objective | Price a European call/put and trust the result by seeing it agree with the closed-form benchmark |
| Required inputs | Spot, strike, risk-free rate, dividend/convenience yield, volatility, maturity; option type; number of paths; variance-reduction choice |
| Processing steps | 1. User enters contract terms → 2. System computes the Black–Scholes–Merton price and Greeks analytically → 3. System runs an MC simulation under Q with the same parameters → 4. System reports MC price, SE, CI, and the analytic price side by side, plus the difference expressed in multiples of SE → 5. Result stored as an immutable run |
| Expected output | Side-by-side MC vs. analytic price and Greeks; a pass/fail-style indicator of whether MC agrees with the benchmark within the documented tolerance (`docs/TESTING_STRATEGY.md §3`) |
| Error states | Invalid parameters (e.g., non-positive strike, negative volatility) rejected with a clear message before any computation; MC estimate disagrees with the benchmark beyond tolerance (flagged to the user as a numerical warning, never silently hidden) |
| Data dependencies | None required — this workflow can run entirely on user-entered parameters |
| Mathematical dependencies | Black–Scholes–Merton (`FR-DV-01`), MC European pricing (`FR-DV-02`), Greeks (`FR-DV-03`) |
| Reproducibility requirement | Same as Workflow B; the comparison itself (both the MC and analytic values) is part of the stored record |
| Maps to | PRD-FR-045…054 |

## Workflow D — Create a multi-asset portfolio and calculate portfolio risk

| Field | Detail |
|---|---|
| Persona | P2 (primary), P4 |
| User objective | Understand a portfolio's risk profile across currencies and asset classes in one view |
| Required inputs | A set of positions or weights across instruments (e.g., PSX equities in PKR, XAUUSD, BTCUSDT in USDT); a reporting currency; an FX source for conversion; a time horizon |
| Processing steps | 1. User defines positions → 2. System validates currencies and weights → 3. System aligns return histories across each instrument's own calendar to a common calendar (method recorded) → 4. System computes portfolio return/volatility/contributions, converting to the reporting currency with a sourced, recorded FX rate → 5. Optionally runs a multi-asset Monte Carlo simulation of the portfolio |
| Expected output | Portfolio summary (weights, currency exposure, volatility, risk contribution by position), with every conversion and calendar-alignment choice disclosed |
| Error states | Missing FX rate for a required currency pair (blocked with explanation, not silently assumed as 1:1); calendar misalignment beyond a configured threshold (flagged); invalid weights (sum ≠ 1 where required, or negative where disallowed) |
| Data dependencies | Multiple validated datasets (Workflow A); FX rate source (open item — PKR/USD source per `docs/PHASE_0_FEASIBILITY.md §5.1`) |
| Mathematical dependencies | Portfolio model (`FR-PR-01/02`), covariance/correlation (`FR-AN-03`) |
| Reproducibility requirement | Portfolio definition and all conversion/alignment choices are part of the stored run |
| Maps to | PRD-FR-055…062 |

## Workflow E — Calculate VaR and Expected Shortfall using multiple methodologies

| Field | Detail |
|---|---|
| Persona | P4 (primary), P2 |
| User objective | Produce a defensible risk number with a stated, documented methodology, and compare methodologies against each other |
| Required inputs | A portfolio or single position (from Workflow D or standalone); confidence level; horizon; methodology (historical, parametric normal/Student-t, Monte Carlo) |
| Processing steps | 1. User selects methodology/methodologies → 2. System computes VaR and ES per the documented estimator convention (`docs/MATHEMATICAL_SPECIFICATION.md §6`) → 3. For MC-based VaR, the simulation itself runs per Workflow B's engine → 4. System reports VaR, ES, and (where applicable) a backtest against realized outcomes |
| Expected output | VaR/ES by methodology, with the exact estimator convention stated next to the number, not buried in documentation |
| Error states | Sample too small for the requested confidence level (warned, e.g., historical VaR at 99% with 50 observations); methodologies disagree sharply (shown, not resolved automatically — this is information, not an error, but the UI must not hide the disagreement) |
| Data dependencies | Same as Workflow D |
| Mathematical dependencies | Historical/parametric/MC VaR, ES (`FR-RK-01`), backtesting (`FR-RK-04`) |
| Reproducibility requirement | Methodology and all parameters are part of the stored run; re-running against updated data is a *new* run, never an overwrite |
| Maps to | PRD-FR-063…072 |

## Workflow F — Create a stress-testing scenario and generate a report

| Field | Detail |
|---|---|
| Persona | P4 (primary), P2 |
| User objective | Answer "what happens to this portfolio if X" with a result that can be handed to someone else as a written record |
| Required inputs | Portfolio (from Workflow D); scenario definition (deterministic shocks to prices/rates/FX, or a historical replay window); report format (PDF/CSV/JSON) |
| Processing steps | 1. User defines or selects a scenario → 2. System applies the shock to the portfolio's valuation → 3. System computes the stressed P&L and, where relevant, stressed VaR/ES → 4. User reviews the result → 5. User exports a report that embeds the run's manifest (data, parameters, model versions, timestamps) |
| Expected output | Stressed portfolio value/P&L, comparison to the base case, and an exported report that is self-describing (anyone reading it later can see exactly how it was produced) |
| Error states | Scenario references an instrument not in the portfolio (rejected, not silently ignored); export requested for data whose licence forbids it in exported form (blocked per ADR-008, with an explanation, not a silent redaction) |
| Data dependencies | Same as Workflow D; licence metadata on each dataset (`DATA_DICTIONARY.md §3`) |
| Mathematical dependencies | Scenario/stress engine (`FR-RK-03`), risk attribution (`FR-RK-04`) |
| Reproducibility requirement | The exported report **is** the reproducibility record — it must contain everything needed to regenerate the exact same numbers |
| Maps to | PRD-FR-085…090 (reporting), PRD-FR-063…072 (risk) |

## Cross-workflow notes

- Workflows A→B→C/D are intended to compose: a user typically starts from real or uploaded data (A), then
  simulates (B), prices (C), or builds a portfolio (D) from the validated series, rather than treating each as
  an island.
- Every workflow's "expected output" includes provenance and/or methodology disclosure by design — this is the
  product's core differentiator (`docs/product/PRODUCT_VISION.md §8`), not an optional UI nicety.
- No workflow above currently has a working implementation; this document specifies the target experience, to
  be delivered incrementally per `docs/product/PRODUCT_ROADMAP.md`.
