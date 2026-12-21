# Requirements

IDs are stable; never reuse a retired ID. "Phase" is the phase that must deliver it. Acceptance criteria
(AC) must be demonstrated by an automated test or recorded evidence.

## 1. Functional requirements

### Market data (FR-MD)
| ID | Requirement | Phase | Acceptance criteria |
|---|---|---|---|
| FR-MD-01 | Instrument registry with metadata per DATA_DICTIONARY §2 | 2 | All v1 instruments persisted; schema rejects missing calendar/currency/precision |
| FR-MD-02 | Provider-independent adapter interface (typed dates, enumerated intervals) | 2 | ≥2 adapters implement it; engine has no provider imports (import-linter rule) |
| FR-MD-03 | CSV import with column mapping and rights attestation | 2 | Valid file → dataset with `data_kind=user_supplied`; invalid file → itemised validation report, nothing stored |
| FR-MD-04 | Synthetic dataset generator (seeded) | 2 | Same seed → identical series; labelled `synthetic` everywhere |
| FR-MD-05 | Normalisation to canonical OHLCV in UTC with source timestamps kept | 2 | Round-trip tests per adapter using recorded fixtures |
| FR-MD-06 | Quality checks: missing sessions vs calendar, duplicates, NaN, non-positive prices, OHLC consistency, outliers, stale data | 2 | Each check has a failing fixture; NaN rows rejected (closes F-01) |
| FR-MD-07 | Corporate actions (splits, dividends) stored; raw and adjusted series both available | 2 | Adjusted returns reproduce a hand-computed example |
| FR-MD-08 | Provenance on every dataset (provider, retrieved_at, frequency, currency, adjustment, validation status, `data_kind`) | 2 | API and UI never return a series without provenance |
| FR-MD-09 | Retry with backoff, rate-limit compliance, provider failure isolation | 2 | Simulated 429/5xx tests |
| FR-MD-10 | Freshness monitoring | 2 | Stale threshold per instrument triggers status `stale` |

### Analytics & mathematics (FR-AN)
| ID | Requirement | Phase | AC |
|---|---|---|---|
| FR-AN-01 | Simple/log returns with explicit gap handling | 3 | Gaps reported, never silently dropped (closes F-09) |
| FR-AN-02 | Descriptive statistics, volatility (calendar-aware annualisation) | 3 | Matches independent reference values |
| FR-AN-03 | Covariance/correlation, incl. shrinkage and PSD repair | 3 | Output PSD; reference tests |
| FR-AN-04 | Distribution diagnostics (skew, kurtosis, Jarque–Bera, QQ, ACF, Ljung–Box, ADF) | 3 | Tests against SciPy/statsmodels-independent references |

### Simulation (FR-SIM)
| ID | Requirement | Phase | AC |
|---|---|---|---|
| FR-SIM-01 | Exact GBM paths on arbitrary time grid | 4 | Mean/variance of log-returns within k·SE |
| FR-SIM-02 | Euler–Maruyama scheme | 4 | Weak-error convergence order ≈ 1 demonstrated |
| FR-SIM-03 | Correlated multi-asset GBM | 4 | Sample correlation within CI of target |
| FR-SIM-04 | Estimator reports mean, SE, CI, N, effective variance reduction | 4 | Present in every MC result object |
| FR-SIM-05 | Antithetic and control variates | 4 | Variance-reduction ratio measured on benchmark |
| FR-SIM-06 | Reproducible runs via manifest (ADR-012) | 4 | Re-run from manifest is bit-identical |
| FR-SIM-07 | Configurable limits (paths × steps × assets, memory, time) | 4 | Over-limit requests rejected before execution |

### Derivatives (FR-DV)
| ID | Requirement | Phase | AC |
|---|---|---|---|
| FR-DV-01 | Black–Scholes–Merton price and Greeks (with dividend yield q) | 5 | Literature values (MODEL_VALIDATION §3) to 1e-6 |
| FR-DV-02 | MC European pricing under Q | 5 | Within 3·SE of BSM over parameter grid |
| FR-DV-03 | MC Greeks (pathwise, LR, finite difference with CRN) | 5 | Within tolerance of analytic Greeks |
| FR-DV-04 | American (Longstaff–Schwartz) | 5 | Within tolerance of binomial-tree benchmark |
| FR-DV-05 | Asian, barrier, lookback | 5 | Geometric-Asian and barrier closed forms reproduced |

### Portfolio & risk (FR-PR / FR-RK)
| ID | Requirement | Phase | AC |
|---|---|---|---|
| FR-PR-01 | Portfolio definition (weights or positions), currency, FX source | 6 | Invalid weights/currencies rejected |
| FR-PR-02 | Portfolio return, volatility, contributions | 6 | Analytic = simulated within k·SE |
| FR-RK-01 | Historical, parametric, MC VaR; ES (convention per MATHEMATICAL_SPECIFICATION §5) | 7 | Worked examples reproduced; ES ≥ VaR |
| FR-RK-02 | Drawdown metrics | 7 | Reference series values |
| FR-RK-03 | Scenario & stress testing | 7 | Deterministic shocks reproduce hand calculation |
| FR-RK-04 | Risk attribution; VaR backtests | 7 | Euler allocation sums to total |

### Backtesting (FR-BT)
| ID | Requirement | Phase | AC |
|---|---|---|---|
| FR-BT-01 | Event-ordered backtester with costs, slippage, sizing, turnover | 8 | Cost model unit tests |
| FR-BT-02 | Walk-forward and out-of-sample evaluation | 8 | Split boundaries respected |
| FR-BT-03 | Look-ahead and survivorship guards | 8 | Perturbing future data does not change past signals |

### Platform (FR-PL)
| ID | Requirement | Phase | AC |
|---|---|---|---|
| FR-PL-01 | Versioned REST API (`/api/v1`), problem+json errors | 9 | Contract tests |
| FR-PL-02 | Async job lifecycle (submit/status/cancel/result) | 9 | Requests never block > 1 s on compute |
| FR-PL-03 | Ten application areas (PRD §5) | 10 | Playwright flow per area |
| FR-PL-04 | Report export with manifest | 11 | Export reproduces the run |
| FR-PL-05 | Accounts, RBAC, data isolation | 13 | Security tests |

## 2. Non-functional requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-01 | Correctness | Every model has a specification, reference tests and documented limitations before release |
| NFR-02 | Reproducibility | ADR-012 manifest on every run; locked dependencies (ADR-013) |
| NFR-03 | Provenance | No series displayed without provider, `data_kind`, as-of time |
| NFR-04 | Security | SECURITY_POLICY controls by phase; no secrets in code/logs/bundles |
| NFR-05 | Licensing | No external display of data without a recorded licence (ADR-008) |
| NFR-06 | Performance | Targets in PRD §7, measured on declared hardware |
| NFR-07 | Maintainability | Enforced module boundaries; ruff + mypy clean; no file > ~500 lines without justification |
| NFR-08 | Observability | Structured JSON logs with request/run ids; metrics; error reporting |
| NFR-09 | Accessibility | WCAG 2.2 AA for core flows |
| NFR-10 | Testability | CI never depends on live providers |
