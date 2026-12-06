"""Unit, contract, and domain numerical tests for lab 'cp2_operatoren'."""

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


def _tent_odd_extension(x: np.ndarray, pos: float, amp: float) -> np.ndarray:
    reflected = x % 2.0
    sign = np.where(reflected <= 1.0, 1.0, -1.0)
    inside = np.where(reflected <= 1.0, reflected, 2.0 - reflected)
    left = inside / pos
    right = (1.0 - inside) / (1.0 - pos)
    return sign * amp * np.maximum(0.0, np.minimum(left, right))


def _dalembert_wave(x: np.ndarray, t: float, pos: float, amp: float, c: float, length: float) -> np.ndarray:
    s_plus = (x + c * t) / length
    s_minus = (x - c * t) / length
    return 0.5 * (_tent_odd_extension(s_plus, pos, amp) + _tent_odd_extension(s_minus, pos, amp))


class LabContractTest(unittest.TestCase):
    def test_model_and_config(self) -> None:
        info = describe_model()
        self.assertEqual(info["lab_id"], "cp2_operatoren")

    def test_sha256_manifest(self) -> None:
        res = verify_sha256_manifest()
        self.assertEqual(res["status"], "ok")
        self.assertGreaterEqual(res["checked"], 1)

    def test_domain_dalembert_symmetry_periodicity_and_cpp_verlet(self) -> None:
        info = describe_model()
        params = info["parameters"]
        tols = info["tolerances"]
        length = float(params["string_length_L"])
        c = float(params["wave_speed_c"])
        n = int(params["string_grid_n"])

        x = np.linspace(0.0, length, n)
        u0 = _dalembert_wave(x, 0.0, 0.29, 0.053, c, length)
        period = 2.0 * length / c
        u_period = _dalembert_wave(x, period, 0.29, 0.053, c, length)
        self.assertLess(float(np.max(np.abs(u_period - u0))), 1.0e-14)

        # Dirichlet boundary conditions and odd mirror symmetry (0.29 vs 0.71)
        u_t5 = _dalembert_wave(x, 5.0, 0.29, 0.053, c, length)
        u_t5_mirror = _dalembert_wave(x, 5.0, 0.71, 0.053, c, length)
        self.assertLess(abs(float(u_t5[0])), 1.0e-15)
        self.assertLess(abs(float(u_t5[-1])), 1.0e-15)
        self.assertLess(float(np.max(np.abs(u_t5 - u_t5_mirror[::-1]))), 1.0e-14)

        # Verify checked-in measurements & C++20 reference
        saite_meta = json.loads(
            (LAB_DIR / "results" / "messung" / "saite_operatoren.json").read_text(encoding="ascii")
        )
        self.assertAlmostEqual(float(saite_meta["gamma_m4_s2"]), float(params["dispersion_gamma"]))
        cpp_res = run_cpp_self_check()
        self.assertEqual(cpp_res["status"], "ok")
        cpp_payload = json.loads(cpp_res["stdout"])
        self.assertLessEqual(float(cpp_payload["linear_residual_max"]), float(tols["cpp_linear_residual_max"]))


if __name__ == "__main__":
    unittest.main()
