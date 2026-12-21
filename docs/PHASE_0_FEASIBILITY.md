# Phase 0 — Product Discovery & Feasibility Report

| Field | Value |
|---|---|
| Phase | 0 — Product discovery and feasibility |
| Report date | 2026-12-20 |
| Gate status | **READY FOR REVIEW** (not COMPLETE — see §11) |
| Inspected input | Development scaffold `0.1.0` extracted into `D:\Quants\Projects\monte-carlo-quantlab` (86 files, not a Git repository) |

This report is the evidence record for Phase 0. Every statement about the code below was verified by
reading the file or executing it; nothing is taken from an earlier agent's summary.

---

## 1. Objective

Establish what actually exists, whether the product is feasible (technically, mathematically and
legally with respect to market data), and produce the planning documents required to start Phase 1
with approved scope, architecture and acceptance criteria.

## 2. Repository inventory (verified)

### 2.1 Classification

| Area | File(s) | Classification | Notes |
|---|---|---|---|
| API app | `apps/api/app/main.py` | Implemented (minimal) | FastAPI app, `/`, CORS hard-coded to `http://localhost:5173` (ignores `CORS_ORIGINS` env var) |
| Health | `apps/api/app/routes/health.py` | Implemented | Liveness only; no readiness/DB check |
| Instruments | `apps/api/app/routes/instruments.py` | Partial | Hard-coded list of 9 instruments; no persistence; lacks calendar, precision, provider, availability metadata |
| Config | `apps/api/app/core/config.py` | Partial | Insecure default `secret_key`; no fail-fast outside development |
| DB session | `apps/api/app/db/session.py` | Placeholder | Engine created at import; no models, no Alembic config/migrations; not used anywhere |
| Simulation service | `apps/api/app/services/simulation_service.py` | Placeholder | Raises `NotImplementedError` |
| Repositories / schemas / workers | `apps/api/app/*/README.md` | Missing | README stubs only |
| RNG | `packages/quantlab_engine/random/generators.py` | Implemented (basic) | PCG64 with seed; no `SeedSequence` stream spawning for parallel work |
| GBM | `packages/quantlab_engine/processes/gbm.py` | Implemented (terminal only) | Exact terminal simulation; no paths, no time grid, no correlation |
| Payoffs / discounting | `packages/quantlab_engine/pricing/payoff.py` | Implemented (basic) | European call/put payoff, discounted mean; no SE/CI, no Black–Scholes |
| Risk | `packages/quantlab_engine/risk/metrics.py` | Implemented (basic) | Historical VaR/ES on a loss vector; estimator convention not documented |
| Returns | `packages/analytics/returns.py` | Implemented, **untested** (0% coverage) | Simple/log returns, annualised volatility |
| OHLCV validation | `packages/market_data/normalization/ohlcv.py` | Partial, **defect** | Accepts all-NaN rows (verified, §4) |
| Provider interface | `packages/market_data/providers/base.py` | Interface only | No adapters; signature uses `str` dates and free-form interval |
| Instrument schema | `packages/shared_schemas/instruments.py` | Partial | Missing metadata required by the master brief |
| Simulation, variance reduction, validation, portfolio, correlation, distributions, volatility, ingestion, quality, storage | `*/README.md` | Missing | Directory stubs only |
| Frontend | `apps/web/*` | Shell, **build fails** | Single static page; see §3.2 |
| Infra | `docker-compose.yml`, `infrastructure/*` | Partial | Postgres 16 + Redis 7 compose; hard-coded dev password; infra dirs are stubs |
| Tests | `tests/unit/*`, `tests/integration/test_api.py` | Partial | 10 tests; **1 fails** on a clean install |
| CI/CD, logging, auth, Celery, Tailwind, shadcn/ui, Vitest, Playwright, ESLint | — | Missing | |
| Docs | `docs/*.md` (11 files) | Partial | Brief stubs; several documents required by the brief were absent |

### 2.2 Size

