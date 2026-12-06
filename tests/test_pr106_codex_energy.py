"""Numerical regression tests for PR #106 Codex P2 oscillator energy claims."""

from __future__ import annotations

import math
import re
import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from argesim_benchmarks.ivp import InitialValueProblem  # noqa: E402
from argesim_benchmarks.runtime import solve_ivp  # noqa: E402
from argesim_benchmarks.solvers.explicit import euler, rk4  # noqa: E402

CH05 = ROOT / "book" / "canonical" / "band1" / "ch05_ode_explizit.tex"
CH08 = ROOT / "book" / "canonical" / "band1" / "ch08_dae_zwangsbedingungen.tex"


def _physical_energy(
    q: Fraction | float, v: Fraction | float, m: Fraction | float, k: Fraction | float
) -> Fraction | float:
    return (m * v * v + k * q * q) / 2


def _modified_energy_verlet(
    q: Fraction | float,
    v: Fraction | float,
    m: Fraction | float,
    k: Fraction | float,
    h: Fraction | float,
) -> Fraction | float:
    omega2 = k / m
    denom = 1 - (h * h * omega2) / 4
    return (m * v * v) / (2 * denom) + (k * q * q) / 2


def _stoermer_verlet_step(
    q: Fraction | float,
    v: Fraction | float,
    omega2: Fraction | float,
    h: Fraction | float,
) -> tuple[Fraction | float, Fraction | float]:
    v_half = v - (h * omega2 * q) / 2
    q_next = q + h * v_half
    v_next = v_half - (h * omega2 * q_next) / 2
    return q_next, v_next


def _implicit_midpoint_step(
    q: Fraction | float,
    v: Fraction | float,
    omega2: Fraction | float,
    h: Fraction | float,
) -> tuple[Fraction | float, Fraction | float]:
    alpha = (h * h * omega2) / 4
    denom = 1 + alpha
    q_next = ((1 - alpha) * q + h * v) / denom
    v_next = (-h * omega2 * q + (1 - alpha) * v) / denom
    return q_next, v_next


def _rk4_step_linear_oscillator(
    q: Fraction,
    v: Fraction,
    omega2: Fraction,
    h: Fraction,
) -> tuple[Fraction, Fraction]:
    def rhs(state_q: Fraction, state_v: Fraction) -> tuple[Fraction, Fraction]:
        return state_v, -omega2 * state_q

    k1_q, k1_v = rhs(q, v)
    k2_q, k2_v = rhs(q + h * k1_q / 2, v + h * k1_v / 2)
    k3_q, k3_v = rhs(q + h * k2_q / 2, v + h * k2_v / 2)
    k4_q, k4_v = rhs(q + h * k3_q, v + h * k3_v)
    q_next = q + h * (k1_q + 2 * k2_q + 2 * k3_q + k4_q) / 6
    v_next = v + h * (k1_v + 2 * k2_v + 2 * k3_v + k4_v) / 6
    return q_next, v_next


