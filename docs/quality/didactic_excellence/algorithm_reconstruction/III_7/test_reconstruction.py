"""Standalone unit tests for III_7 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII7SystemIdentification(unittest.TestCase):
    """Verify leakage-free split, Householder QR ARX fit, and rollout vs teacher forcing."""

    def test_c18_arx22_exact_parameter_recovery_and_rollout(self) -> None:
        # True stable C18-style 2nd-order ARX: y_n = 1.4*y_{n-1} - 0.5*y_{n-2} + 0.3*u_n + 0.1*u_{n-1}
        theta_true = [1.4, -0.5, 0.3, 0.1]
        n = 200
        u = [math.sin(0.15 * k) + 0.4 * math.cos(0.37 * k) for k in range(n)]
        y = [0.0, 0.0]
        for k in range(2, n):
            y.append(
                theta_true[0] * y[k - 1]
                + theta_true[1] * y[k - 2]
                + theta_true[2] * u[k]
                + theta_true[3] * u[k - 1]
            )

        res = impl.identify_and_evaluate(u, y, na=2, nb=2, embargo=4)
        theta_est = res["theta"]
        assert isinstance(theta_est, list)
        for est, exact in zip(theta_est, theta_true):
            self.assertAlmostEqual(est, exact, places=10)
        self.assertLess(float(res["teacher_forcing_rmse"]), 1e-10)
        self.assertLess(float(res["free_run_rmse"]), 1e-10)

    def test_breakeven_amortization_contract(self) -> None:
        self.assertIsNone(impl.compute_breakeven_queries(10.0, 50.0, 0.5, 0.5))
        m_star = impl.compute_breakeven_queries(10.0, 50.0, 0.1, 1.1)
        self.assertAlmostEqual(m_star or 0.0, 60.0, places=12)


if __name__ == "__main__":
    unittest.main()
