"""Discrete-event calendar architectures for NSA-DEVS (Band II, II.9).

All calendars implement a unified ``EventCalendar`` interface using pure Python
stdlib data structures and preserve exact deterministic ordering by
``(HyperTime, priority, sequence)`` as well as idempotent cancellation.
"""

from __future__ import annotations

import heapq
import math
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from fractions import Fraction
from sys import float_info

from .hypertime import HyperTime, Scalar, _as_fraction


def _macro_float(macro: Fraction) -> float:
    """Project macro times monotonically onto the finite floats for bucketing."""

    try:
        value = float(macro)
    except OverflowError:
        pass
    else:
        if math.isfinite(value):
            return value
    # A smaller sentinel can put an overflowed time before a finite one.
    return -float_info.max if macro < 0 else float_info.max


@dataclass
class CalendarTelemetry:
    """Operation counters shared across all EventCalendar implementations."""

    pushes: int = 0
    pops: int = 0
    cancels: int = 0
    reschedules: int = 0
    resizes: int = 0
    stale_skips: int = 0
    max_depth: int = 0

    def snapshot(self) -> dict[str, int]:
        return {
            "pushes": self.pushes,
            "pops": self.pops,
            "cancels": self.cancels,
            "reschedules": self.reschedules,
            "resizes": self.resizes,
            "stale_skips": self.stale_skips,
            "max_depth": self.max_depth,
        }

    def reset(self) -> None:
        self.pushes = 0
        self.pops = 0
        self.cancels = 0
        self.reschedules = 0
        self.resizes = 0
        self.stale_skips = 0
        self.max_depth = 0


@dataclass(order=True)
class CalendarEntry:
    """Event handle ordered by ``(time, priority, sequence)``."""

    time: HyperTime
    priority: int = field(default=0, kw_only=True)
    sequence: int
    name: str = field(compare=False)
    handler: Callable[..., None] = field(compare=False)
    args: tuple[object, ...] = field(compare=False, default=())
    cancelled: bool = field(compare=False, default=False)
    _version: int = field(compare=False, repr=False, default=0)

    def sort_key(self) -> tuple[HyperTime, int, int]:
        return (self.time, self.priority, self.sequence)


@dataclass(order=True)
class _Slot:
    """Internal heap/bucket slot supporting versioned lazy cancellation."""

    time: HyperTime
    priority: int
    sequence: int
    version: int = field(compare=False)
    entry: CalendarEntry = field(compare=False)

    def is_live(self) -> bool:
        return not self.entry.cancelled and self.entry._version == self.version


class EventCalendar(ABC):
    """Unified discrete-event calendar interface."""

    def __init__(self) -> None:
        self.telemetry = CalendarTelemetry()
        self._sequence = 0
        self._live_count = 0

    def _next_sequence(self) -> int:
        seq = self._sequence
        self._sequence += 1
        return seq

    @staticmethod
    def _validate_inputs(
        time: HyperTime,
        name: str,
        handler: Callable[..., None],
        priority: int,
    ) -> None:
        if not isinstance(time, HyperTime):
            raise TypeError("time must be HyperTime")
        if not isinstance(name, str) or not name:
            raise ValueError("name must be a non-empty string")
        if not callable(handler):
            raise TypeError("handler must be callable")
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise TypeError("priority must be an integer")

    @staticmethod
    def _validate_priority(priority: int) -> None:
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise TypeError("priority must be an integer")

    def _record_push(self) -> None:
        self.telemetry.pushes += 1
        self._live_count += 1
        if self._live_count > self.telemetry.max_depth:
            self.telemetry.max_depth = self._live_count

    @abstractmethod
    def push(
        self,
        time: HyperTime,
        name: str,
        handler: Callable[..., None],
        *args: object,
        priority: int = 0,
    ) -> CalendarEntry:
        """Insert a new event and return its cancellation/reschedule handle."""

    @abstractmethod
    def peek(self) -> CalendarEntry | None:
        """Return the earliest live event without removing it, or None."""

    @abstractmethod
    def pop(self) -> CalendarEntry | None:
        """Remove and return the earliest live event, or None."""

    @abstractmethod
    def cancel(self, entry: CalendarEntry) -> bool:
        """Idempotently cancel an event; return True iff it was active."""

    @abstractmethod
    def reschedule(
        self,
        entry: CalendarEntry,
        new_time: HyperTime,
        *,
        priority: int | None = None,
    ) -> CalendarEntry:
        """Reschedule an active event to ``new_time`` (with optional priority)."""

    @abstractmethod
    def clear(self) -> None:
        """Remove all entries from the calendar."""

    def __len__(self) -> int:
        return self._live_count

    def is_empty(self) -> bool:
        return self._live_count == 0


