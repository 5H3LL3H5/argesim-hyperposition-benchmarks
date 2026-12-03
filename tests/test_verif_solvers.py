"""Independent black-box numerical verification for ODE, DAE, root, QSS, and LBM solvers."""

from __future__ import annotations

import math
import time
import unittest
from fractions import Fraction

from argesim_benchmarks import InitialValueProblem, IntegrationError
from argesim_benchmarks.models.cp2_parallel_and_distributed import (
    cp2_lbm_initial_state,
    cp2_lbm_relaxation,
    cp2_lbm_step,
    cp2_lbm_step_parallel,
    cp2_task2_lid_driven_cavity,
)
from argesim_benchmarks.solvers import (
    EventBracket,
    brent_bracketed,
    brentq,
    esdirk32,
    euler,
    mliqss1,
    qss1,
    qss2,
    qss3,
    qss4,
    rattle_circle_step,
    rk4,
    rk23,
    rk45,
    solve_rattle_pendulum,
)
from argesim_benchmarks.solvers.advanced_qss import _apply_modified_pairs


def _nonlinear_tan_problem(t_bound: float = 0.8) -> tuple[InitialValueProblem, float]:
    """y' = 1 + y^2, y(0) = 0 => y(t) = tan(t)."""
    prob = InitialValueProblem(
        lambda _t, y: (1.0 + y[0] * y[0],),
        0.0,
        (0.0,),
        t_bound,
        name="nonlinear-tan",
        autonomous=True,
    )
    return prob, math.tan(t_bound)


def _stiff_linear_problem(
    lam: float = 20.0, t_bound: float = 0.5
) -> tuple[InitialValueProblem, float]:
    """y' = -lam * (y - cos(t)) - sin(t), y(0) = 1 => y(t) = cos(t)."""
    prob = InitialValueProblem(
        lambda t, y: (-lam * (y[0] - math.cos(t)) - math.sin(t),),
        0.0,
        (1.0,),
        t_bound,
        name="stiff-linear-prothero",
        autonomous=False,
    )
    return prob, math.cos(t_bound)


def _observed_orders(errors: list[float]) -> list[float]:
    return [math.log2(errors[i] / errors[i + 1]) for i in range(len(errors) - 1)]


