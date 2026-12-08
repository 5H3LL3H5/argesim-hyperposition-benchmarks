"""Mini-experiment me09: Event calendar complexity and causality."""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from typing import Any


class LinearListQueue:
    def __init__(self) -> None:
        self.items: list[tuple[float, int]] = []
        self.comparisons = 0

    def push(self, key: tuple[float, int]) -> None:
        self.items.append(key)

    def pop_min(self) -> tuple[float, int]:
        best_idx = 0
        best_val = self.items[0]
        for idx in range(1, len(self.items)):
            self.comparisons += 1
            if self.items[idx] < best_val:
                best_val = self.items[idx]
                best_idx = idx
        self.items[best_idx] = self.items[-1]
        self.items.pop()
        return best_val


class BinaryMinHeap:
    def __init__(self) -> None:
        self.heap: list[tuple[float, int]] = []
        self.comparisons = 0

    def push(self, key: tuple[float, int]) -> None:
        self.heap.append(key)
        idx = len(self.heap) - 1
        while idx > 0:
            parent = (idx - 1) >> 1
            self.comparisons += 1
            if self.heap[idx] < self.heap[parent]:
                self.heap[idx], self.heap[parent] = self.heap[parent], self.heap[idx]
                idx = parent
            else:
                break

    def pop_min(self) -> tuple[float, int]:
        top = self.heap[0]
        last = self.heap.pop()
        if self.heap:
            self.heap[0] = last
            idx = 0
            n = len(self.heap)
            while True:
                left = (idx << 1) + 1
                right = left + 1
                if left >= n:
                    break
                smallest = left
                if right < n:
                    self.comparisons += 1
                    if self.heap[right] < self.heap[left]:
                        smallest = right
                self.comparisons += 1
                if self.heap[smallest] < self.heap[idx]:
                    self.heap[idx], self.heap[smallest] = (
                        self.heap[smallest],
                        self.heap[idx],
                    )
                    idx = smallest
                else:
                    break
        return top


class CalendarQueue:
    """Multi-bucket calendar queue with O(1) amortized ops for uniform hold times."""

    def __init__(self, num_buckets: int, bucket_width: float) -> None:
        self.num_buckets = max(16, num_buckets)
        self.bucket_width = bucket_width
        self.buckets: list[list[tuple[float, int]]] = [
            [] for _ in range(self.num_buckets)
        ]
        self.count = 0
        self.cur_bucket = 0
        self.bucket_top = bucket_width
        self.comparisons = 0

    def push(self, key: tuple[float, int]) -> None:
        b = int(key[0] / self.bucket_width) % self.num_buckets
        bucket = self.buckets[b]
        # Insert sorted by key within bucket
        pos = len(bucket)
        while pos > 0:
            self.comparisons += 1
            if key < bucket[pos - 1]:
                pos -= 1
            else:
                break
        bucket.insert(pos, key)
        self.count += 1

    def pop_min(self) -> tuple[float, int]:
        while True:
            bucket = self.buckets[self.cur_bucket]
            if bucket:
                self.comparisons += 1
                if bucket[0][0] < self.bucket_top:
                    self.count -= 1
                    return bucket.pop(0)
            self.cur_bucket = (self.cur_bucket + 1) % self.num_buckets
            self.bucket_top += self.bucket_width


class PartitionedCalendar:
    """Deterministic partitioned event calendar with cancellation & causality check."""

    def __init__(self, owners: list[int]) -> None:
        self.owners = owners
        self.pending: dict[int, tuple[float, int]] = {}
        self.last_time: tuple[float, int] | None = None

    def schedule(self, node: int, timestamp: tuple[float, int]) -> None:
        if self.last_time is not None and timestamp < self.last_time:
            raise ValueError(f"Retrograde event {timestamp} < {self.last_time}")
        self.pending[node] = timestamp

    def cancel(self, node: int) -> None:
        self.pending.pop(node, None)

    def pop_next_bag(self) -> tuple[tuple[float, int], tuple[int, ...]] | None:
        if not self.pending:
            return None
        t_min = min(self.pending.values())
        self.last_time = t_min
        nodes = tuple(
            sorted(n for n, ts in self.pending.items() if ts == t_min)
        )
        for n in nodes:
            del self.pending[n]
        return t_min, nodes