class BinaryHeapCalendar(EventCalendar):
    """Standard binary min-heap calendar with lazy tombstone cancellation."""

    def __init__(self, *, compact_ratio: float = 2.0) -> None:
        super().__init__()
        if compact_ratio < 1.5:
            raise ValueError("compact_ratio must be at least 1.5")
        self._compact_ratio = compact_ratio
        self._heap: list[_Slot] = []
        self._active: dict[int, CalendarEntry] = {}

    def _skip_stale(self) -> None:
        while self._heap and not self._heap[0].is_live():
            heapq.heappop(self._heap)
            self.telemetry.stale_skips += 1

    def _maybe_compact(self) -> None:
        if len(self._heap) > max(64, int(self._compact_ratio * self._live_count) + 32):
            live_slots = [
                _Slot(
                    entry.time,
                    entry.priority,
                    entry.sequence,
                    entry._version,
                    entry,
                )
                for entry in self._active.values()
                if not entry.cancelled
            ]
            stale = len(self._heap) - len(live_slots)
            if stale > 0:
                self.telemetry.stale_skips += stale
            heapq.heapify(live_slots)
            self._heap = live_slots
            self.telemetry.resizes += 1

    def push(
        self,
        time: HyperTime,
        name: str,
        handler: Callable[..., None],
        *args: object,
        priority: int = 0,
    ) -> CalendarEntry:
        self._validate_inputs(time, name, handler, priority)
        entry = CalendarEntry(
            time=time,
            sequence=self._next_sequence(),
            name=name,
            handler=handler,
            args=args,
            priority=priority,
        )
        slot = _Slot(entry.time, entry.priority, entry.sequence, entry._version, entry)
        heapq.heappush(self._heap, slot)
        self._active[id(entry)] = entry
        self._record_push()
        return entry

    def peek(self) -> CalendarEntry | None:
        self._skip_stale()
        return self._heap[0].entry if self._heap else None

    def pop(self) -> CalendarEntry | None:
        self._skip_stale()
        if not self._heap:
            return None
        slot = heapq.heappop(self._heap)
        entry = slot.entry
        self._active.pop(id(entry), None)
        self._live_count -= 1
        self.telemetry.pops += 1
        return entry

    def cancel(self, entry: CalendarEntry) -> bool:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if entry.cancelled or id(entry) not in self._active:
            return False
        entry.cancelled = True
        self._active.pop(id(entry), None)
        self._live_count -= 1
        self.telemetry.cancels += 1
        self._maybe_compact()
        return True

    def reschedule(
        self,
        entry: CalendarEntry,
        new_time: HyperTime,
        *,
        priority: int | None = None,
    ) -> CalendarEntry:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if not isinstance(new_time, HyperTime):
            raise TypeError("new_time must be HyperTime")
        if entry.cancelled or id(entry) not in self._active:
            raise ValueError("cannot reschedule inactive or cancelled entry")
        new_prio = entry.priority if priority is None else priority
        self._validate_priority(new_prio)
        entry._version += 1
        entry.time = new_time
        entry.priority = new_prio
        entry.sequence = self._next_sequence()
        slot = _Slot(entry.time, entry.priority, entry.sequence, entry._version, entry)
        heapq.heappush(self._heap, slot)
        self.telemetry.reschedules += 1
        self._maybe_compact()
        return entry

    def clear(self) -> None:
        for entry in self._active.values():
            entry.cancelled = True
        self._heap.clear()
        self._active.clear()
        self._live_count = 0


class IndexedHeapCalendar(EventCalendar):
    """Intrusive binary min-heap with O(log N) in-place cancel and reschedule."""

    def __init__(self) -> None:
        super().__init__()
        self._heap: list[CalendarEntry] = []
        self._pos: dict[int, int] = {}

    def _swap(self, i: int, j: int) -> None:
        heap = self._heap
        ei, ej = heap[i], heap[j]
        heap[i], heap[j] = ej, ei
        self._pos[id(ej)] = i
        self._pos[id(ei)] = j

    def _sift_up(self, idx: int) -> None:
        heap = self._heap
        while idx > 0:
            parent = (idx - 1) >> 1
            if heap[idx] < heap[parent]:
                self._swap(idx, parent)
                idx = parent
            else:
                break

    def _sift_down(self, idx: int) -> None:
        heap = self._heap
        n = len(heap)
        while True:
            left = (idx << 1) + 1
            if left >= n:
                break
            smallest = left
            right = left + 1
            if right < n and heap[right] < heap[left]:
                smallest = right
            if heap[smallest] < heap[idx]:
                self._swap(idx, smallest)
                idx = smallest
            else:
                break

    def push(
        self,
        time: HyperTime,
        name: str,
        handler: Callable[..., None],
        *args: object,
        priority: int = 0,
    ) -> CalendarEntry:
        self._validate_inputs(time, name, handler, priority)
        entry = CalendarEntry(
            time=time,
            sequence=self._next_sequence(),
            name=name,
            handler=handler,
            args=args,
            priority=priority,
        )
        idx = len(self._heap)
        self._heap.append(entry)
        self._pos[id(entry)] = idx
        self._sift_up(idx)
        self._record_push()
        return entry

    def peek(self) -> CalendarEntry | None:
        return self._heap[0] if self._heap else None

    def pop(self) -> CalendarEntry | None:
        if not self._heap:
            return None
        top = self._heap[0]
        last = self._heap.pop()
        self._pos.pop(id(top), None)
        if self._heap:
            self._heap[0] = last
            self._pos[id(last)] = 0
            self._sift_down(0)
        self._live_count -= 1
        self.telemetry.pops += 1
        return top

    def cancel(self, entry: CalendarEntry) -> bool:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        idx = self._pos.pop(id(entry), None)
        if idx is None or entry.cancelled:
            return False
        entry.cancelled = True
        last = self._heap.pop()
        if idx < len(self._heap):
            self._heap[idx] = last
            self._pos[id(last)] = idx
            self._sift_up(idx)
            self._sift_down(self._pos[id(last)])
        self._live_count -= 1
        self.telemetry.cancels += 1
        return True

    def reschedule(
        self,
        entry: CalendarEntry,
        new_time: HyperTime,
        *,
        priority: int | None = None,
    ) -> CalendarEntry:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if not isinstance(new_time, HyperTime):
            raise TypeError("new_time must be HyperTime")
        idx = self._pos.get(id(entry))
        if idx is None or entry.cancelled:
            raise ValueError("cannot reschedule inactive or cancelled entry")
        new_prio = entry.priority if priority is None else priority
        self._validate_priority(new_prio)
        entry.time = new_time
        entry.priority = new_prio
        entry.sequence = self._next_sequence()
        self._sift_up(idx)
        self._sift_down(self._pos[id(entry)])
        self.telemetry.reschedules += 1
        return entry

    def clear(self) -> None:
        for entry in self._heap:
            entry.cancelled = True
        self._heap.clear()
        self._pos.clear()
        self._live_count = 0


