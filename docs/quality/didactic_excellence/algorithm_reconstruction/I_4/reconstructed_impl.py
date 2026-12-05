"""Blind textbook reconstruction for I_4: Order reduction & equilibrium analysis."""

from __future__ import annotations

import math
from typing import Callable


def reduce_higher_order_ode(
    g_highest: Callable[[float, tuple[float, ...]], float],
) -> Callable[[float, tuple[float, ...]], tuple[float, ...]]:
    """Transform q^(r) = G(t, q, ..., q^(r-1)) into 1st-order system (eq:I_4_system_1_ord)."""

    def rhs(t: float, y: tuple[float, ...]) -> tuple[float, ...]:
        if not y:
            raise ValueError("State vector must be non-empty")
        return tuple(list(y[1:]) + [float(g_highest(t, y))])

    return rhs


def central_fd_jacobian(
    f_auto: Callable[[tuple[float, ...]], tuple[float, ...]],
    y: tuple[float, ...],
    h_fd: float = 1.5e-8,
) -> list[list[float]]:
    """Approximate Jacobian using central differences (alg:I_4_zustandsraum step 3)."""
    d = len(y)
    jac = [[0.0] * d for _ in range(d)]
    for j in range(d):
        step = h_fd * max(1.0, abs(y[j]))
        y_plus = list(y)
        y_minus = list(y)
        y_plus[j] += step
        y_minus[j] -= step
        fp = f_auto(tuple(y_plus))
        fm = f_auto(tuple(y_minus))
        inv = 0.5 / step
        for i in range(d):
            jac[i][j] = (fp[i] - fm[i]) * inv
    return jac