About 110 executable Python statements in total. The scaffold is a sound *starting skeleton* with good
instincts (USDT ≠ USD, P vs Q measures, provenance, licensing caution) but **no feature in the product
scope is functional end-to-end today.**

## 3. Build & test verification (executed 2026-12-20)

Environment: Windows 11; Node 24.18 / npm 11.16; **no system Python**; `uv` available; **Docker not
installed**; Git 2.54 installed but the project is **not** a Git repository. Verification used a
throwaway Python 3.12.14 environment in the session scratchpad (the project folder was left clean).

### 3.1 Backend

| Check | Result |
|---|---|
| `pip install -e ".[dev]"` (Python 3.12.14) | OK. Resolved pandas 3.1.2, NumPy 2.5.5, SciPy 1.18.1, FastAPI 0.168.3, Pydantic 2.14.4, SQLAlchemy 2.1.10 |
| `pytest` | **9 passed, 1 failed** |
| Failure | `tests/unit/test_market_data.py::test_valid_ohlcv`: expects `datetime64[ns, UTC]`, gets `datetime64[us, UTC]` |
| Root cause | Unpinned `pandas>=2.2` now resolves to pandas 3, which defaults to microsecond resolution. The test asserts a resolution string when its intent is "timezone-aware UTC". Not a numerical defect, but proof that **builds are not reproducible** without a lock file |
| Coverage (`packages`, `apps`) | 71% of 110 statements; `analytics/returns.py` 0% |
| `ruff check` | 16 findings (import ordering/style), all auto-fixable |
| `mypy` | 3 errors (missing `pandas-stubs`) |
| Warnings | Starlette deprecation for `httpx`-based `TestClient` |

### 3.2 Frontend

| Check | Result |
|---|---|
| `npm install` | OK (in a scratch copy, so no lock file was written into the project) |
| `npm run build` | **FAILS**: `src/App.tsx(3,25): TS2339 Property 'env' does not exist on type 'ImportMeta'`, because `src/vite-env.d.ts` is missing |
| `npm audit --omit=dev` | **2 critical** advisories through `plotly.js@2.35` dependency tree; Plotly is currently unused |
| Tooling absent | Tailwind, shadcn/ui, router, ESLint, Vitest, Playwright, lock file |

## 4. Code-level findings (mathematical & engineering review)

| ID | Severity | Finding | Evidence | Disposition |
|---|---|---|---|---|
| F-01 | High | `validate_ohlcv` accepts rows with NaN prices/volume: `NaN <= 0` is `False`, so all checks pass | Executed: a 2-row frame with an all-NaN row returned 2 rows | Fix in Phase 2 with explicit missing-value policy |
| F-02 | High | Dependencies unpinned → non-reproducible builds (F-03 is a symptom) | §3.1 | Phase 1: lock files (`uv.lock`, `package-lock.json`) |
| F-03 | Medium | `test_valid_ohlcv` fails on pandas 3 | §3.1 | Phase 1: assert tz-awareness, not resolution |
| F-04 | High | Frontend does not build | §3.2 | Phase 1 |
| F-05 | Medium | `plotly.js` brings 2 critical audit advisories and is unused | §3.2 | Phase 1: remove; charting library decided by ADR-011 |
| F-06 | Medium | GBM mean test tolerance `rel=0.012` with 150k paths is ≈ 23 standard errors, so it would not detect a real drift bug | SE of mean ≈ 104.08 × 0.2020 / √150000 ≈ 0.054 (0.05%) | Phase 3/4: tolerance policy in k·SE (see TESTING_STRATEGY) |
| F-07 | Medium | VaR/ES estimator convention (interpolated quantile; ES averages `losses >= q`) undocumented; for N=20, α=0.95, ES averages a single observation | Executed | Phase 7: document estimator; add Acerbi–Tasche-consistent ES |
| F-08 | Medium | `annualized_volatility` requires the caller to know periods-per-year; PSX, XAUUSD (OTC, ~5 days/week) and crypto (7 days/week) differ | Code read | Phase 3: calendar-aware annualisation |
| F-09 | Medium | `simple_returns`/`log_returns` `dropna()` silently hide data gaps | Code read | Phase 2/3: gaps must be detected and reported, not dropped silently |
| F-10 | Medium | CORS origins hard-coded; `CORS_ORIGINS` env ignored; `allow_credentials=True` with no auth | Code read | Phase 1 |
| F-11 | Medium | Insecure default `secret_key` silently used | Code read | Phase 1: fail fast when `APP_ENV != development` |
| F-12 | Low | Generic top-level import packages `apps` and `packages` would collide with other installed distributions | `pyproject.toml` | ADR-007 (proposed) |
| F-13 | Low | `Instrument.asset_class` uses `metal`; master brief uses `commodity`; registry lacks precision, calendar, provider, availability | Code read | Phase 2 registry v1 (DATA_DICTIONARY) |
| F-14 | Info | README universe (AAPL, MSFT, NVDA, XAGUSD, EURUSD) differs from the master brief's initial universe | README vs brief | ADR-006 (proposed) |
| F-15 | Info | No Git repository; no CI | Environment | Phase 1 (owner authorisation required for `git init`) |
| F-16 | Info | Docker not installed, so Postgres/Redis compose cannot run locally | Environment | Owner action before Phase 2 |

