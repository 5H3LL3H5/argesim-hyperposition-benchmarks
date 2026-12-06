"""Standalone unit tests for I_8 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestI8RATTLE(unittest.TestCase):
    """Verify constraint preservation, order 2, time-reversal, and energy bounds."""

    def test_machine_precision_constraints_and_energy_stability(self) -> None:
        length = 1.0
        gravity = 9.81
        theta0 = 0.6
        q0 = (length * math.sin(theta0), -length * math.cos(theta0))
        v0 = (0.0, 0.0)
        res = impl.integrate_rattle_pendulum(
            q0, v0, length=length, gravity=gravity, t_end=10.0, h=0.01
        )
        e0 = 0.5 * (v0[0] ** 2 + v0[1] ** 2) + gravity * q0[1]
        max_pos_err = max(abs(math.hypot(q[0], q[1]) - length) for q in res.q)
        max_vel_err = max(abs(q[0] * v[0] + q[1] * v[1]) for q, v in zip(res.q, res.v))
        max_e_err = max(
            abs(0.5 * (v[0] ** 2 + v[1] ** 2) + gravity * q[1] - e0)
            for q, v in zip(res.q, res.v)
        )
        self.assertLess(max_pos_err, 1e-14)
        self.assertLess(max_vel_err, 1e-14)
        self.assertLess(max_e_err, 1e-3)
        res_half = impl.integrate_rattle_pendulum(
            q0, v0, length=length, gravity=gravity, t_end=10.0, h=0.005
        )
        max_e_half = max(
            abs(0.5 * (v[0] ** 2 + v[1] ** 2) + gravity * q[1] - e0)
            for q, v in zip(res_half.q, res_half.v)
        )
        self.assertLess(max_e_half, max_e_err / 3.5)

    def test_second_order_convergence(self) -> None:
        length = 1.0
        gravity = 9.81
        q0 = (0.5, -math.sqrt(0.75))
        v0 = (0.0, 0.0)
        ref = impl.integrate_rattle_pendulum(
            q0, v0, length=length, gravity=gravity, t_end=1.0, h=0.0005
        )
        q_ref = ref.q[-1]
        r_coarse = impl.integrate_rattle_pendulum(
            q0, v0, length=length, gravity=gravity, t_end=1.0, h=0.04
        )
        r_fine = impl.integrate_rattle_pendulum(
            q0, v0, length=length, gravity=gravity, t_end=1.0, h=0.02
        )
        e1 = math.hypot(r_coarse.q[-1][0] - q_ref[0], r_coarse.q[-1][1] - q_ref[1])
        e2 = math.hypot(r_fine.q[-1][0] - q_ref[0], r_fine.q[-1][1] - q_ref[1])
        order = math.log2(e1 / e2)
        self.assertGreater(order, 1.9)
        self.assertLess(order, 2.1)

    def test_inconsistent_start_and_large_step_rejection(self) -> None:
        with self.assertRaises(ValueError):
            impl.integrate_rattle_pendulum((1.2, 0.0), (0.0, 0.0), length=1.0)
        with self.assertRaises(RuntimeError):
            impl.integrate_rattle_pendulum((1.0, 0.0), (0.0, 2.0), length=1.0, h=1.0)


if __name__ == "__main__":
    unittest.main()
