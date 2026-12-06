"""Standalone unit tests for II_5 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII5HybridEvents(unittest.TestCase):
    """Verify Brent ULP, StateThreshold extrema split, and C13 ZOH controller."""

    def test_state_threshold_double_crossing_from_surface(self) -> None:
        # Ball thrown upward from ground q(0)=0 with v(0)=1.0, g0=2.0
        # Large step h=1.25 overshoots apex (t=0.5, q=0.25) to q(1.25)=-0.3125
        g0 = 2.0
        hit_times: list[float] = []

        def reset_fn(t_star: float, xm: list[float]) -> tuple[str, list[float], bool]:
            hit_times.append(t_star)
            return "flight", [0.0, -0.5 * xm[1]], True

        modes = {
            "flight": impl.HybridMode(
                rhs=lambda _t, x: [x[1], -g0],
                guards=(impl.StateThreshold("ground", 0, 0.0, -1, reset_fn),),
            )
        }
        _, _, events = impl.simulate_hybrid(modes, "flight", [0.0, 1.0], (0.0, 2.0), h_step=1.25)
        self.assertEqual(len(events), 1)
        # Exact landing time is t = 1.0 s
        self.assertAlmostEqual(events[0].t_macro, 1.0, places=10)
        self.assertAlmostEqual(events[0].x_minus[1], -1.0, places=10)

    def test_brent_ulp_bracket_at_large_time(self) -> None:
        res = impl.brent_bracketed(
            lambda t: (t - 1e8) - 2.5 * math.ulp(1e8),
            1e8,
            1e8 + 50.0 * math.ulp(1e8),
            tol=1e-12,
            return_bracket=True,
        )
        self.assertIsInstance(res, impl.EventBracket)

    def test_c13_zoh_brake_timer_and_emergency_latch(self) -> None:
        # Verify brake activates after >3.0 s of small force and emergency stop latches
        m_obs = [[0.0, 0.0], [0.0, 0.0]]
        d_vec = [1.0, 0.0]
        b_vec = [0.0, 0.0]
        h_gain = [0.0, 0.0]
        res_brake = impl.run_c13_zoh_controller(
            [0.0, 0.0, 0.0, 0.0],
            m_obs=m_obs,
            d_vec=d_vec,
            b_vec=b_vec,
            h_gain=h_gain,
            v_ff=0.0,
            x_soll_fn=lambda _t: 0.0,
            fd_fn=lambda _t: 0.0,
            t_end=4.0,
            with_diagnosis=True,
        )
        bh = res_brake["brake_history"]
        assert isinstance(bh, list)
        # At k=31 (31 * 0.1 = 3.1 > 3.0) brake engages
        self.assertFalse(bh[30])
        self.assertTrue(bh[31])

        # Emergency latch when crossing x_c > 5.0
        res_emerg = impl.run_c13_zoh_controller(
            [4.95, 2.0, 0.0, 0.0],
            m_obs=m_obs,
            d_vec=d_vec,
            b_vec=b_vec,
            h_gain=h_gain,
            v_ff=0.0,
            x_soll_fn=lambda _t: 0.0,
            fd_fn=lambda _t: 0.0,
            t_end=1.0,
            with_diagnosis=True,
            continuous_guard=True,
        )
        eh = res_emerg["emerg_history"]
        assert isinstance(eh, list)
        self.assertTrue(any(eh))
        self.assertTrue(eh[-1])


if __name__ == "__main__":
    unittest.main()
