"""Standalone unit tests for I_3 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestI3BrentDekker(unittest.TestCase):
    """Verify Brent-Dekker root finding, asymmetric tol, and ULP protection."""

    def test_polynomial_and_transcendental_roots(self) -> None:
        root_sqrt2 = impl.brent_dekker_ulp(lambda x: x * x - 2.0, 1.0, 2.0, tol=1e-13)
        self.assertIsInstance(root_sqrt2, float)
        self.assertAlmostEqual(float(root_sqrt2), math.sqrt(2.0), places=12)

        root_cos = impl.brent_dekker_ulp(math.cos, 0.0, 3.0, tol=1e-13)
        self.assertAlmostEqual(float(root_cos), 0.5 * math.pi, places=12)

    def test_ulp_resolution_limit_at_large_time(self) -> None:
        # At t0 = 1e8, ulp(1e8) ~ 1.49e-8 >> tol = 1e-12; half-ULP target is unrepresentable
        t_target = 1e8 + 2.5 * math.ulp(1e8)
        bracket = impl.brent_dekker_ulp(
            lambda t: (t - 1e8) - 2.5 * math.ulp(1e8),
            1e8,
            1e8 + 100.0 * math.ulp(1e8),
            tol=1e-12,
            return_bracket=True,
        )
        self.assertIsInstance(bracket, impl.EventBracket)
        assert isinstance(bracket, impl.EventBracket)
        self.assertEqual(bracket.diagnosis, "time_resolution")
        self.assertLessEqual(bracket.lo, t_target)
        self.assertGreaterEqual(bracket.hi, t_target)
        self.assertLessEqual(bracket.flo * bracket.fhi, 0.0)

    def test_same_sign_error_and_endpoint_root(self) -> None:
        with self.assertRaises(ValueError):
            impl.brent_dekker_ulp(lambda x: x * x + 1.0, -1.0, 1.0)
        self.assertEqual(impl.brent_dekker_ulp(lambda x: x - 1.0, 1.0, 2.0), 1.0)


if __name__ == "__main__":
    unittest.main()
