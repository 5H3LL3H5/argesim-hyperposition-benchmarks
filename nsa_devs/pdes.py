"""Parallel Discrete-Event Simulation (PDES) engines for NSA-DEVS (Band II, II.10).

Implements two verifiable synchronization paradigms over the same Logical Process
(LP) model specification, plus a sequential ``DesScheduler`` parity oracle:

1. ``ConservativePdesEngine``: Chandy-Misra-Bryant (CMB) null-message / safe-time
   (LBTS) synchronization with static/dynamic lookahead and cycle-safety checks.
2. ``TimeWarpPdesEngine``: Optimistic Time Warp synchronization with per-LP LVT,
   state checkpoints, straggler detection, aggressive or lazy anti-message
   cancellation, cascading rollback, Global Virtual Time (GVT), and fossil
   collection.
"""

from __future__ import annotations

import bisect
import copy
import hashlib
import heapq
import json
import random
from collections import deque
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from .hypertime import HyperTime, Scalar, _as_fraction
from .scheduler import DesScheduler

_IMMUTABLE_SCALARS = (int, float, str, bytes, bool, type(None), Fraction)


def _checksum_value(value: Any) -> Any:
    """Canonical diagnostic encoding of supported scalar/container states."""
    if value is None or type(value) in (bool, int, str):
        return [type(value).__name__, value]
    if type(value) is float:
        return ["float", value.hex()]
    if isinstance(value, Fraction):
        return ["fraction", value.numerator, value.denominator]
    if isinstance(value, bytes):
        return ["bytes", value.hex()]
    if isinstance(value, (tuple, list)):
        return [type(value).__name__, [_checksum_value(item) for item in value]]
    if isinstance(value, dict):
        entries = [(_checksum_value(key), _checksum_value(item)) for key, item in value.items()]
        return ["dict", sorted(entries, key=lambda pair: json.dumps(pair[0], sort_keys=True))]
    if isinstance(value, (set, frozenset)):
        entries = [_checksum_value(item) for item in value]
        return [type(value).__name__, sorted(entries, key=lambda item: json.dumps(item, sort_keys=True))]
    raise TypeError("checksum supports scalar/container payloads; compare full traces for arbitrary objects")


def _clone_value(value: Any) -> Any:
    if type(value) in _IMMUTABLE_SCALARS:
        return value
    if type(value) is tuple and all(type(item) in _IMMUTABLE_SCALARS for item in value):
        return value
    return copy.deepcopy(value)


def _to_hypertime(value: HyperTime | Scalar) -> HyperTime:
    if isinstance(value, HyperTime):
        return value
    return HyperTime.at(value)


def _add_lookahead(base: HyperTime, delta: HyperTime) -> HyperTime:
    """Advance ``base`` by non-negative superdense lookahead ``delta``."""

    if delta.macro > 0:
        return HyperTime(base.macro + delta.macro, delta.micro)
    return HyperTime(base.macro, base.micro + delta.micro)


def _is_positive_lookahead(delta: HyperTime) -> bool:
    return delta.macro > 0 or delta.micro > 0


CausalId = tuple[int, ...]
EventKey = tuple[HyperTime, int, int, CausalId]
OrderPath = tuple[tuple[int, int, CausalId], ...]
OrderKey = tuple[HyperTime, OrderPath]


def _next_order_path(
    parent_path: OrderPath,
    parent_time: HyperTime,
    dt: HyperTime,
    prio: int,
    dst: int,
    causal_id: CausalId,
) -> OrderPath:
    item = (prio, dst, causal_id)
    if dt > parent_time:
        return (item,)
    prefix: list[tuple[int, int, CausalId]] = []
    for anc in parent_path:
        if anc < item:
            break
        prefix.append(anc)
    return tuple(prefix) + (item,)


@dataclass(frozen=True)
class PdesEventRecord:
    """Committed event record used for deterministic trace parity checks."""

    lp_id: int
    time: HyperTime
    priority: int
    payload: Any
    sender_lp: int | None
    causal_id: CausalId


@dataclass(frozen=True)
class PdesTelemetry:
    """Execution telemetry for sequential, conservative, and optimistic runs."""

    committed_events: int
    null_messages_sent: int = 0
    rollbacks: int = 0
    anti_messages_sent: int = 0
    annihilations: int = 0
    lazy_hits: int = 0
    gvt_computations: int = 0
    fossil_collected: int = 0
    checkpoints_saved: int = 0


@dataclass(frozen=True)
class PdesResult:
    """Result bundle produced by sequential, conservative, and optimistic engines."""

    trace: tuple[PdesEventRecord, ...]
    final_states: dict[int, Any]
    telemetry: PdesTelemetry

    @property
    def checksum(self) -> int:
        """Process-stable summary; equality is not a trace-parity certificate."""
        trace = tuple((rec.lp_id, rec.time.macro, rec.time.micro, rec.priority,
                       rec.payload, rec.sender_lp, rec.causal_id) for rec in self.trace)
        encoded = json.dumps(_checksum_value((trace, self.final_states)), ensure_ascii=True,
                             separators=(",", ":")).encode("ascii")
        return int.from_bytes(hashlib.sha256(encoded).digest(), "big") % 2_147_483_647


