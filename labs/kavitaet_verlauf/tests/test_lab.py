"""Unit and contract tests for lab 'kavitaet_verlauf'."""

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
        self.assertEqual(info["lab_id"], 'kavitaet_verlauf')

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_design_summary(self) -> None:
        import json
        design = json.loads((LAB_DIR / "results" / "design.json").read_text(encoding="ascii"))
        self.assertEqual(design["positions"], 316)
        self.assertEqual(design["models"], 14)


if __name__ == "__main__":
    unittest.main()
