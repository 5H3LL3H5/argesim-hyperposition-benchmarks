"""Standalone unit tests for III_2 blind algorithm reconstruction."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII2NewtonCradle(unittest.TestCase):
    """Verify momentum/energy conservation, velocity transfer, and clustering."""

    def test_elastic_four_ball_cradle_momentum_and_energy(self) -> None:
        # 4 balls, radius r=0.5 (diameter 1.0), touching or spaced, e = 1.0
        x0 = [0.0, 2.0, 4.0, 6.0]
        v0 = [1.0, 0.0, 0.0, 0.0]
        res = impl.simulate_c12_cradle(x0, v0, radius=0.5, restitution=1.0, t_end=10.0)
        # Exactly 3 sequential collisions transfer all momentum to ball 4
        self.assertEqual(len(res.collisions), 3)
        self.assertEqual(res.v, [0.0, 0.0, 0.0, 1.0])
        self.assertAlmostEqual(sum(res.v), sum(v0), places=14)
        self.assertAlmostEqual(sum(v * v for v in res.v), sum(v * v for v in v0), places=14)

    def test_inelastic_momentum_conservation_and_energy_dissipation(self) -> None:
        x0 = [0.0, 1.2, 2.4, 3.6]
        v0 = [2.0, 0.0, 0.0, 0.0]
        res = impl.simulate_c12_cradle(x0, v0, radius=0.5, restitution=0.5, t_end=10.0)
        self.assertAlmostEqual(sum(res.v), sum(v0), places=13)
        self.assertLess(sum(v * v for v in res.v), sum(v * v for v in v0))
        # Non-overlapping guarantee at end
        for i in range(len(res.x) - 1):
            self.assertGreaterEqual(res.x[i + 1] - res.x[i], 1.0 - 1e-12)


if __name__ == "__main__":
    unittest.main()
