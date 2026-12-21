# Non-Functional Requirements Audit

Validates `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md` (`PRD-NFR-001…025`) and
`docs/REQUIREMENTS.md §2` (`NFR-01…10`) against the five-point checklist this step requires: **(1)** a
measurable metric, **(2)** a measurement method, **(3)** an acceptable threshold, **(4)** a testing
environment, **(5)** a verification stage. No threshold is invented in this audit — every gap found is
recorded as a gap, not silently filled.

## 1. Completeness table

✅ = present and adequate; ⚠ = present but incomplete; ✗ = missing.

| ID | Category | Metric | Method | Threshold | Test environment | Verification stage | Notes |
|---|---|---|---|---|---|---|---|
| PRD-NFR-001 | Reliability | ✅ (100% coverage of a field) | ⚠ not named | ✅ (100%) | ✗ not named | ⚠ implied, not named | Should name: API contract tests, `docs/architecture/TESTING_AND_VALIDATION_ARCHITECTURE.md §1` row "Integration (adapters, DB, API)" |
| PRD-NFR-002 | Reliability | ✅ (status enum distinctness) | ⚠ "verified by test," not which test | ✅ (binary: never) | ✗ | ⚠ | Should cite `SIMULATION_EXECUTION_ARCHITECTURE.md §2`'s job-state model directly |
| PRD-NFR-003 | Reliability | ✅ (defect closed, binary) | ✅ (tracked via F-01) | ✅ | ✅ (`tests/unit`, per `DATA_QUALITY_SPECIFICATION.md §5`) | ✅ (regression test, pre/post) | Fully specified — the one NFR with every column complete |
| PRD-NFR-004 | Availability | ✗ no metric | ✗ | ✗ (explicitly "no figure committed") | ✗ | ✗ | **Correctly and explicitly marked "proposed — requires benchmarking"** — compliant with this task's instruction, not a defect |
| PRD-NFR-005 | Availability | ⚠ ("communicated, not silent") | ✗ | ✗ (no advance-notice period stated) | ✗ | ✗ | Gap: no specific notice period (e.g., "≥24h") — low severity, R1-stage only |
| PRD-NFR-006 | Performance | ✅ (p95 latency, cited from `docs/PRD.md §7`) | ✗ | ✅ (<2s, but explicitly provisional) | ✗ | ✗ (Phase 12) | Correctly labelled proposed; environment ("declared reference hardware") named in `docs/PRD.md §7` but not repeated here — minor cross-doc duplication risk, not a defect |
| PRD-NFR-007 | Performance | ⚠ (qualitative: "do not block the UI") | ✗ | ✗ | ✗ | ✗ (Phase 12) | Correctly proposed; no metric yet because none should exist yet |
| PRD-NFR-008 | Scalability | ✗ | ✗ | ✗ (explicitly no figure) | ✗ | ✅ (Phase 12) | Correctly proposed |
| PRD-NFR-009 | Scalability | N/A (a process rule, not a measurable target) | N/A | N/A | N/A | N/A | Appropriately qualitative — not every NFR needs a number |
| PRD-NFR-010 | Security | ✅ (binary: no exposure without auth) | ⚠ | ✅ | ✗ | ✅ (Phase 13 gate) | Should name: `docs/architecture/TESTING_AND_VALIDATION_ARCHITECTURE.md §1` "Security" tier (isolation tests) |
| PRD-NFR-011 | Security | ✅ (zero critical/high) | ✅ (`npm audit`/`pip-audit`) | ✅ | ✅ (CI) | ✅ (release checklist) | Fully specified |
| PRD-NFR-012 | Security | ✅ (binary: encrypted) | ✗ | ✅ | ✗ | ⚠ ("before any BYO-key feature ships") | V2-stage, acceptable to be light now |
| PRD-NFR-013 | Privacy | ✅ | ⚠ ("isolation tests") | ✅ | ✗ | ✅ (Phase 13) | Should cite the specific isolation test pattern in `SECURITY_ARCHITECTURE.md §4` |
| PRD-NFR-014 | Privacy | ✗ (no period) | ✗ | ✗ (explicitly open, owner/legal) | ✗ | ✗ | **Correctly flagged as an open owner/legal item**, not a documentation defect |
| PRD-NFR-015 | Maintainability | ⚠ (process rule) | ⚠ | N/A | N/A | ✅ (`docs/PROJECT_TRACKER.md`) | Adequate for a process NFR |
| PRD-NFR-016 | Maintainability | ⚠ | ⚠ | N/A | N/A | ✅ (release checklist item) | Adequate |
| PRD-NFR-017 | Accessibility | ✅ (WCAG 2.2 AA) | ✗ (not named here) | ✅ | ✗ | ✅ (Phase 10 gate) | Should cite: axe automated checks, `docs/architecture/FRONTEND_ARCHITECTURE.md §8` |
| PRD-NFR-018 | Reproducibility | ✅ (bit-identical) | ✅ (`TESTING_STRATEGY.md §4`) | ✅ (binary) | ✅ (`tests/mathematical`) | ✅ | Fully specified |
| PRD-NFR-019 | Reproducibility | ⚠ (qualitative: "sufficient to explain") | ✗ | ✗ (no explicit checklist of what "sufficient" means) | ✗ | ✗ | Gap — see GAP-018 below |
| PRD-NFR-020 | Numerical accuracy | ✅ | ✅ (`TESTING_STRATEGY.md §3.1`) | ✅ (≤1e-8 absolute) | ✅ (`tests/benchmarks`) | ✅ | Fully specified |
| PRD-NFR-021 | Numerical accuracy | ✅ | ✅ (`TESTING_STRATEGY.md §3.2`) | ✅ (k·SE, k=4) | ✅ (`tests/mathematical`) | ✅ | Fully specified — **and this is the policy FR-DV-02 contradicts (GAP-002)** |
| PRD-NFR-022 | Data quality | ✅ | ✅ | ✅ | ✅ (`tests/unit`, market-data) | ✅ | Fully specified |
| PRD-NFR-023 | Data quality | ✅ (binary label presence) | ✗ | ✅ | ✗ | ⚠ | Should cite: dataset-record check at ingestion (`CANONICAL_DATA_MODEL.md §5`) |
| PRD-NFR-024 | Observability | ✅ | ✗ | ✅ (100% attribution) | ✗ | ⚠ | Should cite: audit-log append-only test (`DATABASE_AND_PERSISTENCE_ARCHITECTURE.md §4`) |
| PRD-NFR-025 | Observability | ✗ | ✗ | ✗ (explicitly open) | ✗ | ✗ (Phase 13/15) | **Correctly proposed** |

