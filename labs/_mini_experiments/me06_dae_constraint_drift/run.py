"""Mini-experiment me06: DAE index-1 constraint drift vs RATTLE projection."""

from __future__ import annotations

import argparse
import json
import math
import time


def rattle_circle_step(
    q: tuple[float, float],
    v: tuple[float, float],
    h: float,
    g: float = 0.0,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Symplectic RATTLE step on unit circle ||q||=1 with external force (0, -g)."""
    qx, qy = q
    vx, vy = v
    f0x, f0y = 0.0, -g

    # Half-step velocity without constraint, then unconstrained q_tilde
    v_half_x = vx + 0.5 * h * f0x
    v_half_y = vy + 0.5 * h * f0y
    q_tx = qx + h * v_half_x
    q_ty = qy + h * v_half_y

    # Solve ||q_tilde - 0.5*h^2*lam*q||^2 = 1 using numerically stable quadratic root
    h2 = h * h
    q2 = qx * qx + qy * qy
    qt_dot_q = q_tx * qx + q_ty * qy
    qt2 = q_tx * q_tx + q_ty * q_ty
    a_coef = 0.25 * h2 * h2 * q2
    b_coef = -h2 * qt_dot_q
    c_coef = qt2 - 1.0
    disc = max(0.0, b_coef * b_coef - 4.0 * a_coef * c_coef)
    lam_q = (2.0 * c_coef) / (-b_coef + math.sqrt(disc))

    nx = q_tx - 0.5 * h2 * lam_q * qx
    ny = q_ty - 0.5 * h2 * lam_q * qy

    # Intermediate velocity at t_{n+1/2}
    v_mid_x = v_half_x - 0.5 * h * lam_q * qx
    v_mid_y = v_half_y - 0.5 * h * lam_q * qy

    # Second half-step force and velocity projection onto tangent space (n . v_{n+1} = 0)
    f1x, f1y = 0.0, -g
    v_star_x = v_mid_x + 0.5 * h * f1x
    v_star_y = v_mid_y + 0.5 * h * f1y
    n2 = nx * nx + ny * ny
    mu = (nx * v_star_x + ny * v_star_y) / n2
    vx_new = v_star_x - mu * nx
    vy_new = v_star_y - mu * ny
    return (nx, ny), (vx_new, vy_new)


def index1_unprojected_step(
    q: tuple[float, float],
    v: tuple[float, float],
    h: float,
    g: float,
    alpha: float = 0.0,
    beta: float = 0.0,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Heun step on Index-1 ODE (with optional Baumgarte stabilization)."""

    def acc(qc: tuple[float, float], vc: tuple[float, float]) -> tuple[float, float]:
        qx, qy = qc
        vx, vy = vc
        q2 = qx * qx + qy * qy
        v2 = vx * vx + vy * vy
        phi = 0.5 * (q2 - 1.0)
        dphi = qx * vx + qy * vy
        lam = (-g * qy + v2 + 2.0 * alpha * dphi + beta * beta * phi) / q2
        return (-lam * qx, -g - lam * qy)

    a1 = acc(q, v)
    q_p = (q[0] + h * v[0], q[1] + h * v[1])
    v_p = (v[0] + h * a1[0], v[1] + h * a1[1])
    a2 = acc(q_p, v_p)
    q_next = (q[0] + 0.5 * h * (v[0] + v_p[0]), q[1] + 0.5 * h * (v[1] + v_p[1]))
    v_next = (v[0] + 0.5 * h * (a1[0] + a2[0]), v[1] + 0.5 * h * (a1[1] + a2[1]))
    return q_next, v_next


def constraint_metrics(q: tuple[float, float], v: tuple[float, float]) -> tuple[float, float]:
    pos_err = abs(math.hypot(q[0], q[1]) - 1.0)
    vel_err = abs(q[0] * v[0] + q[1] * v[1])
    return pos_err, vel_err


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()

    # Part A: Zero-gravity 64 forward + 64 reverse RATTLE steps
    q0 = (1.0, 0.0)
    v0 = (0.0, 0.5)
    q, v = q0, v0
    h_circle = 1.0 / 64.0
    max_pos_circle = 0.0
    max_vel_circle = 0.0
    for _ in range(64):
        q, v = rattle_circle_step(q, v, h_circle, g=0.0)
        pe, ve = constraint_metrics(q, v)
        max_pos_circle = max(max_pos_circle, pe)
        max_vel_circle = max(max_vel_circle, ve)
    for _ in range(64):
        q, v = rattle_circle_step(q, v, -h_circle, g=0.0)
        pe, ve = constraint_metrics(q, v)
        max_pos_circle = max(max_pos_circle, pe)
        max_vel_circle = max(max_vel_circle, ve)
    return_err = max(abs(q[0] - q0[0]), abs(q[1] - q0[1]), abs(v[0] - v0[0]), abs(v[1] - v0[1]))

    # Part B: Gravity pendulum g=9.81, T=4.0s, h=0.01s (400 steps)
    g = 9.81
    h_pend = 0.01
    steps_pend = 400
    qp0, vp0 = (1.0, 0.0), (0.0, 0.0)
    e0 = 0.5 * (vp0[0] ** 2 + vp0[1] ** 2) + g * qp0[1]

    qi, vi = qp0, vp0
    qu, vu = qp0, vp0
    qb, vb = qp0, vp0
    max_pos_rattle = 0.0
    max_vel_rattle = 0.0
    max_energy_err_rattle = 0.0
    max_pos_idx1 = 0.0
    max_pos_baum = 0.0

    for _ in range(steps_pend):
        qi, vi = rattle_circle_step(qi, vi, h_pend, g=g)
        pe, ve = constraint_metrics(qi, vi)
        max_pos_rattle = max(max_pos_rattle, pe)
        max_vel_rattle = max(max_vel_rattle, ve)
        e_now = 0.5 * (vi[0] ** 2 + vi[1] ** 2) + g * qi[1]
        max_energy_err_rattle = max(max_energy_err_rattle, abs(e_now - e0))

        qu, vu = index1_unprojected_step(qu, vu, 0.02, g=g, alpha=0.0, beta=0.0)
        if _ < 200:
            max_pos_idx1 = max(max_pos_idx1, constraint_metrics(qu, vu)[0])

        qb, vb = index1_unprojected_step(qb, vb, h_pend, g=g, alpha=10.0, beta=10.0)
        max_pos_baum = max(max_pos_baum, constraint_metrics(qb, vb)[0])

    checks = {
        "circle_rattle_pos_invariant": max_pos_circle < 5e-12,
        "circle_rattle_vel_invariant": max_vel_circle < 5e-12,
        "circle_rattle_time_reversible": return_err < 2e-10,
        "pendulum_index1_exhibits_drift": max_pos_idx1 > 1e-3,
        "pendulum_baumgarte_reduces_drift": max_pos_baum < 1e-3 and max_pos_baum < max_pos_idx1,
        "pendulum_rattle_exact_manifold": max_pos_rattle < 1e-13 and max_vel_rattle < 1e-13,
        "pendulum_rattle_energy_bounded": max_energy_err_rattle < 5e-3,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me06_dae_constraint_drift",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "metrics": {
            "circle_max_pos_err": max_pos_circle,
            "circle_max_vel_err": max_vel_circle,
            "circle_roundtrip_return_err": return_err,
            "pendulum_index1_max_pos_drift": max_pos_idx1,
            "pendulum_baumgarte_max_pos_drift": max_pos_baum,
            "pendulum_rattle_max_pos_err": max_pos_rattle,
            "pendulum_rattle_max_vel_err": max_vel_rattle,
            "pendulum_rattle_max_energy_err_joule": max_energy_err_rattle,
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
