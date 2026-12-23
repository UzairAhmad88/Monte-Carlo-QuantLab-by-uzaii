# Phase 3, Step 3.2 — Descriptive Statistics & Statistical Estimators

## 1. Purpose & Scope
Provides deterministic, side-effect-free descriptive statistics in both:
- **`quantlab.engine.math.statistics`** — pure NumPy/SciPy (`float64`, no pandas/API/DB/provider deps).
- **`quantlab.analytics.statistics`** — pandas `Series`/`DataFrame`-facing wrappers (no import from `quantlab.engine`, preserving ADR-014 `analytics_isolation`).

## 2. Public API & Conventions

| Function | Default Convention | Notes |
|---|---|---|
| `count` | `missing_policy="raise"` | Count of valid finite observations |
| `total_sum`, `mean` | Compensated `math.fsum` | Rejects `inf` always |
| `median`, `minimum`, `maximum`, `value_range` | Standard order stats | `value_range = max - min` |
| `variance`, `standard_deviation` | `ddof=1` (sample) | `ddof=0` supported for population; requires `0 <= ddof < n` |
| `quantile`, `interquartile_range` | `method="linear"` | `q` validated finite within `[0, 1]`; `IQR = Q(0.75) - Q(0.25)` |
| `skewness` | `bias=False` (adjusted Fisher–Pearson) | Requires `n >= 3` (`n >= 1` if `bias=True`); raises `ValueError` on constant samples |
| `kurtosis` | `fisher=True, bias=False` (excess, normal = `0`) | Pass `fisher=False` for Pearson (normal = `3`); requires `n >= 4` (`n >= 1` if `bias=True`); raises `ValueError` on constant samples |
| `standard_error` | `ddof=1`, `s / sqrt(n)` | Assumes i.i.d. observations; does not adjust for autocorrelation/heteroskedasticity |
| `column_summary` (`analytics` only) | Column-wise `DataFrame` | Uses uniform `ddof` and `missing_policy` across all columns |

## 3. Missing-Data & Type Safety
- Default `missing_policy="raise"` rejects `NaN` values explicitly.
- Passing `missing_policy="drop"` excludes `NaN` observations **only**; infinities always raise `ValueError`.
- Rejects `bool`, `complex`, `str`, `bytes`, `None`, and non-numeric/object `Series` dtypes.
- `column_summary` is intentionally **fail-closed**: every column must support all requested estimators; constant columns, insufficient observations, duplicate column labels, or non-finite computed results raise `ValueError` and abort the entire summary (no partial results or silent `NaN` substitution).
- Extreme finite inputs whose intermediate/final calculations exceed IEEE-754 `float64` representable range raise `ValueError` rather than returning `inf` or `NaN`.
- Caller arrays and pandas objects are never mutated.

## 4. Deferred Work
- Probability distributions & samplers (Step 3.3).
- RNG stream management (Step 3.4).
- Covariance/correlation matrices & PSD diagnostics (Step 3.5).
- Stochastic processes (Step 3.6).
- Annualization of descriptive stats (kept out of Step 3.2; explicit return annualization lives in Step 3.1).
