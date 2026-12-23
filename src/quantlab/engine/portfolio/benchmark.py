"""Benchmark-relative portfolio analytics (Phase 6, Step 6.5)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from quantlab.engine.math.covariance import covariance, pearson_correlation
from quantlab.engine.math.statistics import mean, standard_deviation, variance
from quantlab.engine.math.validation import (
    as_float64_1d,
    validate_periods_per_year,
    validate_same_shape,
)


@dataclass(frozen=True, slots=True)
class BenchmarkAnalytics:
    """Benchmark-relative historical regression and active-risk diagnostics."""

    active_returns: np.ndarray
    mean_active_return_annualized: float
    tracking_error_annualized: float
    information_ratio: float | None
    beta: float | None
    alpha_annualized: float | None
    correlation: float | None
    up_capture: float | None
    down_capture: float | None


def analyze_against_benchmark(
    portfolio_returns: Any,
    benchmark_returns: Any,
    *,
    periods_per_year: float,
    risk_free_rate_per_period: float = 0.0,
    ddof: int = 1,
) -> BenchmarkAnalytics:
    """Compute active return, tracking error, IR, beta, alpha, correlation, and capture ratios.

    Notes
    -----
    - ``up_capture`` and ``down_capture`` are computed as ratios of conditional
      **arithmetic mean** returns (``mean(rp | rb > 0) / mean(rb | rb > 0)`` and
      analogously for ``rb < 0``).
    - ``risk_free_rate_per_period`` must be a finite real scalar matching the
      observation frequency.
    """
    if (
        isinstance(risk_free_rate_per_period, (bool, complex, str, bytes))
        or risk_free_rate_per_period is None
    ):
        raise TypeError(
            "risk_free_rate_per_period must be a finite real scalar, "
            f"got {type(risk_free_rate_per_period).__name__}."
        )
    rf = float(risk_free_rate_per_period)
    if not math.isfinite(rf):
        raise ValueError(
            f"risk_free_rate_per_period must be finite, got {risk_free_rate_per_period!r}."
        )
    rp = as_float64_1d(portfolio_returns, name="portfolio_returns", min_length=max(2, ddof + 1))
    rb = as_float64_1d(benchmark_returns, name="benchmark_returns", min_length=max(2, ddof + 1))
    validate_same_shape(rp, rb, name_a="portfolio_returns", name_b="benchmark_returns")
    n_py = validate_periods_per_year(periods_per_year)

    active = rp - rb
    mean_active_ann = mean(active) * n_py
    te_period = standard_deviation(active, ddof=ddof)
    te_ann = te_period * math.sqrt(n_py)
    ir = None if te_ann == 0.0 else mean_active_ann / te_ann

    var_b = variance(rb, ddof=ddof)
    if var_b == 0.0:
        beta = None
        alpha_ann = None
        corr = None
    else:
        beta = covariance(rp, rb, ddof=ddof) / var_b
        alpha_period = (mean(rp) - rf) - beta * (mean(rb) - rf)
        alpha_ann = alpha_period * n_py
        var_p = variance(rp, ddof=ddof)
        corr = None if var_p == 0.0 else pearson_correlation(rp, rb)

    up_mask = rb > 0.0
    dn_mask = rb < 0.0
    up_cap = (
        float(mean(rp[up_mask]) / mean(rb[up_mask]))
        if np.any(up_mask) and mean(rb[up_mask]) != 0.0
        else None
    )
    dn_cap = (
        float(mean(rp[dn_mask]) / mean(rb[dn_mask]))
        if np.any(dn_mask) and mean(rb[dn_mask]) != 0.0
        else None
    )

    return BenchmarkAnalytics(
        active_returns=np.ascontiguousarray(active, dtype=np.float64),
        mean_active_return_annualized=mean_active_ann,
        tracking_error_annualized=te_ann,
        information_ratio=ir,
        beta=beta,
        alpha_annualized=alpha_ann,
        correlation=corr,
        up_capture=up_cap,
        down_capture=dn_cap,
    )