## 5. Market-data feasibility

### 5.1 Provider evidence matrix (desk research, 2026-12-20, **unverified with vendors**)

| Instrument(s) | Candidate source | Evidence found | Licensing position found | Feasibility for v1 |
|---|---|---|---|---|
| PSO, HBL, OGDC, MEBL (PSX) | **PSX direct** (local licence) / **Deutsche Börse** (exclusive international licensor since Jan 2022; EOD product on DB Data Shop since Sep 2025) | Authoritative source; EOD and historical data available | PSX states redistribution requires **prior approval and a licence** for any third party/sub-client; legal notice restricts dissemination and commercial use of live or delayed data | Feasible **with a licence**; fees and terms unknown. **Owner must request a quote** |
| PSX | **CapitalStake** | Advertises itself as an authorised PSX feed vendor; REST API with EOD (unadjusted) data | Terms not reviewed | Candidate; request terms and adjusted-price support |
| PSX | **EODHD** (`.KAR` suffix) | PSX ticker pages exist (e.g. `PSX.KAR`); EOD plan ≈ $19.99/month; free tier: 20 calls/day, 1 year | Commercial and display terms **not verified** | Candidate for development and research; commercial use unconfirmed |
| PSX | **Twelve Data** | A PSX historical-data web page exists; **API coverage and history depth unconfirmed** | Individual plans are personal use only; any company/team needs a business plan; non-US data needs additional approval; redistribution needs a separate agreement | Unconfirmed; ask support |
| PSX | Open-source scrapers of the PSX Data Portal (e.g. `psxdata`) | Convenient full history | PSX legal notice restricts commercial use; scraping is not a licence | **Rejected for the commercial product.** May only be considered for owner's private learning, never shipped |
| XAUUSD | **Twelve Data** (business plan) | Commodities/FX coverage; claims no additional exchange fees for these | Commercial display on business plans with attribution; redistribution needs separate agreement | **Most practical candidate** |
| XAUUSD | MetalCharts, Metals-API, API Ninjas, MetalPriceAPI | Historical gold APIs (Metals-API back to 1999) | Mixed: MetalCharts permits commercial use but forbids reselling access; API Ninjas free tier non-commercial; others unverified | Alternatives / fallback |
| XAUUSD | OANDA | Existing `.env.example` keys | Account eligibility for the owner's jurisdiction and data-use terms unverified | Unverified, de-prioritised |
| XAU benchmark | **LBMA Gold Price** (ICE Benchmark Administration) | Daily benchmark | A **licence from IBA is required** to obtain, use or redistribute real-time or historical benchmark data, including for valuation; historical tables moved to a members' portal (Nov 2025) | **Do not use** without an IBA licence. Use vendor OTC spot and label it as such |
| BTCUSDT, ETHUSDT | **Binance** public REST klines + `data.binance.vision` bulk files | No API key required for public market data; deep daily history | Binance Vision Dataset Terms apply; **no explicit public policy on commercial redistribution found**. Binance access is geo-restricted in some jurisdictions, so the server's hosting region matters | Feasible for **internal research and dev now**; written confirmation needed before showing to paying users |
| PKR/USD (portfolio FX) | Not yet researched (e.g. State Bank of Pakistan reference rates, vendor FX) | — | — | **Open**: needed before mixed PKR/USD portfolios (Phase 6) |

