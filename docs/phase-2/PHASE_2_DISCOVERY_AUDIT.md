# Phase 2 — Step 2.0: Market Data Discovery Audit

| Field | Value |
|---|---|
| Date | 2026-12-22 |
| Type | Discovery & planning only (zero application code or dependency changes) |
| Repository commit | `85f023bf62cd0fde330c4214e75976a00a4568dc` (`main`, synced with `origin/main`) |
| Outstanding Phase 1 docs | 4 uncommitted/untracked files (`M docs/audits/STEP_1_8_IMPLEMENTATION_AUDIT.md`, `M docs/phase-1/STEP_1_8_VALIDATION.md`, `?? docs/audits/PHASE_1_FINAL_CLOSURE_AUDIT.md`, `?? docs/phase-1/PHASE_1_EXIT_CRITERIA.md`) |
| Existing CI | GitHub Actions run `50876909882` (`completed / success`) |

---

## 1. Verified Existing Capabilities (Code Actually on Disk)

| Area | File(s) | Verified Current State |
|---|---|---|
| Domain schema | `src/quantlab/schemas/instruments.py` | Single Pydantic model `Instrument` (8 fields: `symbol`, `name`, `asset_class`, `market`, `quote_currency`, `exchange_timezone`, `calendar_id`, `provider_symbol`). Missing `id`, `availability`/licence status, `price_precision`, `tick_size`. |
| Provider interface | `src/quantlab/market_data/providers/base.py` | Abstract class `MarketDataProvider` with one method `fetch_ohlcv(provider_symbol, start: str, end: str, interval: str) -> pd.DataFrame`. **Zero concrete implementations exist.** |
| OHLCV normalizer / validator | `src/quantlab/market_data/normalization/ohlcv.py` (381 lines) | **Implemented & tested (108 market-data tests).** Features fail-closed per-element timestamp classifier (`_classify_timestamp_element` returning `TS_AWARE`, `TS_NAIVE`, `TS_DATE_ONLY`, `TS_NULL`, `TS_UNSUPPORTED`), keyword-only `source_timezone: str \| None = None`, eager IANA `ZoneInfo` validation, bare date-only rejection (`datetime.date` + `np.datetime64` at `Y`/`M`/`W`/`D`), DST `ambiguous="raise", nonexistent="raise"`, mixed aware/naive rejection, complex-number rejection, required non-null finite strictly-positive OHLC, nullable `volume` (finite & non-negative when non-null), duplicate rejection (incl. tz-equivalent instants), out-of-order rejection (`is_monotonic_increasing`). **Does NOT yet preserve `source_timestamp` or produce `data_status` / quality reports.** |
| Synthetic GBM primitive | `src/quantlab/engine/processes/gbm.py` | Exact terminal GBM `simulate_gbm_terminal(spot, drift, volatility, maturity, n_paths, rng)`. **No multi-step path simulation or OHLCV bar synthesis exists.** |
| API endpoints | `src/quantlab/api/routes/instruments.py` | `GET /api/v1/instruments` returns a **hard-coded Python list of 9 instruments** (includes `AAPL`, `EURUSD` outside proposed ADR-006 v1 universe). |
| Database wiring | `src/quantlab/api/db/session.py` | Creates SQLAlchemy `engine` and `SessionLocal` at **module import time** (`SEC-F03`). **Zero ORM models, zero Alembic config/migrations, unimported anywhere in `src/` or `tests/`.** |
| Import boundaries | `.importlinter` | **11/11** contracts enforced (`quantlab.market_data` isolated from `api`, `engine`, `analytics`, web/DB libs). |
| Backend tests | `tests/` | **140 passed, 0 failed, 2 warnings** (no DB/Redis/network required). |
| Frontend | `apps/web/` | Visual shell only; builds cleanly (`tsc -b && vite build`). No frontend test/lint tooling yet. |

---

## 2. Quarantine & Risk Reference Investigation (No Invented Classifications)

