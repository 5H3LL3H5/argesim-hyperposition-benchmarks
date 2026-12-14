"""Unit, contract, and domain numerical tests for lab 'fno_benchmarks'."""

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
        self.assertEqual(info["lab_id"], "fno_benchmarks")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_c18_arx_validation_and_c19r_budgets(self) -> None:
        exp_dir = str(LAB_DIR / "experiments")
        if exp_dir not in sys.path:
            sys.path.insert(0, exp_dir)
        import c18

        info = describe_model()
        tols = info["tolerances"]
        train, test, meta = c18.load_sequences(None, None)
        self.assertEqual(meta["csv_sha256"], c18.CURVES_SHA)
        time_s, u_val, y_val = test
        self.assertEqual(len(time_s), 2000)

        self.assertEqual(meta["kind"], "synthetic")
        self.assertEqual(meta["generator"], "C18-SYNTHETIC-v1")
        self.assertEqual(len(train[0]), 2000)
        expected = (0.6*y_val[1:-1] - 0.15*y_val[:-2] + 0.2*u_val[2:]
                    + 0.1*u_val[1:-1] + 0.25*u_val[2:]**2)
        self.assertLessEqual(float(np.max(np.abs(expected - y_val[2:]))), 1.02e-6)
        # Retain empirical tolerances, now applied only to a refit on synthetic data.
        a1, a2, b0, b1 = c18.fit_arx(train[1], train[2])
        y_hat = a1*y_val[1:-1] + a2*y_val[:-2] + b0*u_val[2:] + b1*u_val[1:-1]
        rmse = float(np.sqrt(np.mean((y_hat - y_val[2:])**2)))
        corr = float(np.corrcoef(y_hat, y_val[2:])[0, 1])
        self.assertLess(rmse, float(tols["c18_val_rmse_max"]))
        self.assertGreater(corr, float(tols["c18_corr_min"]))

        # Isolate both input lags independently of the fitted coefficients.
        for b0, b1, target in ((1.0, 0.0, u_val[2:]), (0.0, 1.0, u_val[1:-1])):
            rollout = c18.rollout_arx(u_val, y_val[:2], (0.0, 0.0, b0, b1))
            np.testing.assert_array_equal(rollout[2:], target)
        c18.check_layer()
        changed = u_val.copy()
        changed[100:] += 1.0
        np.testing.assert_array_equal(c18.history_features(u_val)[:100],
                                      c18.history_features(changed)[:100])

        # Only the C19R part of this archived report supplies control values.
        vergleich = json.loads(
            (LAB_DIR / "results" / "messung" / "vergleich.json").read_text(encoding="ascii")
        )
        c19r_methods = vergleich["c19r"]["methods"]
        self.assertIn("green", c19r_methods)
        self.assertIn("fno_full", c19r_methods)
        for mname in ("green", "fno_full"):
            m = c19r_methods[mname]
            self.assertEqual(sum(m["pass"]), 8)
            self.assertLessEqual(max(m["score"]), float(tols["c19r_score_budget_max"]))
        self.assertEqual(sum(c19r_methods["fno_limited"]["pass"]), 0)


if __name__ == "__main__":
    unittest.main()
