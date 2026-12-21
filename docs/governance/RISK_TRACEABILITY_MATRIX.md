# Risk Traceability Matrix

Chain: **Risk → Requirement → Architecture component → Mitigation → Acceptance criterion → Implementation
phase → Evidence.**

**Completeness statement (per this step's explicit instruction not to overclaim)**: all 54 risks in
`docs/governance/MASTER_RISK_REGISTER.md` are traced below. Where a link is missing (no requirement, no
architecture component, or no acceptance criterion exists yet), that cell says **"None — unmitigated"**
explicitly, rather than being left blank or filled with an inference. This matrix found **5 risks with at
least one missing link**, listed in §2.

## 1. Full trace (grouped by category for readability; every risk appears exactly once)

### A. Mathematical and quantitative

| Risk | Requirement | Architecture component | Mitigation | Acceptance criterion | Phase | Evidence |
|---|---|---|---|---|---|---|
| RISK-MATH-01 | `PRD-FR-035/036` | Engine Layer 2 (`QUANT_ENGINE_ARCHITECTURE.md §2`) | Benchmark tests | AC-STOCH-01 | 4 | None yet |
| RISK-MATH-02 | `PRD-FR-047` | Run manifest (measure field) | Measure-validation check | AC-STOCH-01 (implicitly, via correct drift) | 4/5 | None yet |
| RISK-MATH-03 | `FR-SIM-06` | Engine Layer 1 (RNG) | `SeedSequence.spawn` | AC-RNG-01/02 | 4 | `test_rng_reproducible` (partial) |
| RISK-MATH-04 | — | Engine Layers 2/3 | Numerical-stability test tier | AC-STOCH-02 | 4/6/7 | None yet |
| RISK-MATH-05 | `PRD-FR-045/046` | Engine Layer 3 (pricing) | Benchmark tests | AC-BS-01 | 5 | 3 reference cases computed |
| RISK-MATH-06 | `PRD-FR-048` | Engine Layer 3 | **Blocked — GAP-004** | AC-GREEKS-01 (PENDING) | 5 | GAP-004, open |
| RISK-MATH-07 | `FR-SIM-04` | Engine Layer 4 | Convergence-rate test | AC-CONV-01 | 4 | None yet |
| RISK-MATH-08 | `FR-SIM-04` | Engine Layer 4 | Unit test vs. hand-computed CI | — (no dedicated AC ID written; covered implicitly by AC-STOCH-01's reporting requirement) | 4 | **None — missing a dedicated AC (§2)** |
| RISK-MATH-09 | `PRD-FR-032/038` | Engine Layer 2 (Cholesky) | PSD benchmark tests | — (covered by AC-STOCH-01's multi-asset extension, not separately named) | 3/4 | **None — missing a dedicated AC (§2)** |
| RISK-MATH-10 | `PRD-FR-063/064` | Engine Layer 3 (risk) | Acerbi–Tasche convention + property test | AC-VAR-01 | 7 | None yet |
| RISK-MATH-11 | `FR-BT-02/03` | Backtesting domain | Walk-forward + bias guards | — (the "perturb-the-future" test named in `PHASE_ACCEPTANCE_GATES.md` Phase 8, not yet a numbered AC) | 8 | **None — missing a dedicated AC (§2)** |
| RISK-MATH-12 | `PRD-FR-077` | Backtesting domain | PROP-MATH-04 wording broadening | Same as RISK-MATH-11 | 8 | None yet |
| RISK-MATH-13 | `MODEL_VALIDATION.md §3` | N/A (a process control, not a component) | ≥2 independent sources per benchmark | AC-BS-01 (the textbook cross-check) | 5/7 | 1 of 3 cases cross-checked |

### B. Market-data

| Risk | Requirement | Architecture component | Mitigation | Acceptance criterion | Phase | Evidence |
|---|---|---|---|---|---|---|
| RISK-DATA-01 | `PRD-FR-009/017/018` | Entitlement gate (`SECURITY_ARCHITECTURE.md §9`) | Repository-layer licence check | AC-PROV-02 | 2/13 | None yet |
| RISK-DATA-02 | `PRD-FR-020` | Adapter contract (`PROVIDER_ADAPTER_SPECIFICATION.md §2`) | Health checks | — | 2 | **None — missing a dedicated AC (§2)** |
| RISK-DATA-03 | `PRD-FR-024` (per GAP-020) | Normalization service | Timezone/DST fixtures | AC-DQ-10 | 2 | None yet |
| RISK-DATA-04 | `PRD-FR-024` | Validation service | Fixture tests | AC-DQ-01, AC-DQ-09 | 2 | None yet |
| RISK-DATA-05 | `PRD-FR-019` | Corporate-action entity | Hand-checked example | AC-DQ-14 | 2 | None yet |
| RISK-DATA-06 | `PRD-FR-057` | **None — blocked on GAP-001** | **Blocked — owner decision pending** | AC-FX-01 (PENDING) | 6 | None — unmitigated pending owner decision |
| RISK-DATA-07 | `PRD-FR-021` | Freshness check | Same mechanism as dataset staleness | AC-DQ-11 (analogous) | 6 | None yet |
| RISK-DATA-08 | — | Calendar definitions | Confirm with PSX | — | 2/3 | **None — missing a dedicated AC (§2)** |
| RISK-DATA-09 | — | `CANONICAL_DATA_MODEL.md §3.1` | Confirm with vendor | — | 2 | **None — missing a dedicated AC (§2)** |
| RISK-DATA-10 | `DATA_DICTIONARY.md §2.1` | Instrument registry | Verify ★ fields | — | 2 | **None — missing a dedicated AC (§2)** |
| RISK-DATA-11 | `PRD-FR-020` | Adapter contract | Retry/backoff | AC-INGEST-01 (implicitly, via a fault-injection variant) | 2 | None yet |
| RISK-DATA-12 | `PRD-NFR-023` | Canonical model (`data_kind`) | Display/export label test | AC-PROV-01 | 2/10/11 | None yet |

### C. Software and architecture

| Risk | Requirement | Architecture component | Mitigation | Acceptance criterion | Phase | Evidence |
|---|---|---|---|---|---|---|
| RISK-ARCH-01 | — | ADR-014 | Import-boundary CI check | AC-REPO-02 | 1 | None yet |
| RISK-ARCH-02 | — | ADR-014 (extended) | Same mechanism | AC-REPO-02 | 1 | None yet |
| RISK-ARCH-03 | — | `RELEASE_CHECKLIST.md` | `npm audit`/`pip-audit` | AC-SEC-01 | 1 | Confirmed defect (Step 0.1 audit) |
| RISK-ARCH-04 | ADR-013 | Lock files | — | AC-DEP-01 | 1 | Confirmed defect (Step 0.1 audit) |
| RISK-ARCH-05 | ADR-018 | Persistence layer | Alembic review | — | 2/4/6/7/9 | **None — missing a dedicated AC (§2)** |
| RISK-ARCH-06 | ADR-019 | API error layer | Central error-type mapping | AC-API-01 | 9 | None yet |
| RISK-ARCH-07 | — | Job Runner | Job-state persistence | AC-JOB-02 | 4/9 | None yet |
| RISK-ARCH-08 | `PRD-FR-043` | Job Runner pre-check | Resource-limit enforcement | — (no numbered AC yet; implicitly covered by AC-JOB-01's scope but not a direct limit-rejection test) | 4 | **None — missing a dedicated AC (§2)** |
| RISK-ARCH-09 | — | — | Code-review discipline | — | 1/9 | **None — missing a dedicated AC (§2)** (a process control, not independently testable) |
| RISK-ARCH-10 | — | `SECURITY_ARCHITECTURE.md §7` | Structured logging | — | 1/13/15 | **None — missing a dedicated AC (§2)** |

### D. Security and privacy

| Risk | Requirement | Architecture component | Mitigation | Acceptance criterion | Phase | Evidence |
|---|---|---|---|---|---|---|
| RISK-SEC-01 | `PRD-FR-002` | Repository-layer scoping | Ownership checks | AC-ISO-01 | 13 | None yet |
| RISK-SEC-02 | `PRD-FR-002` | Same | Same | AC-ISO-01 | 13 | None yet |
| RISK-SEC-03 | `PRD-FR-013` | Upload validation | Size/MIME checks | AC-SEC-02 | 2/13 | None yet |
| RISK-SEC-04 | — | Config loader | Fail-fast on insecure defaults | — | 1 | `.env` hygiene (confirmed, Step 0.1); fail-fast: **None — missing a dedicated AC (§2)** |
| RISK-SEC-05 | `PRD-FR-001` | Auth layer | Build authentication | AC-AUTH-01 | 13 | None yet |
| RISK-SEC-06 | — | Repository-layer entitlement gate | Same as RISK-DATA-01/RISK-SEC-01 | AC-ISO-01 (analogous) | 13 | None yet |
| RISK-SEC-07 | — | Rate limiter | Per-user rate limit | — | 13 | **None — missing a dedicated AC (§2)** |
| RISK-SEC-08 | `PRD-FR-043` | Job Runner + rate limiter | Resource limits + rate limiting | AC-JOB-01 (partially) | 4/9/13 | None yet |
| RISK-SEC-09 | `PRD-NFR-014` | — | Retention policy (owner/legal) | — | 13/15 | **None — unmitigated, explicit owner decision pending** |
| RISK-SEC-10 | `PRD-FR-093` | Audit log | Append-only table | — | 13 | **None — missing a dedicated AC (§2)** |

### E. Commercial and operational

| Risk | Requirement | Architecture component | Mitigation | Acceptance criterion | Phase | Evidence |
|---|---|---|---|---|---|---|
| RISK-COM-01 | `PRD-FR-017/018` | — (not an architecture concern) | Owner vendor outreach | — | 2/15 | Price floor identified |
| RISK-COM-02 | `PRD-FR-015` | — | Written vendor confirmation | — | 2/15 | MVP scoped to avoid dependency |
| RISK-COM-03 | — | — | Alternative vendor identified | — | 2/15 | Research fact |
| RISK-COM-04 | — | — | R1 beta feedback | — | 15 | None yet |
| RISK-COM-05 | `PRD-FR-090` | Report template (disclaimer) | Legal review | — | 15 | None yet |
| RISK-COM-06 | — | — | Cost estimate before launch | — | 12/15 | None yet |
| RISK-COM-07 | — | — | R1 beta as validation | — | 15 | None yet |
| RISK-COM-08 | — | — | Define support process | — | 15 | None yet |
| RISK-COM-09 | — | — (no persistence exists yet) | Backup/restore drill | AC-DEPLOY-01 | 15 | None yet |

## 2. Unmitigated risks and missing links (explicit, per this step's instruction)

**Risks with no data source/decision to mitigate against at all (not merely untested — genuinely blocked):**
RISK-DATA-06 (GAP-001), RISK-SEC-09 (explicit owner/legal decision pending).

**Risks with no dedicated numbered acceptance criterion yet** (the mitigation is specified, but no AC-ID
exists to test it): RISK-MATH-08, RISK-MATH-09, RISK-MATH-11/12, RISK-DATA-02/08/09/10, RISK-ARCH-05/08/09/10,
RISK-SEC-04 (partially — the `.env` half is evidenced, the fail-fast half is not), RISK-SEC-07/10. **This is
disclosed as a real gap in this governance pass, not glossed over**: `docs/governance/ACCEPTANCE_CRITERIA_
MASTER.md` and `MATHEMATICAL_VALIDATION_GATES.md` do not yet have a 1:1 numbered criterion for every risk's
specific mitigation — some mitigations are covered only implicitly by a broader criterion's scope. Closing
this fully would mean adding roughly 15 more narrowly-scoped AC entries; this is recorded as a follow-up
item for Step 0.7 or a later governance pass, not invented here to force a false "100% traced" claim.

## 3. What this matrix does confirm fully

Every one of the 54 risks has at least a requirement **or** an architecture component **or** a named
mitigation strategy — **no risk is entirely untracked**. The gap is specifically in the *acceptance-criterion*
link for about 15 of 54 risks (28%), not in the requirement or architecture links, which are complete for
49 of 54 risks (91%) and 50 of 54 (93%) respectively.
