"""Scientific Machine Learning (Neural Operators & Diagnostics) subpackage."""

from __future__ import annotations

from .diagnostics import (
    ChronologicalGroupSplit,
    ComputeBudgetRecord,
    ParameterHoldoutSplit,
    RolloutReport,
    array_row_hashes,
    assert_disjoint_splits,
    compute_ood_shift,
    evaluate_rollout,
)
from .operators import (
    NEURALOP_AVAILABLE,
    TORCH_AVAILABLE,
    build_neuralop_reference,
    build_operator,
    count_parameters,
    estimate_forward_flops,
)

__all__ = [
    "ChronologicalGroupSplit",
    "ComputeBudgetRecord",
    "NEURALOP_AVAILABLE",
    "ParameterHoldoutSplit",
    "RolloutReport",
    "TORCH_AVAILABLE",
    "array_row_hashes",
    "assert_disjoint_splits",
    "build_neuralop_reference",
    "build_operator",
    "compute_ood_shift",
    "count_parameters",
    "estimate_forward_flops",
    "evaluate_rollout",
]

if TORCH_AVAILABLE:
    from .operators import (
        CoDANO2d as CoDANO2d,
    )
    from .operators import (
        ConformalUQCalibrator as ConformalUQCalibrator,
    )
    from .operators import (
        FNO1d as FNO1d,
    )
    from .operators import (
        FNO2d as FNO2d,
    )
    from .operators import (
        FNOGNO as FNOGNO,
    )
    from .operators import (
        GINO as GINO,
    )
    from .operators import (
        HybridCorrectedSolver as HybridCorrectedSolver,
    )
    from .operators import (
        LocalNO2d as LocalNO2d,
    )
    from .operators import (
        ModalPhysicsOperator as ModalPhysicsOperator,
    )
    from .operators import (
        SFNO2d as SFNO2d,
    )
    from .operators import (
        TFNO2d as TFNO2d,
    )
    from .operators import (
        UNO2d as UNO2d,
    )
    from .operators import (
        UQNO2d as UQNO2d,
    )

    __all__.extend(
        [
            "CoDANO2d",
            "ConformalUQCalibrator",
            "FNO1d",
            "FNO2d",
            "FNOGNO",
            "GINO",
            "HybridCorrectedSolver",
            "LocalNO2d",
            "ModalPhysicsOperator",
            "SFNO2d",
            "TFNO2d",
            "UNO2d",
            "UQNO2d",
        ]
    )
