"""Blind textbook reconstruction for II_10: Conservative CMB & Optimistic Time Warp."""

from __future__ import annotations

from dataclasses import dataclass, field
import heapq
import math
from typing import Any, Callable


def tarjan_scc(nodes: list[str], edges: list[tuple[str, str]]) -> list[list[str]]:
    """Tarjan strongly connected components algorithm (alg:II_10_pdes Part A.1)."""
    adj: dict[str, list[str]] = {u: [] for u in nodes}
    for u, v in edges:
        adj.setdefault(u, []).append(v)

    idx_counter = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    sccs: list[list[str]] = []

    def strongconnect(v: str) -> None:
        nonlocal idx_counter
        indices[v] = idx_counter
        lowlink[v] = idx_counter
        idx_counter += 1
        stack.append(v)
        on_stack.add(v)
        for w in adj.get(v, ()):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])
        if lowlink[v] == indices[v]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            sccs.append(comp)

    for node in nodes:
        if node not in indices:
            strongconnect(node)
    return sccs


def validate_lookahead_topology(
    lps: list[str],
    channels: list[tuple[str, str, float]],
) -> None:
    """Reject cycles with zero lookahead via Tarjan SCC (alg:II_10_pdes Part A.1)."""
    zero_edges = [(u, v) for u, v, la in channels if la <= 0.0]
    for comp in tarjan_scc(lps, zero_edges):
        if len(comp) > 1:
            raise ValueError(f"Zero-lookahead cycle detected among LPs: {comp}")
        u = comp[0]
        if (u, u) in zero_edges:
            raise ValueError(f"Zero-lookahead self-loop detected on LP: {u}")


@dataclass(order=True)
class CMBMessage:
    """Message in conservative CMB channel."""

    timestamp: float
    is_null: bool
    payload: Any = field(compare=False)
    src: str = field(compare=False)
    dst: str = field(compare=False)


def run_conservative_cmb(
    lps: list[str],
    channels: list[tuple[str, str, float]],
    initial_events: list[tuple[str, float, Any]],
    handler: Callable[[str, float, Any, Any], tuple[Any, list[tuple[str, float, Any]]]],
    initial_states: dict[str, Any],
    t_end: float,
) -> tuple[dict[str, Any], list[tuple[float, str, Any]]]:
    """Conservative Chandy-Misra-Bryant PDES simulator (alg:II_10_pdes Part A)."""
    validate_lookahead_topology(lps, channels)
    states = dict(initial_states)
    lookahead: dict[tuple[str, str], float] = {(u, v): la for u, v, la in channels}
    in_edges: dict[str, list[str]] = {lp: [] for lp in lps}
    out_edges: dict[str, list[str]] = {lp: [] for lp in lps}
    chan_clock: dict[tuple[str, str], float] = {}
    chan_queues: dict[tuple[str, str], list[CMBMessage]] = {}
    for u, v, _ in channels:
        in_edges[v].append(u)
        out_edges[u].append(v)
        chan_clock[(u, v)] = 0.0
        chan_queues[(u, v)] = []

    local_pq: dict[str, list[tuple[float, int, Any]]] = {lp: [] for lp in lps}
    seq = 0
    for lp, t_ev, payload in initial_events:
        heapq.heappush(local_pq[lp], (t_ev, seq, payload))
        seq += 1

    trace: list[tuple[float, str, Any]] = []
    # Seed initial null messages
    for u in lps:
        t_next_u = local_pq[u][0][0] if local_pq[u] else math.inf
        lbts_u = 0.0 if in_edges[u] else t_end + 1.0
        for v in out_edges[u]:
            eot = min(lbts_u, t_next_u) + lookahead[(u, v)]
            if eot > chan_clock[(u, v)]:
                chan_clock[(u, v)] = eot
                heapq.heappush(chan_queues[(u, v)], CMBMessage(eot, True, None, u, v))

    progress = True
    while progress:
        progress = False
        for lp in lps:
            # Drain channel queues into local_pq and advance channel clocks
            for src in in_edges[lp]:
                q = chan_queues[(src, lp)]
                while q:
                    msg = heapq.heappop(q)
                    chan_clock[(src, lp)] = max(chan_clock[(src, lp)], msg.timestamp)
                    if not msg.is_null:
                        heapq.heappush(local_pq[lp], (msg.timestamp, seq, msg.payload))
                        seq += 1
                    progress = True

            lbts = (
                min(chan_clock[(src, lp)] for src in in_edges[lp])
                if in_edges[lp]
                else t_end + 1.0
            )

            while local_pq[lp] and local_pq[lp][0][0] <= min(lbts, t_end):
                t_ev, _, payload = heapq.heappop(local_pq[lp])
                trace.append((t_ev, lp, payload))
                new_state, emits = handler(lp, t_ev, payload, states[lp])
                states[lp] = new_state
                for dst, t_emit, out_payload in emits:
                    if dst == lp:
                        if t_emit < t_ev:
                            raise ValueError("Causality violation on self-emit")
                        heapq.heappush(local_pq[lp], (t_emit, seq, out_payload))
                        seq += 1
                    else:
                        la = lookahead[(lp, dst)]
                        if t_emit < t_ev + la:
                            raise ValueError(
                                f"Lookahead violation on {lp}->{dst}: {t_emit} < {t_ev + la}"
                            )
                        heapq.heappush(
                            chan_queues[(lp, dst)],
                            CMBMessage(t_emit, False, out_payload, lp, dst),
                        )
                progress = True

            t_next = local_pq[lp][0][0] if local_pq[lp] else math.inf
            for dst in out_edges[lp]:
                eot = min(min(lbts, t_end + 1.0), t_next) + lookahead[(lp, dst)]
                if eot > chan_clock[(lp, dst)] and eot <= t_end + lookahead[(lp, dst)] + 1.0:
                    chan_clock[(lp, dst)] = eot
                    heapq.heappush(
                        chan_queues[(lp, dst)], CMBMessage(eot, True, None, lp, dst)
                    )
                    progress = True

    return states, sorted(trace, key=lambda x: (x[0], x[1]))


