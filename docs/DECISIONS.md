# Architecture & Product Decision Log

Status values: **Proposed** (awaiting owner approval), **Accepted**, **Superseded**, **Rejected**.
ADR-001 to ADR-005 came with the scaffold; Phase 0 reviewed them and recommends keeping all five
(owner to confirm). Do not edit an accepted ADR's decision; supersede it with a new ADR.

| ADR | Title | Status | Date |
|---|---|---|---|
| 001 | Modular monolith first | Accepted (inherited; confirm) | scaffold |
| 002 | Independent Python quant engine | Accepted (inherited; confirm) | scaffold |
| 003 | Real-market-first hybrid data; synthetic for tests and learning | Accepted (inherited; confirm) | scaffold |
| 004 | Preserve quote currencies; USDT ≠ USD | Accepted (inherited; confirm) | scaffold |
| 005 | No trade execution in initial release | Accepted (inherited; confirm) | scaffold |
| 006 | v1 instrument universe | Proposed | 2026-12-20 |
| 007 | Single `quantlab` namespace with `src/` layout | **Accepted** | 2026-12-21 |
| 008 | Market-data licensing posture and sourcing strategy | Proposed | 2026-12-20 |
| 009 | `JobRunner` abstraction; defer Celery | Proposed | 2026-12-20 |
| 010 | PostgreSQL first; TimescaleDB evaluated in Phase 12 | Proposed | 2026-12-20 |
| 011 | Charting library: Apache ECharts | Proposed | 2026-12-20 |
| 012 | Immutable run records + reproducibility manifest | Proposed | 2026-12-20 |
| 013 | Dependency locking; Python 3.12 / Node LTS baseline | Proposed | 2026-12-20 |
| 014 | Mechanical enforcement of module dependency direction (full text in `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md`) | **Accepted with Conditions** | 2026-12-21 |

---

### ADR-001 — Modular monolith first
One deployable backend with strict internal module boundaries. Avoids premature distributed-system cost;
boundaries allow later extraction of the compute worker.

### ADR-002 — Independent quant engine
`quantlab.engine` depends only on NumPy/SciPy (pandas allowed in `analytics`). It never imports FastAPI,
SQLAlchemy or HTTP objects, so it is unit-testable and reusable from notebooks, API and workers.

### ADR-003 — Hybrid data
Real historical data with provenance for research; synthetic data for tests, demos and controlled learning.
Synthetic data is always labelled `data_kind = synthetic` and can never be shown as market data.

### ADR-004 — Currencies
Every price carries its quote currency. USDT is a distinct currency. Mixed-currency portfolios require an
explicit, sourced FX conversion.

### ADR-005 — No execution
No order routing, brokerage linking or trade execution in the initial release.

### ADR-006 — v1 instrument universe (Proposed)
**Context:** The scaffold README lists AAPL, MSFT, NVDA, XAGUSD and EURUSD in addition to the master brief's
universe. Each extra market adds a calendar, a provider and a licence.
**Decision:** v1 = PSO, HBL, OGDC, MEBL (PSX), XAUUSD, BTCUSDT, ETHUSDT. The registry stays extensible, and the
others are registered as *future* instruments, disabled by default.
**Consequences:** Smaller licensing surface. Three calendars to support (PSX, OTC 24×5, crypto 24×7).

### ADR-007 — `quantlab` namespace (Accepted 2026-12-21)
**Context:** Top-level import packages named `apps` and `packages` are generic and collide with other installed
distributions.
**Decision:** Move to `src/quantlab/{engine,analytics,market_data,schemas,api}` with tests mirroring it.
The frontend stays in `apps/web`.
**Approved package organization** (owner-approved 2026-12-21, Phase 1 Step 1.3):
```
src/
  quantlab/
    engine/
    analytics/
    market_data/
    schemas/
    api/
      core/
      db/
      routes/
      services/
apps/
  web/
```
`core/`, `db/`, `routes/`, and `services/` remain nested inside `api/`, preserving the same internal
organization `apps/api/app/` already had before the move — this is an explicit clarification of the
decision's scope, not a new decision.
**Alternatives:** Keep as-is (cheap now, costly later). Use multiple distributions (premature).
**Consequences:** One mechanical refactor while the code is about 110 statements. Implemented in Phase 1
Step 1.3 (`docs/phase-1/STEP_1_3_NAMESPACE_MIGRATION.md`).

### ADR-008 — Market-data licensing posture (Proposed)
**Decision:**
1. Until licences are signed, data use is limited to internal development and research: synthetic data, user-supplied CSV
   (with a rights attestation) and Binance public klines.
2. Scraping the PSX Data Portal is not used in the product.
3. LBMA/IBA benchmark prices are not used without an IBA licence. XAUUSD comes from a vendor's OTC spot series,
   labelled as such.
4. Before any external user: signed licence(s) for PSX data and XAUUSD, written Binance confirmation, and counsel
   review of display, derived-data and redistribution rights. The release checklist enforces this.
5. Exports contain derived analytics, and raw vendor series only where the licence permits.
**Consequences:** External launch has a legal/commercial dependency on the critical path (RISK R-01).

### ADR-009 — Job execution (Proposed)
**Decision:** Define a `JobRunner` protocol (`submit`, `status`, `cancel`, `result`) with resource limits. Phase 4
ships an in-process `ProcessPoolExecutor` runner with persisted job state. A Celery + Redis runner (Linux
containers) is added when concurrent multi-user load is measured (Phase 9/12).
**Why:** Celery does not officially support Windows workers, and the owner develops on Windows without Docker today.

### ADR-010 — Time-series storage (Proposed)
**Decision:** PostgreSQL 16 with a well-indexed `ohlcv_bar` table. Large simulation arrays go to Parquet/NPZ files
(object storage in production), addressed by content hash. Benchmark TimescaleDB in Phase 12 against real volumes.

### ADR-011 — Charting (Proposed)
**Decision:** Apache ECharts via a thin React wrapper. Remove the unused `plotly.js` (2 critical audit advisories).
**Trade-off:** Plotly has richer scientific defaults (3D surfaces); ECharts is lighter and faster for long time
series and large path fans. Revisit if 3D volatility surfaces become a requirement.

### ADR-012 — Reproducibility (Proposed)
**Decision:** Every simulation or calculation run is an immutable record carrying a manifest: run id (UUIDv7),
seed and `SeedSequence` entropy, model name and version, parameters, dataset ids and content hashes, engine
version, git commit, library versions, timestamps (UTC), and validation status. Re-running creates a new record;
nothing is overwritten.

### ADR-013 — Dependency locking (Proposed)
**Decision:** Python 3.12 baseline managed with `uv` and a committed `uv.lock`. Node active LTS with a committed
`package-lock.json`. Upper-bound major versions of numerically sensitive libraries (NumPy, SciPy, pandas) and
upgrade them deliberately with the regression suite.
**Evidence:** Phase 0 finding F-02/F-03 (pandas 3 broke a test on a clean install).
