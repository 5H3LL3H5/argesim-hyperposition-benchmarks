"""Standalone unit tests for I_1 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestI1Workflow(unittest.TestCase):
    """Verify classification, analytical benchmarks, order, and workflow."""

    def test_cooling_analytical_reference(self) -> None:
        # Sensor cooling from 60 C to 20 C ambient with tau = 2 s -> excess 40*exp(-1)
        t_val = impl.exact_cooling_temperature(2.0, t_env=20.0, t0=60.0, tau=2.0)
        self.assertAlmostEqual(t_val, 20.0 + 40.0 * math.exp(-1.0), places=12)

    def test_pendulum_period_small_and_large_angle(self) -> None:
        length = 1.0
        gravity = 9.81
        t0_lin = 2.0 * math.pi * math.sqrt(length / gravity)
        t_zero = impl.exact_pendulum_period(length, gravity, 0.0)
        self.assertAlmostEqual(t_zero, t0_lin, places=12)

        t_60 = impl.exact_pendulum_period(length, gravity, math.pi / 3.0)
        rel_diff = (t_60 - t0_lin) / t0_lin
        # Textbook reports ~6.819% relative difference at 60 deg vs small angle
        self.assertGreater(rel_diff, 0.068)
        self.assertLess(rel_diff, 0.075)

    def test_five_stage_workflow_convergence_and_checksum(self) -> None:
        tau = 2.0
        y0 = 40.0

        def rhs(_t: float, y: float) -> float:
            return -y / tau

        def exact(t: float) -> float:
            return y0 * math.exp(-t / tau)

        report = impl.run_five_stage_workflow(
            rhs=rhs,
            exact_fn=exact,
            t0=0.0,
            y0=y0,
            t_end=2.0,
            tol=1e-3,
            base_steps=20,
            seed=42,
            parameters={"tau": tau},
        )
        self.assertTrue(report["verified"])
        self.assertTrue(report["validated"])
        self.assertGreater(report["euler_orders"][-1], 0.95)
        self.assertGreater(report["heun_orders"][-1], 1.95)
        self.assertEqual(len(str(report["checksum_sha256"])), 64)

    def test_problem_classification_branches(self) -> None:
        self.assertEqual(
            impl.classify_problem(has_spatial_derivatives=True).problem_class, "PDE"
        )
        self.assertEqual(
            impl.classify_problem(
                has_discrete_events=True, is_pure_event_driven=True
            ).problem_class,
            "DES",
        )
        self.assertEqual(
            impl.classify_problem(has_discrete_events=True).problem_class, "hybrid"
        )
        self.assertEqual(
            impl.classify_problem(has_algebraic_constraints=True).problem_class, "DAE"
        )
        self.assertEqual(
            impl.classify_problem(stiffness_ratio=100.0).problem_class, "stiff_ODE"
        )
        self.assertEqual(impl.classify_problem().problem_class, "nonstiff_ODE")


if __name__ == "__main__":
    unittest.main()
