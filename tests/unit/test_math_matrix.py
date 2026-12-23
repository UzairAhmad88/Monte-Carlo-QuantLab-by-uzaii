"""Tests for matrix validation, eigenvalue diagnostics, and Cholesky factorization (Step 3.5)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from quantlab.engine.math import (
    cholesky_lower,
    condition_number,
    diagnose_matrix,
    is_symmetric,
    validate_square_matrix,
    validate_symmetric_matrix,
)


def test_positive_definite_diagnostics_and_cholesky_reconstruction() -> None:
    pd_mat = np.array([[4.0, 2.0], [2.0, 3.0]])
    assert is_symmetric(pd_mat) is True
    diag = diagnose_matrix(pd_mat)
    assert diag.is_positive_definite is True
    assert diag.is_psd is True
    assert diag.is_singular_psd is False
    assert diag.min_eigenvalue > 0.0

    L = cholesky_lower(pd_mat)
    assert np.allclose(np.triu(L, k=1), 0.0)
    np.testing.assert_allclose(L @ L.T, pd_mat, rtol=1e-12, atol=1e-12)
    assert condition_number(pd_mat) == pytest.approx(float(np.linalg.cond(pd_mat, 2)), rel=1e-12)


def test_singular_psd_and_indefinite_distinguished() -> None:
    singular_psd = np.array([[1.0, 1.0], [1.0, 1.0]])
    d_sing = diagnose_matrix(singular_psd)
    assert d_sing.is_psd is True
    assert d_sing.is_positive_definite is False
    assert d_sing.is_singular_psd is True
    assert condition_number(singular_psd) == math.inf
    with pytest.raises(ValueError, match="not positive definite"):
        cholesky_lower(singular_psd)

    indefinite = np.array([[1.0, 2.0], [2.0, 1.0]])
    d_ind = diagnose_matrix(indefinite)
    assert d_ind.is_psd is False
    assert d_ind.is_positive_definite is False
    assert d_ind.is_singular_psd is False
    with pytest.raises(ValueError, match="not positive definite"):
        cholesky_lower(indefinite)


def test_eigenvalue_tolerance_and_malformed_matrices() -> None:
    # Tiny floating-point negative eigenvalue inside default tol=1e-10
    tiny_neg = np.array([[1.0, 0.0], [0.0, -1e-12]])
    d = diagnose_matrix(tiny_neg, tol=1e-10)
    assert d.is_psd is True
    assert d.is_positive_definite is False
    assert d.is_singular_psd is True

    # Strict smaller tolerance flags it as non-PSD
    assert diagnose_matrix(tiny_neg, tol=1e-14).is_psd is False

    # Asymmetry rejected without silent symmetrization
    asym = np.array([[1.0, 0.2], [0.5, 1.0]])
    assert is_symmetric(asym) is False
    with pytest.raises(ValueError, match="symmetric"):
        validate_symmetric_matrix(asym)
    with pytest.raises(ValueError, match="square"):
        validate_square_matrix([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    with pytest.raises(ValueError, match="NaN"):
        validate_square_matrix([[1.0, float("nan")], [0.0, 1.0]])
    with pytest.raises(ValueError, match="infinite"):
        validate_square_matrix([[1.0, float("inf")], [0.0, 1.0]])
