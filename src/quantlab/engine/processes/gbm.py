import numpy as np
from numpy.random import Generator

def simulate_gbm_terminal(spot: float, drift: float, volatility: float,
                          maturity: float, n_paths: int, rng: Generator) -> np.ndarray:
    """Exact terminal GBM simulation; caller chooses physical or risk-neutral drift."""
    if spot <= 0 or volatility < 0 or maturity < 0 or n_paths <= 0:
        raise ValueError("Invalid GBM parameters")
    z = rng.standard_normal(n_paths)
    return spot * np.exp((drift - 0.5 * volatility**2) * maturity
                         + volatility * np.sqrt(maturity) * z)
