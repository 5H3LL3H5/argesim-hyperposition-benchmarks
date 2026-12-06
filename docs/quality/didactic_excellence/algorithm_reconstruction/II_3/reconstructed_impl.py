"""Blind textbook reconstruction for II_3: Graph-colored/banded LU, JFNK, ESDIRK."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Sequence

ESDIRK32_GAMMA = 0.435866521508459
ESDIRK32_C = (0.0, 2.0 * ESDIRK32_GAMMA, 1.0, 1.0)
ESDIRK32_A = (
    (0.0, 0.0, 0.0, 0.0),
    (0.435866521508459, 0.435866521508459, 0.0, 0.0),
    (0.490563388421781, 0.073570090069760, 0.435866521508459, 0.0),
    (0.308809969976747, 1.490563388421781, -1.235239879906987, 0.435866521508459),
)


def distance2_greedy_coloring(
    dim: int,
    sparsity_pattern: Sequence[tuple[int, int]],
) -> list[int]:
    """Curtis-Powell-Reid distance-2 greedy column coloring (alg:II_3_coloring_banded)."""
    row_to_cols: dict[int, list[int]] = {}
    for row, col in sorted(sparsity_pattern):
        row_to_cols.setdefault(row, []).append(col)

    col_to_rows: list[list[int]] = [[] for _ in range(dim)]
    for row, col in sparsity_pattern:
        col_to_rows[col].append(row)

    colors = [0] * dim
    for j in range(dim):
        forbidden: set[int] = set()
        for row in col_to_rows[j]:
            for jp in row_to_cols.get(row, ()):
                if jp < j and colors[jp] > 0:
                    forbidden.add(colors[jp])
        c = 1
        while c in forbidden:
            c += 1
        colors[j] = c
    return colors


def colored_fd_jacobian(
    rhs: Callable[[float, Sequence[float]], Sequence[float]],
    t: float,
    y: Sequence[float],
    sparsity_pattern: Sequence[tuple[int, int]],
    *,
    delta_fd: float = 1e-7,
) -> tuple[list[list[float]], int]:
    """Compute sparse Jacobian via CPR coloring in C_max RHS calls (alg:II_3_coloring_banded)."""
    dim = len(y)
    colors = distance2_greedy_coloring(dim, sparsity_pattern)
    c_max = max(colors, default=0)
    f0 = [float(v) for v in rhs(t, y)]
    jac = [[0.0] * dim for _ in range(dim)]
    nnz_by_col: list[list[int]] = [[] for _ in range(dim)]
    for i, j in sparsity_pattern:
        nnz_by_col[j].append(i)

    evals = 1
    for c in range(1, c_max + 1):
        v = [0.0] * dim
        cols_c = [j for j in range(dim) if colors[j] == c]
        for j in cols_c:
            v[j] = delta_fd * max(1.0, abs(y[j]))
        y_pert = [y[k] + v[k] for k in range(dim)]
        fp = rhs(t, y_pert)
        evals += 1
        for j in cols_c:
            vj = v[j]
            for i in nnz_by_col[j]:
                jac[i][j] = (fp[i] - f0[i]) / vj
    return jac, evals


def banded_lu_factor(
    mat: Sequence[Sequence[float]],
    lower_bw: int,
    upper_bw: int,
) -> tuple[list[list[float]], list[list[float]]]:
    """Banded LU factorization without pivoting inside band (alg:II_3_coloring_banded)."""
    d = len(mat)
    l_mat = [[1.0 if i == j else 0.0 for j in range(d)] for i in range(d)]
    u_mat = [[float(mat[i][j]) for j in range(d)] for i in range(d)]

    for k in range(d - 1):
        piv = u_mat[k][k]
        if abs(piv) <= 1e-14:
            raise ZeroDivisionError(f"Zero pivot at k={k} in banded LU")
        i_end = min(d, k + lower_bw + 1)
        j_end = min(d, k + upper_bw + lower_bw + 1)
        for i in range(k + 1, i_end):
            factor = u_mat[i][k] / piv
            l_mat[i][k] = factor
            u_mat[i][k] = 0.0
            for j in range(k + 1, j_end):
                u_mat[i][j] -= factor * u_mat[k][j]
    return l_mat, u_mat


def banded_lu_solve(
    l_mat: Sequence[Sequence[float]],
    u_mat: Sequence[Sequence[float]],
    rhs: Sequence[float],
    lower_bw: int,
    upper_bw: int,
) -> list[float]:
    """Solve banded LUx = b."""
    d = len(rhs)
    y = [float(v) for v in rhs]
    for i in range(1, d):
        j_start = max(0, i - lower_bw)
        y[i] -= sum(l_mat[i][j] * y[j] for j in range(j_start, i))
    x = [0.0] * d
    for i in range(d - 1, -1, -1):
        j_end = min(d, i + upper_bw + lower_bw + 1)
        s = y[i] - sum(u_mat[i][j] * x[j] for j in range(i + 1, j_end))
        x[i] = s / u_mat[i][i]
    return x


def jfnk_gmres(
    matvec: Callable[[Sequence[float]], Sequence[float]],
    r0: Sequence[float],
    *,
    precond_solve: Callable[[Sequence[float]], Sequence[float]] | None = None,
    eta_k: float = 1e-8,
    restart: int = 30,
) -> tuple[list[float], int]:
    """Right-preconditioned Arnoldi-GMRES for JFNK (alg:II_3_jfnk)."""
    n = len(r0)
    beta = math.sqrt(sum(v * v for v in r0))
    if beta == 0.0:
        return [0.0] * n, 0

    m = min(restart, n)
    v_basis: list[list[float]] = [[v / beta for v in r0]]
    h_mat = [[0.0] * m for _ in range(m + 1)]
    cs = [0.0] * m
    sn = [0.0] * m
    g = [beta] + [0.0] * m
    k_used = 0

    for j in range(m):
        z_j = (
            list(precond_solve(v_basis[j]))
            if precond_solve is not None
            else v_basis[j][:]
        )
        w = [float(val) for val in matvec(z_j)]
        for i in range(j + 1):
            hij = sum(v_basis[i][idx] * w[idx] for idx in range(n))
            h_mat[i][j] = hij
            for idx in range(n):
                w[idx] -= hij * v_basis[i][idx]
        h_next = math.sqrt(sum(val * val for val in w))
        h_mat[j + 1][j] = h_next
        if h_next > 0.0:
            v_basis.append([val / h_next for val in w])
        else:
            v_basis.append([0.0] * n)

        # Apply accumulated Givens rotations
        for i in range(j):
            temp = cs[i] * h_mat[i][j] + sn[i] * h_mat[i + 1][j]
            h_mat[i + 1][j] = -sn[i] * h_mat[i][j] + cs[i] * h_mat[i + 1][j]
            h_mat[i][j] = temp
        denom = math.hypot(h_mat[j][j], h_mat[j + 1][j])
        if denom == 0.0:
            c_j, s_j = 1.0, 0.0
        else:
            c_j, s_j = h_mat[j][j] / denom, h_mat[j + 1][j] / denom
        cs[j], sn[j] = c_j, s_j
        h_mat[j][j] = c_j * h_mat[j][j] + s_j * h_mat[j + 1][j]
        h_mat[j + 1][j] = 0.0

        g_j = g[j]
        g[j] = c_j * g_j
        g[j + 1] = -s_j * g_j
        k_used = j + 1
        if abs(g[j + 1]) <= eta_k * beta:
            break

    # Upper triangular back-substitution R_k y_k = g[:k]
    y_sol = [0.0] * k_used
    for i in range(k_used - 1, -1, -1):
        s_val = g[i] - sum(h_mat[i][j] * y_sol[j] for j in range(i + 1, k_used))
        y_sol[i] = s_val / h_mat[i][i]

    lin_comb = [
        sum(v_basis[j][idx] * y_sol[j] for j in range(k_used)) for idx in range(n)
    ]
    dx = (
        list(precond_solve(lin_comb))
        if precond_solve is not None
        else lin_comb
    )
    return dx, k_used


@dataclass(frozen=True)
class ESDIRKStageOutcome:
    """Result of alg:II_3_esdirk."""

    status: str  # "ok" or "RetryStep"
    y_hi: list[float] | None
    y_lo: list[float] | None
    k_s: list[float] | None
    lu_solves: int


def _dense_lu_factor(mat: list[list[float]]) -> tuple[list[list[float]], list[int]]:
    n = len(mat)
    lu = [row[:] for row in mat]
    piv = list(range(n))
    for k in range(n):
        p = max(range(k, n), key=lambda r: abs(lu[r][k]))
        if abs(lu[p][k]) <= 1e-14:
            raise ZeroDivisionError("Singular matrix")
        if p != k:
            lu[k], lu[p] = lu[p], lu[k]
            piv[k], piv[p] = piv[p], piv[k]
        for i in range(k + 1, n):
            lu[i][k] /= lu[k][k]
            f = lu[i][k]
            for j in range(k + 1, n):
                lu[i][j] -= f * lu[k][j]
    return lu, piv


def _dense_lu_solve(lu: list[list[float]], piv: list[int], rhs: Sequence[float]) -> list[float]:
    n = len(rhs)
    x = [float(rhs[piv[i]]) for i in range(n)]
    for i in range(n):
        for j in range(i):
            x[i] -= lu[i][j] * x[j]
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n):
            x[i] -= lu[i][j] * x[j]
        x[i] /= lu[i][i]
    return x


def _rms_scaled(
    delta: Sequence[float],
    ya: Sequence[float],
    yb: Sequence[float],
    atol: float,
    rtol: float,
) -> float:
    d = len(delta)
    acc = 0.0
    for i in range(d):
        s = atol + rtol * max(abs(ya[i]), abs(yb[i]))
        r = delta[i] / s
        acc += r * r
    return math.sqrt(acc / d)


def esdirk_stage_step(
    rhs: Callable[[float, Sequence[float]], Sequence[float]],
    t_n: float,
    y_n: Sequence[float],
    h: float,
    *,
    jac_fn: Callable[[float, Sequence[float]], Sequence[Sequence[float]]] | None = None,
    delta_fd: float = 1.5e-8,
    atol: float = 1e-8,
    rtol: float = 1e-6,
    k_max: int = 12,
    k1_fsal: Sequence[float] | None = None,
) -> ESDIRKStageOutcome:
    """Execute one ESDIRK32 step with simplified Newton (alg:II_3_esdirk)."""
    dim = len(y_n)
    k1 = list(k1_fsal) if k1_fsal is not None else [float(v) for v in rhs(t_n, y_n)]

    if jac_fn is not None:
        jac = [[float(v) for v in row] for row in jac_fn(t_n, y_n)]
    else:
        jac = [[0.0] * dim for _ in range(dim)]
        for j in range(dim):
            eps = delta_fd * max(1.0, abs(y_n[j]))
            yp, ym = list(y_n), list(y_n)
            yp[j] += eps
            ym[j] -= eps
            fp, fm = rhs(t_n, yp), rhs(t_n, ym)
            for i in range(dim):
                jac[i][j] = (fp[i] - fm[i]) / (2.0 * eps)

    m_mat = [
        [(1.0 if i == j else 0.0) - h * ESDIRK32_GAMMA * jac[i][j] for j in range(dim)]
        for i in range(dim)
    ]
    try:
        lu, piv = _dense_lu_factor(m_mat)
    except ZeroDivisionError:
        return ESDIRKStageOutcome("RetryStep", None, None, None, 0)

    stage_ks = [k1]
    stage_ys = [list(y_n)]
    y_guess = list(y_n)
    lu_solves = 0

    for i in range(1, 4):
        b_basis = [
            y_n[m] + h * sum(ESDIRK32_A[i][j] * stage_ks[j][m] for j in range(i))
            for m in range(dim)
        ]
        ti = t_n + ESDIRK32_C[i] * h
        r_vec = [float(v) for v in rhs(ti, y_guess)]
        converged = False
        for _ in range(k_max):
            d_vec = [
                b_basis[m] - y_guess[m] + h * ESDIRK32_GAMMA * r_vec[m]
                for m in range(dim)
            ]
            if not any(d_vec):
                converged = True
                break
            dy = _dense_lu_solve(lu, piv, d_vec)
            lu_solves += 1
            y_new = [y_guess[m] + dy[m] for m in range(dim)]
            if not all(math.isfinite(v) for v in y_new):
                return ESDIRKStageOutcome("RetryStep", None, None, None, lu_solves)
            r_new = [float(v) for v in rhs(ti, y_new)]
            if _rms_scaled(dy, y_guess, y_new, atol, rtol) <= 0.01:
                d_new = [
                    b_basis[m] - y_new[m] + h * ESDIRK32_GAMMA * r_new[m]
                    for m in range(dim)
                ]
                corr = _dense_lu_solve(lu, piv, d_new)
                lu_solves += 1
                if _rms_scaled(corr, y_guess, y_new, atol, rtol) <= 0.01:
                    y_guess = y_new
                    r_vec = r_new
                    converged = True
                    break
            y_guess = y_new
            r_vec = r_new
        if not converged:
            return ESDIRKStageOutcome("RetryStep", None, None, None, lu_solves)
        stage_ys.append(y_guess[:])
        stage_ks.append(r_vec[:])

    return ESDIRKStageOutcome("ok", stage_ys[3], stage_ys[2], stage_ks[3], lu_solves)
