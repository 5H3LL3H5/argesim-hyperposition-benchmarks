"""Unit, contract, and domain numerical tests for lab 'codano'."""

from __future__ import annotations

import importlib.util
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
        self.assertEqual(info["lab_id"], "codano")
        self.assertEqual(info["book_section"], "III.8")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_coupled_reaction_diffusion_expm_invariants(self) -> None:
        info = describe_model()
        params = info["parameters"]
        tols = info["tolerances"]

        du = float(params["diffusion_u"])
        dv = float(params["diffusion_v"])
        rate = float(params["exchange_rate_r"])
        horizon = float(params["horizon_t"])
        n = int(params["grid_n"])

        grid = np.linspace(0.0, 1.0, n)
        yy, xx = np.meshgrid(grid, grid, indexing="ij")
        phi = np.sin(np.pi * xx) * np.sin(np.pi * yy)
        self.assertLess(float(np.max(np.abs(phi[[0, -1], :]))), float(tols["dirichlet_boundary_max"]))
        self.assertLess(float(np.max(np.abs(phi[:, [0, -1]]))), float(tols["dirichlet_boundary_max"]))

        mu_11 = 2.0 * (np.pi ** 2)
        mat = np.array(
            [[-rate - du * mu_11, rate], [rate, -rate - dv * mu_11]],
            dtype=np.float64,
        )
        prop = expm(horizon * mat)
        a0 = np.array([1.0, 0.0])
        aT = prop @ a0
        # Positivity, energy decay, and cross-field coupling gain
        self.assertGreater(float(aT[0]), 0.0)
        self.assertGreater(float(aT[1]), 0.05)
        self.assertLess(float(np.linalg.norm(aT)), float(np.linalg.norm(a0)))

        # Pure exchange (D=0) conserves total mass u + v
        mat_pure = np.array([[-rate, rate], [rate, -rate]], dtype=np.float64)
        a_pure = expm(horizon * mat_pure) @ np.array([1.3, 0.7])
        self.assertAlmostEqual(float(np.sum(a_pure)), 2.0, delta=float(tols["symmetry_atol"]))

        # Symmetric diffusion yields identical cross-field impulse response
        mat_sym = np.array([[-rate - du * mu_11, rate], [rate, -rate - du * mu_11]])
        prop_sym = expm(horizon * mat_sym)
        self.assertAlmostEqual(
            float(prop_sym[0, 1]),
            float(prop_sym[1, 0]),
            delta=float(tols["symmetry_atol"]),
        )

        summary = json.loads((LAB_DIR / "results" / "summary.json").read_text(encoding="ascii"))
        self.assertEqual(summary["lab_id"], "codano")

    @unittest.skipUnless(
        importlib.util.find_spec("torch") is not None
        and importlib.util.find_spec("neuralop") is not None,
        "requires torch and neuralop",
    )
    def test_optional_neuralop_austausch(self) -> None:
        exp_dir = str(LAB_DIR / "experiments")
        if exp_dir not in sys.path:
            sys.path.insert(0, exp_dir)
        import test_austausch

        suite = unittest.defaultTestLoader.loadTestsFromModule(test_austausch)
        res = unittest.TextTestRunner(verbosity=0).run(suite)
        self.assertTrue(res.wasSuccessful())


if __name__ == "__main__":
    unittest.main()
