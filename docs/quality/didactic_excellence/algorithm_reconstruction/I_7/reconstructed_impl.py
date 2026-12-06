"""Blind textbook reconstruction for I_7: Adaptive ESDIRK32 with simplified Newton."""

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


@dataclass(frozen=True)
class ESDIRKResult:
    """Output of alg:I_7_esdirk."""

    t: list[float]
    y: list[list[float]]
    accepted_steps: int
    rejected_steps: int
    rhs_evals: int
    lu_factorizations: int


def _central_fd_jacobian(
    rhs: Callable[[float, Sequence[float]], Sequence[float]],
    t: float,
    y: Sequence[float],
    delta_fd: float = 1.5e-8,
) -> list[list[float]]:
    d = len(y)
    jac = [[0.0] * d for _ in range(d)]
    for j in range(d):
        eps = delta_fd * max(1.0, abs(y[j]))
        yp = list(y)
        ym = list(y)
        yp[j] += eps
        ym[j] -= eps
        fp = rhs(t, yp)
        fm = rhs(t, ym)
        inv = 0.5 / eps
        for i in range(d):
            jac[i][j] = (fp[i] - fm[i]) * inv
    return jac


def _lu_factor(mat: list[list[float]]) -> tuple[list[list[float]], list[int]]:
    n = len(mat)
    lu = [row[:] for row in mat]
    piv = list(range(n))
    for k in range(n):
        p_idx = max(range(k, n), key=lambda r: abs(lu[r][k]))
        if abs(lu[p_idx][k]) <= 1e-14 or not math.isfinite(lu[p_idx][k]):
            raise ZeroDivisionError("Singular iteration matrix M = I - h*gamma*J")
        if p_idx != k:
            lu[k], lu[p_idx] = lu[p_idx], lu[k]
            piv[k], piv[p_idx] = piv[p_idx], piv[k]
        inv_diag = 1.0 / lu[k][k]
        for i in range(k + 1, n):
            lu[i][k] *= inv_diag
            factor = lu[i][k]
            for j in range(k + 1, n):
                lu[i][j] -= factor * lu[k][j]
    return lu, piv


def _lu_solve(lu: list[list[float]], piv: list[int], rhs: Sequence[float]) -> list[float]:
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


def _rms_norm(
    vec: Sequence[float],
    y_ref_a: Sequence[float],
    y_ref_b: Sequence[float],
    atol: float,
    rtol: float,
) -> float:
    d = len(vec)
    acc = 0.0
    for i in range(d):
        sc = atol + rtol * max(abs(y_ref_a[i]), abs(y_ref_b[i]))
        r = vec[i] / sc
        acc += r * r
    return math.sqrt(acc / d)


def esdirk32_stability_function(z: complex) -> complex:
    """Evaluate stability function R(z) of ESDIRK32 on y' = lambda*y."""
    g = ESDIRK32_GAMMA
    k1 = z
    denom = 1.0 - z * g
    y2 = (1.0 + ESDIRK32_A[1][0] * k1) / denom
    k2 = z * y2
    y3 = (1.0 + ESDIRK32_A[2][0] * k1 + ESDIRK32_A[2][1] * k2) / denom
    k3 = z * y3
    y4 = (
        1.0
        + ESDIRK32_A[3][0] * k1
        + ESDIRK32_A[3][1] * k2
        + ESDIRK32_A[3][2] * k3
    ) / denom
    return y4


def variable_bdf2_weights(h_prev: float, h_curr: float) -> tuple[float, float, float]:
    """Variable-step BDF2 weights (alpha_0, alpha_1, alpha_2) from eq:I_7_var_bdf2."""
    if h_prev <= 0.0 or h_curr <= 0.0:
        raise ValueError("Step sizes must be positive")
    r = h_curr / h_prev
    return ((1.0 + 2.0 * r) / (1.0 + r), -(1.0 + r), (r * r) / (1.0 + r))


