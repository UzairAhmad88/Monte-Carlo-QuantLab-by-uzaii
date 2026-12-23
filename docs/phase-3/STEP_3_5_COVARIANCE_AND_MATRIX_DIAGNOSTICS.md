# Phase 3, Step 3.5 — Covariance & Matrix Diagnostics

## 1. Modules
- **`quantlab.engine.math.matrix`** — 2D/square/symmetry validation, eigenvalue-based `MatrixDiagnostics` (`is_psd`, `is_positive_definite`, `is_singular_psd`), `condition_number`, and lower-triangular `cholesky_lower` (zero silent jitter).
- **`quantlab.engine.math.covariance`** — `covariance`, `covariance_matrix`, `pearson_correlation`, and `correlation_matrix` (rows = observations, columns = variables).

## 2. Conventions
- Default `ddof=1` (sample covariance); `ddof=0` supported for population covariance.
- Missing data defaults to `missing_policy="raise"`; `missing_policy="drop"` performs complete-case row deletion. Infinities always raise `ValueError`.
- Pairwise deletion is intentionally **not** used because pairwise-deleted matrices can lose positive semidefiniteness.
- Zero-variance columns raise `ValueError` in correlation functions (never silently invented).
- Eigenvalue tolerance default: `DEFAULT_EIGENVALUE_TOL = 1e-10` (distinguishes positive definite, singular PSD, and indefinite matrices).
- `condition_number` uses NumPy 2-norm by default with SVD-based, scale-invariant numerical-rank detection (`tol = max(m, n) * eps * s_max` unless explicit `rank_tol` is given). Exact and BLAS-rounded rank-deficient matrices return `+inf` consistently across platforms; numerically full-rank matrices (including ill-conditioned ones) return their finite condition number.
- `cholesky_lower` returns lower-triangular `L` with `L @ L.T == A` and never adds silent diagonal jitter.

## 3. Deferred Work
- Regularized Cholesky, Higham nearest-PD repair, shrinkage, and correlated multivariate simulation are deferred to later steps/phases.
