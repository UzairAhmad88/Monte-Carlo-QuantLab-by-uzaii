# Phase 2, Step 2.1 — Readiness Assessment

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**
>
> This assessment prepares owner-review decisions without making or assuming approval of any unresolved item.

---

## 1. Repository & Governance Baseline Inspected

- **Branch / HEAD:** `main...origin/main` at `85f023bf62cd0fde330c4214e75976a00a4568dc` (parent: `0baa2a0d27cdd0f2c008981b44c04b6e44fa5b3d`).
- **Staged changes:** None.
- **Lockfile SHA-256 (verified unchanged):**
  - `uv.lock`: `337225499E24943891EF5BFCD4E5A190012BE0AF1F96754E3BCD768066CF526B`
  - `apps/web/package-lock.json`: `E0EEE951092C2E0C603D1372066F6EF7502256D937A939718167C0BAB80DB905`
- **All 5 Phase 2 gating ADRs:** `ADR-006`, `ADR-008`, `ADR-010`, `ADR-016`, `ADR-018` are **`Accepted` (`2026-12-22`)**.
- **Existing `quantlab.schemas`:**
  - `src/quantlab/schemas/instruments.py` (12 lines — single `Instrument` model with 8 fields).
  - `src/quantlab/schemas/__init__.py` (empty).
- **Existing `import-linter` contracts:** 11 contracts (including `schemas_is_leaf` and `unit_tests_isolation`).

---

## 2. Unresolved Owner Decisions (From `PHASE_2_OWNER_DECISIONS.md`)

None of the items below are decided by this document.

| # | Item | Blocks Step 2.1? | Blocks Later Step? | Exact Decision Required from Owner | Recommended Option & Rationale | Must Resolve Before Step 2.1? |
|---|---|---|---|---|---|---|
| **1** | `data_kind` → `(data_origin, temporal_class, is_synthetic)` compatibility with `ADR-003` | **Yes (design detail)** | Yes (Steps 2.3–2.7) | Approve one of: **(a) Recommended** — keep `ADR-003` text unchanged, persist only `(data_origin, temporal_class, is_synthetic)` with zero redundant `data_kind` column, and expose a read-only derived compatibility mapping (`"synthetic"` iff `is_synthetic=True`; otherwise expose `(data_origin, temporal_class)` explicitly — never inferring origin/freshness from `is_synthetic=False`); or **(b)** amend `ADR-003` via a superseding ADR to formally replace `data_kind`. | **Option (a)** — zero `data_kind` references exist in `src/`, `tests/`, or `apps/`; no contradictory persisted state; preserves `ADR-003` synthetic labelling strictly. *(Detailed mapping table in §2a below.)* | **Yes** — owner must approve (a) or (b) before Step 2.1 locks `Dataset`/`HistoricalTimeSeries`. |
| **2** | Default `max_staleness_hours` FX policy (`72h` weekday FX, `24h` crypto) | **No** | **Yes (Step 2.8)** | Confirm or adjust default query-time staleness policy values. | Confirm `72h` weekday FX / `24h` crypto as configurable policy defaults (per `PHASE_2_DATA_MODEL_SPECIFICATION.md §5`, `max_staleness_hours` is NOT on `FxRate` itself). | **No** — only needed for Step 2.8 FX query policy. |
| **3** | Git disposition of 4 outstanding Phase 1 closure docs | **No** | Process hygiene only | Decide whether to commit, archive, or keep uncommitted the 4 Phase 1 closure docs (`STEP_1_8_VALIDATION.md`, `STEP_1_8_IMPLEMENTATION_AUDIT.md`, `PHASE_1_FINAL_CLOSURE_AUDIT.md`, `PHASE_1_EXIT_CRITERIA.md`). | Commit them in a separate documentation commit (or explicitly leave uncommitted) before starting Phase 2 feature commits so Phase 2 diffs stay clean. | **No** (recommended before any Phase 2 commit, not a technical blocker for writing schemas). |
| **4** | Local PostgreSQL setup for Step 2.6 | **No** | **Yes (Step 2.6)** | Choose native PostgreSQL on Windows, Docker Desktop, or CI-only Postgres service container. | CI Postgres service container (mandatory) + native Postgres or Docker locally for faster iteration (`P2-R-08`). | **No** — Step 2.1 has zero DB dependencies. |
| **5** | Frontend test/lint tooling timing | **No** | **Yes (Phase 10)** | Confirm deferring Vitest + ESLint to Phase 10 vs. pulling earlier. | Keep deferred to Phase 10 to avoid expanding Phase 2 backend scope. | **No** |

