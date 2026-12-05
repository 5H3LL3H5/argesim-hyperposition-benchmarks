"""Standalone unit tests for II_12 blind algorithm reconstruction."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII12ScalingMetrics(unittest.TestCase):
    """Verify Amdahl/Gustafson/Karp-Flatt identities and AoS/SoA strides."""

    def test_amdahl_exact_karp_flatt_recovery(self) -> None:
        # Ideal Amdahl T(p) = (fs + (1-fs)/p)*T1 -> Karp-Flatt recovers fs identically
        fs = 0.15
        t1 = 10.0
        topo = impl.HostTopology(physical_cores=4, logical_cpus=8)
        for p in (2, 4, 8):
            tp = (fs + (1.0 - fs) / p) * t1
            m = impl.compute_scaling_metrics(t1, tp, p, scaling_type="strong", topology=topo)
            assert m.karp_flatt_fe is not None
            self.assertAlmostEqual(m.karp_flatt_fe, fs, places=12)
            self.assertFalse(m.negative_speedup)

    def test_weak_scaling_and_negative_speedup(self) -> None:
        topo = impl.HostTopology(physical_cores=2, logical_cpus=4)
        m_neg = impl.compute_scaling_metrics(1.0, 1.5, 4, scaling_type="strong", topology=topo)
        self.assertTrue(m_neg.negative_speedup)
        self.assertEqual(m_neg.worker_mode, "smt_threads")

        m_weak = impl.compute_scaling_metrics(2.0, 2.5, 4, scaling_type="weak", topology=topo)
        self.assertAlmostEqual(m_weak.efficiency, 0.8, places=12)
        self.assertAlmostEqual(m_weak.speedup, 3.2, places=12)
        self.assertAlmostEqual(m_weak.karp_flatt_fe or 0.0, (2.5 / 2.0 - 1.0) / 3.0, places=12)

    def test_aos_and_soa_strides(self) -> None:
        nx, ny = 10, 8
        self.assertEqual(impl.idx_aos(1, 0, 2, nx) - impl.idx_aos(0, 0, 2, nx), 9)
        self.assertEqual(impl.idx_soa(1, 0, 2, nx, ny) - impl.idx_soa(0, 0, 2, nx, ny), 1)


if __name__ == "__main__":
    unittest.main()
