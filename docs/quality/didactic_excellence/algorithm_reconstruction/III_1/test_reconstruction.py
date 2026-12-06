"""Standalone unit tests for III_1 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII1BenchmarkEvaluation(unittest.TestCase):
    """Verify two-stage error budget, Dolan-More profile, and Pareto front."""

    def test_error_budget_and_dolan_more_properties(self) -> None:
        refs = {
            "P1": impl.ReferenceSpec("P1", (1.0, 2.0), ("hit",), (1e-3, 1e-3), (1e-3, 1e-3)),
            "P2": impl.ReferenceSpec("P2", (10.0,), (), (1e-2,), (1e-3,)),
        }
        runs = [
            impl.CandidateRun("P1", "A", 1.0, (1.0005, 2.0005), ("hit",)),
            impl.CandidateRun("P1", "B", 0.5, (1.0005, 2.0005), ("miss",)),  # event mismatch
            impl.CandidateRun("P1", "C", 2.0, (1.0001, 2.0001), ("hit",)),
            impl.CandidateRun("P2", "A", 3.0, (10.005,), ()),
            impl.CandidateRun("P2", "B", 1.5, (10.005,), ()),
            impl.CandidateRun("P2", "C", 2.0, (10.5,), ()),  # accuracy miss
        ]
        ev = impl.evaluate_error_budget(runs, refs)
        by_key = {(r.problem, r.solver): r for r in ev}
        self.assertEqual(by_key[("P1", "B")].status, "event_mismatch")
        self.assertEqual(by_key[("P2", "C")].status, "accuracy_miss")
        self.assertEqual(by_key[("P1", "A")].ratio_r, 1.0)
        self.assertEqual(by_key[("P1", "C")].ratio_r, 2.0)

        prof = impl.dolan_more_profile(ev, ["A", "B", "C"], ["P1", "P2"])
        # Win rate rho(1) and robustness rho(inf)
        self.assertAlmostEqual(prof["A"](1.0), 0.5, places=12)
        self.assertAlmostEqual(prof["A"](10.0), 1.0, places=12)
        self.assertAlmostEqual(prof["B"](10.0), 0.5, places=12)
        self.assertAlmostEqual(prof["C"](10.0), 0.5, places=12)
        # Monotonicity of Dolan-More curves
        for s in ("A", "B", "C"):
            self.assertLessEqual(prof[s](1.0), prof[s](2.0))
            self.assertLessEqual(prof[s](2.0), prof[s](1e6))

    def test_pareto_front_filtering(self) -> None:
        pts = [(1.0, 2.0), (1.0, 0.8), (2.0, 0.9), (3.0, 0.4), (4.0, 0.5)]
        full_front = impl.pareto_front(pts, admissible_only=False)
        adm_front = impl.pareto_front(pts, admissible_only=True)
        self.assertEqual(full_front, [(1.0, 0.8), (3.0, 0.4)])
        self.assertEqual(adm_front, [(1.0, 0.8), (3.0, 0.4)])
        self.assertTrue(all(math.isfinite(s) for _, s in adm_front))


if __name__ == "__main__":
    unittest.main()
