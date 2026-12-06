"""Blind textbook reconstruction for II_9: D-ary heap, CalendarQueue, LadderQueue."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import heapq
import math
from typing import Any


@dataclass(frozen=True, order=True)
class HyperTimeKey:
    """Deterministic event ordering key (HyperTime, priority, sequence) (eq:II_9_sort_key)."""

    macro: Fraction
    micro: int
    priority: int
    seq: int


@dataclass
class CalendarNode:
    """Mutable entry stored in event calendars."""

    handle_id: int
    macro: Fraction
    micro: int
    priority: int
    seq: int
    payload: Any
    cancelled: bool = False

    @property
    def sort_key(self) -> tuple[Fraction, int, int, int]:
        return (self.macro, self.micro, self.priority, self.seq)

    def __lt__(self, other: CalendarNode) -> bool:
        return self.sort_key < other.sort_key


class IntrusiveDaryHeap:
    """Intrusive d-ary min-heap supporting O(log_d N) in-place reschedule (alg:II_9_dary)."""

    def __init__(self, arity: int = 4) -> None:
        if arity < 2:
            raise ValueError("Heap arity d must be >= 2")
        self.d = arity
        self.heap: list[int] = []
        self.pos: dict[int, int] = {}
        self.nodes: dict[int, CalendarNode] = {}
        self._next_handle = 0
        self._seq = 0

    def _key(self, idx: int) -> tuple[Fraction, int, int, int]:
        return self.nodes[self.heap[idx]].sort_key

    def _swap(self, i: int, j: int) -> None:
        hi, hj = self.heap[i], self.heap[j]
        self.heap[i], self.heap[j] = hj, hi
        self.pos[hi] = j
        self.pos[hj] = i

    def _sift_up(self, idx: int) -> None:
        i = idx
        while i > 0:
            parent = (i - 1) // self.d
            if self._key(i) < self._key(parent):
                self._swap(i, parent)
                i = parent
            else:
                break

    def _sift_down(self, idx: int) -> None:
        i = idx
        n = len(self.heap)
        while True:
            c0 = self.d * i + 1
            if c0 >= n:
                break
            c_end = min(n, c0 + self.d)
            best_c = c0
            best_k = self._key(c0)
            for c in range(c0 + 1, c_end):
                ck = self._key(c)
                if ck < best_k:
                    best_k = ck
                    best_c = c
            if best_k < self._key(i):
                self._swap(i, best_c)
                i = best_c
            else:
                break

    def push(
        self, macro: Fraction | int | float, micro: int, priority: int, payload: Any
    ) -> int:
        hid = self._next_handle
        self._next_handle += 1
        node = CalendarNode(
            handle_id=hid,
            macro=Fraction(macro),
            micro=micro,
            priority=priority,
            seq=self._seq,
            payload=payload,
        )
        self._seq += 1
        self.nodes[hid] = node
        idx = len(self.heap)
        self.heap.append(hid)
        self.pos[hid] = idx
        self._sift_up(idx)
        return hid

    def reschedule(
        self, handle_id: int, macro_new: Fraction | int | float, micro_new: int, prio_new: int
    ) -> None:
        if handle_id not in self.pos:
            raise KeyError(f"Invalid handle {handle_id} for reschedule")
        node = self.nodes[handle_id]
        node.macro = Fraction(macro_new)
        node.micro = micro_new
        node.priority = prio_new
        node.seq = self._seq
        self._seq += 1
        idx = self.pos[handle_id]
        self._sift_up(idx)
        self._sift_down(self.pos[handle_id])

    def cancel(self, handle_id: int) -> None:
        if handle_id not in self.pos:
            return
        idx = self.pos.pop(handle_id)
        last = self.heap.pop()
        if idx < len(self.heap):
            self.heap[idx] = last
            self.pos[last] = idx
            self._sift_up(idx)
            self._sift_down(self.pos[last])
        del self.nodes[handle_id]

    def pop(self) -> CalendarNode:
        if not self.heap:
            raise IndexError("Pop from empty IntrusiveDaryHeap")
        top_id = self.heap[0]
        node = self.nodes.pop(top_id)
        del self.pos[top_id]
        last = self.heap.pop()
        if self.heap:
            self.heap[0] = last
            self.pos[last] = 0
            self._sift_down(0)
        return node

    def __len__(self) -> int:
        return len(self.heap)


class CalendarQueue:
    """Bucketed CalendarQueue with 25-sample width estimation & resize (alg:II_9_calendar_resize)."""

    def __init__(self, nbuckets_min: int = 8, nbuckets_max: int = 4096) -> None:
        self.nbuckets_min = nbuckets_min
        self.nbuckets_max = nbuckets_max
        self.nbuckets = nbuckets_min
        self.width = 1.0
        self.buckets: list[list[CalendarNode]] = [[] for _ in range(self.nbuckets)]
        self.cur_epoch = 0
        self.active_count = 0
        self._seq = 0
        self._nodes: dict[int, CalendarNode] = {}
        self._next_id = 0

    def _bucket_epoch(self, macro: Fraction, width: float) -> int:
        return int(math.floor(float(macro) / width))

    def _resize(self, new_nbuckets: int) -> None:
        active = [n for b in self.buckets for n in b if not n.cancelled]
        new_b = max(self.nbuckets_min, min(self.nbuckets_max, new_nbuckets))
        if not active:
            self.nbuckets = new_b
            self.buckets = [[] for _ in range(self.nbuckets)]
            self.width = 1.0
            self.cur_epoch = 0
            return

        active.sort(key=lambda n: n.sort_key)
        m = min(len(active), 25)
        sample_times = [float(active[k].macro) for k in range(m)]
        diffs = [
            sample_times[k + 1] - sample_times[k]
            for k in range(m - 1)
            if sample_times[k + 1] > sample_times[k]
        ]
        if diffs:
            mean_d = sum(diffs) / len(diffs)
            filtered = [d for d in diffs if d <= 3.0 * mean_d]
            new_width = (sum(filtered) / len(filtered)) if filtered else mean_d
        else:
            new_width = 1.0
        if new_width <= 0.0:
            new_width = 1.0

        self.nbuckets = new_b
        self.width = new_width
        self.buckets = [[] for _ in range(self.nbuckets)]
        epochs: list[int] = []
        for node in active:
            ep = self._bucket_epoch(node.macro, self.width)
            epochs.append(ep)
            heapq.heappush(self.buckets[ep % self.nbuckets], node)
        self.cur_epoch = min(epochs)

    def push(
        self, macro: Fraction | int | float, micro: int, priority: int, payload: Any
    ) -> int:
        hid = self._next_id
        self._next_id += 1
        node = CalendarNode(hid, Fraction(macro), micro, priority, self._seq, payload)
        self._seq += 1
        self._nodes[hid] = node
        ep = self._bucket_epoch(node.macro, self.width)
        if self.active_count == 0:
            self.cur_epoch = ep
        else:
            self.cur_epoch = min(self.cur_epoch, ep)
        heapq.heappush(self.buckets[ep % self.nbuckets], node)
        self.active_count += 1
        if self.active_count > 2 * self.nbuckets and self.nbuckets < self.nbuckets_max:
            self._resize(2 * self.nbuckets)
        return hid

    def cancel(self, handle_id: int) -> None:
        node = self._nodes.get(handle_id)
        if node is not None and not node.cancelled:
            node.cancelled = True
            self.active_count -= 1

    def pop(self) -> CalendarNode:
        if self.active_count == 0:
            raise IndexError("Pop from empty CalendarQueue")
        while True:
            # Scan one full revolution at current epoch
            best_idx = -1
            best_node: CalendarNode | None = None
            for offset in range(self.nbuckets):
                ep = self.cur_epoch + offset
                b = self.buckets[ep % self.nbuckets]
                while b and b[0].cancelled:
                    heapq.heappop(b)
                if b and self._bucket_epoch(b[0].macro, self.width) == ep:
                    cand = b[0]
                    if best_node is None or cand < best_node:
                        best_node = cand
                        best_idx = ep % self.nbuckets
                        self.cur_epoch = ep
                        break
            if best_node is not None:
                heapq.heappop(self.buckets[best_idx])
                self.active_count -= 1
                if self.active_count < self.nbuckets // 2 and self.nbuckets > self.nbuckets_min:
                    self._resize(self.nbuckets // 2)
                return best_node
            # Advance epoch directly to minimum active entry
            min_ep = min(
                self._bucket_epoch(n.macro, self.width)
                for b in self.buckets
                for n in b
                if not n.cancelled
            )
            self.cur_epoch = min_ep

    def __len__(self) -> int:
        return self.active_count


@dataclass
class _Rung:
    start: float
    width: float
    nbuckets: int
    buckets: list[list[CalendarNode]]
    cur: int = 0

    @property
    def end(self) -> float:
        return self.start + self.nbuckets * self.width


class LadderQueue:
    """Three-tier LadderQueue (Top, Rungs, Bottom) (alg:II_9_ladder_rung)."""

    def __init__(
        self, threshold: int = 16, max_rungs: int = 8, nbuckets_max: int = 1024
    ) -> None:
        self.threshold = threshold
        self.max_rungs = max_rungs
        self.nbuckets_max = nbuckets_max
        self.top: list[CalendarNode] = []
        self.top_start = math.inf
        self.rungs: list[_Rung] = []
        self.bottom: list[CalendarNode] = []
        self._seq = 0
        self._nodes: dict[int, CalendarNode] = {}
        self._next_id = 0
        self.active_count = 0

    def _make_rung(self, items: list[CalendarNode], hi_bound: float | None = None) -> _Rung:
        lo = min(float(n.macro) for n in items)
        hi_items = max(float(n.macro) for n in items)
        hi = max(hi_items, hi_bound) if hi_bound is not None else hi_items
        nb = max(4, min(self.nbuckets_max, len(items)))
        width = (hi - lo) / (nb - 1) if hi > lo else 1.0
        if width <= 0.0:
            width = 1.0
        buckets: list[list[CalendarNode]] = [[] for _ in range(nb)]
        for n in items:
            idx = min(nb - 1, max(0, int((float(n.macro) - lo) / width)))
            buckets[idx].append(n)
        return _Rung(start=lo, width=width, nbuckets=nb, buckets=buckets, cur=0)

    def _split_bottom_to_rung(self) -> None:
        live = [n for n in self.bottom if not n.cancelled]
        self.bottom = []
        if not live:
            return
        if len(live) <= self.threshold or len(self.rungs) >= self.max_rungs:
            self.bottom = live
            heapq.heapify(self.bottom)
            return
        hi_bound = self.rungs[-1].start if self.rungs else None
        rung = self._make_rung(live, hi_bound=hi_bound)
        if not self.rungs:
            self.top_start = rung.end
        self.rungs.append(rung)
        self._refill_bottom()

    def _refill_bottom(self) -> None:
        while self.rungs:
            rung = self.rungs[-1]
            while rung.cur < rung.nbuckets:
                bucket = [n for n in rung.buckets[rung.cur] if not n.cancelled]
                rung.buckets[rung.cur] = []
                rung_cur_end = rung.start + (rung.cur + 1) * rung.width
                rung.cur += 1
                if not bucket:
                    continue
                if len(bucket) <= self.threshold or len(self.rungs) >= self.max_rungs:
                    self.bottom = bucket
                    heapq.heapify(self.bottom)
                    return
                sub = self._make_rung(bucket, hi_bound=rung_cur_end)
                self.rungs.append(sub)
                break
            else:
                self.rungs.pop()

        # Promote from Top when Rungs exhausted
        live_top = [n for n in self.top if not n.cancelled]
        self.top = []
        if not live_top:
            self.top_start = math.inf
            return
        if len(live_top) <= self.threshold:
            self.bottom = live_top
            heapq.heapify(self.bottom)
            self.top_start = math.inf
        else:
            rung = self._make_rung(live_top)
            self.top_start = rung.end
            self.rungs.append(rung)
            self._refill_bottom()

    def push(
        self, macro: Fraction | int | float, micro: int, priority: int, payload: Any
    ) -> int:
        hid = self._next_id
        self._next_id += 1
        node = CalendarNode(hid, Fraction(macro), micro, priority, self._seq, payload)
        self._seq += 1
        self._nodes[hid] = node
        self.active_count += 1
        t_val = float(node.macro)

        if t_val >= self.top_start:
            self.top.append(node)
            return hid

        for rung in self.rungs:
            if t_val >= rung.start:
                b_idx = int((t_val - rung.start) / rung.width)
                if rung.cur <= b_idx < rung.nbuckets:
                    rung.buckets[b_idx].append(node)
                    return hid
                if b_idx >= rung.nbuckets:
                    # Clamp to final bucket of enclosing rung if within its span
                    rung.buckets[rung.nbuckets - 1].append(node)
                    return hid

        heapq.heappush(self.bottom, node)
        if len(self.bottom) >= 2 * self.threshold:
            self._split_bottom_to_rung()
        return hid

    def cancel(self, handle_id: int) -> None:
        node = self._nodes.get(handle_id)
        if node is not None and not node.cancelled:
            node.cancelled = True
            self.active_count -= 1

    def pop(self) -> CalendarNode:
        if self.active_count == 0:
            raise IndexError("Pop from empty LadderQueue")
        while True:
            while self.bottom and self.bottom[0].cancelled:
                heapq.heappop(self.bottom)
            if self.bottom:
                node = heapq.heappop(self.bottom)
                self.active_count -= 1
                return node
            self._refill_bottom()

    def __len__(self) -> int:
        return self.active_count
