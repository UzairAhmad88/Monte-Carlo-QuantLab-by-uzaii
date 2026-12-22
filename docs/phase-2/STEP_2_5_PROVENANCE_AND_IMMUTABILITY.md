# Phase 2, Step 2.5 — Provenance & Immutability

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

- **Preserved unchanged (`ADR-018`):** original raw cell strings, verbatim `source_timestamp`, `source_row_number`, provider identity, dataset identity, `source_metadata`, `normalization_version`, `validator_version`, and all `DataQualityIssue` records.
- **Frozen in-memory DTOs:** `OhlcvObservation`, `ValidationResult`, `DataQualityIssue`, `HistoricalTimeSeries`, and proposed `NormalizationAndValidationReport` all use `ConfigDict(frozen=True)`.
- **No in-place correction:** Corrections create a new dataset version (`parent_dataset_id`, `version_number + 1`) or append a new `ValidationResult`.
- **Database enforcement deferred to Step 2.6:** PostgreSQL triggers, revoked `UPDATE`/`DELETE` grants, and Alembic migrations are strictly Step 2.6 scope (`ADR-010`).