@dataclass(frozen=True)
class LogicalProcessSpec:
    """Declarative specification of a single Logical Process (LP).

    ``handler(state, event_time, payload, sender_lp)`` must be pure with respect
    to external globals and return ``(new_state, emissions)`` where each
    emission is ``(target_lp, delivery_time, payload)`` or
    ``(target_lp, delivery_time, payload, priority)``.
    """

    lp_id: int
    initial_state: Any
    handler: Callable[
        [Any, HyperTime, Any, int | None],
        tuple[Any, Sequence[tuple[Any, ...]]],
    ]
    lookahead: HyperTime = field(default_factory=lambda: HyperTime.at(0))
    out_neighbors: tuple[int, ...] = ()
    lookahead_fn: Callable[[Any, HyperTime], HyperTime] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.lp_id, int) or isinstance(self.lp_id, bool):
            raise TypeError("lp_id must be an integer")
        if not isinstance(self.lookahead, HyperTime):
            object.__setattr__(self, "lookahead", _to_hypertime(self.lookahead))
        if not callable(self.handler):
            raise TypeError("handler must be callable")
        if self.lookahead_fn is not None and not callable(self.lookahead_fn):
            raise TypeError("lookahead_fn must be callable")


@dataclass(frozen=True)
class InitialPdesEvent:
    """Seed event injected before simulation starts."""

    target_lp: int
    time: HyperTime
    payload: Any
    priority: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.time, HyperTime):
            object.__setattr__(self, "time", _to_hypertime(self.time))
        if not isinstance(self.priority, int) or isinstance(self.priority, bool):
            raise TypeError("priority must be an integer")


class PdesModel:
    """Validated LP graph and initial event set shared across all engines."""

    def __init__(
        self,
        lps: Sequence[LogicalProcessSpec],
        initial_events: Sequence[InitialPdesEvent],
        *,
        edge_lookaheads: dict[tuple[int, int], HyperTime] | None = None,
    ) -> None:
        if not lps:
            raise ValueError("PdesModel requires at least one LogicalProcessSpec")
        self.lps: dict[int, LogicalProcessSpec] = {}
        for spec in lps:
            if spec.lp_id in self.lps:
                raise ValueError(f"duplicate lp_id: {spec.lp_id}")
            self.lps[spec.lp_id] = spec
        self.lp_ids: tuple[int, ...] = tuple(sorted(self.lps))
        self.initial_events: tuple[InitialPdesEvent, ...] = tuple(initial_events)
        for ev in self.initial_events:
            if ev.target_lp not in self.lps:
                raise ValueError(f"initial event targets unknown lp_id {ev.target_lp}")

        self.edges: dict[int, tuple[int, ...]] = {}
        self.in_edges: dict[int, list[int]] = {lp_id: [] for lp_id in self.lp_ids}
        self.edge_lookaheads: dict[tuple[int, int], HyperTime] = {}
        raw_edge_la = edge_lookaheads or {}

        for lp_id, spec in self.lps.items():
            seen: list[int] = []
            for dst in spec.out_neighbors:
                if dst not in self.lps:
                    raise ValueError(f"LP {lp_id} references unknown neighbor {dst}")
                if dst not in seen:
                    seen.append(dst)
                    self.in_edges[dst].append(lp_id)
                la = raw_edge_la.get((lp_id, dst), spec.lookahead)
                self.edge_lookaheads[(lp_id, dst)] = _to_hypertime(la)
            self.edges[lp_id] = tuple(seen)

        for (src, dst), la in raw_edge_la.items():
            if src not in self.lps or dst not in self.lps:
                raise ValueError(f"edge_lookaheads references unknown edge {(src, dst)}")
            if dst not in self.edges[src]:
                self.edges[src] = tuple([*self.edges[src], dst])
                self.in_edges[dst].append(src)
            self.edge_lookaheads[(src, dst)] = _to_hypertime(la)

    def find_zero_lookahead_cycle(
        self, *, require_macro_progress: bool = False
    ) -> list[int] | None:
        """Find a cycle with no guaranteed progress.

        With ``require_macro_progress``, microscopic lookahead is included in
        the unsafe subgraph: finitely many microsteps cannot cross a positive
        macro-time gap. The default retains the literal zero-lookahead query.
        """

        # Tarjan SCC on the subgraph of zero-lookahead edges.
        zero_adj: dict[int, list[int]] = {lp_id: [] for lp_id in self.lp_ids}
        for src, dsts in self.edges.items():
            for dst in dsts:
                la = self.edge_lookaheads[(src, dst)]
                if (la.macro == 0 if require_macro_progress else not _is_positive_lookahead(la)):
                    if src == dst:
                        return [src, src]
                    zero_adj[src].append(dst)

        index_counter = 0
        indices: dict[int, int] = {}
        lowlink: dict[int, int] = {}
        stack: list[int] = []
        on_stack: set[int] = set()

        def strongconnect(v: int) -> list[int] | None:
            nonlocal index_counter
            indices[v] = index_counter
            lowlink[v] = index_counter
            index_counter += 1
            stack.append(v)
            on_stack.add(v)

            for w in zero_adj[v]:
                if w not in indices:
                    res = strongconnect(w)
                    if res is not None:
                        return res
                    if lowlink[w] < lowlink[v]:
                        lowlink[v] = lowlink[w]
                elif w in on_stack:
                    if indices[w] < lowlink[v]:
                        lowlink[v] = indices[w]

            if lowlink[v] == indices[v]:
                scc: list[int] = []
                while True:
                    w = stack.pop()
                    on_stack.remove(w)
                    scc.append(w)
                    if w == v:
                        break
                if len(scc) >= 2:
                    return list(reversed(scc))
            return None

        for lp_id in self.lp_ids:
            if lp_id not in indices:
                cycle = strongconnect(lp_id)
                if cycle is not None:
                    return cycle
        return None


