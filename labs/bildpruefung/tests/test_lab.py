"""Unit, contract, and domain numerical tests for lab 'bildpruefung'."""

from __future__ import annotations

import collections
import csv
import math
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
        self.assertEqual(info["lab_id"], "bildpruefung")
        self.assertIn("parameters", info)
        self.assertIn("tolerances", info)

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_phase_continuity_and_dolan_more_profiles(self) -> None:
        info = describe_model()
        tols = info["tolerances"]
        meas = LAB_DIR / "results" / "messung"

        with (meas / "c05_phasen.csv").open(encoding="ascii", newline="") as f:
            phases = list(csv.DictReader(f))
        for stage, threshold in enumerate((5.8, 2.5, 5.8), 1):
            tail = [r for r in phases if int(r["phase"]) == stage][-1]
            head = next(r for r in phases if int(r["phase"]) == stage + 1)
            for key in ("time_s", "y1", "y2"):
                self.assertAlmostEqual(
                    float(tail[key]),
                    float(head[key]),
                    delta=float(tols["c05_phase_continuity_atol"]),
                )
            self.assertAlmostEqual(
                float(head["y1"]),
                threshold,
                delta=float(tols["c05_threshold_atol"]),
            )

        with (meas / "c12_bahnen.csv").open(encoding="ascii", newline="") as f:
            c12 = list(csv.DictReader(f))
        self.assertEqual([float(r["t_s"]) for r in c12], [0.0, 1.0, 2.0, 3.0, 4.0])
        for row in c12:
            ke = 0.5 * sum(float(row[f"v{j}_m_s"]) ** 2 for j in range(1, 5))
            self.assertAlmostEqual(ke, 0.5, places=12)

        with (meas / "456_arbeit_fehler.csv").open(encoding="ascii", newline="") as f:
            rows_456 = list(csv.DictReader(f))
        self.assertEqual(len(rows_456), 456)
        counts = collections.Counter(r["status"] for r in rows_456)
        self.assertEqual(counts["pass"], 224)

        with (meas / "57_leistungsprofile.csv").open(encoding="ascii", newline="") as f:
            prof = list(csv.DictReader(f))
        by_cfg: dict[tuple[str, str], list[tuple[float, int]]] = collections.defaultdict(list)
        for r in prof:
            self.assertEqual(int(r["nenner"]), 8)
            by_cfg[(r["verfahren"], r["quantum"])].append((float(r["tau"]), int(r["anzahl"])))
        for pts in by_cfg.values():
            pts.sort()
            vals = [cnt for _, cnt in pts]
            self.assertTrue(all(a <= b for a, b in zip(vals, vals[1:])))
            self.assertTrue(all(0 <= v <= 8 for v in vals))

        with (meas / "c19r_projektion.csv").open(encoding="ascii", newline="") as f:
            proj = list(csv.DictReader(f))
        for regel in ("Zentren fest", "Flaechen fest"):
            q_weights = [
                float(r["gewicht"])
                for r in proj
                if r["h"] == "0.5" and r["ort"] == "Quelle" and r["regel"] == regel
            ]
            b_weights = [
                float(r["gewicht"])
                for r in proj
                if r["h"] == "0.5" and r["ort"] == "Brunnen" and r["regel"] == regel
            ]
            self.assertTrue(
                np.isclose(sum(q_weights), 1.0, atol=float(tols["c19r_weight_sum_atol"]))
            )
            self.assertTrue(
                np.isclose(sum(b_weights), 1.0, atol=float(tols["c19r_weight_sum_atol"]))
            )
            self.assertTrue(math.isfinite(sum(b_weights)))


if __name__ == "__main__":
    unittest.main()