def run_hold_benchmark(n_events: int, ops: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    init_keys = [(rng.random(), i) for i in range(n_events)]
    deltas = [rng.random() for _ in range(ops)]

    lin = LinearListQueue()
    heap = BinaryMinHeap()
    cal = CalendarQueue(num_buckets=n_events, bucket_width=1.0 / n_events)

    for k in init_keys:
        lin.push(k)
        heap.push(k)
        cal.push(k)
    lin.comparisons = 0
    heap.comparisons = 0
    cal.comparisons = 0

    sums = [0.0, 0.0, 0.0]
    trace_mismatch = 0
    for step, dt in enumerate(deltas):
        t1, nid1 = lin.pop_min()
        lin.push((t1 + dt, n_events + step))
        sums[0] += t1

        t2, nid2 = heap.pop_min()
        heap.push((t2 + dt, n_events + step))
        sums[1] += t2

        t3, nid3 = cal.pop_min()
        cal.push((t3 + dt, n_events + step))
        sums[2] += t3
        if (t1, nid1) != (t2, nid2) or (t1, nid1) != (t3, nid3):
            trace_mismatch += 1

    return {
        "n": n_events,
        "linear_cmp_per_op": lin.comparisons / ops,
        "heap_cmp_per_op": heap.comparisons / ops,
        "calendar_cmp_per_op": cal.comparisons / ops,
        "trace_mismatch": trace_mismatch,
        "timestamp_sum_difference": max(abs(sums[1] - sums[0]), abs(sums[2] - sums[0])),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    sizes = [100, 200, 400, 800, 1600]
    bench = [run_hold_benchmark(n, ops=400, seed=args.seed) for n in sizes]

    lin_slope = math.log2(
        bench[-1]["linear_cmp_per_op"] / bench[0]["linear_cmp_per_op"]
    ) / math.log2(sizes[-1] / sizes[0])
    cal_ratio = bench[-1]["calendar_cmp_per_op"] / max(
        1e-9, bench[0]["calendar_cmp_per_op"]
    )
    max_trace_mismatch = max(row["trace_mismatch"] for row in bench)

    # PartitionedCalendar causality check
    pcal = PartitionedCalendar(owners=[0, 1, 0])
    pcal.schedule(0, (1.0, 0))
    pcal.schedule(1, (1.0, 0))
    pcal.schedule(2, (0.5, 0))
    pcal.cancel(2)
    bag1 = pcal.pop_next_bag()
    pcal.schedule(2, (1.0, 1))
    bag2 = pcal.pop_next_bag()
    bag3 = pcal.pop_next_bag()
    retrograde_rejected = False
    try:
        pcal.schedule(0, (1.0, 0))
    except ValueError:
        retrograde_rejected = True

    checks = {
        "all_queues_identical_timestamps": max_trace_mismatch == 0,
        "linear_slope_is_1": 0.99 <= lin_slope <= 1.01,
        "heap_much_faster_than_linear_at_1600": (
            bench[-1]["heap_cmp_per_op"] < 0.02 * bench[-1]["linear_cmp_per_op"]
        ),
        "calendar_amortized_o1": bench[-1]["calendar_cmp_per_op"] < 5.0 and cal_ratio < 1.5,
        "partitioned_bag1_exact": bag1 == ((1.0, 0), (0, 1)),
        "partitioned_bag2_exact": bag2 == ((1.0, 1), (2,)),
        "partitioned_empty_after": bag3 is None,
        "retrograde_event_rejected": retrograde_rejected,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me09_scheduler_complexity",
        "seed": args.seed,
        "rng_used": True,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "scaling": bench,
        "linear_loglog_slope": lin_slope,
        "calendar_1600_vs_100_ratio": cal_ratio,
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
