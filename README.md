# Monte Carlo QuantLab

Commercial-grade multi-asset quantitative research platform: market data with provenance, statistical analysis,
Monte Carlo simulation, derivative pricing, portfolio risk, stress testing and reproducible research.

> **Status: Phase 1 (engineering foundation) — in progress.**
> This repository is still a **development scaffold**, not a production-ready product. No end-to-end
> financial workflow works yet. Prototype engine functions exist but are **unvalidated**. No live
> market-data integration exists. Run locally only: there is no authentication or authorization.
> Completed foundation steps so far: dependency locking (`uv.lock`, `apps/web/package-lock.json`),
> `src/quantlab/` namespace migration (ADR-007), import-boundary enforcement (`import-linter`, ADR-014),
> configuration and security hardening (Step 1.5), backend test reliability / OHLCV repair (Step 1.6,
> 140/140 backend tests passing), and frontend TypeScript/Vite build repair (Step 1.7, `vite-env.d.ts`).
> See `docs/PROJECT_BLUEPRINT.md` and `docs/PROJECT_TRACKER.md`.

Research software, not investment advice.

## Initial universe (proposed, ADR-006)

PSX: PSO, HBL, OGDC, MEBL (data licensing pending). Commodity: XAUUSD. Crypto: BTCUSDT, ETHUSDT
(quoted in USDT, which is not treated as USD). Further PSX equities, FX, international equities, ETFs and indices
are planned extensions.

## Quick start (development)

Backend (Python 3.12+). On Windows without a system Python, `uv` can provide one:

    uv venv --python 3.12
    # Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
    uv sync --frozen --extra dev
    uv run --frozen --extra dev uvicorn quantlab.api.main:app --reload

Frontend (Node 20+):

    cd apps/web
    npm install
    npm run dev

Optional services (requires Docker): `docker compose up -d postgres redis`

Copy `.env.example` to `.env`. Never commit secrets.

### Current baseline & remaining known issues
- **Resolved in Phase 1:** Python and Node dependencies are now locked (`uv.lock`, `apps/web/package-lock.json`); the pandas 3 timestamp-resolution failure (`test_valid_ohlcv`) was repaired in Step 1.6 (140/140 backend tests passing — 24 security/config, 108 market-data, 8 other unit/integration); the frontend `ImportMeta.env` build failure (`src/vite-env.d.ts`) was fixed in Step 1.7 (`npm run build` exits `0`).
- **Still open:** `plotly.js` is unused and reports critical audit advisories; no authentication/authorization exists; no live market-data adapter or database persistence exists yet; prototype engine models remain unvalidated; GitHub Actions CI (`.github/workflows/ci.yml`) is implemented and locally validated with `actionlint`, with its first GitHub-hosted run (`CI-13`) pending authorized push.

## Principles
- Real data with provenance; synthetic data clearly labelled and used for tests and controlled learning.
- Preserve UTC timestamps, market calendars, quote currencies and corporate actions.
- Distinguish historical estimates, model assumptions and simulated outcomes; always report Monte Carlo error.
- Physical measure (P) for real-world scenarios; risk-neutral measure (Q) for derivative valuation.
- Validate models against mathematical properties and independent benchmarks before showing results.
- Confirm provider licensing before any display or redistribution of data.

## Documentation
Start at `docs/PROJECT_BLUEPRINT.md`, which indexes every project document.
