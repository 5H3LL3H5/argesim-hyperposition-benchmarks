"""Unit, contract, and domain numerical tests for lab 'physik_residual'."""

from __future__ import annotations

from fractions import Fraction as F
import json
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parents[1]
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from impl import run_cpp_self_check, verify_sha256_manifest  # noqa: E402
from model import describe_model  # noqa: E402


class LabContractTest(unittest.TestCase):
    def test_model_and_config(self) -> None:
        info = describe_model()
        self.assertEqual(int(info["parameters"]["stencil_coeff_den"]), 4)
        self.assertEqual(info["lab_id"], "physik_residual")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_exact_rational_taylor_enclosure_and_cpp_stencil(self) -> None:
        exp_dir = str(LAB_DIR / "experiments")
        if exp_dir not in sys.path:
            sys.path.insert(0, exp_dir)
        import kompartimente as komp

        info = describe_model()
        self.assertEqual(int(info["parameters"]["stencil_coeff_den"]), 4)
        # Exact rational compartment Taylor certificate vs continuous expm enclosure
        center, rem = komp.taylor(komp.ZERO, 2500, komp.NOMINAL, 8)
        self.assertGreater(rem, F(0))
        self.assertLess(rem, komp.BUDGET)
        # Total mass conservation with zero loss rate k01=0
        c_zero_loss, _ = komp.taylor((F(10), F(5), F(0)), 0, (F(0), F(1, 10), F(1, 20)), 8)
        self.assertEqual(sum(c_zero_loss), F(15))

        res_json = json.loads(
            (LAB_DIR / "results" / "messung" / "physik_residual.json").read_text(encoding="ascii")
        )
        for row in res_json["c15"]["suites"][0]["rows"]:
            self.assertLessEqual(float(row["max_observed_l1"]), float(row["max_certified_l1"]) + 1.0e-12)
            self.assertEqual(int(row["fallback"]), 0)

        cpp_res = run_cpp_self_check()
        self.assertEqual(cpp_res["status"], "ok")
        self.assertIn("max_res=0", cpp_res["stdout"])


if __name__ == "__main__":
    unittest.main()
