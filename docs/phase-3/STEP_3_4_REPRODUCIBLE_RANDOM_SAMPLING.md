# Phase 3, Step 3.4 — Reproducible Random Sampling & RNG Infrastructure

## 1. Architecture
Extends the existing `quantlab.engine.random.generators` module (no competing RNG framework):
- BitGenerator: **`PCG64`** wrapped in `numpy.random.Generator`.
- **`create_rng(seed)`**: creates `Generator(PCG64(seed))` from an explicit non-negative `int` or `SeedSequence`.
- **`spawn_rngs(root_seed, count)`**: derives `count` independent child generators via `SeedSequence.spawn(count)`.
- **`derive_named_rng(root_seed, name)`**: derives deterministic, **order-independent** named streams using SHA-256 entropy (never Python's randomized `hash()`).
- **`validate_rng` / `validate_sample_size`**: enforces explicit `Generator` ownership and strict non-negative integer shapes.

## 2. Distribution Sampling API
All 8 Step 3.3 distributions expose keyword-only explicit-generator sampling:
```python
dist.sample(rng=create_rng(42), size=10_000)
```
- Continuous (`Normal`, `Lognormal`, `StudentT`, `Uniform`, `Exponential`) return `float` when `size=None` and `float64` `ndarray` otherwise.
- Discrete (`Bernoulli`, `Binomial`, `Poisson`) return `int` when `size=None` and `int64` `ndarray` otherwise.
- **No implicit generator creation or global RNG state** (`np.random.seed`, etc.).

## 3. Guarantees & Limitations
- **Reproducibility:** identical seed, BitGenerator (`PCG64`), NumPy version, platform, and sampling order yield identical sequences.
- **Not cryptographic:** do not use for security tokens, keys, or passwords.
- Phase 4 will consume `spawn_rngs` / `derive_named_rng` for path-grid Monte Carlo simulation and variance reduction.
