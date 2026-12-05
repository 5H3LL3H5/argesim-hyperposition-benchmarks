"""Blind textbook reconstruction for II_6: Deterministic HyperTime DEVS scheduler."""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
import heapq
from typing import Any, Callable


@dataclass(frozen=True, order=True)
class HyperTime:
    """Superdense HyperTime (macro rational Fraction, microstep int) (def:II_6_hypertime)."""

    macro: Fraction
    micro: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.macro, Fraction):
            object.__setattr__(self, "macro", Fraction(self.macro))
        if self.macro < 0 or self.micro < 0:
            raise ValueError("HyperTime components must be non-negative")

    def after_epsilon(self, steps: int = 1) -> HyperTime:
        if steps < 1:
            raise ValueError("after_epsilon requires steps >= 1")
        return HyperTime(self.macro, self.micro + steps)

    def after_finite(self, delta: Fraction | int | float) -> HyperTime:
        d = Fraction(delta)
        if d <= 0:
            raise ValueError("after_finite requires delta > 0")
        return HyperTime(self.macro + d, 0)


@dataclass(order=False)
class ScheduledEntry:
    """Min-heap entry with deterministic key (HyperTime, priority, seq)."""

    t: HyperTime
    priority: int
    seq: int
    fn: Callable[[], None]
    cancelled: bool = False

    def __lt__(self, other: ScheduledEntry) -> bool:
        return (self.t, self.priority, self.seq) < (other.t, other.priority, other.seq)


class HyperTimeScheduler:
    """Deterministic min-heap event scheduler (alg:II_6_devs_scheduler)."""

    def __init__(self, t_init: HyperTime | None = None) -> None:
        self.t_current: HyperTime = t_init or HyperTime(Fraction(0), 0)
        self._heap: list[ScheduledEntry] = []
        self._seq: int = 0
        self.processed_count: int = 0

    def schedule_at(
        self, t: HyperTime, priority: int, fn: Callable[[], None]
    ) -> ScheduledEntry:
        if t < self.t_current:
            raise ValueError(f"Cannot schedule event in the past: {t} < {self.t_current}")
        entry = ScheduledEntry(t=t, priority=priority, seq=self._seq, fn=fn)
        self._seq += 1
        heapq.heappush(self._heap, entry)
        return entry

    def cancel(self, entry: ScheduledEntry | None) -> None:
        if entry is not None:
            entry.cancelled = True

    def run(self, t_end: Fraction | int, *, max_events: int = 100_000) -> int:
        t_limit = Fraction(t_end)
        while self._heap:
            while self._heap and self._heap[0].cancelled:
                heapq.heappop(self._heap)
            if not self._heap or self._heap[0].t.macro > t_limit:
                break
            if self.processed_count >= max_events:
                raise RuntimeError("max_events exceeded in HyperTimeScheduler")
            entry = heapq.heappop(self._heap)
            self.t_current = entry.t
            entry.fn()
            self.processed_count += 1
        if self.t_current.macro < t_limit:
            self.t_current = HyperTime(t_limit, 0)
        return self.processed_count


@dataclass
class AtomicPDEVS:
    """Atomic Parallel-DEVS component (def:II_6_atomic_devs)."""

    comp_id: str
    state: Any
    ta_fn: Callable[[Any], Fraction | None]  # None represents +infinity
    lambda_fn: Callable[[Any], list[Any]]
    delta_int_fn: Callable[[Any], Any]
    delta_ext_fn: Callable[[Any, Fraction, list[Any]], Any]
    delta_con_fn: Callable[[Any, list[Any]], Any]
    t_last: HyperTime = field(default_factory=lambda: HyperTime(Fraction(0), 0))
    next_entry: ScheduledEntry | None = None


class CoupledPDEVSCoordinator:
    """Coupled Parallel-DEVS coordinator executing Phase 1 & Phase 2 (alg:II_6_devs_scheduler)."""

    def __init__(
        self,
        components: dict[str, AtomicPDEVS],
        ic: list[tuple[str, str]],
    ) -> None:
        self.components = components
        self.ic = ic
        self.scheduler = HyperTimeScheduler()
        self.external_outputs: list[tuple[HyperTime, str, list[Any]]] = []
        self._init_schedule()

    def _schedule_component(self, comp_id: str, t_now: HyperTime) -> None:
        comp = self.components[comp_id]
        self.scheduler.cancel(comp.next_entry)
        ta = comp.ta_fn(comp.state)
        if ta is None:
            comp.next_entry = None
            return
        if ta == 0:
            t_next = t_now.after_epsilon(1)
        else:
            t_next = t_now.after_finite(ta)
        comp.next_entry = self.scheduler.schedule_at(
            t_next, 0, lambda cid=comp_id: self._step_at_time(cid)
        )

    def _init_schedule(self) -> None:
        for cid in sorted(self.components):
            self._schedule_component(cid, self.scheduler.t_current)

    def _step_at_time(self, _trigger_id: str) -> None:
        t_act = self.scheduler.t_current
        due_ids = [
            cid
            for cid, comp in sorted(self.components.items())
            if comp.next_entry is not None
            and not comp.next_entry.cancelled
            and comp.next_entry.t == t_act
        ]
        # Also drain any other heap items scheduled at the exact same t_act
        while self.scheduler._heap:
            top = self.scheduler._heap[0]
            if top.cancelled:
                heapq.heappop(self.scheduler._heap)
                continue
            if top.t == t_act:
                heapq.heappop(self.scheduler._heap)
            else:
                break

        # Phase 1: Outputs & IC routing from pre-transition states
        input_bags: dict[str, list[Any]] = {}
        for cid in due_ids:
            out_bag = self.components[cid].lambda_fn(self.components[cid].state)
            if out_bag:
                self.external_outputs.append((t_act, cid, list(out_bag)))
                for src, dst in self.ic:
                    if src == cid:
                        input_bags.setdefault(dst, []).extend(out_bag)

        # Phase 2: Transitions (delta_int, delta_con, delta_ext) and rescheduling
        affected = sorted(set(due_ids) | set(input_bags))
        for cid in affected:
            comp = self.components[cid]
            in_bag = input_bags.get(cid, [])
            if cid in due_ids and not in_bag:
                comp.state = comp.delta_int_fn(comp.state)
            elif cid in due_ids and in_bag:
                comp.state = comp.delta_con_fn(comp.state, in_bag)
            else:
                elapsed = t_act.macro - comp.t_last.macro
                comp.state = comp.delta_ext_fn(comp.state, elapsed, in_bag)
            comp.t_last = t_act
            self._schedule_component(cid, t_act)

    def run(self, t_end: Fraction | int) -> int:
        return self.scheduler.run(t_end)
