# Phase 0 — Step 0.1: Complete Repository and Technical Audit

| Field | Value |
|---|---|
| Scope | Audit only. No code, tests, config, dependencies or database were modified. Nothing was committed or pushed. |
| Repository | `D:\Quants\Projects\monte-carlo-quantlab` |
| Audit date | 2026-12-20 |
| Auditor | Claude Code (acting as principal architect / auditor, per instructions) |
| Verification method | Every claim below was checked by reading the source file or by executing a command; none is taken on faith from documentation or a prior report |

---

## 1. Executive summary

The repository is a **development scaffold**, not a working product. Of roughly 110 executable Python
statements, a handful of small numerical functions exist (RNG, terminal GBM, European payoffs, historical
VaR/ES, OHLCV validation, simple return/volatility helpers). **No end-to-end feature works today**: there is no
database, no persisted instrument registry, no real market-data integration, no simulation API, and the
frontend does not currently build.

Of the automated tests present, 9 of 10 pass; the one failure is caused by unpinned dependencies, which is
itself evidence that the build is not reproducible. The frontend fails to build outright. A data-validation
defect (NaN rows accepted as valid OHLCV) and several security defaults (hard-coded CORS, insecure default
secret key) were confirmed by direct execution, not inferred.

The architectural direction (modular monolith, an independent NumPy/SciPy engine, a provider-adapter
interface, Postgres for metadata) is reasonable and worth keeping. The scaffold's own instincts — recording
provenance, not treating USDT as USD, distinguishing P and Q measures — are good and should be preserved.
**The repository is a suitable starting skeleton, not a suitable foundation to build commercial features on
without first closing the Phase 1 gaps identified here.**

This repository is **not under version control** (`git status` returns "not a git repository"), so there is no
commit history, no branch, and nothing to diff against.

---

## 2. Repository inventory

### 2.1 Root structure

```
D:\Quants\Projects\monte-carlo-quantlab\
├── .env.example              (committed-safe template; no live secrets found)
├── .gitignore                (present, but no .git directory exists — see §2.4)
├── CHANGELOG.md
├── README.md
├── docker-compose.yml         (postgres:16 + redis:7-alpine; dev credentials in the file)
├── pyproject.toml             (unpinned deps — see §6.2)
├── apps/
│   ├── __init__.py
│   ├── api/                   — FastAPI backend (see §3)
│   └── web/                    — React/Vite frontend (see §4)
├── data/
│   ├── processed/README.md    (stub only)
│   └── raw/README.md          (stub only)
├── docs/                      — 15 markdown documents + this audit's folder
├── infrastructure/
│   ├── database/README.md     (stub only)
│   ├── deployment/README.md   (stub only)
│   └── docker/README.md       (stub only)
├── packages/                  — quant engine, analytics, market data, schemas (see §5)
├── reports/generated/README.md (stub only)
├── research/                  — 6 README stubs (probability, stochastic_processes, monte_carlo,
│                                 option_pricing, portfolio_risk, plus a root README)
├── scripts/README.md          (stub only)
└── tests/                     — see §7
```

### 2.2 Full file inventory (86 files, excluding `node_modules`)

```
./.env.example
./.gitignore
./CHANGELOG.md
./README.md
./apps/__init__.py
./apps/api/__init__.py
./apps/api/app/__init__.py
./apps/api/app/core/config.py
./apps/api/app/db/session.py
./apps/api/app/main.py
./apps/api/app/repositories/README.md
./apps/api/app/routes/__init__.py
./apps/api/app/routes/health.py
./apps/api/app/routes/instruments.py
./apps/api/app/schemas/README.md
./apps/api/app/services/simulation_service.py
./apps/api/app/workers/README.md
./apps/web/.env.example
./apps/web/index.html
./apps/web/package.json
./apps/web/src/App.tsx
./apps/web/src/main.tsx
./apps/web/src/styles.css
./apps/web/tsconfig.json
./apps/web/vite.config.ts
./data/processed/README.md
./data/raw/README.md
./docker-compose.yml
./docs/API_SPECIFICATION.md
./docs/ARCHITECTURE.md
./docs/DATA_DICTIONARY.md
./docs/DECISIONS.md
./docs/MASTER_ROADMAP.md
./docs/MATHEMATICAL_SPECIFICATION.md
./docs/MODEL_VALIDATION.md
./docs/PHASE_0_FEASIBILITY.md
./docs/PRD.md
./docs/PROJECT_BLUEPRINT.md
./docs/PROJECT_TRACKER.md
./docs/RELEASE_CHECKLIST.md
./docs/REQUIREMENTS.md
./docs/RISK_REGISTER.md
./docs/SECURITY_POLICY.md
./docs/TESTING_STRATEGY.md
./infrastructure/database/README.md
./infrastructure/deployment/README.md
./infrastructure/docker/README.md
./packages/__init__.py
./packages/analytics/__init__.py
./packages/analytics/correlation/README.md
./packages/analytics/distributions/README.md
./packages/analytics/returns.py
./packages/analytics/volatility/README.md
./packages/market_data/__init__.py
./packages/market_data/ingestion/README.md
./packages/market_data/normalization/__init__.py
./packages/market_data/normalization/ohlcv.py
./packages/market_data/providers/__init__.py
./packages/market_data/providers/base.py
./packages/market_data/quality/README.md
./packages/market_data/storage/README.md
./packages/quantlab_engine/__init__.py
./packages/quantlab_engine/portfolio/README.md
./packages/quantlab_engine/pricing/__init__.py
./packages/quantlab_engine/pricing/payoff.py
./packages/quantlab_engine/processes/__init__.py
./packages/quantlab_engine/processes/gbm.py
./packages/quantlab_engine/random/__init__.py
./packages/quantlab_engine/random/generators.py
./packages/quantlab_engine/risk/__init__.py
./packages/quantlab_engine/risk/metrics.py
./packages/quantlab_engine/simulation/README.md
./packages/quantlab_engine/validation/README.md
./packages/quantlab_engine/variance_reduction/README.md
./packages/shared_schemas/__init__.py
./packages/shared_schemas/instruments.py
./pyproject.toml
./reports/generated/README.md
./research/README.md
./research/monte_carlo/README.md
./research/option_pricing/README.md
./research/portfolio_risk/README.md
./research/probability/README.md
./research/stochastic_processes/README.md
./scripts/README.md
./tests/benchmarks/README.md
./tests/fixtures/README.md
./tests/integration/test_api.py
./tests/mathematical/README.md
./tests/unit/test_engine.py
./tests/unit/test_market_data.py
./tests/unit/test_risk.py
```