class DaryHeapCalendar(EventCalendar):
    """Intrusive d-ary min-heap calendar (default d=4)."""

    def __init__(self, d: int = 4) -> None:
        super().__init__()
        if not isinstance(d, int) or isinstance(d, bool) or d < 2:
            raise ValueError("branching factor d must be an integer >= 2")
        self.d = d
        self._heap: list[CalendarEntry] = []
        self._pos: dict[int, int] = {}

    def _swap(self, i: int, j: int) -> None:
        heap = self._heap
        ei, ej = heap[i], heap[j]
        heap[i], heap[j] = ej, ei
        self._pos[id(ej)] = i
        self._pos[id(ei)] = j

    def _sift_up(self, idx: int) -> None:
        heap = self._heap
        d = self.d
        while idx > 0:
            parent = (idx - 1) // d
            if heap[idx] < heap[parent]:
                self._swap(idx, parent)
                idx = parent
            else:
                break

    def _sift_down(self, idx: int) -> None:
        heap = self._heap
        n = len(heap)
        d = self.d
        while True:
            first_child = d * idx + 1
            if first_child >= n:
                break
            last_child = min(n, first_child + d)
            smallest = first_child
            for c in range(first_child + 1, last_child):
                if heap[c] < heap[smallest]:
                    smallest = c
            if heap[smallest] < heap[idx]:
                self._swap(idx, smallest)
                idx = smallest
            else:
                break

    def push(
        self,
        time: HyperTime,
        name: str,
        handler: Callable[..., None],
        *args: object,
        priority: int = 0,
    ) -> CalendarEntry:
        self._validate_inputs(time, name, handler, priority)
        entry = CalendarEntry(
            time=time,
            sequence=self._next_sequence(),
            name=name,
            handler=handler,
            args=args,
            priority=priority,
        )
        idx = len(self._heap)
        self._heap.append(entry)
        self._pos[id(entry)] = idx
        self._sift_up(idx)
        self._record_push()
        return entry

    def peek(self) -> CalendarEntry | None:
        return self._heap[0] if self._heap else None

    def pop(self) -> CalendarEntry | None:
        if not self._heap:
            return None
        top = self._heap[0]
        last = self._heap.pop()
        self._pos.pop(id(top), None)
        if self._heap:
            self._heap[0] = last
            self._pos[id(last)] = 0
            self._sift_down(0)
        self._live_count -= 1
        self.telemetry.pops += 1
        return top

    def cancel(self, entry: CalendarEntry) -> bool:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        idx = self._pos.pop(id(entry), None)
        if idx is None or entry.cancelled:
            return False
        entry.cancelled = True
        last = self._heap.pop()
        if idx < len(self._heap):
            self._heap[idx] = last
            self._pos[id(last)] = idx
            self._sift_up(idx)
            self._sift_down(self._pos[id(last)])
        self._live_count -= 1
        self.telemetry.cancels += 1
        return True

    def reschedule(
        self,
        entry: CalendarEntry,
        new_time: HyperTime,
        *,
        priority: int | None = None,
    ) -> CalendarEntry:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if not isinstance(new_time, HyperTime):
            raise TypeError("new_time must be HyperTime")
        idx = self._pos.get(id(entry))
        if idx is None or entry.cancelled:
            raise ValueError("cannot reschedule inactive or cancelled entry")
        new_prio = entry.priority if priority is None else priority
        self._validate_priority(new_prio)
        entry.time = new_time
        entry.priority = new_prio
        entry.sequence = self._next_sequence()
        self._sift_up(idx)
        self._sift_down(self._pos[id(entry)])
        self.telemetry.reschedules += 1
        return entry

    def clear(self) -> None:
        for entry in self._heap:
            entry.cancelled = True
        self._heap.clear()
        self._pos.clear()
        self._live_count = 0


