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
| 006 | v1 instrument universe | **Accepted** | 2026-12-22 |
| 007 | Single `quantlab` namespace with `src/` layout | **Accepted** | 2026-12-21 |
| 008 | Market-data licensing posture and sourcing strategy | **Accepted** | 2026-12-22 |
| 009 | `JobRunner` abstraction; defer Celery | Proposed | 2026-12-20 |
| 010 | PostgreSQL first; TimescaleDB evaluated in Phase 12 | **Accepted** | 2026-12-22 |
| 011 | Charting library: Apache ECharts | Proposed | 2026-12-20 |
| 012 | Immutable run records + reproducibility manifest | Proposed | 2026-12-20 |
| 013 | Dependency locking; Python 3.12 / Node LTS baseline | Proposed | 2026-12-20 |
| 014 | Mechanical enforcement of module dependency direction (full text in `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md`) | **Accepted with Conditions** | 2026-12-21 |
| 016 | Market-data pipeline stage separation — 6 stages (full text in `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md`) | **Accepted** | 2026-12-22 |
| 018 | Persistence classification per entity group (full text in `docs/architecture/ARCHITECTURAL_DECISION_REGISTER.md`) | **Accepted** | 2026-12-22 |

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

### ADR-006 — v1 instrument universe (Accepted 2026-12-22)
**Context:** The scaffold README lists AAPL, MSFT, NVDA, XAGUSD and EURUSD in addition to the master brief's
universe. Each extra market adds a calendar, a provider and a licence.
**Decision (owner-approved 2026-12-22):**
- **PSX equities:** `PSO`, `HBL`, `OGDC`, `MEBL`.
- **Gold:** `XAUUSD` — vendor-provided OTC spot data only. It **must not** be represented as LBMA Gold Price.
- **Crypto:** `BTCUSDT` and `ETHUSDT` (`USDT` remains distinct from `USD` per ADR-004).
- The instrument registry stays extensible; other symbols (`AAPL`, `MSFT`, `NVDA`, `XAGUSD`, `EURUSD`, etc.) may be registered only as future/disabled instruments and are excluded from v1 scope.
**Exclusions & boundaries:**
- **ADR-008 was subsequently accepted separately on 2026-12-22** *(this ADR-006 decision itself did not approve ADR-008)*.
- No commercial market-data redistribution rights are granted by this decision.
- No data provider is selected or approved by this decision.
- No LBMA Gold Price integration is authorized.
**Consequences:** Smaller v1 licensing surface; three calendars to support (PSX, OTC 24×5, crypto 24×7). Future instruments are added via registry extension and separate ADR/licensing review without redesigning core schemas.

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

### ADR-008 — Market-data licensing posture (Accepted 2026-12-22)
**Decision (owner-approved 2026-12-22) — conservative, licence-first market-data policy:**
1. **User-uploaded CSV:** permitted for production use, subject to the user's rights to provide the data and normal validation.
2. **Synthetic data:** permitted for production use, always clearly identified as synthetic.
3. **Binance API:** internal development and testing only until written confirmation of appropriate commercial rights.
4. **PSX:** only through an authorized provider with appropriate commercial rights. Scraping the PSX Data Portal is not used in the product.
5. **XAUUSD:** vendor-provided OTC spot data with appropriate commercial usage rights. It **must not** be represented as LBMA Gold Price.
6. **LBMA Gold Price:** no integration without the required licence.
7. **FX/PKR:** user-uploaded FX CSV initially.

**Additional mandatory safeguards:**
- No unlicensed redistribution of raw market data.
- API access alone does **not** establish commercial display or redistribution rights.
- Derived analytics, charts, reports, and exports must comply with the underlying provider's licence.
- Preserve source, entitlement, and licensing provenance.
- Restrict production use of datasets/providers whose commercial rights are unconfirmed.
- Verify applicable rights before enabling a provider for production use.

**Exclusions & boundaries:**
- Does **not** select or approve any specific vendor.
- Does **not** grant redistribution rights.
- Does **not** establish that any current provider contract is commercially sufficient.
**Consequences:** External launch retains a legal/commercial dependency on the critical path (`RISK R-01`, `R-02`, `R-03`, `R-22`).

### ADR-009 — Job execution (Proposed)
**Decision:** Define a `JobRunner` protocol (`submit`, `status`, `cancel`, `result`) with resource limits. Phase 4
ships an in-process `ProcessPoolExecutor` runner with persisted job state. A Celery + Redis runner (Linux
containers) is added when concurrent multi-user load is measured (Phase 9/12).
**Why:** Celery does not officially support Windows workers, and the owner develops on Windows without Docker today.

### ADR-010 — PostgreSQL storage architecture (Accepted 2026-12-22)
**Decision (owner-approved 2026-12-22):**
1. **PostgreSQL** is the authoritative initial persistence layer.
2. Use **standard PostgreSQL tables and indexes** initially (large simulation arrays continue to target content-hashed Parquet/NPZ artifact files outside relational rows).
3. Use **SQLAlchemy 2.x** for persistence.
4. Use **Alembic** for version-controlled database migrations.
5. Use **PostgreSQL constraints, triggers, and permissions** for data integrity and immutable audit records.
6. Keep database access strictly behind **repository and service boundaries**.
7. Quantitative calculation modules (`quantlab.engine`) **must not** directly depend on SQLAlchemy or database-specific models.
8. **TimescaleDB is deferred.** It is not a mandatory dependency and may be evaluated later (e.g., Phase 12) if workload benchmarks justify its introduction.
**Rationale:** At v1 scale (daily bars across the ADR-006 universe), standard PostgreSQL with proper indexing handles tens of thousands of rows reliably without extra operational complexity.
**Consequences:** Avoids premature time-series-database operations; enforces clean repository/service separation and database-level immutability. This is an architecture decision, not implementation authorization *(ADR-016 and ADR-018 were subsequently accepted separately on 2026-12-22)*.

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