---

## 2a. `data_kind` Compatibility Analysis (`ADR-003` & `docs/DATA_DICTIONARY.md`)

- **Codebase audit result:** `data_kind` has **0 occurrences** in `src/`, `tests/`, and `apps/`. All references are documentation-only (`docs/DECISIONS.md`, `docs/DATA_DICTIONARY.md`, `docs/market-data/CANONICAL_DATA_MODEL.md`, `docs/API_SPECIFICATION.md`, etc.).
- **Exact `ADR-003` wording (`docs/DECISIONS.md`):**
  > Real historical data with provenance for research; synthetic data for tests, demos and controlled learning.
  > Synthetic data is always labelled `data_kind = synthetic` and can never be shown as market data.
- **Legacy `data_kind` enum (`docs/DATA_DICTIONARY.md §1`):** `live`, `delayed`, `historical`, `synthetic`, `user_supplied`.

| Legacy `data_kind` | Existing Meaning | `data_origin` | `temporal_class` | `is_synthetic` | Lossless? | Ambiguity / Notes |
|---|---|---|---|---|---|---|
| `synthetic` | Generated/fixture data for tests, demos, controlled learning | `synthetic` | `not_applicable` | `True` | **Yes (1:1)** | Only fully lossless mapping; immutable per `ADR-003` / `ADR-018`. |
| `user_supplied` | User-uploaded CSV dataset | `user_csv` | **Unknown (must be supplied explicitly)** | `False` | **No** | Loses timeliness if defaulted to `historical` — a user CSV may be `historical`, `delayed`, or `live`. |
| `historical` | Real past market data | **Unknown (`provider_api` \| `licensed_vendor` \| `user_csv`)** | `historical` | `False` | **No** | Loses origin/licensing source; must never invent entitlement. |
| `delayed` | Real delayed market feed | **Unknown (`provider_api` \| `licensed_vendor` \| `user_csv`)** | `delayed` | `False` | **No** | Loses origin/licensing source. |
| `live` | Real live/real-time feed | **Unknown (`provider_api` \| `licensed_vendor` \| `user_csv`)** | `live` | `False` | **No** | Loses origin/licensing source. |

- **Key rule:** `is_synthetic = False` **never** identifies origin (`user_csv` vs `provider_api` vs `licensed_vendor`) or timeliness (`historical` vs `delayed` vs `live`).
- **Recommended backward-compatible strategy (pending owner approval):**
  1. Persist **only** `(data_origin, temporal_class, is_synthetic)` — no redundant `data_kind` database column.
  2. Keep `ADR-003` text untouched; expose a read-only derived label for `ADR-003`/legacy consumers: `"synthetic"` when `is_synthetic=True`; otherwise expose `(data_origin, temporal_class)` explicitly (legacy writes accepting only `data_kind` must be rejected with `422` unless `data_origin` and `temporal_class` are provided, except `synthetic` which maps unambiguously).
  3. Zero migration cost for existing code because no production code or DB tables use `data_kind` today.

---

## 3. Carried-Forward Security Items

