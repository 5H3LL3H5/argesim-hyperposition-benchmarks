"""Mini-experiment me03: Stability limits on the Dahlquist test equation."""

from __future__ import annotations

import argparse
import cmath
import json
import time


def r_euler(z: complex) -> complex:
    return 1.0 + z


def r_rk4(z: complex) -> complex:
    return 1.0 + z + 0.5 * z**2 + (z**3) / 6.0 + (z**4) / 24.0


def r_implicit_euler(z: complex) -> complex:
    return 1.0 / (1.0 - z)


def simulate_euler(lam: complex, h: float, steps: int) -> complex:
    y = 1.0 + 0j
    for _ in range(steps):
        y = y + h * lam * y
    return y


def simulate_rk4(lam: complex, h: float, steps: int) -> complex:
    y = 1.0 + 0j
    for _ in range(steps):
        k1 = lam * y
        k2 = lam * (y + 0.5 * h * k1)
        k3 = lam * (y + 0.5 * h * k2)
        k4 = lam * (y + h * k3)
        y = y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
    return y


def simulate_implicit_euler(lam: complex, h: float, steps: int) -> complex:
    y = 1.0 + 0j
    denom = 1.0 - h * lam
    for _ in range(steps):
        y = y / denom
    return y


def find_rk4_real_stability_limit() -> float:
    lo, hi = -3.0, -2.5
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if abs(r_rk4(mid)) > 1.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    lam = -10.0 + 0j
    steps = 40
    h_values = [0.08, 0.15, 0.20, 0.21, 0.25, 0.30]

    sweep = {}
    max_rel_oracle_err = 0.0
    for h in h_values:
        z = h * lam
        ye = simulate_euler(lam, h, steps)
        yr = simulate_rk4(lam, h, steps)
        yi = simulate_implicit_euler(lam, h, steps)
        re = r_euler(z) ** steps
        rr = r_rk4(z) ** steps
        ri = r_implicit_euler(z) ** steps
        max_rel_oracle_err = max(
            max_rel_oracle_err,
            abs(ye - re) / max(1.0, abs(re)),
            abs(yr - rr) / max(1.0, abs(rr)),
            abs(yi - ri) / max(1.0, abs(ri)),
        )
        sweep[f"h={h:.2f}"] = {
            "z": z.real,
            "euler_abs_y40": abs(ye),
            "euler_y1_real": simulate_euler(lam, h, 1).real,
            "rk4_abs_y40": abs(yr),
            "implicit_euler_abs_y40": abs(yi),
        }

    rk4_z_limit = find_rk4_real_stability_limit()
    z_imag = 0.5j
    imag_check = {
        "euler_amp_imag": abs(r_euler(z_imag)),
        "rk4_amp_imag": abs(r_rk4(z_imag)),
        "implicit_amp_imag": abs(r_implicit_euler(z_imag)),
    }

    checks = {
        "oracle_polynomial_match": max_rel_oracle_err < 1e-12,
        "euler_monotone_for_h_008": sweep["h=0.08"]["euler_y1_real"] > 0.0,
        "euler_alternates_for_h_015": sweep["h=0.15"]["euler_y1_real"] < 0.0,
        "euler_neutral_at_h_020": abs(sweep["h=0.20"]["euler_abs_y40"] - 1.0) < 1e-12,
        "euler_blows_up_at_h_021": sweep["h=0.21"]["euler_abs_y40"] > 40.0,
        "rk4_stable_at_h_025": sweep["h=0.25"]["rk4_abs_y40"] < 1e-4,
        "rk4_blows_up_at_h_030": sweep["h=0.30"]["rk4_abs_y40"] > 1e5,
        "implicit_euler_a_stable_at_h_030": (
            sweep["h=0.30"]["implicit_euler_abs_y40"] < 1e-12
        ),
        "rk4_limit_matches_2_7853": abs(rk4_z_limit - (-2.7852935634)) < 1e-7,
        "imag_euler_amplifies_implicit_damps": (
            imag_check["euler_amp_imag"] > 1.0
            and imag_check["implicit_amp_imag"] < 1.0
            and cmath.isfinite(imag_check["rk4_amp_imag"])
        ),
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me03_stability_limits",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "rk4_real_stability_limit_z": rk4_z_limit,
        "max_rel_oracle_err": max_rel_oracle_err,
        "imag_axis_z_05i": imag_check,
        "sweep": sweep,
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
