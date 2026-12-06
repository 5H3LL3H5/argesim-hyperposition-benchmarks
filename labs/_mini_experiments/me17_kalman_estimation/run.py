"""Mini-experiment me17: Observability, Kalman filter, NEES & covariance collapse."""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from typing import Any


def mat2_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [
        [a[0][0] * b[0][0] + a[0][1] * b[1][0], a[0][0] * b[0][1] + a[0][1] * b[1][1]],
        [a[1][0] * b[0][0] + a[1][1] * b[1][0], a[1][0] * b[0][1] + a[1][1] * b[1][1]],
    ]


def mat2_vec(a: list[list[float]], v: list[float]) -> list[float]:
    return [a[0][0] * v[0] + a[0][1] * v[1], a[1][0] * v[0] + a[1][1] * v[1]]


def mat2_t(a: list[list[float]]) -> list[list[float]]:
    return [[a[0][0], a[1][0]], [a[0][1], a[1][1]]]


def discretize_oscillator(m: float, c: float, k: float, h: float) -> list[list[float]]:
    """Compute accurate 2x2 transition matrix A_d = exp(A*h) via fine RK4."""
    a_c = [[0.0, 1.0], [-k / m, -c / m]]
    sub = 20
    dt = h / sub
    cols: list[list[float]] = []
    for e_idx in (0, 1):
        x = [1.0 if e_idx == 0 else 0.0, 1.0 if e_idx == 1 else 0.0]
        for _ in range(sub):
            k1 = mat2_vec(a_c, x)
            k2 = mat2_vec(a_c, [x[0] + 0.5 * dt * k1[0], x[1] + 0.5 * dt * k1[1]])
            k3 = mat2_vec(a_c, [x[0] + 0.5 * dt * k2[0], x[1] + 0.5 * dt * k2[1]])
            k4 = mat2_vec(a_c, [x[0] + dt * k3[0], x[1] + dt * k3[1]])
            x = [
                x[i] + (dt / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
                for i in range(2)
            ]
        cols.append(x)
    return [[cols[0][0], cols[1][0]], [cols[0][1], cols[1][1]]]


def run_kalman_sim(
    a_true: list[list[float]],
    a_model: list[list[float]],
    q_true: list[list[float]],
    q_filter: list[list[float]],
    r_meas: float,
    steps: int,
    seed: int,
) -> dict[str, Any]:
    rng = random.Random(seed)
    x_true = [1.0, 0.0]
    x_hat = [0.0, 0.0]
    p_cov = [[1.0, 0.0], [0.0, 1.0]]

    sq_err_q = 0.0
    sq_err_v = 0.0
    nees_list: list[float] = []
    riccati_delta = 0.0

    for step in range(steps):
        # True state propagation with process noise
        w0 = rng.gauss(0.0, math.sqrt(q_true[0][0]))
        w1 = rng.gauss(0.0, math.sqrt(q_true[1][1]))
        xt_next = mat2_vec(a_true, x_true)
        x_true = [xt_next[0] + w0, xt_next[1] + w1]
        y_meas = x_true[0] + rng.gauss(0.0, math.sqrt(r_meas))

        # Kalman prediction
        x_pred = mat2_vec(a_model, x_hat)
        ap_at = mat2_mul(a_model, mat2_mul(p_cov, mat2_t(a_model)))
        p_pred = [
            [ap_at[0][0] + q_filter[0][0], ap_at[0][1] + q_filter[0][1]],
            [ap_at[1][0] + q_filter[1][0], ap_at[1][1] + q_filter[1][1]],
        ]

        # Kalman update (C = [1, 0]) using Joseph covariance form
        s_inn = p_pred[0][0] + r_meas
        k_gain = [p_pred[0][0] / s_inn, p_pred[1][0] / s_inn]
        innov = y_meas - x_pred[0]
        x_hat = [x_pred[0] + k_gain[0] * innov, x_pred[1] + k_gain[1] * innov]

        i_kc = [[1.0 - k_gain[0], 0.0], [-k_gain[1], 1.0]]
        p_j = mat2_mul(i_kc, mat2_mul(p_pred, mat2_t(i_kc)))
        p_new = [
            [p_j[0][0] + k_gain[0] * k_gain[0] * r_meas, p_j[0][1] + k_gain[0] * k_gain[1] * r_meas],
            [p_j[1][0] + k_gain[1] * k_gain[0] * r_meas, p_j[1][1] + k_gain[1] * k_gain[1] * r_meas],
        ]
        riccati_delta = math.sqrt(
            sum((p_new[i][j] - p_cov[i][j]) ** 2 for i in range(2) for j in range(2))
        )
        p_cov = p_new

        if step >= 20:  # Post-transient steady metrics
            e0 = x_true[0] - x_hat[0]
            e1 = x_true[1] - x_hat[1]
            sq_err_q += e0 * e0
            sq_err_v += e1 * e1
            det_p = p_cov[0][0] * p_cov[1][1] - p_cov[0][1] * p_cov[1][0]
            inv_p = [
                [p_cov[1][1] / det_p, -p_cov[0][1] / det_p],
                [-p_cov[1][0] / det_p, p_cov[0][0] / det_p],
            ]
            nees = e0 * (inv_p[0][0] * e0 + inv_p[0][1] * e1) + e1 * (
                inv_p[1][0] * e0 + inv_p[1][1] * e1
            )
            nees_list.append(nees)

    count = max(1, steps - 20)
    return {
        "rmse_q": math.sqrt(sq_err_q / count),
        "rmse_v": math.sqrt(sq_err_v / count),
        "mean_nees": sum(nees_list) / len(nees_list),
        "riccati_final_delta": riccati_delta,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    h = 0.05
    a_nom = discretize_oscillator(m=2.0, c=1.5, k=8.0, h=h)
    a_mismatch = discretize_oscillator(m=2.0, c=1.5, k=8.8, h=h)
    # Observability matrix O = [[1, 0], [a_nom[0][0], a_nom[0][1]]]
    det_obs = a_nom[0][1]

    r_meas = 0.01  # sigma_v = 0.10
    q_nom = [[1e-5, 0.0], [0.0, 1e-3]]
    q_smug = [[1e-12, 0.0], [0.0, 1e-12]]

    res_nom = run_kalman_sim(a_nom, a_nom, q_nom, q_nom, r_meas, steps=120, seed=args.seed)
    res_smug = run_kalman_sim(
        a_mismatch, a_nom, q_nom, q_smug, r_meas, steps=120, seed=args.seed
    )

    checks = {
        "system_observable": abs(det_obs) > 0.04,
        "riccati_converged": res_nom["riccati_final_delta"] < 1e-6,
        "position_rmse_beats_raw_sensor": res_nom["rmse_q"] < 0.07 < math.sqrt(r_meas),
        "unmeasured_velocity_reconstructed": res_nom["rmse_v"] < 0.18,
        "nees_consistent": 0.4 <= res_nom["mean_nees"] <= 4.5,
        "smug_q_causes_nees_divergence": res_smug["mean_nees"] > 25.0,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me17_kalman_estimation",
        "seed": args.seed,
        "rng_used": True,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "observability_det": det_obs,
        "nominal_filter": res_nom,
        "smug_q_mismatch_filter": res_smug,
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
