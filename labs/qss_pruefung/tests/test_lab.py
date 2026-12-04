"""Unit and contract tests for lab 'qss_pruefung'."""

from __future__ import annotations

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
        self.assertEqual(info["lab_id"], 'qss_pruefung')

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_contact_comparison(self) -> None:
        import runpy
        mod = runpy.run_path(str(LAB_DIR / "experiments" / "kontaktvergleich.py"))
        self.assertIn("compare", mod)


if __name__ == "__main__":
    unittest.main()
