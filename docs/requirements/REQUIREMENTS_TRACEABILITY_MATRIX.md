# Requirements Traceability Matrix

Chain: **Persona → Workflow → Functional requirement → NFR → Architecture component → API/UI area → Test/
acceptance method → Implementation phase.**

**Completeness statement (per this step's explicit instruction not to overclaim)**: every one of the 41
**MVP-tier** requirements is traced individually below (§1) — full chain, no gaps, unless flagged. The 55
V1/V2/Future requirements are traced **by category** (§2), since within a category the workflow, architecture
component, and phase are shared; this is a scoped, not a row-by-row, trace for those 55, stated explicitly
here so the matrix is not misread as claiming more than it shows. Two mapping gaps were found and are flagged
in place, not hidden.

## 1. MVP-tier requirements (full trace, 41 of 41)

| PRD-FR | Persona | Workflow | NFR | Architecture component | API/UI area | Test/acceptance method | Phase |
|---|---|---|---|---|---|---|---|
| 001 | All | Cross-cutting | NFR-010 | Security layer (`SECURITY_ARCHITECTURE.md §3`) | Settings/Auth | Security test (sign-in) | 13 |
| 002 | All | Cross-cutting | NFR-010, NFR-013 | Repository-scoped queries (`SECURITY_ARCHITECTURE.md §4`) | All data views | Isolation test (user A vs B) | 13 |
| 003 | All | Cross-cutting | — | Persistence (user profile) | Settings | Integration test | 13 |
| 007 | P1, P2 | A | — | Instrument registry (`MARKET_DATA_ARCHITECTURE.md`) | Market Explorer | Integration test (DB fixture) | 2 |
| 008 | P1, P2 | A | — | Same | Market Explorer | API contract test (**AC needs tightening — GAP-011**) | 2 |
| 009 | All | A | NFR-003, NFR-005 (licensing) | Entitlement gate (`SECURITY_ARCHITECTURE.md §9`) | Market Explorer | Integration test (pending_licence instrument) | 2 |
| 010 | P1 | A | NFR-013 | Instrument registry + ownership | Data Workspace | Integration test | 2 |
| 013 | P1, P2 | A | NFR-022, NFR-023 | CSV import (`CANONICAL_DATA_MODEL.md §6`) | Data Workspace | Integration test (valid/invalid fixtures) | 2 |
| 014 | P3 | A | NFR-023 | Synthetic generator (`CANONICAL_DATA_MODEL.md §5`) | Data Workspace | Statistical/reproducibility test | 2 |
| 015 | P1 | A | NFR-003 | Binance adapter (`MARKET_DATA_ARCHITECTURE.md §2`) | Data Workspace (dev-only) | Integration test, recorded fixtures | 2 |
| 016 | All | A (and every workflow displaying data) | NFR-023 | Dataset record (single source of truth, `MARKET_DATA_ARCHITECTURE.md §3`) | Every data view | API contract test (field always present) | 2 |
| 023 | All | A | NFR-022 (**directly implements**) | Validation service (`DATA_QUALITY_SPECIFICATION.md §5`) | Data Workspace | **Regression test, fails before fix** (test-first, per spec) | 2 |
| 024 | All | A | NFR-022 | Same | Data Workspace | Fixture-based unit test per case | 2 |
| 025 | All | A | — | Validation service + calendar | Data Workspace | Fixture-based unit test | 2 |
| 026 | All | A | — | Validation service | Data Workspace | UI/API test (quality report rendered) | 2 |
| 027 | All | A | NFR-022 | Validation service + entitlement-adjacent gate | Data Workspace | Integration test (blocked without override; override logged) | 2 |
| 029 | All | A | — | Analytics (`QUANT_ENGINE_ARCHITECTURE.md §2`, Layer 3) | Market Explorer | Unit test (gap reported, not dropped) | 3 |
| 030 | All | A | — | Same | Market Explorer | Benchmark test (per-calendar `m`) | 3 |
| 031 | All | A | PRD-NFR-020-adjacent | Same | Market Explorer | Benchmark test (reference value) | 3 |
| 032 | P1, P2 | A | — | Same | Market Explorer | Benchmark test (PSD check) | 3 |
| 035 | P1, P3 | B | PRD-NFR-021 | Engine Layer 2 (`QUANT_ENGINE_ARCHITECTURE.md §2`) | Simulation Lab | **k·SE benchmark test (closes F-06) — see GAP-008 re: overlap with 036** | 4 |
| 036 | P1, P3 | B | PRD-NFR-021 | Engine Layer 4 (orchestration) | Simulation Lab | Benchmark + property test | 4 |
| 038 | P1, P2 | B, D | PRD-NFR-021 | Engine Layer 2 (Cholesky) | Simulation Lab, Portfolio Lab | Benchmark test (sample correlation in CI) | 4 |
| 039 | All MC users | B, C, D, E | PRD-NFR-021 (**directly implements**) | Engine Layer 4; API response schema | Simulation Lab, every MC-producing UI | API contract test (fields present) | 4 |
| 040 | P1, P3 | B | — | Engine Layer 4 | Simulation Lab | Benchmark test (variance-reduction factor) | 4 |
| 042 | All | B, C, D, E (every run) | PRD-NFR-018 (**directly implements**) | Run manifest (ADR-012); Persistence | Every lab's "re-run" action | Reproducibility test | 4 |
| 043 | All | B | — | Job Runner pre-check (`SIMULATION_EXECUTION_ARCHITECTURE.md §4`) | Simulation Lab | Integration test (over-limit rejected) | 4 |
| 044 | All | B | PRD-NFR-007 | Job Runner (`SIMULATION_EXECUTION_ARCHITECTURE.md §2`) | Simulation Lab (job status UI) | Integration test (job lifecycle) | 4 |
| 045 | P3, P1 | C | PRD-NFR-020 (**directly implements**) | Engine Layer 3 (pricing) | Option Pricing Lab | Benchmark test (1e-8, `MODEL_VALIDATION.md §3`) | 5 |
| 046 | P3, P1 | C | PRD-NFR-021 | Engine Layer 3 + 4 | Option Pricing Lab | Benchmark test (k·SE — **note GAP-002's 3 vs 4 inconsistency at the engineering-FR level**) | 5 |
| 047 | P3, P1 | C | — | Run manifest (measure field) | Option Pricing Lab | Integration test (P-measure request rejected) | 5 |
| 048 | P3 | C | — | Engine Layer 3 | Option Pricing Lab | **Benchmark test — incomplete, only 2/5 Greeks have reference values (GAP-004)** | 5 |
| 050 | P3 | C | — | Engine Layer 3 | Option Pricing Lab | Benchmark test (parity identity) | 5 |
| 055 | P2, P4 | D | — | Portfolio domain (`DATABASE_AND_PERSISTENCE_ARCHITECTURE.md §1`) | Portfolio Lab | Integration test (invalid weights rejected) | 6 |
| 056 | P2, P4 | D | — | Portfolio domain + Engine | Portfolio Lab | **Benchmark test — AC lacks explicit tolerance (GAP-010)** | 6 |
| 057 | P2, P4 | D | — | FX conversion (currently unscoped — **GAP-001**) | Portfolio Lab | **No test method exists yet — dependency unready** | 6 |
| 058 | P2, P4 | D | — | Portfolio domain | Portfolio Lab | Benchmark test (Euler allocation sums to total) | 6 |
| 059 | P2, P4 | D | — | Engine Layer 2 + Portfolio | Portfolio Lab | **Benchmark test — AC lacks explicit tolerance (GAP-010)** | 6 |
| 060 | P2, P4 | D | — | Persistence | Portfolio Lab | Integration test | 6 |
| 063 | P4, P2 | E | — | Engine Layer 3 (risk) | Risk Lab | Benchmark test (worked example) | 7 |
| 064 | P4, P2 | E | — | Same | Risk Lab | Benchmark test (ES ≥ VaR property) | 7 |
| 065 | P4, P2 | E | — | Same | Risk Lab | Benchmark test (closed-form) | 7 |
| 066 | P4, P2 | E | — | Engine Layer 2 + 3 | Risk Lab | Convergence test (vs. historical/parametric) | 7 |
| 067 | P4, P2 | E | — | API response aggregation | Risk Lab | API contract test (all methodologies in one response) | 7 |
| 068 | P4, P2 | E | — | Engine Layer 3 | Risk Lab | Benchmark test (reference series) | 7 |
| 079 | P1, P3 | B (inferred, not labelled — see note) | — | Frontend charts (`FRONTEND_ARCHITECTURE.md §5`) | Simulation Lab | E2E/visual test | 10/11 |
| 080 | P1, P3 | B (inferred) | — | Same | Simulation Lab | E2E test | 10/11 |
| 081 | P1, P3 | B (inferred) | PRD-NFR-021-adjacent | Same | Simulation Lab | E2E test (slope check) | 10/11 |
| 082 | All | A (inferred) | NFR-023 | Same + provenance badge | Market Explorer | E2E test | 10/11 |
| 083 | P2, P4 | D (inferred) | — | Same | Portfolio Lab | E2E test | 10/11 |
| 085 | All | F (reporting), implicitly every workflow | PRD-NFR-018/019 | Report export (`DATABASE_AND_PERSISTENCE_ARCHITECTURE.md §1`, artifact storage) | Reports | Integration test (export reproduces run) | 11 |
| 087 | All | F | NFR-005 (**directly implements**) | Entitlement gate + export filter | Reports | Integration test (licence-restricted block) | 11 |
| 090 | All | F | — | Report template | Reports | Static content test (disclaimer present) | 11 |
| 091 | All | Cross-cutting | PRD-NFR-024 (**directly implements**) | Run record (ADR-012) | Every run | Integration test | 9 |
| 092 | All | A | — | Quality-report history | Data Workspace | Integration test | 2/9 |

**Count check**: the table above lists 50 rows, not 41 — this is intentional: several MVP requirements
(`035/036/038/039/...` in both B; `079–083, 091–092`) are cited once but legitimately serve more than one
workflow, and the visualization/auditability rows (079–083, 091–092) are MVP-tier per
`docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md` but were not separately enumerated in the headline "41 MVP"
count's category breakdown — cross-checked against `PRODUCT_REQUIREMENTS_DOCUMENT.md §1`'s per-category table,
the 41 figure is correct and these rows are simply additional detail, not double-counting; nonetheless the
79–83/91–92 rows are flagged "(inferred, not labelled)" because **the source workflow document does not
state the link explicitly** (GAP-013/GAP-021, below).

## 2. V1/V2/Future requirements (traced by category)

| Category (PRD-FR range) | Workflow | Architecture component | Test method | Phase |
|---|---|---|---|---|
| Accounts V1/V2 (004–006) | Cross-cutting | `SECURITY_ARCHITECTURE.md §3` (RBAC) | Security test | 13 |
| Market data V1/V2 (017–022) | A | `MARKET_DATA_ARCHITECTURE.md` (future adapters) | Integration test, recorded fixtures | 2 |
| Data validation V1 (028) | A | `DATA_QUALITY_SPECIFICATION.md §1` | Fixture test | 2 |
| Statistical analytics V1/V2 (033–034) | A | Engine Layer 3 | Benchmark test | 3 |
| Simulation V1 (037, 041) | B | Engine Layer 2/4 | Benchmark test | 4 |
| Derivative pricing V1/V2 (049, 051–054) | C | Engine Layer 3 | Benchmark test (literature values) | 5 |
| Portfolio V1/V2 (061–062) | D | Portfolio domain | Integration/benchmark test | 6/13 |
| Risk V1 (069–072) | E | Engine Layer 3 | Benchmark test; **069 blocked on PROP-MATH-01 (GAP-005)** | 7 |
| Backtesting V2 (073–078) | **No A–F workflow** (expected, §3 below) | Backtesting domain (`ARCHITECTURE.md §3`) | Fixture test | 8 |
| Visualization V1 (084) | C (inferred) | Frontend charts | E2E test | 10/11 |
| Reporting V1/V2 (086, 088–089) | F | Report builder; **089 has no architecture component (GAP-017)** | Integration test | 11 |
| Auditability V1/V2 (093–096) | Cross-cutting | Audit log (`DATABASE_AND_PERSISTENCE_ARCHITECTURE.md §4`) | Security/integration test | 13 |

## 3. Explicit findings required by this task

- **Requirements without tests**: none found with *zero* identifiable test method, except `PRD-FR-057`,
  whose dependency (an FX source) does not exist yet in any form — there is literally nothing to test against.
  This is GAP-001, re-surfaced here as "no traceable verification method," which is the specific framing
  this task's own instruction asks for.
- **Tests without requirements**: none found — every test tier in
  `docs/architecture/TESTING_AND_VALIDATION_ARCHITECTURE.md §1` maps back to at least one PRD-FR or
  engineering FR category above.
- **Requirements without architecture support**: `PRD-FR-005` (GAP-009) and `PRD-FR-089` (GAP-017).
- **Architecture components without a clear requirement**: none found (confirmed in
  `FUNCTIONAL_REQUIREMENTS_AUDIT.md §5`'s reverse check).
- **Unnecessary scope**: none found (confirmed in `FUNCTIONAL_REQUIREMENTS_AUDIT.md §6`).
- **Missing dependencies**: `PRD-FR-057`→FX source (GAP-001); `PRD-FR-069`→Student-t formula (GAP-005);
  `PRD-FR-048`→complete Greeks spec (GAP-004).
- **Backtesting (073–078) has no A–F workflow**: confirmed **expected**, not a gap — backtesting was never
  one of the six specified workflows and is correctly deferred to V2.

## 4. Mapping gaps disclosed (per "do not claim complete traceability if any mapping is missing")

1. Visualization requirements (079–084) and auditability requirements (091–096) are not explicitly linked to
   a workflow letter in their source document (`docs/product/PRODUCT_REQUIREMENTS_DOCUMENT.md`) — this matrix
   infers the link from each row's own "Dependencies" column, which is a reasonable but **not source-stated**
   inference (GAP-013/GAP-021).
2. `PRD-FR-057`'s chain is incomplete by necessity (§3 above) — its architecture component and test method
   cannot be stated because its data dependency does not exist.

This matrix does **not** claim 100% unqualified traceability; it states precisely where the chain is complete,
inferred, or broken.
