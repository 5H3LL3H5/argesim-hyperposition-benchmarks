"""Blind textbook reconstruction for III_3: HyperTime DES kernel & C09 coupling."""

from __future__ import annotations

from dataclasses import dataclass, field
import heapq
import math
from typing import Any, Callable


@dataclass(order=False)
class DESQueueItem:
    """Queue item ordered by (t, m, prio, seq, event) (alg:III_3_hypertime_des)."""

    t: float
    m: int
    prio: int
    seq: int
    event: Any = field(compare=False)
    handler: Callable[[DESQueueItem], None] = field(compare=False)

    def __lt__(self, other: DESQueueItem) -> bool:
        return (self.t, self.m, self.prio, self.seq) < (
            other.t,
            other.m,
            other.prio,
            other.seq,
        )


class HyperTimeDESKernel:
    """Deterministic HyperTime DES kernel with explicit priority tie-breaking."""

    def __init__(self) -> None:
        self._heap: list[DESQueueItem] = []
        self._seq: int = 0
        self.trace: list[tuple[float, int, int, Any]] = []

    def schedule_physical(
        self, t_curr: float, dt: float, prio: int, event: Any, handler: Callable[[DESQueueItem], None]
    ) -> None:
        if dt <= 0.0:
            raise ValueError("Physical delay dt must be > 0 (resets m to 0)")
        item = DESQueueItem(t_curr + dt, 0, prio, self._seq, event, handler)
        self._seq += 1
        heapq.heappush(self._heap, item)

    def schedule_derived(
        self, t_curr: float, m_curr: int, prio: int, event: Any, handler: Callable[[DESQueueItem], None]
    ) -> None:
        item = DESQueueItem(t_curr, m_curr + 1, prio, self._seq, event, handler)
        self._seq += 1
        heapq.heappush(self._heap, item)

    def schedule_initial(
        self, t: float, m: int, prio: int, event: Any, handler: Callable[[DESQueueItem], None]
    ) -> None:
        item = DESQueueItem(t, m, prio, self._seq, event, handler)
        self._seq += 1
        heapq.heappush(self._heap, item)

    def run(self, t_end: float, *, max_events: int = 100_000) -> list[tuple[float, int, int, Any]]:
        count = 0
        while self._heap:
            top = self._heap[0]
            if top.t > t_end + 1e-14:
                break
            if count >= max_events:
                raise RuntimeError("max_events exceeded in HyperTimeDESKernel")
            item = heapq.heappop(self._heap)
            self.trace.append((item.t, item.m, item.prio, item.event))
            item.handler(item)
            count += 1
        return self.trace


def simulate_c09_hybrid_zoh(
    *,
    delta_h0: float,
    alpha: float = 0.05,
    gamma: float = 2.0,
    t_ab: float = 5.0,
    t_end: float = 100.0,
) -> list[tuple[float, float]]:
    """Hybrid C09 tank ZOH sampling coupled with HyperTimeDESKernel (satz:III_3_c09_sampling)."""
    if t_ab <= 0.0 or alpha <= 0.0:
        raise ValueError("Require t_ab > 0 and alpha > 0")
    kernel = HyperTimeDESKernel()
    state = {"dh": float(delta_h0)}
    samples: list[tuple[float, float]] = [(0.0, state["dh"])]
    decay = math.exp(-alpha * t_ab)
    step_factor = decay - gamma * (1.0 - decay)

    def sample_handler(item: DESQueueItem) -> None:
        # Exact continuous integration over [t_k, t_k + T_ab) with ZOH input
        state["dh"] = step_factor * state["dh"]
        t_next = item.t + t_ab
        samples.append((t_next, state["dh"]))
        if t_next < t_end - 1e-12:
            kernel.schedule_physical(item.t, t_ab, 0, "sample", sample_handler)

    if t_ab <= t_end:
        kernel.schedule_initial(0.0, 0, 0, "sample", sample_handler)
        kernel.run(t_end - t_ab + 1e-12)
    return samples
