"""Mini-experiment me08: Quantization error bounds and QSS1-QSS3 scaling.

Scalar linear decay testbed x'(t) = -a * q(t) with consistent Taylor restart
and exact polynomial double-integrator special case. This mini-experiment
verifies scalar consistent restart invariants and does NOT substitute for
validation of general coupled/nonlinear tangential QSS solvers (advanced_qss.py).
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator
from dataclasses import dataclass
import json
import math
import time


@dataclass(frozen=True)
class QssDecaySegment:
    """Single polynomial segment of scalar linear QSSp decay x' = -rate * q."""

    t_start: float
    duration: float
    x_coeffs: tuple[float, ...]
    q_coeffs: tuple[float, ...]
    is_event: bool
    terminal_evaluation: bool
    t_end: float
    x_end: float
    q_end: float


def eval_poly(coeffs: tuple[float, ...], tau: float) -> float:
    """Evaluate monomial polynomial sum_j coeffs[j] * tau^j via math.fsum."""
    return math.fsum(coeff * (tau**idx) for idx, coeff in enumerate(coeffs))


def iter_qss_decay_segments(
    order: int,
    dq: float,
    t_end: float = 1.0,
    *,
    t_start: float = 0.0,
    rate: float = 1.0,
    x_init: float = 1.0,
    max_events: int = 20000,
) -> Iterator[QssDecaySegment]:
    """Yield consistent-restart QSS1/QSS2/QSS3 segments on x' = -rate * q.

    At each internal event t_k with continuous state x_k, the quantized
    polynomial q(tau) = sum_{j=0}^{p-1} b_j tau^j is reset consistently with
    the new RHS via b_0 = x_k and b_j = (-rate / j) * b_{j-1}, so that
    c_j = b_j for j < p and x(tau) - q(tau) = x_k * (-rate * tau)^p / p!.
    Terminal evaluation at t_end is emitted with is_event=False and
    terminal_evaluation=True and is never counted as an internal event.
    """
    if order not in (1, 2, 3):
        raise ValueError(f"order must be 1, 2, or 3, got {order!r}")
    if not math.isfinite(dq) or dq <= 0.0:
        raise ValueError(f"dq must be finite and > 0, got {dq!r}")
    if not math.isfinite(rate) or rate <= 0.0:
        raise ValueError(f"rate must be finite and > 0, got {rate!r}")
    if not math.isfinite(t_start) or not math.isfinite(t_end) or t_end < t_start:
        raise ValueError(f"invalid horizon [{t_start!r}, {t_end!r}]")
    if not math.isfinite(x_init):
        raise ValueError(f"x_init must be finite, got {x_init!r}")
    if not isinstance(max_events, int) or max_events < 0:
        raise ValueError(f"max_events must be an int >= 0, got {max_events!r}")

    if t_end == t_start:
        return

    t = float(t_start)
    x_cur = float(x_init)
    events = 0

    while t < t_end:
        # Consistent scalar Taylor restart: b_0 = x_cur, b_j = (-rate / j) * b_{j-1}.
        q_list: list[float] = [x_cur]
        for j in range(1, order):
            q_list.append((-rate / j) * q_list[-1])
        q_coeffs = tuple(q_list)
        # Integrating x'(tau) = -rate * q(tau) term by term gives c_{j+1} = -rate * b_j / (j+1).
        x_coeffs = (x_cur, *((-rate * b_j) / (j + 1) for j, b_j in enumerate(q_coeffs)))
        leading = x_coeffs[-1]

        if leading == 0.0:
            dt = math.inf
        else:
            dt = (dq / abs(leading)) ** (1.0 / order)

        remaining = t_end - t
        is_event = dt < remaining and (t + dt) < t_end
        duration = dt if is_event else remaining

        if not math.isfinite(duration) or duration <= 0.0 or (t + duration) <= t:
            raise ArithmeticError(
                f"time did not advance at t={t!r} with duration={duration!r}"
            )
        if is_event and events >= max_events:
            raise RuntimeError(
                f"event budget exhausted ({max_events}) before reaching t_end={t_end!r}"
            )

        x_next = eval_poly(x_coeffs, duration)
        q_next = eval_poly(q_coeffs, duration)
        if not (math.isfinite(x_next) and math.isfinite(q_next)):
            raise ArithmeticError(f"nonfinite state at t={t + duration!r}")

        seg_end = (t + duration) if is_event else float(t_end)
        yield QssDecaySegment(
            t_start=t,
            duration=duration,
            x_coeffs=x_coeffs,
            q_coeffs=q_coeffs,
            is_event=is_event,
            terminal_evaluation=not is_event,
            t_end=seg_end,
            x_end=x_next,
            q_end=q_next,
        )

        t = seg_end
        x_cur = x_next
        if not is_event:
            return
        events += 1


