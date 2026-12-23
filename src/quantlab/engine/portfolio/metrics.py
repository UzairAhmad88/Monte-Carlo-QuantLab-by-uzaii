"""Portfolio performance, drawdown, and risk-adjusted ratios (Step 6.4).

Conventions:
- ``periods_per_year`` must be passed explicitly (no hardcoded 252/260/365).
- ``risk_free_rate_per_period`` is the **periodic** risk-free return matching the
  observation frequency of ``returns``.
- Mathematically undefined ratios (zero volatility, zero downside deviation,
  zero max drawdown) return ``None`` rather than misleading fabricated values.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from quantlab.engine.math.returns import cagr, cumulative_simple_return
from quantlab.engine.math.statistics import mean, standard_deviation
from quantlab.engine.math.validation import (
    as_float64_1d,
    validate_periods_per_year,
)


@dataclass(frozen=True, slots=True)
class DrawdownResult:
    """Drawdown curve and peak-to-trough summary metrics."""

    drawdowns: np.ndarray
    max_drawdown: float  # non-positive fraction (e.g. -0.25 = -25%)
    peak_index: int
    trough_index: int
    max_drawdown_duration: int  # periods from peak to trough
    recovery_index: int | None


@dataclass(frozen=True, slots=True)
class PortfolioPerformanceSummary:
    """Comprehensive portfolio performance metrics with explicit conventions."""

    n_periods: int
    periods_per_year: float
    arithmetic_mean_period: float
    geometric_mean_period: float
    cagr: float
    annualized_volatility: float
    sharpe_ratio: float | None
    sortino_ratio: float | None
    calmar_ratio: float | None
    max_drawdown: float
    max_drawdown_duration: int
    recovery_index: int | None
    total_return: float


def drawdown_analysis(portfolio_returns: Any) -> DrawdownResult:
    """Compute drawdown series, max drawdown, peak-to-trough duration, and recovery index."""
    r = as_float64_1d(portfolio_returns, name="portfolio_returns", min_length=1, allow_nan=False)
    wealth = np.cumprod(1.0 + r)
    # Include initial wealth 1.0 when tracking running peak so period-0 loss is captured.
    running_peak = np.maximum.accumulate(np.concatenate(([1.0], wealth)))[1:]
    dd = (wealth / running_peak) - 1.0

    trough_idx = int(np.argmin(dd))
    max_dd = float(dd[trough_idx])
    peak_wealth = float(running_peak[trough_idx])
    # Find last index <= trough_idx achieving peak_wealth (or -1 if initial wealth 1.0).
    if peak_wealth == 1.0 and np.max(wealth[: trough_idx + 1]) < 1.0:
        peak_idx = -1
    else:
        matches = np.where(wealth[: trough_idx + 1] >= peak_wealth)[0]
        peak_idx = int(matches[-1]) if matches.size > 0 else -1

    duration = trough_idx - peak_idx
    recovery_idx: int | None = None
    if max_dd < 0.0 and trough_idx + 1 < wealth.size:
        rec = np.where(wealth[trough_idx + 1 :] >= peak_wealth)[0]
        if rec.size > 0:
            recovery_idx = trough_idx + 1 + int(rec[0])

    return DrawdownResult(
        drawdowns=np.ascontiguousarray(dd, dtype=np.float64),
        max_drawdown=max_dd,
        peak_index=peak_idx,
        trough_index=trough_idx,
        max_drawdown_duration=duration,
        recovery_index=recovery_idx,
    )


def _validate_finite_scalar(value: Any, *, name: str) -> float:
    if isinstance(value, (bool, complex, str, bytes)) or value is None:
        raise TypeError(f"{name} must be a finite real scalar, got {type(value).__name__}.")
    coerced = float(value)
    if not math.isfinite(coerced):
        raise ValueError(f"{name} must be finite, got {value!r}.")
    return coerced


def sharpe_ratio(
    portfolio_returns: Any,
    *,
    periods_per_year: float,
    risk_free_rate_per_period: float = 0.0,
    ddof: int = 1,
) -> float | None:
    """Compute annualized Sharpe ratio ``sqrt(N) * mean(R - r_f) / std(R - r_f, ddof)``."""
    r = as_float64_1d(portfolio_returns, name="portfolio_returns", min_length=ddof + 1)
    n_py = validate_periods_per_year(periods_per_year)
    rf = _validate_finite_scalar(risk_free_rate_per_period, name="risk_free_rate_per_period")
    excess = r - rf
    vol = standard_deviation(excess, ddof=ddof)
    if vol == 0.0:
        return None
    return math.sqrt(n_py) * (mean(excess) / vol)


def sortino_ratio(
    portfolio_returns: Any,
    *,
    periods_per_year: float,
    target_return_per_period: float = 0.0,
) -> float | None:
    """Compute annualized Sortino ratio using target downside deviation ``sqrt(mean(min(R-t,0)^2))``."""
    r = as_float64_1d(portfolio_returns, name="portfolio_returns", min_length=1)
    n_py = validate_periods_per_year(periods_per_year)
    target = _validate_finite_scalar(target_return_per_period, name="target_return_per_period")
    diff = r - target
    downside = np.minimum(diff, 0.0)
    dd_dev = math.sqrt(math.fsum(float(x * x) for x in downside) / diff.size)
    if dd_dev == 0.0:
        return None
    return math.sqrt(n_py) * (mean(diff) / dd_dev)


def calmar_ratio(
    portfolio_returns: Any,
    *,
    periods_per_year: float,
) -> float | None:
    """Compute Calmar ratio ``CAGR / |max_drawdown|`` (``None`` if ``max_drawdown == 0``)."""
    r = as_float64_1d(portfolio_returns, name="portfolio_returns", min_length=1)
    n_py = validate_periods_per_year(periods_per_year)
    dd = drawdown_analysis(r)
    if dd.max_drawdown == 0.0:
        return None
    total = cumulative_simple_return(r)
    end_wealth = 1.0 + total
    if end_wealth <= 0.0:
        return None
    ann_cagr = cagr(1.0, end_wealth, elapsed_years=r.size / n_py)
    return ann_cagr / abs(dd.max_drawdown)


def portfolio_performance_summary(
    portfolio_returns: Any,
    *,
    periods_per_year: float,
    risk_free_rate_per_period: float = 0.0,
    ddof: int = 1,
) -> PortfolioPerformanceSummary:
    """Compute full portfolio performance summary with explicit annualization."""
    r = as_float64_1d(portfolio_returns, name="portfolio_returns", min_length=max(2, ddof + 1))
    n_py = validate_periods_per_year(periods_per_year)
    total = cumulative_simple_return(r)
    end_wealth = 1.0 + total
    if end_wealth <= 0.0:
        raise ValueError("Total wealth <= 0; geometric mean and CAGR are undefined.")
    geom_mean = math.expm1(math.log(end_wealth) / r.size)
    ann_cagr = cagr(1.0, end_wealth, elapsed_years=r.size / n_py)
    ann_vol = standard_deviation(r, ddof=ddof) * math.sqrt(n_py)
    dd = drawdown_analysis(r)
    return PortfolioPerformanceSummary(
        n_periods=int(r.size),
        periods_per_year=n_py,
        arithmetic_mean_period=mean(r),
        geometric_mean_period=geom_mean,
        cagr=ann_cagr,
        annualized_volatility=ann_vol,
        sharpe_ratio=sharpe_ratio(
            r,
            periods_per_year=n_py,
            risk_free_rate_per_period=risk_free_rate_per_period,
            ddof=ddof,
        ),
        sortino_ratio=sortino_ratio(
            r,
            periods_per_year=n_py,
            target_return_per_period=risk_free_rate_per_period,
        ),
        calmar_ratio=calmar_ratio(r, periods_per_year=n_py),
        max_drawdown=dd.max_drawdown,
        max_drawdown_duration=dd.max_drawdown_duration,
        recovery_index=dd.recovery_index,
        total_return=total,
    )
