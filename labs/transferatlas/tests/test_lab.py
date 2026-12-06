"""Unit, contract, and domain numerical tests for lab 'transferatlas'."""

from __future__ import annotations

import csv
from fractions import Fraction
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
        self.assertEqual(info["lab_id"], "transferatlas")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_philosophers_liveness_and_dual_catalog_bounds(self) -> None:
        info = describe_model()
        params = info["parameters"]
        tols = info["tolerances"]

        # Exact rational LP-dual interval verification on C19R source rates
        with (LAB_DIR / "results" / "messung" / "quelle_einzeln.csv").open(encoding="ascii", newline="") as f:
            qrows = list(csv.DictReader(f))
        self.assertGreater(len(qrows), 100)
        for r in qrows[:200]:
            lo = Fraction(r["untergrenze"])
            hi = Fraction(r["obergrenze"])
            ref = Fraction(r["referenz"])
            self.assertLessEqual(lo, hi)
            self.assertLessEqual(lo, ref)
            self.assertLessEqual(ref, hi)

        phil = json.loads(
            (LAB_DIR / "results" / "messung" / "philosophen.json").read_text(encoding="ascii")
        )
        self.assertTrue(bool(phil["unprotected"]["summary"]["deadlocked"]))
        self.assertFalse(bool(phil["atomic"]["summary"]["deadlocked"]))
        self.assertEqual(int(tols["philosopher_deadlock_atomic"]), 0)
        self.assertGreater(int(phil["atomic"]["summary"]["meals"]), 0)

        with (LAB_DIR / "results" / "messung" / "katalog.csv").open(encoding="ascii", newline="") as f:
            krows = list(csv.DictReader(f))
        self.assertEqual(len(krows), int(params["catalog_rows"]))
        for r in krows:
            self.assertLessEqual(int(r["summe_gelernt"]), int(r["summe_optimum"]) + 100)


if __name__ == "__main__":
    unittest.main()
