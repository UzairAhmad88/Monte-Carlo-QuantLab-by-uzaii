import numpy as np
from numpy.random import Generator, PCG64

def create_rng(seed: int | None = None) -> Generator:
    return Generator(PCG64(seed))

def standard_normal(n_samples: int, rng: Generator) -> np.ndarray:
    if n_samples <= 0:
        raise ValueError("n_samples must be positive")
    return rng.standard_normal(n_samples)