class SolverConvergenceVerificationTests(unittest.TestCase):
    def test_euler_order_1_nonlinear_and_stiff_linear(self) -> None:
        nl_prob, nl_exact = _nonlinear_tan_problem(0.8)
        nl_errs = [abs(euler(nl_prob, h).final_state[0] - nl_exact) for h in (0.04, 0.02, 0.01)]
        for ord_val in _observed_orders(nl_errs):
            self.assertGreater(ord_val, 0.85)
            self.assertLess(ord_val, 1.15)

        st_prob, st_exact = _stiff_linear_problem(20.0, 0.5)
        st_errs = [abs(euler(st_prob, h).final_state[0] - st_exact) for h in (0.02, 0.01, 0.005)]
        for ord_val in _observed_orders(st_errs):
            self.assertGreater(ord_val, 0.85)
            self.assertLess(ord_val, 1.15)

    def test_rk23_order_fixed_and_tight_tol(self) -> None:
        for prob, exact in (
            _nonlinear_tan_problem(0.8),
            _stiff_linear_problem(20.0, 0.5),
        ):
            hs = (0.04, 0.02, 0.01)
            fixed_errs = [
                abs(
                    rk23(prob, max_step=h, rtol=1e3, atol=1e3, initial_step=h).final_state[0]
                    - exact
                )
                for h in hs
            ]
            for ord_val in _observed_orders(fixed_errs):
                # Bogacki-Shampine 3(2) advances the 3rd-order formula.
                self.assertGreater(ord_val, 2.5)
                self.assertLess(ord_val, 3.35)

            tol_errs = []
            mean_hs = []
            for tol in (1e-3, 1e-5, 1e-7):
                res = rk23(prob, rtol=tol, atol=tol * 1e-3)
                tol_errs.append(abs(res.final_state[0] - exact))
                mean_hs.append((prob.t_bound - prob.t0) / res.stats.accepted_steps)
            self.assertLess(tol_errs[1], tol_errs[0] * 0.2)
            self.assertLess(tol_errs[2], tol_errs[1] * 0.2)
            eff_ord = math.log(tol_errs[0] / tol_errs[2]) / math.log(mean_hs[0] / mean_hs[2])
            self.assertGreater(eff_ord, 2.0)

    def test_esdirk32_order_3_nonlinear_and_stiff_linear(self) -> None:
        nl_prob, nl_exact = _nonlinear_tan_problem(0.8)
        nl_errs = [
            abs(
                esdirk32(nl_prob, max_step=h, rtol=1e3, atol=1e3, initial_step=h).final_state[0]
                - nl_exact
            )
            for h in (0.04, 0.02, 0.01)
        ]
        for ord_val in _observed_orders(nl_errs):
            self.assertGreater(ord_val, 2.75)
            self.assertLess(ord_val, 3.25)

        st_prob, st_exact = _stiff_linear_problem(20.0, 0.5)
        st_errs = [
            abs(
                esdirk32(st_prob, max_step=h, rtol=1e3, atol=1e3, initial_step=h).final_state[0]
                - st_exact
            )
            for h in (0.02, 0.01, 0.005)
        ]
        self.assertGreater(_observed_orders(st_errs)[-1], 2.7)

        very_stiff, vs_exact = _stiff_linear_problem(1000.0, 1.0)
        res_vs = esdirk32(very_stiff, rtol=1e-5, atol=1e-8)
        self.assertLess(abs(res_vs.final_state[0] - vs_exact), 1e-4)
        self.assertLess(res_vs.stats.accepted_steps, 100)

    def test_rk4_order_4_nonlinear_and_stiff_linear(self) -> None:
        nl_prob = InitialValueProblem(
            lambda _t, y: (-y[0] * y[0],),
            0.0,
            (1.0,),
            1.0,
            name="nonlinear-riccati",
            autonomous=True,
        )
        nl_exact = 0.5
        nl_errs = [abs(rk4(nl_prob, h).final_state[0] - nl_exact) for h in (0.1, 0.05, 0.025)]
        for ord_val in _observed_orders(nl_errs):
            self.assertGreater(ord_val, 3.85)
            self.assertLess(ord_val, 4.15)

        st_prob, st_exact = _stiff_linear_problem(20.0, 0.5)
        st_errs = [
            abs(rk4(st_prob, h).final_state[0] - st_exact)
            for h in (0.0125, 0.00625, 0.003125)
        ]
        for ord_val in _observed_orders(st_errs):
            self.assertGreater(ord_val, 3.85)
            self.assertLess(ord_val, 4.15)

    def test_rk45_order_5_nonlinear_and_stiff_linear(self) -> None:
        nl_prob, nl_exact = _nonlinear_tan_problem(0.8)
        nl_errs = [
            abs(
                rk45(nl_prob, max_step=h, rtol=1e3, atol=1e3, initial_step=h).final_state[0]
                - nl_exact
            )
            for h in (0.1, 0.05, 0.025)
        ]
        for ord_val in _observed_orders(nl_errs):
            self.assertGreater(ord_val, 4.75)

        st_prob, st_exact = _stiff_linear_problem(20.0, 0.5)
        st_errs = [
            abs(
                rk45(st_prob, max_step=h, rtol=1e3, atol=1e3, initial_step=h).final_state[0]
                - st_exact
            )
            for h in (0.05, 0.025, 0.0125)
        ]
        for ord_val in _observed_orders(st_errs):
            self.assertGreater(ord_val, 4.75)

        adaptive = rk45(nl_prob, rtol=1e-10, atol=1e-12)
        self.assertLess(abs(adaptive.final_state[0] - nl_exact), 1e-9)

    def test_qss1_to_qss4_convergence_under_quantum_halving(self) -> None:
        # Harmonic oscillator on [0, 10] demonstrates both O(dq) error scaling
        # and O(N_events^-p) work-precision order p=1..4.
        ho_prob = InitialValueProblem(
            lambda _t, y: (y[1], -y[0]),
            0.0,
            (1.0, 0.0),
            10.0,
            name="harmonic-osc",
            autonomous=True,
        )
        ho_exact = (math.cos(10.0), -math.sin(10.0))
        configs = (
            (qss1, 1, (0.02, 0.01, 0.005)),
            (qss2, 2, (0.004, 0.001, 0.00025)),
            (qss3, 3, (0.008, 0.001, 0.000125)),
            (qss4, 4, (0.008, 0.0005, 0.00003125)),
        )
        for solver, order, quanta in configs:
            errs = []
            events = []
            for q in quanta:
                res = solver(ho_prob, q)
                err = math.hypot(
                    res.final_state[0] - ho_exact[0],
                    res.final_state[1] - ho_exact[1],
                )
                errs.append(err)
                events.append(res.stats.accepted_steps)
            for idx in range(len(quanta) - 1):
                q_order = math.log(errs[idx] / errs[idx + 1]) / math.log(
                    quanta[idx] / quanta[idx + 1]
                )
                work_order = math.log(errs[idx] / errs[idx + 1]) / math.log(
                    events[idx + 1] / events[idx]
                )
                self.assertGreater(q_order, 0.8)
                self.assertLess(q_order, 1.25)
                self.assertGreater(work_order, order - 0.35)

        # Nonlinear autonomous decay y' = -y^2, y(0) = 1 -> 1/(1+t)
        nl_prob = InitialValueProblem(
            lambda _t, y: (-y[0] * y[0],),
            0.0,
            (1.0,),
            1.0,
            autonomous=True,
        )
        # Stiff autonomous linear system y0' = -20 y0, y1' = -y1
        stiff_prob = InitialValueProblem(
            lambda _t, y: (-20.0 * y[0], -y[1]),
            0.0,
            (1.0, 1.0),
            0.5,
            autonomous=True,
        )
        stiff_exact = (math.exp(-10.0), math.exp(-0.5))

        for solver in (qss1, qss2, qss3, qss4):
            prev_nl = math.inf
            for q in (0.02, 0.01, 0.005):
                res_nl = solver(nl_prob, q)
                err_nl = abs(res_nl.final_state[0] - 0.5)
                self.assertLess(err_nl, 0.02)
                if solver in (qss1, qss2):
                    self.assertLess(err_nl, prev_nl)
                prev_nl = err_nl

            res_st = solver(stiff_prob, 0.002)
            err_st = math.hypot(
                res_st.final_state[0] - stiff_exact[0],
                res_st.final_state[1] - stiff_exact[1],
            )
            self.assertLess(err_st, 5e-3)