@dataclass
class TWMessage:
    """Positive or anti-message in optimistic Time Warp."""

    msg_id: int
    timestamp: float
    src: str
    dst: str
    payload: Any
    is_anti: bool = False


@dataclass
class TWCheckpoint:
    """LP state snapshot saved before processing an event."""

    lvt: float
    state: Any
    processed_count: int


@dataclass
class TWLP:
    """Logical Process for optimistic Time Warp (alg:II_10_pdes Part B)."""

    lp_id: str
    state: Any
    lvt: float = 0.0
    unprocessed: list[TWMessage] = field(default_factory=list)
    processed: list[tuple[TWMessage, list[TWMessage]]] = field(default_factory=list)
    waiting_anti: dict[int, TWMessage] = field(default_factory=dict)
    checkpoints: list[TWCheckpoint] = field(default_factory=list)


class TimeWarpSimulator:
    """Optimistic Time Warp engine with anti-messages, rollback, and GVT."""

    def __init__(
        self,
        initial_states: dict[str, Any],
        handler: Callable[[str, float, Any, Any], tuple[Any, list[tuple[str, float, Any]]]],
        *,
        gvt_interval: int = 5,
    ) -> None:
        self.lps: dict[str, TWLP] = {
            lid: TWLP(lid, st) for lid, st in initial_states.items()
        }
        self.handler = handler
        self.gvt_interval = gvt_interval
        self.in_transit: list[TWMessage] = []
        self._msg_id = 0
        self.rollbacks = 0
        self.gvt_history: list[float] = []

    def send_initial(self, dst: str, timestamp: float, payload: Any) -> None:
        msg = TWMessage(self._msg_id, timestamp, "ENV", dst, payload, is_anti=False)
        self._msg_id += 1
        self.in_transit.append(msg)

    def _deliver(self, msg: TWMessage) -> None:
        lp = self.lps[msg.dst]
        if msg.is_anti:
            # Case 1: matching positive message in unprocessed
            for i, um in enumerate(lp.unprocessed):
                if um.msg_id == msg.msg_id and not um.is_anti:
                    lp.unprocessed.pop(i)
                    return
            # Case 2: already processed -> rollback then annihilate
            for idx, (pm, _) in enumerate(lp.processed):
                if pm.msg_id == msg.msg_id:
                    self._rollback_lp(lp, pm.timestamp)
                    # Now it is back in unprocessed -> remove it
                    lp.unprocessed = [m for m in lp.unprocessed if m.msg_id != msg.msg_id]
                    return
            # Case 3: anti-message arrived first -> wait
            lp.waiting_anti[msg.msg_id] = msg
        else:
            if msg.msg_id in lp.waiting_anti:
                del lp.waiting_anti[msg.msg_id]
                return
            if msg.timestamp < lp.lvt:
                self._rollback_lp(lp, msg.timestamp)
            lp.unprocessed.append(msg)

    def _rollback_lp(self, lp: TWLP, target_t: float) -> None:
        self.rollbacks += 1
        # Restore latest checkpoint strictly before target_t
        restore_cp = TWCheckpoint(0.0, lp.state, 0)
        keep_cps: list[TWCheckpoint] = []
        for cp in lp.checkpoints:
            if cp.lvt < target_t:
                restore_cp = cp
                keep_cps.append(cp)
        if not keep_cps and lp.checkpoints:
            # Roll back to initial checkpoint
            restore_cp = lp.checkpoints[0]
        lp.checkpoints = keep_cps
        lp.state = restore_cp.state
        lp.lvt = restore_cp.lvt

        kept_processed: list[tuple[TWMessage, list[TWMessage]]] = []
        for pm, emitted in lp.processed:
            if pm.timestamp >= target_t:
                lp.unprocessed.append(pm)
                for pos_msg in emitted:
                    anti = TWMessage(
                        pos_msg.msg_id,
                        pos_msg.timestamp,
                        pos_msg.src,
                        pos_msg.dst,
                        None,
                        is_anti=True,
                    )
                    self.in_transit.append(anti)
            else:
                kept_processed.append((pm, emitted))
        lp.processed = kept_processed

    def compute_gvt(self) -> float:
        min_lvt = min(
            min(
                [lp.lvt] + [m.timestamp for m in lp.unprocessed]
            )
            for lp in self.lps.values()
        )
        if self.in_transit:
            min_transit = min(m.timestamp for m in self.in_transit)
            return min(min_lvt, min_transit)
        return min_lvt

    def fossil_collect(self, gvt: float) -> None:
        for lp in self.lps.values():
            lp.processed = [(pm, em) for pm, em in lp.processed if pm.timestamp >= gvt]
            # Keep last checkpoint <= gvt
            before = [cp for cp in lp.checkpoints if cp.lvt <= gvt]
            after = [cp for cp in lp.checkpoints if cp.lvt > gvt]
            lp.checkpoints = (before[-1:] if before else []) + after

    def run(self, t_end: float, *, max_steps: int = 10_000) -> dict[str, Any]:
        step = 0
        while step < max_steps:
            while self.in_transit:
                msg = self.in_transit.pop(0)
                self._deliver(msg)
            candidates = [
                lp
                for lp in self.lps.values()
                if any(m.timestamp <= t_end for m in lp.unprocessed)
            ]
            if not candidates:
                break
            # Pick LP with earliest next unprocessed timestamp (or scheduler policy)
            lp = min(
                candidates,
                key=lambda obj: min(m.timestamp for m in obj.unprocessed),
            )
            lp.unprocessed.sort(key=lambda m: (m.timestamp, m.msg_id))
            msg = lp.unprocessed.pop(0)
            if msg.timestamp > t_end:
                continue
            lp.checkpoints.append(
                TWCheckpoint(lp.lvt, lp.state, len(lp.processed))
            )
            lp.lvt = msg.timestamp
            new_state, emits = self.handler(lp.lp_id, msg.timestamp, msg.payload, lp.state)
            lp.state = new_state
            emitted_msgs: list[TWMessage] = []
            for dst, t_emit, out_payload in emits:
                em = TWMessage(
                    self._msg_id, t_emit, lp.lp_id, dst, out_payload, is_anti=False
                )
                self._msg_id += 1
                emitted_msgs.append(em)
                self.in_transit.append(em)
            lp.processed.append((msg, emitted_msgs))
            step += 1
            if step % self.gvt_interval == 0:
                gvt = self.compute_gvt()
                self.gvt_history.append(gvt)
                self.fossil_collect(gvt)

        return {lp_id: lp.state for lp_id, lp in self.lps.items()}
