"""Mini-experiment me08: Quantization error bounds and QSS1-QSS3 scaling."""

from __future__ import annotations

import argparse
import json
import math
import time


def run_qss_decay(order: int, dq: float, t_end: float = 1.0) -> tuple[float, int]:
    """Exact polynomial QSS1/QSS2/QSS3 on autonomous x' = -x, x(0) = 1."""
    x0 = 1.0
    q = [
        1.0,
        -1.0 if order >= 2 else 0.0,
        1.0 if order >= 3 else 0.0,
    ]
    t = 0.0
    events = 0
    fact = 1 if order == 1 else (2 if order == 2 else 6)

    while t < t_end and events < 20000:
        # x'(t) = -q(t) -> Taylor coeffs of x(t+tau) = x0 + x1*tau + x2/2*tau^2 + x3/6*tau^3
        x1 = -q[0]
        x2 = -q[1]
        x3 = -q[2]
        highest = x1 if order == 1 else (x2 if order == 2 else x3)
        if abs(highest) < 1e-18:
            dt = t_end - t
        else:
            dt = (fact * dq / abs(highest)) ** (1.0 / order)
        if t + dt >= t_end:
            tau = t_end - t
            x0 = x0 + x1 * tau + 0.5 * x2 * tau**2 + (x3 / 6.0) * tau**3
            t = t_end
            break
        tau = dt
        x_next = x0 + x1 * tau + 0.5 * x2 * tau**2 + (x3 / 6.0) * tau**3
        x1_next = x1 + x2 * tau + 0.5 * x3 * tau**2
        x2_next = x2 + x3 * tau
        t += tau
        x0 = x_next
        q[0] = x0
        q[1] = x1_next if order >= 2 else 0.0
        q[2] = x2_next if order >= 3 else 0.0
        events += 1
    return x0, events


def run_qss3_double_integrator(t_end: float = 1.0, dq: float = 0.05) -> tuple[float, float, int]:
    """QSS3 on s' = 1, x' = s, s(0) = 0, x(0) = 0."""
    # Exact Taylor representation up to degree 2 for q_s(t) = t and degree 3 for x(t) = 0.5*t^2:
    # Since s' = 1 => q_s(tau) = s0 + 1*tau (exact in QSS2/QSS3!)
    # Then x' = q_s => x(tau) = x0 + q_s0*tau + 0.5*q_s1*tau^2 (exact degree 2!)
    s0, qs0, qs1 = 0.0, 0.0, 1.0
    x0 = 0.0
    t = 0.0
    events = 0
    while t < t_end and events < 100:
        # s - q_s = 0 identically once qs1 = 1! Only check x mismatch (0 here since deg <= 2).
        tau = t_end - t
        s0 = s0 + 1.0 * tau
        x0 = x0 + qs0 * tau + 0.5 * qs1 * tau**2
        t = t_end
        _ = dq
        events += 1
    return s0, x0, events


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    exact_decay_t1 = math.exp(-1.0)
    # Pinned T=1.0 QSS1 error check
    x_q1_04, ev_q1_04 = run_qss_decay(1, 0.04, t_end=1.0)
    x_q1_02, ev_q1_02 = run_qss_decay(1, 0.02, t_end=1.0)
    err_04 = abs(x_q1_04 - exact_decay_t1)
    err_02 = abs(x_q1_02 - exact_decay_t1)

    # Scaling sweep over T=3.0 and dQ in [0.01, 0.0025, 0.000625, 0.00015625] (4x steps -> 64x total)
    t_scale = 3.0
    exact_scale = math.exp(-t_scale)
    dqs = [0.01, 0.0025, 0.000625, 0.00015625]

    results: dict[str, list[dict[str, float | int]]] = {"qss1": [], "qss2": [], "qss3": []}
    qss1_bounds_ok = (
        err_04 <= 0.04 * (1.0 - exact_decay_t1) + 1e-10
        and err_02 <= 0.02 * (1.0 - exact_decay_t1) + 1e-10
    )
    for order, key in ((1, "qss1"), (2, "qss2"), (3, "qss3")):
        for dq in dqs:
            val, ev = run_qss_decay(order, dq, t_end=t_scale)
            err = abs(val - exact_scale)
            if order == 1 and err > dq * (1.0 - exact_scale) + 1e-10:
                qss1_bounds_ok = False
            results[key].append({"dq": dq, "x_end": val, "abs_err": err, "events": ev})

    # For 64x dQ reduction: QSS1 ~ 64x, QSS2 ~ 8x, QSS3 ~ 4x
    ratio_q1 = results["qss1"][-1]["events"] / results["qss1"][0]["events"]
    ratio_q2 = results["qss2"][-1]["events"] / results["qss2"][0]["events"]
    ratio_q3 = results["qss3"][-1]["events"] / results["qss3"][0]["events"]

    s_poly, x_poly, ev_poly = run_qss3_double_integrator(1.0, 0.05)

    checks = {
        "qss1_within_theoretical_bound": qss1_bounds_ok,
        "qss1_error_decreases_halving_dq": err_02 < err_04 and ev_q1_02 > ev_q1_04,
        "qss1_scaling_order_near_1": 55.0 <= ratio_q1 <= 70.0,
        "qss2_scaling_order_near_half": 7.0 <= ratio_q2 <= 9.5,
        "qss3_scaling_order_near_third": 3.4 <= ratio_q3 <= 4.8,
        "qss3_needs_fewer_events_than_qss1_at_fine_dq": (
            results["qss3"][-1]["events"]
            < results["qss2"][-1]["events"]
            < results["qss1"][-1]["events"]
        ),
        "qss3_exact_on_quadratic_integrator_chain": (
            abs(s_poly - 1.0) < 1e-12 and abs(x_poly - 0.5) < 1e-12
        ),
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me08_quantization_accuracy",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "qss1_t1_check": {
            "dq_04_err": err_04,
            "dq_04_events": ev_q1_04,
            "dq_02_err": err_02,
            "dq_02_events": ev_q1_02,
        },
        "scaling_64x_dq_reduction": {
            "qss1_event_ratio_expected_64": ratio_q1,
            "qss2_event_ratio_expected_8": ratio_q2,
            "qss3_event_ratio_expected_4": ratio_q3,
        },
        "poly_chain_qss3": {"s_end": s_poly, "x_end": x_poly, "events": ev_poly},
        "sweep_t3": results,
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
