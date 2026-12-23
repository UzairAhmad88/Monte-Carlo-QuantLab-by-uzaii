"""Validated immutable portfolio data contracts (Phase 6, Step 6.1)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from quantlab.engine.math.validation import as_float64_1d, validate_non_negative_scalar


@dataclass(frozen=True, slots=True)
class PortfolioConfig:
    """Immutable validated portfolio specification.

    Parameters
    ----------
    asset_ids:
        Unique non-empty identifiers ordered consistently with ``weights``.
    weights:
        Target/initial weights as finite real numbers (never silently normalized).
    allow_short:
        If ``False`` (default), negative weights are rejected.
    weight_tol:
        Tolerance for checking ``sum(weights) + cash_weight == 1.0``.
    cash_weight:
        Explicit uninvested cash allocation (default ``0.0``).
    """

    asset_ids: tuple[str, ...]
    weights: tuple[float, ...]
    allow_short: bool = False
    weight_tol: float = 1e-8
    cash_weight: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.allow_short, bool):
            raise TypeError(f"allow_short must be bool, got {type(self.allow_short).__name__}.")
        if not isinstance(self.asset_ids, tuple) or len(self.asset_ids) == 0:
            raise ValueError("asset_ids must be a non-empty tuple of strings.")
        if len(set(self.asset_ids)) != len(self.asset_ids):
            raise ValueError("asset_ids must not contain duplicate identifiers.")
        for aid in self.asset_ids:
            if not isinstance(aid, str) or not aid.strip():
                raise ValueError("Each asset_id must be a non-empty string.")

        w_arr = as_float64_1d(self.weights, name="weights", min_length=1, allow_nan=False)
        if w_arr.size != len(self.asset_ids):
            raise ValueError(
                f"weights length ({w_arr.size}) must match asset_ids length ({len(self.asset_ids)})."
            )
        if not self.allow_short and np.any(w_arr < 0.0):
            raise ValueError("Negative weights are prohibited when allow_short=False.")

        tol = validate_non_negative_scalar(self.weight_tol, name="weight_tol")
        if isinstance(self.cash_weight, (bool, complex, str, bytes)) or self.cash_weight is None:
            raise TypeError("cash_weight must be a finite real scalar.")
        cash = float(self.cash_weight)
        if not math.isfinite(cash):
            raise ValueError(f"cash_weight must be finite, got {self.cash_weight!r}.")
        if not self.allow_short and cash < 0.0:
            raise ValueError("Negative cash_weight is prohibited when allow_short=False.")

        total = math.fsum(float(x) for x in w_arr) + cash
        if abs(total - 1.0) > tol:
            raise ValueError(
                f"Portfolio weights + cash_weight must sum to 1.0 within tol={tol} "
                f"(got {total:.12f}; no silent normalization is performed)."
            )

        object.__setattr__(self, "weights", tuple(float(x) for x in w_arr))
        object.__setattr__(self, "weight_tol", tol)
        object.__setattr__(self, "cash_weight", cash)

    @property
    def n_assets(self) -> int:
        return len(self.asset_ids)

    @property
    def weights_array(self) -> np.ndarray:
        return np.asarray(self.weights, dtype=np.float64)


def validate_return_matrix(
    asset_returns: Any,
    *,
    n_assets: int | None = None,
    name: str = "asset_returns",
) -> np.ndarray:
    """Validate 2D ``(n_obs, n_assets)`` finite real simple-return observations."""
    raw = np.asarray(asset_returns)
    if raw.ndim != 2:
        raise ValueError(f"{name} must be 2D (n_obs, n_assets), got shape {raw.shape}.")
    if raw.shape[0] < 1 or raw.shape[1] < 1:
        raise ValueError(f"{name} must have at least 1 row and 1 column, got {raw.shape}.")
    if raw.dtype.kind not in ("i", "u", "f"):
        raise ValueError(f"{name} must have a real numeric dtype, got {raw.dtype!r}.")
    arr = np.array(raw, dtype=np.float64, copy=True)
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must contain only finite, non-NaN values.")
    if n_assets is not None and arr.shape[1] != n_assets:
        raise ValueError(
            f"{name} column count ({arr.shape[1]}) must match n_assets ({n_assets})."
        )
    return arr
