"""Phase 4 — Monte Carlo Simulation Engine (pure NumPy/SciPy, ADR-002 / ADR-014)."""

from quantlab.engine.simulation.adapters import SUPPORTED_MODELS, build_process_adapter
from quantlab.engine.simulation.config import (
    MANIFEST_SCHEMA_VERSION,
    VALID_MEASURES,
    MeasureLabel,
    ReproducibilityManifest,
    SimulationConfig,
)
from quantlab.engine.simulation.correlated import (
    simulate_correlated_gbm,
    simulate_correlated_normals,
)
from quantlab.engine.simulation.runner import SimulationResult, run_simulation
from quantlab.engine.simulation.summary import TerminalSummary, summarize_terminal_values

__all__ = [
    "MANIFEST_SCHEMA_VERSION",
    "SUPPORTED_MODELS",
    "VALID_MEASURES",
    "MeasureLabel",
    "ReproducibilityManifest",
    "SimulationConfig",
    "SimulationResult",
    "TerminalSummary",
    "build_process_adapter",
    "run_simulation",
    "simulate_correlated_gbm",
    "simulate_correlated_normals",
    "summarize_terminal_values",
]
