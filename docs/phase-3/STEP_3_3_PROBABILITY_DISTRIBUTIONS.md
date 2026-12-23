# Phase 3, Step 3.3 — Probability Distributions

## 1. Purpose & Scope
Provides immutable, pure numerical probability distribution objects in `quantlab.engine.math.distributions` (no pandas, API, DB, or provider dependencies; ADR-002 / ADR-014).

**Explicit boundary:** Random sampling (`sample` / `rvs`), RNG streams, and generator ownership are **excluded** and deferred to Step 3.4.

## 2. Implemented Distributions

### Continuous (`pdf`, `cdf`, `ppf`, `support`, moments)
| Class | Parameters | Support | Notes |
|---|---|---|---|
| `Normal` | `mu=0.0`, `sigma=1.0` (`sigma > 0`) | `(-inf, +inf)` | Gaussian location-scale |
| `Lognormal` | `mu=0.0`, `sigma=1.0` (`sigma > 0`) | `(0, +inf)` | **Log-space** parameters ($\ln X \sim N(\mu, \sigma^2)$), not arithmetic mean/std |
| `StudentT` | `df > 0` | `(-inf, +inf)` | Mean ($\nu>1$), var/std ($\nu>2$), skew ($\nu>3$), excess kurtosis ($\nu>4$); otherwise `None` |
| `Uniform` | `low=0.0`, `high=1.0` (`high > low`) | `[low, high]` | Excess kurtosis `-1.2` |
| `Exponential` | `rate=1.0` (`rate > 0`) | `[0, +inf)` | **Rate** parameterization (`scale = 1 / rate`) |

### Discrete (`pmf`, `cdf`, `ppf`, `support`, moments)
| Class | Parameters | Support | Notes |
|---|---|---|---|
| `Bernoulli` | `p in [0, 1]` | `{0, 1}` | Skewness/excess kurtosis `None` when `p in {0, 1}` |
| `Binomial` | strict `int n >= 0`, `p in [0, 1]` | `{0, ..., n}` | Skewness/excess kurtosis `None` when variance is `0` |
| `Poisson` | `rate > 0` | `{0, 1, 2, ...}` | `rate == 0` rejected (degenerate point mass) |

## 3. Conventions & Validation
- Continuous distributions expose `pdf` (never `pmf`); discrete distributions expose `pmf` (never `pdf`).
- Kurtosis is always **Fisher excess kurtosis** (normal = `0.0`).
- Mathematically undefined moments return `None` (never `NaN` or `inf`).
- `ppf` requires finite `q in [0, 1]`; `NaN` inputs are rejected everywhere.
- Validation verified independently against `scipy.stats` (`rtol=1e-12`).
