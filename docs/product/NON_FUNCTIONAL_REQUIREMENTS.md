# Non-Functional Requirements — Product Layer

Product-level NFRs, identified `PRD-NFR-xxx`. These complement, and do not duplicate, the engineering-level
NFRs already in `docs/REQUIREMENTS.md §2` (`NFR-01…10`) and the tolerance policy in
`docs/TESTING_STRATEGY.md §3`. Where a target depends on workload not yet measured, it is marked **(proposed —
requires benchmarking)**, per this task's explicit instruction not to invent performance promises.

## 1. Reliability

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-001 | The platform does not report a financial result without its validation status visible | 100% of displayed model outputs carry a `validation_status` (`docs/MODEL_VALIDATION.md §1`) |
| PRD-NFR-002 | A failed computation never silently returns a partial or stale result as if complete | Job status model distinguishes `failed`/`cancelled` from `completed`; verified by test |
| PRD-NFR-003 | Known data-integrity defects (e.g., all-NaN rows accepted) are closed before any tier beyond internal use | Tracked via `docs/PROJECT_TRACKER.md` finding F-01 |

## 2. Availability

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-004 | **(proposed — requires benchmarking)** Target uptime for a hosted MVP/R1 service | No figure committed yet; to be set once hosting architecture (Phase 15) and real usage patterns exist. A single-user or small-private-beta deployment does not need formal SLA-grade uptime |
| PRD-NFR-005 | Planned maintenance windows are communicated, not silent | Applies from R1 onward, once there are external users to notify |

## 3. Performance

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-006 | **(proposed — requires benchmarking)** Interactive requests (data view, small simulation) feel responsive | `docs/PRD.md §7` already sets a provisional p95 < 2s target for a 100k-path terminal price; this document does not add a second, conflicting number — see Reconciliation (§8) |
| PRD-NFR-007 | **(proposed — requires benchmarking)** Larger jobs (portfolio/multi-asset simulation) run asynchronously and do not block the UI | Enforced architecturally (job queue) rather than by a specific time target until Phase 12 benchmarks exist |

## 4. Scalability

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-008 | **(proposed — requires benchmarking)** The platform's resource model (job limits, chunked simulation) must scale to concurrent multi-user load before any paid team tier ships | Evaluated in Phase 12 per `docs/MASTER_ROADMAP.md`; no concurrency figure is promised here |
| PRD-NFR-009 | Scaling decisions (e.g., adopting Celery/Redis, per ADR-009) are evidence-driven, not speculative | Measured load triggers the change, not a calendar date |

## 5. Security

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-010 | No tier beyond internal/owner-only use is exposed without authentication and per-user data isolation | Gate: Phase 13 controls in `docs/SECURITY_POLICY.md §3` complete before any multi-user beta |
| PRD-NFR-011 | No critical/high dependency vulnerability is present at any public release | Enforced via the `docs/RELEASE_CHECKLIST.md` security section |
| PRD-NFR-012 | Vendor API keys (BYO model, if adopted — see `docs/product/COMMERCIAL_STRATEGY.md`) are encrypted at rest | Required before any BYO-key feature ships |

## 6. Privacy

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-013 | User-uploaded data and portfolio definitions are isolated per account; never used to train or share with other users without explicit consent | Verified by isolation tests (Phase 13) |
| PRD-NFR-014 | A documented data-retention and deletion policy exists before any external user's data is stored | Owner + legal review item (§7 below and `docs/product/COMMERCIAL_STRATEGY.md`) |

## 7. Maintainability

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-015 | The product roadmap's phase gates (`docs/MASTER_ROADMAP.md`) are not skipped to hit a feature date | Tracked in `docs/PROJECT_TRACKER.md`; a phase is not COMPLETE without evidence |
| PRD-NFR-016 | Documentation (this set, plus engineering docs) stays synchronized with what is actually shipped | Each release checklist item includes a documentation-currency check |

## 8. Accessibility

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-017 | Core workflows (A–E) meet WCAG 2.2 AA | Already set as a Phase 10 engineering target (`docs/MASTER_ROADMAP.md` Phase 10 gate); restated here as a product commitment, not duplicated in detail |

## 9. Reproducibility

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-018 | Every stored run reproduces bit-identically from its manifest, on the same software version | Already specified as ADR-012 and `FR-SIM-06`; restated here as the product's core trust commitment, directly traceable to the value proposition in `docs/product/PRODUCT_VISION.md §7` |
| PRD-NFR-019 | A run's manifest is sufficient, on its own, to explain the result to a third party (e.g., a client or a reviewer) without needing the live application | Required for Workflow F's report export to be commercially credible |

## 10. Numerical accuracy

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-020 | Closed-form models (e.g., Black–Scholes) match independent reference values | `docs/MODEL_VALIDATION.md §3`; tolerance ≤1e-8 absolute, per `docs/TESTING_STRATEGY.md §3.1` |
| PRD-NFR-021 | Monte Carlo estimates are judged against a tolerance expressed in multiples of the computed standard error, never a fixed percentage | Directly closes the Step 0.1 audit's finding that the current GBM test is ~23 SE wide; policy already set in `docs/TESTING_STRATEGY.md §3.2` |

## 11. Data quality

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-022 | No dataset with a failed quality check (per `docs/DATA_DICTIONARY.md §3`) is usable in a computation without an explicit, visible override | Verified by test; closes the Step 0.1 audit's NaN-row finding at the product-commitment level |
| PRD-NFR-023 | Synthetic data can never be displayed or exported without its `data_kind=synthetic` label | ADR-003; ADR-008 |

## 12. Observability

| ID | Requirement | Measure |
|---|---|---|
| PRD-NFR-024 | Every run and every data-quality decision is attributable to a user, a timestamp, and an input set | Feeds Task 7's auditability requirement and `PRD-FR-091…096` |
| PRD-NFR-025 | **(proposed — requires benchmarking)** Error-rate and latency monitoring exist before any paid tier | Phase 13/15 engineering gate; no specific SLO figure is promised here |

## Reconciliation with existing performance targets

`docs/PRD.md §7` already states two provisional, explicitly-labeled-provisional performance targets (p95 <2s
interactive, p95 <60s for a 10k-path×252-step×7-asset job). This document does not restate or alter those
numbers; it only adds the **product-level commitment** that no *new* performance number is invented without
the same "proposed — requires benchmarking" discipline, and that Phase 12 is where real benchmarking happens.
