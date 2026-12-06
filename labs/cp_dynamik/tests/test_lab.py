"""Unit, contract, and domain numerical tests for lab 'cp_dynamik'."""

from __future__ import annotations

import csv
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
        self.assertEqual(info["lab_id"], "cp_dynamik")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_cp1_ode_reference_and_positivity(self) -> None:
        exp_dir = str(LAB_DIR / "experiments")
        if exp_dir not in sys.path:
            sys.path.insert(0, exp_dir)
        import populationen as pop

        info = describe_model()
        tols = info["tolerances"]

        nominal_dop = pop.reference([1.0, 1.0], "DOP853")
        nominal_radau = pop.reference([1.0, 1.0], "Radau")
        table = [pop.cp1.CP1_TASK_B_TERMINAL_VALUES[name] for name in pop.NAMES]

        np.testing.assert_allclose(
            nominal_dop[-1],
            table,
            rtol=0.0,
            atol=float(tols["cp1_terminal_atol"]),
        )
        np.testing.assert_allclose(
            nominal_dop,
            nominal_radau,
            rtol=0.0,
            atol=float(tols["dop853_vs_radau_atol"]),
        )
        self.assertTrue(bool((nominal_dop > 0.0).all()))

        pop_meta = json.loads(
            (LAB_DIR / "results" / "messung" / "population.json").read_text(encoding="ascii")
        )
        self.assertLessEqual(float(pop_meta["max_dop853_radau"]), float(tols["dop853_vs_radau_atol"]))

        with (LAB_DIR / "results" / "messung" / "kavitaet_einzel.csv").open(encoding="ascii", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 84)
        self.assertTrue(all(np.isfinite(float(r["score"])) for r in rows))


if __name__ == "__main__":
    unittest.main()
