"""Standalone unit tests for II_4 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII4DAEInitAndBDF(unittest.TestCase):
    """Verify consistent initialization and index-1 DAE BDF integration."""

    def test_rc_dae_consistent_init_and_exact_exponential(self) -> None:
        # C * u_dot - i = 0, u + R * i - U_src = 0
        u_src = 5.0
        r_res = 2000.0
        c_cap = 1e-3
        tau = r_res * c_cap  # 2.0 s

        def res(_t: float, x: list[float], xd: list[float], z: list[float]) -> list[float]:
            return [c_cap * xd[0] - z[0], x[0] + r_res * z[0] - u_src]

        # Start with deliberately wrong initial guess for (z, u_dot)
        z0, xd0 = impl.consistent_dae_initialization(res, 0.0, [0.0], [9.9], [-5.0])
        self.assertAlmostEqual(z0[0], 5.0 / 2000.0, places=12)
        self.assertAlmostEqual(xd0[0], 2.5, places=11)

        sol1 = impl.integrate_index1_dae_bdf(
            res, (0.0, 2.0), [0.0], [0.0], [0.0], h=0.05, order=2
        )
        sol2 = impl.integrate_index1_dae_bdf(
            res, (0.0, 2.0), [0.0], [0.0], [0.0], h=0.025, order=2
        )
        u_ex = u_src * (1.0 - math.exp(-2.0 / tau))
        e1 = abs(sol1.x[-1][0] - u_ex)
        e2 = abs(sol2.x[-1][0] - u_ex)
        order = math.log2(e1 / e2)
        self.assertGreater(order, 1.85)
        # Verify algebraic constraint preserved along trajectory
        max_alg_res = max(abs(x[0] + r_res * z[0] - u_src) for x, z in zip(sol2.x, sol2.z))
        self.assertLess(max_alg_res, 1e-10)

    def test_singular_index2_rejection_in_consistent_init(self) -> None:
        # Pure algebraic constraint independent of (z, x_dot) -> singular J_aux
        def bad_res(_t: float, x: list[float], _xd: list[float], _z: list[float]) -> list[float]:
            return [x[0] - 1.0]

        with self.assertRaises(ZeroDivisionError):
            impl.consistent_dae_initialization(bad_res, 0.0, [1.0], [0.0], [0.0])


if __name__ == "__main__":
    unittest.main()
