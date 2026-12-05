"""Standalone unit tests for I_5 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestI5ERK(unittest.TestCase):
    """Verify ERK convergence orders, boundary clamping, and invariants."""

    def test_convergence_orders_euler_heun_rk4(self) -> None:
        def rhs(t: float, y: list[float]) -> list[float]:
            return [-2.0 * t * y[0]]

        def exact(t: float) -> float:
            return math.exp(-t * t)

        t_end = 1.5
        y_ex = exact(t_end)
        for tableau, expected_order in (
            (impl.EULER_TABLEAU, 1.0),
            (impl.HEUN_TABLEAU, 2.0),
            (impl.MIDPOINT_TABLEAU, 2.0),
            (impl.RK4_TABLEAU, 4.0),
        ):
            e1 = abs(
                impl.integrate_erk(rhs, (0.0, t_end), [1.0], 0.1, tableau).y[-1][0] - y_ex
            )
            e2 = abs(
                impl.integrate_erk(rhs, (0.0, t_end), [1.0], 0.05, tableau).y[-1][0] - y_ex
            )
            order = math.log2(e1 / e2)
            self.assertGreater(order, expected_order - 0.15)
            self.assertLess(order, expected_order + 0.3)

    def test_exact_endpoint_clamping_and_eval_count(self) -> None:
        res = impl.integrate_erk(
            lambda _t, y: [y[0]],
            (0.0, 1.0),
            [1.0],
            0.3,
            impl.RK4_TABLEAU,
        )
        self.assertEqual(res.t[-1], 1.0)
        self.assertEqual(res.accepted_steps, 4)
        self.assertEqual(res.rhs_evals, 16)

    def test_underflow_and_max_steps_guards(self) -> None:
        with self.assertRaises(FloatingPointError):
            impl.integrate_erk(
                lambda _t, y: [y[0]], (1e8, 1e8 + 1.0), [1.0], 1e-12, impl.EULER_TABLEAU
            )
        with self.assertRaises(RuntimeError):
            impl.integrate_erk(
                lambda _t, y: [y[0]],
                (0.0, 10.0),
                [1.0],
                0.1,
                impl.EULER_TABLEAU,
                max_steps=5,
            )


if __name__ == "__main__":
    unittest.main()
