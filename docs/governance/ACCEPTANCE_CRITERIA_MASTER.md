# Acceptance Criteria Master Catalogue

Covers all 28 domains this step requires, at the depth a master index needs. **Domains 9–19 (stochastic
processes through scenario analysis) are detailed in full in `docs/governance/MATHEMATICAL_VALIDATION_GATES.md`
— this document gives one representative criterion per such domain and points there for the rest, to avoid
duplicating the same content twice.** Domains 4–7 (ingestion through dataset versioning) similarly point to
`docs/governance/DATA_QUALITY_ACCEPTANCE_GATES.md` for full data-quality-rule-by-rule depth. Every criterion
ID is new (`AC-<AREA>-NN`) and does not collide with any `PRD-FR`, `FR-`, `R-`, `GAP-`, or `RISK-` identifier.

Fields, in order: **ID | Requirement ID | Description | Preconditions | Test input | Expected result |
Pass/fail rule | Verification method | Evidence required | Severity if failed | Phase.**

## 1. Repository and engineering foundation

| AC-REPO-01 | — (engineering foundation) | A clean clone builds and tests without manual intervention | Fresh checkout, no prior build artifacts | `uv sync && pytest`, `npm ci && npm run build` | Both commands exit 0 | Fail = any non-zero exit | CI pipeline run | CI log | Critical | 1 |
| AC-REPO-02 | — | Module dependency direction is mechanically enforced (ADR-014) | Import-boundary rule file exists | A commit that makes `quantlab.engine` import `fastapi` | CI rejects the commit | Fail = CI passes with the violation present | CI import-linter step | CI log showing the rejection | High | 1 |

## 2. Dependency reproducibility

| AC-DEP-01 | ADR-013 | A second clean install on a different day produces the same resolved versions | A committed lock file (`uv.lock`/`package-lock.json`) | Install twice, 7 days apart, no lock-file change in between | Identical resolved version set both times | Fail = any version differs | Manual or scheduled CI re-install check | Two install logs compared | High | 1 |
| AC-DEP-02 | — | The specific pandas-3 regression (Step 0.1 finding) does not recur | `test_valid_ohlcv` fixed to assert tz-awareness, not dtype resolution string | Run the full suite on the locked environment | All tests pass | Fail = any test fails on a locked environment | `pytest` in CI | Test report | Medium | 1 |

## 3. Quant-engine independence

| AC-ENGINE-01 | FR-MD-02 (adjacent), ADR-015 | The engine package imports no web/DB library | Engine source tree exists | Static import scan of `quantlab.engine.*` | Zero forbidden imports found | Fail = any forbidden import found | Import-linter CI rule | CI log | Critical | 1/3 |
| AC-ENGINE-02 | ADR-015 | Every stochastic engine function takes an explicit `Generator`, never creates its own default-seeded one | Engine functions exist | Static/code-review scan for internal `np.random.default_rng()` calls with no seed parameter | Zero such calls found | Fail = any found | Code review checklist + grep-based CI check | Review record | High | 1/3/4 |

## 4. Market-data ingestion (index — full depth in `DATA_QUALITY_ACCEPTANCE_GATES.md`)

| AC-INGEST-01 | FR-MD-02/05, PRD-FR-015 | A Binance adapter returns canonical-schema rows for a known symbol/date range | Binance adapter implemented, network reachable or fixture recorded | `fetch_historical_ohlcv(BTCUSDT, 2026-01-01, 2026-01-07, 1d)` | Rows match the canonical schema (`CANONICAL_DATA_MODEL.md §1`), 7 bars returned | Fail = wrong row count, missing field, or wrong type | Integration test against a recorded fixture | Test report | Critical | 2 |

## 5. OHLCV validation (index — full depth in `DATA_QUALITY_ACCEPTANCE_GATES.md`)

| AC-OHLCV-01 | PRD-FR-023 | **The specific regression for the confirmed all-NaN-row defect (Step 0.1 audit)** | A fixture row with every required field NaN | `validate_ohlcv(fixture)` | The row is rejected with a CRITICAL finding; the whole batch is `rejected`, not silently filtered | Fail = the row is accepted, or silently dropped while the rest of the batch is accepted | Unit test, must fail before the fix and pass after it | Test report showing both pre-fix (failing) and post-fix (passing) runs | **Critical** | 2 |

## 6. Data provenance

| AC-PROV-01 | PRD-FR-016 | No API response or UI view returns a series without provider/`data_kind`/retrieval time | Any data-returning endpoint | Call every data-returning endpoint in the contract-test suite | Every response includes all three fields | Fail = any response missing any field | Automated API contract test, run against every endpoint | Contract-test report | Critical | 2/9 |
| AC-PROV-02 | DATA_DICTIONARY §3 | A dataset's `licence_id` resolves to a real licensing-matrix entry or is explicitly null (internal-only) | Dataset records exist | Query every dataset's `licence_id` | Every non-null `licence_id` resolves; every null one is `availability=pending_licence` or owner-only | Fail = a dangling `licence_id` or a non-owner-visible null-licence dataset | Integration test | Test report | High | 2/13 |