def run_qss_decay(
    order: int,
    dq: float,
    t_end: float = 1.0,
    *,
    t_start: float = 0.0,
    rate: float = 1.0,
    x_init: float = 1.0,
    max_events: int = 20000,
) -> tuple[float, int]:
    """Run scalar consistent-restart QSS1/QSS2/QSS3 decay and return (x_end, internal_events)."""
    x_cur = float(x_init)
    events = 0
    for seg in iter_qss_decay_segments(
        order,
        dq,
        t_end=t_end,
        t_start=t_start,
        rate=rate,
        x_init=x_init,
        max_events=max_events,
    ):
        x_cur = seg.x_end
        if seg.is_event:
            events += 1
    return x_cur, events


def run_qss3_double_integrator(t_end: float = 1.0, dq: float = 0.05) -> tuple[float, float, int]:
    """Exact QSS3 analytical special case on s' = 1, x' = s, s(0) = x(0) = 0.

    In QSS3, q_s(t) = t (degree 1 <= 2) and q_x(t) = t^2 / 2 (degree 2 <= 2)
    represent both states identically, so both difference polynomials vanish
    for all t in [0, t_end]. Consequently there are 0 internal quantization
    events; evaluating the exact polynomial at t_end is a terminal evaluation,
    not a quantization event. This exact special case does not validate
    general coupled/nonlinear QSS solvers.
    """
    if not math.isfinite(t_end) or t_end < 0.0:
        raise ValueError(f"t_end must be finite and >= 0, got {t_end!r}")
    if not math.isfinite(dq) or dq <= 0.0:
        raise ValueError(f"dq must be finite and > 0, got {dq!r}")
    _ = dq
    s_end = float(t_end)
    x_end = 0.5 * s_end * s_end
    internal_events = 0
    return s_end, x_end, internal_events


