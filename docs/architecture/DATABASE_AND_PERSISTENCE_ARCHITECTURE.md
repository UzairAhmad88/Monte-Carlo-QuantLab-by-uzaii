# Database and Persistence Architecture

No migration, table, or model is created by this document — a classification and relationship review only,
extending ADR-010 (`docs/DECISIONS.md`) and `docs/DATA_DICTIONARY.md`/`docs/market-data/CANONICAL_DATA_MODEL.md`.

## 1. Storage classification (Task E)

| Entity group | Classification | Reason |
|---|---|---|
| Users, accounts, roles | Relational (PostgreSQL) | Small, highly relational, needs ACID transactions for auth |
| Instruments, calendars, provider metadata | Relational | Small reference data, read-heavy, relationally linked to datasets |
| Datasets (provenance records) | Relational | One row per dataset version; linked to instruments, providers, licences |
| OHLCV observations (bars) | Relational, **not time-series-store**, at current scale | Daily bars for ~7 initial instruments over, at most, a few decades is a few tens of thousands of rows — well within plain PostgreSQL's comfortable range with a `(dataset_id, ts_utc)` index; no measured workload justifies TimescaleDB yet (§2) |
| Simulation configurations / specs | Structured JSON column on the run record | Parameters vary by model (GBM vs. correlated multi-asset vs. option contract terms) — a rigid relational schema per model type would churn with every new model; a JSON column validated against a versioned Pydantic schema at the API boundary gets type safety without a migration per new model |
| Simulation runs (manifest + summary stats) | Relational row (summary fields: mean, SE, CI, N, seed, model_name/version, timestamps) + JSON column (full parameter set) | Summary stats need to be queryable/sortable (e.g., "list my recent runs"); full parameters do not |
| Random seeds / `SeedSequence` entropy | Part of the run record (relational field or JSON) | Small, always needed alongside the run it reproduces — never stored separately from its run |
| Full path arrays / large simulation outputs | **Versioned artifact file** (Parquet/NPZ), addressed by content hash, referenced by the run record | Confirmed consistent with `docs/ARCHITECTURE.md §5`; large numeric arrays in relational rows would bloat the database and hurt every unrelated query's performance |
| Pricing results (option price, Greeks) | Relational row (small, fixed-shape) | Fixed, small set of numeric fields — no reason to treat as JSON or artifact |
| Portfolio configurations | Relational (portfolio, position rows) + JSON for any flexible metadata | Positions are naturally relational (one row per instrument-in-portfolio) |
| Risk results (VaR/ES/drawdown/scenario outputs) | Relational row for scalar results; JSON or artifact for a full scenario grid | Same reasoning as simulation runs |
| Reports/exports | Artifact file (the rendered PDF/CSV/JSON) + a relational metadata row (who, when, which run, licence-filter outcome) | The report *is* a file; its metadata is what needs to be queried |
| Audit events | Relational, append-only table | Needs to be queryable by user/time/action; append-only is a database-level constraint (no UPDATE/DELETE grant on this table), not merely an application convention |

## 2. PostgreSQL vs. TimescaleDB — evaluated, not assumed

**Recommendation: plain PostgreSQL now; TimescaleDB only if Phase 12 benchmarking shows a concrete need.**
Reasoning, concretely re-examined rather than merely citing ADR-010's prior conclusion:
- TimescaleDB's core benefit (hypertables: automatic time-partitioning, compression, and continuous
  aggregates for *very* high-volume time-series ingestion) solves a problem this project does not have at v1
  scale: daily bars for PSX/XAUUSD/crypto are, at most, a few tens of thousands of rows total across the
  entire v1 universe's history — not the millions-of-rows-per-day regime TimescaleDB is built for.
- Adding TimescaleDB now would be exactly the "unnecessary technology, introduced without a documented reason"
  the master brief and this step's instructions warn against — there is no current reason, only a
  **future-possible** one (if intraday/tick-level data is added, per `docs/product/MVP_SCOPE.md`'s "Future"
  tier, or if usage grows well beyond MVP).
- This review therefore **confirms ADR-010's deferred evaluation is correct**, and sets the concrete trigger:
  intraday-frequency data becoming a real requirement, or a measured query-performance problem on the plain
  OHLCV table that an index cannot fix.

## 3. Data persistence relationship overview (Diagram 6)

```mermaid
erDiagram
    USER ||--o{ DATASET : uploads
    USER ||--o{ SIMULATION_RUN : owns
    USER ||--o{ PORTFOLIO : owns
    USER ||--o{ AUDIT_EVENT : generates

    INSTRUMENT ||--o{ DATASET : "has versions of"
    PROVIDER ||--o{ DATASET : sources
    LICENCE ||--o{ DATASET : governs
    DATASET ||--o{ OHLCV_BAR : contains
    DATASET ||--o{ QUALITY_REPORT : "has"

    SIMULATION_RUN ||--|| SIMULATION_SPEC : "configured by (JSON)"
    SIMULATION_RUN ||--o| ARTIFACT_FILE : "may reference (large arrays)"
    SIMULATION_RUN ||--o{ SIMULATION_RUN : "re-run of (parent_run_id)"

    PRICING_RESULT }o--|| SIMULATION_RUN : "may derive from"
    PRICING_RESULT }o--|| INSTRUMENT : prices

    PORTFOLIO ||--o{ POSITION : contains
    POSITION }o--|| INSTRUMENT : references
    PORTFOLIO ||--o{ RISK_RESULT : "has"
    RISK_RESULT }o--o| SIMULATION_RUN : "may derive from"

    REPORT }o--|| SIMULATION_RUN : exports
    REPORT }o--o| RISK_RESULT : exports
    REPORT ||--|| ARTIFACT_FILE : "rendered as"

    USER {
        uuid id
        string role
    }
    INSTRUMENT {
        uuid id
        string symbol
        string asset_class
        string quote_currency
        string availability
    }
    DATASET {
        uuid id
        string data_kind
        string validation_status
        uuid licence_id
        timestamptz retrieved_at
    }
    OHLCV_BAR {
        uuid dataset_id
        timestamptz ts_utc
        numeric open
        numeric high
        numeric low
        numeric close
        numeric volume
    }
    SIMULATION_RUN {
        uuid id
        uuid parent_run_id
        string model_name
        string model_version
        string measure
        string status
        jsonb seed_entropy
    }
    SIMULATION_SPEC {
        jsonb parameters
    }
    ARTIFACT_FILE {
        string content_hash
        string kind
    }
```

**Current implementation state**: none of these entities exist as code (confirmed, Step 0.1 audit: `db/
session.py` has no models at all). This is the proposed relational shape, not a description of an existing
schema.

## 4. Why an append-only audit table, specifically

Called out separately from the general classification (§1) because it has a distinct **database-level**
requirement, not only an application-level one: the audit table's write path should use a database role with
no `UPDATE`/`DELETE` grant, so "append-only" is enforced by the database itself, not merely by the application
code choosing not to update it — directly supporting
`docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md PRD-FR-093` ("Audit log entries cannot be edited or deleted
through normal application use").