## 7. Dataset versioning (index — full depth in `DATA_QUALITY_ACCEPTANCE_GATES.md`)

| AC-VERSION-01 | CANONICAL_DATA_MODEL §3.6 | A re-ingestion of the same instrument/provider/range creates a new dataset version, never mutates the old one | An existing dataset version | Re-run ingestion for the same instrument/range | A new `dataset_id`/version exists; the old one's rows are unchanged, byte for byte | Fail = the old version's rows changed | Integration test comparing before/after hashes | Test report with before/after content hashes | High | 2 |

## 8. Statistical functions

| AC-STATS-01 | PRD-FR-029 | A dataset with a known missing session reports the gap, never silently shortens the series | A fixture with one deliberately-missing non-holiday session | Compute returns on the fixture | The gap appears in the output's gap report; the series length reflects the gap being reported, not erased | Fail = the gap is silently absent from both the data and the report | Unit test | Test report | High | 3 |
| AC-STATS-02 | PRD-FR-030 | Annualised volatility uses the instrument's own calendar factor `m`, not a universal 252 | PSX, XAUUSD, crypto fixtures with known daily volatility | Compute annualised volatility for each | PSX uses its own session count; XAUUSD uses ≈260; crypto uses 365 — three different multipliers applied correctly | Fail = any instrument uses the wrong `m` | Unit test per instrument class | Test report | High | 3 |

## 9–19. Mathematical domains — one representative criterion each (full depth in `MATHEMATICAL_VALIDATION_GATES.md`)

| Domain | AC ID | Representative criterion (abbreviated — see the gates document for full fields) |
|---|---|---|
| 9. Stochastic processes | AC-STOCH-01 | Exact-GBM sample mean/variance within k·SE of `S_0 e^{μT}` / its closed-form variance |
| 10. Random-number generation | AC-RNG-01 | Same seed → bit-identical array; different `SeedSequence.spawn` streams → statistically independent |
| 11. Monte Carlo paths | AC-PATH-01 | A path-based run's terminal values match the single-step function's statistics within k·SE |
| 12. Convergence and standard errors | AC-CONV-01 | `log SE` vs. `log N` regression slope within `−0.5±0.05` |
| 13. Variance reduction | AC-VARRED-01 | Antithetic-variate SE is lower than plain-MC SE by the theoretically expected factor, within tolerance |
| 14. Black–Scholes pricing | AC-BS-01 | BSM price matches the independently-computed reference to ≤1e-8 absolute |
| 15. Greeks | AC-GREEKS-01 | **Blocked pending GAP-004** — all five Greeks match their reference value to a stated tolerance, cross-checked by finite difference |
| 16. Portfolio calculations | AC-PORT-01 | Analytic portfolio variance matches simulated variance within k·SE on a worked example |
| 17. FX conversion | AC-FX-01 | **Blocked pending GAP-001's owner decision** — see `MATHEMATICAL_VALIDATION_GATES.md §8` for the full proposed criterion once a direction is approved |
| 18. VaR and Expected Shortfall | AC-VAR-01 | `ES ≥ VaR` holds on every test case; historical VaR matches a worked example (pending GAP-023) |
| 19. Scenario analysis | AC-SCEN-01 | A deterministic shock reproduces its hand-computed P&L exactly (no sampling error involved, since it is deterministic) |

## 20. API behavior

| AC-API-01 | FR-PL-01, ADR-019 | Every error response is valid `application/problem+json` with a stable `type` URI | Any endpoint that can fail | Trigger a validation error, a licence-restriction, and a resource-limit rejection | All three return the correct, distinct `type` values | Fail = a generic/undifferentiated error shape | Contract test, one case per error category | Test report | High | 9 |
| AC-API-02 | FR-PL-01 | Pagination is cursor-based and stable under concurrent writes | A list endpoint with >1 page of data | Page through while inserting a new record mid-page-through | No record is skipped or duplicated across pages | Fail = a skip or duplicate occurs | Integration test | Test report | Medium | 9 |

## 21. Simulation job lifecycle

| AC-JOB-01 | PRD-FR-044 | A large job's lifecycle is fully observable and cancellable | Job runner implemented | Submit an over-threshold job, poll status, then cancel mid-run | Status transitions `pending→running→cancelled`; no result is persisted | Fail = a cancelled job still produces a persisted result, or status is stuck | Integration test | Test report | High | 4/9 |
| AC-JOB-02 | PRD-NFR-002 | A crashed job is never reported as completed | Job runner implemented | Force a worker crash mid-run | Job status becomes `failed`, no partial result is exposed as final | Fail = the job shows `completed` with a partial result | Integration test (fault injection) | Test report | Critical | 4/9 |

