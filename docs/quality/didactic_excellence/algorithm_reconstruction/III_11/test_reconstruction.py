"""Standalone unit tests for III_11 blind algorithm reconstruction."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII11OffsetFreeMPC(unittest.TestCase):
    """Verify SDA DARE residual, Dykstra projection, and offset-free disturbance rejection."""

    def test_sda_dare_exact_residual(self) -> None:
        a = [[1.0, 0.1], [0.0, 0.95]]
        b = [[0.0], [0.1]]
        q = [[10.0, 0.0], [0.0, 1.0]]
        r = [[0.1]]
        p = impl.solve_dare_sda(a, b, q, r)
        # Check DARE fixed-point residual P - (Q + A^T P A - A^T P B (R + B^T P B)^{-1} B^T P A)
        bt_p_b = sum(b[i][0] * sum(p[i][j] * b[j][0] for j in range(2)) for i in range(2))
        denom = r[0][0] + bt_p_b
        p_b = [sum(p[i][j] * b[j][0] for j in range(2)) for i in range(2)]
        at_p_b = [sum(a[j][i] * p_b[j] for j in range(2)) for i in range(2)]
        at_p_a = [
            [
                sum(a[k][i] * sum(p[k][m] * a[m][j] for m in range(2)) for k in range(2))
                for j in range(2)
            ]
            for i in range(2)
        ]
        max_res = max(
            abs(p[i][j] - (q[i][j] + at_p_a[i][j] - at_p_b[i] * at_p_b[j] / denom))
            for i in range(2)
            for j in range(2)
        )
        self.assertLess(max_res, 1e-10)

    def test_offset_free_mpc_rejects_constant_disturbance_and_respects_bounds(self) -> None:
        a = [[1.0, 0.1], [0.0, 0.9]]
        b = [[0.005], [0.1]]
        b_d = [[0.005], [0.1]]
        c_obs = [[1.0, 0.0]]
        c_track = [[1.0, 0.0]]
        c_d = [[0.0]]
        q_state = [[20.0, 0.0], [0.0, 1.0]]
        r_input = [[0.05]]

        mpc = impl.OffsetFreeMPCController(
            a=a,
            b=b,
            b_d=b_d,
            c_obs=c_obs,
            c_track=c_track,
            c_d=c_d,
            q_state=q_state,
            r_input=r_input,
            u_min=[-5.0],
            u_max=[5.0],
            du_min=[-1.0],
            du_max=[1.0],
            horizon=10,
            tau_mpc=0.05,
        )

        # Plant has unmeasured constant input disturbance d_true = 1.2
        x_true = [0.0, 0.0]
        d_true = 1.2
        u_prev = 0.0
        for step in range(90):
            y_meas = [x_true[0]]
            # Inject faulty surrogate on step 5 to verify bumpless fallback
            u_cmd, fb = mpc.step(
                y_meas,
                [1.0],
                u_surrogate=[0.0] if step == 5 else None,
                x_surr_pred=[9.0, 0.0] if step == 5 else None,
            )
            if step == 5:
                self.assertTrue(fb)
            u_val = u_cmd[0]
            self.assertGreaterEqual(u_val, -5.0 - 1e-9)
            self.assertLessEqual(u_val, 5.0 + 1e-9)
            self.assertLessEqual(abs(u_val - u_prev), 1.0 + 1e-9)
            u_prev = u_val
            x_true = [
                a[0][0] * x_true[0] + a[0][1] * x_true[1] + b[0][0] * (u_val + d_true),
                a[1][0] * x_true[0] + a[1][1] * x_true[1] + b[1][0] * (u_val + d_true),
            ]
        # Steady-state tracking error vanishes despite unknown disturbance
        self.assertAlmostEqual(x_true[0], 1.0, places=2)


if __name__ == "__main__":
    unittest.main()
