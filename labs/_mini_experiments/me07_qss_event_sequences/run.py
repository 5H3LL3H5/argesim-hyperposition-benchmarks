"""Mini-experiment me07: Coupled QSS1 event sequences and stiff LIQSS1."""

from __future__ import annotations

import argparse
import json
import math
import time
from typing import Any


def simulate_coupled_qss1(
    t_end: float, dq: float, max_events: int = 500
) -> dict[str, Any]:
    """Simulate x1' = -x1 + 0.5*x2, x2' = -2*x2 with QSS1 and full event log."""
    x = [1.0, 1.0]
    q = [1.0, 1.0]
    t = 0.0
    t_upd = [0.0, 0.0]

    def derivs(qv: list[float]) -> list[float]:
        return [-qv[0] + 0.5 * qv[1], -2.0 * qv[1]]

    def next_internal_time(idx: int, tc: float, d: float) -> float:
        if d > 1e-15:
            return tc + max(0.0, (q[idx] + dq - x[idx]) / d)
        if d < -1e-15:
            return tc + max(0.0, (q[idx] - dq - x[idx]) / d)
        return math.inf

    d = derivs(q)
    t_next = [next_internal_time(0, t, d[0]), next_internal_time(1, t, d[1])]

    trace: list[dict[str, Any]] = []
    internal_events = 0
    external_updates = 0

    while len(trace) < max_events:
        idx = 0 if t_next[0] <= t_next[1] else 1
        t_ev = t_next[idx]
        if t_ev > t_end:
            break
        # Advance continuous states to event time
        for j in (0, 1):
            dt = t_ev - t_upd[j]
            x[j] += d[j] * dt
            t_upd[j] = t_ev
        t = t_ev
        q[idx] = x[idx]
        internal_events += 1
        ext_target: int | None = None
        if idx == 1:
            # x2 output feeds x1 (external event at x1)
            external_updates += 1
            ext_target = 0
        d = derivs(q)
        t_next[idx] = next_internal_time(idx, t, d[idx])
        if ext_target is not None:
            t_next[ext_target] = next_internal_time(ext_target, t, d[ext_target])
        trace.append(
            {
                "event": internal_events,
                "t": round(t, 8),
                "state": idx,
                "external_update_to": ext_target,
                "x": [round(x[0], 6), round(x[1], 6)],
                "q": [round(q[0], 6), round(q[1], 6)],
            }
        )

    # Final extrapolation to t_end
    x_end = [x[j] + d[j] * (t_end - t_upd[j]) for j in (0, 1)]
    return {
        "x_end": x_end,
        "internal_events": internal_events,
        "external_updates": external_updates,
        "trace_head": trace[:6],
        "monotone_timestamps": all(
            trace[i + 1]["t"] >= trace[i]["t"] for i in range(len(trace) - 1)
        ),
    }


def simulate_stiff_scalar_qss1(
    a: float, x_eq: float, x0: float, t_end: float, dq: float, max_events: int = 1000
) -> dict[str, Any]:
    """Explicit QSS1 on x' = -a*(x - x_eq): exhibits chattering near equilibrium."""
    x = x0
    q = x0
    t = 0.0
    events = 0
    while t < t_end and events < max_events:
        d = -a * (q - x_eq)
        if abs(d) < 1e-15:
            break
        target = q + dq if d > 0 else q - dq
        dt = max(0.0, (target - x) / d)
        if t + dt > t_end:
            x += d * (t_end - t)
            t = t_end
            break
        t += dt
        x = target
        q = x
        events += 1
    return {"x_end": x, "events": events, "hit_max_events": events >= max_events}


def simulate_stiff_scalar_liqss1(
    a: float, x_eq: float, x0: float, t_end: float, dq: float, max_events: int = 500
) -> dict[str, Any]:
    """LIQSS1 on x' = -a*(x - x_eq) with implicit lookahead q choice."""
    x = x0
    t = 0.0
    events = 0

    def choose_q(xc: float) -> float:
        d_lo = -a * ((xc - dq) - x_eq)
        d_hi = -a * ((xc + dq) - x_eq)
        if d_lo * d_hi <= 0.0:
            # Equilibrium inside [x - dQ, x + dQ]: hold equilibrium q = x_eq
            return x_eq
        return xc + dq if d_hi > 0 else xc - dq

    q = choose_q(x)
    while t < t_end and events < max_events:
        d = -a * (q - x_eq)
        if abs(d) < 1e-12:
            t = t_end
            break
        upper = x + dq
        lower = x - dq
        target = upper if d > 0 else lower
        dt = max(0.0, (target - x) / d)
        if t + dt > t_end:
            x += d * (t_end - t)
            t = t_end
            break
        t += dt
        x = target
        q = choose_q(x)
        events += 1
    return {"x_end": x, "events": events, "t_end": t}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    dq = 0.05
    t_end = 2.0
    coupled = simulate_coupled_qss1(t_end=t_end, dq=dq)
    x2_exact = math.exp(-2.0 * t_end)
    x1_exact = 1.5 * math.exp(-t_end) - 0.5 * math.exp(-2.0 * t_end)
    err_x1 = abs(coupled["x_end"][0] - x1_exact)
    err_x2 = abs(coupled["x_end"][1] - x2_exact)

    # Stiff scalar: x' = -1000*(x - 0.025), x0=1.0, T=0.5, dQ=0.01
    # Equilibrium x_eq = 0.025 lies strictly between grid levels -> QSS1 chatters!
    dq_s = 0.01
    t_s = 0.5
    x_eq_s = 0.025
    stiff_exact = x_eq_s + (1.0 - x_eq_s) * math.exp(-1000.0 * t_s)
    qss1_stiff = simulate_stiff_scalar_qss1(1000.0, x_eq_s, 1.0, t_s, dq_s, max_events=500)
    liqss1_stiff = simulate_stiff_scalar_liqss1(1000.0, x_eq_s, 1.0, t_s, dq_s, max_events=500)
    liqss1_err = abs(liqss1_stiff["x_end"] - stiff_exact)

    checks = {
        "coupled_timestamps_monotone": coupled["monotone_timestamps"],
        "coupled_external_events_triggered": coupled["external_updates"] > 5,
        "coupled_error_within_2dq": err_x1 <= 2.0 * dq and err_x2 <= dq + 1e-12,
        "stiff_qss1_chatters_excessively": qss1_stiff["events"] >= 300,
        "stiff_liqss1_avoids_chattering": liqss1_stiff["events"] <= 110,
        "stiff_liqss1_within_2dq": liqss1_err <= 2.0 * dq_s,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me07_qss_event_sequences",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "coupled_qss1": {
            "x_end": coupled["x_end"],
            "exact_end": [x1_exact, x2_exact],
            "err_end": [err_x1, err_x2],
            "internal_events": coupled["internal_events"],
            "external_updates": coupled["external_updates"],
            "trace_head": coupled["trace_head"],
        },
        "stiff_comparison": {
            "exact_end": stiff_exact,
            "qss1": qss1_stiff,
            "liqss1": liqss1_stiff,
            "liqss1_err": liqss1_err,
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
