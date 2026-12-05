"""Unit, contract, and domain numerical tests for lab 'modaloperator'."""

from __future__ import annotations

import importlib.util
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
        self.assertEqual(info["lab_id"], "modaloperator")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_pure_numpy_modal_projection(self) -> None:
        # Pure-NumPy DST orthogonality & discrete Laplacian diagonalization (runs without SciPy)
        n = 11
        j = np.arange(1, n + 1)[:, None]
        k = np.arange(1, n + 1)[None, :]
        dst_mat = np.sqrt(2.0 / (n + 1)) * np.sin(np.pi * j * k / (n + 1))
        np.testing.assert_allclose(dst_mat @ dst_mat.T, np.eye(n), atol=1.0e-13)

        lap_1d = -2.0 * np.eye(n) + np.eye(n, k=1) + np.eye(n, k=-1)
        eig_expected = -4.0 * (np.sin(np.pi * np.arange(1, n + 1) / (2.0 * (n + 1))) ** 2)
        diag = dst_mat @ lap_1d @ dst_mat.T
        np.testing.assert_allclose(np.diag(diag), eig_expected, atol=1.0e-12)
        np.testing.assert_allclose(diag - np.diag(np.diag(diag)), 0.0, atol=1.0e-12)

    @unittest.skipUnless(
        importlib.util.find_spec("scipy") is not None,
        "requires scipy",
    )
    def test_domain_physics_and_paired_intervals(self) -> None:
        sys.path.insert(0, str(LAB_DIR / "experiments"))
        import physics

        x, y = physics.fixed_split(8, 42201, 13)
        fit = physics.Modal.fit(x, y)
        self.assertEqual(fit.blocks.shape, (6, 2, 2))


if __name__ == "__main__":
    unittest.main()