## 2. Findings requiring a gap entry

| Finding | NFR(s) | Issue | Gap ID |
|---|---|---|---|
| Most "✅/⚠" threshold NFRs do not name a specific test tier or environment, even though one exists in `docs/architecture/TESTING_AND_VALIDATION_ARCHITECTURE.md §1` | PRD-NFR-001, 002, 010, 013, 017, 023, 024 | Minor traceability gap — the information exists elsewhere but is not cross-referenced from the NFR itself | GAP-018a |
| "Sufficient to explain the result to a third party" has no checklist of what fields make a manifest "sufficient" | PRD-NFR-019 | Under-specified acceptance condition | GAP-018 |
| PRD-NFR-005's "communicated, not silent" has no stated advance-notice period | PRD-NFR-005 | Minor, R1-stage only | GAP-019 (Low) |

**No invented threshold was found anywhere** — every NFR that should carry a number either has one with a
cited source (PRD-NFR-006/020/021, etc.) or is explicitly marked "(proposed — requires benchmarking)"
(PRD-NFR-004/006/007/008/025). This audit's own check (Task 4's central instruction) **passes**: the project's
existing NFR discipline is good; the gaps found are about missing *cross-references* to existing test
infrastructure, not missing or invented numbers.

## 3. Statistical accuracy and numerical correctness — focused review (explicit instruction)

PRD-NFR-020/021 are the two NFRs doing this work, and both are fully specified (metric, method, threshold,
environment, stage all present) — confirmed the project's strongest pair of NFRs. The one real issue found is
not in these two NFRs themselves but in their **enforcement**: engineering requirement `FR-DV-02`
(`docs/REQUIREMENTS.md`) sets a *different* numeric tolerance (3·SE) than the policy PRD-NFR-021 restates
(k=4·SE, from `docs/TESTING_STRATEGY.md §3.2`) — GAP-002, already raised in
`FUNCTIONAL_REQUIREMENTS_AUDIT.md §3`, re-flagged here because it is fundamentally an NFR-compliance issue: a
functional requirement's acceptance criterion silently overriding the project's own numerical-accuracy NFR.

## 4. Engineering-level NFRs (`docs/REQUIREMENTS.md §2`) — cross-check

All 10 (`NFR-01…10`) were checked against the product-layer NFRs for duplication or conflict: **none found** —
each engineering NFR is either a direct basis for a product NFR (e.g., `NFR-06` Performance ↔ `PRD-NFR-006`)
or a narrower engineering-only concern (`NFR-07` file-length heuristic) with no product-layer counterpart
needed. One engineering **functional** requirement was found with an unlabelled, uncaveated performance number
inconsistent with the discipline these NFRs establish: `FR-PL-02`'s "Requests never block > 1 s on compute" —
recorded as GAP-012 (cross-referenced from `FUNCTIONAL_REQUIREMENTS_AUDIT.md`, since it is technically a
functional requirement's acceptance criterion, not a listed NFR, but it is a performance-threshold compliance
issue in substance).