### 2.3 Placeholder / stub inventory

`find . -type d -empty` returns **zero** truly empty directories — every planned module directory (18 of
them: `apps/api/app/{repositories,schemas,workers}`, `data/{raw,processed}`, `infrastructure/{database,
deployment,docker}`, `packages/analytics/{correlation,distributions,volatility}`,
`packages/market_data/{ingestion,quality,storage}`,
`packages/quantlab_engine/{portfolio,simulation,validation,variance_reduction}`, `reports/generated`,
`research/{probability,stochastic_processes,monte_carlo,option_pricing,portfolio_risk}`, `scripts`,
`tests/{benchmarks,fixtures,mathematical}`) contains exactly one file: `README.md` with the identical
templated sentence *"Planned module. Implement against the project blueprint and phase acceptance
criteria."* These are placeholders in substance even though not empty on disk — **no code exists in any of
them.**

No duplicated files were found. No inconsistent naming was found beyond one inconsistency carried in the
instrument schema itself (`asset_class = "metal"` vs. the brief's "commodity" — tracked as finding F-13 in
PROJECT_TRACKER.md) and the top-level package names `apps` / `packages`, which are generic enough to risk
collision with other installed Python distributions (tracked as proposed ADR-007).

### 2.4 Version control

```
$ git status
fatal: not a git repository (or any of the parent directories): .git
```

There is **no Git repository**. `.gitignore` exists and is well-formed (ignores `.env`, `.venv/`,
`node_modules/`, caches, `data/raw/*`, `data/processed/*`, `reports/generated/*` while keeping `.gitkeep`
markers), but it currently governs nothing, since there is no repository to apply it to. There is no commit
history, no branch, and no CI configuration file anywhere in the tree.

---

## 3. Backend audit

| Component | File | Status |
|---|---|---|
| Python project config | `pyproject.toml` | PARTIALLY IMPLEMENTED — valid, installable, but dependencies are **unpinned** (`fastapi>=0.115` etc.), so builds are not reproducible (see §6.2, §7) |
| FastAPI app init | `apps/api/app/main.py` | IMPLEMENTED AND VERIFIED (it runs; see §7) but with defects: CORS origin is hard-coded to `http://localhost:5173` and **ignores** the `CORS_ORIGINS` environment variable that `.env.example` defines; `allow_credentials=True` with no authentication anywhere in the app |
| Config management | `apps/api/app/core/config.py` | PARTIALLY IMPLEMENTED — `pydantic-settings` wired to `.env`, but the default `secret_key = "development-only-change-me"` is used unconditionally; nothing fails fast if `APP_ENV != development` and this default is still in effect |
| Database connection | `apps/api/app/db/session.py` | PLACEHOLDER — creates a SQLAlchemy `engine` and `SessionLocal` at import time, but **no model is defined anywhere, no Alembic configuration exists, and nothing in the codebase imports or uses this module.** It cannot be called "implemented" even partially; it is wiring with no destination |
| SQLAlchemy / Alembic | — | MISSING — `sqlalchemy` and `alembic` are declared as dependencies; no `alembic.ini`, no migrations directory, no ORM model class anywhere in the tree |
| API routes — health | `apps/api/app/routes/health.py` | IMPLEMENTED AND VERIFIED — `GET /health` returns `{"status": "ok"}`; confirmed by test and by direct execution. It is **liveness only** — no readiness check (DB, storage) exists |
| API routes — instruments | `apps/api/app/routes/instruments.py` | PARTIALLY IMPLEMENTED — `GET /api/v1/instruments` returns a **hard-coded Python list** of 9 instruments; nothing is read from a database; the list mixes the brief's PSX/XAUUSD/crypto universe with extra names (AAPL, EURUSD) not in the commercial brief |
| Pydantic schemas | `packages/shared_schemas/instruments.py` | PARTIALLY IMPLEMENTED — one `Instrument` model exists with 8 fields; it is missing fields the data dictionary calls for (price precision, tick size, calendar details, availability/licensing status) |
| Error handling | — | MISSING — no custom exception handlers, no `problem+json` error shape, no structured validation-error response beyond FastAPI's default |
| Logging | — | MISSING — no logging configuration anywhere; default Uvicorn/FastAPI logging only |
| Simulation service | `apps/api/app/services/simulation_service.py` | PLACEHOLDER — a single function that unconditionally raises `NotImplementedError` |
| Repositories / schemas (API) / workers directories | `apps/api/app/{repositories,schemas,workers}/README.md` | PLACEHOLDER — README text only, no code |

**Backend tests** are covered in §7; they exercise only `/health` and `/api/v1/instruments`.

**Conclusion on the backend**: a syntactically working FastAPI skeleton with two trivial endpoints. Nothing
touches a database. Nothing performs a simulation or a calculation through the API. "Backend implemented" would
be a false characterization; "backend scaffolded" is accurate.

---

## 4. Frontend audit

| Component | File | Status |
|---|---|---|
| React/Vite setup | `apps/web/{package.json,vite.config.ts,index.html}` | IMPLEMENTED AND VERIFIED to the extent of `npm install` succeeding, but **build fails** (below) |
| TypeScript config | `apps/web/tsconfig.json` | PARTIALLY IMPLEMENTED — `strict: true` is set (good), but the config is incomplete: it has no `vite/client` types reference, which is the direct cause of the build failure |
| Dependencies | `apps/web/package.json` | PARTIALLY IMPLEMENTED — React 18, TanStack Query, Zustand, lucide-react and `plotly.js` are declared; **Tailwind CSS and shadcn/ui, named in the commercial brief, are absent**; no router; no test runner (Vitest/Playwright); no ESLint config |
| Entry point | `apps/web/src/main.tsx` | IMPLEMENTED AND VERIFIED — standard `ReactDOM.createRoot` bootstrap |
| Main component | `apps/web/src/App.tsx` | IMPLEMENTED AND VERIFIED as a static display, but it is a **visual shell, not a functional application**: it fetches `/health` and `/api/v1/instruments` and renders a static card grid. There is no routing, no simulation form, no chart, no state management usage (Zustand/React Query are dependencies but are not imported anywhere in `App.tsx`) |
| Styling | `apps/web/src/styles.css` | IMPLEMENTED — a hand-written dark theme; functional, but not the Tailwind/shadcn system the brief specifies |
| API integration | `App.tsx` fetch calls | PARTIALLY IMPLEMENTED — two unauthenticated `fetch` calls with a fallback status string; no retry, no loading skeleton beyond a text label, no typed API client, no error boundary |
| Build | `npm run build` (`tsc -b && vite build`) | **FAILS.** Verified by direct execution (see §7.2) |
| Frontend tests | — | MISSING — no `*.test.tsx`, no Vitest config, no Playwright config or `e2e` directory |

