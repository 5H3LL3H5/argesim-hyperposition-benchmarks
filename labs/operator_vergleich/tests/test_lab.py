"""Unit, contract, and domain numerical tests for lab 'operator_vergleich'."""

from __future__ import annotations

import csv
import json
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy.linalg import svd

LAB_DIR = Path(__file__).resolve().parents[1]
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from impl import verify_sha256_manifest  # noqa: E402
from model import describe_model  # noqa: E402


class LabContractTest(unittest.TestCase):
    def test_model_and_config(self) -> None:
        info = describe_model()
        self.assertEqual(info["lab_id"], "operator_vergleich")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_causal_history_svd_readout_and_matrix(self) -> None:
        info = describe_model()
        tols = info["tolerances"]
        seed = int(info["config"]["deterministic_seed"])
        rng = np.random.default_rng(seed)

        # Causal sliding window mask check: future inputs cannot influence earlier outputs
        steps = 8
        u = rng.normal(size=(2, steps))
        u_mod = u.copy()
        u_mod[:, 4:] += 10.0
        prior = np.pad(u, ((0, 0), (steps - 1, 0)), mode="constant")
        prior_mod = np.pad(u_mod, ((0, 0), (steps - 1, 0)), mode="constant")
        for t in range(4):
            w_a = prior[:, t : t + steps]
            w_b = prior_mod[:, t : t + steps]
            self.assertLess(float(np.max(np.abs(w_a - w_b))), float(tols["causality_leakage_max"]))

        # Rank-deficient orthogonal SVD readout recovery
        basis_full = np.eye(6, 4)
        basis_rank_def = np.column_stack([basis_full, basis_full[:, 0] + 2.0 * basis_full[:, 1]])
        u_orth, s_vals, _ = svd(basis_rank_def, full_matrices=False)
        rank = int(np.sum(s_vals > float(info["parameters"]["svd_rcond"]) * s_vals[0]))
        self.assertEqual(rank, 4)
        img = u_orth[:, :rank]
        target = img @ np.array([1.5, -0.7, 0.3, 2.1])
        coeffs = np.linalg.solve(img.T @ img, img.T @ target)
        residual = float(np.linalg.norm(img @ coeffs - target))
        self.assertLess(residual, float(tols["svd_projection_residual_max"]))

        op_json = json.loads(
            (LAB_DIR / "results" / "messung" / "operator_vergleich.json").read_text(encoding="ascii")
        )
        self.assertEqual(int(op_json["operator_count"]), int(info["parameters"]["operator_families"]))

        with (LAB_DIR / "results" / "messung" / "operator_matrix.csv").open(encoding="ascii", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), int(info["parameters"]["matrix_rows"]))
        scored = [r for r in rows if r["accepted"] and r["total"]]
        self.assertGreater(len(scored), 50)
        self.assertTrue(all(int(r["accepted"]) <= int(r["total"]) for r in scored))


if __name__ == "__main__":
    unittest.main()
