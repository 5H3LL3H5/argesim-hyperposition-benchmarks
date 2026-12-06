"""Mini-experiment me01: Explicit Euler artificial energy growth on LB-01."""

from __future__ import annotations

import argparse
import json
import math
import time
from fractions import Fraction
from typing import Any


def mechanical_energy(q: float, v: float, k: float, m: float) -> float:
    return 0.5 * k * q * q + 0.5 * m * v * v


def run_explicit_euler(
    q0: float, v0: float, k: float, m: float, h: float, steps: int
) -> list[tuple[float, float, float]]:
    omega2 = k / m
    q, v = q0, v0
    trace = [(q, v, mechanical_energy(q, v, k, m))]
    for _ in range(steps):
        q_next = q + h * v
        v_next = v - h * omega2 * q
        q, v = q_next, v_next
        trace.append((q, v, mechanical_energy(q, v, k, m)))
    return trace


def run_symplectic_euler(
    q0: float, v0: float, k: float, m: float, h: float, steps: int
) -> list[tuple[float, float, float]]:
    omega2 = k / m
    q, v = q0, v0
    trace = [(q, v, mechanical_energy(q, v, k, m))]
    for _ in range(steps):
        v = v - h * omega2 * q
        q = q + h * v
        trace.append((q, v, mechanical_energy(q, v, k, m)))
    return trace


def run_implicit_midpoint(
    q0: float, v0: float, k: float, m: float, h: float, steps: int
) -> list[tuple[float, float, float]]:
    omega2 = k / m
    alpha = 0.25 * omega2 * h * h
    denom = 1.0 + alpha
    q, v = q0, v0
    trace = [(q, v, mechanical_energy(q, v, k, m))]
    for _ in range(steps):
        q_next = ((1.0 - alpha) * q + h * v) / denom
        v_next = (-h * omega2 * q + (1.0 - alpha) * v) / denom
        q, v = q_next, v_next
        trace.append((q, v, mechanical_energy(q, v, k, m)))
    return trace


def run_exact_rational_verlet_check() -> dict[str, Any]:
    m = Fraction(2, 1)
    k = Fraction(8, 1)
    omega2 = k / m
    h = Fraction(1, 20)
    b = Fraction(1, 1) - (h * h * omega2) / Fraction(4, 1)

    q = Fraction(1, 4)
    v = Fraction(0, 1)

    def phys_e(qv: Fraction, vv: Fraction) -> Fraction:
        return (k * qv * qv + m * vv * vv) / 2

    def mod_e(qv: Fraction, vv: Fraction) -> Fraction:
        return (b * k * qv * qv + m * vv * vv) / 2

    e0_mod = mod_e(q, v)
    e1_phys: Fraction | None = None
    max_mod_drift = Fraction(0, 1)
    for step in range(1, 65):
        a = -omega2 * q
        v_half = v + (h / 2) * a
        q = q + h * v_half
        a_next = -omega2 * q
        v = v_half + (h / 2) * a_next
        if step == 1:
            e1_phys = phys_e(q, v)
        drift = abs(mod_e(q, v) - e0_mod)
        if drift > max_mod_drift:
            max_mod_drift = drift

    expected_e1 = Fraction(15999601, 64000000)
    return {
        "e1_phys_exact": str(e1_phys),
        "expected_e1_exact": str(expected_e1),
        "e1_matches_exact": e1_phys == expected_e1,
        "max_modified_energy_drift_exact": str(max_mod_drift),
        "modified_energy_exact": max_mod_drift == 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    m = 2.0
    k = 8.0
    q0 = 0.25
    v0 = 0.0
    h = 1.0 / 16.0
    steps = 16
    omega2 = k / m
    e0 = mechanical_energy(q0, v0, k, m)

    euler_trace = run_explicit_euler(q0, v0, k, m, h, steps)
    symp_trace = run_symplectic_euler(q0, v0, k, m, h, steps)
    mid_trace = run_implicit_midpoint(q0, v0, k, m, h, steps)

    amp = 1.0 + omega2 * h * h
    max_formula_err = max(
        abs(euler_trace[n][2] - e0 * (amp**n)) for n in range(steps + 1)
    )
    euler_monotone = all(
        euler_trace[n + 1][2] > euler_trace[n][2] for n in range(steps)
    )
    mid_max_err = max(abs(pt[2] - e0) for pt in mid_trace)
    symp_max_err = max(abs(pt[2] - e0) for pt in symp_trace)
    verlet_check = run_exact_rational_verlet_check()

    checks = {
        "euler_matches_closed_form": max_formula_err < 2e-12,
        "euler_strictly_grows": euler_monotone,
        "midpoint_conserves_energy": mid_max_err < 1e-14,
        "symplectic_bounded_energy": symp_max_err < 0.05,
        "verlet_rational_e1_exact": verlet_check["e1_matches_exact"],
        "verlet_modified_energy_exact": verlet_check["modified_energy_exact"],
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me01_euler_energy_growth",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "parameters": {"m": m, "k": k, "q0": q0, "v0": v0, "h": h, "steps": steps},
        "metrics": {
            "e0_joule": e0,
            "euler_e16_joule": euler_trace[-1][2],
            "euler_relative_energy_growth": (euler_trace[-1][2] - e0) / e0,
            "euler_max_formula_err_joule": max_formula_err,
            "midpoint_max_energy_err_joule": mid_max_err,
            "symplectic_max_energy_err_joule": symp_max_err,
            "analytical_e16_joule": e0 * (math.pow(amp, steps)),
        },
        "verlet_rational_check": verlet_check,
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