def _normalize_emissions(
    emissions: Sequence[tuple[Any, ...]],
    src_lp: int,
    event_time: HyperTime,
    model: PdesModel,
    *,
    enforce_lookahead: bool,
) -> list[tuple[int, HyperTime, Any, int]]:
    normalized: list[tuple[int, HyperTime, Any, int]] = []
    for item in emissions:
        if len(item) == 3:
            target_lp, delivery_time, payload = item
            priority = 0
        elif len(item) == 4:
            target_lp, delivery_time, payload, priority = item
        else:
            raise ValueError("emission tuple must have length 3 or 4")
        if target_lp not in model.lps:
            raise ValueError(f"LP {src_lp} emitted to unknown LP {target_lp}")
        if enforce_lookahead and target_lp not in model.edges[src_lp]:
            raise ValueError(
                f"LP {src_lp} emitted to undeclared neighbor {target_lp}"
            )
        dt = _to_hypertime(delivery_time)
        if dt < event_time:
            raise ValueError("cannot emit an event in the past")
        if enforce_lookahead:
            la = model.edge_lookaheads[(src_lp, target_lp)]
            min_allowed = _add_lookahead(event_time, la)
            if dt < min_allowed:
                raise ValueError(
                    f"LP {src_lp} -> {target_lp} violated lookahead: "
                    f"delivery {dt} < {min_allowed}"
                )
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise TypeError("priority must be an integer")
        normalized.append((target_lp, dt, _clone_value(payload), priority))
    return normalized


def run_sequential_pdes(
    model: PdesModel,
    *,
    until: Scalar | None = None,
    max_events: int = 1_000_000,
) -> PdesResult:
    """Reference sequential execution backed by ``DesScheduler``.

    Simultaneous events at identical ``(HyperTime, priority)`` are dispatched in
    deterministic ``(lp_id, causal_id)`` order so sequential, conservative, and
    optimistic runs match identically.
    """

    until_macro: Fraction | None = None
    if until is not None:
        if isinstance(until, bool):
            raise TypeError("until must be a real number")
        until_macro = _as_fraction(until)

    scheduler = DesScheduler()
    states = {
        lp_id: copy.deepcopy(spec.initial_state) for lp_id, spec in model.lps.items()
    }
    trace: list[PdesEventRecord] = []

    # Bag per (time, priority) holds (lp_id, causal_id, payload, sender_lp).
    bags: dict[tuple[HyperTime, int], list[tuple[int, CausalId, Any, int | None]]] = {}

    def enqueue(
        target_lp: int,
        time: HyperTime,
        priority: int,
        payload: Any,
        sender_lp: int | None,
        causal_id: CausalId,
    ) -> None:
        key = (time, priority)
        bucket = bags.get(key)
        item = (target_lp, causal_id, payload, sender_lp)
        if bucket is None:
            bags[key] = [item]
            scheduler.schedule_at(
                time,
                f"pdes_bag_{target_lp}",
                dispatch_one,
                key,
                priority=priority,
            )
        else:
            heapq.heappush(bucket, item)
            scheduler.schedule_at(
                time,
                f"pdes_bag_{target_lp}",
                dispatch_one,
                key,
                priority=priority,
            )

    def dispatch_one(key: tuple[HyperTime, int]) -> None:
        time, priority = key
        bucket = bags[key]
        lp_id, causal_id, payload, sender_lp = heapq.heappop(bucket)
        if not bucket:
            del bags[key]
        spec = model.lps[lp_id]
        new_state, emissions = spec.handler(
            copy.deepcopy(states[lp_id]), time, _clone_value(payload), sender_lp
        )
        states[lp_id] = new_state
        trace.append(
            PdesEventRecord(
                lp_id=lp_id,
                time=time,
                priority=priority,
                payload=_clone_value(payload),
                sender_lp=sender_lp,
                causal_id=causal_id,
            )
        )
        normalized = _normalize_emissions(
            emissions, lp_id, time, model, enforce_lookahead=False
        )
        for emit_idx, (dst, dt, out_payload, out_prio) in enumerate(normalized):
            enqueue(dst, dt, out_prio, out_payload, lp_id, causal_id + (emit_idx,))

    for idx, ev in enumerate(model.initial_events):
        enqueue(ev.target_lp, ev.time, ev.priority, _clone_value(ev.payload), None, (idx,))

    if until_macro is not None:
        scheduler.run(until_macro, max_events=max_events)
    else:
        scheduler.run_until_idle(max_events=max_events)

    return PdesResult(
        trace=tuple(trace),
        final_states=states,
        telemetry=PdesTelemetry(committed_events=len(trace)),
    )


