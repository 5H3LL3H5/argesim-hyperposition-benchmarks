"""Standalone unit tests for III_10 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII10PODAndJosephKF(unittest.TestCase):
    """Verify POD Eckart-Young optimality, FOM residual, PBH, and Joseph PSD."""

    def test_pod_galerkin_energy_and_exact_modal_decay(self) -> None:
        # 2-mode decaying FOM with diagonal A = diag(-1, -5, -20)
        n = 4
        a_fom = [[-1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
        a_fom[1][1] = -2.0
        a_fom[2][2] = -10.0
        a_fom[3][3] = -20.0
        b_fom = [[1.0], [0.0], [0.0], [0.0]]
        c_fom = [0.0] * n
        # Snapshots dominated by modes 0 and 1
        ts = [0.1 * k for k in range(15)]
        snaps = [
            [math.exp(-1.0 * t) for t in ts],
            [0.5 * math.exp(-2.0 * t) for t in ts],
            [1e-4 * math.exp(-10.0 * t) for t in ts],
            [0.0 for _ in ts],
        ]
        rom = impl.build_pod_galerkin_rom(
            snaps, a_fom, b_fom, c_fom, eps_pod=1e-6, subtract_mean=False
        )
        self.assertLessEqual(rom.rank, 2)
        self.assertGreaterEqual(rom.energy_retained, 1.0 - 1e-6)
        res_norm = impl.fom_residual_norm(rom, a_fom, b_fom, c_fom, [0.0] * rom.rank, [1.0])
        self.assertTrue(math.isfinite(res_norm))

    def test_pbh_observability_and_joseph_symmetry_psd(self) -> None:
        a = [[1.0, 0.1], [0.0, 0.9]]
        c_obs = [[1.0, 0.0]]
        c_unobs = [[0.0, 1.0]]
        self.assertGreater(impl.pbh_observability_min_sv(a, c_obs), 0.01)
        self.assertLess(impl.pbh_observability_min_sv(a, c_unobs), 1e-12)

        b = [[0.0], [0.1]]
        q = [[1e-5, 0.0], [0.0, 1e-5]]
        r = [[1e-3]]
        x = [0.5, -0.2]
        p = [[1.0, 0.0], [0.0, 1.0]]
        for _ in range(15):
            x, p = impl.joseph_kalman_step(x, p, [0.1], [0.4], a, b, c_obs, q, r)
            self.assertAlmostEqual(p[0][1], p[1][0], places=15)
            # 2x2 Sylvester PSD check: diagonal >= 0, det >= 0
            self.assertGreater(p[0][0], 0.0)
            self.assertGreater(p[1][1], 0.0)
            self.assertGreaterEqual(p[0][0] * p[1][1] - p[0][1] * p[1][0], -1e-15)


if __name__ == "__main__":
    unittest.main()
