"""Mini-experiment me18: ZOH discretization, constrained MPC KKT, & receding horizon."""

from __future__ import annotations

import argparse
import json
import math
import time
from fractions import Fraction
from typing import Any


def discretize_zoh_double_integrator(h: float) -> tuple[list[list[float]], list[float]]:
    """Exact matrix exponential of [[0, 1, 0], [0, 0, 1], [0, 0, 0]] * h via Taylor."""
    # Since A_aug^3 = 0, exp(A_aug * h) = I + h*A_aug + 0.5*h^2*A_aug^2 is exact!
    a_d = [[1.0, h], [0.0, 1.0]]
    b_d = [0.5 * h * h, h]
    return a_d, b_d


def build_qp_horizon2(
    x0: list[float], a_d: list[list[float]], b_d: list[float]
) -> tuple[list[list[float]], list[float], float]:
    """Build exact 0.5 * u^T H u + g^T u + c0 for N_p=2, Q=P=diag(10,1), R=0.1."""
    q_diag = (10.0, 1.0)
    r_val = 0.1
    # x1 = A_d x0 + B_d u0 = f1 + B_d u0
    # x2 = A_d^2 x0 + A_d B_d u0 + B_d u1 = f2 + s0*u0 + s1*u1
    f1 = [a_d[0][0] * x0[0] + a_d[0][1] * x0[1], a_d[1][0] * x0[0] + a_d[1][1] * x0[1]]
    f2 = [a_d[0][0] * f1[0] + a_d[0][1] * f1[1], a_d[1][0] * f1[0] + a_d[1][1] * f1[1]]
    s0 = [a_d[0][0] * b_d[0] + a_d[0][1] * b_d[1], a_d[1][0] * b_d[0] + a_d[1][1] * b_d[1]]
    s1 = b_d[:]

    h_mat = [[r_val, 0.0], [0.0, r_val]]
    g_vec = [0.0, 0.0]
    c0 = 0.0
    for i in range(2):
        qi = q_diag[i]
        # Contribution from x1
        h_mat[0][0] += qi * b_d[i] * b_d[i]
        g_vec[0] += qi * f1[i] * b_d[i]
        c0 += 0.5 * qi * f1[i] * f1[i]
        # Contribution from x2
        h_mat[0][0] += qi * s0[i] * s0[i]
        h_mat[0][1] += qi * s0[i] * s1[i]
        h_mat[1][0] += qi * s1[i] * s0[i]
        h_mat[1][1] += qi * s1[i] * s1[i]
        g_vec[0] += qi * f2[i] * s0[i]
        g_vec[1] += qi * f2[i] * s1[i]
        c0 += 0.5 * qi * f2[i] * f2[i]
    return h_mat, g_vec, c0


def qp_cost(u: list[float], h_mat: list[list[float]], g_vec: list[float], c0: float) -> float:
    return (
        0.5 * (u[0] * (h_mat[0][0] * u[0] + h_mat[0][1] * u[1]) + u[1] * (h_mat[1][0] * u[0] + h_mat[1][1] * u[1]))
        + g_vec[0] * u[0]
        + g_vec[1] * u[1]
        + c0
    )


def qp_grad(u: list[float], h_mat: list[list[float]], g_vec: list[float]) -> list[float]:
    return [
        h_mat[0][0] * u[0] + h_mat[0][1] * u[1] + g_vec[0],
        h_mat[1][0] * u[0] + h_mat[1][1] * u[1] + g_vec[1],
    ]


def solve_unconstrained_2x2(h_mat: list[list[float]], g_vec: list[float]) -> list[float]:
    det = h_mat[0][0] * h_mat[1][1] - h_mat[0][1] * h_mat[1][0]
    return [
        -(h_mat[1][1] * g_vec[0] - h_mat[0][1] * g_vec[1]) / det,
        -(h_mat[0][0] * g_vec[1] - h_mat[1][0] * g_vec[0]) / det,
    ]


