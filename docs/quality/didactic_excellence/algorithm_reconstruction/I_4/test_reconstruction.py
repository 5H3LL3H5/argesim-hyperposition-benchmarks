"""Standalone unit tests for I_4 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestI4StateSpaceAnalysis(unittest.TestCase):
    """Verify order reduction, equilibrium Newton, FD Jacobian, and stability."""

    def test_damped_pendulum_equilibria_and_stability(self) -> None:
        # theta'' = -(g/L)*sin(theta) - d*theta'
        g_over_l = 9.81
        damping = 0.5

        def g_highest(_t: float, y: tuple[float, ...]) -> float:
            theta, omega = y
            return -g_over_l * math.sin(theta) - damping * omega

        # Downward stable equilibrium near (0.2, 0.1)
        res_down = impl.analyze_state_space_equilibrium(g_highest, (0.2, 0.1))
        self.assertEqual(res_down["stability"], "asymptotically_stable")
        eq_down = res_down["equilibrium"]
        assert isinstance(eq_down, tuple)
        self.assertAlmostEqual(eq_down[0], 0.0, places=9)
        self.assertAlmostEqual(eq_down[1], 0.0, places=9)

        # Upward unstable saddle near (pi - 0.1, 0.0)
        res_up = impl.analyze_state_space_equilibrium(g_highest, (math.pi - 0.1, 0.0))
        self.assertEqual(res_up["stability"], "unstable")
        eq_up = res_up["equilibrium"]
        assert isinstance(eq_up, tuple)
        self.assertAlmostEqual(eq_up[0], math.pi, places=8)

    def test_marginal_harmonic_oscillator_and_3d_system(self) -> None:
        # Undamped oscillator: eigenvalues +- 2j -> marginal
        def g_undamped(_t: float, y: tuple[float, ...]) -> float:
            return -4.0 * y[0]

        res = impl.analyze_state_space_equilibrium(g_undamped, (0.1, 0.1))
        self.assertEqual(res["stability"], "marginal")

        # 3D stable linear system: y''' + 6 y'' + 11 y' + 6 y = 0 -> eigs -1, -2, -3
        def g_3d(_t: float, y: tuple[float, ...]) -> float:
            return -6.0 * y[0] - 11.0 * y[1] - 6.0 * y[2]

        res3 = impl.analyze_state_space_equilibrium(g_3d, (0.5, -0.2, 0.1))
        self.assertEqual(res3["stability"], "asymptotically_stable")


if __name__ == "__main__":
    unittest.main()
