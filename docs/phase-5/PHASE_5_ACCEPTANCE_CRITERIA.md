# Phase 5 Acceptance Criteria (`P5-AC-01`–`P5-AC-20`)

See `docs/phase-5/PHASE_5_EXIT_CRITERIA.md` for verified pass/fail status and evidence links.

- `P5-AC-01`: Validated immutable European option contract.
- `P5-AC-02`: Correct Black–Scholes call and put pricing.
- `P5-AC-03`: Correct expiry and zero-volatility limiting cases.
- `P5-AC-04`: Put-call parity verified.
- `P5-AC-05`: European pricing bounds verified.
- `P5-AC-06`: Delta, Gamma, Theta, Vega, Rho with explicit canonical annualized units.
- `P5-AC-07`: Analytical Greeks cross-checked against finite differences.
- `P5-AC-08`: Explicit risk-neutral drift $\mu_Q = r - q$.
- `P5-AC-09`: Exact terminal GBM distribution under $Q$.
- `P5-AC-10`: Correct option payoff and discounting.
- `P5-AC-11`: MC standard error and CLT confidence intervals validated.
- `P5-AC-12`: Reproducibility and chunked execution verified.
- `P5-AC-13`: Antithetic variates with independent pair-average SE validated.
- `P5-AC-14`: Convergence analysis ($SE = O(N^{-1/2})$) validated.
- `P5-AC-15`: Analytical vs MC agreement within `4*SE`.
- `P5-AC-16`: Phase 3–4 behavior intact.
- `P5-AC-17`: Import-linter contracts kept.
- `P5-AC-18`: Ruff clean on all Phase 5 Python files.
- `P5-AC-19`: Full backend regression suite passes.
- `P5-AC-20`: Documentation, exit criteria, and final audit complete.
