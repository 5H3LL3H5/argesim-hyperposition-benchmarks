"""Independent negative tests: solver success is not an optimality proof."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s7_reference as s


class CertificateAudit(unittest.TestCase):
    def test_OPT_03_finite_feasible_false_entropy_success_is_rejected(self):
        # All nine populations equal one is feasible but not the weighted
        # entropy minimum for the D3Q27 lattice. Feed this finite, feasible
        # point with a forged success flag and disable candidate polishing.
        class BadResult:
            success = True
            x = np.zeros(6)
            message = "forged finite feasible success"
            nit = 1
        baseline = np.ones(9)
        with patch("s7_reference.minimize", return_value=BadResult()), \
             patch("s7_reference._polish", side_effect=lambda prob, z: z):
            result = s.entropy_minimum(s.D27, baseline)
        self.assertEqual(result.status, "FALLBACK")
        self.assertIn("KKT", result.reason)
        np.testing.assert_array_equal(result.populations, baseline)
        self.assertGreater(result.diagnostics["kkt"]["stationarity_scaled"], s.KKT_TOL)

    def test_OPT_03_finite_feasible_false_QP_success_is_rejected(self):
        baseline = np.ones(9)
        target = s.D27.B @ baseline + np.array([.1, 0, 0, 0, 0, 0])
        # A zero correction is feasible but is not stationary for this
        # reachable yy target. The output verifier must reject it even if
        # the candidate generator labels it a solved active-set problem.
        with patch("s7_reference._qp_active_sets", return_value=(np.zeros(6), 1)):
            result = s.reconstruct(s.D27, baseline, target)
        self.assertEqual(result.status, "FALLBACK")
        self.assertIn("KKT", result.reason)
        np.testing.assert_array_equal(result.populations, baseline)
        self.assertGreater(result.diagnostics["kkt"]["stationarity_scaled"], s.KKT_TOL)


if __name__ == "__main__":
    unittest.main(verbosity=2)
