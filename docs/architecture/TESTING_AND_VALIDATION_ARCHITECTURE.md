# Testing and Validation Architecture

Extends `docs/TESTING_STRATEGY.md` and `docs/MODEL_VALIDATION.md` with the architectural placement this
review's Task I requires: **where** each test layer lives, and **what it depends on**, so the independence
boundaries established elsewhere in this folder are actually exercised by the test suite, not merely asserted
in prose.

## 1. Test layers and their infrastructure dependencies

| Layer | Depends on | Enabled by |
|---|---|---|
| Unit (engine) | Nothing — no DB, no HTTP, no network | `QUANT_ENGINE_ARCHITECTURE.md §1`'s pure-function boundary |
| Mathematical/property-based (engine) | Nothing | Same boundary; `hypothesis`-style generators exercise the engine's documented input constraints directly |
| Statistical (engine, seeded) | Nothing, fixed seeds | Same boundary; deterministic because seeds are always explicit (`QUANT_ENGINE_ARCHITECTURE.md §4`) |
| Financial benchmark (engine vs. analytic references) | Nothing | Same boundary; references already recorded in `docs/MODEL_VALIDATION.md §3` |
| Unit (market data normalization/validation) | Nothing — pure transforms over DataFrames/records | `MARKET_DATA_ARCHITECTURE.md §1`'s single shared normalization/validation implementation |
| Integration (adapters, DB, API) | A test database (ephemeral, per-run) and **recorded fixtures**, never a live provider call | `docs/market-data/PROVIDER_ADAPTER_SPECIFICATION.md`'s typed contract — an adapter's recorded fixture conforms to the same response schema a real call would, so the test exercises the same normalization path |
| API (contract tests) | A test database; the API process itself (in-process test client, e.g., FastAPI's `TestClient`, already used for the 2 existing tests) | `API_ARCHITECTURE.md`'s schema/error conventions — a contract test asserts the problem+json shape, not only a status code |
| Frontend unit/component | Nothing beyond a DOM test environment | `FRONTEND_ARCHITECTURE.md §6`'s single API-client boundary — a component test mocks the typed client, not raw `fetch` |
| End-to-end | A running (test-configured) API + Web + test database | Exercises a full `docs/product/USER_WORKFLOWS.md` workflow (A–E) end to end |
| Security | A test database, test accounts | `SECURITY_ARCHITECTURE.md §4`'s isolation pattern — a security test asserts user A cannot read user B's data via any endpoint, which only works if the repository-level scoping (§4 there) genuinely exists to test |
| Performance | A declared reference hardware profile (per `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md PRD-NFR-006/008`, "proposed — requires benchmarking") | `SIMULATION_EXECUTION_ARCHITECTURE.md`'s job model — a performance test measures job latency end to end, not only the engine's raw compute time |
| Reproducibility | A stored run manifest (ADR-012) | `QUANT_ENGINE_ARCHITECTURE.md §4/§6`'s seed-injection and model-versioning rules — reproducibility is testable only because the engine never generates its own hidden seed |

## 2. Quantitative computation flow, as a testing concern (Diagram 3, reused from the quant-engine review)

```mermaid
graph LR
    subgraph Test["What a mathematical-benchmark test exercises"]
        Spec["SimulationSpec / OptionContract<br/>(typed input)"]
        Seed["Generator(seed)<br/>(explicit, test-controlled)"]
        EngineCall["Engine function call<br/>(pure, no I/O)"]
        Result["Typed result<br/>(mean, SE, CI, price, Greeks)"]
        Benchmark["Independent analytic reference<br/>(docs/MODEL_VALIDATION.md §3)"]
    end
    Spec --> EngineCall
    Seed --> EngineCall
    EngineCall --> Result
    Result -->|"assert |Result - Benchmark| <= k·SE"| Benchmark

    classDef proposed fill:#eef,stroke:#446,stroke-dasharray: 3 3;
    class Spec,Seed,EngineCall,Result,Benchmark proposed;
```

This diagram makes explicit why the independence boundary matters for testing specifically: every node above
is reachable with **zero infrastructure** — no database, no HTTP server — which is what makes the "tests must
not merely confirm that code executes" requirement achievable: the benchmark comparison is a real numerical
assertion against an independently-computed reference value (already demonstrated practically in this
project's own Phase 0 work — the Black–Scholes reference values independently computed and recorded in
`docs/MODEL_VALIDATION.md §3`), not a smoke test.

## 3. "Tests must not merely confirm execution" — the concrete rule this review adds

Every test for a quantitative function must assert against either (a) an independent closed-form value, (b) a
documented statistical property (e.g., `Var[S_T]`'s closed form, currently **not tested at all** per the
Step 0.1 audit finding on the GBM test's weak coverage), or (c) a convergence-rate property (`SE ∝ N^{-1/2}`,
`docs/TESTING_STRATEGY.md §3.4`) — never only "the function returned without raising and the result's sign
looks plausible." This directly operationalizes `docs/TESTING_STRATEGY.md §3`'s tolerance policy, which
already exists; this review's contribution is tying it to the architecture (§1's layer table) so it is clear
*where* such a test lives and *what it needs* to run.

## 4. Property-based testing — where it fits

Recommended specifically for the engine's input-validation boundary (`QUANT_ENGINE_ARCHITECTURE.md §4`): e.g.,
"for any `spot > 0, volatility ≥ 0, maturity ≥ 0, n_paths > 0`, `simulate_gbm_terminal` never raises and never
returns a non-positive price" is a property-based test, complementary to (not a replacement for) the
benchmark-based tests in §2 — properties catch edge-case regressions across the whole input domain; benchmarks
catch the specific numerical-correctness regressions properties alone would miss.

## 5. Numerical stability and performance tests — architectural placement

Numerical stability tests (e.g., behavior near `σ → 0`, `T → 0`, already anticipated as edge cases in
`docs/MATHEMATICAL_SPECIFICATION.md §5`) live alongside the engine's unit tests, same zero-infrastructure
tier. Performance tests live one tier up, at the **job** level (`SIMULATION_EXECUTION_ARCHITECTURE.md`), since
the product's performance commitments (`docs/product/NON_FUNCTIONAL_REQUIREMENTS.md PRD-NFR-006`) are about
end-to-end job latency, not raw engine throughput in isolation — a fast engine function behind a slow job
pipeline would still fail the product's actual requirement.

## 6. CI dependency note

Per `docs/TESTING_STRATEGY.md §1/§2`: integration tests use a test database (ephemeral per CI run, e.g., a
service container) and recorded fixtures; **CI never calls a live provider** — already specified, and
unchanged by this review, but restated here because it is what makes the layer table in §1 actually achievable
in an automated pipeline rather than only in a developer's own manual testing.
