"""Small counterexamples from the three-volume deep review (no study runs)."""

from __future__ import annotations

import importlib.util
import unittest


class QSSCalendarReviewRegressions(unittest.TestCase):
    def test_pdes_checksum_is_process_stable_and_includes_causal_fields(self) -> None:
        import os
        import subprocess
        import sys

        source = (
            "from nsa_devs.pdes import PdesEventRecord,PdesResult,PdesTelemetry; "
            "from nsa_devs.hypertime import HyperTime; "
            "r=PdesEventRecord(0,HyperTime.at(1),0,'payload',1,(2,)); "
            "print(PdesResult((r,),{0:1},PdesTelemetry(1)).checksum)"
        )
        values = [subprocess.check_output(
            [sys.executable, "-c", source], env={**os.environ, "PYTHONHASHSEED": seed}, text=True
        ) for seed in ("1", "2")]
        self.assertEqual(values[0], values[1])
        changed = subprocess.check_output(
            [sys.executable, "-c", source.replace("'payload',1,(2,)", "'payload',2,(3,)" )], text=True
        )
        self.assertNotEqual(values[0], changed)

    def test_me09_checks_event_identity_not_only_sum_of_times(self) -> None:
        from unittest.mock import patch

        from labs._mini_experiments.me09_scheduler_complexity import run

        original = run.BinaryMinHeap.pop_min
        def altered_identity(queue):
            time, _ = original(queue)
            return time, -1

        with patch.object(run.BinaryMinHeap, "pop_min", altered_identity):
            result = run.run_hold_benchmark(8, 20, 42)
        self.assertGreater(result["trace_mismatch"], 0)
        self.assertEqual(result["timestamp_sum_difference"], 0.0)

    def test_me11_measured_speedup_is_observation_not_pass_condition(self) -> None:
        import contextlib
        import io
        import json
        from unittest.mock import patch

        from labs._mini_experiments.me11_negative_speedups_false_sharing import run

        output = io.StringIO()
        with patch.object(run, "benchmark_lock_contention", return_value={
            "seq_sum": 8000, "par_sum": 8000, "measured_speedup": 2.0,
        }), contextlib.redirect_stdout(output):
            status = run.main([])
        self.assertEqual(status, 0)
        report = json.loads(output.getvalue())
        self.assertFalse(report["observations"]["fine_grained_lock_negative_speedup"])

    def test_rattle_rejects_inconsistent_initial_state(self) -> None:
        from argesim_benchmarks.solvers.dae import (
            rattle_circle_step,
            solve_rattle_pendulum,
        )

        with self.assertRaisesRegex(ValueError, "circle constraint"):
            rattle_circle_step((0.9, 0.0), (0.0, 0.0), 0.01)
        with self.assertRaisesRegex(ValueError, "tangent"):
            solve_rattle_pendulum(initial_velocity=(1.0, 0.0), t_bound=0.01)
        q, v = rattle_circle_step((1.0, 0.0), (0.0, 0.5), 0.01)
        q_back, v_back = rattle_circle_step(q, v, -0.01)
        for actual, expected in zip(q_back + v_back, (1.0, 0.0, 0.0, 0.5)):
            self.assertAlmostEqual(actual, expected, places=12)

    def test_hybrid_preserves_time_resolution_bracket(self) -> None:
        from argesim_benchmarks.hybrid import (
            HybridMode,
            HybridReset,
            StateEvent,
            StateThreshold,
            simulate_hybrid,
        )

        event = StateEvent("crossing", StateThreshold(0), lambda t, y: HybridReset((0.0,), terminate=True), "flow")
        mode = HybridMode("flow", lambda t, y: (1.0,), (event,))
        result = simulate_hybrid(
            {"flow": mode}, initial_mode="flow", initial_state=(-1.0,),
            t0=1e16, t_bound=1e16 + 2.0, method="euler",
            solver_options={"step": 2.0}, event_time_tolerance=1e-10,
        )
        record = result.events[0]
        self.assertEqual(record.localization_diagnosis, "time_resolution")
        self.assertIsNotNone(record.time_bracket)
        self.assertEqual(record.time_bracket.left, 1e16)
        self.assertEqual(record.time_bracket.right, 1e16 + 2.0)
        self.assertLess(record.time_bracket.left_value, 0.0)
        self.assertGreater(record.time_bracket.right_value, 0.0)

    def test_last_permitted_newton_correction_is_accepted(self) -> None:
        from argesim_benchmarks.ivp import InitialValueProblem
        from argesim_benchmarks.solvers.mixed_qss import _implicit_bdf_partition

        problem = InitialValueProblem(lambda t, y: (-y[0],), 0.0, (1.0,), 1.0)
        result, calls = _implicit_bdf_partition(
            problem, 0.5, 0.5, (1.0,), (0,), (0.5,), alpha=1.0,
            constant=(-1.0,), jacobian=lambda t, y: ((-1.0,),),
            jacobian_step=1e-6, max_newton_iterations=1, newton_tolerance=1e-10,
        )
        self.assertAlmostEqual(result[0], 2.0 / 3.0)
        self.assertEqual(calls, 2)

    def test_rejected_newton_rhs_work_is_included_in_telemetry(self) -> None:
        from argesim_benchmarks.ivp import InitialValueProblem
        from argesim_benchmarks.solvers.mixed_qss import liqss_bdf

        calls = 0
        def rhs(t, y):
            nonlocal calls
            calls += 1
            return (-y[0] ** 2,)

        problem = InitialValueProblem(rhs, 0.0, (1.0,), 0.01)
        result = liqss_bdf(
            problem, 0.01, initial_step=0.01, max_newton_iterations=1,
            jacobian=lambda t, y: ((-2 * y[0],),), rtol=1e-3, atol=1e-3,
        )
        self.assertGreater(result.stats.rejected_steps, 0)
        self.assertEqual(result.stats.rhs_evaluations, calls)

    def test_calendar_queue_width_when_macro_times_coincide(self) -> None:
        from nsa_devs.calendars import CalendarQueue
        from nsa_devs.hypertime import HyperTime

        queue = CalendarQueue(initial_buckets=4, initial_width=0.5)
        self.assertEqual(queue._estimate_width([8.0]), 0.5)
        self.assertEqual(queue._estimate_width([8.0, 8.0, 8.25]), 0.25)
        times = [HyperTime.at(8, micro) for micro in range(9)]
        for time in reversed(times):
            queue.push(time, "tie", lambda: None)
        # Nine live entries force a resize with no positive macro gap.
        self.assertEqual(queue._width, 1.0)
        self.assertEqual([queue.pop().time for _ in times], times)

    def test_all_calendars_preserve_huge_exact_time_order(self) -> None:
        from nsa_devs.calendars import sorted_calendar_classes
        from nsa_devs.hypertime import HyperTime

        expected = [HyperTime.at(10**400), HyperTime.at(10**400 + 1)]
        for calendar_type in sorted_calendar_classes():
            with self.subTest(calendar=calendar_type.__name__):
                calendar = calendar_type()
                for time in reversed(expected):
                    calendar.push(time, "large", lambda: None)
                self.assertEqual([calendar.pop().time, calendar.pop().time], expected)

    def test_cmb_rejects_microscopic_only_cycle_before_running(self) -> None:
        from nsa_devs.hypertime import HyperTime
        from nsa_devs.pdes import ConservativePdesEngine, LogicalProcessSpec, PdesModel

        def noop(state, time, payload, sender):
            return state, ()

        model = PdesModel(tuple(
            LogicalProcessSpec(i, 0, noop, lookahead=HyperTime.at(0, 1), out_neighbors=((i + 1) % 3,))
            for i in range(3)
        ), ())
        self.assertIsNone(model.find_zero_lookahead_cycle())
        with self.assertRaisesRegex(ValueError, "macro progress"):
            ConservativePdesEngine(model, max_null_messages=10)


