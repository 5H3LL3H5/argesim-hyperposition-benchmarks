"""Regression tests for Codex P2 (PR #106): energy behavior of Verlet vs RK4."""

from __future__ import annotations

from fractions import Fraction
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CH05 = ROOT / "book" / "canonical" / "band1" / "ch05_ode_explizit.tex"
CH08 = ROOT / "book" / "canonical" / "band1" / "ch08_dae_zwangsbedingungen.tex"


def _verlet_step(q: float, v: float, omega2: float, h: float) -> tuple[float, float]:
    v_half = v + 0.5 * h * (-omega2 * q)
    q_next = q + h * v_half
    v_next = v_half + 0.5 * h * (-omega2 * q_next)
    return q_next, v_next


def _energy(q: float, v: float, m: float, k: float) -> float:
    return 0.5 * m * v * v + 0.5 * k * q * q


def _modified_energy(q: float, v: float, m: float, k: float, h: float) -> float:
    omega2 = k / m
    return 0.5 * k * q * q + 0.5 * m * v * v / (1.0 - 0.25 * h * h * omega2)


def test_verlet_oscillator_bounded_error_not_exact_conservation() -> None:
    m = 2.0
    k = 8.0
    omega2 = k / m
    q0 = 0.25
    v0 = 0.0
    h = 0.05

    e0 = _energy(q0, v0, m, k)
    assert e0 == 0.25

    # Exact rational verification of the first step
    m_f = Fraction(2)
    k_f = Fraction(8)
    w2_f = k_f / m_f
    q_f = Fraction(1, 4)
    v_f = Fraction(0)
    h_f = Fraction(1, 20)
    v_half_f = v_f + Fraction(1, 2) * h_f * (-w2_f * q_f)
    q1_f = q_f + h_f * v_half_f
    v1_f = v_half_f + Fraction(1, 2) * h_f * (-w2_f * q1_f)
    e1_f = Fraction(1, 2) * m_f * v1_f * v1_f + Fraction(1, 2) * k_f * q1_f * q1_f
    assert e1_f == Fraction.from_decimal(
        __import__("decimal").Decimal("0.249993765625")
    )
    assert e1_f != Fraction(1, 4)

    q1, v1 = _verlet_step(q0, v0, omega2, h)
    e1 = _energy(q1, v1, m, k)
    assert math.isclose(e1, 0.249993765625, rel_tol=0.0, abs_tol=1e-15)
    assert e1 < e0

    # Long-time run: O(h^2) oscillation without secular drift, exact modified Hamiltonian
    q, v = q0, v0
    h_mod0 = _modified_energy(q, v, m, k, h)
    energies = [e0]
    for _ in range(2000):
        q, v = _verlet_step(q, v, omega2, h)
        energies.append(_energy(q, v, m, k))
        assert math.isclose(
            _modified_energy(q, v, m, k, h), h_mod0, rel_tol=1e-13, abs_tol=1e-14
        )

    s = h * math.sqrt(omega2)
    lower_bound = e0 * (1.0 - 0.25 * s * s)
    assert min(energies) >= lower_bound - 1e-15
    assert max(energies) <= e0 + 1e-15
    assert min(energies) < e0 - 5e-4


def test_rk4_and_rk45_retain_nonzero_secular_energy_drift() -> None:
    from argesim_benchmarks.ivp import InitialValueProblem
    from argesim_benchmarks.runtime import solve_ivp

    m = 2.0
    k = 8.0
    omega2 = k / m
    problem_1s = InitialValueProblem(
        rhs=lambda t, y: (y[1], -omega2 * y[0]),
        t0=0.0,
        y0=(0.25, 0.0),
        t_bound=1.0,
        name="lb01-1s",
        autonomous=True,
    )
    problem_10s = InitialValueProblem(
        rhs=lambda t, y: (y[1], -omega2 * y[0]),
        t0=0.0,
        y0=(0.25, 0.0),
        t_bound=10.0,
        name="lb01-10s",
        autonomous=True,
    )

    res_1s = solve_ivp(problem_1s, method="rk4", options={"step": 0.05})
    res_10s = solve_ivp(problem_10s, method="rk4", options={"step": 0.05})
    e_1s = _energy(res_1s.final_state[0], res_1s.final_state[1], m, k)
    e_10s = _energy(res_10s.final_state[0], res_10s.final_state[1], m, k)

    assert math.isclose(e_1s, 0.2499999306, rel_tol=0.0, abs_tol=1e-10)
    assert math.isclose(e_10s, 0.2499993064, rel_tol=0.0, abs_tol=1e-10)
    assert e_10s < e_1s < 0.25

    rk45_10s = solve_ivp(
        problem_10s, method="rk45", options={"rtol": 1e-4, "atol": 1e-7}
    )
    e_rk45_10s = _energy(rk45_10s.final_state[0], rk45_10s.final_state[1], m, k)
    assert e_rk45_10s < 0.25


def test_ch05_and_ch08_distinguish_bounded_error_from_exact_conservation() -> None:
    for path in (CH05, CH08, Path(__file__)):
        raw = path.read_bytes()
        assert all(b <= 0x7F for b in raw), f"Non-ASCII byte in {path}"

    ch05_text = CH05.read_text(encoding="ascii")
    ch08_text = CH08.read_text(encoding="ascii")

    # Forbidden false claims from prior revision
    assert "exakte Energieerhaltung braucht es dagegen" not in ch05_text
    assert "Strukturelle Langzeit-Energieerhaltung verlangt" not in ch05_text
    assert not re.search(
        r"erh\\\"alt\s+die\s+physikalische\s+Energie\s+E\s+exakt", ch05_text
    )
    assert not re.search(
        r"erh\\\"alt\s+die\s+physikalische\s+Energie\s+E\s+exakt", ch08_text
    )

    # Required distinctions in ch05
    assert "0{,}249993765625" in ch05_text
    assert r"\tilde{H}_{\hstep}" in ch05_text
    assert r"0 < \hstep\angfreq < 2" in ch05_text
    assert r"\bigO(\hstep^2)" in ch05_text
    assert "implizite Mittelpunktregel" in ch05_text
    assert "Average-Vector-Field" in ch05_text
    assert r"\texttt{rk4}" in ch05_text

    # Required distinctions in ch08
    assert r"\tilde{H}_{\hstep}" in ch08_text
    assert r"0 < \hstep\angfreq < 2" in ch08_text
    assert r"\bigO(\hstep^2)" in ch08_text
    assert "implizite Mittelpunktregel" in ch08_text
    assert "Average-Vector-Field" in ch08_text
