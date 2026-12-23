"""Phase 6 — Portfolio Analytics Engine (pure NumPy/SciPy, ADR-002 / ADR-014)."""

from quantlab.engine.portfolio.allocation import ConcentrationMetrics, analyze_concentration
from quantlab.engine.portfolio.benchmark import BenchmarkAnalytics, analyze_against_benchmark
from quantlab.engine.portfolio.contracts import PortfolioConfig, validate_return_matrix
from quantlab.engine.portfolio.metrics import (
    DrawdownResult,
    PortfolioPerformanceSummary,
    calmar_ratio,
    drawdown_analysis,
    portfolio_performance_summary,
    sharpe_ratio,
    sortino_ratio,
)
from quantlab.engine.portfolio.rebalancing import RebalanceResult, compute_rebalance_trades
from quantlab.engine.portfolio.returns import (
    BuyAndHoldResult,
    buy_and_hold_portfolio_returns,
    portfolio_cumulative_return,
    portfolio_wealth_index,
    rebalanced_portfolio_returns,
)
from quantlab.engine.portfolio.risk import (
    RiskContributionResult,
    portfolio_covariance_and_correlation,
    portfolio_variance,
    portfolio_volatility,
    risk_contributions,
)
from quantlab.engine.portfolio.simulation import PortfolioMCResult, simulate_portfolio_gbm

__all__ = [
    "BenchmarkAnalytics",
    "BuyAndHoldResult",
    "ConcentrationMetrics",
    "DrawdownResult",
    "PortfolioConfig",
    "PortfolioMCResult",
    "PortfolioPerformanceSummary",
    "RebalanceResult",
    "RiskContributionResult",
    "analyze_against_benchmark",
    "analyze_concentration",
    "buy_and_hold_portfolio_returns",
    "calmar_ratio",
    "compute_rebalance_trades",
    "drawdown_analysis",
    "portfolio_covariance_and_correlation",
    "portfolio_cumulative_return",
    "portfolio_performance_summary",
    "portfolio_variance",
    "portfolio_volatility",
    "portfolio_wealth_index",
    "rebalanced_portfolio_returns",
    "risk_contributions",
    "sharpe_ratio",
    "simulate_portfolio_gbm",
    "sortino_ratio",
    "validate_return_matrix",
]