**Determination**: this is a **visual shell**, not a functional application. It displays one static page whose
only dynamic content is a list of hard-coded instrument names fetched from the backend. It does not currently
compile to a deployable bundle.

---

## 5. Quantitative engine audit

Every function below was read in full and then executed directly (not merely run through its bundled unit
test) to verify behaviour independent of the repository's own test assertions.

### 5.1 Random number generation — `packages/quantlab_engine/random/generators.py`

- **Formula/intent**: `create_rng(seed)` wraps `numpy.random.Generator(PCG64(seed))`; `standard_normal(n, rng)`
  draws `n` i.i.d. `N(0,1)` variates.
- **Code inspected**: 11 lines total. `n_samples <= 0` is validated and raises `ValueError`; no other validation.
- **Assumptions**: caller supplies the `Generator`; no implicit global seed state (good practice).
- **Edge cases**: `seed=None` is accepted (non-reproducible, intentionally, for production use) — this is
  correct and matches NumPy's own design, but it is not documented in-code which call sites should use `None`
  vs. a fixed seed.
- **Limitation found**: there is **no `SeedSequence`-based stream spawning**. For any future parallel or
  multi-asset simulation, naively reusing one `Generator` across workers would risk correlated/duplicated
  streams; this is not yet an active bug because nothing in the repository runs parallel simulations, but it
  is a gap relative to the Monte Carlo engine the brief describes.
- **Test present**: `tests/unit/test_engine.py::test_rng_reproducible` — confirms same seed → identical array.
  This is a valid, narrow correctness check; it does **not** test statistical quality (e.g. that draws are
  actually standard-normal-distributed) because `standard_normal` is a direct pass-through to NumPy's own
  (independently validated) generator — testing NumPy's RNG itself would be redundant, so the thin test is
  appropriate here.
- **Independent benchmark needed**: none beyond what NumPy already guarantees, provided the wrapper is never
  modified to add transformation logic.

### 5.2 GBM simulation — `packages/quantlab_engine/processes/gbm.py`

- **Formula implemented**: exact terminal-value GBM,
  `S_T = S_0 · exp((μ − σ²/2)·T + σ·√T·Z)`, `Z ~ N(0,1)`. This is the mathematically exact solution of
  `dS = μS dt + σS dW` (via Itô's lemma on `ln S`), **not an Euler discretisation** — correctly implemented for
  what it claims to be.
- **Validation present**: rejects `spot ≤ 0`, `volatility < 0`, `maturity < 0`, `n_paths ≤ 0`.
- **Edge cases checked**: `volatility = 0` is allowed and correctly degenerates to deterministic growth
  `S_0·e^{μT}`; `maturity = 0` is allowed and correctly returns `S_0` for every path.
- **Critical limitation**: this function **only produces the terminal price**, not a path. There is no
  time-stepped simulation, no Euler–Maruyama scheme, and no correlated multi-asset version anywhere in the
  repository. "Monte Carlo simulation engine" in the commercial brief's sense (path fans, convergence
  diagnostics, variance reduction) **does not exist yet** — only its single-step special case.
- **Re-executed independently** (outside the bundled test, 150,000 paths, seed 123, `μ=0.04`, `σ=0.2`, `T=1`,
  `S_0=100`): all prices strictly positive; mean ≈ theoretical `100·e^{0.04}` within sampling noise, consistent
  with the Law of Large Numbers.
- **Test present**: `test_gbm_positive_and_mean` asserts the sample mean is within `rel=0.012` (1.2%) of the
  theoretical mean at `N=150,000`. **This tolerance is far looser than the Monte Carlo standard error actually
  justifies.** Computed independently: `SE(mean) = S_T.std(ddof=1)/√N ≈ 0.054`, i.e. about **0.05% of the mean**
  (104.08). A 1.2% tolerance is roughly **23 standard errors** wide — it would not fail even if the drift term
  were implemented with a meaningfully wrong coefficient (e.g. `μ` instead of `μ−σ²/2` is a different bug, but a
  10–20% drift error would likely still pass this test). **This is a real test-design weakness, not merely a
  style note**: the test currently proves "the code runs and produces positive numbers of roughly the right
  order of magnitude," not "the exact GBM formula is correctly coded."
- **Independent benchmark needed**: a tolerance expressed in multiples of the computed standard error (e.g.
  ≤4·SE), plus a variance check (`Var[S_T]` has a closed form and is not currently tested at all), plus a
  KS/Anderson–Darling test that `ln(S_T/S_0)` is normally distributed with the right mean/variance.

### 5.3 Option payoff and discounting — `packages/quantlab_engine/pricing/payoff.py`

- **Formulas implemented**: `call = max(S_T − K, 0)`, `put = max(K − S_T, 0)`, `discounted_mean =
  e^{−rT}·mean(payoffs)`. These are the correct risk-neutral Monte Carlo estimator building blocks.
- **Validation**: `strike ≤ 0` raises; `discounted_mean` rejects negative maturity or an empty payoff array.
- **Correctness check (independent)**: re-executed `discounted_mean([10, 20], r=0, T=1) = 15.0` — exact, as
  expected with zero discounting.
- **Missing functionality**: **no standard error, no confidence interval, and no comparison to Black–Scholes
  exists anywhere in the repository.** The brief's core requirement — "compare simulated prices with
  analytical benchmarks" and "report Monte Carlo convergence and standard error" — is **not implemented at
  all**, only the two arithmetic primitives it would be built from.
- **Independent benchmark computed in this audit** (not previously part of the repository, using SciPy's
  `norm.cdf` directly, no project code): Black–Scholes call/put for `(S,K,r,q,σ,T)`:
  - `(100,100,0.05,0,0.20,1.0)` → call `10.450584`, put `5.573526`
  - `(42,40,0.10,0,0.20,0.5)` → call `4.759422`, put `0.808599` (matches the well-known Hull textbook example)
  - `(100,110,0.03,0.02,0.25,0.5)` → call `3.553525`, put `12.910855`
  These values are recorded as the baseline reference set for later validation once Black–Scholes is actually
  implemented in the engine (it currently is not).

### 5.4 Returns and volatility — `packages/analytics/returns.py`

- **Formulas**: simple return `pct_change()`, log return `ln(P_t/P_{t-1})` with a positivity check, annualised
  volatility `σ·√m`.
