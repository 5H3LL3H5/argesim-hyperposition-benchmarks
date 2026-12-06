"""Standalone unit tests for I_6 blind algorithm reconstruction."""

from __future__ import annotations

from fractions import Fraction
import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestI6AdaptiveRK(unittest.TestCase):
    """Verify FSAL eval counts, Riccati-Airy enclosure, and Hermite dense output."""

    def test_riccati_airy_enclosure_and_fsal_savings(self) -> None:
        # bsp:I_6_riccati: v' = t - v^2, v(0) = 0, exact rational enclosure at t = 1
        a_coeffs = [Fraction(1, 1)]
        for k in range(1, 8):
            a_coeffs.append(a_coeffs[-1] / (3 * k * (3 * k - 1)))
        w_sum = sum(a_coeffs[:7])
        d_sum = sum(3 * k * a_coeffs[k] for k in range(1, 7))
        a7 = a_coeffs[7]
        v_lo = float(d_sum / (w_sum + 2 * a7))
        v_hi = float((d_sum + 42 * a7) / w_sum)

        res = impl.integrate_adaptive_rk(
            lambda t, y: [t - y[0] * y[0]],
            (0.0, 1.0),
            [0.0],
            tableau=impl.DP54_TABLEAU,
            atol=1e-11,
            rtol=1e-11,
        )
        v1 = res.y[-1][0]
        self.assertGreaterEqual(v1, v_lo - 1e-10)
        self.assertLessEqual(v1, v_hi + 1e-10)
        self.assertLess(v1, 0.48)
        # FSAL evals = 1 + 6 * accepted + 6 * rejected for DP5(4)
        self.assertEqual(
            res.rhs_evals, 1 + 6 * (res.accepted_steps + res.rejected_steps)
        )

    def test_dense_output_hermite_accuracy_and_bs32(self) -> None:
        # Damped oscillator LB-01
        m, c, k = 2.0, 1.5, 8.0
        res = impl.integrate_adaptive_rk(
            lambda _t, y: [y[1], (-k * y[0] - c * y[1]) / m],
            (0.0, 2.0),
            [0.25, -0.5],
            tableau=impl.BS32_TABLEAU,
            atol=1e-8,
            rtol=1e-7,
        )
        self.assertEqual(
            res.rhs_evals, 1 + 3 * (res.accepted_steps + res.rejected_steps)
        )
        # Verify cubic Hermite interpolates endpoints and midpoint against exact ODE solution
        gamma = c / (2.0 * m)
        wd = math.sqrt(k / m - gamma * gamma)
        q0, v0 = 0.25, -0.5
        c2 = (v0 + gamma * q0) / wd
        seg = res.segments[len(res.segments) // 2]
        t_mid = seg.t_left + 0.5 * seg.h
        q_dense = seg.evaluate(t_mid)[0]
        q_exact = math.exp(-gamma * t_mid) * (
            q0 * math.cos(wd * t_mid) + c2 * math.sin(wd * t_mid)
        )
        self.assertLess(abs(q_dense - q_exact), 1e-6)


if __name__ == "__main__":
    unittest.main()
