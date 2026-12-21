# MVP Scope — Monte Carlo QuantLab

Defines MVP / V1 / V2 / Future tiers, and reconciles them with the release slices already defined in
`docs/PRD.md §6` (R0 internal, R1 private beta, R2 commercial launch). **MVP here means the feature subset
required for R1 (private beta) to be commercially meaningful**; it is a refinement, not a competing framework.

## 1. MVP design principle

The MVP must be a **small number of fully working end-to-end workflows**, not a large number of partial ones.
Per the Step 0.1 audit, the current scaffold has the opposite shape today (many stub directories, two working
endpoints) — this is exactly the failure mode the MVP must avoid repeating. The MVP is defined as: **the
smallest set of features that makes Workflows A, B, C, D and E (not F) fully real, end to end, on at least the
v1 instrument universe (ADR-006, pending approval) plus user-uploaded CSV.**

## 2. MVP (feeds R1 — private beta)

| Capability | Included | Rationale |
|---|---|---|
| Instrument registry | PSO, HBL, OGDC, MEBL, XAUUSD, BTCUSDT, ETHUSDT (per ADR-006) | Matches the owner's stated universe; no more, no less — avoids scope creep (Phase 0 risk R-17) |
| Market data | CSV upload with provenance + validation; synthetic generator; **one** real adapter (Binance, for internal/dev use per ADR-008) | Proves the provenance/validation differentiator without waiting on PSX/XAUUSD licensing, which is on a separate, slower track |
| Data validation | Full OHLCV quality checks, including the NaN-row fix identified in the Step 0.1 audit | This is a trust-critical defect; it cannot ship unresolved at any tier |
| Statistical analytics | Returns, calendar-aware volatility, basic diagnostics | Required input to every other MVP workflow |
| Monte Carlo simulation | Exact GBM, Euler scheme, single-asset and correlated multi-asset, SE/CI, antithetic variates | Core differentiator; must be real, not a terminal-only toy (closes the audit's "only terminal GBM exists" gap) |
| Option pricing | European call/put, Black–Scholes benchmark, MC price with SE/CI compared to it, core Greeks | The clearest "prove the maths is right" workflow (Workflow C); high trust value per token of engineering effort |
| Portfolio analytics | Weights/positions, multi-currency with sourced FX, portfolio return/volatility/contribution | Needed for Workflow D and to make VaR/ES meaningful beyond a single position |
| Risk management | Historical, parametric (normal), and Monte Carlo VaR; Expected Shortfall; documented estimator convention | Workflow E; the most direct paid-use case (persona P2/P4) |
| Reproducibility | Every run stored as an immutable, re-playable record (ADR-012) | Non-negotiable per the product vision; cheap to build in from the start, expensive to retrofit |
| Reporting | CSV/JSON export of a run, including its manifest | Minimum viable version of Workflow F's output, without the full scenario/stress engine |
| Accounts | Single-user accounts, basic auth, per-user data isolation | Required for any private beta with more than one trusted tester |
| Frontend | Market explorer, data workspace, simulation lab, option pricing lab, portfolio lab, risk lab — functional, not placeholders | These six areas are exactly the MVP's five workflows plus the data step; no more areas are needed yet |

### Explicitly deferred out of the MVP

- American/Asian/barrier/lookback options (V1) — European pricing alone proves the core capability.
- Stress testing / scenario engine and full report builder (Workflow F) — V1; VaR/ES alone already serves
  persona P4's most common need.
- Backtesting (V2) — a materially different engineering problem (event ordering, look-ahead guards) that would
  double MVP scope for a workflow none of the four personas listed as their *first* need.
- Teams/roles/multi-tenant workspaces (V1/V2) — the MVP serves one user at a time; team sharing is a real
  feature but not one that blocks proving the core product.
- PSX/XAUUSD licensed real-time or display data (blocked on ADR-008 vendor confirmations; tracked separately,
  not an MVP engineering gap) — the MVP proves the *engine* works; licensed display data is a parallel,
  non-engineering dependency.

## 3. Version 1 (expanded research and analytics platform)

Builds on the MVP once licences are in hand and the MVP has been validated with real users:

- Licensed PSX and XAUUSD data sources live (closes ADR-008's "before any external user" gate).
- American (Longstaff–Schwartz), Asian, and barrier options.
- Full scenario and stress-testing engine (Workflow F) with a polished report builder (PDF export).
- VaR backtesting (Kupiec, Christoffersen) and risk attribution.
- Distribution diagnostics depth (stationarity, autocorrelation tests) in the data workspace.
- Role-based access and small-team workspaces (persona P4's organizational use case).
- Data freshness monitoring and provider failover.

## 4. Version 2 (advanced quantitative capabilities)

- Backtesting with transaction costs, slippage, walk-forward/out-of-sample evaluation, and bias guards.
- Lookback options; variance-reduction depth (control variates with pilot estimation).
- Covariance shrinkage and more advanced portfolio diagnostics.
- API access for programmatic use (ties to the commercial strategy's "API access" tier).
- Scheduled/recurring risk reports (serves persona P4's recurring reporting cadence more directly).
- Enterprise auth (SSO/OIDC) and audit-log depth sufficient for an organizational compliance reviewer.

## 5. Future extensions

- Additional PSX equities beyond the initial four; FX pairs; international equities; ETFs; indices (per
  `docs/PROJECT_BLUEPRINT.md`'s stated extensibility).
- Additional stochastic models (Heston, jump-diffusion, GARCH-driven volatility).
- Intraday frequencies (v1 is daily-only).
- Mobile-native clients.

## 6. Why the MVP is not larger

Putting every imaginable feature into the MVP was explicitly avoided for three reasons: (1) the Step 0.1 audit
shows the current scaffold already suffers from breadth-without-depth (many stub directories, nothing fully
working) — the MVP must not repeat that pattern; (2) `docs/RISK_REGISTER.md` R-17 ("scope creep … delays MVP")
and R-16 (single-developer bottleneck) are live risks that a large MVP would make worse; (3) PSX/XAUUSD
licensing (R-01/R-02) is on its own timeline the engineering plan cannot control, so the MVP is deliberately
engineered to prove full value using Binance data, synthetic data, and user CSV uploads first.

## 7. Why the MVP is not smaller

A narrower MVP (e.g., simulation only, no option pricing; or option pricing only, no risk) was considered and
rejected: Workflows C and E are the two clearest "willingness to pay" signals identified in
`docs/product/TARGET_USERS_AND_PERSONAS.md §3` (P3 and P2/P4 respectively). Shipping only one of them would
leave the MVP unable to demonstrate commercial value to either of the two most plausible paying personas.