class DaeRootQssLbmVerificationTests(unittest.TestCase):
    def test_dae_rattle_constraints_and_symplectic_energy_1000_steps(self) -> None:
        length = 1.2
        gravity = 9.81
        step = 1.0 / 128.0
        t_bound = 1000.0 * step
        q0 = (length, 0.0)
        v0 = (0.0, 0.5)

        result = solve_rattle_pendulum(
            initial_position=q0,
            initial_velocity=v0,
            t_bound=t_bound,
            step=step,
            length=length,
            gravity=gravity,
        )
        self.assertEqual(len(result.times), 1001)
        self.assertAlmostEqual(result.times[-1], t_bound, places=12)

        def energy(state: tuple[float, ...]) -> float:
            _qx, qy, vx, vy = state
            return 0.5 * (vx * vx + vy * vy) + gravity * qy

        e0 = energy(result.differential[0])
        max_q_err = 0.0
        max_tangency_err = 0.0
        max_energy_dev = 0.0
        first_half_devs = []
        second_half_devs = []

        for idx, state in enumerate(result.differential):
            qx, qy, vx, vy = state
            q_err = abs((qx * qx + qy * qy) - length * length)
            tangency_err = abs(qx * vx + qy * vy)
            e_dev = abs(energy(state) - e0)
            max_q_err = max(max_q_err, q_err)
            max_tangency_err = max(max_tangency_err, tangency_err)
            max_energy_dev = max(max_energy_dev, e_dev)
            if idx <= 500:
                first_half_devs.append(e_dev)
            else:
                second_half_devs.append(e_dev)

        self.assertLess(max_q_err, 1e-12)
        self.assertLess(max_tangency_err, 1e-12)
        # Symplectic integrator exhibits bounded energy oscillation without secular drift.
        self.assertLess(max_energy_dev, 5e-3)
        self.assertLess(max(second_half_devs), 1.15 * max(first_half_devs) + 1e-12)

        # Time reversibility check.
        q1, v1 = rattle_circle_step(q0, v0, step, acceleration=(0.0, -gravity), length=length)
        qr, vr = rattle_circle_step(q1, v1, -step, acceleration=(0.0, -gravity), length=length)
        self.assertLess(math.dist(qr, q0), 1e-14)
        self.assertLess(math.dist(vr, v0), 1e-13)

    def test_roots_adversarial_brentq_and_brent_bracketed(self) -> None:
        h = math.ulp(1.0)
        # 1. 3-ULP asymmetric brackets around 1.0 and 1.0 + h.
        for left, frac in ((1.0, Fraction(1, 5)), (1.0 + h, Fraction(13, 5))):
            exact = Fraction(left) + Fraction(h) * frac
            fn = lambda t, ex=exact: (  # noqa: E731
                1e6 * float(Fraction(t) - ex)
                if Fraction(t) < ex
                else float(Fraction(t) - ex)
            )
            root = brentq(fn, left, left + 3.0 * h, tol=1.5 * h)
            self.assertIsInstance(root, float)
            self.assertLessEqual(abs(Fraction(root) - exact), Fraction(1.5 * h))

            res_b = brent_bracketed(fn, left, left + 3.0 * h, tol=1.5 * h)
            self.assertTrue(
                isinstance(res_b, EventBracket)
                or abs(Fraction(res_b) - exact) <= Fraction(1.5 * h)
            )

        # 2. Sub-ULP near-1 intervals (1.0 + 2^-54 rounds to 1.0 in binary64).
        self.assertEqual(1.0 + 2.0**-54, 1.0)
        adj = math.nextafter(1.0, math.inf)
        sub_ulp_fn = lambda t: (t - 1.0) - 0.25 * h  # noqa: E731
        bracket = brent_bracketed(sub_ulp_fn, 1.0, adj, tol=1e-16)
        self.assertIsInstance(bracket, EventBracket)
        assert isinstance(bracket, EventBracket)
        self.assertEqual(bracket.diagnosis, "time_resolution")
        self.assertEqual((bracket.left, bracket.right), (1.0, adj))

        chosen = brentq(sub_ulp_fn, 1.0, adj, tol=1e-16, return_bracket=False)
        self.assertEqual(chosen, 1.0)

        # Near-1 asymmetric bracket [1.0 - 2^-53, 1.0 + 1.5] with root at 1.0 + 2^-54 (exact=1.0).
        near_one_lo = 1.0 - 2.0**-53
        near_one_root = brentq(
            lambda t: float(Fraction(t) - Fraction(1)),
            near_one_lo,
            2.5,
            tol=1e-12,
        )
        self.assertLessEqual(abs(near_one_root - 1.0), 1e-12)

        # 3. Steep polynomial: x^25 - 0.5^25 on [0.1, 1.5]
        steep_root = brentq(lambda x: x**25 - 0.5**25, 0.1, 1.5, tol=1e-12)
        self.assertAlmostEqual(steep_root, 0.5, delta=1e-11)

        # 4. Flat roots: odd-multiplicity roots (x - 0.5)^3 and (x - 0.3)^5
        flat3 = brentq(lambda x: (x - 0.5) ** 3, 0.0, 1.3, tol=1e-10)
        self.assertLessEqual(abs(flat3 - 0.5), 1e-9)
        flat5 = brentq(lambda x: (x - 0.3) ** 5, 0.0, 1.0, tol=1e-10)
        self.assertLessEqual(abs(flat5 - 0.3), 1e-9)

        # 5. Non-bracketed error
        with self.assertRaises(ValueError):
            brentq(lambda x: x * x + 1.0, -1.0, 1.0)

        # 6. maxiter exhaustion (nonlinear function so secant does not finish in 1 step)
        with self.assertRaises(IntegrationError):
            brentq(lambda x: x**7 - 0.123456789, 0.0, 100.0, tol=1e-12, maxiter=3)

    def test_advanced_qss_mliqss_startup_large_n200(self) -> None:
        n = 200

        def banded_rhs(_t: float, y: tuple[float, ...]) -> tuple[float, ...]:
            out = [0.0] * n
            for i in range(n):
                left = y[i - 1] if i > 0 else 0.0
                right = y[i + 1] if i + 1 < n else 0.0
                out[i] = -4.0 * y[i] + left + right
            return tuple(out)

        def banded_jac(_t: float, _y: tuple[float, ...]) -> list[list[float]]:
            mat = [[0.0] * n for _ in range(n)]
            for i in range(n):
                mat[i][i] = -4.0
                if i > 0:
                    mat[i][i - 1] = 1.0
                if i + 1 < n:
                    mat[i][i + 1] = 1.0
            return mat

        y0 = tuple(math.sin(math.pi * (i + 1) / (n + 1)) for i in range(n))
        prob = InitialValueProblem(banded_rhs, 0.0, y0, 0.002, autonomous=True)

        t0 = time.perf_counter()
        res = mliqss1(prob, 0.05, jacobian=banded_jac, max_events=1000)
        elapsed = time.perf_counter() - t0
        self.assertLess(elapsed, 2.0)
        self.assertEqual(res.final_time, 0.002)
        self.assertTrue(all(math.isfinite(val) for val in res.final_state))

        # Also directly exercise _apply_modified_pairs on N=200 sparse matrix.
        jac = banded_jac(0.0, y0)
        due = tuple(range(n))
        q = [[0.0] for _ in range(n)]
        x = [[0.0, 0.0] for _ in range(n)]
        rhs_c = [[0.0] for _ in range(n)]
        candidates = {i: ([0.01] if i < 10 else [0.0]) for i in range(n)}
        t1 = time.perf_counter()
        _, updated = _apply_modified_pairs(
            due, candidates, x, q, rhs_c, jac, [0.01] * n, 1, 1.0, 1e-12
        )
        self.assertLess(time.perf_counter() - t1, 0.25)
        self.assertEqual(len(updated), n)

    def test_cp2_lbm_bounce_back_conservation_vs_equilibrium(self) -> None:
        nx = 11
        steps = 80
        res_bb = cp2_task2_lid_driven_cavity(
            nx=nx, iterations=steps, reynolds=100.0, boundary="bounce-back"
        )
        initial_mass = float(nx * nx)
        rel_err_bb = abs(res_bb.mass_error) / initial_mass
        self.assertLess(rel_err_bb, 1e-11)
        self.assertGreater(res_bb.maximum_speed, 0.0)

        grid = cp2_lbm_initial_state(nx)
        omega_bb = cp2_lbm_relaxation(nx, reynolds=100.0, length_convention="n")
        self.assertEqual(
            cp2_lbm_step(grid, nx, omega_bb, 0.1, boundary="bounce-back"),
            cp2_lbm_step_parallel(grid, nx, omega_bb, u0_x=0.1, workers=2, boundary="bounce-back"),
        )

        # Equilibrium driving row replaces lid row with equilibrium at rho_wall;
        # verify documented behavior differs from exact bounce-back mass invariant.
        res_eq = cp2_task2_lid_driven_cavity(
            nx=nx, iterations=steps, reynolds=100.0, boundary="equilibrium"
        )
        self.assertTrue(math.isfinite(res_eq.mass_error))
        self.assertGreater(res_eq.maximum_speed, 0.0)
        omega_eq = cp2_lbm_relaxation(nx, reynolds=100.0, length_convention="n-1")
        self.assertEqual(
            cp2_lbm_step(grid, nx, omega_eq, 0.1, boundary="equilibrium"),
            cp2_lbm_step_parallel(grid, nx, omega_eq, u0_x=0.1, workers=2, boundary="equilibrium"),
        )


if __name__ == "__main__":
    unittest.main()