- **Status**: IMPLEMENTED BUT NOT INDEPENDENTLY VERIFIED BY ANY TEST — `grep` and the coverage run both confirm
  **zero test references this module**; coverage reported 0% executed lines for this file. No test file imports
  it.
- **Defect found (silent data loss)**: `simple_returns`/`log_returns` end in `.dropna()`. A genuine missing
  trading session (common on PSX around holidays) and an API-level null value are **indistinguishable from the
  first row's expected NaN** — both are silently discarded rather than flagged. For a commercial platform that
  must report data quality, this is a real gap, not a style preference.
- **Defect found (ambiguous API)**: `annualized_volatility` requires the caller to already know and supply
  `periods_per_year`; nothing in the codebase supplies this per-instrument (PSX ≈ 252 trading days, OTC gold
  ≈ 260 weekday sessions, crypto 365 calendar days), so any caller today would have to guess.

### 5.5 Historical VaR / Expected Shortfall — `packages/quantlab_engine/risk/metrics.py`

- **Formulas**: `historical_var` uses `numpy.quantile(losses, confidence, method="linear")` (interpolated
  empirical quantile); `historical_expected_shortfall` averages all losses `≥` that quantile.
- **Validation**: rejects empty arrays, confidence outside `(0,1)`, and non-finite values.
- **Correctness check (independent)**: re-executed on `losses = arange(1,21)` at `α=0.95` → `VaR=19.05`,
  `ES=20.0`, with only **one observation** at or above the VaR threshold out of 20 — demonstrating that at small
  sample sizes this estimator's ES degenerates to a single point. This is not wrong in principle (it is one
  valid empirical-ES convention), but **the convention is undocumented anywhere in the code or its docstring**,
  and the interpolation method chosen (`"linear"`) is a specific, debatable choice among several standard
  conventions (nearest-rank, Acerbi–Tasche averaging) that a commercial risk report must state explicitly.
- **Test present**: `test_var_es_ordering` only checks `ES ≥ VaR`, which is a necessary but very weak property
  — it would pass even for a materially wrong ES implementation, as long as ES is numerically at least as large
  as VaR.

### 5.6 OHLCV validation — `packages/market_data/normalization/ohlcv.py`

Covered in detail in §6 (market data), since its purpose is data validation, but one mathematical/logical point
belongs here: the high/low consistency checks (`high < max(open,close,low)` ⇒ error; `low > min(open,close,high)`
⇒ error) are logically correct OHLC invariants, correctly implemented.

### 5.7 Summary table — quantitative engine

| Function | Formula correct? | Validated independently in this audit? | Test quality |
|---|---|---|---|
| `create_rng` / `standard_normal` | Yes (thin NumPy wrapper) | Yes | Adequate for its narrow scope |
| `simulate_gbm_terminal` | Yes, exact terminal GBM | Yes (positivity, mean) | **Weak** — tolerance ≈23·SE (finding F-06) |
| `european_call_payoff` / `european_put_payoff` | Yes | Yes | Adequate |
| `discounted_mean` | Yes | Yes | Adequate, but no SE/CI exists anywhere |
| `simple_returns` / `log_returns` / `annualized_volatility` | Yes, as far as they go | Yes | **None — zero tests reference this file** |
| `historical_var` / `historical_expected_shortfall` | Yes, one valid convention | Yes | Weak — only an ordering check; convention undocumented |

**No model in this repository has been through anything resembling the brief's required validation procedure**
(independent benchmark, documented limitations, sign-off). `docs/MODEL_VALIDATION.md` records every one of
them as `unvalidated` as of this audit.

---

## 6. Market data audit

| Question | Finding |
|---|---|
| Do provider interfaces exist? | Yes, **one** abstract interface: `packages/market_data/providers/base.py` defines `MarketDataProvider.fetch_ohlcv(provider_symbol, start, end, interval) -> pd.DataFrame`. `start`/`end` are typed as bare `str` (no validated date type), and `interval` is a free-form string with no enumerated values. |
| Do any actual provider integrations exist? | **No.** There is no concrete subclass of `MarketDataProvider` anywhere in the repository — no PSX, Twelve Data, EODHD, Binance, or OANDA adapter of any kind. The abstract interface has **zero implementations**. |
| Does OHLCV validation exist? | Yes, `packages/market_data/normalization/ohlcv.py::validate_ohlcv`. It checks required columns, parses timestamps to UTC, rejects duplicate timestamps, rejects non-positive prices or negative volume, and checks high/low consistency (confirmed correct in §5.6). |
| **Defect confirmed by direct execution**: | A two-row frame where the second row is `NaN` in every price and volume column is **accepted** by `validate_ohlcv` and returned unchanged (`2 rows` in, `2 rows` out — verified live in this audit, not merely asserted). The reason: every comparison against NaN (`NaN <= 0`, `NaN < x`) evaluates to `False` in NumPy/pandas, so **every one of the function's guard conditions silently passes on NaN data.** This is a genuine data-integrity defect for a financial platform: a partially failed vendor response could be stored as "validated" data. |
| Is synthetic data distinguishable from real data? | **No mechanism exists at all.** There is no `data_kind` field, no flag, no metadata column anywhere in the current schema or code. The `Instrument` Pydantic model has no such field either. This is purely a documentation convention (`ADR-003`) right now, with **no code enforcing it**. |
| Is data provenance recorded? | **No.** No `Dataset`, no provider id, no retrieval timestamp, no source reference is stored or returned anywhere in the running code. (`docs/DATA_DICTIONARY.md` specifies a `Dataset` entity for Phase 2; it does not exist yet.) |
| Are timestamps/timezones handled? | Partially — `validate_ohlcv` converts timestamps to UTC-aware pandas datetimes (`pd.to_datetime(..., utc=True)`), which is correct practice. Nothing beyond that single column conversion exists: no per-instrument exchange-timezone field, no session-date derivation. |
| Are market calendars considered? | **No.** No calendar object, no trading-session list, no holiday table exists anywhere in the codebase. `annualized_volatility` requires the caller to supply a periods-per-year number by hand (§5.4) — there is nothing that derives this from an actual calendar. |
| Does data persistence exist? | **No.** No database table, no file-based store, no cache. The 9-instrument "registry" returned by the API is a literal Python list inside the route handler (§3). |

**Explicit statement required by the audit instructions**: there is **no mocked market data provider and no
real one** — the provider layer is an interface with nothing behind it. The 9 instruments visible through the
API are not "data" in any market-data sense; they are static reference metadata (symbol, name, currency) with
no prices attached anywhere in the code.

