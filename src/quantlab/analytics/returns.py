import numpy as np
import pandas as pd

def simple_returns(prices: pd.Series) -> pd.Series:
    return prices.pct_change().dropna()

def log_returns(prices: pd.Series) -> pd.Series:
    if (prices.dropna() <= 0).any():
        raise ValueError("Prices must be positive")
    return np.log(prices / prices.shift(1)).dropna()

def annualized_volatility(returns: pd.Series, periods_per_year: int) -> float:
    if periods_per_year <= 0:
        raise ValueError("periods_per_year must be positive")
    return float(returns.std(ddof=1) * np.sqrt(periods_per_year))
