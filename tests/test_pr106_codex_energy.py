"""Numerical regression tests for PR #106 Codex P2 oscillator energy claims."""

from __future__ import annotations

import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from argesim_benchmarks.ivp import InitialValueProblem  # noqa: E402
from argesim_benchmarks.solvers.explicit import rk4  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
