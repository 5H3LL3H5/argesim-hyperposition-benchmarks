"""Property-style calendar trace parity, PDES parity, and C++20 kernel tests."""

from __future__ import annotations

import concurrent.futures
import heapq
import random
import shutil
import subprocess
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

from nsa_devs.calendars import (
    BinaryHeapCalendar,
    BucketCalendar,
    CalendarEntry,
    CalendarQueue,
    CalendarScheduler,
    DaryHeapCalendar,
    EventCalendar,
    HierarchicalCalendar,
    IndexedHeapCalendar,
    LadderQueue,
    sorted_calendar_classes,
)
from nsa_devs.hypertime import HyperTime
from nsa_devs.pdes import (
    ConservativePdesEngine,
    InitialPdesEvent,
    LogicalProcessSpec,
    PdesModel,
    TimeWarpPdesEngine,
    check_pdes_parity,
    run_sequential_pdes,
)
from nsa_devs.scheduler import DesEvent, DesScheduler

from argesim_benchmarks.kernels.build_kernels import (
    CXXFLAGS,
    DEFAULT_OUT_DIR,
    KERNEL_SPECS,
    KERNELS_DIR,
    build_and_test,
)

HAS_GPP = shutil.which("g++") is not None


def _build_all_kernels_cached() -> dict[str, Path]:
    compiler = shutil.which("g++")
    if not compiler:
        raise RuntimeError("g++ not available")
    DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
    to_build: list[tuple[str, Path, Path]] = []
    paths: dict[str, Path] = {}
    for name, _args in KERNEL_SPECS:
        src = KERNELS_DIR / f"{name}.cpp"
        exe = DEFAULT_OUT_DIR / name
        paths[name] = exe
        if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime:
            to_build.append((name, src, exe))

    if to_build:
        def _compile(item: tuple[str, Path, Path]) -> None:
            _name, src, exe = item
            proc = subprocess.run(
                [compiler, *CXXFLAGS, str(src), "-o", str(exe)],
                cwd=KERNELS_DIR,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                raise AssertionError(f"compile failed for {src.name}: {proc.stderr}")

        with concurrent.futures.ThreadPoolExecutor(max_workers=len(to_build)) as pool:
            list(pool.map(_compile, to_build))
    return paths


class CalendarPropertyVerificationTests(unittest.TestCase):
    def _assert_ladder_drain(
        self, queue: LadderQueue, expected: list[CalendarEntry]
    ) -> None:
        for i, entry in enumerate(expected):
            self.assertEqual(len(queue), len(expected) - i)
            self.assertIs(queue.peek(), entry)
            self.assertIs(queue.pop(), entry)
        self.assertEqual(len(queue), 0)
        self.assertIsNone(queue.peek())
        self.assertIsNone(queue.pop())

    def test_ladder_insertion_beyond_a_nested_rung(self) -> None:
        # After the first pop, the new time fits the coarse bucket but
        # its index on the finer rung overflows binary64.
        for threshold in (2, 32):
            for unit, start, far, new_time in (
                (Fraction(1, 10000), 1, 10**310, 10**306),
                (Fraction(1, 10**310), Fraction(1, 10**310), 1, Fraction(1, 40)),
            ):
                for action in ("push", "replace", "reschedule"):
                    with self.subTest(threshold=threshold, start=start, action=action):
                        q = LadderQueue(threshold=threshold)
                        near = [
                            q.push(HyperTime.at(start + i * unit), str(i), lambda: None)
                            for i in range(threshold + 1)
                        ]
                        distant = q.push(HyperTime.at(far), "far", lambda: None)
                        self.assertIs(q.pop(), near[0])
                        self.assertGreaterEqual(len(q._rungs), 2)
                        when = HyperTime.at(new_time)
                        if action == "reschedule":
                            new = q.reschedule(distant, when)
                            self.assertIs(new, distant)
                        else:
                            if action == "replace":
                                self.assertTrue(q.cancel(distant))
                                self.assertFalse(q.cancel(distant))
                            new = q.push(when, "new", lambda: None)
                        self.assertEqual(new.time, when)
                        expected = near[1:] + [new] + ([distant] if action == "push" else [])
                        self._assert_ladder_drain(q, expected)

    def test_ladder_rounded_horizon_keeps_exact_ties_together(self) -> None:
        high = 1 + Fraction(1, 2**52)
        quarter = Fraction(1, 2**54)
        for threshold in (2, 32):
            for move in (False, True):
                for delta, old_micro, priority, first in (
                    (-quarter, 0, 1, True),  # earlier exact time beats worse priority
                    (0, 1, 1, True),  # earlier microstep wins
                    (0, 0, -1, True),  # priority wins
                    (0, 0, 0, False),  # later sequence loses
                    (quarter, 0, -1, False),  # later exact time loses
                ):
                    with self.subTest(threshold=threshold, move=move, delta=delta,
                                      old_micro=old_micro, priority=priority):
                        q = LadderQueue(threshold=threshold)
                        first_entry = q.push(HyperTime.at(1), "first", lambda: None)
                        residents = [
                            q.push(HyperTime.at(high, old_micro), str(i), lambda: None)
                            for i in range(threshold)
                        ]
                        self.assertIs(q.pop(), first_entry)
                        when = HyperTime.at(high + delta)
                        self.assertEqual(float(when.macro), float(high))
                        if move:
                            entry = q.reschedule(residents.pop(0), when, priority=priority)
                        else:
                            entry = q.push(when, "new", lambda: None, priority=priority)
                        expected = [entry] + residents if first else residents + [entry]
                        self._assert_ladder_drain(q, expected)

    def test_ladder_failed_placement_preserves_original_handles(self) -> None:
        q = LadderQueue(threshold=2)
        entries = [q.push(HyperTime.at(i), str(i), lambda: None) for i in range(5)]
        self.assertIs(q.pop(), entries[0])
        key = entries[3].sort_key()
        insert = q._insert_slot

        def fail_after_placement(slot):
            insert(slot)
            raise ArithmeticError("placement interrupted")

        with mock.patch.object(q, "_insert_slot", side_effect=fail_after_placement):
            with self.assertRaisesRegex(ArithmeticError, "placement interrupted"):
                q.push(HyperTime.at(1), "failed", lambda: None, priority=-1)
            with self.assertRaisesRegex(ArithmeticError, "placement interrupted"):
                q.reschedule(entries[3], HyperTime.at(1), priority=-2)
        self.assertEqual(entries[3].sort_key(), key)
        self.assertEqual(q.telemetry.pushes, 5)
        self.assertEqual(q.telemetry.reschedules, 0)
        self.assertTrue(q.cancel(entries[2]))
        self._assert_ladder_drain(q, [entries[1], entries[3], entries[4]])

    def test_float_overflow_does_not_move_later_events_to_earlier_buckets(self) -> None:
        # With a large finite width, epoch saturation does not mask a
        # non-monotone conversion from a huge Fraction to a smaller float.
        times = [HyperTime.at(10**power) for power in (303, 310, 311, 304, 302)]
        for calendar in (
            CalendarQueue(initial_width=1e300),
            HierarchicalCalendar(epoch_width=1e300),
            BucketCalendar(bucket_width=1e300, num_buckets=8),
            LadderQueue(threshold=2),
        ):
            with self.subTest(calendar=type(calendar).__name__):
                for i, t in enumerate(times):
                    calendar.push(t, str(i), lambda: None)
                self.assertEqual(calendar.peek().time, min(times))
                self.assertEqual([calendar.pop().time for _ in times], sorted(times))
                self.assertIsNone(calendar.pop())

    def test_calendar_resize_projects_epochs_but_keeps_exact_keys(self) -> None:
        queue = CalendarQueue(initial_buckets=4)
        below_one = HyperTime.at(1 - Fraction(1, 2**55))
        self.assertEqual(queue._epoch_of(below_one), 1)
        queue.push(HyperTime.at(1), "one", lambda: None)
        queue.push(below_one, "earlier", lambda: None)
        self.assertEqual(queue.pop().time, below_one)
        self.assertEqual(queue.pop().time, HyperTime.at(1))

        cap = 10**15
        times = [HyperTime.at(cap + i) for i in range(9, 0, -1)]
        for t in times:
            queue.push(t, "saturated", lambda: None)
        self.assertEqual(queue._width, 1)
        self.assertEqual(queue._current_epoch, cap)
        self.assertEqual(list(map(len, queue._buckets)), [9] + [0] * 7)
        self.assertEqual([queue.pop().time for _ in times], sorted(times))

    def test_hierarchical_earlier_event_within_epoch_keeps_outer_heap(self) -> None:
        calendar = HierarchicalCalendar(epoch_width=10)
        for time in (5, 7):
            calendar.push(HyperTime.at(time), f"event_{time}", lambda: None)
        self.assertEqual(calendar._epoch_heap, [0])
        self.assertEqual(calendar.peek().time, HyperTime.at(5))

        calendar.push(HyperTime.at(3), "event_3", lambda: None)
        self.assertEqual(calendar._epoch_heap, [0])
        self.assertEqual(calendar.peek().time, HyperTime.at(3))
        self.assertEqual([calendar.pop().time for _ in range(3)],
                         [HyperTime.at(time) for time in (3, 5, 7)])
        self.assertIsNone(calendar.pop())

    def test_sorted_calendar_classes_covers_all_seven_calendars(self) -> None:
        expected = {
            BinaryHeapCalendar,
            IndexedHeapCalendar,
            DaryHeapCalendar,
            CalendarQueue,
            LadderQueue,
            BucketCalendar,
            HierarchicalCalendar,
        }
        classes = sorted_calendar_classes()
        self.assertEqual(len(classes), 7)
        self.assertEqual(set(classes), expected)

    def test_randomized_stress_all_seven_calendars_match_des_scheduler(self) -> None:
        # Property-style deterministic stress test: >600 schedule/cancel/reschedule/pop
        # operations across macro+micro HyperTime and priorities.
        def noop(*_args: object) -> None:
            return None

        for seed in (1337, 2026):
            rng = random.Random(seed)
            ops: list[tuple[object, ...]] = []
            # Maintain exact shadow heap so generated pop/cancel/reschedule ops
            # only target currently live slots.
            active_slots: dict[int, tuple[HyperTime, int, int]] = {}
            shadow_heap: list[tuple[HyperTime, int, int, int]] = []
            next_slot_id = 0
            next_seq = 0
            current_macro = Fraction(0)

            for step in range(650):
                choice = rng.random()
                if not active_slots or choice < 0.48:
                    if step % 17 == 0:
                        macro = current_macro + Fraction(rng.randint(20, 80), 1)
                    elif step % 5 == 0:
                        macro = current_macro
                    else:
                        macro = current_macro + Fraction(rng.randint(0, 12), 4)
                    micro = rng.randint(0, 5)
                    prio = rng.randint(-3, 3)
                    name = f"ev_{next_slot_id}"
                    ht = HyperTime(macro, micro)
                    ops.append(("push", next_slot_id, macro, micro, prio, name))
                    active_slots[next_slot_id] = (ht, prio, next_seq)
                    heapq.heappush(shadow_heap, (ht, prio, next_seq, next_slot_id))
                    next_slot_id += 1
                    next_seq += 1
                elif choice < 0.68:
                    slot_id = rng.choice(tuple(active_slots.keys()))
                    del active_slots[slot_id]
                    ops.append(("cancel", slot_id))
                elif choice < 0.88:
                    slot_id = rng.choice(tuple(active_slots.keys()))
                    if rng.random() < 0.25:
                        macro = current_macro + Fraction(rng.randint(15, 60), 1)
                    else:
                        macro = current_macro + Fraction(rng.randint(0, 10), 4)
                    micro = rng.randint(0, 5)
                    prio = rng.randint(-3, 3)
                    ht = HyperTime(macro, micro)
                    active_slots[slot_id] = (ht, prio, next_seq)
                    heapq.heappush(shadow_heap, (ht, prio, next_seq, slot_id))
                    next_seq += 1
                    ops.append(("reschedule", slot_id, macro, micro, prio))
                else:
                    while shadow_heap:
                        ht, prio, seq, sid = heapq.heappop(shadow_heap)
                        if active_slots.get(sid) == (ht, prio, seq):
                            del active_slots[sid]
                            break
                    ops.append(("pop",))
                    if step % 10 == 0:
                        current_macro += Fraction(1, 2)

            # Reference trace using DesScheduler directly.
            des = DesScheduler()
            des_handles: dict[int, DesEvent] = {}
            des_trace: list[tuple[HyperTime, int, int, str]] = []

            for op in ops:
                kind = op[0]
                if kind == "push":
                    _, slot_id, macro, micro, prio, name = op
                    ev = des.schedule_at(
                        HyperTime(macro, micro), str(name), noop, priority=int(prio)
                    )
                    des_handles[int(slot_id)] = ev
                elif kind == "cancel":
                    _, slot_id = op
                    ev = des_handles.pop(int(slot_id))
                    des.cancel(ev)
                elif kind == "reschedule":
                    _, slot_id, macro, micro, prio = op
                    old_ev = des_handles[int(slot_id)]
                    des.cancel(old_ev)
                    new_ev = des.schedule_at(
                        HyperTime(macro, micro),
                        old_ev.name,
                        noop,
                        priority=int(prio),
                    )
                    des_handles[int(slot_id)] = new_ev
                elif kind == "pop":
                    while des.events:
                        top = des.events[0]
                        if top.cancelled:
                            heapq.heappop(des.events)
                            continue
                        popped = heapq.heappop(des.events)
                        des_trace.append(
                            (popped.time, popped.priority, popped.sequence, popped.name)
                        )
                        for k, v in list(des_handles.items()):
                            if v is popped:
                                del des_handles[k]
                                break
                        break

            # Drain remaining events in DesScheduler.
            while des.events:
                popped = heapq.heappop(des.events)
                if popped.cancelled:
                    continue
                des_trace.append((popped.time, popped.priority, popped.sequence, popped.name))

            self.assertGreater(len(des_trace), 100)

            for cal_cls in sorted_calendar_classes():
                cal: EventCalendar = cal_cls()
                handles: dict[int, CalendarEntry] = {}
                trace: list[tuple[HyperTime, int, int, str]] = []

                for op in ops:
                    kind = op[0]
                    if kind == "push":
                        _, slot_id, macro, micro, prio, name = op
                        entry = cal.push(
                            HyperTime(macro, micro), str(name), noop, priority=int(prio)
                        )
                        handles[int(slot_id)] = entry
                    elif kind == "cancel":
                        _, slot_id = op
                        entry = handles.pop(int(slot_id))
                        self.assertTrue(cal.cancel(entry))
                        # Idempotent second cancel must return False.
                        self.assertFalse(cal.cancel(entry))
                    elif kind == "reschedule":
                        _, slot_id, macro, micro, prio = op
                        entry = handles[int(slot_id)]
                        cal.reschedule(
                            entry, HyperTime(macro, micro), priority=int(prio)
                        )
                    elif kind == "pop":
                        peeked = cal.peek()
                        popped = cal.pop()
                        self.assertEqual(peeked, popped)
                        if popped is not None:
                            trace.append(
                                (popped.time, popped.priority, popped.sequence, popped.name)
                            )
                            for k, v in list(handles.items()):
                                if v is popped:
                                    del handles[k]
                                    break
                    self.assertEqual(len(cal), len(handles))

                while not cal.is_empty():
                    popped = cal.pop()
                    assert popped is not None
                    trace.append(
                        (popped.time, popped.priority, popped.sequence, popped.name)
                    )

                self.assertEqual(
                    trace,
                    des_trace,
                    msg=f"{cal_cls.__name__} diverged from DesScheduler (seed={seed})",
                )

    def test_calendar_scheduler_dynamic_cascade_matches_des_scheduler(self) -> None:
        def run_cascade(scheduler: DesScheduler | CalendarScheduler) -> list[tuple[HyperTime, str, int]]:
            log: list[tuple[HyperTime, str, int]] = []
            pending: list[object] = []

            def step_handler(tag: str, count: int) -> None:
                log.append((scheduler.time, tag, count))
                if count < 5:
                    scheduler.schedule(
                        0,
                        f"{tag}_micro",
                        step_handler,
                        f"{tag}m",
                        count + 1,
                        microsteps=1,
                        priority=1,
                    )
                    tok = scheduler.schedule(
                        Fraction(1, 2),
                        f"{tag}_macro",
                        step_handler,
                        tag,
                        count + 2,
                        priority=0,
                    )
                    pending.append(tok)
                    if len(pending) >= 3 and count % 2 == 0:
                        scheduler.cancel(pending.pop(0))

            scheduler.schedule_at(HyperTime.at(0), "seed_a", step_handler, "A", 0, priority=0)
            scheduler.schedule_at(HyperTime.at(0), "seed_b", step_handler, "B", 0, priority=-1)
            scheduler.run(Fraction(4, 1))
            return log

        ref_log = run_cascade(DesScheduler())
        self.assertGreater(len(ref_log), 10)
        for cal_cls in sorted_calendar_classes():
            got = run_cascade(CalendarScheduler(cal_cls()))
            self.assertEqual(got, ref_log, msg=f"{cal_cls.__name__} cascade mismatch")

    def test_bucket_calendar_rewindows_long_horizon_and_compacts_reschedules(self) -> None:
        # M7-D-008: BucketCalendar must re-window far-future events out of _overflow.
        def noop(*_args: object) -> None:
            return None

        bcal = BucketCalendar(bucket_width=1.0, num_buckets=16, start_macro=0)
        for idx in range(60):
            bcal.push(HyperTime.at(Fraction(1000 + idx, 2)), f"far_{idx}", noop)
        self.assertIsNotNone(bcal.pop())
        self.assertGreater(bcal.telemetry.resizes, 0)
        self.assertEqual(len(bcal._overflow), 0)

        # M7-D-009: Repeated reschedule() at constant live count keeps slots bounded.
        for cal_cls in (CalendarQueue, LadderQueue, BucketCalendar):
            with self.subTest(calendar=cal_cls.__name__):
                cal = cal_cls()
                entries = [
                    cal.push(HyperTime.at(Fraction(i, 10)), f"ev_{i}", noop)
                    for i in range(10)
                ]
                for step in range(400):
                    entry = entries[step % len(entries)]
                    cal.reschedule(entry, HyperTime.at(Fraction(step + 20, 10)))
                self.assertEqual(len(cal), 10)
                self.assertLessEqual(cal._slot_count, 2 * len(cal) + 64)
                popped_times = []
                while not cal.is_empty():
                    ev = cal.pop()
                    assert ev is not None
                    popped_times.append(ev.time)
                self.assertEqual(popped_times, sorted(popped_times))

    def test_ladder_queue_splits_bottom_when_rungs_exist(self) -> None:
        def noop(*_args: object) -> None:
            return None

        lq = LadderQueue(threshold=8, max_rungs=4, max_buckets=32)
        for i in range(25):
            lq.push(HyperTime.at(100 + i), f"hi_{i}", noop)
        # Trigger rung creation from top.
        first = lq.pop()
        assert first is not None
        self.assertEqual(first.time, HyperTime.at(100))
        self.assertTrue(lq._rungs)
        # Push > 2*threshold events strictly earlier than active rung horizon.
        for i in range(20):
            lq.push(HyperTime.at(Fraction(i, 2)), f"lo_{i}", noop)
        self.assertEqual(len(lq._bottom), 0)
        self.assertGreaterEqual(len(lq._rungs), 2)
        times = []
        while not lq.is_empty():
            ev = lq.pop()
            assert ev is not None
            times.append(ev.time)
        self.assertEqual(times, sorted(times))


class PdesParityVerificationTests(unittest.TestCase):
    def test_acyclic_pipeline_and_diamond_dag_pdes_parity(self) -> None:
        def stage_handler(
            state: list[int], t: HyperTime, payload: tuple[int, int], sender: int | None
        ) -> tuple[list[int], list[tuple[int, HyperTime, tuple[int, int], int]]]:
            val, tag = payload
            next_state = [*state, val + tag]
            emissions: list[tuple[int, HyperTime, tuple[int, int], int]] = []
            if len(next_state) == 1:
                pass
            if sender is None:
                # Source LP 0 fans out to LP 1 (macro delay) and LP 2 (microstep delay).
                emissions.append((1, t.after_finite(Fraction(1, 2)), (val + 1, tag), 0))
                emissions.append((2, t.after_epsilon(2), (val + 2, tag), 1))
            elif sender == 0 and tag % 2 == 0:
                emissions.append((3, t.after_finite(1), (val * 2, tag + 1), -1))
            elif sender == 0:
                emissions.append((3, t.after_finite(1), (val + 5, tag + 1), 0))
            return next_state, emissions

        lps = (
            LogicalProcessSpec(
                0,
                [],
                stage_handler,
                lookahead=HyperTime(Fraction(0), 2),
                out_neighbors=(1, 2),
            ),
            LogicalProcessSpec(
                1,
                [],
                stage_handler,
                lookahead=HyperTime.at(1),
                out_neighbors=(3,),
            ),
            LogicalProcessSpec(
                2,
                [],
                stage_handler,
                lookahead=HyperTime(Fraction(0), 1),
                out_neighbors=(3,),
            ),
            LogicalProcessSpec(3, [], stage_handler, lookahead=HyperTime.at(1), out_neighbors=()),
        )
        init = (
            InitialPdesEvent(0, HyperTime.at(0), (10, 0), priority=0),
            InitialPdesEvent(0, HyperTime.at(1), (20, 1), priority=-1),
            InitialPdesEvent(0, HyperTime(Fraction(1), 1), (30, 2), priority=0),
        )
        model = PdesModel(lps, init)
        results = check_pdes_parity(model, seed=77)
        self.assertGreater(len(results["sequential"].trace), 6)

    def test_cyclic_feedback_ring_pdes_parity_and_time_warp_modes(self) -> None:
        # 3-LP cyclic feedback ring with asymmetric delays & dynamic lookahead
        # designed to trigger Time Warp rollbacks + both aggressive and lazy modes.
        def ring_handler(
            state: dict[str, int], t: HyperTime, payload: int, _sender: int | None
        ) -> tuple[dict[str, int], list[tuple[int, HyperTime, int, int]]]:
            hop = payload
            new_state = {
                "count": state["count"] + 1,
                "acc": state["acc"] + hop * (state["lp"] + 1),
            }
            new_state["lp"] = state["lp"]
            emissions: list[tuple[int, HyperTime, int, int]] = []
            if hop > 0:
                nxt = (state["lp"] + 1) % 3
                delay = Fraction(1, 2) if state["lp"] == 0 else Fraction(1, 1)
                emissions.append((nxt, t.after_finite(delay), hop - 1, hop % 2))
                if state["lp"] == 1 and hop >= 2:
                    # Cross-feedback to LP 0 with larger delay creates straggler opportunities.
                    emissions.append((0, t.after_finite(Fraction(3, 2)), hop - 2, -1))
            return new_state, emissions

        lps = (
            LogicalProcessSpec(
                0,
                {"lp": 0, "count": 0, "acc": 0},
                ring_handler,
                lookahead=HyperTime.at(Fraction(1, 2)),
                out_neighbors=(1,),
                lookahead_fn=lambda _st, _t: HyperTime.at(Fraction(1, 2)),
            ),
            LogicalProcessSpec(
                1,
                {"lp": 1, "count": 0, "acc": 0},
                ring_handler,
                lookahead=HyperTime.at(1),
                out_neighbors=(2, 0),
            ),
            LogicalProcessSpec(
                2,
                {"lp": 2, "count": 0, "acc": 0},
                ring_handler,
                lookahead=HyperTime.at(1),
                out_neighbors=(0,),
            ),
        )
        init = (
            InitialPdesEvent(0, HyperTime.at(3), 3, priority=0),
            InitialPdesEvent(1, HyperTime.at(0), 4, priority=0),
            InitialPdesEvent(2, HyperTime.at(Fraction(1, 4)), 4, priority=1),
        )
        model = PdesModel(lps, init)
        seq = run_sequential_pdes(model, until=10)
        cmb = ConservativePdesEngine(model).run(until=10)
        self.assertEqual(cmb.trace, seq.trace)
        self.assertEqual(cmb.final_states, seq.final_states)
        self.assertGreater(cmb.telemetry.null_messages_sent, 0)

        for mode in ("aggressive", "lazy"):
            for policy in ("earliest_lvt", "round_robin", "seeded_random"):
                tw = TimeWarpPdesEngine(
                    model,
                    cancellation_mode=mode,
                    schedule_policy=policy,
                    seed=123,
                    gvt_interval=4,
                ).run(until=10)
                self.assertEqual(tw.trace, seq.trace, msg=f"mode={mode}, policy={policy}")
                self.assertEqual(tw.final_states, seq.final_states)

        # Verify Time Warp under round_robin actually exercises rollback machinery on this ring.
        tw_rr = TimeWarpPdesEngine(
            model, cancellation_mode="aggressive", schedule_policy="round_robin", gvt_interval=4
        ).run(until=10)
        self.assertGreater(tw_rr.telemetry.rollbacks, 0)

    def test_conservative_pdes_rejects_zero_lookahead_cycles(self) -> None:
        def noop_lp(state: int, _t: HyperTime, _p: object, _s: int | None):
            return state, ()

        # 1. Self-loop with zero lookahead.
        self_loop = PdesModel(
            (LogicalProcessSpec(0, 0, noop_lp, lookahead=HyperTime.at(0), out_neighbors=(0,)),),
            (),
        )
        with self.assertRaisesRegex(ValueError, "zero-lookahead cycle"):
            ConservativePdesEngine(self_loop)

        # 2. 3-LP zero-lookahead cycle.
        ring_zero = PdesModel(
            (
                LogicalProcessSpec(0, 0, noop_lp, lookahead=HyperTime.at(0), out_neighbors=(1,)),
                LogicalProcessSpec(1, 0, noop_lp, lookahead=HyperTime.at(0), out_neighbors=(2,)),
                LogicalProcessSpec(2, 0, noop_lp, lookahead=HyperTime.at(0), out_neighbors=(0,)),
            ),
            (),
        )
        with self.assertRaisesRegex(ValueError, "zero-lookahead cycle"):
            ConservativePdesEngine(ring_zero)

    def test_conservative_pdes_horizon_accepts_until_microsteps_and_unbounded(self) -> None:
        # M7-D-006: Events at HyperTime(until_macro, micro >= 1) must not deadlock CMB.
        def micro_handler(
            state: list[tuple[int, HyperTime]],
            t: HyperTime,
            payload: str,
            _sender: int | None,
        ) -> tuple[list[tuple[int, HyperTime]], list[tuple[int, HyperTime, str, int]]]:
            next_state = [*state, (len(state), t)]
            emissions: list[tuple[int, HyperTime, str, int]] = []
            if payload == "start":
                emissions.append((1, HyperTime(Fraction(5), 1), "step1", 0))
            elif payload == "step1":
                emissions.append((0, HyperTime(Fraction(5), 3), "step2", 0))
            return next_state, emissions

        model = PdesModel(
            (
                LogicalProcessSpec(
                    0,
                    [],
                    micro_handler,
                    lookahead=HyperTime(Fraction(1, 2), 1),
                    out_neighbors=(1,),
                ),
                LogicalProcessSpec(
                    1,
                    [],
                    micro_handler,
                    lookahead=HyperTime(Fraction(0), 2),
                    out_neighbors=(0,),
                ),
            ),
            (
                InitialPdesEvent(0, HyperTime(Fraction(4), 0), "start"),
                InitialPdesEvent(1, HyperTime(Fraction(5), 2), "direct_micro"),
            ),
        )
        res = check_pdes_parity(model, until=5, seed=19)
        self.assertEqual(len(res["conservative"].trace), 4)
        self.assertEqual(res["conservative"].trace[-1].time, HyperTime(Fraction(5), 3))

        # M7-C-008: Unbounded (until=None) with source LP reaching macro > 10**12.
        def source_handler(
            state: int, t: HyperTime, payload: str, _sender: int | None
        ) -> tuple[int, list[tuple[int, HyperTime, str, int]]]:
            if payload == "kick":
                return state + 1, [(1, t.after_finite(1), "deliver", 0)]
            return state + 1, []

        far_macro = 10**12 + 50
        far_model = PdesModel(
            (
                LogicalProcessSpec(
                    0, 0, source_handler, lookahead=HyperTime.at(1), out_neighbors=(1,)
                ),
                LogicalProcessSpec(
                    1, 0, source_handler, lookahead=HyperTime.at(1), out_neighbors=()
                ),
            ),
            (
                InitialPdesEvent(0, HyperTime.at(1), "kick"),
                InitialPdesEvent(1, HyperTime.at(far_macro), "far"),
            ),
        )
        far_res = check_pdes_parity(far_model, until=None, seed=11)
        self.assertEqual(far_res["conservative"].final_states, {0: 1, 1: 2})
        self.assertEqual(far_res["conservative"].trace[-1].time, HyperTime.at(far_macro))

    def test_time_warp_defers_case3_anti_message_and_maintains_parity(self) -> None:
        # M7-D-007: Ensure anti-messages arriving before positive partners do not crash.
        def cascade_handler(
            state: int, t: HyperTime, payload: int, _sender: int | None
        ) -> tuple[int, list[tuple[int, HyperTime, int, int]]]:
            emissions: list[tuple[int, HyperTime, int, int]] = []
            if payload > 0:
                emissions.append((1, t.after_finite(Fraction(1, 2)), payload - 1, 0))
            return state + payload, emissions

        def relay_handler(
            state: int, t: HyperTime, payload: int, _sender: int | None
        ) -> tuple[int, list[tuple[int, HyperTime, int, int]]]:
            emissions: list[tuple[int, HyperTime, int, int]] = []
            if payload > 1:
                emissions.append((0, t.after_finite(Fraction(1, 4)), payload - 1, 0))
            return state + payload + 1, emissions

        model = PdesModel(
            (
                LogicalProcessSpec(
                    0, 0, cascade_handler, lookahead=HyperTime.at(Fraction(1, 2)), out_neighbors=(1,)
                ),
                LogicalProcessSpec(
                    1, 0, relay_handler, lookahead=HyperTime.at(Fraction(1, 4)), out_neighbors=(0,)
                ),
            ),
            (
                InitialPdesEvent(0, HyperTime.at(1), 5),
                InitialPdesEvent(0, HyperTime.at(0), 2),
                InitialPdesEvent(1, HyperTime.at(Fraction(1, 2)), 3),
            ),
        )
        res = check_pdes_parity(model, until=6, seed=7)
        self.assertEqual(res["time_warp_aggressive"].trace, res["sequential"].trace)

    def test_time_warp_preserves_causality_for_same_time_lower_priority_self_emission(
        self,
    ) -> None:
        # PR#100-5: A handler emitting to itself at the same HyperTime with numerically
        # lower priority must NOT roll back its own parent in an infinite loop.
        def self_emit_handler(
            state: list[str], t: HyperTime, payload: str, _sender: int | None
        ) -> tuple[list[str], list[tuple[int, HyperTime, str, int]]]:
            next_state = [*state, payload]
            emissions: list[tuple[int, HyperTime, str, int]] = []
            if payload == "A":
                emissions.append((0, t, "child_eq", 0))
                emissions.append((0, t, "child_lo", -1))
                emissions.append((1, t, "cross_hi", 1))
            elif payload == "child_lo":
                emissions.append((0, t, "grand_lo", -5))
            return next_state, emissions

        def peer_handler(
            state: list[str], _t: HyperTime, payload: str, _sender: int | None
        ) -> tuple[list[str], list[tuple[int, HyperTime, str, int]]]:
            return [*state, payload], []

        model = PdesModel(
            (
                LogicalProcessSpec(
                    0, [], self_emit_handler, lookahead=HyperTime.at(0), out_neighbors=(0, 1)
                ),
                LogicalProcessSpec(
                    1, [], peer_handler, lookahead=HyperTime.at(0), out_neighbors=()
                ),
            ),
            (
                InitialPdesEvent(0, HyperTime.at(1), "A", priority=0),
                InitialPdesEvent(0, HyperTime.at(1), "A2", priority=0),
                InitialPdesEvent(0, HyperTime.at(1), "B", priority=1),
            ),
        )
        seq = run_sequential_pdes(model, until=5)
        self.assertEqual(
            [r.payload for r in seq.trace],
            ["A", "child_lo", "grand_lo", "child_eq", "A2", "B", "cross_hi"],
        )
        for policy in ("earliest_lvt", "round_robin", "seeded_random"):
            for mode in ("aggressive", "lazy"):
                tw = TimeWarpPdesEngine(
                    model, cancellation_mode=mode, schedule_policy=policy, seed=13
                ).run(until=5)
                self.assertEqual(tw.trace, seq.trace, msg=f"mode={mode}, policy={policy}")
                self.assertEqual(tw.final_states, seq.final_states)

    def test_pdes_isolates_mutable_emitted_payloads_from_subsequent_state_mutation(
        self,
    ) -> None:
        # PR #105 Codex P1: Mutating state in place after emitting it as a payload
        # must not corrupt previously sent messages in flight or on rollback.
        def source_handler(
            state: list[int], t: HyperTime, payload: int, _sender: int | None
        ) -> tuple[list[int], list[tuple[int, HyperTime, list[int], int]]]:
            state.append(payload)
            emissions: list[tuple[int, HyperTime, list[int], int]] = []
            if payload == 1:
                emissions.append((1, HyperTime.at(10), state, 0))
            return state, emissions

        def receiver_handler(
            state: list[list[int]], _t: HyperTime, payload: list[int], _sender: int | None
        ) -> tuple[list[list[int]], list[tuple[int, HyperTime, list[int], int]]]:
            payload_copy = [*payload]
            payload.append(999)
            return [*state, payload_copy], []

        model = PdesModel(
            (
                LogicalProcessSpec(
                    0, [], source_handler, lookahead=HyperTime.at(1), out_neighbors=(1,)
                ),
                LogicalProcessSpec(
                    1, [], receiver_handler, lookahead=HyperTime.at(1), out_neighbors=()
                ),
            ),
            (
                InitialPdesEvent(0, HyperTime.at(0), 1),
                InitialPdesEvent(0, HyperTime.at(1), 2),
            ),
        )
        seq = run_sequential_pdes(model, until=12)
        self.assertEqual(seq.final_states[0], [1, 2])
        self.assertEqual(seq.final_states[1], [[1]])

        cmb = ConservativePdesEngine(model).run(until=12)
        self.assertEqual(cmb.final_states[0], [1, 2])
        self.assertEqual(cmb.final_states[1], [[1]])

        for policy in ("earliest_lvt", "round_robin", "seeded_random"):
            for mode in ("aggressive", "lazy"):
                tw = TimeWarpPdesEngine(
                    model, cancellation_mode=mode, schedule_policy=policy, seed=5
                ).run(until=12)
                self.assertEqual(tw.final_states[0], [1, 2], msg=f"{mode}/{policy}")
                self.assertEqual(tw.final_states[1], [[1]], msg=f"{mode}/{policy}")
                self.assertEqual(tw.trace, seq.trace, msg=f"{mode}/{policy}")


@unittest.skipUnless(HAS_GPP, "g++ is required for C++20 kernel build and self-test")
class CppKernelsBuildAndSelfTest(unittest.TestCase):
    def test_build_kernels_missing_compiler_reports_env_blocker(self) -> None:
        with mock.patch("shutil.which", return_value=None):
            report = build_and_test(out_dir=DEFAULT_OUT_DIR, run_tests=False)
        self.assertEqual(report["exit_code"], 2)
        self.assertEqual(report["status"], "env_blocker")

    def test_all_four_cpp20_kernels_compile_and_pass_self_checks(self) -> None:
        bins = _build_all_kernels_cached()
        expected_names = {"rhs_vertrag", "calendar_bench", "cavity_d2q9", "gruppen_qss34"}
        self.assertEqual(set(bins.keys()), expected_names)

        outputs: dict[str, str] = {}
        for name, args in KERNEL_SPECS:
            proc = subprocess.run(
                [str(bins[name]), *args],
                cwd=KERNELS_DIR,
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, msg=f"{name} failed: {proc.stderr}")
            outputs[name] = proc.stdout

        self.assertIn("rhs_vertrag_self_check=PASS", outputs["rhs_vertrag"])
        self.assertIn("calendar_bench_self_check=PASS", outputs["calendar_bench"])
        self.assertIn("aos_soa_max_rho_diff=", outputs["cavity_d2q9"])
        self.assertIn("qss3_aos_soa_max_diff=", outputs["gruppen_qss34"])
        self.assertIn("qss4_aos_soa_max_diff=", outputs["gruppen_qss34"])

        # M7-D-P2-001: Verify fast O(N^2 log N) DST-I on power-of-2 grid (n=17 -> M=16)
        # and BucketCalendar sliding-window overflow promotion on long-horizon workload.
        qss_17 = subprocess.run(
            [str(bins["gruppen_qss34"]), "--self-check", "--n", "17", "--t-end", "0.05"],
            cwd=KERNELS_DIR,
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        )
        diffs: dict[str, float] = {}
        for line in qss_17.stdout.splitlines():
            for key in ("qss3_aos_soa_max_diff=", "qss4_aos_soa_max_diff="):
                if line.startswith(key):
                    diffs[key] = float(line.split("=", 1)[1].strip())
        self.assertIn("qss3_aos_soa_max_diff=", diffs)
        self.assertIn("qss4_aos_soa_max_diff=", diffs)
        self.assertLessEqual(diffs["qss3_aos_soa_max_diff="], 1.0e-14)
        self.assertLessEqual(diffs["qss4_aos_soa_max_diff="], 1.0e-14)

        cal_uni = subprocess.run(
            [str(bins["calendar_bench"]), "--workload", "uniform", "--events", "4000"],
            cwd=KERNELS_DIR,
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        )
        bucket_lines = [
            ln for ln in cal_uni.stdout.splitlines() if ln.startswith("calendar=BucketCalendar ")
        ]
        self.assertEqual(len(bucket_lines), 1)
        self.assertNotIn("resizes=0 ", bucket_lines[0])


if __name__ == "__main__":
    unittest.main()
