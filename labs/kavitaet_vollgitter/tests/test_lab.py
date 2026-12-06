"""Unit, contract, and domain numerical tests for lab 'kavitaet_vollgitter'."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np

LAB_DIR = Path(__file__).resolve().parents[1]
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from impl import run_cpp_self_check, verify_sha256_manifest  # noqa: E402
from model import describe_model  # noqa: E402


class LabContractTest(unittest.TestCase):
    def test_model_and_config(self) -> None:
        info = describe_model()
        self.assertEqual(info["lab_id"], "kavitaet_vollgitter")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_galerkin_holdout_and_poisson_basis(self) -> None:
        exp_basis = str(LAB_DIR / "experiments" / "basis")
        if exp_basis not in sys.path:
            sys.path.insert(0, exp_basis)
        from kavitaet import Cavity

        info = describe_model()
        params = info["parameters"]
        tols = info["tolerances"]

        galerkin = json.loads(
            (LAB_DIR / "results" / "daten" / "galerkin_modell.json").read_text(encoding="ascii")
        )
        self.assertEqual(galerkin["train_re"], params["fit_reynolds"])
        self.assertEqual(galerkin["validation_re"], params["val_reynolds"])
        self.assertEqual(galerkin["target_re"], params["target_reynolds"])
        self.assertNotIn(galerkin["target_re"], galerkin["train_re"])
        self.assertLess(float(galerkin["projection_check_abs"]), float(tols["galerkin_projection_abs_max"]))
        self.assertLess(float(galerkin["jacobian_check_rel"]), float(tols["galerkin_jacobian_rel_max"]))

        # Verify exact Poisson DST solver & positive D2Q9 C++ kernel
        cav = Cavity(17, float(params["target_reynolds"]))
        grid = np.linspace(0.0, 1.0, 17)[1:-1]
        yy, xx = np.meshgrid(grid, grid, indexing="ij")
        psi_exact = np.sin(np.pi * xx) * np.sin(np.pi * yy)
        omega = -(
            (np.pad(psi_exact, 1)[:-2, 1:-1] + np.pad(psi_exact, 1)[2:, 1:-1]
             + np.pad(psi_exact, 1)[1:-1, :-2] + np.pad(psi_exact, 1)[1:-1, 2:]
             - 4.0 * psi_exact)
            / (cav.h ** 2)
        )
        self.assertLess(float(np.max(np.abs(cav.psi(cav.h * omega)[1:-1, 1:-1] - psi_exact))), 1.0e-12)

        cpp_res = run_cpp_self_check()
        self.assertEqual(cpp_res["status"], "ok")


if __name__ == "__main__":
    unittest.main()
