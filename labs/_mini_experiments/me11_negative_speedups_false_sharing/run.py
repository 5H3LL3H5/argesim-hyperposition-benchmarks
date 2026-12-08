"""Mini-experiment me11: Negative speedups, granularity limits, and false sharing."""

from __future__ import annotations

import argparse
import json
import threading
import time
from typing import Any


def amdahl_with_overhead(p: int, w: float, f: float = 0.9, alpha: float = 200.0) -> float:
    return 1.0 / ((1.0 - f) + f / p + (alpha * p) / w)


def simulate_mesi_cache(
    num_cores: int, increments_per_core: int, stride_int64: int
) -> dict[str, Any]:
    """Deterministic MESI coherence simulator with 64B cache lines (8 x int64)."""
    counters = [0] * (num_cores * stride_int64)
    line_owner: dict[int, int] = {}
    invalidations = 0

    for _ in range(increments_per_core):
        for core in range(num_cores):
            idx = core * stride_int64
            line_id = idx // 8  # 64B line = 8 int64 words
            prev_owner = line_owner.get(line_id)
            if prev_owner is not None and prev_owner != core:
                invalidations += 1
            line_owner[line_id] = core
            counters[idx] += 1

    total_sum = sum(counters[c * stride_int64] for c in range(num_cores))
    return {
        "stride_int64": stride_int64,
        "total_accesses": num_cores * increments_per_core,
        "invalidations": invalidations,
        "total_sum": total_sum,
    }


def benchmark_lock_contention(n_ops: int = 8000) -> dict[str, float]:
    """Measure observed speedup from fine-grained synchronization vs sequential."""
    t_seq_0 = time.perf_counter()
    acc_seq = 0
    for i in range(n_ops):
        acc_seq += (i & 7) + 1
    t_seq = max(1e-9, time.perf_counter() - t_seq_0)

    lock = threading.Lock()
    acc_par = 0
    half = n_ops // 2

    def worker(start: int, end: int) -> None:
        nonlocal acc_par
        for i in range(start, end):
            with lock:
                acc_par += (i & 7) + 1

    t_par_0 = time.perf_counter()
    t1 = threading.Thread(target=worker, args=(0, half))
    t2 = threading.Thread(target=worker, args=(half, n_ops))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    t_par = max(1e-9, time.perf_counter() - t_par_0)

    return {
        "seq_sum": float(acc_seq),
        "par_sum": float(acc_par),
        "t_seq_s": t_seq,
        "t_par_locked_s": t_par,
        "measured_speedup": t_seq / t_par,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    p = 4
    f = 0.9
    alpha = 200.0
    w_crit = (alpha * p) / (f * (1.0 - 1.0 / p))
    sweep = {
        f"W={w}": amdahl_with_overhead(p, float(w), f=f, alpha=alpha)
        for w in (100, 1000, 10000, 100000)
    }

    mesi_unpadded = simulate_mesi_cache(num_cores=4, increments_per_core=2000, stride_int64=1)
    mesi_padded = simulate_mesi_cache(num_cores=4, increments_per_core=2000, stride_int64=8)
    lock_bench = benchmark_lock_contention(n_ops=8000)

    checks = {
        "analytical_w_crit_matches": abs(w_crit - (800.0 / 0.675)) < 1e-9,
        "negative_speedup_below_w_crit": sweep["W=100"] < 1.0 and sweep["W=1000"] < 1.0,
        "positive_speedup_above_w_crit": sweep["W=10000"] > 1.0 and sweep["W=100000"] > 2.5,
        "lock_bench_exact_sum": lock_bench["seq_sum"] == lock_bench["par_sum"],
        "false_sharing_heavy_invalidations": mesi_unpadded["invalidations"] >= 6000,
        "padded_64b_zero_false_sharing": mesi_padded["invalidations"] == 0,
        "mesi_sums_identical": mesi_unpadded["total_sum"] == mesi_padded["total_sum"] == 8000,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me11_negative_speedups_false_sharing",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "analytical_w_crit": w_crit,
        "speedup_sweep_p4": sweep,
        "mesi_unpadded_stride1": mesi_unpadded,
        "mesi_padded_stride8": mesi_padded,
        "fine_grained_lock_benchmark": lock_bench,
        "observations": {
            "fine_grained_lock_negative_speedup": lock_bench["measured_speedup"] < 0.8,
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
