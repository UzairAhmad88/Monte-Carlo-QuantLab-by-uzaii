# Phase 2 — Architecture Proposal (Revised)

| Field | Value |
|---|---|
| Status | **PROPOSED — PLANNING ONLY** |
| Revision | Correction round (2026-12-22) per independent architecture review |
| Existing architectural constraints | ADR-001 (modular monolith), ADR-002 (independent engine), ADR-007 (`src/quantlab/` Option B), ADR-014 (11 `import-linter` contracts) |
| Phase 2 gating ADRs | **Accepted:** `ADR-006`, `ADR-008`, `ADR-010`, `ADR-016`, `ADR-018` (`2026-12-22`). **Remaining Proposed gating ADRs:** None. |

---

## 1. End-to-End Market Data Pipeline (ADR-016 Accepted `2026-12-22`)

Approved six-stage architecture:
1. **Source Acquisition** — CSV uploads, synthetic data, or licensed providers (subject to `ADR-008`).
2. **Raw Ingestion** — preserve original payloads (where applicable), source metadata, source timestamps, source identity, and ingestion attribution without silent overwrites.
3. **Normalization** — convert into provider-independent canonical schemas; preserve `source_timestamp` separately from normalized timestamps; respect declared timezone, frequency, and bar-label conventions; no provider shapes leak into `quantlab.engine`.
4. **Data Quality Validation** — validate duplicates, missing values, ordering, timestamp integrity, and financial constraints; record outcomes/issues; **never silently repair** invalid/questionable observations; quarantine or reject per explicit policy.
5. **Persistence and Provenance** — approved PostgreSQL architecture (`ADR-010`); preserve dataset identity, source attribution, provenance, and validation history.
6. **Historical Retrieval for Analytics** — supply only analytically eligible observations to quantitative calculations; never expose quarantined/rejected rows as valid market data; preserve dataset identity and provenance.

```mermaid
flowchart LR
    CSV["CSV Upload<br/>(data_origin=user_csv)"] --> NORM["Normalization Service<br/>(ohlcv.py + daily date-only path)"]
    SYN["Synthetic Generator<br/>(is_synthetic=true, immutable)"] --> NORM
    EXT["Future Provider Adapters<br/>(Binance internal / licensed vendors)"] --> NORM
    NORM --> VAL["Validation & Quality Service<br/>(CRITICAL/HIGH/MEDIUM/LOW)"]
    VAL -->|"valid / quarantined / unconfirmed"| STORE["PostgreSQL Repositories<br/>(Immutable Dataset Versions)"]
    VAL -->|"rejected"| ERR["Structured Error / Report<br/>(never silent drop)"]
    STORE --> SVC["quantlab.api.services<br/>(eligibility & licence gate)"]
    SVC --> API["quantlab.api.routes<br/>(/api/v1/*)"]
    SVC --> ENG["quantlab.engine<br/>(analytical_eligible=true only)"]
```

*Note:* Per `ADR-007` Option B and `.importlinter`, all orchestration lives in `quantlab.api.services`, persistence in `quantlab.api.db`, adapters/normalization/validation in `quantlab.market_data`, and domain DTOs in `quantlab.schemas`. `quantlab.market_data` **never** writes directly to PostgreSQL or imports `quantlab.engine` or `quantlab.api`.

---

## 2. Package Placement Plan (ADR-007 Option B Compliant)

```text
src/quantlab/
  schemas/
    instruments.py          # Extend Instrument DTO (availability, precision, tick_size)
    market_data.py          # Proposed: Dataset, Bar, FxRate, QualityReport, ImportJob DTOs
  market_data/
    providers/
      base.py               # Extend MarketDataProvider contract + typed errors
      csv_adapter.py        # Proposed Step 2.3 (CSV ingestion parser/mapper)
      synthetic_adapter.py  # Proposed Step 2.4 (synthetic OHLCV fixture generator; numpy only)
    normalization/
      ohlcv.py              # Existing strict normalizer (UNCHANGED — rejects bare dates)
      daily.py              # Proposed Step 2.5 (separate daily date-only normalizer)
      service.py            # Proposed Step 2.5 (source_timestamp, metadata precedence, provenance)
      fx.py                 # Proposed Step 2.8 (FX rate normalization & validation)
    quality/
      rules.py              # Proposed Step 2.5 (severity-tiered checks & quarantine policy)
  api/
    db/
      session.py            # Refactor for lazy engine creation (SEC-F03)
      models.py             # Proposed Step 2.6 (SQLAlchemy ORM models)
      repositories/         # Proposed Step 2.6 (Instrument, Dataset, Bar, FX repos)
    services/
      market_data_service.py # Proposed Step 2.6/2.7 (ingestion, licence & eligibility gate)
      fx_service.py         # Proposed Step 2.8
    routes/
      instruments.py        # Back with repository instead of hard-coded list
      datasets.py           # Proposed Step 2.7
      fx.py                 # Proposed Step 2.8
```

---

## 3. Enforceable Local-Only Exposure Boundary (Proposed — Not Yet Implemented)

Because authentication/authorization is deferred to **Phase 13**, Phase 2 is **explicitly NOT suitable for external or multi-user exposure**. **`TRUSTED_HOSTS` only validates HTTP `Host` headers — it does NOT restrict the network interface on which the ASGI server listens.**

Proposed Step 2.7 binding control *(not yet implemented; separate from `SEC-F02`, which remains deferred to Phase 15 reverse-proxy/ingress port enforcement)*:
1. Authoritative setting **`API_BIND_HOST`**:
   - If **unset**, effective safe default is literal loopback IP **`127.0.0.1`**.
   - An **explicitly empty** (`""`) or **malformed** value is **rejected** (fail-fast).
   - Prefer literal loopback IP addresses (`127.0.0.1`, `::1`) rather than relying on arbitrary hostname resolution for `localhost`.
2. Supported server launcher/entrypoint (proposed `quantlab.api.serve`) reads and validates `API_BIND_HOST` **before** starting Uvicorn:
   - Accepts literal loopback IP addresses (`127.0.0.1`, `::1`) in local MVP mode.
   - Refuses startup on non-loopback bind addresses (e.g., `0.0.0.0`, `::`) or explicitly empty/malformed values whenever authentication middleware is absent (including `APP_ENV=production`).
3. **Honest bypass limitation:** Launching `uvicorn quantlab.api.main:app --host 0.0.0.0` directly or via an external process manager (gunicorn/systemd/Kubernetes) controls the listening socket **outside** the application and bypasses the launcher guard. In any such environment, deployment-level network controls (bind to loopback/private interface, firewall, ingress/auth proxy) are **mandatory**.

---

## 4. Infrastructure Decisions (Minimalist, No Premature Tech)

- **PostgreSQL 16** (ADR-010 Accepted `2026-12-22`): Plain relational tables, immutable `Dataset` versions (`parent_dataset_id` + `UNIQUE(dataset_id, ts_utc)`), no TimescaleDB.
- **No Redis / Celery** in Phase 2.
- **Lazy SQLAlchemy engine (`SEC-F03`):** Replace import-time `engine = create_engine(...)` with lazy `get_engine()` / `get_session()` lifecycle in Step 2.6.