class CalendarQueue(EventCalendar):
    """Brown (1988) adaptive multi-bucket Calendar Queue with exact tie-breaking."""

    def __init__(
        self,
        *,
        initial_buckets: int = 8,
        initial_width: float = 1.0,
        min_buckets: int = 4,
        max_buckets: int = 65536,
    ) -> None:
        super().__init__()
        if initial_buckets < 2 or (initial_buckets & (initial_buckets - 1)) != 0:
            raise ValueError("initial_buckets must be a power of 2 >= 2")
        if min_buckets < 2 or (min_buckets & (min_buckets - 1)) != 0:
            raise ValueError("min_buckets must be a power of 2 >= 2")
        if max_buckets < min_buckets or (max_buckets & (max_buckets - 1)) != 0:
            raise ValueError("max_buckets must be a power of 2 >= min_buckets")
        if initial_width <= 0.0 or not math.isfinite(initial_width):
            raise ValueError("initial_width must be finite and positive")

        self._min_buckets = min_buckets
        self._max_buckets = max_buckets
        self._nbuckets = max(min_buckets, min(max_buckets, initial_buckets))
        self._width = float(initial_width)
        self._buckets: list[list[_Slot]] = [[] for _ in range(self._nbuckets)]
        self._active: dict[int, CalendarEntry] = {}
        self._current_epoch = 0
        self._slot_count = 0
        self._resizing = False

    def _epoch_of(self, time: HyperTime) -> int:
        val = _macro_float(time.macro) / self._width
        if not math.isfinite(val):
            return 10**15 if val > 0 else -(10**15)
        if val > 1.0e15:
            return 10**15
        if val < -1.0e15:
            return -(10**15)
        return math.floor(val)

    def _clean_bucket_head(self, bucket: list[_Slot]) -> None:
        while bucket and not bucket[0].is_live():
            heapq.heappop(bucket)
            self._slot_count -= 1
            self.telemetry.stale_skips += 1

    def _estimate_width(self, sorted_macros: list[float]) -> float:
        n = len(sorted_macros)
        if n < 2:
            return self._width
        sample_count = min(n, 25)
        diffs = [
            sorted_macros[i + 1] - sorted_macros[i]
            for i in range(sample_count - 1)
        ]
        nonzero = [d for d in diffs if d > 0.0 and math.isfinite(d)]
        if not nonzero:
            return 1.0
        avg = sum(nonzero) / len(nonzero)
        filtered = [d for d in nonzero if d <= 3.0 * avg]
        width = (sum(filtered) / len(filtered)) if filtered else avg
        if width <= 0.0 or not math.isfinite(width):
            return 1.0
        return width

    def _resize(self, new_nbuckets: int) -> None:
        if self._resizing:
            return
        new_nbuckets = max(self._min_buckets, min(self._max_buckets, new_nbuckets))
        self._resizing = True
        try:
            live_entries = [e for e in self._active.values() if not e.cancelled]
            stale = self._slot_count - len(live_entries)
            if stale > 0:
                self.telemetry.stale_skips += stale
            if live_entries:
                macros = heapq.nsmallest(
                    25, (_macro_float(e.time.macro) for e in live_entries)
                )
                self._width = self._estimate_width(macros)
            self._nbuckets = new_nbuckets
            self._buckets = [[] for _ in range(new_nbuckets)]
            min_epoch: int | None = None
            for entry in live_entries:
                epoch = self._epoch_of(entry.time)
                if min_epoch is None or epoch < min_epoch:
                    min_epoch = epoch
                slot = _Slot(
                    entry.time,
                    entry.priority,
                    entry.sequence,
                    entry._version,
                    entry,
                )
                heapq.heappush(self._buckets[epoch % new_nbuckets], slot)
            self._slot_count = len(live_entries)
            self._current_epoch = min_epoch if min_epoch is not None else 0
            self.telemetry.resizes += 1
        finally:
            self._resizing = False

    def _maybe_compact(self) -> None:
        if self._slot_count > max(64, 2 * self._live_count + 64):
            self._resize(self._nbuckets)

    def _find_next_slot(self) -> tuple[int, _Slot] | None:
        if self._live_count == 0:
            return None
        nbuckets = self._nbuckets
        buckets = self._buckets
        # Scan up to one full year from _current_epoch.
        for _ in range(nbuckets):
            b = self._current_epoch % nbuckets
            bucket = buckets[b]
            self._clean_bucket_head(bucket)
            if bucket:
                head = bucket[0]
                head_epoch = self._epoch_of(head.time)
                if head_epoch <= self._current_epoch:
                    self._current_epoch = head_epoch
                    return b, head
            self._current_epoch += 1

        # Direct jump across sparse empty years in O(nbuckets).
        best_slot: _Slot | None = None
        best_bucket = 0
        for b in range(nbuckets):
            bucket = buckets[b]
            self._clean_bucket_head(bucket)
            if bucket:
                head = bucket[0]
                if best_slot is None or head < best_slot:
                    best_slot = head
                    best_bucket = b
        if best_slot is None:
            return None
        self._current_epoch = self._epoch_of(best_slot.time)
        return best_bucket, best_slot

    def push(
        self,
        time: HyperTime,
        name: str,
        handler: Callable[..., None],
        *args: object,
        priority: int = 0,
    ) -> CalendarEntry:
        self._validate_inputs(time, name, handler, priority)
        entry = CalendarEntry(
            time=time,
            sequence=self._next_sequence(),
            name=name,
            handler=handler,
            args=args,
            priority=priority,
        )
        self._active[id(entry)] = entry
        self._record_push()
        if self._live_count > 2 * self._nbuckets and self._nbuckets < self._max_buckets:
            self._resize(self._nbuckets * 2)
        else:
            epoch = self._epoch_of(entry.time)
            if self._live_count == 1 or epoch < self._current_epoch:
                self._current_epoch = epoch
            slot = _Slot(
                entry.time, entry.priority, entry.sequence, entry._version, entry
            )
            heapq.heappush(self._buckets[epoch % self._nbuckets], slot)
            self._slot_count += 1
        return entry

    def peek(self) -> CalendarEntry | None:
        found = self._find_next_slot()
        return found[1].entry if found is not None else None

    def pop(self) -> CalendarEntry | None:
        found = self._find_next_slot()
        if found is None:
            return None
        bucket_idx, _ = found
        slot = heapq.heappop(self._buckets[bucket_idx])
        self._slot_count -= 1
        entry = slot.entry
        self._active.pop(id(entry), None)
        self._live_count -= 1
        self.telemetry.pops += 1
        if (
            self._live_count > 0
            and self._nbuckets > self._min_buckets
            and self._live_count < self._nbuckets // 2
        ):
            self._resize(self._nbuckets // 2)
        return entry

    def cancel(self, entry: CalendarEntry) -> bool:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if entry.cancelled or id(entry) not in self._active:
            return False
        entry.cancelled = True
        self._active.pop(id(entry), None)
        self._live_count -= 1
        self.telemetry.cancels += 1
        if (
            self._live_count > 0
            and self._nbuckets > self._min_buckets
            and self._live_count < self._nbuckets // 2
        ):
            self._resize(self._nbuckets // 2)
        else:
            self._maybe_compact()
        return True

    def reschedule(
        self,
        entry: CalendarEntry,
        new_time: HyperTime,
        *,
        priority: int | None = None,
    ) -> CalendarEntry:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if not isinstance(new_time, HyperTime):
            raise TypeError("new_time must be HyperTime")
        if entry.cancelled or id(entry) not in self._active:
            raise ValueError("cannot reschedule inactive or cancelled entry")
        new_prio = entry.priority if priority is None else priority
        self._validate_priority(new_prio)
        entry._version += 1
        entry.time = new_time
        entry.priority = new_prio
        entry.sequence = self._next_sequence()
        epoch = self._epoch_of(entry.time)
        if epoch < self._current_epoch:
            self._current_epoch = epoch
        slot = _Slot(entry.time, entry.priority, entry.sequence, entry._version, entry)
        heapq.heappush(self._buckets[epoch % self._nbuckets], slot)
        self._slot_count += 1
        self.telemetry.reschedules += 1
        self._maybe_compact()
        return entry

    def clear(self) -> None:
        for entry in self._active.values():
            entry.cancelled = True
        self._buckets = [[] for _ in range(self._min_buckets)]
        self._nbuckets = self._min_buckets
        self._active.clear()
        self._live_count = 0
        self._slot_count = 0
        self._current_epoch = 0


@dataclass
class _LadderRung:
    r_start: float
    bucket_width: float
    nbuckets: int
    cur_bucket: int
    buckets: list[list[_Slot]]


class LadderQueue(EventCalendar):
    """Tang et al. (2005) 3-tier Top/Rungs/Bottom Ladder Queue."""

    def __init__(
        self,
        *,
        threshold: int = 32,
        max_rungs: int = 8,
        max_buckets: int = 2048,
    ) -> None:
        super().__init__()
        if threshold < 2:
            raise ValueError("threshold must be >= 2")
        if max_rungs < 1:
            raise ValueError("max_rungs must be >= 1")
        if max_buckets < 4:
            raise ValueError("max_buckets must be >= 4")
        self._threshold = threshold
        self._max_rungs = max_rungs
        self._max_buckets = max_buckets
        self._top: list[_Slot] = []
        self._top_start: float | None = None
        self._rungs: list[_LadderRung] = []
        self._bottom: list[_Slot] = []
        self._active: dict[int, CalendarEntry] = {}
        self._slot_count = 0

    def _clean_bottom(self) -> None:
        while self._bottom and not self._bottom[0].is_live():
            heapq.heappop(self._bottom)
            self._slot_count -= 1
            self.telemetry.stale_skips += 1

    def _filter_live(self, slots: list[_Slot]) -> list[_Slot]:
        live: list[_Slot] = []
        skipped = 0
        for s in slots:
            if s.is_live():
                live.append(s)
            else:
                skipped += 1
        if skipped:
            self._slot_count -= skipped
            self.telemetry.stale_skips += skipped
        return live

    def _maybe_compact(self) -> None:
        if self._slot_count <= max(64, 2 * self._live_count + 64):
            return
        if self._top:
            self._top = self._filter_live(self._top)
        for rung in self._rungs:
            for idx in range(rung.cur_bucket, rung.nbuckets):
                if rung.buckets[idx]:
                    rung.buckets[idx] = self._filter_live(rung.buckets[idx])
        if self._bottom:
            self._bottom = self._filter_live(self._bottom)
            heapq.heapify(self._bottom)
        self.telemetry.resizes += 1

    @staticmethod
    def _bucket_index(m: float, start: float, width: float, count: int) -> int:
        # Called only for m >= start. A late arrival in the current parent
        # bucket may be many orders of magnitude beyond a finer rung.
        ratio = (m - start) / width
        if not math.isfinite(ratio) or ratio >= count:
            return count - 1
        return math.floor(ratio)

    def _build_rung(self, slots: list[_Slot], *, is_top_rung: bool) -> _LadderRung | None:
        macros = [_macro_float(s.time.macro) for s in slots]
        lo = min(macros)
        hi = max(macros)
        span = hi - lo
        if span <= 0.0 or not math.isfinite(span):
            return None
        nbuckets = max(4, min(self._max_buckets, len(slots)))
        width = span / (nbuckets - 1)
        if width <= 0.0 or not math.isfinite(width):
            return None
        buckets: list[list[_Slot]] = [[] for _ in range(nbuckets)]
        for s, m in zip(slots, macros):
            idx = self._bucket_index(m, lo, width, nbuckets)
            buckets[idx].append(s)
        if is_top_rung:
            # A rounded horizon can equal hi. Never split equal projections
            # between Top and a rung, which are drained in different phases.
            self._top_start = max(lo + nbuckets * width, math.nextafter(hi, math.inf))
        self.telemetry.resizes += 1
        return _LadderRung(
            r_start=lo,
            bucket_width=width,
            nbuckets=nbuckets,
            cur_bucket=0,
            buckets=buckets,
        )

    def _refill_bottom(self) -> None:
        while not self._bottom:
            if self._rungs:
                rung = self._rungs[-1]
                while rung.cur_bucket < rung.nbuckets:
                    raw = rung.buckets[rung.cur_bucket]
                    rung.buckets[rung.cur_bucket] = []
                    rung.cur_bucket += 1
                    live = self._filter_live(raw)
                    if not live:
                        continue
                    if (
                        len(live) <= self._threshold
                        or len(self._rungs) >= self._max_rungs
                    ):
                        heapq.heapify(live)
                        self._bottom = live
                        return
                    sub = self._build_rung(live, is_top_rung=False)
                    if sub is None:
                        heapq.heapify(live)
                        self._bottom = live
                        return
                    self._rungs.append(sub)
                    rung = sub
                self._rungs.pop()
                continue

            if self._top:
                live = self._filter_live(self._top)
                self._top = []
                if not live:
                    self._top_start = None
                    return
                if len(live) <= self._threshold:
                    self._top_start = None
                    heapq.heapify(live)
                    self._bottom = live
                    return
                rung = self._build_rung(live, is_top_rung=True)
                if rung is None:
                    self._top_start = None
                    heapq.heapify(live)
                    self._bottom = live
                    return
                self._rungs.append(rung)
                continue

            return

    def _insert_slot(self, slot: _Slot) -> None:
        self._slot_count += 1
        m = _macro_float(slot.time.macro)
        if self._top_start is not None and m >= self._top_start:
            self._top.append(slot)
            return

        for rung in self._rungs:
            if m >= rung.r_start:
                idx = self._bucket_index(
                    m, rung.r_start, rung.bucket_width, rung.nbuckets
                )
                if idx >= rung.cur_bucket:
                    rung.buckets[idx].append(slot)
                    return
            # Earlier than rung.cur_bucket -> fall through to finer rung / Bottom.

        if not self._rungs and not self._bottom:
            self._top.append(slot)
            return

        heapq.heappush(self._bottom, slot)
        if len(self._bottom) >= 2 * self._threshold:
            live = self._filter_live(self._bottom)
            if len(live) >= 2 * self._threshold:
                macros = [_macro_float(s.time.macro) for s in live]
                if max(macros) > min(macros):
                    if not self._rungs:
                        self._top.extend(live)
                        self._bottom.clear()
                        self._top_start = None
                    elif len(self._rungs) < self._max_rungs:
                        sub = self._build_rung(live, is_top_rung=False)
                        if sub is not None:
                            self._rungs.append(sub)
                            self._bottom.clear()
                        else:
                            heapq.heapify(live)
                            self._bottom = live
                    else:
                        heapq.heapify(live)
                        self._bottom = live
                else:
                    heapq.heapify(live)
                    self._bottom = live
            else:
                heapq.heapify(live)
                self._bottom = live

    def _restore_live_slots(self) -> None:
        # A failed placement can leave a partial split or stale heap entries.
        # Recover from the committed handles, without changing their identity.
        self._top = [
            _Slot(e.time, e.priority, e.sequence, e._version, e)
            for e in self._active.values()
        ]
        self._top_start = None
        self._rungs.clear()
        self._bottom.clear()
        self._slot_count = len(self._top)

    def push(
        self,
        time: HyperTime,
        name: str,
        handler: Callable[..., None],
        *args: object,
        priority: int = 0,
    ) -> CalendarEntry:
        self._validate_inputs(time, name, handler, priority)
        entry = CalendarEntry(
            time=time,
            sequence=self._next_sequence(),
            name=name,
            handler=handler,
            args=args,
            priority=priority,
        )
        slot = _Slot(entry.time, entry.priority, entry.sequence, entry._version, entry)
        try:
            self._insert_slot(slot)
        except Exception:
            self._restore_live_slots()
            raise
        self._active[id(entry)] = entry
        self._record_push()
        return entry

    def peek(self) -> CalendarEntry | None:
        while True:
            self._clean_bottom()
            if self._bottom:
                return self._bottom[0].entry
            if not self._rungs and not self._top:
                return None
            self._refill_bottom()
            self._clean_bottom()
            if self._bottom:
                return self._bottom[0].entry
            if not self._rungs and not self._top:
                return None

    def pop(self) -> CalendarEntry | None:
        if self.peek() is None:
            return None
        slot = heapq.heappop(self._bottom)
        self._slot_count -= 1
        entry = slot.entry
        self._active.pop(id(entry), None)
        self._live_count -= 1
        self.telemetry.pops += 1
        return entry

    def cancel(self, entry: CalendarEntry) -> bool:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if entry.cancelled or id(entry) not in self._active:
            return False
        entry.cancelled = True
        self._active.pop(id(entry), None)
        self._live_count -= 1
        self.telemetry.cancels += 1
        self._maybe_compact()
        return True

    def reschedule(
        self,
        entry: CalendarEntry,
        new_time: HyperTime,
        *,
        priority: int | None = None,
    ) -> CalendarEntry:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if not isinstance(new_time, HyperTime):
            raise TypeError("new_time must be HyperTime")
        if entry.cancelled or id(entry) not in self._active:
            raise ValueError("cannot reschedule inactive or cancelled entry")
        new_prio = entry.priority if priority is None else priority
        self._validate_priority(new_prio)
        previous = (entry.time, entry.priority, entry.sequence, entry._version)
        entry._version += 1
        entry.time = new_time
        entry.priority = new_prio
        entry.sequence = self._next_sequence()
        try:
            slot = _Slot(new_time, new_prio, entry.sequence, entry._version, entry)
            self._insert_slot(slot)
            self._maybe_compact()
        except Exception:
            entry.time, entry.priority, entry.sequence, entry._version = previous
            self._restore_live_slots()
            raise
        self.telemetry.reschedules += 1
        return entry

    def clear(self) -> None:
        for entry in self._active.values():
            entry.cancelled = True
        self._top.clear()
        self._top_start = None
        self._rungs.clear()
        self._bottom.clear()
        self._active.clear()
        self._live_count = 0
        self._slot_count = 0


class BucketCalendar(EventCalendar):
    """Sliding-horizon bucketed calendar with underflow/overflow min-heaps."""

    def __init__(
        self,
        *,
        bucket_width: float = 1.0,
        num_buckets: int = 256,
        start_macro: Scalar = 0,
    ) -> None:
        super().__init__()
        if bucket_width <= 0.0 or not math.isfinite(bucket_width):
            raise ValueError("bucket_width must be finite and positive")
        if not isinstance(num_buckets, int) or isinstance(num_buckets, bool) or num_buckets < 1:
            raise ValueError("num_buckets must be a positive integer")
        self._initial_width = float(bucket_width)
        self._width = float(bucket_width)
        self._num_buckets = num_buckets
        self._initial_start = _macro_float(_as_fraction(start_macro))
        self._start = self._initial_start
        self._buckets: list[list[_Slot]] = [[] for _ in range(num_buckets)]
        self._underflow: list[_Slot] = []
        self._overflow: list[_Slot] = []
        self._cur_bucket = 0
        self._active: dict[int, CalendarEntry] = {}
        self._slot_count = 0

    def _place(self, slot: _Slot) -> None:
        self._slot_count += 1
        m = _macro_float(slot.time.macro)
        offset = (m - self._start) / self._width
        if not math.isfinite(offset):
            if offset < 0:
                heapq.heappush(self._underflow, slot)
            else:
                heapq.heappush(self._overflow, slot)
            return
        idx = int(math.floor(offset))
        if idx < 0:
            heapq.heappush(self._underflow, slot)
        elif idx >= self._num_buckets:
            heapq.heappush(self._overflow, slot)
        else:
            if idx < self._cur_bucket:
                self._cur_bucket = idx
            heapq.heappush(self._buckets[idx], slot)

    def _clean_heap(self, heap: list[_Slot]) -> None:
        while heap and not heap[0].is_live():
            heapq.heappop(heap)
            self._slot_count -= 1
            self.telemetry.stale_skips += 1

    def _rebalance_overflow(self) -> bool:
        live: list[_Slot] = []
        skipped = 0
        for slot in self._overflow:
            if slot.is_live():
                live.append(slot)
            else:
                skipped += 1
        if skipped:
            self.telemetry.stale_skips += skipped
        self._slot_count -= len(self._overflow)
        self._overflow.clear()
        if not live:
            return False
        macros = sorted(_macro_float(s.time.macro) for s in live)
        min_m = macros[0]
        self._start = min_m
        self._cur_bucket = 0
        if len(macros) > 1:
            hi_idx = int(0.95 * (len(macros) - 1))
            span_95 = macros[hi_idx] - min_m
            if span_95 > self._num_buckets * self._initial_width and math.isfinite(span_95):
                new_width = span_95 / max(1, self._num_buckets - 1)
                self._width = (
                    new_width
                    if new_width > 0.0 and math.isfinite(new_width)
                    else self._initial_width
                )
            else:
                self._width = self._initial_width
        else:
            self._width = self._initial_width
        for slot in live:
            self._place(slot)
        self.telemetry.resizes += 1
        return any(self._buckets[i] for i in range(self._num_buckets))

    def _maybe_compact(self) -> None:
        if self._slot_count <= max(64, 2 * self._live_count + 64):
            return
        kept = 0
        removed = 0

        def filter_heap(heap: list[_Slot]) -> list[_Slot]:
            nonlocal kept, removed
            if not heap:
                return heap
            live = [s for s in heap if s.is_live()]
            removed += len(heap) - len(live)
            kept += len(live)
            if live and len(live) < len(heap):
                heapq.heapify(live)
            return live

        self._underflow = filter_heap(self._underflow)
        for idx in range(self._cur_bucket, self._num_buckets):
            if self._buckets[idx]:
                self._buckets[idx] = filter_heap(self._buckets[idx])
        for idx in range(0, self._cur_bucket):
            if self._buckets[idx]:
                removed += len(self._buckets[idx])
                self._buckets[idx] = []
        self._overflow = filter_heap(self._overflow)
        self._slot_count = kept
        if removed:
            self.telemetry.stale_skips += removed
        self.telemetry.resizes += 1

    def _next_heap(self) -> list[_Slot] | None:
        if self._live_count == 0:
            return None
        self._clean_heap(self._underflow)
        if self._underflow:
            return self._underflow
        while True:
            while self._cur_bucket < self._num_buckets:
                bucket = self._buckets[self._cur_bucket]
                self._clean_heap(bucket)
                if bucket:
                    return bucket
                self._cur_bucket += 1
            self._clean_heap(self._overflow)
            if not self._overflow:
                return None
            if self._rebalance_overflow():
                continue
            self._clean_heap(self._overflow)
            return self._overflow if self._overflow else None

    def push(
        self,
        time: HyperTime,
        name: str,
        handler: Callable[..., None],
        *args: object,
        priority: int = 0,
    ) -> CalendarEntry:
        self._validate_inputs(time, name, handler, priority)
        entry = CalendarEntry(
            time=time,
            sequence=self._next_sequence(),
            name=name,
            handler=handler,
            args=args,
            priority=priority,
        )
        self._active[id(entry)] = entry
        self._record_push()
        slot = _Slot(entry.time, entry.priority, entry.sequence, entry._version, entry)
        self._place(slot)
        return entry

    def peek(self) -> CalendarEntry | None:
        heap = self._next_heap()
        return heap[0].entry if heap else None

    def pop(self) -> CalendarEntry | None:
        heap = self._next_heap()
        if not heap:
            return None
        slot = heapq.heappop(heap)
        self._slot_count -= 1
        entry = slot.entry
        self._active.pop(id(entry), None)
        self._live_count -= 1
        self.telemetry.pops += 1
        return entry

    def cancel(self, entry: CalendarEntry) -> bool:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if entry.cancelled or id(entry) not in self._active:
            return False
        entry.cancelled = True
        self._active.pop(id(entry), None)
        self._live_count -= 1
        self.telemetry.cancels += 1
        self._maybe_compact()
        return True

    def reschedule(
        self,
        entry: CalendarEntry,
        new_time: HyperTime,
        *,
        priority: int | None = None,
    ) -> CalendarEntry:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if not isinstance(new_time, HyperTime):
            raise TypeError("new_time must be HyperTime")
        if entry.cancelled or id(entry) not in self._active:
            raise ValueError("cannot reschedule inactive or cancelled entry")
        new_prio = entry.priority if priority is None else priority
        self._validate_priority(new_prio)
        entry._version += 1
        entry.time = new_time
        entry.priority = new_prio
        entry.sequence = self._next_sequence()
        slot = _Slot(entry.time, entry.priority, entry.sequence, entry._version, entry)
        self._place(slot)
        self.telemetry.reschedules += 1
        self._maybe_compact()
        return entry

    def clear(self) -> None:
        for entry in self._active.values():
            entry.cancelled = True
        self._buckets = [[] for _ in range(self._num_buckets)]
        self._underflow.clear()
        self._overflow.clear()
        self._cur_bucket = 0
        self._start = self._initial_start
        self._width = self._initial_width
        self._active.clear()
        self._live_count = 0
        self._slot_count = 0


class HierarchicalCalendar(EventCalendar):
    """Two-level coarse-epoch + fine IndexedHeap sub-calendar hierarchy."""

    def __init__(self, *, epoch_width: float = 10.0) -> None:
        super().__init__()
        if epoch_width <= 0.0 or not math.isfinite(epoch_width):
            raise ValueError("epoch_width must be finite and positive")
        self._epoch_width = float(epoch_width)
        self._epoch_heap: list[int] = []
        self._epochs: dict[int, IndexedHeapCalendar] = {}
        self._entry_epoch: dict[int, int] = {}

    def _epoch_of(self, time: HyperTime) -> int:
        val = _macro_float(time.macro) / self._epoch_width
        if not math.isfinite(val):
            return 10**15 if val > 0 else -(10**15)
        if val > 1.0e15:
            return 10**15
        if val < -1.0e15:
            return -(10**15)
        return math.floor(val)

    def _get_or_create_epoch(self, epoch_id: int) -> IndexedHeapCalendar:
        sub = self._epochs.get(epoch_id)
        if sub is None:
            sub = IndexedHeapCalendar()
            self._epochs[epoch_id] = sub
            heapq.heappush(self._epoch_heap, epoch_id)
        return sub

    def _advance_coarse(self) -> IndexedHeapCalendar | None:
        while self._epoch_heap:
            epoch_id = self._epoch_heap[0]
            sub = self._epochs.get(epoch_id)
            if sub is not None and len(sub) > 0:
                return sub
            heapq.heappop(self._epoch_heap)
            self._epochs.pop(epoch_id, None)
        return None

    def push(
        self,
        time: HyperTime,
        name: str,
        handler: Callable[..., None],
        *args: object,
        priority: int = 0,
    ) -> CalendarEntry:
        self._validate_inputs(time, name, handler, priority)
        epoch_id = self._epoch_of(time)
        sub = self._get_or_create_epoch(epoch_id)
        entry = CalendarEntry(
            time=time,
            sequence=self._next_sequence(),
            name=name,
            handler=handler,
            args=args,
            priority=priority,
        )
        # Insert preserving the global sequence on the shared entry.
        idx = len(sub._heap)
        sub._heap.append(entry)
        sub._pos[id(entry)] = idx
        sub._sift_up(idx)
        sub._record_push()
        self._entry_epoch[id(entry)] = epoch_id
        self._record_push()
        return entry

    def peek(self) -> CalendarEntry | None:
        sub = self._advance_coarse()
        return sub.peek() if sub is not None else None

    def pop(self) -> CalendarEntry | None:
        sub = self._advance_coarse()
        if sub is None:
            return None
        entry = sub.pop()
        if entry is None:
            return None
        epoch_id = self._entry_epoch.pop(id(entry), None)
        if epoch_id is not None and len(sub) == 0:
            self._epochs.pop(epoch_id, None)
        self._live_count -= 1
        self.telemetry.pops += 1
        return entry

    def cancel(self, entry: CalendarEntry) -> bool:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        epoch_id = self._entry_epoch.get(id(entry))
        if epoch_id is None or entry.cancelled:
            return False
        sub = self._epochs.get(epoch_id)
        if sub is None or not sub.cancel(entry):
            return False
        self._entry_epoch.pop(id(entry), None)
        if len(sub) == 0:
            self._epochs.pop(epoch_id, None)
        self._live_count -= 1
        self.telemetry.cancels += 1
        return True

    def reschedule(
        self,
        entry: CalendarEntry,
        new_time: HyperTime,
        *,
        priority: int | None = None,
    ) -> CalendarEntry:
        if not isinstance(entry, CalendarEntry):
            raise TypeError("entry must be CalendarEntry")
        if not isinstance(new_time, HyperTime):
            raise TypeError("new_time must be HyperTime")
        old_epoch = self._entry_epoch.get(id(entry))
        if old_epoch is None or entry.cancelled:
            raise ValueError("cannot reschedule inactive or cancelled entry")
        new_prio = entry.priority if priority is None else priority
        self._validate_priority(new_prio)
        new_epoch = self._epoch_of(new_time)
        if new_epoch == old_epoch:
            sub = self._epochs[old_epoch]
            idx = sub._pos[id(entry)]
            entry.time = new_time
            entry.priority = new_prio
            entry.sequence = self._next_sequence()
            sub._sift_up(idx)
            sub._sift_down(sub._pos[id(entry)])
            sub.telemetry.reschedules += 1
        else:
            old_sub = self._epochs[old_epoch]
            old_sub.cancel(entry)
            if len(old_sub) == 0:
                self._epochs.pop(old_epoch, None)
            entry.cancelled = False
            entry.time = new_time
            entry.priority = new_prio
            entry.sequence = self._next_sequence()
            new_sub = self._get_or_create_epoch(new_epoch)
            idx = len(new_sub._heap)
            new_sub._heap.append(entry)
            new_sub._pos[id(entry)] = idx
            new_sub._sift_up(idx)
            new_sub._record_push()
            self._entry_epoch[id(entry)] = new_epoch
        self.telemetry.reschedules += 1
        return entry

    def clear(self) -> None:
        for sub in self._epochs.values():
            sub.clear()
        self._epoch_heap.clear()
        self._epochs.clear()
        self._entry_epoch.clear()
        self._live_count = 0


class CalendarScheduler:
    """DesScheduler-compatible discrete-event loop backed by any EventCalendar."""

    def __init__(
        self,
        calendar: EventCalendar | None = None,
        initial_time: HyperTime | None = None,
    ) -> None:
        if initial_time is not None and not isinstance(initial_time, HyperTime):
            raise TypeError("initial_time must be HyperTime")
        self.calendar: EventCalendar = (
            calendar if calendar is not None else BinaryHeapCalendar()
        )
        self.time = initial_time if initial_time is not None else HyperTime.at(0)

    def schedule(
        self,
        delay_minutes: Scalar,
        name: str,
        handler: Callable[..., None],
        *args: object,
        microsteps: int = 1,
        priority: int = 0,
    ) -> CalendarEntry:
        if isinstance(delay_minutes, bool):
            raise TypeError("delay must be a real number")
        try:
            delay = _as_fraction(delay_minutes)
        except (ValueError, ZeroDivisionError, OverflowError) as exc:
            raise ValueError("delay must be finite and non-negative") from exc
        if delay < 0:
            raise ValueError("delay must be finite and non-negative")
        if not isinstance(microsteps, int) or isinstance(microsteps, bool):
            raise TypeError("microsteps must be an integer")
        if microsteps <= 0:
            raise ValueError("microsteps must be positive")
        target_time = (
            self.time.after_epsilon(microsteps)
            if delay == 0
            else self.time.after_finite(delay)
        )
        return self.schedule_at(target_time, name, handler, *args, priority=priority)

    def schedule_at(
        self,
        time: HyperTime,
        name: str,
        handler: Callable[..., None],
        *args: object,
        priority: int = 0,
    ) -> CalendarEntry:
        if not isinstance(time, HyperTime):
            raise TypeError("time must be HyperTime")
        if time < self.time:
            raise ValueError("cannot schedule an event in the past")
        return self.calendar.push(time, name, handler, *args, priority=priority)

    def cancel(self, entry: CalendarEntry) -> bool:
        return self.calendar.cancel(entry)

    def run(self, until: Scalar, *, max_events: int = 1_000_000) -> int:
        if isinstance(until, bool):
            raise TypeError("until must be a real number")
        try:
            until_value = _as_fraction(until)
        except (ValueError, ZeroDivisionError, OverflowError) as exc:
            raise ValueError("until must be finite") from exc
        if not isinstance(max_events, int) or isinstance(max_events, bool):
            raise TypeError("max_events must be an integer")
        if max_events <= 0:
            raise ValueError("max_events must be positive")
        until_time = HyperTime.at(until_value)
        if until_time.macro < self.time.macro:
            raise ValueError("until cannot precede the current scheduler time")
        processed = 0
        while True:
            head = self.calendar.peek()
            if head is None or head.time.macro > until_time.macro:
                break
            if processed >= max_events:
                raise RuntimeError("scheduler exceeded max_events")
            event = self.calendar.pop()
            if event is None:
                break
            self.time = event.time
            event.handler(*event.args)
            processed += 1
        if self.time.macro < until_time.macro:
            self.time = until_time
        return processed

    def run_until_idle(self, *, max_events: int = 1_000_000) -> int:
        if not isinstance(max_events, int) or isinstance(max_events, bool):
            raise TypeError("max_events must be an integer")
        if max_events <= 0:
            raise ValueError("max_events must be positive")
        processed = 0
        while True:
            head = self.calendar.peek()
            if head is None:
                break
            if processed >= max_events:
                raise RuntimeError("scheduler exceeded max_events")
            event = self.calendar.pop()
            if event is None:
                break
            self.time = event.time
            event.handler(*event.args)
            processed += 1
        return processed


def sorted_calendar_classes() -> tuple[type[EventCalendar], ...]:
    """Return all concrete EventCalendar implementations in canonical order."""

    return (
        BinaryHeapCalendar,
        IndexedHeapCalendar,
        DaryHeapCalendar,
        CalendarQueue,
        LadderQueue,
        BucketCalendar,
        HierarchicalCalendar,
    )


__all__ = [
    "BinaryHeapCalendar",
    "BucketCalendar",
    "CalendarEntry",
    "CalendarQueue",
    "CalendarScheduler",
    "CalendarTelemetry",
    "DaryHeapCalendar",
    "EventCalendar",
    "HierarchicalCalendar",
    "IndexedHeapCalendar",
    "LadderQueue",
    "sorted_calendar_classes",
]
