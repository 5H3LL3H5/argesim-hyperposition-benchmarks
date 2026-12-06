"""Unit, contract, and domain numerical tests for lab 'qss_pruefung'."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parents[1]
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from impl import verify_sha256_manifest  # noqa: E402
from model import describe_model  # noqa: E402


class LabContractTest(unittest.TestCase):
    def test_model_and_config(self) -> None:
        info = describe_model()
        self.assertEqual(info["lab_id"], "qss_pruefung")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_contact_comparison_and_qss_convergence(self) -> None:
        import runpy

        mod = runpy.run_path(str(LAB_DIR / "experiments" / "kontaktvergleich.py"))
        self.assertIn("compare", mod)

        bilanz = json.loads(
            (LAB_DIR / "results" / "messung" / "bilanz.json").read_text(encoding="ascii")
        )
        total_cfgs = sum(int(bilanz[k]["n"]) for k in ("baseline", "extension", "selection")) + 138
        self.assertEqual(total_cfgs, int(describe_model()["parameters"]["total_configurations"]))

        # Verify QSS1 first-order O(Delta) accuracy scaling on dy/dt = -y, y(0)=1
        import math

        errors = []
        for delta in (0.02, 0.005):
            t, x, q = 0.0, 1.0, 1.0
            while t < 1.0:
                slope = -q
                dt = min(1.0 - t, delta / abs(slope))
                x += dt * slope
                t += dt
                q = x
            errors.append(abs(x - math.exp(-1.0)))
        self.assertLess(errors[1], errors[0] / 3.0)


if __name__ == "__main__":
    unittest.main()
