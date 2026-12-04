"""Unit and contract tests for lab 'core_bachelor'."""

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
        self.assertEqual(info["lab_id"], 'core_bachelor')

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_rk4_and_benchmarkbilanz(self) -> None:
        import runpy
        runpy.run_path(str(LAB_DIR / "experiments" / "rk4_vertrag.py"), run_name="__main__")
        runpy.run_path(str(LAB_DIR / "experiments" / "beispiele" / "benchmarkbilanz.py"), run_name="__main__")
        runpy.run_path(str(LAB_DIR / "experiments" / "beispiele" / "c05.py"), run_name="__main__")

    def test_brent_r90_k_01_sub_ulp_brackets(self) -> None:
        import math
        import runpy
        from fractions import Fraction

        mod = runpy.run_path(str(LAB_DIR / "experiments" / "beispiele" / "ereignis.py"))
        brent = mod["brent"]
        bracket = mod["EventBracket"]
        bound = 2.0**-54
        for direction in (1, -1):
            exact = Fraction(-direction, 2**55)
            left, right = (-bound, 2.0) if direction == 1 else (-2.0, bound)
            result = brent(lambda t, e=exact: float(Fraction(t) - e), left, right, 1.0)
            if isinstance(result, bracket):
                self.assertEqual(result.diagnosis, "time_resolution")
                self.assertLessEqual(Fraction(result.left), exact)
                self.assertLessEqual(exact, Fraction(result.right))
                self.assertEqual(math.nextafter(result.left, math.inf), result.right)
            else:
                self.assertLessEqual(abs(Fraction(result) - exact), Fraction(1))


if __name__ == "__main__":
    unittest.main()
