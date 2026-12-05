"""Standalone unit tests for II_8 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII8MLIQSS(unittest.TestCase):
    """Verify LIQSS/mLIQSS on rotated stiff linear systems."""

    def test_rotated_stiff_system_mliqss_avoids_oscillation(self) -> None:
        # eq:II_8_rotated: A = R_45 * diag(-1, -1000) * R_45^T = [[-500.5, 499.5], [499.5, -500.5]]
        a_mat = [[-500.5, 499.5], [499.5, -500.5]]
        y0 = [1.0, 0.0]
        # Exact solution: x(t) = 0.5*(e^{-t} + e^{-1000t}, e^{-t} - e^{-1000t})
        t_end = 1.0
        x0_ex = 0.5 * (math.exp(-t_end) + math.exp(-1000.0 * t_end))
        x1_ex = 0.5 * (math.exp(-t_end) - math.exp(-1000.0 * t_end))

        res = impl.simulate_mliqss_linear(
            a_mat, [0.0, 0.0], y0, (0.0, t_end), dq=1e-3, order=2, max_events=2000
        )
        self.assertGreater(res.pair_updates, 0)
        self.assertLess(res.events_count, 500)
        self.assertLess(abs(res.x[-1][0] - x0_ex), 0.02)
        self.assertLess(abs(res.x[-1][1] - x1_ex), 0.02)

    def test_one_way_stiff_triangular_system(self) -> None:
        # From ch18 listing: dx1/dt = -50*x1 + 49*x2, dx2/dt = -x2 (one-way coupling)
        a_mat = [[-50.0, 49.0], [0.0, -1.0]]
        res = impl.simulate_mliqss_linear(
            a_mat, [0.0, 0.0], [0.0, 1.0], (0.0, 1.0), dq=1e-3, order=2
        )
        self.assertEqual(res.pair_updates, 0)
        x1_ex = math.exp(-1.0) - math.exp(-50.0)
        self.assertLess(abs(res.x[-1][0] - x1_ex), 0.02)


if __name__ == "__main__":
    unittest.main()
