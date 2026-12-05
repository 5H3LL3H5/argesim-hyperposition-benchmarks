"""Mini-experiment me10: Conservative CMB vs Optimistic Time Warp PDES."""

from __future__ import annotations

import argparse
import heapq
import json
import time
from typing import Any

SERVICE = (2.0, 3.0, 1.5)
INITIAL_EVENTS = ((0.0, 0, 0), (3.0, 1, 1))
T_END = 24.0


def run_sequential_oracle() -> list[tuple[float, float, int, int]]:
    """Gold-standard sequential FIFO-server 3-LP ring simulation."""
    pq: list[tuple[float, int, int]] = list(INITIAL_EVENTS)
    heapq.heapify(pq)
    server_free = [0.0, 0.0, 0.0]
    committed: list[tuple[float, float, int, int]] = []
    while pq:
        t_arr, lp, job = heapq.heappop(pq)
        if t_arr > T_END:
            break
        t_start = max(t_arr, server_free[lp])
        t_dep = t_start + SERVICE[lp]
        server_free[lp] = t_dep
        committed.append((t_arr, t_dep, lp, job))
        if t_dep <= T_END:
            heapq.heappush(pq, (t_dep, (lp + 1) % 3, job))
    committed.sort()
    return committed


def run_cmb(with_null_messages: bool) -> dict[str, Any]:
    """Chandy-Misra-Bryant on 3-LP FIFO ring (LP0 -> LP1 -> LP2 -> LP0)."""
    ring_in: list[list[tuple[float, str, int]]] = [[] for _ in range(3)]
    local_in: list[list[tuple[float, int]]] = [[] for _ in range(3)]
    for t, lp, job in INITIAL_EVENTS:
        local_in[lp].append((t, job))
    for q in local_in:
        q.sort()

    ring_bound = [-1.0, -1.0, -1.0]
    server_free = [0.0, 0.0, 0.0]
    null_msgs_sent = 0
    if with_null_messages:
        for src in range(3):
            dst = (src + 1) % 3
            ring_in[dst].append((SERVICE[src], "NULL", -1))
            null_msgs_sent += 1

    committed: list[tuple[float, float, int, int]] = []
    for _ in range(2000):
        any_progress = False
        for lp in range(3):
            while ring_in[lp]:
                ring_in[lp].sort()
                t_r, kind_r, _job_r = ring_in[lp][0]
                if t_r > T_END and kind_r == "NULL":
                    ring_in[lp].pop(0)
                    ring_bound[lp] = max(ring_bound[lp], t_r)
                    continue
                break

            next_local = local_in[lp][0][0] if local_in[lp] else T_END + 1.0
            next_ring = ring_in[lp][0][0] if ring_in[lp] else T_END + 1.0
            t_cand = min(next_local, next_ring)
            if t_cand > T_END:
                continue

            ring_has_bound = bool(ring_in[lp]) or ring_bound[lp] >= t_cand
            if not ring_has_bound:
                continue

            any_progress = True
            if next_local <= next_ring:
                t_arr, job = local_in[lp].pop(0)
                t_dep = max(t_arr, server_free[lp]) + SERVICE[lp]
                server_free[lp] = t_dep
                committed.append((t_arr, t_dep, lp, job))
                dst = (lp + 1) % 3
                if t_dep <= T_END:
                    ring_in[dst].append((t_dep, "REAL", job))
                elif with_null_messages:
                    ring_in[dst].append((t_dep, "NULL", -1))
                    null_msgs_sent += 1
            else:
                t_arr, kind, job = ring_in[lp].pop(0)
                ring_bound[lp] = max(ring_bound[lp], t_arr)
                if kind == "REAL":
                    t_dep = max(t_arr, server_free[lp]) + SERVICE[lp]
                    server_free[lp] = t_dep
                    committed.append((t_arr, t_dep, lp, job))
                    dst = (lp + 1) % 3
                    if t_dep <= T_END:
                        ring_in[dst].append((t_dep, "REAL", job))
                    elif with_null_messages:
                        ring_in[dst].append((t_dep, "NULL", -1))
                        null_msgs_sent += 1
                elif with_null_messages:
                    dst = (lp + 1) % 3
                    t_null = max(t_arr, server_free[lp]) + SERVICE[lp]
                    if t_null <= T_END + SERVICE[lp]:
                        ring_in[dst].append((t_null, "NULL", -1))
                        null_msgs_sent += 1
        if not any_progress:
            break

    committed.sort()
    return {
        "deadlocked": len(committed) == 0,
        "committed_count": len(committed),
        "committed": committed,
        "null_messages_sent": null_msgs_sent,
    }