@unittest.skipUnless(importlib.util.find_spec("numpy"), "requires NumPy")
class MPCReviewRegressions(unittest.TestCase):
    def test_covariance_admissibility_does_not_depend_on_units(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.estimators import _as_covariance

        for scale in (1e-300, 1e-30, 1.0, 1e300):
            with self.subTest(scale=scale):
                with self.assertRaisesRegex(ValueError, "positive semidefinite"):
                    _as_covariance(np.array([[-scale]]), 1, "P")
                actual = _as_covariance(np.array([[scale]]), 1, "R", positive_definite=True)
                self.assertEqual(actual[0, 0], scale)
                with self.assertRaisesRegex(ValueError, "symmetric"):
                    _as_covariance(scale * np.array([[1.0, 0.5], [0.0, 1.0]]), 2, "P")
        np.testing.assert_array_equal(_as_covariance(np.zeros((2, 2)), 2, "Q"), 0.0)

    def test_observability_rank_has_no_absolute_unit_floor(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.estimators import (
            observability_diagnostics,
        )

        for scale in (1e-100, 1.0, 1e100):
            with self.subTest(scale=scale):
                actual = observability_diagnostics(np.zeros((1, 1)), np.array([[scale]]))
                self.assertTrue(actual["is_observable"])
                self.assertTrue(actual["kalman_is_observable"])
        self.assertFalse(observability_diagnostics(np.zeros((1, 1)), np.zeros((1, 1)))["is_observable"])

    def test_pbh_decision_retains_kalman_conditioning_diagnostic(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.estimators import (
            observability_diagnostics,
        )

        a = np.diag(np.full(17, 0.1), k=1)
        c = np.eye(1, 18)
        diagnostics = observability_diagnostics(a, c)
        self.assertTrue(diagnostics["is_observable"])
        self.assertFalse(diagnostics["kalman_is_observable"])
        self.assertFalse(diagnostics["rank_diagnostics_agree"])
        self.assertAlmostEqual(diagnostics["pbh_min_singular_value"], 0.1)

    def test_kf_and_ekf_reject_invalid_covariances(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.estimators import (
            ExtendedKalmanFilter,
            KalmanFilter,
        )

        for covariance in (np.array([[-2.0]]), np.full((2, 2), 1.0)):
            with self.subTest(covariance=covariance.tolist()):
                with self.assertRaises(ValueError):
                    KalmanFilter(np.ones((1, 1)), None, np.ones((1, 1)), covariance, np.array([[2.0]]))
                with self.assertRaises(ValueError):
                    ExtendedKalmanFilter(lambda x, u: x, lambda x: x, 1, 1, covariance, np.array([[2.0]]))
        valid = KalmanFilter(np.ones((1, 1)), None, np.ones((1, 1)), np.zeros((1, 1)), np.array([[2.0]]))
        valid.step(np.array([1.0]))
        self.assertGreaterEqual(valid.p[0, 0], 0.0)

    def test_scaled_qp_does_not_confuse_small_step_with_optimality(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.mpc import MPCConstraints, MPCController

        args = {"horizon": 1, "p_terminal": np.eye(2), "r_u": np.diag([1.0, 1e8])}
        controller = MPCController(
            np.eye(2), np.eye(2), constraints=MPCConstraints(u_min=-1, u_max=1), **args
        )
        solution = controller.solve(np.array([-1.0, 0.0]), require_convergence=True)
        np.testing.assert_allclose(solution.u0, [0.5, 0.0], atol=1e-12)
        self.assertTrue(solution.converged)
        self.assertLess(solution.optimality_residual, 1e-10)

        limited = MPCController(
            np.eye(2), np.eye(2), max_qp_iters=1,
            constraints=MPCConstraints(u_min=-1, u_max=1, y_max=1e6), **args
        )
        incomplete = limited.solve(np.array([-1.0, 0.0]))
        self.assertFalse(incomplete.converged)
        self.assertEqual(incomplete.status, "iteration_limit")
        self.assertGreater(incomplete.optimality_residual, 0.9)
        with self.assertRaisesRegex(RuntimeError, "failed to converge"):
            limited.solve(np.array([-1.0, 0.0]), require_convergence=True)

    def test_hard_rate_infeasibility_is_never_relaxed(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.mpc import (
            InfeasibleConstraintsError,
            ProjectionConvergenceError,
            _project_box_and_rate,
        )

        with self.assertRaises(InfeasibleConstraintsError):
            _project_box_and_rate(
                np.zeros((2, 1)), np.zeros(1), np.zeros(1), np.ones(1),
                np.array([0.6]), np.ones(1),
            )
        out = _project_box_and_rate(
            np.array([[10.0], [-10.0]]), np.zeros(1), np.zeros(1), np.ones(1),
            np.array([0.4]), np.ones(1), dykstra_iters=1,
        )
        increments = np.diff(np.vstack((np.zeros((1, 1)), out)), axis=0)
        self.assertTrue(np.all(increments >= 0.4 - 1e-12))
        self.assertTrue(np.all(out <= 1.0 + 1e-12))
        with self.assertRaises(ProjectionConvergenceError):
            _project_box_and_rate(
                np.array([[10.0], [-10.0]]), np.zeros(1), np.zeros(1), np.ones(1),
                np.array([0.4]), np.ones(1), dykstra_iters=1, require_convergence=True,
            )

    def test_unreachable_stationary_target_is_rejected(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.mpc import (
            MPCConstraints,
            OffsetFreeMPC,
        )

        controller = OffsetFreeMPC(
            np.array([[0.5]]), np.ones((1, 1)), np.ones((1, 1)), horizon=2,
            constraints=MPCConstraints(u_min=-1, u_max=1),
        )
        with self.assertRaisesRegex(ValueError, "steady-state target"):
            controller.steady_state_targets(np.array([10.0]), np.zeros(1))
        x, u = controller.steady_state_targets(np.array([2.0]), np.zeros(1))
        np.testing.assert_allclose(0.5 * x - u, 0.0, atol=1e-12)
        np.testing.assert_allclose(x, [2.0], atol=1e-12)

    def test_nan_surrogate_uses_generic_fallback_in_same_tick(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.mpc import (
            MPCController,
            NeuralOperatorMPC,
        )

        fallback = MPCController(np.array([[0.5]]), np.ones((1, 1)), horizon=2)
        surrogate = NeuralOperatorMPC(
            lambda x, u: np.full((len(u), 1), np.nan), state_dim=1, input_dim=1,
            horizon=2, fallback_controller=fallback,
        )
        result = surrogate.step(np.ones(1), np.zeros(1))
        self.assertTrue(result.used_fallback)
        self.assertTrue(np.isfinite(result.u0).all())

    def test_nan_c13_surrogate_uses_external_fallback_in_same_tick(self) -> None:
        import numpy as np

        from argesim_benchmarks.solvers.control.crane_c13 import (
            build_c13_surrogate_mpc,
            simulate_c13_closed_loop,
        )

        surrogate, _ = build_c13_surrogate_mpc(horizon=2, with_fallback=True)
        surrogate.rollout_fn = lambda x, u: np.full((len(u), 5), np.nan)
        surrogate.batch_rollout_fn = None
        result = simulate_c13_closed_loop(surrogate, "nan-regression", t_end=0.3)
        self.assertEqual(result.metrics.fallback_count, len(result.controls))
        self.assertGreater(len(result.controls), 0)
        self.assertTrue(np.isfinite(result.controls).all())
        self.assertTrue(np.isfinite(result.states).all())


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires PyTorch")
class OperatorReviewRegressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        import torch
        torch.set_num_threads(1)

    def test_hybrid_rejects_invalid_monitor_configuration(self) -> None:
        import torch

        from argesim_benchmarks.solvers.sciml.operators import HybridCorrectedSolver

        for soft, hard in ((0.0, 0.6), (-0.1, 0.6), (0.6, 0.6), (0.7, 0.6),
                           (float("nan"), 0.6), (0.25, float("inf"))):
            with self.subTest(soft=soft, hard=hard), self.assertRaisesRegex(ValueError, "thresholds"):
                HybridCorrectedSolver(lambda x: x, torch.nn.Identity(),
                                      ood_threshold=soft, hard_switch_threshold=hard)
        with self.assertRaisesRegex(ValueError, "residual_scale"):
            HybridCorrectedSolver(lambda x: x, torch.nn.Identity(), residual_scale=float("nan"))

    def test_invalid_weight_bypasses_network_and_uses_finite_fallback(self) -> None:
        import torch

        from argesim_benchmarks.solvers.sciml.operators import HybridCorrectedSolver

        class MustNotRun(torch.nn.Module):
            def forward(self, x):
                raise AssertionError("hard fallback must bypass the residual network")

        solver = HybridCorrectedSolver(lambda x: x, MustNotRun(), fallback_fn=lambda x: 2 * x)
        solver.calibrated = True
        solver.ood_score = lambda x: torch.full((len(x),), float("nan"), device=x.device)
        x = torch.ones(2, 1, 5, 5)
        result, diagnostics = solver.forward_with_diagnostics(x)
        torch.testing.assert_close(result, 2 * x)
        self.assertEqual(diagnostics["blend_alpha"], [0.0, 0.0])
        self.assertEqual(diagnostics["hybrid_evaluated_count"], 0)
        self.assertEqual(diagnostics["fallback_evaluated_count"], 2)

    def test_modal_physical_parameters_are_checked_again_on_forward(self) -> None:
        import torch

        from argesim_benchmarks.solvers.sciml.operators import ModalPhysicsOperator

        x = torch.ones(1, 2, 5, 5)
        with torch.no_grad():
            operator = ModalPhysicsOperator(init_diffusivities=(0.0, 0.0), init_rate=0.0)
            self.assertTrue(torch.isfinite(operator(x)).all())
            for value in (-0.01, float("nan"), float("inf")):
                for key in ("horizon", "init_diffusivities", "init_rate"):
                    with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                        arg = (0.0, value) if key == "init_diffusivities" else value
                        ModalPhysicsOperator(**{key: arg})
                for name in ("diffusivities", "coupling_rate"):
                    parameter = getattr(operator, name)
                    parameter.fill_(value)
                    with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                        operator(x)
                    parameter.zero_()

    def test_small_grid_spectral_overlap_uses_second_write(self) -> None:
        import torch

        from argesim_benchmarks.solvers.sciml.operators import SpectralConv2d, TuckerSpectralConv2d

        # A constant input has only a DC component. The two slices scale it by
        # 2 and 5 respectively when they include row zero.
        cases = ((1, 1, 5), (2, 1, 2), (2, 2, 5), (3, 3, 2), (4, 4, 2))
        with torch.random.fork_rng(devices=[]), torch.no_grad():
            for kind in (SpectralConv2d, TuckerSpectralConv2d):
                for height, modes, expected in cases:
                    with self.subTest(layer=kind.__name__, height=height, modes=modes):
                        layer = kind(1, 1, modes, 1)
                        for parameter in layer.parameters():
                            parameter.zero_()
                        if kind is SpectralConv2d:
                            layer.weights1[..., 0] = 2
                            layer.weights2[..., 0] = 5
                        else:
                            for factor in (layer.u_in, layer.u_out, layer.u_m1, layer.u_m2):
                                factor[:, 0] = 1
                            layer.core1[0, 0, 0, 0, 0] = 2
                            layer.core2[0, 0, 0, 0, 0] = 5
                        x = torch.ones(1, 1, height, 3)
                        torch.testing.assert_close(layer(x), expected * x)

    def test_modal_grid_and_unique_mode_contract(self) -> None:
        import torch

        from argesim_benchmarks.solvers.sciml.operators import ModalPhysicsOperator

        with self.assertRaises(ValueError):
            ModalPhysicsOperator(modes=((1, 1), (1, 1)))
        operator = ModalPhysicsOperator(horizon=0.0)
        with self.assertRaisesRegex(ValueError, "DST-I modes"):
            operator(torch.ones(1, 2, 3, 3))
        grid = torch.linspace(0.0, 1.0, 5)
        mode = torch.sin(torch.pi * grid)[:, None] * torch.sin(torch.pi * grid)[None, :]
        x = mode[None, None].repeat(1, 2, 1, 1)
        torch.testing.assert_close(operator(x), x, atol=1e-6, rtol=1e-6)
        restored = ModalPhysicsOperator(horizon=0.0)
        restored.load_state_dict(operator.state_dict(), strict=True)
        torch.testing.assert_close(restored(x), operator(x))
        with torch.no_grad():
            operator.diffusivities[0] = -1.0
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            operator(x)

    def test_nonfinite_output_falls_back_per_sample_and_large_input_is_monitored(self) -> None:
        import torch

        from argesim_benchmarks.solvers.sciml.operators import HybridCorrectedSolver

        class BadFirstRow(torch.nn.Module):
            def forward(self, x):
                result = torch.zeros_like(x)
                result[0] = float("nan")
                return result

        solver = HybridCorrectedSolver(lambda x: x, BadFirstRow(), fallback_fn=lambda x: 2 * x)
        x = torch.ones(2, 1, 5, 5)
        output, diagnostics = solver.forward_with_diagnostics(x)
        torch.testing.assert_close(output[0], 2 * x[0])
        torch.testing.assert_close(output[1], x[1])
        self.assertEqual(diagnostics["fallback_evaluated_count"], 1)
        solver.calibrate_ood_baseline(x)
        huge = x * 1e30
        self.assertTrue(torch.isfinite(solver.ood_score(huge)).all().item())
        output, diagnostics = solver.forward_with_diagnostics(huge)
        self.assertTrue(torch.isfinite(output).all().item())
        self.assertEqual(diagnostics["hybrid_evaluated_count"], 0)


if __name__ == "__main__":
    unittest.main()