@dataclass(order=True)
class _CmbMessage:
    order_key: OrderKey
    key: EventKey = field(compare=False)
    payload: Any = field(compare=False)
    sender_lp: int | None = field(compare=False)


@dataclass
class _CmbLpState:
    spec: LogicalProcessSpec
    state: Any
    in_clocks: dict[int, HyperTime | None]
    out_clocks: dict[int, HyperTime | None]
    inbox: list[_CmbMessage] = field(default_factory=list)


class ConservativePdesEngine:
    """Chandy-Misra-Bryant (CMB) conservative PDES engine with null messages."""

    def __init__(
        self,
        model: PdesModel,
        *,
        max_events: int = 1_000_000,
        max_null_messages: int = 5_000_000,
    ) -> None:
        cycle = model.find_zero_lookahead_cycle(require_macro_progress=True)
        if cycle is not None:
            raise ValueError(
                f"zero-lookahead cycle in macro time detected in LP graph: {cycle}; "
                "positive microscopic lookahead alone cannot guarantee macro progress"
            )
        self.model = model
        self.max_events = max_events
        self.max_null_messages = max_null_messages

    def _lp_lbts(self, lp_id: int, lp_state: _CmbLpState) -> HyperTime | None:
        """Return safe lower bound on future incoming timestamps, or None if inf."""

        if not lp_state.in_clocks:
            return None
        finite = [t for t in lp_state.in_clocks.values() if t is not None]
        if not finite:
            return None
        return min(finite)

    def _effective_lookahead(
        self, lp_id: int, dst: int, lp_state: _CmbLpState, base_time: HyperTime
    ) -> HyperTime:
        static_la = self.model.edge_lookaheads[(lp_id, dst)]
        if lp_state.spec.lookahead_fn is None:
            return static_la
        dyn_la = _to_hypertime(lp_state.spec.lookahead_fn(lp_state.state, base_time))
        if dyn_la < static_la:
            raise ValueError(
                f"dynamic lookahead {dyn_la} fell below static bound {static_la}"
            )
        return dyn_la

    def run(self, *, until: Scalar | None = None) -> PdesResult:
        until_macro: Fraction | None = None
        if until is not None:
            if isinstance(until, bool):
                raise TypeError("until must be a real number")
            until_macro = _as_fraction(until)

        zero_t = HyperTime.at(0)
        lps: dict[int, _CmbLpState] = {}
        for lp_id, spec in self.model.lps.items():
            in_clocks: dict[int, HyperTime | None] = {
                src: zero_t for src in self.model.in_edges[lp_id]
            }
            out_clocks: dict[int, HyperTime | None] = {
                dst: zero_t for dst in self.model.edges[lp_id]
            }
            lps[lp_id] = _CmbLpState(
                spec=spec,
                state=copy.deepcopy(spec.initial_state),
                in_clocks=in_clocks,
                out_clocks=out_clocks,
            )

        for idx, ev in enumerate(self.model.initial_events):
            if until_macro is not None and ev.time.macro > until_macro:
                continue
            key: EventKey = (ev.time, ev.priority, ev.target_lp, (idx,))
            order_key: OrderKey = (ev.time, ((ev.priority, ev.target_lp, (idx,)),))
            heapq.heappush(
                lps[ev.target_lp].inbox,
                _CmbMessage(
                    order_key=order_key,
                    key=key,
                    payload=_clone_value(ev.payload),
                    sender_lp=None,
                ),
            )

        committed: list[tuple[OrderKey, PdesEventRecord]] = []
        null_count = 0
        processed_count = 0

        while True:
            # Check termination: if no LP has any queued real event, we are done.
            has_real_events = any(lp.inbox for lp in lps.values())
            if not has_real_events:
                break

            progressed = False

            # 1. Process all strictly safe events across LPs (event.time < LBTS).
            for lp_id in self.model.lp_ids:
                lp = lps[lp_id]
                while lp.inbox:
                    lbts = self._lp_lbts(lp_id, lp)
                    head = lp.inbox[0]
                    ev_time = head.key[0]
                    if lbts is not None and ev_time >= lbts:
                        break
                    if until_macro is not None and ev_time.macro > until_macro:
                        # Beyond horizon; drop/ignore remaining future events.
                        lp.inbox.clear()
                        break
                    msg = heapq.heappop(lp.inbox)
                    ev_time, prio, _, causal_id = msg.key
                    if processed_count >= self.max_events:
                        raise RuntimeError("ConservativePdesEngine exceeded max_events")
                    new_state, emissions = lp.spec.handler(
                        copy.deepcopy(lp.state),
                        ev_time,
                        _clone_value(msg.payload),
                        msg.sender_lp,
                    )
                    lp.state = new_state
                    committed.append(
                        (
                            msg.order_key,
                            PdesEventRecord(
                                lp_id=lp_id,
                                time=ev_time,
                                priority=prio,
                                payload=_clone_value(msg.payload),
                                sender_lp=msg.sender_lp,
                                causal_id=causal_id,
                            ),
                        )
                    )
                    processed_count += 1
                    progressed = True

                    normalized = _normalize_emissions(
                        emissions, lp_id, ev_time, self.model, enforce_lookahead=True
                    )
                    for emit_idx, (dst, dt, out_payload, out_prio) in enumerate(
                        normalized
                    ):
                        if until_macro is not None and dt.macro > until_macro:
                            continue
                        out_cid = causal_id + (emit_idx,)
                        out_key: EventKey = (
                            dt,
                            out_prio,
                            dst,
                            out_cid,
                        )
                        out_order_key: OrderKey = (
                            dt,
                            _next_order_path(
                                msg.order_key[1], ev_time, dt, out_prio, dst, out_cid
                            ),
                        )
                        heapq.heappush(
                            lps[dst].inbox,
                            _CmbMessage(
                                order_key=out_order_key,
                                key=out_key,
                                payload=out_payload,
                                sender_lp=lp_id,
                            ),
                        )

            # 2. Propagate CMB null messages along outgoing edges to advance LBTS.
            for lp_id in self.model.lp_ids:
                lp = lps[lp_id]
                lbts = self._lp_lbts(lp_id, lp)
                next_queued = lp.inbox[0].key[0] if lp.inbox else None
                if lbts is None and next_queued is None:
                    base_time: HyperTime | None = None
                elif lbts is None:
                    base_time = next_queued
                elif next_queued is None:
                    base_time = lbts
                else:
                    base_time = lbts if lbts < next_queued else next_queued

                if base_time is None:
                    # Source / quiescent LP with empty inbox and inf LBTS: never emits again.
                    for dst in self.model.edges[lp_id]:
                        if lp.out_clocks[dst] is not None:
                            lp.out_clocks[dst] = None
                            lps[dst].in_clocks[lp_id] = None
                            null_count += 1
                            progressed = True
                            if null_count > self.max_null_messages:
                                raise RuntimeError(
                                    "ConservativePdesEngine exceeded max_null_messages"
                                )
                    continue

                for dst in self.model.edges[lp_id]:
                    la = self._effective_lookahead(lp_id, dst, lp, base_time)
                    eot = _add_lookahead(base_time, la)
                    if until_macro is not None:
                        # Advance cap strictly beyond all superdense microsteps at until_macro.
                        cap = HyperTime.at(until_macro + 1)
                        if eot > cap:
                            eot = cap
                    cur_out = lp.out_clocks[dst]
                    if cur_out is not None and eot > cur_out:
                        lp.out_clocks[dst] = eot
                        lps[dst].in_clocks[lp_id] = eot
                        null_count += 1
                        progressed = True
                        if null_count > self.max_null_messages:
                            raise RuntimeError(
                                "ConservativePdesEngine exceeded max_null_messages"
                            )

            if not progressed:
                # Deadlock check: if real events remain, cycle has zero progress.
                raise RuntimeError("ConservativePdesEngine deadlocked")

        # Canonicalize committed order across causally independent LPs at equal time
        # to match sequential DesScheduler trace order exactly.
        committed.sort(key=lambda pair: pair[0])
        final_states = {lp_id: lps[lp_id].state for lp_id in self.model.lp_ids}
        return PdesResult(
            trace=tuple(rec for _, rec in committed),
            final_states=final_states,
            telemetry=PdesTelemetry(
                committed_events=len(committed),
                null_messages_sent=null_count,
            ),
        )


