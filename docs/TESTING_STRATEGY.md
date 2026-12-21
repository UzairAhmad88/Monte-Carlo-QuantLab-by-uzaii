# Testing Strategy

## 1. Layers

| Layer | Location | Tooling | Runs in CI |
|---|---|---|---|
| Unit | `tests/unit` | pytest | every push |
| Numerical / mathematical | `tests/mathematical` | pytest (+ hypothesis for properties) | every push |
| Statistical (seeded) | `tests/mathematical` (marker `statistical`) | pytest | every push (fixed seeds) |
| Financial benchmarks | `tests/benchmarks` (marker `benchmark`) | pytest; values from MODEL_VALIDATION §3 | every push |
| Integration (DB, API, adapters with recorded fixtures) | `tests/integration` | pytest, httpx, Postgres service container | every push |
| Provider smoke (live) | `tests/smoke` (marker `live`) | pytest | manual / scheduled only, never blocking CI |
| Frontend unit/component | `apps/web/src/**/*.test.tsx` | Vitest, Testing Library | every push |
| End-to-end | `apps/web/e2e` | Playwright (+ axe accessibility) | every push to main |
| Security | `tests/security` | pytest, dependency audit, secret scan | every push |
| Performance | `tests/performance` | pytest-benchmark | scheduled, on reference hardware |

## 2. Rules

- Never weaken, skip or delete a test to make CI pass. A failing test is investigated to root cause.
- CI never depends on a live provider (NFR-10).
- Every bug fix adds a regression test that fails before the fix.
- Engine coverage target ≥ 95% lines/branches; overall ≥ 85%. Coverage is necessary, not sufficient.
- Phase 0 baseline: 9/10 passing; the failure (`test_valid_ohlcv`) is a pandas-3 resolution assertion (F-03).

## 3. Numerical tolerance policy

1. **Deterministic closed forms** (e.g. Black–Scholes): `abs ≤ 1e-8` or `rel ≤ 1e-10` against independent
   references, unless an algorithmic limit is documented.
2. **Monte Carlo estimates vs known truth**: assert `|θ̂ − θ| ≤ k · SE` with **k = 4** for single
   assertions (two-sided false-failure probability ≈ 6.3e-5). With fixed seeds the test is deterministic; `k`
   guards against seed-specific luck when seeds change. Tolerances expressed as a fixed relative error (e.g. the
   scaffold's `rel=0.012` ≈ 23·SE, F-06) are not allowed for MC tests.
3. **Families of statistical tests**: use a Bonferroni-adjusted `k` so the family-wise false-failure rate stays
   below 1e-3.
4. **Convergence-rate tests**: regress `log SE` on `log N`; slope must be within `−0.5 ± 0.05`.
5. Every tolerance in code has a comment citing this section or explaining its derivation.

## 4. Reproducibility tests

- Same seed and manifest → bit-identical arrays on the same platform and library versions.
- Results independent of worker count (via `SeedSequence.spawn`).

## 5. Data tests

Each quality rule (FR-MD-06) has positive and negative fixtures, including NaN rows (F-01), duplicates, missing
sessions per calendar, OHLC inconsistency, non-positive prices, and timezone edge cases (PSX vs UTC vs New York DST).

## 6. Fixtures

Recorded provider responses are stored under `tests/fixtures/<provider>/`. They contain only data whose licence
permits storage in a repository; otherwise use synthetic data with the same schema.
