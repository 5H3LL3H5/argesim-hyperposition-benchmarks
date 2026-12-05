"""Standalone unit tests for III_12 blind algorithm reconstruction."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII12VerificationProtocol(unittest.TestCase):
    """Verify 7-step verification protocol and ranking reversal math."""

    def test_ranking_reversal_theorem_values(self) -> None:
        # satz:III_12_ranking_reversal: 224/456 = 49.1%, 224/350 = 64.0%
        # Costs (1, 3) vs (2, 1): A wins iff p > 2/3
        r_high = impl.analyze_ranking_reversal(
            456, 350, 224, (1.0, 3.0), (2.0, 1.0), weight_p=0.75
        )
        self.assertAlmostEqual(float(r_high["pass_rate_started"]), 224 / 456, places=4)
        self.assertAlmostEqual(float(r_high["pass_rate_completed"]), 224 / 350, places=4)
        self.assertEqual(r_high["winner"], "A")

        r_low = impl.analyze_ranking_reversal(
            456, 350, 224, (1.0, 3.0), (2.0, 1.0), weight_p=0.5
        )
        self.assertEqual(r_low["winner"], "B")

    def test_seven_step_protocol_pass_and_guard_failures(self) -> None:
        ok = impl.execute_seven_step_protocol(
            observables=["x_l", "alpha"],
            budgets=[1e-4, 1e-4],
            stiffness_ratio=100.0,
            classical_ref_error=1e-6,
            use_surrogate=True,
            surrogate_guarded=True,
            c_data=1.0,
            c_train=5.0,
            c_inf=0.01,
            c_ref=0.1,
            controlled_plant=True,
            pbh_observable=True,
            joseph_psd_ok=True,
            git_commit="c5b7c25",
            seed=42,
            data_sha256="deadbeef" * 8,
        )
        self.assertTrue(ok.all_passed)
        self.assertEqual(ok.recommended_classical_solver, "esdirk32_or_BDF")
        self.assertEqual(len(ok.manifest_sha256), 64)

        bad = impl.execute_seven_step_protocol(
            observables=["x_l"],
            budgets=[1e-4],
            use_surrogate=True,
            surrogate_guarded=False,
            c_inf=1.0,
            c_ref=0.5,
            git_commit="c5b7c25",
            data_sha256="",
        )
        self.assertFalse(bad.all_passed)
        self.assertIn("step4_unjustified_surrogate_no_breakeven", bad.failed_steps)
        self.assertIn("step5_unguarded_surrogate", bad.failed_steps)
        self.assertIn("step7_traceability_manifest", bad.failed_steps)


if __name__ == "__main__":
    unittest.main()
