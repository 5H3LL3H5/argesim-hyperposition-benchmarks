import math
import unittest
from fractions import Fraction

from argesim_benchmarks.experiments.perf_scaling import (
    _git_source_metadata,
    select_scaling_worker_counts,
)
from argesim_benchmarks.parallel import (
    HostTopology,
    OrderedExecutor,
    ParallelRun,
    TimingSummary,
    benchmark_ordered_map,
    compute_scaling_metrics,
)


def square(value: int) -> int:
    return value * value


class ParallelRuntimeTests(unittest.TestCase):
    def test_scaling_avoids_intermediate_overflow(self) -> None:
        topology = HostTopology(2, 4, 2, "1", "1", "1")
        for workers in (2, 3, 5):
            row = compute_scaling_metrics(1e308, 1e308, workers, topology=topology)
            self.assertEqual(row.speedup, 1.0)
            self.assertEqual(row.efficiency, 1.0 / workers)
            self.assertEqual(row.karp_flatt_fe, 1.0)
            self.assertFalse(row.negative_speedup)

        strong = compute_scaling_metrics(10.0, 1e-308, 16, topology=topology)
        self.assertEqual(strong.speedup, math.inf)
        self.assertEqual(strong.efficiency, 10.0 / (16 * 1e-308))
        self.assertIsNone(strong.karp_flatt_fe)

        weak = compute_scaling_metrics(1e-308, 2.0, 4, scaling_type="weak", topology=topology)
        self.assertEqual(weak.karp_flatt_fe, float((Fraction(2) / Fraction(1e-308) - 1) / 3))

    def test_weak_scaling_uses_the_measured_inputs_at_the_slowdown_boundary(self) -> None:
        topology = HostTopology(2, 4, 2, "1", "1", "1")
        for tp in (0.3, math.nextafter(0.3, math.inf)):
            row = compute_scaling_metrics(0.1, tp, 3, scaling_type="weak", topology=topology)
            self.assertEqual(row.negative_speedup, Fraction(tp) > 3 * Fraction(0.1))
            self.assertEqual(row.speedup, float(3 * Fraction(0.1) / Fraction(tp)))
        # Underflow of the efficiency need not imply zero scaled speedup.
        tiny = math.nextafter(0.0, 1.0)
        row = compute_scaling_metrics(tiny, 2.0, 2, scaling_type="weak", topology=topology)
        self.assertEqual(row.efficiency, 0.0)
        self.assertEqual(row.speedup, tiny)
        self.assertTrue(row.negative_speedup)

    def test_finite_samples_have_a_finite_median_at_the_top_of_the_range(self) -> None:
        self.assertEqual(TimingSummary((1e308, 1e308)).median, 1e308)
        high = math.nextafter(math.inf, 0.0)
        expected = float((Fraction(high) + Fraction(1e308)) / 2)
        self.assertEqual(TimingSummary((high, 0.0, high, 1e308)).median, expected)

    def test_run_properties_use_the_strong_scaling_contract(self) -> None:
        topology = HostTopology(2, 4, 2, "1", "1", "1")
        for backend, t1, tp, workers in (
            ("serial", 1.0, 2.0, 4),
            ("thread", 1e308, 1e308, 3),
            ("process", 10.0, 1e-308, 16),
            ("thread", 1.0, 0.0, 2),
        ):
            run = ParallelRun((), (), TimingSummary((t1,)), TimingSummary((tp,)), workers, backend, 0.0)
            metrics = run.scaling_metrics(topology=topology)
            self.assertEqual(metrics.workers, 1 if backend == "serial" else workers)
            self.assertEqual(run.workers, workers)
            self.assertEqual(run.speedup, metrics.speedup)
            self.assertEqual(run.efficiency, metrics.efficiency)
            self.assertEqual(run.karp_flatt_fe, metrics.karp_flatt_fe)
            self.assertEqual(run.negative_speedup, metrics.negative_speedup)

    def test_reusable_ordered_executor(self) -> None:
        with OrderedExecutor(2) as executor:
            self.assertEqual(executor.map(square, range(5)), (0, 1, 4, 9, 16))
            self.assertEqual(executor.map(square, (5, 6)), (25, 36))

    def test_benchmark_validates_same_workload(self) -> None:
        result = benchmark_ordered_map(
            square,
            range(10),
            workers=2,
            warmups=0,
            repeats=2,
        )
        self.assertEqual(result.serial_values, result.parallel_values)
        self.assertEqual(result.maximum_error, 0.0)
        self.assertGreaterEqual(result.serial_timing.median, 0.0)

    def test_invalid_timing_and_error_metrics_are_rejected(self) -> None:
        with self.assertRaises(TypeError):
            benchmark_ordered_map(square, (1,), warmups=True)
        with self.assertRaises(ValueError):
            benchmark_ordered_map(
                square,
                (1,),
                warmups=0,
                repeats=1,
                error=lambda _left, _right: float("nan"),
            )

    def test_topology_derived_worker_counts_and_git_source_provenance(self) -> None:
        # PR#101-3: Derive scaling worker counts from physical_cores & logical_cpus.
        topo_2_4 = HostTopology(2, 4, 2, "1", "1", "1")
        self.assertEqual(select_scaling_worker_counts(topo_2_4), [1, 2, 4])

        topo_4_8 = HostTopology(4, 8, 2, "1", "1", "1")
        self.assertEqual(select_scaling_worker_counts(topo_4_8), [1, 2, 4, 8])

        topo_4_4 = HostTopology(4, 4, 1, "1", "1", "1")
        self.assertEqual(select_scaling_worker_counts(topo_4_4), [1, 2, 4])

        topo_1_2 = HostTopology(1, 2, 2, "1", "1", "1")
        self.assertEqual(select_scaling_worker_counts(topo_1_2), [1, 2])

        # PR#101-4: _git_source_metadata tracks commit SHA plus dirty status explicitly.
        meta = _git_source_metadata()
        self.assertRegex(meta["git_commit"], r"^[0-9a-f]{7,40}$")
        self.assertIsInstance(meta["source_dirty"], bool)
        self.assertIsInstance(meta["dirty_paths"], list)


if __name__ == "__main__":
    unittest.main()
