"""Unit, contract, and domain numerical tests for lab 'kavitaet_kleingitter'."""

from __future__ import annotations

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
        self.assertEqual(info["lab_id"], "kavitaet_kleingitter")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_poisson_dst_and_jacobian_directional_derivative(self) -> None:
        exp_dir = str(LAB_DIR / "experiments")
        if exp_dir not in sys.path:
            sys.path.insert(0, exp_dir)
        from kavitaet import Cavity

        info = describe_model()
        params = info["parameters"]
        tols = info["tolerances"]

        cav = Cavity(int(params["grid_n"]), float(params["reynolds"]))
        # Manufactured streamfunction psi = sin(pi*x)*sin(pi*y) -> discrete Poisson inversion
        m = cav.m
        grid = np.linspace(0.0, 1.0, int(params["grid_n"]))[1:-1]
        yy, xx = np.meshgrid(grid, grid, indexing="ij")
        psi_exact = np.sin(np.pi * xx) * np.sin(np.pi * yy)
        omega = -(
            (np.pad(psi_exact, 1)[:-2, 1:-1] + np.pad(psi_exact, 1)[2:, 1:-1]
             + np.pad(psi_exact, 1)[1:-1, :-2] + np.pad(psi_exact, 1)[1:-1, 2:]
             - 4.0 * psi_exact)
            / (cav.h ** 2)
        )
        psi_rec = cav.psi(cav.h * omega)[1:-1, 1:-1]
        self.assertLess(float(np.max(np.abs(psi_rec - psi_exact))), float(tols["poisson_max_abs"]))

        # Directional Jacobian consistency against centered finite difference
        rng = np.random.default_rng(int(info["config"]["deterministic_seed"]))
        x0 = rng.normal(0.0, 0.1, size=m * m)
        v = rng.normal(0.0, 1.0, size=m * m)
        eps = 1.0e-6
        fd = (cav.rhs(0.0, x0 + eps * v) - cav.rhs(0.0, x0 - eps * v)) / (2.0 * eps)
        jv = cav.jac(0.0, x0) @ v
        rel_err = float(np.linalg.norm(fd - jv) / np.linalg.norm(fd))
        self.assertLess(rel_err, float(tols["jacobian_dir_rel"]))

        kontrollen = json.loads(
            (LAB_DIR / "results" / "daten" / "kontrollen.json").read_text(encoding="ascii")
        )
        self.assertLess(float(kontrollen["poisson_max_abs"]), float(tols["poisson_max_abs"]))


if __name__ == "__main__":
    unittest.main()