def _solve_linear(mat: list[list[float]], rhs: list[float]) -> list[float]:
    n = len(rhs)
    a = [row[:] for row in mat]
    b = rhs[:]
    for k in range(n):
        piv = max(range(k, n), key=lambda r: abs(a[r][k]))
        if abs(a[piv][k]) <= 1e-14:
            raise ZeroDivisionError("Singular Jacobian in Newton equilibrium solver")
        if piv != k:
            a[k], a[piv] = a[piv], a[k]
            b[k], b[piv] = b[piv], b[k]
        inv_piv = 1.0 / a[k][k]
        for i in range(k + 1, n):
            factor = a[i][k] * inv_piv
            for j in range(k, n):
                a[i][j] -= factor * a[k][j]
            b[i] -= factor * b[k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = b[i] - sum(a[i][j] * x[j] for j in range(i + 1, n))
        x[i] = s / a[i][i]
    return x


def find_equilibrium_damped_newton(
    f_auto: Callable[[tuple[float, ...]], tuple[float, ...]],
    y_guess: tuple[float, ...],
    *,
    tol: float = 1e-11,
    h_fd: float = 1.5e-8,
    maxiter: int = 50,
) -> tuple[float, ...]:
    """Find f(y*) = 0 via damped Newton method (alg:I_4_zustandsraum step 2)."""
    y = list(float(v) for v in y_guess)
    for _ in range(maxiter):
        fy = list(f_auto(tuple(y)))
        norm_f = max((abs(v) for v in fy), default=0.0)
        if norm_f <= tol:
            return tuple(y)
        jac = central_fd_jacobian(f_auto, tuple(y), h_fd=h_fd)
        delta = _solve_linear(jac, [-v for v in fy])
        alpha = 1.0
        accepted = False
        for _ in range(25):
            cand = [y[i] + alpha * delta[i] for i in range(len(y))]
            fc = f_auto(tuple(cand))
            if max(abs(v) for v in fc) < norm_f:
                y = cand
                accepted = True
                break
            alpha *= 0.5
        if not accepted:
            y = [y[i] + alpha * delta[i] for i in range(len(y))]
    fy = f_auto(tuple(y))
    if max((abs(v) for v in fy), default=0.0) <= tol:
        return tuple(y)
    raise RuntimeError("Damped Newton did not converge to equilibrium")


def eigenvalues_2x2(jac: list[list[float]]) -> tuple[complex, complex]:
    """Compute eigenvalues of 2x2 matrix via trace and determinant (eq:I_4_spur_det)."""
    tr = jac[0][0] + jac[1][1]
    det = jac[0][0] * jac[1][1] - jac[0][1] * jac[1][0]
    disc = tr * tr - 4.0 * det
    if disc >= 0.0:
        s = math.sqrt(disc)
        return (complex(0.5 * (tr + s), 0.0), complex(0.5 * (tr - s), 0.0))
    s = math.sqrt(-disc)
    return (complex(0.5 * tr, 0.5 * s), complex(0.5 * tr, -0.5 * s))


def _qr_eigenvalues_real_matrix(mat: list[list[float]], maxiter: int = 400) -> list[complex]:
    """Pure-stdlib shifted QR iteration for general square real matrices."""
    n = len(mat)
    if n == 1:
        return [complex(mat[0][0], 0.0)]
    if n == 2:
        l1, l2 = eigenvalues_2x2(mat)
        return [l1, l2]

    # Reduce to upper Hessenberg via Householder reflections
    a = [row[:] for row in mat]
    for k in range(n - 2):
        x = [a[i][k] for i in range(k + 1, n)]
        norm_x = math.sqrt(sum(v * v for v in x))
        if norm_x == 0.0:
            continue
        sign = 1.0 if x[0] >= 0.0 else -1.0
        x[0] += sign * norm_x
        v_norm2 = sum(val * val for val in x)
        if v_norm2 == 0.0:
            continue
        for j in range(k, n):
            dot = sum(x[i - k - 1] * a[i][j] for i in range(k + 1, n))
            scale = 2.0 * dot / v_norm2
            for i in range(k + 1, n):
                a[i][j] -= scale * x[i - k - 1]
        for i in range(n):
            dot = sum(a[i][j] * x[j - k - 1] for j in range(k + 1, n))
            scale = 2.0 * dot / v_norm2
            for j in range(k + 1, n):
                a[i][j] -= scale * x[j - k - 1]

    eigs: list[complex] = []
    m = n
    it = 0
    while m > 0 and it < maxiter:
        if m == 1:
            eigs.append(complex(a[0][0], 0.0))
            break
        if m == 2:
            l1, l2 = eigenvalues_2x2([[a[0][0], a[0][1]], [a[1][0], a[1][1]]])
            eigs.extend([l1, l2])
            break
        if abs(a[m - 1][m - 2]) <= 1e-12 * (abs(a[m - 2][m - 2]) + abs(a[m - 1][m - 1]) + 1.0):
            eigs.append(complex(a[m - 1][m - 1], 0.0))
            m -= 1
            continue
        shift = a[m - 1][m - 1]
        for i in range(m):
            a[i][i] -= shift
        # Givens QR factorization of upper Hessenberg a[:m, :m]
        cs: list[float] = []
        sn: list[float] = []
        for i in range(m - 1):
            x_val = a[i][i]
            y_val = a[i + 1][i]
            r = math.hypot(x_val, y_val)
            if r == 0.0:
                c_g, s_g = 1.0, 0.0
            else:
                c_g, s_g = x_val / r, y_val / r
            cs.append(c_g)
            sn.append(s_g)
            for j in range(i, m):
                t1 = c_g * a[i][j] + s_g * a[i + 1][j]
                t2 = -s_g * a[i][j] + c_g * a[i + 1][j]
                a[i][j], a[i + 1][j] = t1, t2
        for i in range(m - 1):
            c_g, s_g = cs[i], sn[i]
            for r_idx in range(min(m, i + 3)):
                t1 = c_g * a[r_idx][i] + s_g * a[r_idx][i + 1]
                t2 = -s_g * a[r_idx][i] + c_g * a[r_idx][i + 1]
                a[r_idx][i], a[r_idx][i + 1] = t1, t2
        for i in range(m):
            a[i][i] += shift
        it += 1
    if len(eigs) < n:
        # Fallback: include remaining diagonal / 2x2 blocks
        idx = 0
        while idx < m:
            if idx + 1 < m and abs(a[idx + 1][idx]) > 1e-10:
                l1, l2 = eigenvalues_2x2(
                    [[a[idx][idx], a[idx][idx + 1]], [a[idx + 1][idx], a[idx + 1][idx + 1]]]
                )
                eigs.extend([l1, l2])
                idx += 2
            else:
                eigs.append(complex(a[idx][idx], 0.0))
                idx += 1
    return eigs


def classify_stability(
    jac: list[list[float]],
    *,
    tol: float = 1e-10,
) -> tuple[str, list[complex]]:
    """Classify equilibrium spectral stability per alg:I_4_zustandsraum step 4."""
    eigs = _qr_eigenvalues_real_matrix(jac)
    max_re = max(ev.real for ev in eigs)
    if max_re < -tol:
        return "asymptotically_stable", eigs
    if max_re > tol:
        return "unstable", eigs
    return "marginal", eigs


def analyze_state_space_equilibrium(
    g_highest: Callable[[float, tuple[float, ...]], float],
    y_guess: tuple[float, ...],
    *,
    tol: float = 1e-11,
    h_fd: float = 1.5e-8,
) -> dict[str, object]:
    """Full pipeline of alg:I_4_zustandsraum."""
    rhs = reduce_higher_order_ode(g_highest)
    f_auto = lambda state: rhs(0.0, state)  # noqa: E731
    y_star = find_equilibrium_damped_newton(f_auto, y_guess, tol=tol, h_fd=h_fd)
    jac = central_fd_jacobian(f_auto, y_star, h_fd=h_fd)
    stability, eigs = classify_stability(jac)
    return {
        "rhs": rhs,
        "equilibrium": y_star,
        "jacobian": jac,
        "eigenvalues": eigs,
        "stability": stability,
    }