### 5.2 Conclusions

1. **Technically feasible**: daily OHLCV for all initial instruments is obtainable from at least one source each.
2. **Commercially gated**: no source has been *confirmed* to permit display to paying users. **PSX is the
   critical path**: it requires an exchange licence for any third-party distribution.
3. **Recommended data strategy (ADR-008, proposed)**:
   - *Now (Phases 1–8)*: synthetic data, **user-supplied CSV** (the user attests their right to use it) and Binance
     public klines, for internal development only. Every dataset carries `data_kind` and provenance.
   - *Before any external user*: sign the minimum licences (PSX via PSX/Deutsche Börse or an authorised vendor such
     as CapitalStake; Twelve Data business plan for XAUUSD), obtain written Binance confirmation, and have counsel review
     **display vs derived-data vs redistribution** rights.
   - Evaluate a **bring-your-own-key** model (users connect their own vendor subscription). It reduces but does not
     eliminate redistribution exposure.
   - Never store vendor data in exports or reports beyond what the licence allows.
4. **Data conventions to fix in Phase 2** (DATA_DICTIONARY): PSX uses Asia/Karachi (UTC+5, no DST) on a
   Mon–Fri exchange calendar; XAUUSD is OTC ~24×5 and needs an explicit daily-close convention (proposed
   17:00 America/New_York); Binance daily klines run on UTC day boundaries 7 days/week. Annualisation must
   follow each calendar.

## 6. Architecture review

The documented direction (modular monolith; pure quant engine; provider interface; Postgres for metadata;
files/object storage for large arrays; async jobs only when needed) is **sound and retained**. Improvements
proposed (details in ARCHITECTURE.md and DECISIONS.md):

- ADR-007: Single import namespace `quantlab` under `src/` (removes generic `apps`/`packages` top-level names).
- ADR-009: A `JobRunner` interface. Start with an in-process process-pool runner; adopt Celery+Redis in Docker when
  multi-user load requires it (Celery does not officially support Windows workers).
- ADR-010: Plain PostgreSQL first; evaluate TimescaleDB in Phase 12 against measured needs (daily bars for tens of
  instruments are small).
- ADR-011: Charting library selection (Apache ECharts recommended over Plotly: smaller bundle, strong large-series
  performance; Plotly currently carries audit findings).
- ADR-012: Reproducibility manifest + immutable run records from the first simulation (Phase 4).
- ADR-013: Python and Node dependency locking; Python 3.12 baseline.

## 7. Documentation produced or refined in Phase 0

Created: MASTER_ROADMAP, PRD, MODEL_VALIDATION, RISK_REGISTER, CHANGELOG, RELEASE_CHECKLIST, SECURITY_POLICY
(supersedes and absorbs SECURITY_AND_DATA_POLICY). Refined: README, PROJECT_BLUEPRINT, PROJECT_TRACKER,
REQUIREMENTS, ARCHITECTURE, DECISIONS, MATHEMATICAL_SPECIFICATION, DATA_DICTIONARY, API_SPECIFICATION,
TESTING_STRATEGY, this report.

## 8. Phase 0 exit criteria (measurable)

