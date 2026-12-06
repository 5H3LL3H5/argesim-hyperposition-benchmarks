"""Standalone unit tests for III_5 blind algorithm reconstruction."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII5D2Q9HermiteBlend(unittest.TestCase):
    """Verify Reynolds scaling, Hermite four-tick damping, and D2Q9 mass conservation."""

    def test_hermite_four_tick_jump_suppression(self) -> None:
        # Textbook ex:III_5_3: k1=32768, k2=65536, n=32772 -> w ~ 4.470e-8
        w4 = impl.hermite_blend_weight(32772, k1=32768, k2=65536)
        self.assertAlmostEqual(w4, 4.470e-8, delta=1e-10)
        self.assertAlmostEqual(impl.hermite_blend_weight(49152, k1=32768, k2=65536), 0.5, places=12)
        self.assertEqual(impl.hermite_blend_weight(32768), 0.0)
        self.assertEqual(impl.hermite_blend_weight(65536), 1.0)

        # Jump attenuation check
        u_fine = [[0.0, 0.0]]
        u_hank = [[0.00739746 * 0.1, 0.0]]
        u_blended = impl.blend_velocity_fields(u_fine, u_hank, 32772)
        self.assertLess(abs(u_blended[0][0]), 4e-10 * 0.1)

    def test_reynolds_scaling_and_cavity_conservation(self) -> None:
        tau_257 = impl.reynolds_scaling_tau(257, 1000.0, 0.1)
        self.assertAlmostEqual(tau_257, 0.5768, places=12)

        ux_c, _, mass = impl.run_d2q9_cavity(9, reynolds=100.0, u0=0.05, n_ticks=15)
        self.assertAlmostEqual(mass, 81.0, places=9)
        prol = impl.bilinear_prolongate_coarse_to_fine(ux_c, 17)
        self.assertEqual(len(prol), 17)
        self.assertAlmostEqual(prol[0][0], ux_c[0][0], places=12)
        self.assertAlmostEqual(prol[-1][-1], ux_c[-1][-1], places=12)


if __name__ == "__main__":
    unittest.main()
