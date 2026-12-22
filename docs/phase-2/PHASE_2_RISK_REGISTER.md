# Phase 2 — Market Data Risk Register (Revised)

| Field | Value |
|---|---|
| Status | **PROPOSED — COMPLEMENTS `docs/RISK_REGISTER.md` (R-01…R-22)** |
| Revision | Correction round (2026-12-22) |

> **Reference note:** Existing `docs/RISK_REGISTER.md` has **no dedicated out-of-order quarantine risk ID**; closest existing references are `R-07` (score `16`) and `R-08` (score `12`). `DATA_QUALITY_SPECIFICATION.md §2` classifies out-of-order timestamps as **`HIGH`** severity → **`data_status = quarantined`**.

| ID | Risk | Severity | Existing Ref | Mitigation in Phase 2 |
|---|---|---|---|---|
| `P2-R-01` | Unlicensed PSX / XAUUSD / LBMA data displayed or redistributed; rights attestation mistaken for commercial licence | Critical | `R-01`, `R-02`, `R-03` | MVP limited to user CSV (with structured attestation provenance) + synthetic; Binance internal-only; licence gate enforced in `api.services` |
| `P2-R-02` | Known timezone mistaken for confirmed daily-bar convention (corrupting cross-market alignment) | High | `R-07` | Separate `source_timezone` from `bar_convention_status`; unconfirmed conventions store `ts_utc=NULL` and `analytical_eligible=False` |
| `P2-R-03` | Silent re-sorting hides unstable/unreliable vendor feeds | High | *(mapped to `DATA_QUALITY_SPECIFICATION.md §2 HIGH`)* | Never silently sort; flag `OUT_OF_ORDER_TIMESTAMP`, quarantine, block analytical use |
| `P2-R-04` | Pandas coercion collapses declared-null vs missing-upstream volume | Medium | `DATA_QUALITY_SPECIFICATION.md §5` | Store explicit `volume_status` alongside nullable `volume` |
| `P2-R-05` | Silent FX inversion or stale PKR/USD rate distorts portfolio valuation | High | `R-22`, ADR-004 | Explicit `rate = quote / base`, `allow_invert=False`, query-time `max_staleness_hours`, backward-only `as_of` |
| `P2-R-06` | Unauthenticated Phase 2 API accidentally exposed externally (`TRUSTED_HOSTS` validates `Host` header only; `SEC-F02` port enforcement remains deferred to Phase 15) | High | Phase 13 / Phase 15 dependency | Proposed `API_BIND_HOST` (unset → `127.0.0.1`; empty/malformed rejected; literal loopback `127.0.0.1`/`::1` preferred; non-loopback refused without auth) validated by launcher; direct `uvicorn --host 0.0.0.0` bypass documented as requiring deployment-level network controls |
| `P2-R-07` | Unbounded CSV upload or synthetic bar count causes memory exhaustion | Medium | `R-10` | Default 10 MB / 100k row upload cap + bounded `n_bars` |
| `P2-R-08` | Local Docker/PostgreSQL unavailable on developer Windows host | Medium | `R-18` | GitHub Actions Postgres service container + optional native Postgres for local integration testing |
| `P2-R-09` | Import-time SQLAlchemy engine creation contaminates tests (`SEC-F03`) | Low | `SEC-F03` | Refactor `session.py` to lazy initialization in Step 2.6 |
| `P2-R-10` | `.env` contamination of automated tests (`SEC-F01`) | Low | `SEC-F01` | Continue passing `_env_file=None` in test fixtures |
| `P2-R-11` | Unused `plotly.js` advisories & missing frontend test/lint tooling | Low | `R-19`, Step 1.7 | Deferred to frontend cleanup / Phase 10 |
