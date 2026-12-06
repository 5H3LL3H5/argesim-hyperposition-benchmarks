"""Standalone unit tests for I_7 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestI7ESDIRK32(unittest.TestCase):
    """Verify ESDIRK32 L-stability, stiff integration, and variable BDF2 weights."""

    def test_l_stability_values(self) -> None:
        # Textbook ch07 reports R(-100) ~ -0.02645 and |R(-1e6)| ~ 2.87e-6
        r_100 = impl.esdirk32_stability_function(-100.0 + 0j).real
        r_1e6 = impl.esdirk32_stability_function(-1e6 + 0j).real
        self.assertAlmostEqual(r_100, -0.02645, places=4)
        self.assertLess(abs(r_1e6), 5e-6)
        # Check A-stability along imaginary axis
        for omega in (0.1, 1.0, 10.0, 100.0, 1000.0):
            self.assertLessEqual(
                abs(impl.esdirk32_stability_function(1j * omega)), 1.0 + 1e-12
            )

    def test_stiff_two_scale_decay(self) -> None:
        # Coupled stiff system: y1' = -1000*y1 + y2, y2' = -y2
        def rhs(_t: float, y: list[float]) -> list[float]:
            return [-1000.0 * y[0] + y[1], -y[1]]

        res = impl.integrate_esdirk32(
            rhs, (0.0, 2.0), [1.0, 1.0], h0=1e-3, atol=1e-5, rtol=1e-4
        )
        t_end = 2.0
        y2_ex = math.exp(-t_end)
        y1_ex = (1.0 / 999.0) * math.exp(-t_end) + (1.0 - 1.0 / 999.0) * math.exp(
            -1000.0 * t_end
        )
        self.assertLess(abs(res.y[-1][0] - y1_ex), 1e-4)
        self.assertLess(abs(res.y[-1][1] - y2_ex), 1e-4)
        self.assertLess(res.accepted_steps, 80)

    def test_variable_bdf2_exact_on_quadratic(self) -> None:
        a0, a1, a2 = impl.variable_bdf2_weights(0.25, 0.5)
        self.assertAlmostEqual(a0 + a1 + a2, 0.0, places=15)
        # y(t) = t^2 at t=0.75, 1.0, 1.5 -> derivative at 1.5 is 3.0
        deriv = (a0 * 2.25 + a1 * 1.0 + a2 * 0.5625) / 0.5
        self.assertAlmostEqual(deriv, 3.0, places=14)


if __name__ == "__main__":
    unittest.main()
