# Project Tracker

Last updated: 2026-12-20. Statuses: NOT STARTED · IN PROGRESS · BLOCKED · READY FOR REVIEW · APPROVED · COMPLETE.

## 1. Phase status

| Phase | Name | Status | Gate evidence |
|---|---|---|---|
| 0 | Discovery & feasibility | **READY FOR REVIEW** | PHASE_0_FEASIBILITY.md |
| 1 | Architecture & engineering foundation | NOT STARTED (awaiting Phase 0 approval) | — |
| 2 | Market data infrastructure | NOT STARTED | — |
| 3 | Quantitative mathematics foundation | NOT STARTED | — |
| 4 | Monte Carlo engine | NOT STARTED (terminal GBM prototype exists, unvalidated) | — |
| 5 | Derivatives & option pricing | NOT STARTED (European payoffs prototype exists) | — |
| 6 | Portfolio analytics | NOT STARTED | — |
| 7 | Risk management | NOT STARTED (historical VaR/ES prototype exists) | — |
| 8 | Research & backtesting | NOT STARTED | — |
| 9 | Backend APIs & services | NOT STARTED (health + static instruments only) | — |
| 10 | Frontend & dashboard | NOT STARTED (static shell; build failing) | — |
| 11 | Visualisation & reporting | NOT STARTED | — |
| 12 | Performance & scalability | NOT STARTED | — |
| 13 | Security & commercial readiness | NOT STARTED | — |
| 14 | QA & model validation | NOT STARTED | — |
| 15 | Production deployment & launch | NOT STARTED | — |

The scaffold's earlier "Scaffold complete" checklist recorded files that exist, not features that work; it is
replaced by the evidence-based inventory in PHASE_0_FEASIBILITY §2.

## 2. Phase 0 tasks

| # | Task | Status | Evidence |
|---|---|---|---|
| 0.1 | Inspect repository and all docs | COMPLETE | Feasibility §2 |
| 0.2 | Verify backend & frontend setup, deps, tests | COMPLETE | Feasibility §3 |
| 0.3 | Code-level maths/engineering review | COMPLETE | Feasibility §4 |
| 0.4 | Market-data feasibility & licensing desk research | COMPLETE | Feasibility §5 |
| 0.5 | Vendor confirmations (PSX/Deutsche Börse or CapitalStake quote; Twelve Data PSX coverage + business terms; Binance written terms; PKR/USD source) | **BLOCKED: owner action** | — |
| 0.6 | Architecture review & ADRs 006–013 | READY FOR REVIEW | DECISIONS.md |
| 0.7 | Roadmap, PRD, requirements, risk register, maths conventions, data dictionary, testing & security policies | READY FOR REVIEW | docs/ |
| 0.8 | Owner approval of Phase 0 | PENDING | — |

## 2a. Resolved during Phase 0 review (2026-12-20)

- **Phase/gate structure**: owner confirmed the 0–15 phase roadmap in MASTER_ROADMAP.md stays; no separate
  Gates 0–11 plan exists to reconcile against.
- **Crypto quote currency**: owner's newer brief said BTCUSD/ETHUSD; ADR-004 (USDT ≠ USD) and the v1 registry
  keep BTCUSDT/ETHUSDT, since that is what Binance actually quotes. A true USD-quoted series would need a
  different source or a recorded USDT→USD conversion — open for a later phase if wanted.

## 3. Open findings (from Phase 0)

| ID | Summary | Target phase | Status |
|---|---|---|---|
| F-01 | OHLCV validator accepts NaN rows | 2 | Open |
| F-02 | Unpinned dependencies | 1 | Open |
| F-03 | `test_valid_ohlcv` fails on pandas 3 | 1 | Open |
| F-04 | Frontend build fails (missing `vite-env.d.ts`) | 1 | Open |
| F-05 | Unused `plotly.js` with critical advisories | 1 | Open |
| F-06 | GBM test tolerance ≈ 23·SE | 4 | Open |
| F-07 | VaR/ES estimator convention | 7 | Open |
| F-08 | Calendar-aware annualisation | 3 | Open |
| F-09 | Silent gap dropping in returns | 2/3 | Open |
| F-10 | Hard-coded CORS, credentials without auth | 1 | Open |
| F-11 | Insecure default secret | 1 | Open |
| F-12 | Generic `apps`/`packages` namespaces | 1 | Open (ADR-007) |
| F-13 | Instrument schema incomplete; `metal` vs `commodity` | 2 | Open |
| F-14 | README universe vs brief | 0 | Resolved in docs (pending ADR-006 approval) |
| F-15 | No Git repository / CI | 1 | Open (needs owner authorisation) |
| F-16 | Docker / Python not installed locally | before 2 | Open (owner) |

## 4. Decisions awaiting the owner

1. Approve v1 universe (ADR-006) and proposed ADRs 007–013.
2. Authorise `git init` (and choose a private remote) at the start of Phase 1.
3. Contact data vendors (task 0.5).
4. Commercial model and hosting region (PRD §9).

## 5. Task log template

For every task record: files changed · tests run · outcome · issues · acceptance criteria · next action.
