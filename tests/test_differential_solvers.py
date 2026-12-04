"""Differential verification comparing custom solvers against SciPy solve_ivp."""

from __future__ import annotations

import importlib.util
import math
import unittest

from argesim_benchmarks import InitialValueProblem
from argesim_benchmarks.models.c01_lithium_cluster import C01Parameters, c01_problem
from argesim_benchmarks.solvers import esdirk32, liqss_bdf, qss3, qss4, rk45

HAS_SCIPY = importlib.util.find_spec("scipy") is not None


def _max_abs_diff(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    return max(abs(x - y) for x, y in zip(a, b))


@unittest.skipUnless(HAS_SCIPY, "scipy is required for differential solver verification")
class DifferentialSolverVerificationTests(unittest.TestCase):
    def test_stiff_robertson_against_radau_and_bdf(self) -> None:
        from scipy.integrate import solve_ivp as scipy_solve_ivp

        def rhs(_t: float, y: tuple[float, ...]) -> tuple[float, ...]:
            y1, y2, y3 = y
            return (
                -0.04 * y1 + 1.0e4 * y2 * y3,
                0.04 * y1 - 1.0e4 * y2 * y3 - 3.0e7 * y2 * y2,
                3.0e7 * y2 * y2,
            )

        t_bound = 2.0
        y0 = (1.0, 0.0, 0.0)
        prob = InitialValueProblem(rhs, 0.0, y0, t_bound, name="robertson", autonomous=True)

        ref_radau = scipy_solve_ivp(
            rhs, (0.0, t_bound), y0, method="Radau", rtol=1e-10, atol=1e-13
        )
        ref_bdf = scipy_solve_ivp(
            rhs, (0.0, t_bound), y0, method="BDF", rtol=1e-10, atol=1e-13
        )
        self.assertTrue(ref_radau.success and ref_bdf.success)
        y_radau = tuple(float(v) for v in ref_radau.y[:, -1])
        y_bdf = tuple(float(v) for v in ref_bdf.y[:, -1])
        self.assertLess(_max_abs_diff(y_radau, y_bdf), 1e-8)

        res_esdirk = esdirk32(prob, rtol=1e-6, atol=1e-9)
        res_lbdf = liqss_bdf(prob, 1e-6, rtol=1e-6, atol=1e-9)

        for res in (res_esdirk, res_lbdf):
            self.assertLess(_max_abs_diff(res.final_state, y_radau), 5e-6)
            self.assertLess(_max_abs_diff(res.final_state, y_bdf), 5e-6)
            # Chemical species conservation: y1 + y2 + y3 == 1.
            self.assertAlmostEqual(sum(res.final_state), 1.0, delta=1e-9)

    def test_stiff_vanderpol_against_radau_and_bdf(self) -> None:
        from scipy.integrate import solve_ivp as scipy_solve_ivp

        mu = 10.0

        def rhs(_t: float, y: tuple[float, ...]) -> tuple[float, ...]:
            return (y[1], mu * (1.0 - y[0] * y[0]) * y[1] - y[0])

        t_bound = 1.5
        y0 = (2.0, 0.0)
        prob = InitialValueProblem(rhs, 0.0, y0, t_bound, name="vdp-stiff", autonomous=True)

        ref_radau = scipy_solve_ivp(
            rhs, (0.0, t_bound), y0, method="Radau", rtol=1e-10, atol=1e-12
        )
        ref_bdf = scipy_solve_ivp(
            rhs, (0.0, t_bound), y0, method="BDF", rtol=1e-10, atol=1e-12
        )
        y_radau = tuple(float(v) for v in ref_radau.y[:, -1])
        y_bdf = tuple(float(v) for v in ref_bdf.y[:, -1])
        self.assertLess(_max_abs_diff(y_radau, y_bdf), 1e-7)

        res_esdirk = esdirk32(prob, rtol=1e-6, atol=1e-9)
        res_lbdf = liqss_bdf(prob, 1e-5, rtol=1e-6, atol=1e-9)
        res_rk45 = rk45(prob, rtol=1e-6, atol=1e-9)

        self.assertLess(_max_abs_diff(res_esdirk.final_state, y_radau), 5e-5)
        self.assertLess(_max_abs_diff(res_lbdf.final_state, y_radau), 5e-5)
        self.assertLess(_max_abs_diff(res_rk45.final_state, y_radau), 5e-5)

    def test_nonstiff_harmonic_oscillator_against_dop853_and_radau(self) -> None:
        from scipy.integrate import solve_ivp as scipy_solve_ivp

        def rhs(_t: float, y: tuple[float, ...]) -> tuple[float, ...]:
            return (y[1], -y[0])

        t_bound = 1.5
        y0 = (1.0, 0.0)
        prob = InitialValueProblem(rhs, 0.0, y0, t_bound, name="harmonic", autonomous=True)

        ref_dop = scipy_solve_ivp(
            rhs, (0.0, t_bound), y0, method="DOP853", rtol=1e-12, atol=1e-14
        )
        ref_radau = scipy_solve_ivp(
            rhs, (0.0, t_bound), y0, method="Radau", rtol=1e-11, atol=1e-13
        )
        y_dop = tuple(float(v) for v in ref_dop.y[:, -1])
        y_radau = tuple(float(v) for v in ref_radau.y[:, -1])
        y_exact = (math.cos(t_bound), -math.sin(t_bound))
        self.assertLess(_max_abs_diff(y_dop, y_exact), 1e-11)
        self.assertLess(_max_abs_diff(y_radau, y_exact), 1e-9)

        res_rk45 = rk45(prob, rtol=1e-8, atol=1e-10)
        res_esdirk = esdirk32(prob, rtol=1e-7, atol=1e-9)
        res_lbdf = liqss_bdf(prob, 1e-3, rtol=1e-6, atol=1e-9)
        res_qss3 = qss3(prob, 1e-3)
        res_qss4 = qss4(prob, 1e-3)

        self.assertLess(_max_abs_diff(res_rk45.final_state, y_dop), 1e-7)
        self.assertLess(_max_abs_diff(res_esdirk.final_state, y_dop), 1e-5)
        self.assertLess(_max_abs_diff(res_lbdf.final_state, y_dop), 1e-4)
        self.assertLess(_max_abs_diff(res_qss3.final_state, y_dop), 5e-3)
        self.assertLess(_max_abs_diff(res_qss4.final_state, y_dop), 5e-3)

    def test_c01_style_and_stiff_c01_against_scipy(self) -> None:
        from scipy.integrate import solve_ivp as scipy_solve_ivp

        # 1. C01-style moderate loss rate: all 5 solver families including QSS3/QSS4.
        c01_mod = c01_problem(parameters=C01Parameters(loss_f=10.0), t_bound=0.25)
        ref_dop = scipy_solve_ivp(
            c01_mod.rhs,
            (c01_mod.t0, c01_mod.t_bound),
            c01_mod.y0,
            method="DOP853",
            rtol=1e-11,
            atol=1e-13,
        )
        y_dop = tuple(float(v) for v in ref_dop.y[:, -1])

        self.assertLess(_max_abs_diff(rk45(c01_mod, rtol=1e-7, atol=1e-10).final_state, y_dop), 1e-6)
        self.assertLess(
            _max_abs_diff(esdirk32(c01_mod, rtol=1e-7, atol=1e-10).final_state, y_dop), 1e-5
        )
        self.assertLess(
            _max_abs_diff(liqss_bdf(c01_mod, 5e-4, rtol=1e-6, atol=1e-9).final_state, y_dop),
            1e-5,
        )
        self.assertLess(_max_abs_diff(qss3(c01_mod, 2e-3).final_state, y_dop), 1e-3)
        self.assertLess(_max_abs_diff(qss4(c01_mod, 2e-3).final_state, y_dop), 1e-3)

        # 2. Official stiff C01 (loss_f=1000) against BDF & Radau on [0, 0.02].
        c01_stiff = c01_problem(t_bound=0.02)
        ref_bdf = scipy_solve_ivp(
            c01_stiff.rhs,
            (c01_stiff.t0, c01_stiff.t_bound),
            c01_stiff.y0,
            method="BDF",
            rtol=1e-10,
            atol=1e-12,
        )
        y_bdf = tuple(float(v) for v in ref_bdf.y[:, -1])
        self.assertLess(
            _max_abs_diff(esdirk32(c01_stiff, rtol=1e-5, atol=1e-8).final_state, y_bdf), 5e-5
        )
        self.assertLess(
            _max_abs_diff(liqss_bdf(c01_stiff, 5e-4, rtol=1e-5, atol=1e-8).final_state, y_bdf),
            5e-5,
        )


if __name__ == "__main__":
    unittest.main()
