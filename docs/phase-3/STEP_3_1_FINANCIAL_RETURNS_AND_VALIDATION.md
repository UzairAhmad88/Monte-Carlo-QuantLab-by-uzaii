# Phase 3, Step 3.1 — Financial Returns & Numerical Validation

## 1. Modules

- **`quantlab.engine.math.validation`** — Pure NumPy/stdlib numerical guards (`as_float64_1d`, `validate_positive_prices`, `validate_simple_returns`, `validate_positive_scalar`, `validate_non_negative_scalar`, `validate_periods_per_year`, `validate_annualization_basis`, `validate_same_shape`, `validate_finite_output`).
- **`quantlab.engine.math.returns`** — Pure NumPy `float64` return and annualization functions.
- **`quantlab.analytics.returns`** — Pandas `Series`-facing, index-aligned integration layer. Per ADR-014 (`.importlinter` contract `analytics_isolation`), `quantlab.analytics` does not import `quantlab.engine`.

## 2. Formulas & Conventions

| Quantity | Formula | Notes |
|---|---|---|
| Simple return | $R_t = P_t / P_{t-1} - 1$ | Dimensionless decimal fraction (`0.05` = +5%); requires $P > 0$ |
| Log return | $r_t = \ln(P_t) - \ln(P_{t-1})$ | Additive across time; avoids intermediate ratio overflow |
| Simple → Log | $r_t = \operatorname{log1p}(R_t)$ | Requires $R_t > -1.0$ |
| Log → Simple | $R_t = \operatorname{expm1}(r_t)$ | Overflow guard at `MAX_SAFE_LOG_RETURN = 709.0` |
| Cumulative simple | $R_{0:T} = \prod_{t=1}^T (1 + R_t) - 1$ | Uses `expm1(fsum(log1p(R)))`; returns `-1.0` if any $R_t = -1.0$ |
| Cumulative log | $r_{0:T} = \sum_{t=1}^T r_t$ | Uses compensated `math.fsum` |
| Arithmetic annualized mean | $\bar R_{\text{annual,arith}} = N \cdot \bar R_{\text{period}}$ | Linear scaling; **not** CAGR |
| Annualized volatility | $\sigma_{\text{annual}} = \sigma_{\text{period}} \sqrt{N}$ | Assumes i.i.d. returns; default `ddof=1` |
| CAGR | $(P_{\text{end}} / P_{\text{start}})^{1/Y} - 1$ | Requires explicit `elapsed_years` $Y > 0$ |

## 3. Annualization Policy

No implicit default (`252`, `260`, or `365`) exists anywhere. Callers must pass an explicit positive finite `periods_per_year` and, in engine functions, an explicit `basis` (`"trading_sessions"`, `"calendar_time"`, or `"intraday"`).

## 4. Missing Data & Index Hygiene

- Missing prices are **never** silently forward-filled, interpolated, or bridged.
- `quantlab.analytics.returns` defaults to `missing_policy="raise"`. Passing `missing_policy="preserve_nan"` leaves affected return positions as `NaN` without shifting or bridging.
- Duplicate and non-monotonic increasing indexes are rejected by default.

## 5. Numerical Precision

- Source and persisted financial values remain `Decimal` in market-data/persistence layers.
- Python `Decimal` inputs must be explicitly converted to `float64` at the caller boundary before being passed to `quantlab.engine.math` (implicit `Decimal`→`float` conversion is intentionally not performed).
- Engine numerical calculations run in IEEE-754 `float64` with explicit finite, shape, dtype, positive-domain, and overflow guards.
- Extreme negative `cagr` growth rates may asymptotically underflow to `-1.0`.
