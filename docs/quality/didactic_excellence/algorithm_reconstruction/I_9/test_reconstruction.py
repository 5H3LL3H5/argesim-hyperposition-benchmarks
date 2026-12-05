"""Standalone unit tests for I_9 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestI9HybridAndSaltation(unittest.TestCase):
    """Verify bouncing ball hybrid Zeno sequence and saltation matrix."""

    def test_bouncing_ball_analytical_zeno_times(self) -> None:
        g0 = 9.81
        h0 = 2.0
        restitution = 0.85

        def reset_bounce(_t: float, xm: list[float]) -> tuple[str, list[float], bool]:
            v_plus = -restitution * xm[1]
            if v_plus < 0.05:
                return "rest", [0.0, 0.0], True
            return "flight", [0.0, v_plus], False

        guard = impl.GuardSpec(
            name="ground",
            guard_fn=lambda _t, x: x[0],
            direction=-1,
            reset_fn=reset_bounce,
        )
        modes = {
            "flight": impl.HybridModeSpec(
                rhs=lambda _t, x: [x[1], -g0], guards=(guard,)
            ),
            "rest": impl.HybridModeSpec(rhs=lambda _t, _x: [0.0, 0.0], guards=()),
        }
        res = impl.simulate_hybrid(modes, "flight", [h0, 0.0], (0.0, 10.0), h_step=0.02)
        t_first_exact = math.sqrt(2.0 * h0 / g0)
        t_zeno_exact = t_first_exact * (1.0 + restitution) / (1.0 - restitution)
        self.assertGreater(len(res.events), 10)
        self.assertAlmostEqual(res.events[0].t_macro, t_first_exact, places=10)
        # Reaches rest close to analytical Zeno accumulation time
        self.assertLess(res.events[-1].t_macro, t_zeno_exact + 1e-4)

    def test_saltation_matrix_bouncing_ball_and_det(self) -> None:
        # At bounce: R(q, v) = (q, -e*v), g(q, v) = q, f- = (v-, -g0), f+ = (-e*v-, -g0)
        v_minus = -4.0
        g0 = 9.81
        e = 0.8
        s_mat = impl.saltation_matrix(
            f_minus=[v_minus, -g0],
            f_plus=[-e * v_minus, -g0],
            d_reset_dx=[[1.0, 0.0], [0.0, -e]],
            grad_g=[1.0, 0.0],
        )
        # S[0][0] = 1 + (-e*v- - v-)/v- = -e
        self.assertAlmostEqual(s_mat[0][0], -e, places=12)
        # S[1][0] = (-g0 - (-e)*(-g0))/v- = -g0*(1+e)/v-
        self.assertAlmostEqual(s_mat[1][0], -g0 * (1.0 + e) / v_minus, places=12)
        self.assertAlmostEqual(s_mat[1][1], -e, places=12)


if __name__ == "__main__":
    unittest.main()
