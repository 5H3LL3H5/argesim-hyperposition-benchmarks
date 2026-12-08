"""Regression tests for bounded candidate recovery, never tolerance relaxation."""

import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace

AVAILABLE = (
    sys.version_info >= (3, 11) and importlib.util.find_spec("scipy") is not None
)
if AVAILABLE:
    import numpy as np
    from argesim_benchmarks.experiments import s7_reference as s


@unittest.skipUnless(AVAILABLE, "S7 requires Python >=3.11 and SciPy")
class Recovery(unittest.TestCase):
    def test_observed_cases(self):
        path = (
            Path(__file__).resolve().parents[1]
            / "docs/studies/135-fv-lbm-contract/s7-reference/compare_baselines.py"
        )
        spec = importlib.util.spec_from_file_location("s7_comparison_cases", path)
        mod = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"s7_reference": s}):
            spec.loader.exec_module(mod)
        for index in (3, 7):
            with self.subTest(index=index):
                case = list(mod.cases(s.D27))[index]
                result = s.reconstruct(
                    s.D27,
                    case["f"],
                    case["target"],
                    eps=case["eps"],
                    entropy_budget=0.0,
                )
                self.assertTrue(result.is_optimal, result.reason)
                self.assertLessEqual(
                    result.diagnostics["kkt"]["stationarity_scaled"], s.KKT_TOL
                )
                self.assertLessEqual(
                    result.diagnostics["entropy_change"],
                    result.diagnostics["entropy_budget_tolerance"],
                )
                self.assertGreaterEqual(result.populations.min(), case["eps"])
                np.testing.assert_allclose(
                    s.invariant_vector(s.D27, result.populations),
                    s.invariant_vector(s.D27, case["f"]),
                    rtol=0,
                    atol=result.diagnostics["invariant_tolerance"],
                )

    def test_failed_status_requires_certificate(self):
        original = s.minimize

        def failed(*args, **kwargs):
            result = original(*args, **kwargs)
            result.success = False
            result.status = 8
            return result

        with patch.object(s, "minimize", side_effect=failed):
            result = s.entropy_minimum(s.D27, np.ones(9))
        self.assertTrue(result.is_optimal)
        self.assertFalse(result.diagnostics["attempts"][0]["success"])
        self.assertLessEqual(
            result.diagnostics["kkt"]["stationarity_scaled"], s.KKT_TOL
        )

    def test_bad_candidates_remain_fallback(self):
        for coordinates in (np.zeros(6), np.full(6, np.nan), np.full(6, 100.0)):
            with self.subTest(coordinates=coordinates):
                fake = SimpleNamespace(
                    x=coordinates, success=True, status=0, nit=1, message="forged"
                )
                with (
                    patch.object(s, "minimize", return_value=fake) as solver,
                    patch.object(s, "_polish", side_effect=lambda p, z: z),
                ):
                    result = s.entropy_minimum(s.D27, np.ones(9))
                self.assertEqual(result.status, "FALLBACK")
                np.testing.assert_array_equal(result.populations, np.ones(9))
                self.assertLessEqual(solver.call_count, 3)

    def test_polish_failure_is_bounded(self):
        fake = SimpleNamespace(
            x=np.zeros(6), success=False, status=8, nit=1, message="failed"
        )
        with (
            patch.object(s, "minimize", return_value=fake) as solver,
            patch.object(s, "_polish", side_effect=ArithmeticError("probe")),
        ):
            result = s.entropy_minimum(s.D27, np.ones(9))
        self.assertEqual(result.status, "FALLBACK")
        self.assertEqual(solver.call_count, 3)

    def test_movable_zero_candidate_retries_and_counts_work(self):
        boundary = np.zeros(6)
        boundary[0] = 1.0 / 9.0
        fake = SimpleNamespace(
            x=boundary, success=True, status=0, nit=7, message="boundary"
        )
        original_solver, original_polish = s.minimize, s._polish
        calls = []

        def solver(*args, **kwargs):
            calls.append(1)
            return fake if len(calls) == 1 else original_solver(*args, **kwargs)

        def polish(prob, z):
            return z if np.array_equal(z, boundary) else original_polish(prob, z)

        with (
            patch.object(s, "minimize", side_effect=solver),
            patch.object(s, "_polish", side_effect=polish),
        ):
            result = s.entropy_minimum(s.D27, np.ones(9))
        self.assertTrue(result.is_optimal, result.reason)
        self.assertGreater(len(calls), 1)
        self.assertLessEqual(len(calls), 3)
        attempts = result.diagnostics["attempts"]
        self.assertTrue(
            any("movable zero" in c["reason"] for c in attempts[0]["checks"])
        )
        self.assertEqual(
            result.diagnostics["work_units"], sum(a["iterations"] for a in attempts)
        )
        self.assertGreater(result.diagnostics["work_units"], attempts[-1]["iterations"])

    def test_all_boundary_candidates_exhaust_safely(self):
        boundary = np.zeros(6)
        boundary[0] = 1.0 / 9.0
        fake = SimpleNamespace(
            x=boundary, success=True, status=0, nit=7, message="boundary"
        )
        with (
            patch.object(s, "minimize", return_value=fake) as solver,
            patch.object(s, "_polish", side_effect=lambda p, z: z),
        ):
            result = s.entropy_minimum(s.D27, np.ones(9))
        self.assertEqual(solver.call_count, 3)
        self.assertEqual(result.status, "FALLBACK")
        np.testing.assert_array_equal(result.populations, np.ones(9))
        self.assertEqual(result.diagnostics["work_units"], 21)
        self.assertEqual(len(result.diagnostics["attempts"]), 3)

    def test_iteration_budget_zero(self):
        with patch.object(s, "minimize") as solver:
            result = s.entropy_minimum(s.D27, np.ones(9), maxiter=0)
        solver.assert_not_called()
        self.assertEqual(result.status, "FALLBACK")


if __name__ == "__main__":
    unittest.main()
