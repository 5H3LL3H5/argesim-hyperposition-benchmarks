"""Standalone unit tests for III_9 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestIII9HybridOODUQ(unittest.TestCase):
    """Verify OOD fallback, NaN guard, Lagrange projection, and conformal quantile."""

    def test_ood_blending_nan_fallback_and_budget_rejection(self) -> None:
        n = 16
        grid = [2.0 * math.pi * j / n for j in range(n)]
        x_in = [math.sin(xg) for xg in grid]
        x_ood = [math.sin(6.0 * xg) for xg in grid]  # high-frequency shift

        e_tr, hf_tr = impl.compute_rms_and_hf(x_in, k_cut=2)
        g_phys = lambda v: [0.5 * z for z in v]  # noqa: E731
        r_ok = lambda v: [0.1 * z for z in v]  # noqa: E731
        g_fb = lambda v: [0.6 * z for z in v]  # noqa: E731

        res_in = impl.hybrid_guarded_solve(
            x_in,
            g_phys=g_phys,
            r_theta=r_ok,
            g_fb=g_fb,
            e_train_mean=e_tr,
            hf_train_mean=hf_tr,
            tau1=0.2,
            tau2=1.0,
        )
        self.assertEqual(res_in.alpha_blend, 1.0)
        self.assertFalse(res_in.used_hard_fallback)

        res_ood = impl.hybrid_guarded_solve(
            x_ood,
            g_phys=g_phys,
            r_theta=r_ok,
            g_fb=g_fb,
            e_train_mean=e_tr,
            hf_train_mean=hf_tr,
            tau1=0.2,
            tau2=1.0,
        )
        self.assertEqual(res_ood.alpha_blend, 0.0)
        self.assertTrue(res_ood.used_hard_fallback)

        # NaN output from surrogate must trigger hard fallback even when alpha == 1
        res_nan = impl.hybrid_guarded_solve(
            x_in,
            g_phys=g_phys,
            r_theta=lambda v: [math.nan] * len(v),
            g_fb=g_fb,
            e_train_mean=e_tr,
            hf_train_mean=hf_tr,
            tau1=0.2,
            tau2=1.0,
        )
        self.assertTrue(res_nan.used_hard_fallback)
        self.assertTrue(all(math.isfinite(z) for z in res_nan.u_final))

    def test_lagrange_projection_and_conformal_quantile(self) -> None:
        # Enforce sum(u) = 1.0 on [0.4, 0.4, 0.4] -> [1/3, 1/3, 1/3]
        u_proj = impl.weighted_affine_projection([0.4, 0.4, 0.4], [[1.0, 1.0, 1.0]], [1.0])
        self.assertAlmostEqual(sum(u_proj), 1.0, places=14)
        for val in u_proj:
            self.assertAlmostEqual(val, 1.0 / 3.0, places=14)

        q_val = impl.conformal_quantile([0.1 * k for k in range(1, 20)], [1.0] * 19, alpha=0.1)
        # ceil((19+1)*0.9) = 18th element -> 1.8
        self.assertAlmostEqual(q_val, 1.8, places=12)


if __name__ == "__main__":
    unittest.main()
