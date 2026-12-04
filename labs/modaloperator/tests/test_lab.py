"""Unit and contract tests for lab 'modaloperator'."""

from __future__ import annotations

import importlib.util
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
        self.assertEqual(info["lab_id"], 'modaloperator')

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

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
