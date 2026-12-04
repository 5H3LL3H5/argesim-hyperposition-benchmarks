"""Reduced-Order Modeling, State Estimation, and Constrained MPC subpackage."""

from __future__ import annotations

from .crane_c13 import (
    C13AntiSwayLQR,
    C13ClosedLoopMetrics,
    C13ClosedLoopResult,
    C13OffsetFreeMPC,
    C13StandardMPC,
    build_c13_surrogate_mpc,
    c13_linear_matrices,
    simulate_c13_closed_loop,
)
from .estimators import (
    ExtendedKalmanFilter,
    KalmanFilter,
    LuenbergerObserver,
    controllability_matrix,
    observability_diagnostics,
    observability_matrix,
)
from .mpc import (
    MPCConstraints,
    MPCController,
    MPCSolution,
    NeuralOperatorMPC,
    OffsetFreeMPC,
    SurrogateMPCStep,
    discretize_zoh,
    dlqr,
)
from .rom import (
    GalerkinROM,
    PODBasis,
    ROMSimulationResult,
    build_diffusion_2d_operator,
    build_heat_1d_operators,
    compute_pod,
)

__all__ = [
    "C13AntiSwayLQR",
    "C13ClosedLoopMetrics",
    "C13ClosedLoopResult",
    "C13OffsetFreeMPC",
    "C13StandardMPC",
    "ExtendedKalmanFilter",
    "GalerkinROM",
    "KalmanFilter",
    "LuenbergerObserver",
    "MPCConstraints",
    "MPCController",
    "MPCSolution",
    "NeuralOperatorMPC",
    "OffsetFreeMPC",
    "PODBasis",
    "ROMSimulationResult",
    "SurrogateMPCStep",
    "build_c13_surrogate_mpc",
    "build_diffusion_2d_operator",
    "build_heat_1d_operators",
    "c13_linear_matrices",
    "compute_pod",
    "controllability_matrix",
    "discretize_zoh",
    "dlqr",
    "observability_diagnostics",
    "observability_matrix",
    "simulate_c13_closed_loop",
]
