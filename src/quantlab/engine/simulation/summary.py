"""Monte Carlo simulation summary statistics and CLT confidence intervals (Step 4.5).

Reuses Phase 3 ``quantlab.engine.math.statistics`` directly.
Every summary explicitly distinguishes sample estimates, standard error, and
two-sided CLT confidence interval (assuming i.i.d. finite-variance simulation paths).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from quantlab.engine.math.distributions import Normal
from quantlab.engine.math.statistics import (
    maximum,
    mean,
    minimum,
    quantile,
    standard_deviation,
    standard_error,
    variance,
)
from quantlab.engine.math.validation import as_float64_1d


@dataclass(frozen=True, slots=True)
class TerminalSummary:
    """Summary of terminal Monte Carlo sample values (NOT exact theoretical values)."""

    n_paths: int
    mean: float
    variance: float
    std: float
    minimum: float
    maximum: float
    q05: float
    q50: float
    q95: float
    standard_error: float
    confidence_level: float
    ci_low: float
    ci_high: float
    ddof: int


def summarize_terminal_values(
    values: Any,
    *,
    confidence_level: float = 0.95,
    ddof: int = 1,
) -> TerminalSummary:
    """Summarize 1D terminal Monte Carlo values with standard error and CLT CI."""
    if isinstance(confidence_level, (bool, complex, str, bytes)) or confidence_level is None:
        raise TypeError("confidence_level must be a real float in (0, 1).")
    alpha_conf = float(confidence_level)
    if not math.isfinite(alpha_conf) or alpha_conf <= 0.0 or alpha_conf >= 1.0:
        raise ValueError(f"confidence_level must be strictly inside (0, 1), got {confidence_level!r}.")

    arr = as_float64_1d(values, name="values", min_length=max(2, ddof + 1), allow_nan=False)
    m = mean(arr)
    v = variance(arr, ddof=ddof)
    s = standard_deviation(arr, ddof=ddof)
    se = standard_error(arr, ddof=ddof)
    z_crit = float(Normal().ppf(0.5 + 0.5 * alpha_conf))
    half_width = z_crit * se

    return TerminalSummary(
        n_paths=int(arr.size),
        mean=m,
        variance=v,
        std=s,
        minimum=minimum(arr),
        maximum=maximum(arr),
        q05=quantile(arr, 0.05),
        q50=quantile(arr, 0.50),
        q95=quantile(arr, 0.95),
        standard_error=se,
        confidence_level=alpha_conf,
        ci_low=m - half_width,
        ci_high=m + half_width,
        ddof=ddof,
    )