@dataclass(order=True)
class _TWMessage:
    order_key: OrderKey
    msg_id: int
    key: EventKey = field(compare=False)
    payload: Any = field(compare=False)
    sender_lp: int | None = field(compare=False)
    is_anti: bool = field(compare=False, default=False)


@dataclass
class _TWCheckpoint:
    order_key: OrderKey
    msg: _TWMessage
    state_before: Any
    sent: list[tuple[int, _TWMessage]]


@dataclass
class _TWLpState:
    spec: LogicalProcessSpec
    lvt: HyperTime
    state: Any
    unprocessed: list[_TWMessage] = field(default_factory=list)
    unprocessed_pos_ids: set[int] = field(default_factory=set)
    cancelled_pos_ids: set[int] = field(default_factory=set)
    pending_anti: dict[int, _TWMessage] = field(default_factory=dict)
    processed: list[_TWCheckpoint] = field(default_factory=list)
    processed_keys: dict[int, OrderKey] = field(default_factory=dict)
    lazy_pending: list[tuple[OrderKey, int, _TWMessage]] = field(default_factory=list)


class TimeWarpPdesEngine:
    """Optimistic Time Warp PDES engine with checkpoints, rollback, GVT, and fossil collection."""

    def __init__(
        self,
        model: PdesModel,
        *,
        cancellation_mode: str = "aggressive",
        schedule_policy: str = "round_robin",
        seed: int = 0,
        gvt_interval: int = 8,
        max_steps: int = 1_000_000,
    ) -> None:
        if cancellation_mode not in ("aggressive", "lazy"):
            raise ValueError("cancellation_mode must be 'aggressive' or 'lazy'")
        if schedule_policy not in ("earliest_lvt", "round_robin", "seeded_random"):
            raise ValueError(
                "schedule_policy must be 'earliest_lvt', 'round_robin', or 'seeded_random'"
            )
        if gvt_interval < 1:
            raise ValueError("gvt_interval must be >= 1")
        self.model = model
        self.cancellation_mode = cancellation_mode
        self.schedule_policy = schedule_policy
        self.seed = seed
        self.gvt_interval = gvt_interval
        self.max_steps = max_steps

    def run(self, *, until: Scalar | None = None) -> PdesResult:
        until_macro: Fraction | None = None
        if until is not None:
            if isinstance(until, bool):
                raise TypeError("until must be a real number")
            until_macro = _as_fraction(until)

        zero_t = HyperTime.at(0)
        lps: dict[int, _TWLpState] = {
            lp_id: _TWLpState(
                spec=spec,
                lvt=zero_t,
                state=copy.deepcopy(spec.initial_state),
            )
            for lp_id, spec in self.model.lps.items()
        }

        next_msg_id = 0

        def alloc_msg_id() -> int:
            nonlocal next_msg_id
            mid = next_msg_id
            next_msg_id += 1
            return mid

        # In-transit queue models asynchronous message delivery with out-of-order
        # arrivals when optimistic LPs execute ahead.
        in_transit: deque[tuple[int, _TWMessage]] = deque()
        for idx, ev in enumerate(self.model.initial_events):
            if until_macro is not None and ev.time.macro > until_macro:
                continue
            key: EventKey = (ev.time, ev.priority, ev.target_lp, (idx,))
            order_key: OrderKey = (ev.time, ((ev.priority, ev.target_lp, (idx,)),))
            msg = _TWMessage(
                order_key=order_key,
                msg_id=alloc_msg_id(),
                key=key,
                payload=_clone_value(ev.payload),
                sender_lp=None,
                is_anti=False,
            )
            in_transit.append((ev.target_lp, msg))

        committed: list[tuple[OrderKey, PdesEventRecord]] = []
        rollbacks = 0
        anti_sent = 0
        annihilations = 0
        lazy_hits = 0
        gvt_computations = 0
        fossil_collected = 0
        checkpoints_saved = 0

        def send_anti(target_lp: int, pos_msg: _TWMessage) -> None:
            nonlocal anti_sent
            anti = _TWMessage(
                order_key=pos_msg.order_key,
                msg_id=pos_msg.msg_id,
                key=pos_msg.key,
                payload=pos_msg.payload,
                sender_lp=pos_msg.sender_lp,
                is_anti=True,
            )
            in_transit.append((target_lp, anti))
            anti_sent += 1

        def peek_unprocessed(lp: _TWLpState) -> _TWMessage | None:
            while lp.unprocessed and lp.unprocessed[0].msg_id in lp.cancelled_pos_ids:
                dead = heapq.heappop(lp.unprocessed)
                lp.cancelled_pos_ids.discard(dead.msg_id)
            return lp.unprocessed[0] if lp.unprocessed else None

        def pop_unprocessed(lp: _TWLpState) -> _TWMessage | None:
            if peek_unprocessed(lp) is None:
                return None
            msg = heapq.heappop(lp.unprocessed)
            lp.unprocessed_pos_ids.discard(msg.msg_id)
            return msg

        def maybe_compact_unprocessed(lp: _TWLpState) -> None:
            if len(lp.cancelled_pos_ids) > max(64, len(lp.unprocessed_pos_ids) + 32):
                lp.unprocessed = [
                    m for m in lp.unprocessed if m.msg_id not in lp.cancelled_pos_ids
                ]
                heapq.heapify(lp.unprocessed)
                lp.cancelled_pos_ids.clear()

        def rollback_lp(lp_id: int, cut_key: OrderKey, *, inclusive: bool) -> None:
            nonlocal rollbacks
            lp = lps[lp_id]
            # Find earliest checkpoint >= cut_key (if inclusive) or > cut_key.
            if inclusive:
                split_idx = bisect.bisect_left(
                    lp.processed, cut_key, key=lambda cp: cp.order_key
                )
            else:
                split_idx = bisect.bisect_right(
                    lp.processed, cut_key, key=lambda cp: cp.order_key
                )
            if split_idx >= len(lp.processed):
                return

            rollbacks += 1
            undone = lp.processed[split_idx:]
            lp.processed = lp.processed[:split_idx]
            lp.state = undone[0].state_before
            lp.lvt = lp.processed[-1].msg.key[0] if lp.processed else zero_t

            for cp in undone:
                lp.processed_keys.pop(cp.msg.msg_id, None)
                heapq.heappush(lp.unprocessed, cp.msg)
                lp.unprocessed_pos_ids.add(cp.msg.msg_id)
                for target_lp, sent_msg in cp.sent:
                    if self.cancellation_mode == "aggressive":
                        send_anti(target_lp, sent_msg)
                    else:
                        lp.lazy_pending.append((cp.order_key, target_lp, sent_msg))

        def deliver_message(target_lp: int, msg: _TWMessage) -> None:
            nonlocal annihilations
            lp = lps[target_lp]
            if msg.is_anti:
                # 1. Check unprocessed queue for matching positive message in O(1).
                if msg.msg_id in lp.unprocessed_pos_ids:
                    lp.unprocessed_pos_ids.remove(msg.msg_id)
                    lp.cancelled_pos_ids.add(msg.msg_id)
                    annihilations += 1
                    maybe_compact_unprocessed(lp)
                    return
                # 2. Check processed log for matching positive message -> rollback!
                cp_key = lp.processed_keys.get(msg.msg_id)
                if cp_key is not None:
                    annihilations += 1
                    rollback_lp(target_lp, cp_key, inclusive=True)
                    lp.unprocessed_pos_ids.discard(msg.msg_id)
                    lp.cancelled_pos_ids.add(msg.msg_id)
                    maybe_compact_unprocessed(lp)
                    return
                # 3. Positive message not yet delivered; hold anti-message until matched.
                lp.pending_anti[msg.msg_id] = msg
                return

            # Positive message arrival: check if matching anti-message is waiting.
            if msg.msg_id in lp.pending_anti:
                lp.pending_anti.pop(msg.msg_id)
                annihilations += 1
                return

            # Straggler check against processed checkpoints using causal order_key.
            if lp.processed and msg.order_key < lp.processed[-1].order_key:
                rollback_lp(target_lp, msg.order_key, inclusive=False)
            heapq.heappush(lp.unprocessed, msg)
            lp.unprocessed_pos_ids.add(msg.msg_id)

        def flush_lazy(lp_id: int, up_to_key: OrderKey | None) -> None:
            lp = lps[lp_id]
            if not lp.lazy_pending:
                return
            remaining: list[tuple[OrderKey, int, _TWMessage]] = []
            for origin_key, dst, sent_msg in lp.lazy_pending:
                if up_to_key is None or origin_key < up_to_key:
                    send_anti(dst, sent_msg)
                else:
                    remaining.append((origin_key, dst, sent_msg))
            lp.lazy_pending = remaining

        def compute_gvt_and_fossil_collect() -> None:
            nonlocal gvt_computations, fossil_collected
            gvt_computations += 1
            min_t: HyperTime | None = None

            def consider(t: HyperTime) -> None:
                nonlocal min_t
                if min_t is None or t < min_t:
                    min_t = t

            for _, msg in in_transit:
                consider(msg.key[0])
            for lp in lps.values():
                head = peek_unprocessed(lp)
                if head is not None:
                    consider(head.key[0])
                for anti_msg in lp.pending_anti.values():
                    consider(anti_msg.key[0])
                for _, _, sent_msg in lp.lazy_pending:
                    consider(sent_msg.key[0])

            for lp in lps.values():
                keep_from = 0
                for cp in lp.processed:
                    t = cp.msg.key[0]
                    if min_t is None or t < min_t:
                        committed.append(
                            (
                                cp.order_key,
                                PdesEventRecord(
                                    lp_id=lp.spec.lp_id,
                                    time=t,
                                    priority=cp.msg.key[1],
                                    payload=_clone_value(cp.msg.payload),
                                    sender_lp=cp.msg.sender_lp,
                                    causal_id=cp.msg.key[3],
                                ),
                            )
                        )
                        lp.processed_keys.pop(cp.msg.msg_id, None)
                        keep_from += 1
                        fossil_collected += 1
                    else:
                        break
                if keep_from > 0:
                    lp.processed = lp.processed[keep_from:]

        rng = random.Random(self.seed)
        rr_cursor = 0
        steps = 0

        while True:
            # Deliver in-transit messages (in seeded or FIFO order).
            while in_transit:
                dst, msg = in_transit.popleft()
                deliver_message(dst, msg)

            ready_lps = [
                lp_id
                for lp_id in self.model.lp_ids
                if peek_unprocessed(lps[lp_id]) is not None
            ]
            if not ready_lps:
                # Flush any remaining unmatched lazy cancellations.
                any_lazy = False
                for lp_id in self.model.lp_ids:
                    if lps[lp_id].lazy_pending:
                        flush_lazy(lp_id, None)
                        any_lazy = True
                if any_lazy or in_transit:
                    continue
                if any(lp.pending_anti for lp in lps.values()):
                    raise RuntimeError("unmatched anti-message encountered at execution")
                break

            if steps >= self.max_steps:
                raise RuntimeError("TimeWarpPdesEngine exceeded max_steps")

            if self.schedule_policy == "earliest_lvt":
                chosen_id = min(
                    ready_lps,
                    key=lambda lid: (lps[lid].unprocessed[0].order_key, lid),
                )
            elif self.schedule_policy == "round_robin":
                chosen_id = ready_lps[rr_cursor % len(ready_lps)]
                rr_cursor += 1
            else:
                chosen_id = rng.choice(ready_lps)

            lp = lps[chosen_id]
            msg = pop_unprocessed(lp)
            if msg is None:
                continue

            ev_time, prio, _, causal_id = msg.key
            if until_macro is not None and ev_time.macro > until_macro:
                continue

            # Flush any lazy_pending entries strictly older than msg.order_key.
            if self.cancellation_mode == "lazy" and lp.lazy_pending:
                flush_lazy(chosen_id, msg.order_key)

            state_before = _clone_value(lp.state)
            new_state, emissions = lp.spec.handler(
                lp.state, ev_time, _clone_value(msg.payload), msg.sender_lp
            )
            lp.state = new_state
            lp.lvt = ev_time

            normalized = _normalize_emissions(
                emissions, chosen_id, ev_time, self.model, enforce_lookahead=False
            )
            sent_records: list[tuple[int, _TWMessage]] = []
            for emit_idx, (dst, dt, out_payload, out_prio) in enumerate(normalized):
                if until_macro is not None and dt.macro > until_macro:
                    continue
                out_cid = causal_id + (emit_idx,)
                out_key: EventKey = (dt, out_prio, dst, out_cid)
                out_order_key: OrderKey = (
                    dt,
                    _next_order_path(
                        msg.order_key[1], ev_time, dt, out_prio, dst, out_cid
                    ),
                )
                matched_lazy = False
                if self.cancellation_mode == "lazy" and lp.lazy_pending:
                    for idx, (orig_k, old_dst, old_msg) in enumerate(lp.lazy_pending):
                        if (
                            orig_k == msg.order_key
                            and old_dst == dst
                            and old_msg.key == out_key
                            and old_msg.payload == out_payload
                        ):
                            lp.lazy_pending.pop(idx)
                            sent_records.append((dst, old_msg))
                            lazy_hits += 1
                            matched_lazy = True
                            break
                if not matched_lazy:
                    out_msg = _TWMessage(
                        order_key=out_order_key,
                        msg_id=alloc_msg_id(),
                        key=out_key,
                        payload=out_payload,
                        sender_lp=chosen_id,
                        is_anti=False,
                    )
                    sent_records.append((dst, out_msg))
                    in_transit.append((dst, out_msg))

            if self.cancellation_mode == "lazy" and lp.lazy_pending:
                # Any remaining lazy outputs for msg.order_key were not reproduced -> send anti.
                remaining_lazy: list[tuple[OrderKey, int, _TWMessage]] = []
                for orig_k, old_dst, old_msg in lp.lazy_pending:
                    if orig_k == msg.order_key:
                        send_anti(old_dst, old_msg)
                    else:
                        remaining_lazy.append((orig_k, old_dst, old_msg))
                lp.lazy_pending = remaining_lazy

            lp.processed.append(
                _TWCheckpoint(
                    order_key=msg.order_key,
                    msg=msg,
                    state_before=state_before,
                    sent=sent_records,
                )
            )
            lp.processed_keys[msg.msg_id] = msg.order_key
            checkpoints_saved += 1
            steps += 1

            if steps % self.gvt_interval == 0:
                compute_gvt_and_fossil_collect()

        # Final GVT + fossil collection commits all remaining events.
        compute_gvt_and_fossil_collect()
        committed.sort(key=lambda pair: pair[0])
        final_states = {lp_id: lps[lp_id].state for lp_id in self.model.lp_ids}
        return PdesResult(
            trace=tuple(rec for _, rec in committed),
            final_states=final_states,
            telemetry=PdesTelemetry(
                committed_events=len(committed),
                rollbacks=rollbacks,
                anti_messages_sent=anti_sent,
                annihilations=annihilations,
                lazy_hits=lazy_hits,
                gvt_computations=gvt_computations,
                fossil_collected=fossil_collected,
                checkpoints_saved=checkpoints_saved,
            ),
        )


