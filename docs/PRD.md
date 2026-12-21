# Product Requirements Document — Monte Carlo QuantLab

| Field | Value |
|---|---|
| Version | 0.1 (Phase 0 draft for owner review) |
| Date | 2026-12-20 |
| Status | Draft, awaiting approval |

## 1. Problem

Quantitative researchers and analysts covering **Pakistani equities alongside global assets (gold, crypto)**
stitch together spreadsheets, notebooks and generic charting tools. Those tools rarely:
- keep the data's provenance and licensing visible,
- handle different market calendars and currencies (PKR, USD, USDT) correctly,
- make Monte Carlo uncertainty (standard errors, convergence) explicit, or
- let a result be reproduced months later.

## 2. Product vision

A trustworthy research workbench where every number can answer three questions: *where did the data come
from, what model and assumptions produced this, and how uncertain is it?*

## 3. Target users & primary jobs

| Persona | Primary jobs-to-be-done |
|---|---|
| Quant researcher | Explore return distributions; run and compare stochastic models; validate MC estimators; reproduce prior runs |
| Financial / portfolio analyst | Build multi-asset portfolios; measure volatility, VaR, ES, drawdown; run stress scenarios |
| Derivatives researcher | Price options with MC and compare with Black–Scholes; study Greeks and pricing error |
| Risk analyst | Report VaR/ES with backtests; attribute risk; run regulatory-style stress tests (research use only) |
| Advanced learner | Learn the maths with transparent, documented models and visible assumptions |

## 4. Positioning & constraints

- Research and decision-support software. **Not** investment advice, **not** a forecast guarantee, **not** a
  regulated risk system, and **no trade execution** (ADR-005).
- Data shown to users only where licences permit (ADR-008).

## 5. Application areas

| # | Area | MVP (R1) scope | Later |
|---|---|---|---|
| 1 | Overview dashboard | Recent runs, dataset freshness, quick links | Watchlists, alerts |
| 2 | Market explorer | Price/return charts for v1 instruments, `data_kind` + freshness badges | Intraday |
| 3 | Data workspace | CSV upload with validation report, dataset list & provenance, synthetic generator | Vendor connection management (BYO key) |
| 4 | Simulation lab | GBM (exact/Euler), correlated GBM, path fan, terminal distribution, convergence & SE | Heston, jump-diffusion, GARCH-driven |
| 5 | Option pricing lab | European MC vs Black–Scholes, Greeks, antithetic/control variates | American (LSM), Asian, barrier, lookback |
| 6 | Portfolio lab | Weights, portfolio vol, contributions, multi-asset MC | Optimisation |
| 7 | Risk lab | Historical/parametric/MC VaR, ES, drawdown, stress scenarios | VaR backtesting UI, attribution drilldown |
| 8 | Quant research lab | Return statistics & diagnostics | Strategy backtesting, walk-forward |
| 9 | Reports | Export run with manifest (PDF/CSV/JSON) | Scheduled reports |
| 10 | Settings & account | Profile, preferences | Teams, roles, billing |

## 6. Release slices

- **R0 — Internal Research Build** (after Phase 9 + minimal UI): owner-only, local, internal-use data only.
- **R1 — Private Beta** (Phases 10–14 for the MVP column): authenticated users; licensed data only.
- **R2 — Commercial Launch** (Phase 15): billing, SLAs, full release checklist.

## 7. Success metrics

| Metric | Target (R1) |
|---|---|
| Benchmark accuracy | 100% of European-option validation cases within 3·SE of Black–Scholes |
| Reproducibility | 100% of stored runs reproduce bit-identically from their manifest on the same software version |
| Provenance coverage | 100% of displayed series show provider, `data_kind`, as-of time |
| Interactive latency | p95 < 2 s for a 100k-path terminal European price on reference hardware |
| Job latency | p95 < 60 s for a 10k-path × 252-step correlated 7-asset simulation |
| Reliability | 0 open critical defects at release; regression suite green |

(Performance targets are provisional and will be baselined in Phase 12.)

## 8. Non-goals (v1)

Trade execution; broker integration; real-time tick streaming; personalised investment advice; regulatory
capital reporting; mobile-native apps; social or sharing features beyond report export.

## 9. Assumptions & open questions (owner decisions)

1. Approve v1 universe (ADR-006).
2. Commercial model (subscription? per seat?) affects licence type: **needed before R1**.
3. Target hosting region (affects Binance accessibility and data residency).
4. Will users bring their own data-vendor keys (BYO) or will the platform license data centrally?
5. PKR/USD FX source for mixed portfolios.
