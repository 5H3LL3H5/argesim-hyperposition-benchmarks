"""M2 solver verification, ULP root-bracketing, RATTLE, QSS, and LBM tests."""

from __future__ import annotations

import math
import subprocess
import sys
import time
import unittest
from fractions import Fraction

from argesim_benchmarks import InitialValueProblem, solvers
from argesim_benchmarks.models.cp2_parallel_and_distributed import (
    cp2_lbm_initial_state,
    cp2_lbm_relaxation,
    cp2_lbm_step,
    cp2_lbm_step_parallel,
    cp2_task2_lid_driven_cavity,
)
from argesim_benchmarks.solvers import (
    EventBracket,
    brent_bracketed,
    brentq,
    cqss1,
    liqss_bdf,
    rattle_circle_step,
    solve_rattle_pendulum,
)
from argesim_benchmarks.solvers.advanced_qss import _apply_modified_pairs


class M2SolverVerificationTests(unittest.TestCase):
    def test_brent_respects_asymmetric_ulp_and_r90_brackets(self) -> None:
        h = math.ulp(1.0)
        for left, offset in ((1.0, Fraction(1, 4)), (1.0 + h, Fraction(11, 4))):
            exact = Fraction(left) + Fraction(h) * offset
            result = brent_bracketed(
                lambda t, ex=exact: float((Fraction(t) - ex) / Fraction(h)),
                left,
                left + 3.0 * h,
                tol=1.5 * h,
            )
            self.assertTrue(
                isinstance(result, EventBracket)
                or abs(Fraction(result) - exact) <= Fraction(1.5 * h)
            )

        # Steep/gentle asymmetric slopes must still honor tol on 3-ULP brackets.
        exact_steep = Fraction(1.0) + Fraction(h) * Fraction(1, 100)
        root_steep = brentq(
            lambda t: (
                1.0e6 * float(Fraction(t) - exact_steep)
                if Fraction(t) < exact_steep
                else float(Fraction(t) - exact_steep)
            ),
            1.0,
            1.0 + 3.0 * h,
            tol=1.5 * h,
        )
        self.assertLessEqual(abs(Fraction(root_steep) - exact_steep), Fraction(1.5 * h))

        # R90-K-01 check: exact root near 0 with asymmetric bracket [-2^-54, 2.0].
        for direction in (1, -1):
            bound = 2.0**-54
            exact_r90 = Fraction(-direction, 2**55)
            left, right = (-bound, 2.0) if direction == 1 else (-2.0, bound)
            res = brent_bracketed(
                lambda t, ex=exact_r90: float(Fraction(t) - ex),
                left,
                right,
                tol=1.0,
            )
            self.assertFalse(isinstance(res, EventBracket))
            self.assertLessEqual(abs(Fraction(res) - exact_r90), 1)

        # Adjacent IEEE-754 floats with tol < 1 ULP return EventBracket.
        right_adj = math.nextafter(1.0, math.inf)
        bracket = brent_bracketed(
            lambda t: 2**53 * (t - 1.0) - 1.0, 1.0, right_adj, tol=1.0e-16
        )
        self.assertIsInstance(bracket, EventBracket)
        assert isinstance(bracket, EventBracket)
        self.assertEqual(bracket.diagnosis, "time_resolution")
        self.assertEqual((bracket.left, bracket.right), (1.0, right_adj))

    def test_rattle_conserves_constraints_and_is_time_reversible(self) -> None:
        q0, v0 = (1.0, 0.0), (0.0, 1.0)
        q1, v1 = rattle_circle_step(q0, v0, 0.01)
        qr, vr = rattle_circle_step(q1, v1, -0.01)
        self.assertLess(math.dist(qr, q0), 1.0e-14)
        self.assertLess(math.dist(vr, v0), 1.0e-13)

        result = solve_rattle_pendulum(t_bound=1.0, step=0.01)
        self.assertEqual(result.times[-1], 1.0)
        self.assertLess(result.max_residual, 1.0e-13)

    def test_mliqss_modified_pairs_avoids_cubic_startup_stall(self) -> None:
        n = 1024
        due = tuple(range(n))
        q = [[0.0] for _ in range(n)]
        x = [[0.0, 0.0] for _ in range(n)]
        rhs_c = [[0.0] for _ in range(n)]
        candidates = {i: ([0.001] if i >= n - 16 else [0.0]) for i in range(n)}

        class SparseMockJac:
            def __init__(self) -> None:
                self.row_fetches = 0

            def __len__(self) -> int:
                return n

            def __getitem__(self, index: int) -> list[float]:
                self.row_fetches += 1
                row = [0.0] * n
                row[index] = -4.0
                if index > 0:
                    row[index - 1] = 1.0
                if index + 1 < n:
                    row[index + 1] = 1.0
                return row

        jac = SparseMockJac()
        t0 = time.perf_counter()
        _, updated = _apply_modified_pairs(
            due, candidates, x, q, rhs_c, jac, [0.001] * n, 1, 1.0, 1.0e-12
        )
        elapsed = time.perf_counter() - t0
        self.assertEqual(len(updated), n)
        self.assertLess(jac.row_fetches, 100)
        self.assertLess(elapsed, 0.5)

    def test_cqss1_zero_tolerance_cell_clamp_and_cycle_detection(self) -> None:
        p_linear = InitialValueProblem(
            lambda _t, y: (1.0,), 0.0, (0.3,), 0.5, autonomous=True
        )
        res = cqss1(p_linear, 0.1, simultaneous_tolerance=0.0)
        self.assertAlmostEqual(res.final_state[0], 0.8, places=12)

        p_cycle = InitialValueProblem(
            lambda _t, y: (-y[0],), 0.0, (0.0,), 1.0, autonomous=True
        )
        with self.assertRaisesRegex(RuntimeError, "no hysteresis"):
            cqss1(p_cycle, 0.1)

    def test_liqss_bdf_handles_sub_min_step_final_interval(self) -> None:
        problem = InitialValueProblem(
            lambda _t, y: (-y[0],), 0.0, (1.0,), 0.1000001, autonomous=True
        )
        result = liqss_bdf(
            problem,
            1.0e-3,
            initial_step=0.1,
            min_step=1.0e-4,
            max_step=0.1,
            rtol=1.0e-6,
            atol=1.0e-9,
        )
        self.assertEqual(result.final_time, 0.1000001)
        self.assertAlmostEqual(
            result.final_state[0], math.exp(-0.1000001), delta=1.0e-4
        )

    def test_cp2_lbm_bounce_back_conserves_mass_and_matches_parallel(self) -> None:
        grid = cp2_lbm_initial_state(9)
        omega = cp2_lbm_relaxation(9, reynolds=100.0, length_convention="n")
        serial = cp2_lbm_step(grid, 9, omega, 0.1, boundary="bounce-back")
        parallel = cp2_lbm_step_parallel(
            grid, 9, omega, u0_x=0.1, workers=2, boundary="bounce-back"
        )
        self.assertEqual(serial, parallel)

        study = cp2_task2_lid_driven_cavity(
            nx=9, iterations=100, reynolds=100.0, boundary="bounce-back"
        )
        self.assertLess(abs(study.mass_error), 1.0e-11)

    def test_solvers_optional_subpackage_hooks_remain_lazy(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import sys, argesim_benchmarks.solvers as s; "
                    "names = dir(s); "
                    "assert 'brent_bracketed' in names; "
                    "assert 'solve_rattle_pendulum' in names; "
                    "assert 'torch' not in sys.modules; "
                    "assert 'argesim_benchmarks.solvers.sciml' not in sys.modules; "
                    "assert 'argesim_benchmarks.solvers.control' not in sys.modules"
                ),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertIn("brent_bracketed", dir(solvers))
        self.assertIn("solve_rattle_pendulum", dir(solvers))

    def test_weak_scaling_negative_speedup_and_c18_provenance_regression(self) -> None:
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from argesim_benchmarks.models.c18_nonlinear_identification import (
            c18_digitized_data,
            c18_synthetic_data,
        )
        from argesim_benchmarks.models.c18_synthetic import csv_bytes
        from argesim_benchmarks.parallel import HostTopology, compute_scaling_metrics

        topo = HostTopology(
            physical_cores=2,
            logical_cpus=4,
            smt_threads=2,
            omp_num_threads="1",
            openblas_num_threads="1",
            mkl_num_threads="1",
        )
        # M7-D-001: Weak scaling at p=2,4 with S_weak > 1 must NOT flag negative_speedup.
        m_p2 = compute_scaling_metrics(
            0.032578, 0.032747, 2, scaling_type="weak", topology=topo
        )
        self.assertGreater(m_p2.speedup, 1.9)
        self.assertFalse(m_p2.negative_speedup)
        m_p4 = compute_scaling_metrics(
            0.032578, 0.066377, 4, scaling_type="weak", topology=topo
        )
        self.assertGreater(m_p4.speedup, 1.9)
        self.assertFalse(m_p4.negative_speedup)
        # True weak-scaling slowdown: T(4) > 4 * T(1) => S_weak < 1.0.
        m_slow = compute_scaling_metrics(
            1.0, 4.5, 4, scaling_type="weak", topology=topo
        )
        self.assertLess(m_slow.speedup, 1.0)
        self.assertTrue(m_slow.negative_speedup)

        # M7-E-007: C18 provenance distinguishes the output rate from the source grid.
        full = c18_synthetic_data(sampling_hz=100)
        subsampled = c18_synthetic_data(sampling_hz=5)
        for role, data_100, data_5 in zip(
            ("training", "validation"), full, subsampled, strict=True
        ):
            with self.subTest(role=role):
                self.assertEqual(data_100.kind, "synthetic")
                self.assertEqual(data_5.kind, "synthetic")
                self.assertIn(f"C18-SYNTHETIC-v1; {role}; 100 Hz from 100 Hz source grid",
                              data_100.provenance)
                self.assertIn(f"C18-SYNTHETIC-v1; {role}; 5 Hz from 100 Hz source grid",
                              data_5.provenance)
                self.assertEqual(data_100.sampling_hz, 100.0)
                self.assertEqual(data_5.sampling_hz, 5.0)
                self.assertEqual(len(data_100.force), 2000)
                self.assertEqual(len(data_5.force), 100)
                self.assertEqual(data_5.thickening, data_100.thickening[::20])
                self.assertEqual(data_5.force, data_100.force[::20])

        with self.assertRaisesRegex(ValueError, "require an explicit local CSV path"):
            c18_digitized_data()
        with TemporaryDirectory() as tmp:
            synthetic_csv = Path(tmp) / "synthetic.csv"
            with self.assertRaises(FileNotFoundError):
                c18_digitized_data(path=synthetic_csv)
            synthetic_csv.write_bytes(csv_bytes())
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                c18_digitized_data(path=synthetic_csv)


if __name__ == "__main__":
    unittest.main()
