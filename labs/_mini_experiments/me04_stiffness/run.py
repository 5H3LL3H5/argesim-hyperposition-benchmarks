"""Mini-experiment me04: Stiffness, timescale separation, and L-stability."""

from __future__ import annotations

import argparse
import json
import math
import time


def exact_solution(t: float) -> tuple[float, float]:
    e_slow = math.exp(-t)
    e_fast = math.exp(-1001.0 * t)
    y1 = 0.001 * e_slow + 0.999 * e_fast
    y2 = 0.001 * e_slow - 0.001 * e_fast
    return y1, y2


def mat_vec(y: tuple[float, float]) -> tuple[float, float]:
    return (-1000.0 * y[0] + 999.0 * y[1], y[0] - 2.0 * y[1])


def solve_2x2(
    a00: float, a01: float, a10: float, a11: float, b0: float, b1: float
) -> tuple[float, float]:
    det = a00 * a11 - a01 * a10
    return (b0 * a11 - a01 * b1) / det, (a00 * b1 - b0 * a10) / det


def solve_4x4(mat: list[list[float]], rhs: list[float]) -> list[float]:
    n = 4
    aug = [row[:] + [rhs[i]] for i, row in enumerate(mat)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[piv] = aug[piv], aug[col]
        div = aug[col][col]
        for j in range(col, n + 1):
            aug[col][j] /= div
        for r in range(n):
            if r != col and aug[r][col] != 0.0:
                factor = aug[r][col]
                for j in range(col, n + 1):
                    aug[r][j] -= factor * aug[col][j]
    return [aug[i][n] for i in range(n)]


def explicit_euler(t_end: float, h: float) -> tuple[float, float]:
    steps = round(t_end / h)
    y = (1.0, 0.0)
    for _ in range(steps):
        f0, f1 = mat_vec(y)
        y = (y[0] + h * f0, y[1] + h * f1)
    return y


def implicit_euler(t_end: float, h: float) -> tuple[float, float]:
    steps = round(t_end / h)
    y = (1.0, 0.0)
    a00, a01 = 1.0 + 1000.0 * h, -999.0 * h
    a10, a11 = -h, 1.0 + 2.0 * h
    for _ in range(steps):
        y = solve_2x2(a00, a01, a10, a11, y[0], y[1])
    return y


def trapezoidal_rule(t_end: float, h: float) -> tuple[float, float]:
    steps = round(t_end / h)
    y = (1.0, 0.0)
    hh = 0.5 * h
    a00, a01 = 1.0 + 1000.0 * hh, -999.0 * hh
    a10, a11 = -hh, 1.0 + 2.0 * hh
    for _ in range(steps):
        f0, f1 = mat_vec(y)
        y = solve_2x2(a00, a01, a10, a11, y[0] + hh * f0, y[1] + hh * f1)
    return y


def radau_iia_2stage(t_end: float, h: float) -> tuple[float, float]:
    """2-stage Radau IIA (order 3, L-stable): a = [[5/12, -1/12], [3/4, 1/4]]."""
    steps = round(t_end / h)
    y = (1.0, 0.0)
    a_rk = ((5.0 / 12.0, -1.0 / 12.0), (0.75, 0.25))
    a_sys = ((-1000.0, 999.0), (1.0, -2.0))
    # Solve (I - h * (A_rk kron A_sys)) * [k1, k2] = [A_sys * y, A_sys * y]
    mat = [[0.0] * 4 for _ in range(4)]
    for i in range(4):
        mat[i][i] = 1.0
    for si in range(2):
        for sj in range(2):
            coef = -h * a_rk[si][sj]
            for r in range(2):
                for c in range(2):
                    mat[2 * si + r][2 * sj + c] += coef * a_sys[r][c]
    for _ in range(steps):
        f0, f1 = mat_vec(y)
        k = solve_4x4(mat, [f0, f1, f0, f1])
        y = (y[0] + h * (0.75 * k[0] + 0.25 * k[2]), y[1] + h * (0.75 * k[1] + 0.25 * k[3]))
    return y


def norm_err(y: tuple[float, float], ref: tuple[float, float]) -> float:
    return math.hypot(y[0] - ref[0], y[1] - ref[1])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    t_end = 1.0
    y_ref = exact_solution(t_end)
    y_ref_1step = exact_solution(0.05)

    y_exp_unstable = explicit_euler(t_end, 0.0025)
    y_exp_stable = explicit_euler(t_end, 0.001)
    y_imp = implicit_euler(t_end, 0.05)
    y_trap_1step = trapezoidal_rule(0.05, 0.05)
    y_radau_1step = radau_iia_2stage(0.05, 0.05)
    y_radau = radau_iia_2stage(t_end, 0.05)

    err_exp_stable = norm_err(y_exp_stable, y_ref)
    err_imp = norm_err(y_imp, y_ref)
    err_radau = norm_err(y_radau, y_ref)
    trap_fast_overshoot = abs(y_trap_1step[0] - y_ref_1step[0])
    radau_fast_err = abs(y_radau_1step[0] - y_ref_1step[0])

    checks = {
        "explicit_euler_h0025_blows_up": math.hypot(*y_exp_unstable) > 1e10,
        "explicit_euler_h0010_accurate": err_exp_stable < 1e-4,
        "implicit_euler_h05_stable": err_imp < 2e-3,
        "radau_iia_h05_high_accuracy": err_radau < 1e-6,
        "trapezoidal_exhibits_fast_ringing": trap_fast_overshoot > 0.5,
        "radau_l_stable_damps_fast_mode": radau_fast_err < 0.1,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me04_stiffness",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "eigenvalues": {"lambda_fast": -1001.0, "lambda_slow": -1.0, "ratio": 1001.0},
        "metrics": {
            "exact_y_at_1": list(y_ref),
            "explicit_h0025_norm": math.hypot(*y_exp_unstable),
            "explicit_h0010_err": err_exp_stable,
            "implicit_euler_h05_err": err_imp,
            "radau_iia_h05_err": err_radau,
            "trapezoidal_1step_fast_ringing": trap_fast_overshoot,
            "radau_1step_fast_err": radau_fast_err,
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
