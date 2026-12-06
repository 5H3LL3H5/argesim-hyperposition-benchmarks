"""Blind textbook reconstruction for II_4: DAE consistent init & BDF-k step."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

# BDF1..BDF5 coefficients (alpha_0, alpha_1, ..., alpha_k) from tab:I_7_bdf
BDF_COEFFS: dict[int, tuple[float, ...]] = {
    1: (1.0, -1.0),
    2: (1.5, -2.0, 0.5),
    3: (11.0 / 6.0, -3.0, 1.5, -1.0 / 3.0),
    4: (25.0 / 12.0, -4.0, 3.0, -4.0 / 3.0, 0.25),
    5: (137.0 / 60.0, -5.0, 5.0, -10.0 / 3.0, 1.25, -0.2),
}


def _solve_dense(mat: list[list[float]], rhs: list[float]) -> list[float]:
    n = len(rhs)
    a = [row[:] for row in mat]
    b = rhs[:]
    for k in range(n):
        piv = max(range(k, n), key=lambda r: abs(a[r][k]))
        if abs(a[piv][k]) <= 1e-13:
            raise ZeroDivisionError("Singular Jacobian in DAE solver")
        if piv != k:
            a[k], a[piv] = a[piv], a[k]
            b[k], b[piv] = b[piv], b[k]
        inv_p = 1.0 / a[k][k]
        for i in range(k + 1, n):
            f = a[i][k] * inv_p
            for j in range(k, n):
                a[i][j] -= f * a[k][j]
            b[i] -= f * b[k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (b[i] - sum(a[i][j] * x[j] for j in range(i + 1, n))) / a[i][i]
    return x


def _fd_jac_vec(
    fn: Callable[[Sequence[float]], Sequence[float]],
    w: Sequence[float],
    delta_fd: float = 1.5e-8,
) -> list[list[float]]:
    n = len(w)
    m = len(fn(w))
    jac = [[0.0] * n for _ in range(m)]
    for j in range(n):
        eps = delta_fd * max(1.0, abs(w[j]))
        wp, wm = list(w), list(w)
        wp[j] += eps
        wm[j] -= eps
        fp, fm = fn(wp), fn(wm)
        inv = 0.5 / eps
        for i in range(m):
            jac[i][j] = (fp[i] - fm[i]) * inv
    return jac


def consistent_dae_initialization(
    residual: Callable[
        [float, Sequence[float], Sequence[float], Sequence[float]], Sequence[float]
    ],
    t0: float,
    x0: Sequence[float],
    z_guess: Sequence[float],
    xdot_guess: Sequence[float],
    *,
    eps_ic: float = 1e-11,
    k_max: int = 30,
    l_max: int = 12,
) -> tuple[list[float], list[float]]:
    """Damped Newton consistent DAE initialization for w = (z, x_dot) (alg:II_4_dae_init)."""
    nx = len(x0)
    nz = len(z_guess)
    if len(xdot_guess) != nx:
        raise ValueError("xdot_guess dimension must match x0")
    w = list(float(v) for v in z_guess) + list(float(v) for v in xdot_guess)

    def eval_w(w_vec: Sequence[float]) -> list[float]:
        z_v = w_vec[:nz]
        xd_v = w_vec[nz:]
        return [float(v) for v in residual(t0, x0, xd_v, z_v)]

    for _ in range(k_max):
        res = eval_w(w)
        norm_r = max((abs(v) for v in res), default=0.0)
        j_aux = _fd_jac_vec(eval_w, w)
        if norm_r <= eps_ic:
            # Verify non-singularity (index <= 1 check)
            _solve_dense(j_aux, [0.0] * len(res))
            return w[:nz], w[nz:]

        delta_w = _solve_dense(j_aux, [-v for v in res])
        sigma = 1.0
        accepted = False
        for _ in range(l_max + 1):
            w_cand = [w[i] + sigma * delta_w[i] for i in range(len(w))]
            res_cand = eval_w(w_cand)
            norm_cand = max((abs(v) for v in res_cand), default=0.0)
            if norm_cand < (1.0 - 1e-4 * sigma) * norm_r:
                w = w_cand
                accepted = True
                break
            sigma *= 0.5
        if not accepted:
            raise RuntimeError("Consistent initialization failed: inconsistent x0 or fold")

    raise RuntimeError("Consistent initialization exceeded k_max iterations")


@dataclass(frozen=True)
class DAESolution:
    """Trajectory returned by BDF-k DAE solver."""

    t: list[float]
    x: list[list[float]]
    z: list[list[float]]
    xdot: list[list[float]]


def integrate_index1_dae_bdf(
    residual: Callable[
        [float, Sequence[float], Sequence[float], Sequence[float]], Sequence[float]
    ],
    t_span: tuple[float, float],
    x0: Sequence[float],
    z_guess: Sequence[float],
    xdot_guess: Sequence[float],
    *,
    h: float = 0.01,
    order: int = 2,
    tol: float = 1e-10,
) -> DAESolution:
    """Integrate index-1 semi-explicit DAE F(t, x, x_dot, z) = 0 with BDF-k (alg:II_4_dae_init)."""
    if order not in BDF_COEFFS:
        raise ValueError("order must be in 1..5")
    t0, t_end = float(t_span[0]), float(t_span[1])
    nx = len(x0)
    nz = len(z_guess)
    z0, xd0 = consistent_dae_initialization(residual, t0, x0, z_guess, xdot_guess)

    ts = [t0]
    xs = [[float(v) for v in x0]]
    zs = [z0]
    xds = [xd0]

    t = t0
    while t < t_end - 1e-14:
        h_curr = min(h, t_end - t)
        t_next = min(t_end, t + h_curr)
        k_eff = min(order, len(xs))
        coeffs = BDF_COEFFS[k_eff]
        alpha = coeffs[0] / h_curr
        beta = [
            sum((coeffs[j] / h_curr) * xs[-j][m] for j in range(1, k_eff + 1))
            for m in range(nx)
        ]

        # Extrapolation predictor
        if len(xs) >= 2:
            xz = [2.0 * xs[-1][m] - xs[-2][m] for m in range(nx)] + [
                2.0 * zs[-1][m] - zs[-2][m] for m in range(nz)
            ]
        else:
            xz = [xs[-1][m] + h_curr * xds[-1][m] for m in range(nx)] + zs[-1][:]

        def g_step(vec: Sequence[float]) -> list[float]:
            xv = vec[:nx]
            zv = vec[nx:]
            xdv = [alpha * xv[m] + beta[m] for m in range(nx)]
            return [float(v) for v in residual(t_next, xv, xdv, zv)]

        # Simplified Newton using G_y = F_y + alpha * F_ydot at predictor
        jac = _fd_jac_vec(g_step, xz)
        for _ in range(25):
            r_val = g_step(xz)
            if max((abs(v) for v in r_val), default=0.0) <= tol:
                break
            dxz = _solve_dense(jac, [-v for v in r_val])
            xz = [xz[i] + dxz[i] for i in range(nx + nz)]
            if max(abs(v) for v in dxz) <= tol:
                break

        x_new = xz[:nx]
        z_new = xz[nx:]
        xd_new = [alpha * x_new[m] + beta[m] for m in range(nx)]
        ts.append(t_next)
        xs.append(x_new)
        zs.append(z_new)
        xds.append(xd_new)
        t = t_next

    return DAESolution(t=ts, x=xs, z=zs, xdot=xds)