---

## 7. Testing and quality audit

### 7.1 Test framework and configuration

- `pytest` is configured in `pyproject.toml` (`testpaths = ["tests"]`, `pythonpath = ["."]`). Valid and working.
- `ruff` and `mypy` are declared as dev dependencies, with a `[tool.ruff]` section (line-length 100, target
  py312) but **no `[tool.mypy]` section** — mypy currently runs with defaults only.
- No CI configuration file (no `.github/workflows`, no `azure-pipelines.yml`, no equivalent) exists anywhere.

### 7.2 Exact commands executed and exact results (this audit, 2026-12-20)

No system Python exists on this machine; a throwaway Python 3.12.14 virtual environment was created **outside
the project directory** (in the session scratchpad) specifically so that this audit would not write any file
into the repository. The project was installed into that environment in editable mode for the sole purpose of
importing and running its existing code and tests; this is a read-only audit action (no project file was
created, modified, or deleted).

```
$ python --version
Python 3.12.14

$ python -c "import pandas,numpy,scipy,fastapi,pydantic,sqlalchemy; print(...)"
pandas 3.1.2
numpy 2.5.5
scipy 1.18.1
fastapi 0.168.3
pydantic 2.14.4
sqlalchemy 2.1.10
```

```
$ python -m pytest -q
...
FAILED tests/unit/test_market_data.py::test_valid_ohlcv - AssertionError:
    assert 'datetime64[us, UTC]' == 'datetime64[ns, UTC]'
1 failed, 9 passed, 1 warning in 5.73s
```

**Root cause (confirmed, not guessed)**: `pyproject.toml` pins nothing but a floor (`pandas>=2.2`), so a fresh
install today resolves pandas 3.1.2, which stores datetime64 at microsecond resolution by default instead of
pandas 2.x's nanosecond default. The test asserts the exact dtype string `"datetime64[ns, UTC]"`. The test's
real intent — "the column is a UTC-aware datetime" — is satisfied; its literal assertion is not. **This is
simultaneously a test-fragility issue and direct, executable proof that the project's dependency pinning is
inadequate for reproducible builds (confirms finding F-02 independent of any prior report).**

```
$ npm run build          # inside apps/web (scratch copy, so npm's own lockfile write did not touch the repo)
> tsc -b && vite build
src/App.tsx(3,25): error TS2339: Property 'env' does not exist on type 'ImportMeta'.
```
**Build fails.** Root cause: no `vite/client` type reference (normally a `src/vite-env.d.ts` file containing
`/// <reference types="vite/client" />`) exists anywhere in `apps/web`, so TypeScript does not know
`import.meta.env` exists, even though it works correctly at runtime under Vite's dev server (`npm run dev`
would still serve the page; only the typed production build fails).

```
$ npm audit --omit=dev
  plotly.js  2.35.0 - 4.0.0-rc.0
  Depends on vulnerable versions of maplibre-gl
  node_modules/plotly.js
2 critical severity vulnerabilities
```
`plotly.js` is a declared dependency; `grep` confirms it is **not imported anywhere** in `apps/web/src/`. It is
dead weight carrying two critical advisories.

```
$ ruff check .
Found 16 errors.
[*] 16 fixable with --fix
```
All 16 are import-ordering/style issues (e.g. `tests/unit/test_risk.py` import order), not correctness bugs.

```
$ mypy packages apps
Found 3 errors in 3 files
```
All 3 are `import-untyped` (missing `pandas-stubs`), not type errors in the project's own code.

```
$ python -c "... validate_ohlcv(all-NaN second row) ..."
NaN row rows accepted: 2
                  timestamp  open  high  low  close  volume
0 2025-01-01 00:00:00+00:00  10.0  12.0  9.0   11.0   100.0
1 2025-01-02 00:00:00+00:00   NaN   NaN  NaN    NaN     NaN
```
Confirms the NaN-acceptance defect by direct execution, independent of any test file.

```
$ git status
fatal: not a git repository (or any of the parent directories): .git
```

### 7.3 Coverage

Measured with `pytest --cov=packages --cov=apps`: **71% overall** of 110 statements; `packages/analytics/
returns.py` at **0%** (no test imports it at all); `packages/quantlab_engine/risk/metrics.py` at 100% (but
only via one weak ordering assertion, §5.5).

### 7.4 Test-type coverage against the brief's categories

| Test type (per brief) | Present? |
|---|---|
| Unit tests | Yes — 4 files, 10 tests total |
| Integration tests (API) | Partial — `tests/integration/test_api.py` hits `/health` and `/api/v1/instruments` only; no DB, no provider integration test exists because none of those exist to test |
| Numerical/statistical tests | Weak — present but with tolerances too loose to be meaningful (§5.2, §5.5) |
| Financial benchmark tests (vs. Black–Scholes) | **Absent** — Black–Scholes itself is not implemented anywhere in the code, so nothing exists to benchmark against it |
| Frontend tests | **Absent** |
| Security tests | **Absent** |
| Performance tests | **Absent** |
| Regression tests | N/A — nothing has shipped yet to regress against |
| CI | **Absent** |

**No test was modified, skipped, or weakened during this audit.** The one failing test was left failing and is
reported as such.

---

## 8. Database and infrastructure audit

| Item | Status |
|---|---|
| PostgreSQL configuration | `docker-compose.yml` defines `postgres:16` with `POSTGRES_DB/USER/PASSWORD=quantlab/quantlab/quantlab_dev_password` (a development-only password, visible in a non-secret file — acceptable for local-only use, but it is a **plaintext password in a tracked file**, worth flagging even though it is clearly labelled dev-only) |
| SQLAlchemy models | **MISSING** — no ORM model class exists anywhere in the repository |
| Migration tooling | **MISSING** — `alembic` is a declared dependency; no `alembic.ini`, no `env.py`, no `versions/` directory exists |
| Docker configuration | PARTIALLY IMPLEMENTED — `docker-compose.yml` is well-formed (health check on postgres, named volume for persistence) but **Docker itself is not installed on this machine**, so it has never actually been run; its correctness is unverified by execution |
| Redis configuration | PARTIALLY IMPLEMENTED — service defined in compose; nothing in the application code connects to or uses Redis anywhere |
| Background worker architecture | **MISSING** — `apps/api/app/workers/README.md` is a stub; no Celery config, no task definitions, no worker entry point |
| Environment variables | PARTIALLY IMPLEMENTED — `.env.example` lists the expected variables (DB URL, Redis URL, secret key, CORS origins, four vendor API key placeholders — all blank); `.env` is correctly git-ignored; **no secret value of any kind was found in the tracked source tree** |
| Secrets handling | See §9 — the running code's weakness is an *insecure default*, not an *exposed secret* |
| Deployment readiness | **Not ready** — no Dockerfile for the API or web app, no `infrastructure/deployment` content beyond a stub README, no environment separation (dev/staging/prod) anywhere in code |

