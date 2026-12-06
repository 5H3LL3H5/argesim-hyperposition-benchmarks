"""Unit, contract, and domain numerical tests for lab 'revisionspruefung'."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np

LAB_DIR = Path(__file__).resolve().parents[1]
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from impl import verify_sha256_manifest  # noqa: E402
from model import describe_model  # noqa: E402


class LabContractTest(unittest.TestCase):
    def test_model_and_config(self) -> None:
        info = describe_model()
        self.assertEqual(info["lab_id"], "revisionspruefung")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_tvd_transport_conservation_and_taktkalender(self) -> None:
        exp_dir = str(LAB_DIR / "experiments")
        if exp_dir not in sys.path:
            sys.path.insert(0, exp_dir)
        import taktkalender
        import transport_check as tc

        # Verify exact rational tick calendar ordering & integration windows
        taktkalender.main()

        # Verify TVD minmod advection-dispersion mass conservation & positivity (zero source)
        h = 1.0
        c0 = np.zeros((16, 16), dtype=np.float64)
        c0[6:10, 4:8] = 1.0
        zero_src = np.zeros_like(c0)
        mass0 = float(np.sum(c0))
        rate = tc.rhs(c0, h, zero_src)
        self.assertAlmostEqual(float(np.sum(rate)), 0.0, delta=1.0e-12)
        c_adv = c0.copy()
        for _ in range(5):
            k1 = tc.rhs(c_adv, h, zero_src)
            c_adv = c_adv + 0.5 * k1
        self.assertGreaterEqual(float(np.min(c_adv)), -1.0e-14)
        self.assertAlmostEqual(float(np.sum(c_adv)), mass0, delta=1.0e-10)

        c05 = json.loads(
            (LAB_DIR / "results" / "messung" / "c05_quanten_v9_16.json").read_text(encoding="ascii")
        )
        events = c05["expected_events_then_final_states"][:3]
        self.assertTrue(events[0] < events[1] < events[2] < float(c05["window_s"]))


if __name__ == "__main__":
    unittest.main()
