# Phase 2, Step 2.4 — Security & Resource Limits

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Resource Limits
| Limit | Default | Hard Maximum | Notes |
|---|---:|---:|---|
| `n_bars` | caller-specified | `100_000` | Matches `PHASE_2_PROVIDER_ADAPTER_SPECIFICATION.md §5` |
| `n_paths` | `1` *(single OHLCV series only)* | `1` | Multi-path Monte Carlo stays in `quantlab.engine` |
| `starting_price` | required | Finite `> 0.0` | Rejects `0`, negative, `NaN`, `Inf` |
| `mu_annual` | required | `[-10.0, 10.0]` | Finite only |
| `sigma_annual` | required | `[0.0, 5.0]` | Finite only |
| `wick_vol_ratio` | `0.25` | `[0.0, 2.0]` | Finite only |
| `seed` | required | `[0, 2**63 - 1]` | `int` (not `bool`) |

*Memory estimate:* `100,000` bars × ~200 bytes/raw record ≈ 20–40 MB transient (safe for synchronous MVP without async job orchestration).

## 2. Security Guarantees
- **Zero global RNG state** (isolated `Generator(PCG64(seed))` per request).
- **Zero network, filesystem, DB, or `eval`/`exec` calls.**
- **No silent fallback** to real providers or synthetic-as-real relabelling.
- **No secret handling** (`requires_auth = False`).
- **Strict JSON safety:** `RawBarRecord.payload` and `source_metadata` pass through Step 2.2 `freeze_json_value` (`NaN`/`Inf`/`-Inf` rejected).
