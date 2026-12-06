"""Standalone unit tests for III_3 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII3HyperTimeDES(unittest.TestCase):
    """Verify priority tie-breaking and C09 ZOH stability bound."""

    def test_c10_priority_tie_break_and_microstep_increment(self) -> None:
        kernel = impl.HyperTimeDESKernel()

        def emit_derived(item: impl.DESQueueItem) -> None:
            if item.m == 0:
                kernel.schedule_derived(item.t, item.m, item.prio, f"derived_{item.event}", lambda _x: None)

        # Schedule left (prio=2) before right (prio=1) at identical (t=1.0, m=0)
        kernel.schedule_initial(1.0, 0, 2, "left_neighbor", emit_derived)
        kernel.schedule_initial(1.0, 0, 1, "right_neighbor", emit_derived)
        trace = kernel.run(5.0)
        self.assertEqual(
            trace,
            [
                (1.0, 0, 1, "right_neighbor"),
                (1.0, 0, 2, "left_neighbor"),
                (1.0, 1, 1, "derived_right_neighbor"),
                (1.0, 1, 2, "derived_left_neighbor"),
            ],
        )

    def test_c09_zoh_analytical_stability_threshold(self) -> None:
        # satz:III_3_c09_sampling: for alpha=0.05, gamma=2, stable iff T_ab < ln(3)/0.05 ~ 21.97 s
        alpha = 0.05
        t_crit = math.log(3.0) / alpha
        self.assertLess(18.0, t_crit)
        self.assertGreater(25.0, t_crit)
        stable = impl.simulate_c09_hybrid_zoh(
            delta_h0=1.0, alpha=alpha, gamma=2.0, t_ab=18.0, t_end=300.0
        )
        unstable = impl.simulate_c09_hybrid_zoh(
            delta_h0=1.0, alpha=alpha, gamma=2.0, t_ab=25.0, t_end=400.0
        )
        self.assertLess(abs(stable[-1][1]), 0.2)
        self.assertGreater(abs(unstable[-1][1]), 2.0)


if __name__ == "__main__":
    unittest.main()
