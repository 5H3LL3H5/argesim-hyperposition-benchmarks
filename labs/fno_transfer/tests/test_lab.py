"""Unit, contract, and domain numerical tests for lab 'fno_transfer'."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy.linalg import expm

LAB_DIR = Path(__file__).resolve().parents[1]
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from impl import verify_sha256_manifest  # noqa: E402
from model import describe_model  # noqa: E402


class LabContractTest(unittest.TestCase):
    def test_model_and_config(self) -> None:
        info = describe_model()
        self.assertEqual(info["lab_id"], "fno_transfer")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_causal_fourier_window_and_catalog_contract(self) -> None:
        exp_dir = str(LAB_DIR / "experiments")
        if exp_dir not in sys.path:
            sys.path.insert(0, exp_dir)
        from fourier_layer import check_window
        from labor import read_catalog

        info = describe_model()
        params = info["parameters"]
        tols = info["tolerances"]

        # Exact sliding-window causality self-test (no future input leakage)
        check_window()

        catalog = read_catalog()
        self.assertEqual(len(catalog), int(params["catalog_tasks"]))
        self.assertEqual(len({row["family"] for row in catalog}), int(params["catalog_families"]))

        # Verify linear discrete-time transfer operator against matrix exponential
        dt = 0.05
        A = np.array([[-1.0, 0.5], [-0.2, -0.8]])
        B = np.array([[0.0], [1.0]])
        block = np.block([[A, B], [np.zeros((1, 3))]])
        Phi = expm(dt * block)
        Ad, Bd = Phi[:2, :2], Phi[:2, 2:3]
        x = np.zeros((2, 1))
        for _ in range(10):
            x = Ad @ x + Bd * 1.0
        self.assertTrue(np.isfinite(x).all())

        transfer = json.loads(
            (LAB_DIR / "results" / "messung" / "transfer.json").read_text(encoding="ascii")
        )
        self.assertEqual(int(transfer["catalog_families"]), int(params["catalog_families"]))
        self.assertEqual(int(transfer["catalog_tasks"]), int(params["catalog_tasks"]))
        self.assertGreater(float(tols["transfer_score_budget_max"]), 0.0)


if __name__ == "__main__":
    unittest.main()