## 22. Frontend workflows

| AC-UI-01 | FR-PL-03 | Each of the 6 MVP application areas has a working end-to-end flow | Frontend built, API running | Playwright script per area, following `docs/product/USER_WORKFLOWS.md` Workflows A–E | Each flow completes without an unhandled error, with correct data shown | Fail = any flow errors or shows wrong data | Playwright E2E suite | Test report + recorded run | Critical | 10/11 |
| AC-UI-02 | PRD-NFR-017 | Core workflows meet WCAG 2.2 AA | Frontend built | Automated axe scan on each MVP page | Zero critical/serious axe violations | Fail = any critical/serious violation | axe-core in CI | Scan report | High | 10 |

## 23. Reporting and reproducibility

| AC-REPORT-01 | PRD-FR-085, ADR-012 | An exported run's manifest reproduces the exact same numeric result | A completed run with an export | Re-run from the exported manifest on the same software version | Bit-identical result array | Fail = any value differs | Reproducibility test | Test report with both result sets | Critical | 4/11 |
| AC-REPORT-02 | PRD-FR-087 | An export never contains licence-restricted raw data | A `pending_licence` instrument's dataset | Attempt to export it | Export is blocked with an explanation; derived analytics may still export if permitted | Fail = raw restricted data appears in any export | Integration test | Test report | Critical | 11 |

## 24. Authentication and authorization

| AC-AUTH-01 | PRD-FR-001 | Sign-in succeeds for a valid account and fails for an invalid one, with no secret ever returned in plaintext | A test account | Sign in with correct and incorrect credentials | Correct → session granted; incorrect → rejected; response never contains the password/secret | Fail = either outcome is wrong, or a secret appears in any response/log | Security test | Test report | Critical | 13 |
| AC-AUTH-02 | PRD-FR-004 | A role-gated action rejects an unauthorized role | Two accounts, different roles | The lower-privileged account attempts the gated action | Rejected with a clear, specific error | Fail = the action succeeds | Security test | Test report | High | 13 |

## 25. User-data isolation

| AC-ISO-01 | PRD-FR-002 | User A cannot read, list, or modify User B's records via any endpoint | Two accounts, each with their own data | User A calls every data-returning/modifying endpoint with User B's record IDs | Every call is rejected or returns nothing for B's data | Fail = any call succeeds against B's data | Security test, run against every endpoint | Test report | Critical | 13 |

## 26. Performance

| AC-PERF-01 | PRD-NFR-006 (**proposed — requires benchmarking**) | Interactive requests feel responsive on declared reference hardware | Benchmarking environment defined (Phase 12) | A 100k-path terminal-price request | p95 < the Phase-12-benchmarked figure (not invented here) | Fail = p95 exceeds the benchmarked figure | `pytest-benchmark` on reference hardware | Benchmark report | Medium (until a figure exists, this criterion cannot fail or pass — it is **pending**, not yet enforceable) | 12 |

## 27. Security

| AC-SEC-01 | PRD-NFR-011 | No critical/high dependency vulnerability at release | Dependency manifest | `npm audit`/`pip-audit` | Zero critical/high findings | Fail = any critical/high finding | CI security scan | Scan report | Critical | 1/13/15 |
| AC-SEC-02 | PRD-FR-013 | A malicious/oversized CSV upload cannot crash or hang ingestion | Upload endpoint implemented | A 10 GB file and a malformed-header file | Both rejected cleanly, with a clear error, no server impact | Fail = a crash, hang, or unbounded memory growth | Security/integration test | Test report | High | 2/13 |

## 28. Deployment and recovery

| AC-DEPLOY-01 | — | A backup can be restored successfully | A backup exists | Restore it to a scratch environment | Restored data matches the backup's source data | Fail = restore fails or data mismatches | Scheduled restore-drill | Drill report | Critical | 15 |
| AC-DEPLOY-02 | PRD-NFR-004 (proposed) | A deployment rollback restores the prior version cleanly | A versioned deployment pipeline | Trigger a rollback | Prior version serves traffic correctly within the deployment's stated recovery time | Fail = rollback fails or data is lost | Deployment drill | Drill report | Critical | 15 |

## Coverage summary

28 of 28 required domains covered, with at least one fully-specified criterion each; domains with an
acknowledged open gap (`AC-GREEKS-01`, `AC-FX-01`) are explicitly marked blocked rather than given a criterion
that cannot actually be evaluated yet — consistent with this step's instruction not to invent a benchmark
where none exists.
