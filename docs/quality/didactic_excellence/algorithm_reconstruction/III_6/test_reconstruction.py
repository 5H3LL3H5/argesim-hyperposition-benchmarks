"""Standalone unit tests for III_6 blind algorithm reconstruction."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII6ScalingDiagnosis(unittest.TestCase):
    """Verify bottleneck classification, env guard, and checksum verification."""

    def test_bottleneck_classifications(self) -> None:
        # 1. Amdahl serial bound (constant f_e = 0.1)
        t1 = 10.0
        amdahl_runs = {
            1: [t1] * 5,
            2: [(0.1 + 0.9 / 2) * t1] * 5,
            4: [(0.1 + 0.9 / 4) * t1] * 5,
        }
        res_a = impl.diagnose_scaling_curve(
            amdahl_runs, p_phys=4, checksum_by_p={1: "abc", 2: "abc", 4: "abc"}
        )
        self.assertEqual(res_a["bottleneck"], "amdahl_serial_bound")
        self.assertTrue(res_a["checksum_match"])

        # 2. Growing communication / memory bandwidth overhead
        comm_runs = {1: [10.0] * 5, 2: [5.5] * 5, 4: [4.2] * 5}
        res_c = impl.diagnose_scaling_curve(comm_runs, p_phys=4)
        self.assertEqual(res_c["bottleneck"], "growing_comm_or_bandwidth_overhead")

        # 3. GIL / lock contention (f_e >> 1, slowdown)
        gil_runs = {1: [1.0] * 5, 2: [1.8] * 5, 4: [2.5] * 5}
        res_g = impl.diagnose_scaling_curve(gil_runs, p_phys=4)
        self.assertEqual(res_g["bottleneck"], "lock_or_gil_contention")

    def test_env_pinning_and_baseline_sample_count(self) -> None:
        bad = impl.validate_single_thread_env({"OMP_NUM_THREADS": "4"})
        self.assertEqual(len(bad), 3)
        ok = impl.validate_single_thread_env(
            {"OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
        )
        self.assertEqual(ok, [])
        with self.assertRaises(ValueError):
            impl.diagnose_scaling_curve({1: [1.0, 1.0]}, p_phys=2)


if __name__ == "__main__":
    unittest.main()
