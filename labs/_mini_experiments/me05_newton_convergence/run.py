"""Mini-experiment me05: Newton quadratic convergence, damping, and Brent."""

from __future__ import annotations

import argparse
import json
import math
import time
from collections.abc import Callable


def brent_bracketed(
    f: Callable[[float], float], a: float, b: float, tol: float = 1e-12, max_iter: int = 100
) -> float:
    fa = f(a)
    fb = f(b)
    if fa == 0.0:
        return a
    if fb == 0.0:
        return b
    if fa * fb > 0.0:
        raise ValueError("Bracket endpoints must have opposite signs")

    c, fc = a, fa
    d = b - a
    e = d
    for _ in range(max_iter):
        if fb * fc > 0.0:
            c, fc = a, fa
            d = b - a
            e = d
        if abs(fc) < abs(fb):
            a, b, c = b, c, b
            fa, fb, fc = fb, fc, fb
        tol1 = 2.0 * 2.220446049250313e-16 * abs(b) + 0.5 * tol
        xm = 0.5 * (c - b)
        if abs(xm) <= tol1 or fb == 0.0:
            return b
        if abs(e) >= tol1 and abs(fa) > abs(fb):
            s = fb / fa
            if a == c:
                p = 2.0 * xm * s
                q = 1.0 - s
            else:
                q_r = fa / fc
                r_r = fb / fc
                p = s * (2.0 * xm * q_r * (q_r - r_r) - (b - a) * (r_r - 1.0))
                q = (q_r - 1.0) * (r_r - 1.0) * (s - 1.0)
            if p > 0.0:
                q = -q
            p = abs(p)
            if 2.0 * p < min(3.0 * xm * q - abs(tol1 * q), abs(e * q)):
                e = d
                d = p / q
            else:
                d = xm
                e = d
        else:
            d = xm
            e = d
        a, fa = b, fb
        b += d if abs(d) > tol1 else math.copysign(tol1, xm)
        fb = f(b)
    raise RuntimeError("Brent did not converge")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    sqrt2 = math.sqrt(2.0)

    # 1. Quadratic convergence on f(x) = x^2 - 2
    x = 1.5
    errs: list[float] = [abs(x - sqrt2)]
    for _ in range(5):
        x = x - (x * x - 2.0) / (2.0 * x)
        errs.append(abs(x - sqrt2))
    quad_ratios = [
        errs[k] / (errs[k - 1] ** 2)
        for k in range(1, 4)
        if errs[k - 1] > 1e-12
    ]
    expected_c = 1.0 / (2.0 * sqrt2)

    # 2. Implicit Backward Euler step g(y) = y - 1 - 0.2*(-10*y^3 - y) = 0
    def g(y: float) -> float:
        return y - 1.0 + 0.2 * (10.0 * y**3 + y)

    def dg(y: float) -> float:
        return 1.2 + 6.0 * y**2

    y_full = 1.0
    iters_full = 0
    while abs(g(y_full)) > 1e-13 and iters_full < 50:
        y_full -= g(y_full) / dg(y_full)
        iters_full += 1

    y_mod = 1.0
    dg0 = dg(1.0)
    iters_mod = 0
    while abs(g(y_mod)) > 1e-13 and iters_mod < 200:
        y_mod -= g(y_mod) / dg0
        iters_mod += 1

    # 3. Undamped Newton divergence vs Armijo damped Newton on arctan(x)
    x_undamped = 2.0
    undamped_diverged = False
    for _ in range(10):
        step = -math.atan(x_undamped) * (1.0 + x_undamped * x_undamped)
        x_undamped += step
        if abs(x_undamped) > 1e8:
            undamped_diverged = True
            break

    x_damped = 2.0
    damped_iters = 0
    for _ in range(40):
        fx = math.atan(x_damped)
        if abs(fx) < 1e-13:
            break
        dx = -fx * (1.0 + x_damped * x_damped)
        alpha = 1.0
        while abs(math.atan(x_damped + alpha * dx)) > (1.0 - 1e-4 * alpha) * abs(fx):
            alpha *= 0.5
        x_damped += alpha * dx
        damped_iters += 1

    # 4. Brent bracketed + invalid bracket rejection
    x_brent = brent_bracketed(lambda v: v * v - 2.0, 1.0, 2.0, tol=1e-12)
    invalid_rejected = False
    try:
        brent_bracketed(lambda v: v * v - 2.0, 2.0, 3.0, tol=1e-12)
    except ValueError:
        invalid_rejected = True

    checks = {
        "newton_sqrt2_accurate": errs[-1] < 1e-14,
        "quadratic_constant_verified": (
            bool(quad_ratios) and abs(quad_ratios[-1] - expected_c) < 1e-2
        ),
        "implicit_step_residual_small": abs(g(y_full)) < 1e-13,
        "full_newton_faster_than_modified": iters_full < iters_mod,
        "undamped_arctan_diverges": undamped_diverged,
        "armijo_arctan_converges": abs(x_damped) < 1e-12,
        "brent_root_accurate": abs(x_brent - sqrt2) < 2e-12 and abs(x_brent**2 - 2.0) < 1e-11,
        "brent_rejects_same_sign_bracket": invalid_rejected,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me05_newton_convergence",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "metrics": {
            "sqrt2_errors": errs,
            "quadratic_ratios": quad_ratios,
            "theoretical_asymptotic_c": expected_c,
            "implicit_step_y": y_full,
            "full_newton_iters": iters_full,
            "modified_newton_iters": iters_mod,
            "armijo_arctan_iters": damped_iters,
            "armijo_arctan_final_x": x_damped,
            "brent_x": x_brent,
            "brent_err": abs(x_brent - sqrt2),
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