| # | Criterion | Measure | Status |
|---|---|---|---|
| E0-1 | Repository inventory with classification | §2 table covers every source directory | Met |
| E0-2 | Build/test baseline recorded | §3 with commands, versions, results | Met |
| E0-3 | Code findings logged with disposition | §4; mirrored in PROJECT_TRACKER | Met |
| E0-4 | Provider evidence matrix for every initial instrument | §5.1 has ≥1 candidate per instrument | Met (desk research) |
| E0-5 | Licensing position and data strategy documented | §5.2, ADR-008 | Met (proposed) |
| E0-6 | Vendor confirmation for PSX, XAUUSD, Binance terms | Written vendor responses/quotes filed | **Not met: owner action** |
| E0-7 | Master roadmap with per-phase exit criteria | MASTER_ROADMAP.md | Met |
| E0-8 | PRD with MVP scope, non-goals, success metrics | PRD.md | Met |
| E0-9 | Numbered requirements with acceptance criteria | REQUIREMENTS.md | Met |
| E0-10 | Target architecture and ADRs | ARCHITECTURE.md, DECISIONS.md | Met (proposed ADRs need approval) |
| E0-11 | Risk register | RISK_REGISTER.md, ≥15 risks with owners and mitigations | Met |
| E0-12 | Mathematical conventions v1 | MATHEMATICAL_SPECIFICATION.md §1–§6 | Met |
| E0-13 | Instrument registry v1 specification | DATA_DICTIONARY.md §2 | Met |
| E0-14 | Project tracker established | PROJECT_TRACKER.md | Met |
| E0-15 | Owner approval of scope and proposed ADRs | Recorded in DECISIONS.md | **Pending** |

## 9. Security review (Phase 0 scope)

No secrets found in the source tree; `.env` is git-ignored. The scaffold has no authentication, so it **must not
be exposed beyond localhost**. Hard-coded dev DB password in `docker-compose.yml` is acceptable for local use only.
`plotly.js` audit findings are noted (F-05). Full controls are in SECURITY_POLICY.md.

## 10. Known limitations of this report

- Provider findings come from public web pages on 2026-12-20, not from contracts or vendor confirmation.
- No legal advice is given. Licensing conclusions must be confirmed by the vendors and by counsel.
- Performance was not measured (nothing to measure yet).

## 11. Gate status and recommended next step

**READY FOR REVIEW.** Phase 0 cannot be marked COMPLETE until E0-6 (vendor evidence) and E0-15 (owner approval)
are closed. E0-6 does **not** block Phase 1, which is engineering foundation work with no data-licence dependency.
It **does** block any external distribution and should be closed before Phase 2 picks a canonical PSX source.

Recommended next step: owner reviews scope (ADR-006) and proposed ADRs 007–013, then authorises Phase 1
(including `git init`).

## Sources (accessed 2026-12-20)

- PSX data services & vending: https://www.psx.com.pk/psx/product-and-services/data-services-vending
- PSX / Deutsche Börse exclusive licensing: https://www.brecorder.com/news/40140298
- PSX EOD product on Deutsche Börse: https://propakistani.pk/2025/09/26/psx-launches-end-of-day-product-in-collaboration-with-deutsche-borse-ag/amp/
- Deutsche Börse PSX product page: https://www.mds.deutsche-boerse.com/mds-en/real-time-data/Pakistan-Stock-Exchange-PSX--2882600
- CapitalStake PSX API: https://www.capitalstake.com/docs/rest/api/stocks/intro
- EODHD PSX example: https://eodhd.com/financial-summary/PSX.KAR
- Twelve Data PSX page: https://twelvedata.com/markets/109119/stock/psx/paks/historical-data
- Twelve Data business pricing: https://twelvedata.com/pricing-business
- Twelve Data usage article: https://support.twelvedata.com/en/articles/18932660-how-you-can-use-the-data
- Twelve Data commodities: https://twelvedata.com/commodities
- Binance Vision terms: https://data.binance.vision/Binance_Vision-Terms_of_Use.pdf
- Binance market-data-only endpoints: https://developers.binance.com/docs/binance-spot-api-docs/faqs/market_data_only
- LBMA precious metal prices & licensing: https://www.lbma.org.uk/prices-and-data/lbma-precious-metal-prices
- LBMA benchmark tables move (Nov 2025): https://www.lbma.org.uk/articles/lbma-benchmark-prices-data-tables-are-moving
- MetalCharts API terms: https://metalcharts.org/api-terms
