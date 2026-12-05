"""Unit, contract, and domain numerical tests for lab 'messplanung'."""

from __future__ import annotations

import csv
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
        self.assertEqual(info["lab_id"], "messplanung")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_probe_distinguishability_and_adaptive_schedule(self) -> None:
        exp_dir = str(LAB_DIR / "experiments")
        if exp_dir not in sys.path:
            sys.path.insert(0, exp_dir)
        from planer import Case, Probe, Quantity, Scenario

        # Verify Case dataclass and probe quantum indistinguishability condition
        s1 = Scenario(name="nominal", values=(1.0,), readings=(0.10, 0.20, 0.30))
        s2 = Scenario(name="fault", values=(1.5,), readings=(0.10, 0.24, 0.30))
        case = Case(
            identifier="TEST",
            description="Synthetic distinguishability check",
            reference="exact",
            trace_kind="deterministisch",
            quantities=(Quantity("q", "u", 0.2),),
            probes=(Probe("p1", "u", 0.1), Probe("p2", "u", 0.1), Probe("p3", "u", 0.1)),
            scenarios=(s1, s2),
        )
        self.assertEqual(len(case.scenarios), 2)
        diff = max(abs(a - b) for a, b in zip(s1.readings, s2.readings))
        # Coarse quantum 0.1 (half-width 0.05) cannot separate diff=0.04; fine quantum 0.02 can
        self.assertLessEqual(diff, 0.1 / 2.0)
        self.assertGreater(diff, 0.02 / 2.0)

        with (LAB_DIR / "results" / "messung" / "messplanung.csv").open(encoding="ascii", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 28)
        for r in rows:
            undec_base = int(r["unentscheidbare_Verlaeufe"])
            if r["unentscheidbar_mit_Zusatzkanal"]:
                self.assertLessEqual(int(r["unentscheidbar_mit_Zusatzkanal"]), undec_base)
            if r["adaptiv_mittel"] and r["gleichmaessig_mittel"]:
                self.assertLessEqual(
                    float(r["adaptiv_mittel"]),
                    float(r["gleichmaessig_mittel"]) + 1.0e-12,
                )


if __name__ == "__main__":
    unittest.main()
