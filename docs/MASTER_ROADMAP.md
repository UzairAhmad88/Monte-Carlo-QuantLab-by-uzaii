# Master Roadmap

The phase sequence is fixed unless an accepted ADR changes it. Every phase follows the 14-step
procedure in the project brief and ends at a **gate** that needs owner approval. Status lives in
PROJECT_TRACKER.md; this file defines *what* each phase must deliver and *how* completion is proven.

Release slices (see PRD §6):
- **R0 — Internal Research Build**: end of Phase 9 + minimal Phase 10. Owner-only, local.
- **R1 — Private Beta**: Phases 10–14 for the MVP scope, with licences signed.
- **R2 — Commercial Launch**: Phase 15.

| Phase | Name | Depends on | Key deliverables | Gate exit criteria (summary) |
|---|---|---|---|---|
| 0 | Discovery & feasibility | — | Inventory, feasibility, provider matrix, PRD, requirements, architecture, risks, roadmap | See PHASE_0_FEASIBILITY §8 |
| 1 | Architecture & engineering foundation | 0 | Git repo, `src/quantlab` layout, lock files, lint/type/test tooling, CI, config hardening, structured logging, Alembic baseline, frontend build fixed + Tailwind/shadcn/router/Vitest/ESLint, error model, ADRs accepted | Clean clone → `uv sync && pytest` and `npm ci && npm run build && npm test` pass in CI; ruff/mypy (strict on engine) clean; Phase 0 findings F-02–F-05, F-10–F-12 closed |
| 2 | Market data infrastructure | 1, licences for chosen sources (for anything beyond internal use) | Instrument registry v1 in DB, dataset/provenance model, CSV import, synthetic generator, Binance adapter, ≥1 licensed vendor adapter, calendars, quality checks (gaps, duplicates, NaN, outliers, stale), corporate-action model, retry/rate-limit, freshness | All 7 v1 instruments loadable with provenance; quality report per dataset; F-01, F-09 closed; adapters tested with recorded fixtures (no live calls in CI) |
| 3 | Quantitative mathematics foundation | 1 (2 for real-data examples) | Distributions, sampling, descriptive stats, return/vol estimators, covariance/correlation (incl. shrinkage), diagnostics (normality, autocorrelation, stationarity), calendar-aware annualisation, Brownian motion & Itô documentation | Every function specified in MATHEMATICAL_SPECIFICATION, independent reference tests, statistical tests with controlled false-failure rate |
| 4 | Monte Carlo engine | 3 | Path simulation on time grid, exact GBM, Euler–Maruyama, correlated GBM (Cholesky with PSD checks), estimator with SE/CI, convergence diagnostics, antithetic & control variates, `SeedSequence` parallel streams, run manifest (ADR-012), `JobRunner` v1 | Moments of simulated GBM within k·SE of theory; variance-reduction factor measured and reported; bit-identical reproduction from manifest |
| 5 | Derivatives & option pricing | 4 | Black–Scholes(-Merton) closed form and Greeks; MC European pricing; Greeks by pathwise/likelihood-ratio/finite difference with common random numbers; American (Longstaff–Schwartz); Asian (geometric control variate), barrier (with continuity correction), lookback | MC prices within 3·SE of analytic benchmarks across a parameter grid; put–call parity; known literature values reproduced (MODEL_VALIDATION) |
| 6 | Portfolio analytics | 3, 4 | Portfolio model, weights/positions, returns, covariance, volatility, contributions, multi-currency with sourced FX, multi-asset simulation | Analytic vs simulated portfolio variance agree; FX conversion uses recorded rates; mixed-calendar alignment documented and tested |
| 7 | Risk management | 6 | Historical, parametric (normal, Student-t), MC VaR; ES; drawdown; stress & scenario engine; risk attribution (component/marginal); VaR backtesting (Kupiec, Christoffersen) | Independent worked examples reproduced; ES ≥ VaR property; backtests implemented and documented |
| 8 | Research & backtesting | 2, 3, 6 | Event-ordered backtester, costs, slippage, sizing, turnover, benchmarks, walk-forward, out-of-sample split, bias guards (point-in-time data, survivorship) | Look-ahead guard tests (shifting future data changes nothing); cost model tests; reproducible reports |
| 9 | Backend APIs & services | 2–8 (incrementally) | Versioned REST API, schemas, problem+json errors, pagination, job endpoints, persistence of runs/results, OpenAPI | Contract tests for every endpoint; long runs never block request threads; limits enforced |
| 10 | Frontend & dashboard | 9 | 10 application areas (PRD §5), design system, loading/error/empty states, freshness & `data_kind` badges | Playwright flows for each lab; accessibility checks (axe) pass; no screen without a working API path |
| 11 | Visualisation & reporting | 10 | Charts (paths fan, distributions, convergence, surfaces, risk), report builder, PDF/CSV/JSON export with manifest | Exports reproduce the run they describe; licence-aware export filtering |
| 12 | Performance & scalability | 4–9 | Benchmarks, vectorisation/numba evaluation, memory caps, Celery runner if needed, TimescaleDB evaluation | Published benchmarks on declared hardware; resource limits proven under load |
| 13 | Security & commercial readiness | 9–11 | AuthN/AuthZ (RBAC), sessions, rate limiting, audit log, tenant isolation, retention, secrets management, dependency scanning, backups, ToS/disclaimers, licence compliance | Security test suite passes; threat model reviewed; licences signed for all displayed data |
| 14 | QA & model validation | all | Full regression, independent model validation report, UAT | MODEL_VALIDATION sign-off for every released model; no open critical defects |
| 15 | Production deployment & launch | 13, 14 | Infra as code, environments, monitoring/alerting, runbooks, DR test, launch | RELEASE_CHECKLIST fully satisfied |

## Ordering notes

- Phases 3 and 2 may proceed in parallel after Phase 1: the maths foundation does not need live data
  (synthetic data and fixtures suffice).
- API endpoints (Phase 9) are added incrementally alongside Phases 4–8 for internal use, but Phase 9's
  gate covers hardening of the full API surface.
- Licensing (ADR-008) is a parallel non-engineering track owned by the project owner and must finish
  before R1.
