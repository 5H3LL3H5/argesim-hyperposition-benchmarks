"""Standalone unit tests for III_4 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII4TVDC19R(unittest.TestCase):
    """Verify C19R mass conservation, positivity, COM, and Green reference."""

    def test_green_integral_reference_point(self) -> None:
        # satz:III_4_c19r_invariants: c(5, 0, 10 d) = 45021.6231 mg/m^3
        c_ref = impl.c19r_green_exact(5.0, 0.0, 10.0)
        self.assertAlmostEqual(c_ref, 45021.6231, delta=5.0)

    def test_tvd_mass_positivity_and_moments(self) -> None:
        res = impl.simulate_c19r_tvd(nx=29, ny=21, t_end_days=10.0)
        # Non-negativity guaranteed by SSP-RK3 + Minmod TVD + positivity CFL limit
        self.assertGreaterEqual(res.min_conc, -1e-12)
        # Global mass conservation: m_dot * t = 1,728,000 mg
        self.assertAlmostEqual(res.total_mass, 1_728_000.0, delta=5000.0)
        # Center of mass E[X] = 0.5 * vx * t = 4.32 m
        self.assertAlmostEqual(res.x_com, 4.32, delta=0.25)
        # Transverse spread sigma_y = sqrt(Dy * t) ~ 0.657 m (slightly wider with smooth source)
        self.assertAlmostEqual(res.sigma_y, math.sqrt(0.432), delta=0.2)


if __name__ == "__main__":
    unittest.main()
