"""Standalone unit tests for II_2 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII2AdaptiveFSAL(unittest.TestCase):
    """Verify FSAL savings, I vs PI controller, and dense Hermite interpolation."""

    def test_cosine_benchmark_and_fsal_eval_count(self) -> None:
        # y'' = -y, y(0)=1, y'(0)=0 -> y(10) = cos(10)
        res_i = impl.solve_adaptive_fsal(
            lambda _t, y: [y[1], -y[0]],
            (0.0, 10.0),
            [1.0, 0.0],
            tableau=impl.DP54,
            atol=1e-9,
            rtol=1e-6,
            controller="I",
        )
        self.assertLess(abs(res_i.y[-1][0] - math.cos(10.0)), 5e-6)
        self.assertEqual(
            res_i.rhs_evals, 1 + 6 * (res_i.accepted_steps + res_i.rejected_steps)
        )

        # Dense interpolation at arbitrary non-grid point
        y_mid = res_i.interpolate(5.37)
        self.assertLess(abs(y_mid[0] - math.cos(5.37)), 5e-5)

    def test_pi_controller_and_bs32_tolerance_convergence(self) -> None:
        e_loose = impl.solve_adaptive_fsal(
            lambda _t, y: [-y[0]],
            (0.0, 2.0),
            [1.0],
            tableau=impl.BS32,
            atol=1e-4,
            rtol=1e-4,
            controller="PI",
        )
        e_tight = impl.solve_adaptive_fsal(
            lambda _t, y: [-y[0]],
            (0.0, 2.0),
            [1.0],
            tableau=impl.BS32,
            atol=1e-7,
            rtol=1e-7,
            controller="PI",
        )
        exact = math.exp(-2.0)
        self.assertLess(abs(e_tight.y[-1][0] - exact), abs(e_loose.y[-1][0] - exact))
        self.assertEqual(
            e_tight.rhs_evals, 1 + 3 * (e_tight.accepted_steps + e_tight.rejected_steps)
        )


if __name__ == "__main__":
    unittest.main()