def check_pdes_parity(
    model: PdesModel,
    *,
    until: Scalar | None = None,
    seed: int = 42,
) -> dict[str, PdesResult]:
    """Run sequential, conservative, and optimistic engines and assert trace parity."""

    seq = run_sequential_pdes(model, until=until)
    cmb = ConservativePdesEngine(model).run(until=until)
    tw_aggr = TimeWarpPdesEngine(
        model, cancellation_mode="aggressive", schedule_policy="seeded_random", seed=seed
    ).run(until=until)
    tw_lazy = TimeWarpPdesEngine(
        model, cancellation_mode="lazy", schedule_policy="round_robin", seed=seed
    ).run(until=until)

    for label, res in (
        ("conservative", cmb),
        ("time_warp_aggressive", tw_aggr),
        ("time_warp_lazy", tw_lazy),
    ):
        if res.trace != seq.trace:
            raise AssertionError(
                f"{label} trace diverged from sequential DesScheduler reference"
            )
        if res.final_states != seq.final_states:
            raise AssertionError(
                f"{label} final_states diverged from sequential DesScheduler reference"
            )

    return {
        "sequential": seq,
        "conservative": cmb,
        "time_warp_aggressive": tw_aggr,
        "time_warp_lazy": tw_lazy,
    }


__all__ = [
    "ConservativePdesEngine",
    "InitialPdesEvent",
    "LogicalProcessSpec",
    "PdesEventRecord",
    "PdesModel",
    "PdesResult",
    "PdesTelemetry",
    "TimeWarpPdesEngine",
    "check_pdes_parity",
    "run_sequential_pdes",
]
