import unittest

from argesim_benchmarks.experiments.perf_scaling import (
    _git_source_metadata,
    select_scaling_worker_counts,
)
from argesim_benchmarks.parallel import (
    HostTopology,
    OrderedExecutor,
    benchmark_ordered_map,
)


def square(value: int) -> int:
    return value * value


class ParallelRuntimeTests(unittest.TestCase):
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
