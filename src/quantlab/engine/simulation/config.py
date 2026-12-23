"""Immutable simulation configuration, run metadata, and reproducibility manifest (Steps 4.1 & 4.6).

Notes:
- Pure NumPy/stdlib contracts (no pandas, FastAPI, SQLAlchemy, or provider dependencies).
- Proposed ADR-012 governs immutable run manifests; this module provides the in-memory
  contract and deterministic JSON serialization without introducing database persistence.
- Probability measure label (``"P"``, ``"Q"``, or ``"unspecified"``) is explicit metadata
  only; labeling a run ``"Q"`` does NOT itself convert drift parameters to risk-neutral.
"""

from __future__ import annotations

import json
import math
import platform
import sys
from dataclasses import dataclass
from typing import Any, Literal
from uuid import uuid4

import numpy as np
import scipy

from quantlab.engine.math.validation import validate_non_negative_scalar
from quantlab.engine.processes.time_grid import TimeGrid

MANIFEST_SCHEMA_VERSION = "1.0"
MeasureLabel = Literal["P", "Q", "unspecified"]
VALID_MEASURES: tuple[MeasureLabel, ...] = ("P", "Q", "unspecified")


def _validate_strict_int(value: Any, *, name: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise TypeError(f"{name} must be a strict integer, got {type(value).__name__}.")
    iv = int(value)
    if iv < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {iv}.")
    return iv


def _validate_measure(measure: Any) -> MeasureLabel:
    if not isinstance(measure, str) or measure not in VALID_MEASURES:
        raise ValueError(f"measure must be one of {VALID_MEASURES}, got {measure!r}.")
    return measure  # type: ignore[return-value]


@dataclass(frozen=True, slots=True)
class SimulationConfig:
    """Validated immutable configuration for a Monte Carlo simulation run.

    Chunk-seeding contract: chunk ``i`` receives ``SeedSequence(root_seed).spawn(n_chunks)[i]``.
    Exact path-wise reproduction requires the same ``root_seed``, ``n_paths``, ``chunk_size``,
    ``grid``, ``model_name``, ``model_params``, and runtime environment.
    """

    model_name: str
    model_params: tuple[tuple[str, float], ...]
    grid: TimeGrid
    n_paths: int
    root_seed: int
    chunk_size: int | None = None
    measure: MeasureLabel = "unspecified"
    asset_names: tuple[str, ...] = ("asset_0",)

    def __post_init__(self) -> None:
        if not isinstance(self.model_name, str) or not self.model_name.strip():
            raise ValueError("model_name must be a non-empty string.")
        if not isinstance(self.grid, TimeGrid):
            raise TypeError(f"grid must be a TimeGrid instance, got {type(self.grid).__name__}.")
        n_paths = _validate_strict_int(self.n_paths, name="n_paths", minimum=1)
        root_seed = _validate_strict_int(self.root_seed, name="root_seed", minimum=0)
        chunk_size = (
            n_paths
            if self.chunk_size is None
            else _validate_strict_int(self.chunk_size, name="chunk_size", minimum=1)
        )
        measure = _validate_measure(self.measure)

        if not isinstance(self.asset_names, tuple) or len(self.asset_names) == 0:
            raise ValueError("asset_names must be a non-empty tuple of strings.")
        if len(set(self.asset_names)) != len(self.asset_names):
            raise ValueError("asset_names must not contain duplicate names.")
        for name in self.asset_names:
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Each asset name must be a non-empty string.")

        validated_params: list[tuple[str, float]] = []
        for k, v in self.model_params:
            if not isinstance(k, str) or not k.strip():
                raise ValueError("model_params keys must be non-empty strings.")
            if isinstance(v, (bool, complex, str, bytes)) or v is None:
                raise TypeError(f"model param {k!r} must be a real numeric scalar.")
            fv = float(v)
            if not math.isfinite(fv):
                raise ValueError(f"model param {k!r} must be finite, got {v!r}.")
            validated_params.append((k, fv))

        object.__setattr__(self, "model_name", self.model_name.strip())
        object.__setattr__(self, "model_params", tuple(sorted(validated_params)))
        object.__setattr__(self, "n_paths", n_paths)
        object.__setattr__(self, "root_seed", root_seed)
        object.__setattr__(self, "chunk_size", min(chunk_size, n_paths))
        object.__setattr__(self, "measure", measure)

    @property
    def n_chunks(self) -> int:
        assert self.chunk_size is not None
        return math.ceil(self.n_paths / self.chunk_size)

    @property
    def n_assets(self) -> int:
        return len(self.asset_names)

    def params_dict(self) -> dict[str, float]:
        return dict(self.model_params)

    def to_dict(self) -> dict[str, Any]:
        return {
            "model_name": self.model_name,
            "model_params": dict(self.model_params),
            "grid_points": [float(x) for x in self.grid.points],
            "n_paths": self.n_paths,
            "root_seed": self.root_seed,
            "chunk_size": self.chunk_size,
            "measure": self.measure,
            "asset_names": list(self.asset_names),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SimulationConfig:
        if not isinstance(data, dict):
            raise TypeError(f"Expected dict for SimulationConfig, got {type(data).__name__}.")
        required = {"model_name", "model_params", "grid_points", "n_paths", "root_seed"}
        missing = required - set(data.keys())
        if missing:
            raise ValueError(f"SimulationConfig dict missing required key(s): {sorted(missing)}.")
        raw_params = data["model_params"]
        if not isinstance(raw_params, dict):
            raise TypeError("model_params must be a dict.")
        return cls(
            model_name=data["model_name"],
            model_params=tuple(raw_params.items()),
            grid=TimeGrid.from_points(data["grid_points"]),
            n_paths=data["n_paths"],
            root_seed=data["root_seed"],
            chunk_size=data.get("chunk_size"),
            measure=data.get("measure", "unspecified"),
            asset_names=tuple(data.get("asset_names", ("asset_0",))),
        )


@dataclass(frozen=True, slots=True)
class ReproducibilityManifest:
    """Deterministic, JSON-serializable manifest capturing a simulation run (Step 4.6).

    Contains no secrets or environment variables. Follows proposed ADR-012.
    """

    run_id: str
    schema_version: str
    config: SimulationConfig
    bit_generator: str
    n_chunks_executed: int
    elapsed_seconds: float
    python_version: str
    numpy_version: str
    scipy_version: str
    platform_system: str
    correlation_matrix: tuple[tuple[float, ...], ...] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.run_id, str) or not self.run_id.strip():
            raise ValueError("run_id must be a non-empty string.")
        if self.schema_version != MANIFEST_SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported manifest schema_version {self.schema_version!r}; "
                f"expected {MANIFEST_SCHEMA_VERSION!r}."
            )
        validate_non_negative_scalar(self.elapsed_seconds, name="elapsed_seconds")
        _validate_strict_int(self.n_chunks_executed, name="n_chunks_executed", minimum=1)

    @classmethod
    def build(
        cls,
        config: SimulationConfig,
        *,
        elapsed_seconds: float,
        correlation_matrix: np.ndarray | None = None,
        run_id: str | None = None,
    ) -> ReproducibilityManifest:
        corr_tuple: tuple[tuple[float, ...], ...] | None = None
        if correlation_matrix is not None:
            corr_tuple = tuple(tuple(float(v) for v in row) for row in correlation_matrix)
        return cls(
            run_id=run_id or str(uuid4()),
            schema_version=MANIFEST_SCHEMA_VERSION,
            config=config,
            bit_generator="PCG64",
            n_chunks_executed=config.n_chunks,
            elapsed_seconds=float(elapsed_seconds),
            python_version=sys.version.split()[0],
            numpy_version=np.__version__,
            scipy_version=scipy.__version__,
            platform_system=platform.system(),
            correlation_matrix=corr_tuple,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "run_id": self.run_id,
            "config": self.config.to_dict(),
            "execution": {
                "bit_generator": self.bit_generator,
                "n_chunks_executed": self.n_chunks_executed,
                "elapsed_seconds": self.elapsed_seconds,
                "python_version": self.python_version,
                "numpy_version": self.numpy_version,
                "scipy_version": self.scipy_version,
                "platform_system": self.platform_system,
            },
            "correlation_matrix": (
                [list(row) for row in self.correlation_matrix]
                if self.correlation_matrix is not None
                else None
            ),
        }

    def to_json(self) -> str:
        """Return deterministic canonical JSON string."""
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_json(cls, payload: str) -> ReproducibilityManifest:
        """Parse and validate a manifest JSON payload."""
        data = json.loads(payload)
        if not isinstance(data, dict):
            raise TypeError("Manifest JSON must decode to an object.")
        if data.get("schema_version") != MANIFEST_SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported manifest schema_version {data.get('schema_version')!r}."
            )
        exec_meta = data.get("execution")
        if not isinstance(exec_meta, dict):
            raise TypeError("Manifest missing 'execution' object.")
        raw_corr = data.get("correlation_matrix")
        corr_tuple = (
            tuple(tuple(float(v) for v in row) for row in raw_corr)
            if raw_corr is not None
            else None
        )
        return cls(
            run_id=data["run_id"],
            schema_version=data["schema_version"],
            config=SimulationConfig.from_dict(data["config"]),
            bit_generator=exec_meta["bit_generator"],
            n_chunks_executed=exec_meta["n_chunks_executed"],
            elapsed_seconds=exec_meta["elapsed_seconds"],
            python_version=exec_meta["python_version"],
            numpy_version=exec_meta["numpy_version"],
            scipy_version=exec_meta["scipy_version"],
            platform_system=exec_meta["platform_system"],
            correlation_matrix=corr_tuple,
        )