def integrate_esdirk32(
    rhs: Callable[[float, Sequence[float]], Sequence[float]],
    t_span: tuple[float, float],
    y0: Sequence[float],
    *,
    jac_fn: Callable[[float, Sequence[float]], Sequence[Sequence[float]]] | None = None,
    h0: float | None = None,
    atol: float = 1e-8,
    rtol: float = 1e-6,
    h_min: float = 1e-14,
    h_max: float | None = None,
    k_max: int = 12,
    max_steps: int = 100_000,
) -> ESDIRKResult:
    """Adaptive L-stable ESDIRK32 integrator with simplified Newton (alg:I_7_esdirk)."""
    t0, t_end = float(t_span[0]), float(t_span[1])
    if t_end <= t0:
        raise ValueError("Require t_end > t0")
    h_cap = (t_end - t0) if h_max is None else float(h_max)
    h = min(h_cap, max(h_min, (t_end - t0) / 100.0 if h0 is None else float(h0)))

    t = t0
    y = [float(v) for v in y0]
    dim = len(y)
    k1 = [float(v) for v in rhs(t, y)]
    evals = 1
    lu_count = 0
    n_acc = 0
    n_rej = 0
    ts = [t]
    ys = [y[:]]

    while t < t_end:
        if n_acc + n_rej >= max_steps:
            raise RuntimeError("max_steps exceeded in integrate_esdirk32")
        h = min(h, h_cap, t_end - t)
        if t + h == t or (h < h_min and h < t_end - t):
            raise FloatingPointError("Step size underflow in ESDIRK32")

        jac = (
            [[float(v) for v in row] for row in jac_fn(t, y)]
            if jac_fn is not None
            else _central_fd_jacobian(rhs, t, y)
        )
        m_mat = [
            [(1.0 if i == j else 0.0) - h * ESDIRK32_GAMMA * jac[i][j] for j in range(dim)]
            for i in range(dim)
        ]
        try:
            lu, piv = _lu_factor(m_mat)
            lu_count += 1
        except ZeroDivisionError:
            n_rej += 1
            h *= 0.5
            continue

        stage_ks = [k1]
        stage_ys = [y[:]]
        newton_failed = False

        for i in range(1, 4):
            b_expl = y[:]
            for j in range(i):
                a_ij = ESDIRK32_A[i][j]
                if a_ij != 0.0:
                    kj = stage_ks[j]
                    for m in range(dim):
                        b_expl[m] += h * a_ij * kj[m]
            yi = stage_ys[i - 1][:]
            ti = t + ESDIRK32_C[i] * h
            fi = [float(v) for v in rhs(ti, yi)]
            evals += 1
            converged = False
            for _ in range(k_max):
                defect = [b_expl[m] - yi[m] + h * ESDIRK32_GAMMA * fi[m] for m in range(dim)]
                if not any(d != 0.0 for d in defect):
                    converged = True
                    break
                dy = _lu_solve(lu, piv, defect)
                yi_new = [yi[m] + dy[m] for m in range(dim)]
                if not all(math.isfinite(v) for v in yi_new):
                    break
                fi_new = [float(v) for v in rhs(ti, yi_new)]
                evals += 1
                if _rms_norm(dy, yi, yi_new, atol, rtol) <= 0.01:
                    d_new = [
                        b_expl[m] - yi_new[m] + h * ESDIRK32_GAMMA * fi_new[m]
                        for m in range(dim)
                    ]
                    corr_new = _lu_solve(lu, piv, d_new)
                    if _rms_norm(corr_new, yi, yi_new, atol, rtol) <= 0.01:
                        yi = yi_new
                        fi = fi_new
                        converged = True
                        break
                yi = yi_new
                fi = fi_new

            if not converged:
                newton_failed = True
                break
            stage_ys.append(yi)
            stage_ks.append(fi)

        if newton_failed:
            n_rej += 1
            h *= 0.5
            continue

        y_hi = stage_ys[3]
        y_lo = stage_ys[2]
        delta = [y_hi[m] - y_lo[m] for m in range(dim)]
        err = _rms_norm(delta, y, y_hi, atol, rtol)
        if err <= 1.0:
            t = min(t_end, t + h)
            y = y_hi
            k1 = stage_ks[3]
            n_acc += 1
            ts.append(t)
            ys.append(y[:])
            factor = 5.0 if err == 0.0 else max(0.2, min(5.0, 0.9 * (err ** (-1.0 / 3.0))))
            h = min(h_cap, h * factor)
        else:
            n_rej += 1
            factor = max(0.2, min(0.9, 0.9 * (err ** (-1.0 / 3.0))))
            h *= factor

    return ESDIRKResult(
        t=ts,
        y=ys,
        accepted_steps=n_acc,
        rejected_steps=n_rej,
        rhs_evals=evals,
        lu_factorizations=lu_count,
    )
