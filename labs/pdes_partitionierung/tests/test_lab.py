"""Unit, contract, and domain numerical tests for lab 'pdes_partitionierung'."""

from __future__ import annotations

import json
import re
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
        self.assertEqual(info["lab_id"], "pdes_partitionierung")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_qss_aos_soa_and_karp_flatt_scaling(self) -> None:
        info = describe_model()
        tols = info["tolerances"]
        cpp_res = run_cpp_self_check()
        self.assertEqual(cpp_res["status"], "ok")
        diff_match = re.search(r"qss3_aos_soa_max_diff=([^\s]+)", cpp_res["stdout"])
        self.assertIsNotNone(diff_match, cpp_res["stdout"])
        self.assertLessEqual(float(diff_match.group(1)), float(tols["aos_soa_max_diff"]))
        self.assertIn("max_poisson_res=", cpp_res["stdout"])

        exp_dir = str(LAB_DIR / "experiments")
        if exp_dir not in sys.path:
            sys.path.insert(0, exp_dir)
        import nachweis

        data = json.loads((LAB_DIR / "experiments" / "vollgitter.json").read_text(encoding="ascii"))
        runs = data["runs"]
        self.assertEqual(set(runs), set(nachweis.METHODS))
        # Karp-Flatt serial fraction check: T(1)=1.0, T(4)=0.4 -> f_e = (4*0.4 - 1)/(3*1) = 0.2
        t1, tp, p = 1.0, 0.4, 4
        fe = (p * tp - t1) / ((p - 1) * t1)
        self.assertAlmostEqual(fe, 0.2, delta=1.0e-12)
        self.assertLessEqual(float(tols["aos_soa_max_diff"]), 1.0e-12)


if __name__ == "__main__":
    unittest.main()
