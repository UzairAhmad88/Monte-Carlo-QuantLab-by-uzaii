import numpy as np

def european_call_payoff(terminal_prices: np.ndarray, strike: float) -> np.ndarray:
    if strike <= 0:
        raise ValueError("strike must be positive")
    return np.maximum(terminal_prices - strike, 0.0)

def european_put_payoff(terminal_prices: np.ndarray, strike: float) -> np.ndarray:
    if strike <= 0:
        raise ValueError("strike must be positive")
    return np.maximum(strike - terminal_prices, 0.0)

def discounted_mean(payoffs: np.ndarray, risk_free_rate: float, maturity: float) -> float:
    if maturity < 0 or payoffs.size == 0:
        raise ValueError("Invalid maturity or empty payoffs")
    return float(np.exp(-risk_free_rate * maturity) * np.mean(payoffs))