class TestPR106CodexEnergy(unittest.TestCase):
    def test_codex_one_step_stoermer_verlet_exact_fraction_and_float(self) -> None:
        m_frac = Fraction(2)
        k_frac = Fraction(8)
        omega2_frac = k_frac / m_frac
        q0_frac = Fraction(1, 4)
        v0_frac = Fraction(0)
        h_frac = Fraction(1, 20)

        e0_frac = _physical_energy(q0_frac, v0_frac, m_frac, k_frac)
        self.assertEqual(e0_frac, Fraction(1, 4))

        q1_frac, v1_frac = _stoermer_verlet_step(q0_frac, v0_frac, omega2_frac, h_frac)
        e1_frac = _physical_energy(q1_frac, v1_frac, m_frac, k_frac)

        self.assertEqual(q1_frac, Fraction(199, 800))
        self.assertEqual(v1_frac, Fraction(-399, 8000))
        self.assertEqual(e1_frac, Fraction(15999601, 64000000))
        self.assertNotEqual(e1_frac, e0_frac)

        e0_float = _physical_energy(0.25, 0.0, 2.0, 8.0)
        q1_float, v1_float = _stoermer_verlet_step(0.25, 0.0, 4.0, 0.05)
        e1_float = _physical_energy(q1_float, v1_float, 2.0, 8.0)

        self.assertAlmostEqual(e0_float, 0.25, places=15)
        self.assertAlmostEqual(e1_float, 0.249993765625, places=15)
        self.assertLess(abs(e1_float - float(e1_frac)), 1e-15)

    def test_stoermer_verlet_exact_modified_quadratic_hamiltonian(self) -> None:
        m_frac = Fraction(2)
        k_frac = Fraction(8)
        omega2_frac = k_frac / m_frac
        h_frac = Fraction(1, 20)

        for q0, v0 in (
            (Fraction(1, 4), Fraction(0)),
            (Fraction(1, 4), Fraction(3, 10)),
        ):
            q, v = q0, v0
            h_mod_0 = _modified_energy_verlet(q, v, m_frac, k_frac, h_frac)
            for _ in range(250):
                q, v = _stoermer_verlet_step(q, v, omega2_frac, h_frac)
                h_mod_n = _modified_energy_verlet(q, v, m_frac, k_frac, h_frac)
                self.assertEqual(h_mod_n, h_mod_0)

        # Float check over 5000 steps (250 s) confirms no secular modified-energy drift
        qf, vf = 0.25, 0.0
        h_mod_float_0 = _modified_energy_verlet(qf, vf, 2.0, 8.0, 0.05)
        max_mod_err = 0.0
        for _ in range(5000):
            qf, vf = _stoermer_verlet_step(qf, vf, 4.0, 0.05)
            max_mod_err = max(
                max_mod_err,
                abs(_modified_energy_verlet(qf, vf, 2.0, 8.0, 0.05) - h_mod_float_0),
            )
        self.assertLess(max_mod_err, 1e-13)

    def test_stoermer_verlet_bounded_o_h2_oscillation_and_stability_limit(self) -> None:
        m = 2.0
        k = 8.0
        omega = 2.0
        omega2 = 4.0
        e0 = _physical_energy(0.25, 0.0, m, k)

        max_errs: list[float] = []
        for h in (0.2, 0.1, 0.05):
            self.assertLess(h * omega, 2.0)
            q, v = 0.25, 0.0
            energies: list[float] = [e0]
            for _ in range(2000):
                q, v = _stoermer_verlet_step(q, v, omega2, h)
                energies.append(_physical_energy(q, v, m, k))
            expected_lower = e0 * (1.0 - 0.25 * (h * omega) ** 2)
            self.assertGreaterEqual(min(energies), expected_lower - 1e-13)
            self.assertLessEqual(max(energies), e0 + 1e-13)
            max_errs.append(max(abs(e - e0) for e in energies))

        # Halving h reduces the oscillation bound by factor ~4 (O(h^2))
        self.assertAlmostEqual(max_errs[0] / max_errs[1], 4.0, delta=0.05)
        self.assertAlmostEqual(max_errs[1] / max_errs[2], 4.0, delta=0.05)

        # Outside stability window (h * omega > 2): energy diverges
        q_bad, v_bad = 0.25, 0.0
        for _ in range(40):
            q_bad, v_bad = _stoermer_verlet_step(q_bad, v_bad, omega2, 1.05)
        e_bad = _physical_energy(q_bad, v_bad, m, k)
        self.assertGreater(e_bad, 100.0 * e0)

    def test_implicit_midpoint_preserves_quadratic_energy_exactly(self) -> None:
        m_frac = Fraction(2)
        k_frac = Fraction(8)
        omega2_frac = k_frac / m_frac

        for h_frac in (Fraction(1, 20), Fraction(5, 2)):
            q, v = Fraction(1, 4), Fraction(3, 10)
            e0 = _physical_energy(q, v, m_frac, k_frac)
            for _ in range(200):
                q, v = _implicit_midpoint_step(q, v, omega2_frac, h_frac)
                self.assertEqual(_physical_energy(q, v, m_frac, k_frac), e0)

    def test_rk4_nonzero_secular_energy_drift(self) -> None:
        m_frac = Fraction(2)
        k_frac = Fraction(8)
        omega2_frac = k_frac / m_frac
        h_frac = Fraction(1, 20)

        q, v = Fraction(1, 4), Fraction(0)
        e_prev = _physical_energy(q, v, m_frac, k_frac)
        e_1s = None
        for step_idx in range(1, 201):
            q, v = _rk4_step_linear_oscillator(q, v, omega2_frac, h_frac)
            e_curr = _physical_energy(q, v, m_frac, k_frac)
            self.assertLess(e_curr, e_prev)
            e_prev = e_curr
            if step_idx == 20:
                e_1s = e_curr
        e_10s = e_prev

        assert e_1s is not None
        self.assertAlmostEqual(float(e_1s), 0.2499999306, places=10)
        self.assertAlmostEqual(float(e_10s), 0.2499993064, places=10)

        problem = InitialValueProblem(
            rhs=lambda _t, y: (y[1], -4.0 * y[0]),
            t0=0.0,
            y0=(0.25, 0.0),
            t_bound=10.0,
        )
        res = rk4(problem, step=0.05)
        q_end, v_end = res.states[-1]
        e_solver_10s = _physical_energy(q_end, v_end, 2.0, 8.0)
        self.assertLess(e_solver_10s, 0.25)
        self.assertAlmostEqual(e_solver_10s, float(e_10s), places=14)

    def test_euler_exact_energy_multiplier_and_fixed_horizon_convergence(self) -> None:
        m_frac = Fraction(2)
        k_frac = Fraction(8)
        omega2_frac = k_frac / m_frac
        q, v = Fraction(1, 4), Fraction(3, 10)
        h_frac = Fraction(1, 20)
        s2_frac = h_frac * h_frac * omega2_frac

        e_curr = _physical_energy(q, v, m_frac, k_frac)
        for _ in range(50):
            q_next = q + h_frac * v
            v_next = v - h_frac * omega2_frac * q
            e_next = _physical_energy(q_next, v_next, m_frac, k_frac)
            self.assertEqual(e_next, (1 + s2_frac) * e_curr)
            q, v, e_curr = q_next, v_next, e_next

        # Fixed T=1.0 s convergence: (T/h) * ln(1 + h^2 * omega^2) = O(h) -> 0
        t_horizon = 1.0
        omega = 2.0
        prev_log = None
        for n_steps in (20, 40, 80, 160):
            h = t_horizon / n_steps
            log_ratio = (t_horizon / h) * math.log1p((h * omega) ** 2)
            self.assertAlmostEqual(log_ratio, t_horizon * omega * omega * h, delta=0.05 * h)
            if prev_log is not None:
                self.assertAlmostEqual(prev_log / log_ratio, 2.0, delta=0.02)
            prev_log = log_ratio

    def test_verlet_closed_form_physical_energy_error(self) -> None:
        s = 0.2
        theta = math.asin(s / 2.0)
        e0_frac = Fraction(1, 2)
        q_frac, v_frac = Fraction(1), Fraction(0)
        h_frac = Fraction(1, 5)
        for n in range(1, 61):
            q_frac, v_frac = _stoermer_verlet_step(q_frac, v_frac, Fraction(1), h_frac)
            en_frac = _physical_energy(q_frac, v_frac, Fraction(1), Fraction(1))
            rel_num = float((en_frac - e0_frac) / e0_frac)
            rel_closed = -0.25 * s * s * math.sin(2 * n * theta) ** 2
            self.assertAlmostEqual(rel_num, rel_closed, places=14)

    def test_normalized_oscillator_500_steps_euler_and_verlet(self) -> None:
        h = 0.2
        s = 0.2
        theta = math.asin(s / 2.0)
        q, v = 1.0, 0.0
        e0 = 0.5
        rel_errors = [0.0]
        for step_idx in range(1, 501):
            q, v = _stoermer_verlet_step(q, v, 1.0, h)
            en = _physical_energy(q, v, 1.0, 1.0)
            if step_idx == 1:
                self.assertAlmostEqual(q, 0.98, places=15)
                self.assertAlmostEqual(v, -0.198, places=15)
                self.assertAlmostEqual(en, 0.499802, places=15)
            rel = (en - e0) / e0
            self.assertAlmostEqual(rel, -0.25 * s * s * math.sin(2 * step_idx * theta) ** 2, places=12)
            rel_errors.append(rel)

        theoretical_bound = 0.25 * s * s
        obs_max = max(abs(val) for val in rel_errors)
        signed_terminal = rel_errors[-1]
        self.assertAlmostEqual(theoretical_bound, 0.01, places=15)
        self.assertAlmostEqual(obs_max, 0.00999982, places=8)
        self.assertLessEqual(obs_max, theoretical_bound)
        self.assertAlmostEqual(signed_terminal, -0.00126443, places=8)

        euler_rel = (1.0 + s * s) ** 500 - 1.0
        self.assertAlmostEqual(euler_rel, 3.286016e8, delta=1e3)

    def test_verlet_critical_stability_boundary_s_equal_2(self) -> None:
        # At s = h*omega = 2, modified invariant denominator b = 1 - s^2/4 = 0 degenerates
        b_crit = 1.0 - (2.0**2) / 4.0
        self.assertEqual(b_crit, 0.0)
        with self.assertRaises(ZeroDivisionError):
            _modified_energy_verlet(Fraction(1), Fraction(0), Fraction(1), Fraction(1), Fraction(2))

        # At s = 2 with v0 != 0, q_n = (-1)^n (q0 - 2*n*v0) grows linearly (unbounded E_n)
        q_res, v_res = Fraction(1), Fraction(1, 2)
        e0_res = _physical_energy(q_res, v_res, Fraction(1), Fraction(1))
        for step_idx in range(1, 41):
            q_res, v_res = _stoermer_verlet_step(q_res, v_res, Fraction(1), Fraction(2))
            self.assertEqual(q_res, (-1) ** step_idx * (Fraction(1) - step_idx))
        self.assertGreater(_physical_energy(q_res, v_res, Fraction(1), Fraction(1)), 1000 * e0_res)

        # Outside stability window (s > 2): exponential divergence
        q, v = Fraction(1), Fraction(1, 2)
        e0 = _physical_energy(q, v, Fraction(1), Fraction(1))
        for _ in range(30):
            q, v = _stoermer_verlet_step(q, v, Fraction(1), Fraction(21, 10))
        self.assertGreater(_physical_energy(q, v, Fraction(1), Fraction(1)), 100 * e0)

    def test_explicit_euler_binary64_1001_steps_on_lb01(self) -> None:
        problem = InitialValueProblem(
            rhs=lambda _t, y: (y[1], -4.0 * y[0]),
            t0=0.0,
            y0=(0.25, 0.0),
            t_bound=10.0,
            autonomous=True,
        )
        res = euler(problem, step=0.01)
        self.assertEqual(res.stats.accepted_steps, 1001)
        self.assertEqual(res.times[-1], 10.0)
        microstep = res.times[-1] - res.times[-2]
        self.assertGreater(microstep, 0.0)
        self.assertLess(microstep, 1e-12)
        self.assertAlmostEqual(microstep, 1.6875e-13, delta=5e-14)

    def test_rk4_analytical_energy_factor_and_500_step_signed_error(self) -> None:
        # Exact rational/complex identity: |R_4(i*s)|^2 = 1 - s^6/72 + s^8/576
        for s_frac in (
            Fraction(1, 10),
            Fraction(1, 5),
            Fraction(1),
            Fraction(2),
            Fraction(14, 5),
            Fraction(29, 10),
        ):
            re_part = 1 - s_frac**2 / 2 + s_frac**4 / 24
            im_part = s_frac - s_frac**3 / 6
            mod2_frac = re_part**2 + im_part**2
            expected_frac = 1 - s_frac**6 / 72 + s_frac**8 / 576
            self.assertEqual(mod2_frac, expected_frac)

            z = 1j * float(s_frac)
            r_complex = 1.0 + z + z**2 / 2.0 + z**3 / 6.0 + z**4 / 24.0
            self.assertAlmostEqual(abs(r_complex) ** 2, float(expected_frac), places=14)

        # Strict artificial damping for 0 < s < 2*sqrt(2)
        for s_val in (0.1, 0.2, 1.0, 2.0, 2.8):
            factor = 1.0 - s_val**6 / 72.0 + s_val**8 / 576.0
            self.assertLess(factor, 1.0)

        # Exact unity at s = 2*sqrt(2) (s^2 = 8)
        s_crit = 2.0 * math.sqrt(2.0)
        z_crit = 1j * s_crit
        r_crit = 1.0 + z_crit + z_crit**2 / 2.0 + z_crit**3 / 6.0 + z_crit**4 / 24.0
        self.assertAlmostEqual(abs(r_crit) ** 2, 1.0, places=14)

        # Growth above 2*sqrt(2)
        s_above = 2.9
        factor_above = 1.0 - s_above**6 / 72.0 + s_above**8 / 576.0
        self.assertGreater(factor_above, 1.0)

        # 500-step signed terminal relative physical energy error at s = 0.2
        q_frac, v_frac = Fraction(1), Fraction(0)
        h_frac = Fraction(1, 5)
        e0_frac = _physical_energy(q_frac, v_frac, Fraction(1), Fraction(1))
        for _ in range(500):
            q_frac, v_frac = _rk4_step_linear_oscillator(q_frac, v_frac, Fraction(1), h_frac)
        e500_frac = _physical_energy(q_frac, v_frac, Fraction(1), Fraction(1))
        rel_500 = float((e500_frac - e0_frac) / e0_frac)
        self.assertLess(rel_500, 0.0)
        self.assertAlmostEqual(rel_500, -4.42124652e-4, delta=1e-9)
        self.assertAlmostEqual(rel_500, -4.42125e-4, delta=1e-9)

    def test_rk45_nonzero_secular_energy_drift(self) -> None:
        m = 2.0
        k = 8.0
        omega2 = k / m
        problem_10s = InitialValueProblem(
            rhs=lambda _t, y: (y[1], -omega2 * y[0]),
            t0=0.0,
            y0=(0.25, 0.0),
            t_bound=10.0,
            name="lb01-10s",
            autonomous=True,
        )
        rk45_10s = solve_ivp(
            problem_10s, method="rk45", options={"rtol": 1e-4, "atol": 1e-7}
        )
        q_end, v_end = rk45_10s.final_state
        e_rk45_10s = _physical_energy(q_end, v_end, m, k)
        self.assertLess(e_rk45_10s, 0.25)

    def test_ch05_and_ch08_distinguish_bounded_error_from_exact_conservation(
        self,
    ) -> None:
        for path in (CH05, CH08, Path(__file__)):
            raw = path.read_bytes()
            self.assertTrue(all(b <= 0x7F for b in raw), f"Non-ASCII byte in {path}")

        ch05_text = CH05.read_text(encoding="ascii")
        ch08_text = CH08.read_text(encoding="ascii")

        # Reject old false claims in both chapters
        for text in (ch05_text, ch08_text):
            self.assertNotIn("exakte Energieerhaltung braucht es dagegen", text)
            self.assertNotIn("Strukturelle Langzeit-Energieerhaltung verlangt", text)
            self.assertIsNone(
                re.search(
                    r'erh\\"alt\s+die\s+physikalische\s+Energie\s+(?:\$E\$|E)\s+exakt',
                    text,
                )
            )

        # Required distinctions in ch05
        for token in (
            "0{,}249993765625",
            r"\tilde{H}_{\hstep}",
            r"0 < \hstep\angfreq < 2",
            r"\bigO(\hstep^2)",
            "implizite Mittelpunktregel",
            "Average-Vector-Field",
            r"\texttt{rk4}",
        ):
            self.assertIn(token, ch05_text)

        # Required distinctions in ch08
        for token in (
            r"\tilde{H}_{\hstep}",
            r"0 < \hstep\angfreq < 2",
            r"\bigO(\hstep^2)",
            "implizite Mittelpunktregel",
            r"konserviert St\"ormer--Verlet die physikalische Energie $E$ zwar nicht exakt",
            "ohne exakte Konservierung von $E$",
        ):
            self.assertIn(token, ch08_text)


if __name__ == "__main__":
    unittest.main()
