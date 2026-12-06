"""Mini-experiment me02: Runge-Kutta convergence order verification."""

from __future__ import annotations

import argparse
import json
import math
import time
from collections.abc import Callable


def euler_step(f: Callable[[float, float], float], t: float, y: float, h: float) -> float:
    return y + h * f(t, y)


def heun_step(f: Callable[[float, float], float], t: float, y: float, h: float) -> float:
    k1 = f(t, y)
    k2 = f(t + h, y + h * k1)
    return y + 0.5 * h * (k1 + k2)


def rk4_step(f: Callable[[float, float], float], t: float, y: float, h: float) -> float:
    k1 = f(t, y)
    k2 = f(t + 0.5 * h, y + 0.5 * h * k1)
    k3 = f(t + 0.5 * h, y + 0.5 * h * k2)
    k4 = f(t + h, y + h * k3)
    return y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


def broken_rk4_step(
    f: Callable[[float, float], float], t: float, y: float, h: float
) -> float:
    """Deliberately misweighted weights (sum=1, violates sum(b_i*c_i)=1/2)."""
    k1 = f(t, y)
    k2 = f(t + 0.5 * h, y + 0.5 * h * k1)
    k3 = f(t + 0.5 * h, y + 0.5 * h * k2)
    k4 = f(t + h, y + h * k3)
    return y + h * (0.4 * k1 + 0.2 * k2 + 0.2 * k3 + 0.2 * k4)


def integrate(
    step_fn: Callable[[Callable[[float, float], float], float, float, float], float],
    f: Callable[[float, float], float],
    y0: float,
    t_end: float,
    steps: int,
) -> float:
    h = t_end / steps
    t = 0.0
    y = y0
    for idx in range(steps):
        t = idx * h
        y = step_fn(f, t, y, h)
    return y


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    t_end = 1.0
    y_exact_lin = math.exp(-1.0)
    y_exact_riccati = 0.5

    def rhs_lin(_t: float, y: float) -> float:
        return -y

    def rhs_riccati(_t: float, y: float) -> float:
        return -y * y

    e_euler_010 = abs(integrate(euler_step, rhs_lin, 1.0, t_end, 10) - y_exact_lin)
    e_euler_005 = abs(integrate(euler_step, rhs_lin, 1.0, t_end, 20) - y_exact_lin)
    ratio_euler = e_euler_010 / e_euler_005
    order_euler = math.log2(ratio_euler)

    e_heun_010 = abs(integrate(heun_step, rhs_lin, 1.0, t_end, 10) - y_exact_lin)
    e_heun_005 = abs(integrate(heun_step, rhs_lin, 1.0, t_end, 20) - y_exact_lin)
    ratio_heun = e_heun_010 / e_heun_005
    order_heun = math.log2(ratio_heun)

    e_rk4_020 = abs(integrate(rk4_step, rhs_lin, 1.0, t_end, 5) - y_exact_lin)
    e_rk4_010 = abs(integrate(rk4_step, rhs_lin, 1.0, t_end, 10) - y_exact_lin)
    ratio_rk4 = e_rk4_020 / e_rk4_010
    order_rk4 = math.log2(ratio_rk4)

    e_ric_020 = abs(integrate(rk4_step, rhs_riccati, 1.0, t_end, 5) - y_exact_riccati)
    e_ric_010 = abs(integrate(rk4_step, rhs_riccati, 1.0, t_end, 10) - y_exact_riccati)
    order_rk4_riccati = math.log2(e_ric_020 / e_ric_010)

    e_brk_010 = abs(integrate(broken_rk4_step, rhs_lin, 1.0, t_end, 10) - y_exact_lin)
    e_brk_005 = abs(integrate(broken_rk4_step, rhs_lin, 1.0, t_end, 20) - y_exact_lin)
    order_broken = math.log2(e_brk_010 / e_brk_005)

    checks = {
        "euler_ratio_in_band": 1.9 <= ratio_euler <= 2.2,
        "heun_ratio_in_band": 3.8 <= ratio_heun <= 4.3,
        "rk4_ratio_in_band": 14.0 <= ratio_rk4 <= 19.0,
        "rk4_fine_error_under_4e_7": e_rk4_010 < 4e-7,
        "rk4_nonlinear_order_near_4": 3.85 <= order_rk4_riccati <= 4.3,
        "broken_weights_drop_to_order_1": 0.9 <= order_broken <= 1.2,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me02_rk_convergence_order",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "metrics": {
            "euler_error_010": e_euler_010,
            "euler_error_005": e_euler_005,
            "euler_ratio": ratio_euler,
            "euler_order": order_euler,
            "heun_error_010": e_heun_010,
            "heun_error_005": e_heun_005,
            "heun_ratio": ratio_heun,
            "heun_order": order_heun,
            "rk4_error_020": e_rk4_020,
            "rk4_error_010": e_rk4_010,
            "rk4_ratio": ratio_rk4,
            "rk4_order": order_rk4,
            "rk4_nonlinear_order": order_rk4_riccati,
            "broken_rk4_order": order_broken,
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