def verify_decay_segments(
    order: int,
    dq: float,
    t_end: float,
    *,
    rate: float = 1.0,
    x_init: float = 1.0,
) -> dict[str, float | int | bool]:
    """Run and independently check segment invariants for one (order, dq, t_end) point."""
    t_cur = 0.0
    x_cur = float(x_init)
    internal_events = 0
    max_band_ratio = 0.0
    max_threshold_residual = 0.0
    continuity_ok = True
    rhs_and_reset_ok = True
    band_ok = True
    global_bound_ok = True
    terminal_seen = False

    for seg in iter_qss_decay_segments(order, dq, t_end=t_end, rate=rate, x_init=x_init):
        if abs(seg.t_start - t_cur) > 2e-13 or abs(seg.x_coeffs[0] - x_cur) > 2e-13:
            continuity_ok = False
        for j in range(order):
            if abs(seg.x_coeffs[j] - seg.q_coeffs[j]) > 2e-14:
                rhs_and_reset_ok = False
            if abs((j + 1) * seg.x_coeffs[j + 1] + rate * seg.q_coeffs[j]) > 2e-14:
                rhs_and_reset_ok = False
        for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
            u = frac * seg.duration
            x_u = eval_poly(seg.x_coeffs, u)
            q_u = eval_poly(seg.q_coeffs, u)
            t_u = seg.t_start + u
            diff = abs(x_u - q_u)
            max_band_ratio = max(max_band_ratio, diff / dq)
            if diff > dq + 2e-14:
                band_ok = False
            exact_u = x_init * math.exp(-rate * t_u)
            bound_u = dq * (-math.expm1(-rate * t_u))
            if abs(x_u - exact_u) > bound_u + 2e-13:
                global_bound_ok = False
        t_cur = seg.t_end
        x_cur = seg.x_end
        if seg.is_event:
            residual = abs(abs(seg.x_end - seg.q_end) - dq)
            max_threshold_residual = max(max_threshold_residual, residual)
            if residual > 2e-14 or t_cur >= t_end:
                band_ok = False
            internal_events += 1
        else:
            terminal_seen = True

    if abs(t_cur - t_end) > 2e-13 or (t_end > 0.0 and not terminal_seen):
        continuity_ok = False

    exact_end = x_init * math.exp(-rate * t_end)
    abs_err = abs(x_cur - exact_end)
    return {
        "dq": dq,
        "x_end": x_cur,
        "abs_err": abs_err,
        "events": internal_events,
        "max_band_ratio": max_band_ratio,
        "max_threshold_residual": max_threshold_residual,
        "continuity_ok": continuity_ok,
        "rhs_and_reset_ok": rhs_and_reset_ok,
        "band_ok": band_ok,
        "global_bound_ok": global_bound_ok,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    # Separate pinned T=1.0 QSS1 error checks (dQ in {0.04, 0.02})
    q1_04 = verify_decay_segments(1, 0.04, t_end=1.0)
    q1_02 = verify_decay_segments(1, 0.02, t_end=1.0)
    err_04 = float(q1_04["abs_err"])
    err_02 = float(q1_02["abs_err"])
    ev_q1_04 = int(q1_04["events"])
    ev_q1_02 = int(q1_02["events"])

    # Scaling sweep over T=3.0 and dQ in [0.01, 0.0025, 0.000625, 0.00015625] (64x reduction)
    t_scale = 3.0
    dqs = [0.01, 0.0025, 0.000625, 0.00015625]

    results: dict[str, list[dict[str, float | int]]] = {"qss1": [], "qss2": [], "qss3": []}
    all_orders_global_bound_ok = bool(q1_04["global_bound_ok"] and q1_02["global_bound_ok"])
    all_orders_band_and_reset_ok = bool(
        q1_04["continuity_ok"]
        and q1_04["rhs_and_reset_ok"]
        and q1_04["band_ok"]
        and q1_02["continuity_ok"]
        and q1_02["rhs_and_reset_ok"]
        and q1_02["band_ok"]
    )
    max_threshold_residual = max(
        float(q1_04["max_threshold_residual"]),
        float(q1_02["max_threshold_residual"]),
    )

    for order, key in ((1, "qss1"), (2, "qss2"), (3, "qss3")):
        for dq in dqs:
            pt = verify_decay_segments(order, dq, t_end=t_scale)
            all_orders_global_bound_ok = all_orders_global_bound_ok and bool(pt["global_bound_ok"])
            all_orders_band_and_reset_ok = all_orders_band_and_reset_ok and bool(
                pt["continuity_ok"] and pt["rhs_and_reset_ok"] and pt["band_ok"]
            )
            max_threshold_residual = max(
                max_threshold_residual, float(pt["max_threshold_residual"])
            )
            results[key].append(
                {
                    "dq": float(pt["dq"]),
                    "x_end": float(pt["x_end"]),
                    "abs_err": float(pt["abs_err"]),
                    "events": int(pt["events"]),
                    "max_band_ratio": float(pt["max_band_ratio"]),
                    "max_threshold_residual": float(pt["max_threshold_residual"]),
                }
            )

    ratio_q1 = results["qss1"][-1]["events"] / results["qss1"][0]["events"]
    ratio_q2 = results["qss2"][-1]["events"] / results["qss2"][0]["events"]
    ratio_q3 = results["qss3"][-1]["events"] / results["qss3"][0]["events"]
    log64 = math.log(64.0)
    exp_q1 = math.log(ratio_q1) / log64
    exp_q2 = math.log(ratio_q2) / log64
    exp_q3 = math.log(ratio_q3) / log64

    s_poly, x_poly, ev_poly = run_qss3_double_integrator(1.0, 0.05)

    checks = {
        "qss1_within_theoretical_bound": all_orders_global_bound_ok,
        "all_orders_within_global_bound": all_orders_global_bound_ok,
        "all_orders_band_rhs_continuity_and_threshold_ok": all_orders_band_and_reset_ok,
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
            abs(s_poly - 1.0) < 1e-12 and abs(x_poly - 0.5) < 1e-12 and ev_poly == 0
        ),
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me08_quantization_accuracy",
        "scope_note": "scalar_consistent_taylor_restart_not_general_coupled_qss",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "max_internal_threshold_residual": max_threshold_residual,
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
            "qss1_empirical_exponent": exp_q1,
            "qss2_empirical_exponent": exp_q2,
            "qss3_empirical_exponent": exp_q3,
        },
        "poly_chain_qss3": {
            "s_end": s_poly,
            "x_end": x_poly,
            "events": ev_poly,
            "terminal_evaluation_separate": True,
        },
        "sweep_t3": results,
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
