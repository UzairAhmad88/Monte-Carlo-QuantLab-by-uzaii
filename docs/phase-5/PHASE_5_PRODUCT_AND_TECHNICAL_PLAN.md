# Phase 5 â€” Product & Technical Plan: Derivatives & Option Pricing

**Status:** Implemented (uncommitted; awaiting owner review)
**Baseline:** `85ed97de24f588f49917ad64fe7decc42c81d5c6` (`main` after PR #2 merge)

## Scope
European vanilla calls and puts under Blackâ€“Scholesâ€“Merton with continuous dividend/carry yield `q`:
- Validated immutable `EuropeanOptionContract`.
- Exact analytical Blackâ€“Scholes pricing with `T == 0` and `sigma == 0` limiting cases.
- Put-call parity and no-arbitrage bounds validators.
- Canonical annualized Greeks (`delta`, `gamma`, `theta`, `vega`, `rho`) + central finite-difference cross-checks.
- Explicit risk-neutral pricing config enforcing $\mu_Q = r - q$.
- Exact terminal-GBM Monte Carlo pricing with chunked PCG64 streams, antithetic variates (using independent pair-average `SE`), and convergence analysis.

## Exclusions
American/Bermudan/exotic options, stochastic volatility, jump-diffusion, term-structure models, calibration, market-data providers, APIs, DB persistence, and frontend UI remain deferred.
