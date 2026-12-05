"""Standalone unit tests for II_9 blind algorithm reconstruction."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path
import random
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII9EventCalendars(unittest.TestCase):
    """Differential oracle tests across d-ary heap, CalendarQueue, and LadderQueue."""

    def test_differential_equivalence_across_all_three_calendars(self) -> None:
        rng = random.Random(12345)
        dary = impl.IntrusiveDaryHeap(arity=4)
        cal = impl.CalendarQueue(nbuckets_min=4)
        lad = impl.LadderQueue(threshold=8)

        handles_d = []
        handles_c = []
        handles_l = []
        for idx in range(120):
            macro = Fraction(rng.randint(0, 40), rng.choice([1, 2, 3, 5]))
            micro = rng.randint(0, 2)
            prio = rng.randint(0, 3)
            payload = f"ev_{idx}"
            handles_d.append(dary.push(macro, micro, prio, payload))
            handles_c.append(cal.push(macro, micro, prio, payload))
            handles_l.append(lad.push(macro, micro, prio, payload))

        # Cancel a subset deterministically
        for idx in range(0, 120, 7):
            dary.cancel(handles_d[idx])
            cal.cancel(handles_c[idx])
            lad.cancel(handles_l[idx])

        out_d = [dary.pop().sort_key for _ in range(len(dary))]
        out_c = [cal.pop().sort_key for _ in range(len(cal))]
        out_l = [lad.pop().sort_key for _ in range(len(lad))]

        self.assertEqual(out_d, out_c)
        self.assertEqual(out_d, out_l)
        self.assertEqual(out_d, sorted(out_d))

    def test_dary_in_place_reschedule_preserves_heap_order(self) -> None:
        dary = impl.IntrusiveDaryHeap(arity=3)
        h1 = dary.push(Fraction(5), 0, 0, "a")
        h2 = dary.push(Fraction(1), 0, 0, "b")
        h3 = dary.push(Fraction(3), 0, 0, "c")
        dary.reschedule(h1, Fraction(0), 0, 0)
        dary.reschedule(h2, Fraction(10), 0, 0)
        self.assertEqual(dary.pop().payload, "a")
        self.assertEqual(dary.pop().payload, "c")
        self.assertEqual(dary.pop().payload, "b")
        with self.assertRaises(KeyError):
            dary.reschedule(h3, Fraction(2), 0, 0)


if __name__ == "__main__":
    unittest.main()
