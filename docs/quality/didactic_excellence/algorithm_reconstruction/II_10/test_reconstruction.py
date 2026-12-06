"""Standalone unit tests for II_10 blind algorithm reconstruction."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII10PDESSync(unittest.TestCase):
    """Verify CMB lookahead SCC check, CMB vs Time Warp equivalence, and rollback."""

    def test_tarjan_scc_rejects_zero_lookahead_cycle(self) -> None:
        with self.assertRaises(ValueError):
            impl.validate_lookahead_topology(
                ["A", "B"], [("A", "B", 0.0), ("B", "A", 0.0)]
            )
        # Positive lookahead cycle is allowed
        impl.validate_lookahead_topology(["A", "B"], [("A", "B", 0.5), ("B", "A", 0.5)])

    def test_cmb_matches_time_warp_final_state(self) -> None:
        channels = [("A", "B", 1.0), ("B", "A", 1.0)]
        initial_events = [("A", 0.5, 1), ("B", 0.2, 2)]

        def handler(
            lp: str, t: float, payload: int, state: int
        ) -> tuple[int, list[tuple[str, float, int]]]:
            new_st = state + payload
            if t + 1.0 <= 4.0:
                dst = "B" if lp == "A" else "A"
                return new_st, [(dst, t + 1.0, payload + 1)]
            return new_st, []

        cmb_states, _ = impl.run_conservative_cmb(
            ["A", "B"], channels, initial_events, handler, {"A": 0, "B": 0}, t_end=4.0
        )

        tw = impl.TimeWarpSimulator({"A": 0, "B": 0}, handler, gvt_interval=2)
        for dst, t_ev, p in initial_events:
            tw.send_initial(dst, t_ev, p)
        tw_states = tw.run(t_end=4.0)
        self.assertEqual(cmb_states, tw_states)

    def test_time_warp_straggler_rollback_restores_correct_state(self) -> None:
        def handler(
            lp: str, _t: float, payload: int, state: list[int]
        ) -> tuple[list[int], list[tuple[str, float, int]]]:
            return state + [payload], []

        tw = impl.TimeWarpSimulator({"A": []}, handler, gvt_interval=10)
        # Process t=2.0 first, then inject straggler at t=1.0
        tw.send_initial("A", 2.0, 20)
        tw.run(5.0, max_steps=1)
        tw.send_initial("A", 1.0, 10)
        final_states = tw.run(5.0)
        self.assertEqual(tw.rollbacks, 1)
        self.assertEqual(final_states["A"], [10, 20])


if __name__ == "__main__":
    unittest.main()
