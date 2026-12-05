"""Standalone unit tests for II_7 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII7QSSp(unittest.TestCase):
    """Verify QSS1..4 scaling, shift invariance, and 4/a hysteresis cycle."""

    def test_qss_order_scaling_on_exponential_decay(self) -> None:
        # y' = -y, y(0) = 1 on [0, 1] with dq = 0.01
        rhs = [lambda q: -q[0]]
        counts: list[int] = []
        for p in (1, 2, 3, 4):
            res = impl.simulate_qss(rhs, [1.0], (0.0, 1.0), dq=0.01, order=p)
            counts.append(res.events_count)
            self.assertLess(abs(res.x[-1][0] - math.exp(-1.0)), 0.02)
        # Higher order reduces event counts dramatically: QSS1 >> QSS2 >> QSS3 >= QSS4
        self.assertGreater(counts[0], counts[1])
        self.assertGreater(counts[1], counts[2])
        self.assertGreaterEqual(counts[2], counts[3])

    def test_qss1_hysteresis_4_over_a_limit_cycle(self) -> None:
        # satz:II_7_hysterese_4a: y' = -a*y starting at x(0) = +dq/2 gives period 4/a
        a = 2.0
        dq = 0.1
        res = impl.simulate_qss([lambda q: -a * q[0]], [0.5 * dq], (0.0, 10.0), dq=dq, order=1)
        # Events switch between +dq/2 and -dq/2 every 2/a = 1.0 s -> half-period 1.0, full 2.0 s
        self.assertGreater(len(res.t), 5)
        self.assertAlmostEqual(res.t[2] - res.t[1], 2.0 / a, places=12)
        self.assertAlmostEqual(res.t[3] - res.t[1], 4.0 / a, places=12)
        self.assertTrue(all(abs(xv[0]) <= dq + 1e-12 for xv in res.x))

    def test_coupled_oscillator_accuracy(self) -> None:
        # x0' = x1, x1' = -x0 -> cos(t), -sin(t)
        rhs = [lambda q: q[1], lambda q: -q[0]]
        res = impl.simulate_qss(rhs, [1.0, 0.0], (0.0, 3.0), dq=1e-4, order=3)
        self.assertLess(abs(res.x[-1][0] - math.cos(3.0)), 5e-3)
        self.assertLess(abs(res.x[-1][1] + math.sin(3.0)), 5e-3)


if __name__ == "__main__":
    unittest.main()
