# Risk Register

Scale: Likelihood (L) and Impact (I) 1–5; Score = L × I. Review at every phase gate.
Owner key: **PO** = project owner, **ENG** = engineering (Claude-assisted), **LEGAL** = external counsel.

| ID | Risk | Category | L | I | Score | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|---|---|
| R-01 | PSX data cannot be licensed for display at acceptable cost or terms | Legal/commercial | 3 | 5 | 15 | Early quote from PSX/Deutsche Börse and authorised vendors; BYO-data model; user CSV path | PO | Open |
| R-02 | Vendor terms forbid commercial display or derived data (XAUUSD, crypto) | Legal | 3 | 4 | 12 | Business-plan licences; written confirmations; counsel review; licence-aware export filter | PO/LEGAL | Open |
| R-03 | Use of LBMA benchmark without IBA licence | Legal | 2 | 4 | 8 | ADR-008: do not use LBMA prices; label vendor OTC spot | ENG | Mitigated (policy) |
| R-04 | Incorrect financial maths presented as reliable | Model | 3 | 5 | 15 | MODEL_VALIDATION gates; analytic benchmarks; k·SE tolerances; validation status shown in UI | ENG | Open |
| R-05 | Weak statistical tests hide bugs (e.g. F-06) | Model/QA | 4 | 3 | 12 | Tolerance policy in TESTING_STRATEGY; mutation testing on engine | ENG | Open |
| R-06 | Monte Carlo noise mistaken for signal by users | Product | 4 | 3 | 12 | Always show SE/CI and N; convergence plots | ENG | Open |
| R-07 | Calendar/timezone/currency mis-alignment across PSX, OTC, crypto | Data | 4 | 4 | 16 | Calendar-aware alignment, explicit policies, tests per market | ENG | Open |
| R-08 | Corporate actions mishandled, distorting PSX returns | Data | 3 | 4 | 12 | Store raw + adjusted; reconcile vs vendor; hand-checked examples | ENG | Open |
| R-09 | Non-reproducible builds (unpinned dependencies) | Engineering | 5 | 3 | 15 | ADR-013 lock files; CI from clean env | ENG | Open (F-02) |
| R-10 | Resource exhaustion via large simulation requests | Security/ops | 3 | 4 | 12 | Limits, chunking, timeouts, per-user quotas | ENG | Open |
| R-11 | Data leakage between users/tenants | Security | 2 | 5 | 10 | Ownership on every row; authz in services; isolation tests | ENG | Open |
| R-12 | Secrets exposure (vendor keys) | Security | 2 | 5 | 10 | Env/secret manager; encrypted BYO keys; secret scanning in CI | ENG | Open |
| R-13 | Provider outage / API change | Operations | 4 | 3 | 12 | Adapter abstraction, retries, cached datasets, alternative provider | ENG | Open |
| R-14 | Regulatory perception as investment advice | Legal | 2 | 4 | 8 | Disclaimers, no recommendations, ToS review | PO/LEGAL | Open |
| R-15 | Binance inaccessible from hosting region or terms change | Legal/ops | 3 | 3 | 9 | Hosting-region decision; fallback crypto source | PO | Open |
| R-16 | Single-developer / learning-curve bottleneck | Delivery | 4 | 3 | 12 | Phase gates, small task groups, documentation | PO | Open |
| R-17 | Scope creep (extra markets, exotic models) delays MVP | Delivery | 4 | 3 | 12 | ADR-006 scope; PRD MVP column; change control via ADR | PO | Open |
| R-18 | Local environment gaps (no Python, no Docker) slow progress | Delivery | 5 | 2 | 10 | Use `uv`-managed Python; install Docker Desktop or native Postgres | PO | Open (F-16) |
| R-19 | Frontend dependency vulnerabilities | Security | 3 | 3 | 9 | Remove plotly (F-05); `npm audit` in CI; Dependabot/Renovate | ENG | Open |
| R-20 | No version control → lost or overwritten work | Engineering | 3 | 4 | 12 | `git init` + remote backup in Phase 1 (needs owner authorisation) | PO | Open (F-15) |
| R-21 | Performance targets unattainable in pure NumPy | Performance | 2 | 3 | 6 | Vectorisation, chunking; evaluate numba in Phase 12 | ENG | Open |
| R-22 | PKR/USD FX source unlicensed or unreliable | Data | 3 | 3 | 9 | Research source in Phase 2; record rate provenance | PO/ENG | Open |