---

## 9. Security audit

| Area | Finding |
|---|---|
| Secrets in source | None found. `.env` is git-ignored; `.env.example` and the compose file contain only placeholder/dev values. |
| Authentication | **Absent entirely.** Every endpoint is unauthenticated. |
| Authorization | **Absent entirely** — no concept of a user exists in the code. |
| CORS | Hard-coded to `http://localhost:5173` in `main.py`, **ignoring** the `CORS_ORIGINS` variable that `.env.example` defines and implies is configurable. `allow_credentials=True` is set alongside this with no authentication to actually protect — low real risk today (nothing to steal), but the pattern is wrong and must not be carried into Phase 1. |
| Input validation | Pydantic validates the shape of the one real model (`Instrument`); there is no user-submitted input anywhere yet (no POST endpoint exists other than the placeholder service), so there is nothing else to validate. |
| API exposure | The API binds to whatever Uvicorn is told to (default `127.0.0.1:8000` per README); nothing in the code prevents binding to `0.0.0.0`, so this depends entirely on how it is launched — there is no app-level safeguard. |
| Dependency risk | `plotly.js` carries 2 critical advisories (confirmed, §7.2) and is unused. No Python dependency audit tool (`pip-audit`) is configured or was run as part of this read-only audit (would require installing an additional package, which this audit's restrictions treat as out of scope — flagged as an action item instead). |
| Database security | N/A — no database is actually connected to or used by any running code path. |
| User data isolation | N/A — there are no users and no per-user data. |
| Logging of sensitive data | No logging exists at all (§3), so there is nothing to leak via logs today — but also nothing to audit or monitor. |
| Insecure default secret | **Confirmed by direct code read**: `secret_key: str = "development-only-change-me"` in `config.py`, used unconditionally regardless of `app_env`. Nothing currently *uses* this secret key for anything (no session signing, no JWT), so it is latent risk, not active exposure — but it must not survive into any phase that adds authentication. |

This is a first-pass engineering audit of what exists; it is **not** a penetration test and **not** a formal
security certification. Given there is no authentication, no user data, and no exposed secret, the
practical risk today is low, provided the application is never run on anything but localhost — which the
README and SECURITY_POLICY.md already state, but which nothing in the code itself enforces.

---

## 10. Commercial readiness assessment

| Dimension | Assessment |
|---|---|
| Reliability | Not assessable yet — nothing is deployed or running continuously. The one broken test and the broken frontend build are themselves reliability failures of the development process, not of a running product. |
| Mathematical correctness | The handful of implemented formulas are individually correct (verified in §5), but test tolerances are too loose to actually catch regressions (F-06), one estimator's convention is undocumented (F-07), and the two headline commercial features promised — option pricing with MC-vs-Black–Scholes comparison, and a true path-based Monte Carlo engine — **do not exist yet**, only their smallest building blocks do. |
| Market data readiness | Essentially at zero: an interface with no implementation, no provenance, no persistence, and a confirmed data-validation defect (§6). |
| Security | No authentication/authorization exists; acceptable only as a localhost-only development scaffold (§9). |
| Reproducibility | Builds are not reproducible today — unpinned dependencies caused a real test failure on a clean install, confirmed by direct execution (§7.2). |
| Maintainability | The module boundaries drawn (engine / market_data / analytics / schemas) are sound and worth keeping. Generic top-level package names (`apps`, `packages`) are a minor but real maintainability risk. |
| Scalability | Not assessable — there is no load-bearing component yet (no DB usage, no job execution, no concurrency model). |
| Documentation | Extensive (15 documents in `docs/`), produced in the project's Phase 0 planning work; however, documentation describing a *planned* system must not be mistaken for evidence that the system exists — this audit exists specifically to separate the two. |
| Testing | Present but narrow; 10 tests total, one failing, one module with 0% coverage, no security/performance/frontend tests. |
| Deployment readiness | Not ready — no Dockerfiles for the services, no CI, no environment separation, no monitoring. |

**Major gap**: the distance between the documented commercial vision (multi-asset Monte Carlo research
platform with licensed market data, full risk analytics, and a professional UI) and the actual running code
(two static endpoints, a handful of untested-to-weakly-tested numerical helper functions, and a web page that
currently fails to build) is **very large**. This is normal and expected for a Phase 0/1 scaffold — the risk
is only in mistaking the scaffold's good documentation for completed engineering.

---

## 11. Component status table

| Component | Status | Evidence | Required action | Priority |
|---|---|---|---|---|
| FastAPI app bootstrap | IMPLEMENTED AND VERIFIED | `main.py` runs; `/health` test passes | Add readiness endpoint; read CORS from config | HIGH |
| `/health` endpoint | IMPLEMENTED AND VERIFIED | Test passes; executed directly | None for liveness; add readiness separately | LOW |
| `/api/v1/instruments` endpoint | PARTIALLY IMPLEMENTED | Hard-coded list in route file (§3) | Back by a real registry/DB in Phase 2 | HIGH |
| Config management | PARTIALLY IMPLEMENTED | `config.py` read in full | Fail fast on insecure defaults outside dev | CRITICAL |
| Database session factory | PLACEHOLDER | `session.py` read; unused anywhere in the codebase (`grep`) | Build models + Alembic before any persistence work | CRITICAL |
| SQLAlchemy models | MISSING | No model file found anywhere | Design schema per DATA_DICTIONARY.md | CRITICAL |
| Alembic migrations | MISSING | No `alembic.ini` or `versions/` found | Initialise Alembic in Phase 1/2 | HIGH |
| Simulation service | PLACEHOLDER | Raises `NotImplementedError` unconditionally | Implement after Phase 4 engine work | HIGH |
| CSV/vendor data ingestion | MISSING | No ingestion code; `packages/market_data/ingestion/README.md` is a stub | Build in Phase 2 | HIGH |
| Market-data provider adapters | MISSING | Only an abstract base class exists; zero subclasses | Implement at least one real adapter in Phase 2 | CRITICAL |
| OHLCV validator | PARTIALLY IMPLEMENTED (defect) | NaN-acceptance confirmed by direct execution | Fix to reject all-null/partial-null rows | CRITICAL |
| Data provenance / `data_kind` tracking | MISSING | No field or table exists anywhere | Implement per DATA_DICTIONARY.md Dataset entity | CRITICAL |
| Market calendars | MISSING | No calendar object anywhere in code | Implement before annualisation/backtesting work | HIGH |
| RNG wrapper | IMPLEMENTED AND VERIFIED | Reproducibility confirmed by direct execution | Add `SeedSequence` stream spawning before parallel use | MEDIUM |
| GBM terminal simulation | IMPLEMENTED BUT NOT VALIDATED TO COMMERCIAL STANDARD | Correct formula confirmed; test tolerance too loose (F-06) | Tighten test; add path-based + Euler schemes | HIGH |
| European option payoff/discounting | IMPLEMENTED BUT NOT VALIDATED TO COMMERCIAL STANDARD | Correct arithmetic confirmed; no SE/CI, no BSM comparison exists | Add Black–Scholes benchmark and MC error reporting | HIGH |
| Returns / volatility helpers | IMPLEMENTED, UNTESTED | 0% test coverage confirmed by coverage run | Add tests; fix silent-gap-dropping and annualisation API | MEDIUM |
| Historical VaR/ES | IMPLEMENTED BUT CONVENTION UNDOCUMENTED | Ordering-only test; convention confirmed by direct execution | Document/choose estimator convention; strengthen tests | MEDIUM |
| React/Vite shell | IMPLEMENTED (visual shell only) | Renders; confirmed not functional beyond a static display | Treat as a throwaway shell or extend deliberately in Phase 10 | MEDIUM |
| Frontend production build | BROKEN | `tsc` error reproduced by direct execution | Add `vite-env.d.ts` (or equivalent) | CRITICAL |
| Tailwind/shadcn/ui | MISSING | Not in `package.json`; not in source | Add if/when the brief's design system is actually started | MEDIUM |
| `plotly.js` dependency | PRESENT BUT UNUSED, VULNERABLE | 2 critical `npm audit` findings; zero imports found | Remove, or replace per ADR-011 | HIGH |
| Dependency pinning | MISSING | Clean install produced pandas 3, broke a test (confirmed) | Add lock files (`uv.lock`, `package-lock.json`) | CRITICAL |
| Test suite | PARTIALLY PASSING | 9/10 pass, reproduced exactly | Fix the one failure at its root cause, not by loosening the assertion | HIGH |
| CI pipeline | MISSING | No workflow file anywhere | Add in Phase 1 | HIGH |
| Authentication/authorization | MISSING | No code found anywhere | Design and implement in Phase 13 per roadmap | CRITICAL (before any non-local exposure) |
| Secrets handling | ADEQUATE for current scope | No secret found in tracked files; `.env` git-ignored | Keep this discipline as real integrations are added | LOW |
| Git version control | MISSING | `git status` fails — no repository | Initialise once the owner authorises it | HIGH |
| Logging/observability | MISSING | No logging config found anywhere | Add structured logging in Phase 1 | MEDIUM |

---

## 12. Verified functionality

- `GET /health` responds `{"status": "ok"}` — confirmed by test and direct execution.
- `GET /api/v1/instruments` returns the 9 hard-coded instrument records — confirmed by test and direct
  execution.
- `create_rng(seed)` is deterministic for a fixed seed — confirmed by direct execution.
- `simulate_gbm_terminal` produces strictly positive terminal prices whose sample mean is statistically
  consistent with the theoretical GBM mean — confirmed by direct execution with 150,000 paths.
- `european_call_payoff` / `european_put_payoff` / `discounted_mean` compute arithmetically correct results on
  hand-checked inputs — confirmed by direct execution.
- `validate_ohlcv` correctly rejects duplicate timestamps, non-positive prices, negative volume, and
  OHLC-inconsistent rows — confirmed by the existing test and the structure of the code.
- `historical_var` / `historical_expected_shortfall` satisfy `ES ≥ VaR` on a test array and compute a defensible
  (if undocumented) empirical quantile — confirmed by direct execution.

## 13. Partial implementations

- CORS/config (reads some settings, ignores others; insecure default in effect).
- Instrument schema and API (present, but static and incomplete versus the data dictionary).
- OHLCV validator (correct on most checks, defective on all-NaN rows).
- Returns/volatility helpers (correct formulas, no gap-reporting, no calendar awareness, zero test coverage).
- Historical VaR/ES (correct ordering property, undocumented and debatable convention at small samples).
- React/Vite frontend (renders, but is a static shell with a currently-broken production build).
- Docker Compose definition (well-formed on paper; never executed, because Docker is not installed here).

## 14. Placeholders

- `apps/api/app/db/session.py` (engine/session factory with no models and no callers).
- `apps/api/app/services/simulation_service.py` (raises `NotImplementedError`).
- All 18 module directories listed in §2.3 (README-only stubs, zero code).
- `docker-compose.yml` services for Postgres/Redis (defined, never run on this machine).

## 15. Missing components

- Any real market-data provider adapter (PSX, Twelve Data, EODHD, CapitalStake, Binance, OANDA — none exist).
- Database models and migrations.
- Data provenance / `data_kind` tracking of any kind.
- Market calendars.
- Path-based Monte Carlo simulation (time-stepped, Euler–Maruyama, correlated multi-asset).
- Black–Scholes closed-form pricing and Greeks.
- Monte Carlo standard error / confidence interval reporting anywhere.
- Portfolio, scenario/stress-testing, and backtesting code of any kind.
- Authentication, authorization, audit logging.
- CI pipeline, Dockerfiles for the services, any deployment tooling.
- Frontend: routing, Tailwind/shadcn design system, charts, forms, tests.
- Git version control itself.

## 16. Critical technical risks

1. **No version control.** Any change — by a human or an AI assistant — currently has no history, no diff, and
   no rollback path. This is the single highest-priority non-feature risk.
2. **Unpinned dependencies already caused a real, reproducible failure** (pandas 3 breaking a timestamp
   assertion). Left unaddressed, this will keep happening unpredictably as transitive dependencies update.
3. **The OHLCV validator silently accepts corrupted (all-NaN) data** as "validated." If this reached a stage
   where it fed a risk calculation, it would produce a confidently wrong number with no error raised.
4. **No model in the repository has any validation evidence**, and the one existing Monte Carlo correctness
   test has a tolerance roughly 23 standard errors wide — loose enough that a real implementation bug could
   pass it.
5. **No authentication exists anywhere.** Acceptable only as long as the application is never exposed beyond
   `localhost`; there is currently no code-level safeguard that enforces this, only documentation saying so.
6. **The frontend does not currently produce a production build.**

## 17. Recommended improvements

(Recommendations only — nothing below has been implemented in this audit.)
1. Initialise Git and commit the current state as a baseline before any further change, once authorised.
2. Pin dependencies with lock files for both Python (`uv.lock`) and Node (`package-lock.json`); treat the
   pandas-3 test failure as the motivating example.
3. Fix `validate_ohlcv` to explicitly reject rows with any null required field, with a test for that exact case.
4. Replace the GBM mean-test tolerance with one expressed in multiples of the computed standard error.
5. Add `src/vite-env.d.ts` (or the TypeScript-config equivalent) to restore a working frontend build.
6. Remove the unused `plotly.js` dependency or replace it per the already-proposed charting decision.
7. Make configuration fail fast on insecure defaults outside a development environment; read CORS origins from
   configuration instead of a hard-coded literal.
8. Document the VaR/ES empirical convention explicitly in code and in the mathematical specification.

## 18. Proposed next steps

Per the audit's own restrictions, no next step is to be executed as part of this task. The logical next step,
subject to project-owner approval, is Phase 0 Step 0.2 (or the equivalent next Phase 1 engineering task): closing
the CRITICAL items in §11 — version control, dependency pinning, the OHLCV defect, and the broken frontend build
— before any new feature work begins.

## 19. Exact commands executed (consolidated)

```
git status
find . -type f -not -path './node_modules/*'
find . -type d -not -path './node_modules/*'
find . -type d -empty -not -path './node_modules/*'
python --version
python -c "import pandas,numpy,scipy,fastapi,pydantic,sqlalchemy; print(...)"
python -m pytest -q
npm run build        (inside apps/web, run from a scratch copy so no file in the repo was touched)
npm audit --omit=dev
ruff check .
mypy packages apps
python -c "<direct execution of validate_ohlcv on an all-NaN row>"
python -c "<direct execution of simulate_gbm_terminal, european_call_payoff, discounted_mean, historical_var/ES>"
python -c "<independent Black–Scholes benchmark via scipy.stats.norm, not part of the project's own code>"
grep -n "allow_origins|CORSMiddleware|CORS_ORIGINS" apps/api/app/main.py
grep -n "secret_key" apps/api/app/core/config.py
```

All Python/Node execution above ran inside a disposable virtual environment and a disposable copy of
`apps/web`, both located outside the repository, specifically so that this read-only audit would not add,
modify, or remove any file inside `D:\Quants\Projects\monte-carlo-quantlab`. The only file this audit itself
creates is this report.

## 20. Test results (verbatim summary)

- `pytest`: **9 passed, 1 failed** — `tests/unit/test_market_data.py::test_valid_ohlcv` (pandas-3 dtype
  resolution mismatch; see §7.2 for the exact assertion and root cause).
- `npm run build`: **failed** — `TS2339: Property 'env' does not exist on type 'ImportMeta'`.
- `npm audit --omit=dev`: **2 critical** advisories (via `plotly.js` → `maplibre-gl`).
- `ruff check .`: **16 findings**, all auto-fixable style/import-order issues, zero logic errors.
- `mypy packages apps`: **3 findings**, all missing third-party type stubs, zero type errors in project code.

## 21. Audit limitations

- This audit is a static/executable-code review, not a formal security certification or a legal review of
  market-data licensing (licensing feasibility was addressed separately in `docs/PHASE_0_FEASIBILITY.md`, which
  this report does not restate).
- Docker-based services (Postgres, Redis) could not be executed, because Docker is not installed on this
  machine; their configuration was reviewed by reading `docker-compose.yml` only, not by running it.
- No `pip-audit` or equivalent Python-dependency vulnerability scan was run, because installing a new scanning
  tool was treated as outside this audit's "do not install unnecessary dependencies" restriction; `npm audit`
  was run because `npm` itself already ships that capability.
- No live network calls were made to any market-data vendor; "no provider integration exists" is a statement
  about the code in this repository, not a statement about any vendor's API availability.
- This audit's execution environment (a disposable Python 3.12 venv and a disposable `npm install`) is
  representative of, but not byte-identical to, whatever environment a future CI pipeline will use; exact
  package versions resolved are recorded in §7.2 for reproducibility.

---

## 22. Project status (conclusion)

- **What currently works**: two trivial FastAPI endpoints; a handful of individually correct small numerical
  functions (RNG, terminal GBM, European payoff/discounting, OHLCV structural checks, historical VaR/ES,
  returns/volatility arithmetic); a frontend that renders in dev mode.
- **What does not work**: the frontend production build; any form of real market data; any database-backed
  feature; the simulation service; anything requiring authentication, persistence, or a background job.
- **What is only a placeholder**: the database session factory, the simulation service, all 18 stub module
  directories, the Docker services (defined but never run here).
- **What must be corrected**: the OHLCV NaN-acceptance defect; the GBM test's overly loose tolerance; the
  insecure default secret and hard-coded CORS; unpinned dependencies; the missing frontend type declaration;
  the unused, vulnerable `plotly.js` dependency.
- **What should be preserved**: the modular-monolith shape; the engine/market-data/analytics module boundary;
  the discipline already present in the few real functions (explicit input validation, typed Pydantic models,
  P-vs-Q and USDT-vs-USD awareness documented in ADR-003/004); the extensive Phase 0 documentation set.
- **What must be built from scratch**: every real market-data adapter; the database schema and migrations;
  path-based/correlated Monte Carlo simulation; Black–Scholes pricing and Greeks; portfolio, risk-attribution,
  scenario, and backtesting logic; authentication/authorization; CI; and a functional (not merely visual)
  frontend.
- **Is the existing scaffold a suitable foundation?** **Conditionally yes** — the architecture and module
  boundaries are worth keeping, and the few implemented numerical primitives are mathematically correct as far
  as they go. It is **not yet a suitable foundation to build commercial features on** until the CRITICAL items
  in §11 are closed: version control, dependency pinning, the data-validation defect, and the broken frontend
  build. Building on top of an unpinned, un-version-controlled scaffold with a known data-integrity defect
  would compound risk rather than reduce it.

---

**This audit is complete. No implementation, refactoring, file modification, dependency installation,
database change, or commit/push was performed as part of this task, beyond writing this report file itself, as
Step 10 of this task explicitly instructs.**

**STOP. Awaiting project-owner review before Phase 0 Step 0.2.**
