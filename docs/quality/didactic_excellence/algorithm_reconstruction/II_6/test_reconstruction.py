"""Standalone unit tests for II_6 blind algorithm reconstruction."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII6PDEVSScheduler(unittest.TestCase):
    """Verify HyperTime causality, cancel, and Phase 1/2 Parallel-DEVS coupling."""

    def test_hypertime_order_and_past_rejection(self) -> None:
        ht0 = impl.HyperTime(Fraction(1, 2), 0)
        ht1 = ht0.after_epsilon(1)
        ht2 = ht0.after_finite(Fraction(1, 4))
        self.assertLess(ht0, ht1)
        self.assertLess(ht1, ht2)
        self.assertEqual(ht2.micro, 0)

        sched = impl.HyperTimeScheduler(ht1)
        with self.assertRaises(ValueError):
            sched.schedule_at(ht0, 0, lambda: None)

    def test_coupled_pdevs_confluent_and_zero_time_advance(self) -> None:
        # Component A emits "tick" every 1s (and once at 0+eps via ta=0 init)
        # Component B simultaneously expires at t=1 and receives "tick" -> delta_con!
        log: list[tuple[str, str]] = []

        comp_a = impl.AtomicPDEVS(
            comp_id="A",
            state=0,
            ta_fn=lambda s: Fraction(0) if s == 0 else Fraction(1),
            lambda_fn=lambda s: ["tick"] if s >= 0 else [],
            delta_int_fn=lambda s: s + 1,
            delta_ext_fn=lambda s, _e, _x: s,
            delta_con_fn=lambda s, _x: s + 1,
        )
        comp_b = impl.AtomicPDEVS(
            comp_id="B",
            state="wait",
            ta_fn=lambda s: Fraction(1) if s == "wait" else None,
            lambda_fn=lambda _s: [],
            delta_int_fn=lambda _s: (log.append(("B", "int")) or "done"),
            delta_ext_fn=lambda _s, _e, x: (log.append(("B", f"ext:{x}")) or "wait"),
            delta_con_fn=lambda _s, x: (log.append(("B", f"con:{x}")) or "done"),
        )
        coord = impl.CoupledPDEVSCoordinator({"A": comp_a, "B": comp_b}, ic=[("A", "B")])
        coord.run(Fraction(3))
        # At t=0+eps: A emits to B -> B runs delta_ext
        # At t=1: A and B both due -> Phase 1 routes tick to B -> B runs delta_con!
        self.assertEqual(log[0], ("B", "ext:['tick']"))
        self.assertEqual(log[1], ("B", "con:['tick']"))
        self.assertEqual(comp_b.state, "done")


if __name__ == "__main__":
    unittest.main()