def run_time_warp() -> dict[str, Any]:
    """Optimistic Time Warp simulation with FIFO state rollback and anti-messages."""
    in_events: list[list[tuple[float, int, int]]] = [[] for _ in range(3)]
    for t, lp, job in INITIAL_EVENTS:
        in_events[lp].append((t, job, +1))

    # Each executed entry: (t_arr, t_dep, job, free_after)
    executed: list[list[tuple[float, float, int, float]]] = [[] for _ in range(3)]
    rollbacks = 0
    anti_messages = 0
    speculative_executions = 0

    for _ in range(300):
        changed = False
        for lp in (2, 1, 0):
            in_events[lp].sort()
            cleaned: list[tuple[float, int, int]] = []
            for ev in in_events[lp]:
                opp = (ev[0], ev[1], -ev[2])
                if opp in cleaned:
                    cleaned.remove(opp)
                else:
                    cleaned.append(ev)
            in_events[lp] = cleaned

            pos_inputs = sorted(
                (ev[0], ev[1])
                for ev in in_events[lp]
                if ev[2] == +1 and ev[0] <= T_END
            )
            exec_inputs = [(rec[0], rec[2]) for rec in executed[lp]]

            div_idx = 0
            while (
                div_idx < len(pos_inputs)
                and div_idx < len(exec_inputs)
                and pos_inputs[div_idx] == exec_inputs[div_idx]
            ):
                div_idx += 1

            if div_idx < len(executed[lp]):
                rollbacks += 1
                changed = True
                rolled = executed[lp][div_idx:]
                executed[lp] = executed[lp][:div_idx]
                dst = (lp + 1) % 3
                for _t_a, t_dep, job_out, _fa in rolled:
                    if t_dep <= T_END:
                        in_events[dst].append((t_dep, job_out, -1))
                        anti_messages += 1

            while len(executed[lp]) < len(pos_inputs):
                t_arr, job = pos_inputs[len(executed[lp])]
                prev_free = executed[lp][-1][3] if executed[lp] else 0.0
                t_dep = max(t_arr, prev_free) + SERVICE[lp]
                executed[lp].append((t_arr, t_dep, job, t_dep))
                speculative_executions += 1
                changed = True
                dst = (lp + 1) % 3
                if t_dep <= T_END:
                    in_events[dst].append((t_dep, job, +1))
        if not changed:
            break

    committed = sorted(
        (rec[0], rec[1], lp, rec[2])
        for lp in range(3)
        for rec in executed[lp]
    )
    return {
        "committed_count": len(committed),
        "committed": committed,
        "speculative_executions": speculative_executions,
        "rollbacks": rollbacks,
        "anti_messages": anti_messages,
        "gvt_final": T_END,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    oracle = run_sequential_oracle()
    cmb_no_null = run_cmb(with_null_messages=False)
    cmb_with_null = run_cmb(with_null_messages=True)
    time_warp = run_time_warp()

    checks = {
        "oracle_nonempty": len(oracle) >= 15,
        "cmb_without_null_deadlocks": cmb_no_null["deadlocked"],
        "cmb_with_null_matches_oracle": cmb_with_null["committed"] == oracle,
        "cmb_uses_null_messages": cmb_with_null["null_messages_sent"] > 0,
        "time_warp_triggers_rollbacks_and_anti_msgs": (
            time_warp["rollbacks"] > 0 and time_warp["anti_messages"] > 0
        ),
        "time_warp_matches_oracle_exactly": time_warp["committed"] == oracle,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me10_pdes_synchronization",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "metrics": {
            "oracle_committed_events": len(oracle),
            "cmb_no_null_committed": cmb_no_null["committed_count"],
            "cmb_with_null_committed": cmb_with_null["committed_count"],
            "cmb_null_messages_sent": cmb_with_null["null_messages_sent"],
            "time_warp_speculative_executions": time_warp["speculative_executions"],
            "time_warp_rollbacks": time_warp["rollbacks"],
            "time_warp_anti_messages": time_warp["anti_messages"],
            "time_warp_gvt_final": time_warp["gvt_final"],
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