def solve_constrained_qp_2var(
    h_mat: list[list[float]],
    g_vec: list[float],
    c0: float,
    u_prev: float,
    u_max: float = 1.5,
    du_max: float = 1.0,
) -> list[float]:
    """Exact global solver for 2-var strictly convex QP with box & rate constraints."""
    lo0 = max(-u_max, u_prev - du_max)
    hi0 = min(u_max, u_prev + du_max)

    def feasible(u0: float, u1: float) -> bool:
        return (
            lo0 - 1e-12 <= u0 <= hi0 + 1e-12
            and -u_max - 1e-12 <= u1 <= u_max + 1e-12
            and abs(u1 - u0) <= du_max + 1e-12
        )

    candidates: list[list[float]] = []

    # 1. Unconstrained optimum
    u_unc = solve_unconstrained_2x2(h_mat, g_vec)
    if feasible(u_unc[0], u_unc[1]):
        candidates.append(u_unc)

    # 2. Boundary u0 = const (lo0 or hi0), minimize quadratic in u1 on feasible interval
    for u0 in (lo0, hi0):
        u1_lo = max(-u_max, u0 - du_max)
        u1_hi = min(u_max, u0 + du_max)
        u1_opt = -(h_mat[1][0] * u0 + g_vec[1]) / h_mat[1][1]
        u1 = max(u1_lo, min(u1_hi, u1_opt))
        candidates.append([u0, u1])

    # 3. Boundary u1 = const (-u_max or +u_max), minimize in u0
    for u1 in (-u_max, u_max):
        u0_lo = max(lo0, u1 - du_max)
        u0_hi = min(hi0, u1 + du_max)
        if u0_lo <= u0_hi + 1e-12:
            u0_opt = -(h_mat[0][1] * u1 + g_vec[0]) / h_mat[0][0]
            u0 = max(u0_lo, min(u0_hi, u0_opt))
            candidates.append([u0, u1])

    # 4. Boundary u1 = u0 + delta (delta in {-du_max, +du_max})
    for delta in (-du_max, du_max):
        u0_lo = max(lo0, -u_max - delta)
        u0_hi = min(hi0, u_max - delta)
        if u0_lo <= u0_hi + 1e-12:
            # Minimize 0.5*[1,1] H [1,1]^T u0^2 + (([1,1] H [0,delta] + g0 + g1))*u0
            a_coef = h_mat[0][0] + 2.0 * h_mat[0][1] + h_mat[1][1]
            b_coef = (h_mat[0][1] + h_mat[1][1]) * delta + g_vec[0] + g_vec[1]
            u0_opt = -b_coef / a_coef
            u0 = max(u0_lo, min(u0_hi, u0_opt))
            candidates.append([u0, u0 + delta])

    # 5. Polygon vertices
    for u0 in (lo0, hi0):
        for u1 in (max(-u_max, u0 - du_max), min(u_max, u0 + du_max)):
            candidates.append([u0, u1])

    valid = [c for c in candidates if feasible(c[0], c[1])]
    return min(valid, key=lambda u: qp_cost(u, h_mat, g_vec, c0))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    # Part A: ZOH consistency
    a_full, b_full = discretize_zoh_double_integrator(0.5)
    a_half, b_half = discretize_zoh_double_integrator(0.25)
    x_test = [-1.0, 0.3]
    u_const = 0.75
    x_one_full = [
        a_full[0][0] * x_test[0] + a_full[0][1] * x_test[1] + b_full[0] * u_const,
        a_full[1][0] * x_test[0] + a_full[1][1] * x_test[1] + b_full[1] * u_const,
    ]
    xh = x_test[:]
    for _ in range(2):
        xh = [
            a_half[0][0] * xh[0] + a_half[0][1] * xh[1] + b_half[0] * u_const,
            a_half[1][0] * xh[0] + a_half[1][1] * xh[1] + b_half[1] * u_const,
        ]
    zoh_comp_err = max(abs(x_one_full[0] - xh[0]), abs(x_one_full[1] - xh[1]))

    # Part B: Horizon-2 constrained QP vs KKT oracle
    x0 = [-1.0, 0.0]
    u_prev = 0.0
    h_mat, g_vec, c0 = build_qp_horizon2(x0, a_full, b_full)
    u_opt = solve_constrained_qp_2var(h_mat, g_vec, c0, u_prev=u_prev)
    u_unc = solve_unconstrained_2x2(h_mat, g_vec)
    # Naive clipped unconstrained fallback
    u0_clip = max(-1.0, min(1.0, u_unc[0]))
    u1_clip = max(-1.5, min(1.5, max(u0_clip - 1.0, min(u0_clip + 1.0, u_unc[1]))))
    u_clip = [u0_clip, u1_clip]

    u_oracle = [1.0, float(Fraction(85, 81))]
    mu_oracle = float(Fraction(26999, 12960))
    grad_opt = qp_grad(u_opt, h_mat, g_vec)
    # KKT stationarity: grad + mu_0 * [1, 0]^T = 0, with active constraint u0 - u_prev = 1.0
    mu_est = -grad_opt[0]
    kkt_stationarity_res = math.hypot(grad_opt[0] + mu_est, grad_opt[1])

    cost_opt = qp_cost(u_opt, h_mat, g_vec, c0)
    cost_clip = qp_cost(u_clip, h_mat, g_vec, c0)

    # Part C: 20-step Receding Horizon closed loop
    x_cl = [-1.0, 0.0]
    u_p = 0.0
    max_u_abs = 0.0
    max_du_abs = 0.0
    for _ in range(20):
        hc, gc, cc = build_qp_horizon2(x_cl, a_full, b_full)
        u_seq = solve_constrained_qp_2var(hc, gc, cc, u_prev=u_p)
        u_apply = u_seq[0]
        max_u_abs = max(max_u_abs, abs(u_apply))
        max_du_abs = max(max_du_abs, abs(u_apply - u_p))
        u_p = u_apply
        x_cl = [
            a_full[0][0] * x_cl[0] + a_full[0][1] * x_cl[1] + b_full[0] * u_apply,
            a_full[1][0] * x_cl[0] + a_full[1][1] * x_cl[1] + b_full[1] * u_apply,
        ]
    cl_final_norm = math.hypot(x_cl[0], x_cl[1])

    checks = {
        "zoh_half_vs_full_exact": zoh_comp_err < 1e-12,
        "qp_matches_exact_kkt_oracle": (
            abs(u_opt[0] - u_oracle[0]) < 1e-12 and abs(u_opt[1] - u_oracle[1]) < 1e-12
        ),
        "kkt_stationarity_zero": kkt_stationarity_res < 1e-11,
        "kkt_multiplier_matches_exact": abs(mu_est - mu_oracle) < 1e-10 and mu_est > 0.0,
        "clipped_unconstrained_strictly_suboptimal": cost_opt < cost_clip - 1e-3,
        "receding_horizon_stabilizes_within_constraints": (
            cl_final_norm < 1e-3 and max_u_abs <= 1.5 + 1e-12 and max_du_abs <= 1.0 + 1e-12
        ),
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report: dict[str, Any] = {
        "mini_experiment_id": "me18_mpc_receding_horizon",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "zoh_composition_err": zoh_comp_err,
        "horizon2_kkt": {
            "u_opt": u_opt,
            "u_oracle": u_oracle,
            "u_unconstrained": u_unc,
            "u_clipped_naive": u_clip,
            "cost_opt": cost_opt,
            "cost_clipped_naive": cost_clip,
            "mu_0_active": mu_est,
            "mu_0_oracle": mu_oracle,
            "kkt_stationarity_residual": kkt_stationarity_res,
        },
        "receding_horizon_20steps": {
            "final_state": x_cl,
            "final_norm": cl_final_norm,
            "max_abs_u": max_u_abs,
            "max_abs_du": max_du_abs,
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
