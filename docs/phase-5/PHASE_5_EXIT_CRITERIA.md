# Phase 5 Exit Criteria Matrix

| ID | Status | Evidence |
|---|---|---|
| `P5-AC-01` | **PASS** | `contracts.py`, `test_contract_validation_and_negative_rates` |
| `P5-AC-02` | **PASS** | `black_scholes.py`, Hull benchmark `10.450583572185565` / `5.573526022256971` |
| `P5-AC-03` | **PASS** | `T==0` and `sigma==0` checks in `test_black_scholes_reference_limiting_cases_parity_and_bounds` |
| `P5-AC-04` | **PASS** | Put-call parity grid (`< 1e-11`) |
| `P5-AC-05` | **PASS** | No-arbitrage bounds grid (`1e-11`) |
| `P5-AC-06` | **PASS** | `greeks.py` (`OptionGreeks`, canonical annualized units documented) |
| `P5-AC-07` | **PASS** | `test_analytical_greeks_match_finite_differences` (6 call/put × strike cases) |
| `P5-AC-08` | **PASS** | `RiskNeutralMCConfig.risk_neutral_drift == r - q` |
| `P5-AC-09` | **PASS** | `monte_carlo.py` exact log-space terminal GBM under `Q` |
| `P5-AC-10` | **PASS** | Single discount `exp(-r*T)` applied once to payoff |
| `P5-AC-11` | **PASS** | Sample `SE = s/sqrt(eff_n)` and normal CLT CI |
| `P5-AC-12` | **PASS** | Chunked `spawn_rngs(root_seed, n_chunks)` + identical repeat assertion |
| `P5-AC-13` | **PASS** | Antithetic `(Z, -Z)` pair-average SE strictly lower than plain MC |
| `P5-AC-14` | **PASS** | `convergence_analysis` `(2k, 8k, 32k)` SE ratio within `(3.0, 5.2)` |
| `P5-AC-15` | **PASS** | 6 benchmark cases across ITM/ATM/OTM, dividends, negative rates within `4*SE` |
| `P5-AC-16` | **PASS** | Zero Phase 3–4 files modified; full suite passes |
| `P5-AC-17` | **PASS** | `lint-imports`: `11 kept, 0 broken` |
| `P5-AC-18` | **PASS** | `ruff check`: `All checks passed!` on all Phase 5 Python files |
| `P5-AC-19` | **PASS** | Full backend `pytest -q` passes (9 PG tests skipped locally; no local PG 16) |
| `P5-AC-20` | **PASS** | Docs under `docs/phase-5/` and `docs/audits/PHASE_5_FINAL_CLOSURE_AUDIT.md` |
