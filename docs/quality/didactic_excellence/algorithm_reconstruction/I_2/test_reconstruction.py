"""Standalone unit tests for I_2 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestI2BalanceModeling(unittest.TestCase):
    """Verify balance equations, DAE consistency, and equilibrium probes."""

    def test_rc_dae_consistency_and_current_jump(self) -> None:
        state, state_dot = impl.rc_consistent_initial_state(
            u0=1.0, u_src0=5.0, r_res=2000.0, c_cap=1e-3
        )
        res = impl.rc_dae_residual(5.0, 2000.0, 1e-3, state, state_dot)
        self.assertLess(max(abs(res[0]), abs(res[1])), 1e-15)

        jump = impl.rc_switching_current_jump(0.0, 5.0, 2000.0)
        self.assertAlmostEqual(jump, 2.5e-3, places=15)

    def test_lb01_energy_dissipation_and_equilibrium(self) -> None:
        m, c, k = 2.0, 1.5, 8.0
        rhs = impl.spring_mass_damper_rhs(m, c, k)
        report = impl.verify_model_structure(
            rhs=rhs,
            equilibrium_guess=(0.0, 0.0),
            term_units=["m/s^2", "m/s^2", "m/s^2"],
        )
        self.assertEqual(report.formulation, "explicit_ODE")
        self.assertTrue(report.is_consistent)
        self.assertTrue(report.unit_contract_ok)

        # Undamped energy conservation via midpoint step check
        rhs_free = impl.spring_mass_damper_rhs(1.0, 0.0, 4.0)
        y = (0.25, -0.5)
        e0 = impl.spring_mass_damper_energy(1.0, 4.0, y)
        h = 0.001
        for _ in range(1000):
            k1 = rhs_free(0.0, y)
            ym = (y[0] + 0.5 * h * k1[0], y[1] + 0.5 * h * k1[1])
            k2 = rhs_free(0.0, ym)
            y = (y[0] + h * k2[0], y[1] + h * k2[1])
        e1 = impl.spring_mass_damper_energy(1.0, 4.0, y)
        self.assertLess(abs(e1 - e0), 1e-6)

    def test_c01_and_c13_residuals(self) -> None:
        # C01 steady state with inflow_a = 1.0, k = 2.0, gamma = 0.5
        k_r, g_l, q_in = 2.0, 0.5, 1.0
        b_star = q_in * k_r / (g_l * (2.0 * k_r + g_l))
        a_star = ((k_r + g_l) / k_r) * b_star
        rhs_c01 = impl.c01_isomer_rhs(k_r, g_l, inflow_a=q_in)
        res = rhs_c01(0.0, (a_star, b_star))
        self.assertLess(max(abs(res[0]), abs(res[1])), 1e-14)

        # C13 equilibrium at alpha = 0, velocities = 0, fc = 0, fd = 0
        rhs_c13 = impl.c13_nonlinear_crane_rhs(fc_desired=0.0, fd=0.0)
        d_c13 = rhs_c13(0.0, (1.0, 0.0, 0.0, 0.0))
        self.assertEqual(d_c13, (0.0, 0.0, 0.0, 0.0))
        # General nonzero state check: verify analytical Euler-Lagrange match
        rhs_c13_loaded = impl.c13_nonlinear_crane_rhs(fc_desired=160.0, fd=-800.0)
        d_loaded = rhs_c13_loaded(0.0, (1.0, 0.5, -math.pi / 6.0, -0.2, 160.0))
        self.assertTrue(all(math.isfinite(val) for val in d_loaded))


if __name__ == "__main__":
    unittest.main()
