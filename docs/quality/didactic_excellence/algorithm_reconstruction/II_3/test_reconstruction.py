"""Standalone unit tests for II_3 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII3ImplicitJacobiansLinear(unittest.TestCase):
    """Verify CPR coloring, banded LU, JFNK GMRES, and ESDIRK stage solver."""

    def test_tridiagonal_coloring_and_banded_lu(self) -> None:
        n = 12
        pattern = []
        for i in range(n):
            pattern.append((i, i))
            if i > 0:
                pattern.append((i, i - 1))
            if i + 1 < n:
                pattern.append((i, i + 1))

        colors = impl.distance2_greedy_coloring(n, pattern)
        # Distance-2 coloring of a tridiagonal Jacobian requires exactly 3 colors
        self.assertEqual(max(colors), 3)

        def rhs(_t: float, y: list[float]) -> list[float]:
            out = []
            for i in range(n):
                left = y[i - 1] if i > 0 else 0.0
                right = y[i + 1] if i + 1 < n else 0.0
                out.append(left - 2.0 * y[i] + right)
            return out

        jac, evals = impl.colored_fd_jacobian(rhs, 0.0, [0.5] * n, pattern)
        self.assertEqual(evals, 4)  # 1 baseline + 3 colors
        m_mat = [
            [(1.0 if i == j else 0.0) - 0.1 * jac[i][j] for j in range(n)]
            for i in range(n)
        ]
        l_mat, u_mat = impl.banded_lu_factor(m_mat, 1, 1)
        b_vec = [float(i + 1) for i in range(n)]
        x_sol = impl.banded_lu_solve(l_mat, u_mat, b_vec, 1, 1)
        for i in range(n):
            res = sum(m_mat[i][j] * x_sol[j] for j in range(n)) - b_vec[i]
            self.assertLess(abs(res), 1e-11)

    def test_jfnk_gmres_and_esdirk_zero_defect_fast_path(self) -> None:
        # Solve M x = b with matrix-free product
        mat = [[4.0, 1.0, 0.0], [1.0, 3.0, 1.0], [0.0, 1.0, 2.0]]
        b = [1.0, 2.0, 3.0]
        dx, iters = impl.jfnk_gmres(
            lambda v: [sum(mat[i][j] * v[j] for j in range(3)) for i in range(3)],
            b,
            eta_k=1e-12,
        )
        self.assertLessEqual(iters, 3)
        for i in range(3):
            res = sum(mat[i][j] * dx[j] for j in range(3)) - b[i]
            self.assertLess(abs(res), 1e-11)

        # Constant zero RHS triggers zero-defect fast path (0 LU solves)
        out_zero = impl.esdirk_stage_step(lambda _t, _y: [0.0, 0.0], 0.0, [1.0, -2.0], 0.5)
        self.assertEqual(out_zero.status, "ok")
        self.assertEqual(out_zero.lu_solves, 0)
        self.assertEqual(out_zero.y_hi, [1.0, -2.0])

        # Non-trivial stiff decay check
        out_stiff = impl.esdirk_stage_step(lambda _t, y: [-10.0 * y[0]], 0.0, [1.0], 0.05)
        self.assertEqual(out_stiff.status, "ok")
        assert out_stiff.y_hi is not None
        self.assertLess(abs(out_stiff.y_hi[0] - math.exp(-0.5)), 1e-3)


if __name__ == "__main__":
    unittest.main()
