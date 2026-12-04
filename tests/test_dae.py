import importlib.util
import math
import unittest

from argesim_benchmarks import solve_dae
from argesim_benchmarks.solvers import rattle_circle_step, solve_rattle_pendulum


class RattlePendulumRegressionTests(unittest.TestCase):
    def test_stationary_bottom_equilibrium_derivatives_include_constraint_force(self):
        # PR#100-3: Stationary bottom pendulum (0, -1), v=(0, 0) has zero net acceleration.
        sol = solve_rattle_pendulum(
            initial_position=(0.0, -1.0),
            initial_velocity=(0.0, 0.0),
            t_bound=0.5,
            step=0.1,
            length=1.0,
            gravity=9.81,
        )
        for deriv in sol.derivatives:
            for comp in deriv:
                self.assertAlmostEqual(comp, 0.0, places=13)
        for state in sol.differential:
            self.assertAlmostEqual(state[0], 0.0, places=14)
            self.assertAlmostEqual(state[1], -1.0, places=14)
            self.assertAlmostEqual(state[2], 0.0, places=14)
            self.assertAlmostEqual(state[3], 0.0, places=14)

    def test_nominal_endpoint_snaps_without_roundoff_velocity_corruption(self):
        # PR#100-4: step=0.1, t_bound=1.0 must not take a ~1.11e-16 residual step.
        sol = solve_rattle_pendulum(
            initial_position=(1.0, 0.0),
            initial_velocity=(0.0, 0.0),
            t_bound=1.0,
            step=0.1,
            length=1.0,
            gravity=9.81,
        )
        self.assertEqual(len(sol.times), 11)
        self.assertEqual(sol.times[-1], 1.0)
        self.assertLess(sol.max_residual, 1.0e-13)
        # Verify final state matches 10 exact 0.1 steps (no ~1.11e-16 roundoff division).
        q, v = (1.0, 0.0), (0.0, 0.0)
        for _ in range(10):
            q, v = rattle_circle_step(q, v, 0.1, acceleration=(0.0, -9.81), length=1.0)
        self.assertAlmostEqual(sol.differential[-1][0], q[0], delta=1.0e-12)
        self.assertAlmostEqual(sol.differential[-1][1], q[1], delta=1.0e-12)
        self.assertAlmostEqual(sol.differential[-1][2], v[0], delta=1.0e-11)
        self.assertAlmostEqual(sol.differential[-1][3], v[1], delta=1.0e-11)

        # Also check non-power-of-two exact multiple (step=0.03, t_bound=0.33 -> 11*0.03 < 0.33 by 5.55e-17).
        sol_033 = solve_rattle_pendulum(
            initial_position=(1.0, 0.0),
            initial_velocity=(0.0, 0.0),
            t_bound=0.33,
            step=0.03,
        )
        self.assertEqual(len(sol_033.times), 12)
        self.assertEqual(sol_033.times[-1], 0.33)


@unittest.skipUnless(importlib.util.find_spec("casadi"), "optional DAE backend")
class ResidualDAETests(unittest.TestCase):
    def test_nonlinear_implicit_rate_and_constraint(self):
        # x'=-x, z=x²+t; rate enters through a nonsingular nonlinear mass term.
        def residual(t, x, v, z):
            return ((1 + z[0]) * (v[0] + x[0]), z[0] - x[0] ** 2 - t)

        sol = solve_dae(
            residual, times=(0, 0.013, 0.4, 1), x0=(1,), xdot0=(-1,), z0=(1,)
        )
        for t, x, z, v in zip(
            sol.times, sol.differential, sol.algebraic, sol.derivatives
        ):
            self.assertAlmostEqual(x[0], math.exp(-t), delta=2e-7)
            self.assertAlmostEqual(z[0], math.exp(-2 * t) + t, delta=3e-7)
            self.assertAlmostEqual(v[0], -x[0], delta=1e-7)
        self.assertLess(sol.max_residual, 1e-6)

    def test_invalid_initial_data_and_index(self):
        opts = {"times": (0, 1), "x0": (1,), "xdot0": (0,), "z0": (0,)}
        with self.assertRaisesRegex(ValueError, "initial tuple"):
            solve_dae(lambda t, x, v, z: (v[0], z[0] - x[0]), **opts)
        with self.assertRaisesRegex(ValueError, "singular"):
            solve_dae(lambda t, x, v, z: (v[0], x[0] - 1), **opts)
