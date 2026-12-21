import numpy as np

def _validate(losses: np.ndarray, confidence: float):
    if losses.size == 0 or not 0 < confidence < 1 or not np.all(np.isfinite(losses)):
        raise ValueError("Invalid losses or confidence level")

def historical_var(losses: np.ndarray, confidence: float = 0.95) -> float:
    """Empirical loss quantile; positive values represent losses."""
    _validate(losses, confidence)
    return float(np.quantile(losses, confidence, method="linear"))

def historical_expected_shortfall(losses: np.ndarray, confidence: float = 0.95) -> float:
    _validate(losses, confidence)
    threshold = np.quantile(losses, confidence, method="linear")
    return float(np.mean(losses[losses >= threshold]))
