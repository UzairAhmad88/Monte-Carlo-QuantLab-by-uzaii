# Monte Carlo QuantLab

Commercial-grade multi-asset quantitative research platform: market data with provenance, statistical analysis,
Monte Carlo simulation, derivative pricing, portfolio risk, stress testing and reproducible research.

> **Status: Phase 0 (discovery & feasibility), READY FOR REVIEW.**
> This repository is a development scaffold. No product feature works end-to-end yet. Prototype engine functions
> exist but are **unvalidated**. No live market-data integration exists. Run locally only: there is no authentication.
> See `docs/PHASE_0_FEASIBILITY.md` and `docs/PROJECT_TRACKER.md`.

Research software, not investment advice.

## Initial universe (proposed, ADR-006)

PSX: PSO, HBL, OGDC, MEBL (data licensing pending). Commodity: XAUUSD. Crypto: BTCUSDT, ETHUSDT
(quoted in USDT, which is not treated as USD). Further PSX equities, FX, international equities, ETFs and indices
are planned extensions.

## Quick start (development)

Backend (Python 3.12+). On Windows without a system Python, `uv` can provide one:

    uv venv --python 3.12
    # Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
    uv pip install -e ".[dev]"
    uvicorn quantlab.api.main:app --reload

Frontend (Node 20+):

    cd apps/web
    npm install
    npm run dev

Optional services (requires Docker): `docker compose up -d postgres redis`

Copy `.env.example` to `.env`. Never commit secrets.

### Known issues (Phase 0 baseline, fixes scheduled for Phase 1)
- `pytest`: 9 pass, 1 fails (`test_valid_ohlcv`) because dependencies are unpinned and pandas 3 changed timestamp resolution.
- `npm run build` fails: `src/vite-env.d.ts` is missing. `npm run dev` still serves the page.
- `plotly.js` is unused and reports critical audit advisories.

## Principles
- Real data with provenance; synthetic data clearly labelled and used for tests and controlled learning.
- Preserve UTC timestamps, market calendars, quote currencies and corporate actions.
- Distinguish historical estimates, model assumptions and simulated outcomes; always report Monte Carlo error.
- Physical measure (P) for real-world scenarios; risk-neutral measure (Q) for derivative valuation.
- Validate models against mathematical properties and independent benchmarks before showing results.
- Confirm provider licensing before any display or redistribution of data.

## Documentation
Start at `docs/PROJECT_BLUEPRINT.md`, which indexes every project document.
