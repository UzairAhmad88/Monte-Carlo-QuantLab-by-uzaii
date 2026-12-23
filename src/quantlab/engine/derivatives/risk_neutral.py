"""Explicit risk-neutral Monte Carlo pricing configuration (Phase 5)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from quantlab.engine.derivatives.contracts import EuropeanOptionContract


@dataclass(frozen=True, slots=True)
class RiskNeutralMCConfig:
    """Validated immutable configuration for European option Monte Carlo pricing under ``Q``.

    Enforces ``mu_Q = r - q`` directly from the ``EuropeanOptionContract`` so physical
    drift cannot be accidentally substituted for risk-neutral valuation.
    """

    contract: EuropeanOptionContract
    n_paths: int
    root_seed: int
    chunk_size: int | None = None
    antithetic: bool = False
    confidence_level: float = 0.95

    def __post_init__(self) -> None:
        if not isinstance(self.contract, EuropeanOptionContract):
            raise TypeError(
                f"contract must be a EuropeanOptionContract, got {type(self.contract).__name__}."
            )
        if isinstance(self.n_paths, bool) or not isinstance(self.n_paths, (int, np.integer)):
            raise TypeError("n_paths must be a strict positive integer.")
        n_paths = int(self.n_paths)
        if n_paths <= 0:
            raise ValueError(f"n_paths must be strictly positive, got {n_paths}.")
        if isinstance(self.antithetic, bool) is False:
            raise TypeError("antithetic must be a bool.")
        if self.antithetic and n_paths % 2 != 0:
            raise ValueError("n_paths must be even when antithetic=True.")
        if isinstance(self.root_seed, bool) or not isinstance(self.root_seed, (int, np.integer)):
            raise TypeError("root_seed must be a strict non-negative integer.")
        seed = int(self.root_seed)
        if seed < 0:
            raise ValueError(f"root_seed must be non-negative, got {seed}.")
        if self.chunk_size is None:
            chunk = n_paths
        else:
            if isinstance(self.chunk_size, bool) or not isinstance(
                self.chunk_size, (int, np.integer)
            ):
                raise TypeError("chunk_size must be a strict positive integer.")
            chunk = int(self.chunk_size)
            if chunk <= 0:
                raise ValueError(f"chunk_size must be strictly positive, got {chunk}.")
            if self.antithetic and chunk % 2 != 0:
                raise ValueError("chunk_size must be even when antithetic=True.")
        if isinstance(self.confidence_level, (bool, complex, str, bytes)):
            raise TypeError("confidence_level must be a float in (0, 1).")
        conf = float(self.confidence_level)
        if not math.isfinite(conf) or conf <= 0.0 or conf >= 1.0:
            raise ValueError(f"confidence_level must be in (0, 1), got {self.confidence_level!r}.")

        object.__setattr__(self, "n_paths", n_paths)
        object.__setattr__(self, "root_seed", seed)
        object.__setattr__(self, "chunk_size", min(chunk, n_paths))
        object.__setattr__(self, "confidence_level", conf)

    @property
    def risk_neutral_drift(self) -> float:
        return self.contract.risk_neutral_drift

    @property
    def n_chunks(self) -> int:
        assert self.chunk_size is not None
        return math.ceil(self.n_paths / self.chunk_size)