| ID | Description | Relevance to Step 2.1 | Target Phase / Step | Notes |
|---|---|---|---|---|
| **SEC-F01** | Pass `_env_file=None` in isolated automated tests so local `.env` cannot contaminate tests | **Preserved** (`tests/unit/test_schemas.py` loads no env/settings at all) | Ongoing (Phase 2 test suite) | Verify no `.env` imports in `quantlab.schemas`. |
| **SEC-F02** | `TrustedHostMiddleware` strips port numbers; port enforcement must happen at ingress/reverse proxy | **Not in Step 2.1** | **Phase 15** | `API_BIND_HOST` (planned for Step 2.7) is a separate local-only loopback bind guard and does **NOT** satisfy `SEC-F02`. |
| **SEC-F03** | SQLAlchemy engine created at import time in `src/quantlab/api/db/session.py:13` | **Not in Step 2.1** (do not touch `session.py`) | **Step 2.6** | Refactor to lazy initialization and clean session lifecycle when DB models/repos are wired. |

---

## 4. Architecture Compliance Findings & Codebase Gaps

| Area | Status | Actual Codebase Finding / Gap |
|---|---|---|
| **ADR-006** (v1 instrument universe) | **Gap in existing code (Step 2.7)** | `src/quantlab/api/routes/instruments.py:7-17` unconditionally returns `AAPL` (`US`/`USD`) and `EURUSD` (`FX`/`USD`) alongside v1 instruments, has no `availability` field, and labels `XAUUSD` as `market="PROVIDER_DEPENDENT"` with no OTC-spot clarification. **Recommendation:** do NOT alter `routes/instruments.py` in Step 2.1; extend the `Instrument` schema backward-compatibly in Step 2.1 and align the route registry with `ADR-006` in Step 2.7. |
| **ADR-008** (licence-first policy) | Compliant for Step 2.1 | Step 2.1 models `licence_status`, `availability`, and `rights_attestation_*` cleanly without treating attestation as a commercial licence. No provider is enabled. |
| **ADR-010** (PostgreSQL storage) | Compliant (deferred to Step 2.6) | Step 2.1 creates pure Pydantic schemas only; zero ORM/DB coupling. |
| **ADR-016** (6-stage pipeline) | Compliant | Schemas separate raw `source_timestamp` from `ts_utc`, keep `volume_status` explicit, support quarantined/rejected outcomes without silent repair, and isolate `quantlab.engine`. |
| **ADR-018** (persistence classification) | Compliant | Immutable/append-only records (`Dataset`, `OhlcvObservation`, `DataQualityIssue`, `ProvenanceRecord`, `ValidationResult`) use `ConfigDict(frozen=True)`; DB-level triggers/grants are properly assigned to Step 2.6 (`P2-AC-01b`). |
| **Roadmap precision gap** | **Resolved technical design (pending owner sign-off)** | `PHASE_2_IMPLEMENTATION_ROADMAP.md` did not specify whether `high < low` belongs in schema vs. Step 2.5 validation service. **Proposed policy:** `OhlcvObservation` validates structural types, required fields, finiteness, and positive prices only so questionable raw observations stay representable; **Step 2.5 validation** detects `high < max(open, close, low)` / `low > min(open, close, high)`, records `DataQualityIssue`, quarantines/rejects per policy, and blocks `analytical_eligible=True`. Existing Phase 1 `src/quantlab/market_data/normalization/ohlcv.py:375-379` stays **unchanged**. |
| **Phase 1 `validate_ohlcv()`** | Compliant | `src/quantlab/market_data/normalization/ohlcv.py` remains strictly untouched. |
| **OHLCV `revision_of` FK** | Deferred to Step 2.6 | Cross-table/cross-parent `revision_of` integrity requires DB/service checks (`P2-AC-10`), not pure single-row Pydantic validation. |

---

## 5. Readiness Verdict

- **Technical readiness for Step 2.1:** **READY** (zero blocking technical defects, zero dependency changes needed, all 5 gating ADRs approved).
- **Governance readiness for Step 2.1:** **Pending two owner actions:**
  1. Confirm **Item 1** (`data_kind` compatibility approach with `ADR-003`) and the proposed `high < low` schema-vs-validation boundary clarification.
  2. Issue explicit **Step 2.1 implementation authorization**.
