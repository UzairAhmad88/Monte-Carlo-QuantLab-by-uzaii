# Phase 2, Step 2.4 — Generation Model Specification

> **Status: `PLANNING ONLY — IMPLEMENTATION NOT AUTHORIZED`**

## 1. Approved GBM Mathematical Convention (Option A — Arithmetic Drift)
$$
\frac{dS_t}{S_t} = \mu_{\text{annual}}\,dt + \sigma_{\text{annual}}\,dW_t
$$
Exact discrete-time step solution:
$$
\ln\!\left(\frac{C_t}{C_{t-1}}\right)
= \left(\mu_{\text{annual}} - \tfrac{1}{2}\sigma_{\text{annual}}^2\right)\Delta t
+ \sigma_{\text{annual}}\sqrt{\Delta t}\,Z_t,
\qquad Z_t \sim \mathcal{N}(0, 1)
$$
- $S_0 = \text{starting\_price} > 0$, finite.
- $O_1 = S_0$; for $t \ge 2$, $O_t = C_{t-1}$.
- $\Delta t = 1 / \text{periods\_per\_year}$ (`periods_per_year > 0`, finite).
- $\mu_{\text{annual}}$ is **arithmetic drift**, NOT expected log-return drift (the $-\tfrac{1}{2}\sigma^2$ Itô correction is explicit).

## 2. Explicit `periods_per_year` Defaults (No Silent 252 Assumption)
`periods_per_year` must be supplied explicitly (recommended presets documented for callers, never silently guessed across markets):
- PSX / equity daily: `252` trading days/year (approx. equity convention).
- OTC weekday gold / FX daily: `260` weekdays/year.
- Crypto 24×7 daily: `365` calendar days/year.
- Intraday (`1h`, `15m`, `5m`, `1m`): explicit `periods_per_year` matching market hours (e.g., crypto `1h` = `8760`).

## 3. Random-Number Generation (Reproducibility)
- **Bit generator:** `numpy.random.PCG64(seed)` wrapped in `numpy.random.Generator` (matches `src/quantlab/engine/random/generators.py`).
- **Explicit seed required** (integer `0 <= seed < 2**63`, or owner decision on optional random seed — recommended: **explicit seed required** for deterministic commercial auditability!).
- **Zero global RNG state:** never calls `np.random.seed(...)` or `np.random.normal(...)`.
- **Reproducibility guarantee:** Identical parameters + seed + Python/NumPy version produce identical output. Cross-version / cross-platform bitwise identity is **not** claimed.
- `rng_algorithm = "PCG64"` and `numpy_version` are recorded in `source_metadata`.

## 4. Parameter Bounds & Numerical Safety
| Parameter | Type | Allowed Range / Rule |
|---|---|---|
| `starting_price` | `float` | Finite, `> 0.0` |
| `mu_annual` | `float` | Finite, `[-10.0, 10.0]` |
| `sigma_annual` | `float` | Finite, `[0.0, 5.0]` |
| `wick_vol_ratio` | `float` | Finite, `[0.0, 2.0]` (default `0.25`) |
| `periods_per_year` | `float` | Finite, `> 0.0` (e.g., `252`, `260`, `365`, `8760`) |
| `n_bars` | `int` | `[1, 100_000]` (hard cap `100_000`) |
| `seed` | `int` | `[0, 2**63 - 1]` (not `bool`) |

- **Zero volatility (`sigma_annual == 0.0`):** Deterministic exponential drift $C_t = C_{t-1}\exp(\mu_{\text{annual}}\Delta t)$; wick variance is `0.0`, so $H_t = \max(O_t, C_t)$ and $L_t = \min(O_t, C_t)$.
- **Overflow / underflow / non-finite guard:** Check every generated `open`, `high`, `low`, `close` with `np.isfinite(x) & (x > 0.0)`. Any failure raises non-retryable `MalformedResponseError` — **never** silently clip, clamp, or replace invalid values.
