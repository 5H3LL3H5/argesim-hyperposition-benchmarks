"""Unit, contract, and domain numerical tests for lab 'kavitaet_verlauf'."""

from __future__ import annotations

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
        self.assertEqual(info["lab_id"], "kavitaet_verlauf")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_design_summary(self) -> None:
        info = describe_model()
        params = info["parameters"]
        design = json.loads((LAB_DIR / "results" / "design.json").read_text(encoding="ascii"))
        self.assertEqual(design["positions"], int(params["design_positions"]))
        self.assertEqual(design["models"], int(params["design_models"]))

    def test_domain_d2q9_aos_soa_and_mass_conservation(self) -> None:
        import csv

        cpp_res = run_cpp_self_check()
        self.assertEqual(cpp_res["status"], "ok")
        re1000 = json.loads((LAB_DIR / "results" / "n257_re1000.json").read_text(encoding="ascii"))
        self.assertEqual(int(re1000["n"]), 257)
        self.assertEqual(int(re1000["re"]), 1000)
        with (LAB_DIR / "results" / "n257_re1000.csv").open(encoding="ascii", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertGreater(len(rows), 10)
        max_mass_drift = max(abs(float(r["mean_rho"]) - 1.0) for r in rows)
        self.assertLess(max_mass_drift, 0.025)


if __name__ == "__main__":
    unittest.main()
