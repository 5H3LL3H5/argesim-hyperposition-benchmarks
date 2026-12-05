"""Mini-experiment me12: PDE MOL grid convergence and TVD advection."""

from __future__ import annotations

import argparse
import json
import math
import time


def heat_rhs_error(n_int: int) -> float:
    dx = 1.0 / (n_int + 1)
    xs = [(i + 1) * dx for i in range(n_int)]
    u = [math.sin(math.pi * x) for x in xs]
    max_err = 0.0
    for i in range(n_int):
        u_left = u[i - 1] if i > 0 else 0.0
        u_right = u[i + 1] if i + 1 < n_int else 0.0
        lap = (u_left - 2.0 * u[i] + u_right) / (dx * dx)
        exact = -(math.pi**2) * u[i]
        max_err = max(max_err, abs(lap - exact))
    return max_err


def integrate_heat_mol(n_int: int, t_end: float, dt: float) -> float:
    dx = 1.0 / (n_int + 1)
    xs = [(i + 1) * dx for i in range(n_int)]
    u = [math.sin(math.pi * x) for x in xs]
    steps = round(t_end / dt)

    def rhs(state: list[float]) -> list[float]:
        out = [0.0] * n_int
        inv_dx2 = 1.0 / (dx * dx)
        for i in range(n_int):
            left = state[i - 1] if i > 0 else 0.0
            right = state[i + 1] if i + 1 < n_int else 0.0
            out[i] = (left - 2.0 * state[i] + right) * inv_dx2
        return out

    for _ in range(steps):
        k1 = rhs(u)
        k2 = rhs([u[i] + 0.5 * dt * k1[i] for i in range(n_int)])
        k3 = rhs([u[i] + 0.5 * dt * k2[i] for i in range(n_int)])
        k4 = rhs([u[i] + dt * k3[i] for i in range(n_int)])
        u = [
            u[i] + (dt / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
            for i in range(n_int)
        ]

    decay = math.exp(-(math.pi**2) * t_end)
    return max(abs(u[i] - decay * math.sin(math.pi * xs[i])) for i in range(n_int))


def total_variation(u: list[float]) -> float:
    n = len(u)
    return sum(abs(u[(i + 1) % n] - u[i]) for i in range(n))


def minmod(a: float, b: float) -> float:
    if a * b <= 0.0:
        return 0.0
    return a if abs(a) < abs(b) else b


def run_advection(scheme: str, n_cells: int = 80, cfl: float = 0.5, steps: int = 40) -> dict[str, float]:
    dx = 1.0 / n_cells
    u = [1.0 if 0.2 <= (i + 0.5) * dx <= 0.4 else 0.0 for i in range(n_cells)]
    tv0 = total_variation(u)
    shift = (steps * cfl) * dx
    exact = [1.0 if 0.2 <= (((i + 0.5) * dx - shift) % 1.0) <= 0.4 else 0.0 for i in range(n_cells)]

    for _ in range(steps):
        if scheme == "central_rk4":
            def rhs_c(st: list[float]) -> list[float]:
                return [
                    -0.5 * (st[(i + 1) % n_cells] - st[(i - 1) % n_cells]) / dx
                    for i in range(n_cells)
                ]
            dt = cfl * dx
            k1 = rhs_c(u)
            k2 = rhs_c([u[i] + 0.5 * dt * k1[i] for i in range(n_cells)])
            k3 = rhs_c([u[i] + 0.5 * dt * k2[i] for i in range(n_cells)])
            k4 = rhs_c([u[i] + dt * k3[i] for i in range(n_cells)])
            u = [
                u[i] + (dt / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
                for i in range(n_cells)
            ]
        elif scheme == "upwind":
            u = [u[i] - cfl * (u[i] - u[(i - 1) % n_cells]) for i in range(n_cells)]
        elif scheme == "tvd_minmod":
            # Lax-Wendroff + Minmod limiter flux: F_{i+1/2} = u_i + 0.5*(1-cfl)*phi(r_i)*(u_{i+1}-u_i)
            flux = [0.0] * n_cells
            for i in range(n_cells):
                du_f = u[(i + 1) % n_cells] - u[i]
                du_b = u[i] - u[(i - 1) % n_cells]
                phi = 0.0 if abs(du_f) < 1e-15 else max(0.0, min(1.0, du_b / du_f))
                flux[i] = u[i] + 0.5 * (1.0 - cfl) * phi * du_f
            u = [u[i] - cfl * (flux[i] - flux[(i - 1) % n_cells]) for i in range(n_cells)]

    l1_err = sum(abs(u[i] - exact[i]) for i in range(n_cells)) * dx
    return {
        "min_u": min(u),
        "max_u": max(u),
        "tv_initial": tv0,
        "tv_final": total_variation(u),
        "l1_err": l1_err,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    res15 = heat_rhs_error(15)
    res31 = heat_rhs_error(31)
    res63 = heat_rhs_error(63)
    ratio_15_31 = res15 / res31
    ratio_31_63 = res31 / res63

    # Time integration convergence (dt = 1e-4 is stable for n=15, 31; 5e-5 for all)
    t_err15 = integrate_heat_mol(15, t_end=0.05, dt=5e-5)
    t_err31 = integrate_heat_mol(31, t_end=0.05, dt=5e-5)
    mol_time_ratio = t_err15 / t_err31

    adv_central = run_advection("central_rk4")
    adv_upwind = run_advection("upwind")
    adv_tvd = run_advection("tvd_minmod")

    checks = {
        "rhs_ratio_15_to_31_in_band": 3.9 <= ratio_15_31 <= 4.1,
        "rhs_ratio_31_to_63_in_band": 3.9 <= ratio_31_63 <= 4.1,
        "rhs_fine_n31_under_0081": res31 < 0.0081,
        "mol_time_order_near_2": 3.9 <= mol_time_ratio <= 4.1,
        "central_advection_undershoots": adv_central["min_u"] < -0.05,
        "central_advection_violates_tvd": adv_central["tv_final"] > adv_central["tv_initial"] + 0.1,
        "upwind_preserves_positivity_and_tvd": (
            adv_upwind["min_u"] >= -1e-12
            and adv_upwind["max_u"] <= 1.0 + 1e-12
            and adv_upwind["tv_final"] <= adv_upwind["tv_initial"] + 1e-12
        ),
        "tvd_preserves_positivity_and_tvd": (
            adv_tvd["min_u"] >= -1e-12
            and adv_tvd["max_u"] <= 1.0 + 1e-12
            and adv_tvd["tv_final"] <= adv_tvd["tv_initial"] + 1e-12
        ),
        "tvd_sharper_than_upwind": adv_tvd["l1_err"] < adv_upwind["l1_err"],
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me12_pde_grid_convergence_mol",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "heat_mol": {
            "rhs_err_15": res15,
            "rhs_err_31": res31,
            "rhs_err_63": res63,
            "rhs_ratio_15_31": ratio_15_31,
            "rhs_ratio_31_63": ratio_31_63,
            "time_err_15": t_err15,
            "time_err_31": t_err31,
            "time_ratio_15_31": mol_time_ratio,
        },
        "advection": {
            "central_rk4": adv_central,
            "upwind": adv_upwind,
            "tvd_minmod": adv_tvd,
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
