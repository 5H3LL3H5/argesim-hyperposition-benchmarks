"""Pure-NumPy verification tests for POD/Galerkin ROM, observers, MPC, and C13 crane."""

from __future__ import annotations

import importlib.util
import unittest

NUMPY_AVAILABLE = importlib.util.find_spec("numpy") is not None


@unittest.skipUnless(NUMPY_AVAILABLE, "requires NumPy")
class ControlAndROMTests(unittest.TestCase):
    def test_pod_orthogonality_and_eckart_young_bound(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.rom import compute_pod

        rng = np.random.default_rng(123)
        x_grid = np.linspace(0.0, 1.0, 40)
        modes = np.stack(
            [np.sin(k * np.pi * x_grid) for k in range(1, 7)], axis=1
        )  # (40, 6)
        weights = rng.normal(size=(6, 50)) / (np.arange(1, 7)[:, None] ** 1.5)
        snapshots = modes @ weights

        pod = compute_pod(snapshots, max_modes=3, center=False)
        self.assertEqual(pod.rank, 3)
        np.testing.assert_allclose(pod.modes.T @ pod.modes, np.eye(3), atol=1e-12)
        err = pod.projection_error(snapshots)
        self.assertAlmostEqual(
            err["abs_frobenius"], err["eckart_young_bound"], places=10
        )
        pod_full = compute_pod(snapshots, energy_threshold=0.9999, center=False)
        self.assertGreaterEqual(pod_full.retained_energy, 0.9999 - 1e-12)
        self.assertLess(
            pod_full.projection_error(snapshots)["rel_frobenius"],
            err["rel_frobenius"],
        )

    def test_galerkin_rom_heat_1d_accuracy(self) -> None:
        import numpy as np

        from argesim_benchmarks.pde import heat_sine_exact
        from argesim_benchmarks.solvers.control.rom import (
            GalerkinROM,
            build_heat_1d_operators,
            compute_pod,
        )

        n_int = 24
        alpha = 0.2
        a_full, _ = build_heat_1d_operators(
            n_int, diffusivity=alpha, length=1.0, boundary_actuation=False
        )
        times = np.linspace(0.0, 0.5, 51)
        snaps = np.column_stack(
            [heat_sine_exact(n_int, float(t), diffusivity=alpha) for t in times]
        )
        pod = compute_pod(snaps, energy_threshold=0.99999, center=False)
        rom = GalerkinROM(pod, a_full)
        res = rom.simulate(snaps[:, 0], times)
        rel_err = np.linalg.norm(res.reconstructed_states[-1] - snaps[:, -1]) / np.linalg.norm(
            snaps[:, -1]
        )
        self.assertLess(rel_err, 5e-3)
        self.assertLess(float(np.max(res.residual_norms)), 1e-2)

    def test_observability_and_luenberger_pole_placement(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.estimators import (
            LuenbergerObserver,
            observability_diagnostics,
        )

        a = np.array([[1.0, 0.1], [-0.2, 0.95]])
        b = np.array([[0.0], [0.1]])
        c = np.array([[1.0, 0.0]])
        diag = observability_diagnostics(a, c)
        self.assertTrue(diag["is_observable"])
        self.assertGreater(diag["pbh_min_singular_value"], 1e-3)

        # Unobservable system check
        a_unobs = np.diag([0.8, 0.5])
        c_unobs = np.array([[1.0, 0.0]])
        diag_bad = observability_diagnostics(a_unobs, c_unobs)
        self.assertFalse(diag_bad["is_observable"])
        self.assertLess(diag_bad["pbh_min_singular_value"], 1e-12)

        desired = (0.4, 0.5)
        obs = LuenbergerObserver.synthesize(a, b, c, poles=desired, mode="discrete")
        eigs = np.sort(np.real(obs.closed_loop_eigenvalues()))
        np.testing.assert_allclose(eigs, np.array([0.4, 0.5]), atol=1e-8)

        x_true = np.array([1.2, -0.7])
        for _ in range(30):
            u = np.array([0.2])
            y = c @ x_true
            x_hat = obs.step(u, y)
            x_true = a @ x_true + b @ u
        np.testing.assert_allclose(x_hat, x_true, atol=1e-6)

    def test_kalman_and_ekf_joseph_stability(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.estimators import (
            ExtendedKalmanFilter,
            KalmanFilter,
        )

        a = np.array([[1.0, 0.1], [0.0, 0.98]])
        b = np.array([[0.005], [0.1]])
        c = np.array([[1.0, 0.0]])
        kf = KalmanFilter(
            a, b, c, np.diag([1e-4, 1e-3]), np.array([[1e-3]]), x0=np.array([0.0, 0.0])
        )
        x = np.array([1.5, -0.4])
        rng = np.random.default_rng(7)
        for _ in range(40):
            u = np.array([0.1])
            x = a @ x + b @ u
            y = c @ x + rng.normal(0.0, 0.01, size=1)
            x_est, _ = kf.step(y, u)
            np.testing.assert_allclose(kf.p, kf.p.T, atol=1e-14)
            self.assertGreater(float(np.min(np.linalg.eigvalsh(kf.p))), 0.0)
        self.assertLess(float(np.linalg.norm(x_est - x)), 0.1)

        # EKF on damped nonlinear oscillator
        dt = 0.05
        ekf = ExtendedKalmanFilter(
            f_func=lambda s, u: np.array(
                [s[0] + dt * s[1], s[1] + dt * (-2.0 * np.sin(s[0]) - 0.3 * s[1] + u[0])]
            ),
            h_func=lambda s: np.array([s[0]]),
            state_dim=2,
            meas_dim=1,
            q_cov=np.diag([1e-5, 1e-4]),
            r_cov=np.array([[1e-3]]),
            x0=np.array([0.0, 0.0]),
        )
        s_true = np.array([0.5, 0.0])
        for _ in range(35):
            u_in = np.array([0.2])
            s_true = np.array(
                [
                    s_true[0] + dt * s_true[1],
                    s_true[1] + dt * (-2.0 * np.sin(s_true[0]) - 0.3 * s_true[1] + u_in[0]),
                ]
            )
            s_hat, _ = ekf.step(np.array([s_true[0]]), u_in)
        self.assertLess(float(np.linalg.norm(s_hat - s_true)), 0.05)

    def test_mpc_hard_constraints_and_offset_free_rejection(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.mpc import (
            MPCConstraints,
            MPCController,
            NeuralOperatorMPC,
            OffsetFreeMPC,
        )

        a = np.array([[1.0, 0.1], [-0.15, 0.92]])
        b = np.array([[0.0], [0.15]])
        c = np.array([[1.0, 0.0]])
        constraints = MPCConstraints(u_min=-1.2, u_max=1.2, du_min=-0.35, du_max=0.35)

        mpc = MPCController(a, b, c_mat=c, horizon=12, constraints=constraints)
        u_prev = np.array([0.0])
        sol = mpc.solve(np.array([2.5, 0.0]), u_prev=u_prev)
        self.assertTrue(np.all(sol.u_sequence >= -1.2 - 1e-9))
        self.assertTrue(np.all(sol.u_sequence <= 1.2 + 1e-9))
        diffs = np.diff(np.vstack((u_prev[None, :], sol.u_sequence)), axis=0)
        self.assertTrue(np.all(diffs >= -0.35 - 1e-9))
        self.assertTrue(np.all(diffs <= 0.35 + 1e-9))

        # Offset-free MPC rejects unknown constant input disturbance d = 0.6
        of_mpc = OffsetFreeMPC(
            a,
            b,
            c,
            horizon=15,
            q_output=np.array([[40.0]]),
            r_u=np.array([[0.01]]),
            r_du=np.array([[0.05]]),
            constraints=constraints,
        )
        x = np.zeros(2)
        d_true = 0.6
        u_hist = []
        y_ref = np.array([1.0])
        for _ in range(80):
            y_meas = c @ x
            u_cmd, _, _ = of_mpc.step(y_meas, y_ref)
            u_hist.append(float(u_cmd[0]))
            x = a @ x + b @ (u_cmd + d_true)
        self.assertLess(abs(float((c @ x)[0] - y_ref[0])), 1e-3)
        self.assertTrue(all(-1.2 - 1e-9 <= val <= 1.2 + 1e-9 for val in u_hist))

        # NeuralOperatorMPC residual-guarded fallback triggers on bad surrogate
        def bad_surrogate(x0: np.ndarray, u_seq: np.ndarray) -> np.ndarray:
            return np.zeros((len(u_seq), 2), dtype=np.float64) + 5.0

        surr_mpc = NeuralOperatorMPC(
            bad_surrogate,
            state_dim=2,
            input_dim=1,
            horizon=6,
            constraints=constraints,
            fallback_controller=mpc,
            residual_threshold=0.1,
        )
        s1 = surr_mpc.step(np.array([0.2, 0.0]), np.array([0.0, 0.0]))
        self.assertFalse(s1.used_fallback)
        s2 = surr_mpc.step(np.array([0.2, 0.0]), np.array([0.0, 0.0]))
        self.assertTrue(s2.used_fallback)
        self.assertGreater(s2.surrogate_error, 0.1)

    def test_c13_nonlinear_crane_sway_damping_and_offset_free_mpc(self) -> None:
        from argesim_benchmarks.models.c13_crane import C13Parameters
        from argesim_benchmarks.solvers.control.crane_c13 import (
            C13AntiSwayLQR,
            C13OffsetFreeMPC,
            C13StandardMPC,
            simulate_c13_closed_loop,
        )

        # Nominal + pulse disturbance: LQR and Offset-Free MPC damp sway
        pulse = lambda t: -80.0 if 6.0 <= t < 7.0 else 0.0  # noqa: E731
        res_lqr = simulate_c13_closed_loop(
            C13AntiSwayLQR(f_max=160.0),
            "LQR",
            t_end=28.0,
            disturbance_fn=pulse,
            du_max=float("inf"),
        )
        self.assertTrue(res_lqr.metrics.constraints_satisfied)
        self.assertLess(res_lqr.metrics.terminal_sway_rad, 0.015)
        self.assertLess(res_lqr.metrics.steady_state_offset_m, 0.015)

        res_of_pulse = simulate_c13_closed_loop(
            C13OffsetFreeMPC(horizon=25, f_max=160.0, du_max=40.0),
            "OffsetFreeMPC-Pulse",
            t_end=25.0,
            disturbance_fn=pulse,
        )
        self.assertTrue(res_of_pulse.metrics.constraints_satisfied)
        self.assertLess(res_of_pulse.metrics.terminal_sway_rad, 0.015)
        self.assertLess(res_of_pulse.metrics.steady_state_offset_m, 0.015)

        # Constant unmeasured load disturbance: OffsetFreeMPC eliminates trolley offset
        # while settling to exact static equilibrium sway alpha_eq = |fd| / (ml * g).
        fd_const = -40.0
        const_d = lambda t: fd_const if t >= 8.0 else 0.0  # noqa: E731
        res_std = simulate_c13_closed_loop(
            C13StandardMPC(horizon=25, f_max=160.0, du_max=40.0),
            "StdMPC",
            t_end=25.0,
            disturbance_fn=const_d,
        )
        res_of = simulate_c13_closed_loop(
            C13OffsetFreeMPC(horizon=25, f_max=160.0, du_max=40.0),
            "OffsetFreeMPC",
            t_end=25.0,
            disturbance_fn=const_d,
        )
        p = C13Parameters()
        alpha_eq = abs(fd_const) / (p.ml * p.g)
        self.assertTrue(res_of.metrics.constraints_satisfied)
        self.assertLess(abs(res_of.metrics.terminal_sway_rad - alpha_eq), 0.002)
        self.assertLess(res_of.metrics.steady_state_offset_m, 0.01)
        self.assertLess(
            res_of.metrics.steady_state_offset_m,
            0.2 * res_std.metrics.steady_state_offset_m,
        )


if __name__ == "__main__":
    unittest.main()
