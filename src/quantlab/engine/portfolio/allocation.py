"""Portfolio allocation and concentration metrics (Phase 6, Step 6.6)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from quantlab.engine.math.validation import as_float64_1d
from quantlab.engine.portfolio.risk import portfolio_volatility


@dataclass(frozen=True, slots=True)
class ConcentrationMetrics:
    """Position concentration and diversification diagnostics."""

    largest_position: float
    top_n_concentration: float
    hhi: float
    effective_n_holdings: float
    diversification_ratio: float | None = None


def analyze_concentration(
    weights: Any,
    *,
    top_n: int = 3,
    cov_matrix: Any | None = None,
) -> ConcentrationMetrics:
    """Compute concentration metrics using absolute weights for gross-exposure consistency."""
    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n <= 0:
        raise ValueError(f"top_n must be a positive integer, got {top_n!r}.")
    w = as_float64_1d(weights, name="weights", min_length=1, allow_nan=False)
    gross = float(np.sum(np.abs(w)))
    if gross == 0.0:
        raise ValueError("weights must have non-zero gross exposure.")
    norm_abs = np.abs(w) / gross
    sorted_w = np.sort(norm_abs)[::-1]
    largest = float(sorted_w[0])
    top_n_val = float(np.sum(sorted_w[: min(top_n, sorted_w.size)]))
    hhi = float(np.sum(norm_abs * norm_abs))
    eff_n = 1.0 / hhi

    div_ratio: float | None = None
    if cov_matrix is not None:
        # Validate symmetry, PSD, and exact (n_assets, n_assets) shape first.
        port_vol = portfolio_volatility(w, cov_matrix)
        cov = np.asarray(cov_matrix, dtype=np.float64)
        indiv_vols = np.sqrt(np.maximum(np.diag(cov), 0.0))
        weighted_vol = float(np.sum(np.abs(w) * indiv_vols))
        div_ratio = math.inf if port_vol == 0.0 else weighted_vol / port_vol

    return ConcentrationMetrics(
        largest_position=largest,
        top_n_concentration=top_n_val,
        hhi=hhi,
        effective_n_holdings=eff_n,
        diversification_ratio=div_ratio,
    )