Inspected `docs/RISK_REGISTER.md`, `docs/governance/MASTER_RISK_REGISTER.md`, and `docs/market-data/DATA_QUALITY_SPECIFICATION.md`:

- **Quality severity classification (`DATA_QUALITY_SPECIFICATION.md §2`):** Out-of-order timestamps (along with OHLC inconsistency and duplicate timestamps) are explicitly classified as **`HIGH`** severity → **`data_status = quarantined`**.
- **All-null / non-finite / non-positive OHLC:** classified as **`CRITICAL`** severity → **`data_status = rejected`**.
- **Risk register mapping (`docs/RISK_REGISTER.md`):** There is **no dedicated out-of-order quarantine risk ID** in `docs/RISK_REGISTER.md`. The closest existing risk references are:
  - **`R-07`** (score `16`): *Calendar/timezone/currency mis-alignment across PSX, OTC, crypto* (`Open`).
  - **`R-08`** (score `12`): *Corporate actions mishandled, distorting PSX returns* (`Open`).
  - **`R-22`** (score `9`): *PKR/USD FX source unlicensed or unreliable* (`Open`).
  - **`R-01`** / **`R-02`** / **`R-03`**: PSX/XAUUSD/crypto/LBMA licensing risks.

---

## 3. Gaps Between Verified Code & Phase 2 Target

1. No `Dataset`, `Provider`, `Market`, `Exchange`, `CurrencyPair`, `FxRate`, `ImportJob`, `ValidationResult`, `DataQualityIssue`, or `ProvenanceRecord` entities or ORM models exist.
2. `validate_ohlcv` does not accept or preserve `source_timestamp` alongside normalized `ts_utc` (`CANONICAL_DATA_MODEL.md §3.1`).
3. No CSV ingestion pipeline, encoding/delimiter detection, header mapping, preview, or idempotent import job exists.
4. No synthetic OHLCV dataset generator exists (only terminal GBM in `quantlab.engine.processes.gbm`).
5. No FX-rate CSV ingestion or currency-conversion lookup exists.
6. No PostgreSQL models, Alembic migrations, repositories, or lazy engine lifecycle (`SEC-F03`) exist.
7. No dataset/bar/quality-report/FX API endpoints exist.
8. `validate_ohlcv` raises `ValueError` on `HIGH` findings (out-of-order/duplicates/inconsistent OHLC) rather than emitting structured `ValidationResult` / `data_status = quarantined` records.
9. Pandas DataFrame interface collapses `None`, `np.nan`, and `pd.NA` in `volume`, so raw declared-null vs. upstream-missing cannot yet be distinguished without an adapter-level schema or marker.

---

## 4. Phase 1 Carried-Forward Obligations Accounted For

All 6 Step 1.6 obligations are mapped into Phase 2 specifications (`PHASE_2_DATA_QUALITY_AND_NORMALIZATION_SPECIFICATION.md`, `PHASE_2_IMPLEMENTATION_ROADMAP.md`, `PHASE_2_RISK_REGISTER.md`), and the three Step 1.5 conditions retain their distinct phase assignments:
- **`SEC-F01` (Phase 2 test requirement):** Pass `_env_file=None` in automated tests to avoid `.env` contamination.
- **`SEC-F02` (explicitly deferred to Phase 15):** Starlette `TrustedHostMiddleware` strips port numbers; port enforcement remains a **Phase 15** reverse-proxy/ingress control. *(Note: the proposed Phase 2 `API_BIND_HOST` setting is a separate local-only network-interface control — it does **NOT** satisfy `SEC-F02` and is not port enforcement.)*
- **`SEC-F03` (Phase 2 Step 2.6 requirement):** Refactor `src/quantlab/api/db/session.py` to lazy SQLAlchemy engine initialization and clean session lifecycle when DB models and repositories are wired.

Step 1.7 deferred frontend test/lint tooling remains scheduled for Phase 10 (or earlier if authorized).
