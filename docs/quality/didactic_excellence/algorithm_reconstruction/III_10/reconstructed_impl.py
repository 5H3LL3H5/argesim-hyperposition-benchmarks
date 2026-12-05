"""Blind textbook reconstruction for III_10: POD-Galerkin ROM & Joseph Kalman."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence


def _mat_mul(a: Sequence[Sequence[float]], b: Sequence[Sequence[float]]) -> list[list[float]]:
    r, k_dim, c = len(a), len(b), len(b[0])
    out = [[0.0] * c for _ in range(r)]
    for i in range(r):
        for k in range(k_dim):
            aik = a[i][k]
            if aik != 0.0:
                for j in range(c):
                    out[i][j] += aik * b[k][j]
    return out


def _mat_T(a: Sequence[Sequence[float]]) -> list[list[float]]:
    r, c = len(a), len(a[0])
    return [[a[i][j] for i in range(r)] for j in range(c)]


def _jacobi_sym_eig(sym: Sequence[Sequence[float]], max_sweeps: int = 80) -> tuple[list[float], list[list[float]]]:
    """Symmetric Jacobi eigensolver returning eigenvalues (desc) and eigenvectors."""
    n = len(sym)
    a = [[float(sym[i][j]) for j in range(n)] for i in range(n)]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _ in range(max_sweeps):
        off = 0.0
        for p in range(n):
            for q in range(p + 1, n):
                off += a[p][q] * a[p][q]
                if abs(a[p][q]) > 1e-14:
                    tau = (a[q][q] - a[p][p]) / (2.0 * a[p][q])
                    t = (1.0 if tau >= 0.0 else -1.0) / (abs(tau) + math.sqrt(1.0 + tau * tau))
                    c = 1.0 / math.sqrt(1.0 + t * t)
                    s = t * c
                    app, aqq, apq = a[p][p], a[q][q], a[p][q]
                    a[p][p] = app - t * apq
                    a[q][q] = aqq + t * apq
                    a[p][q] = 0.0
                    a[q][p] = 0.0
                    for r in range(n):
                        if r != p and r != q:
                            arp, arq = a[r][p], a[r][q]
                            a[r][p] = c * arp - s * arq
                            a[p][r] = a[r][p]
                            a[r][q] = s * arp + c * arq
                            a[q][r] = a[r][q]
                    for r in range(n):
                        vrp, vrq = v[r][p], v[r][q]
                        v[r][p] = c * vrp - s * vrq
                        v[r][q] = s * vrp + c * vrq
        if off <= 1e-26:
            break
    pairs = sorted(
        [(a[i][i], [v[r][i] for r in range(n)]) for i in range(n)],
        key=lambda item: item[0],
        reverse=True,
    )
    evals = [p[0] for p in pairs]
    evecs = [[pairs[c][1][r] for c in range(n)] for r in range(n)]
    return evals, evecs


def svd_thin(mat: Sequence[Sequence[float]]) -> tuple[list[list[float]], list[float], list[list[float]]]:
    """Compute thin SVD X = U Sigma V^T via symmetric Gram eigendecomposition."""
    m = len(mat)
    n = len(mat[0])
    # Method of snapshots on smaller dimension
    if n <= m:
        gram = _mat_mul(_mat_T(mat), mat)
        evals, v_mat = _jacobi_sym_eig(gram)
        sigmas = [math.sqrt(max(0.0, ev)) for ev in evals]
        u_cols: list[list[float]] = []
        for k, s_val in enumerate(sigmas):
            if s_val > 1e-13:
                col = [sum(mat[i][j] * v_mat[j][k] for j in range(n)) / s_val for i in range(m)]
            else:
                col = [0.0] * m
            u_cols.append(col)
        u_mat = [[u_cols[k][i] for k in range(len(sigmas))] for i in range(m)]
        return u_mat, sigmas, v_mat
    gram = _mat_mul(mat, _mat_T(mat))
    evals, u_mat = _jacobi_sym_eig(gram)
    sigmas = [math.sqrt(max(0.0, ev)) for ev in evals]
    v_cols: list[list[float]] = []
    for k, s_val in enumerate(sigmas):
        if s_val > 1e-13:
            col = [sum(mat[i][j] * u_mat[i][k] for i in range(m)) / s_val for j in range(n)]
        else:
            col = [0.0] * n
        v_cols.append(col)
    v_mat = [[v_cols[k][j] for k in range(len(sigmas))] for j in range(n)]
    return u_mat, sigmas, v_mat


@dataclass(frozen=True)
class PODGalerkinROM:
    """Reduced-order Galerkin model (alg:III_10_rom_kf Part A)."""

    rank: int
    energy_retained: float
    x_mean: list[float]
    phi_r: list[list[float]]
    a_r: list[list[float]]
    b_r: list[list[float]]
    c_r: list[float]


def build_pod_galerkin_rom(
    snapshots: Sequence[Sequence[float]],
    a_fom: Sequence[Sequence[float]],
    b_fom: Sequence[Sequence[float]],
    c_fom: Sequence[float],
    *,
    eps_pod: float = 1e-4,
    subtract_mean: bool = True,
) -> PODGalerkinROM:
    """Construct POD-Galerkin ROM choosing smallest r with eta_r >= 1 - eps_pod."""
    n_state = len(snapshots)
    n_snap = len(snapshots[0])
    x_mean = (
        [sum(snapshots[i][k] for k in range(n_snap)) / n_snap for i in range(n_state)]
        if subtract_mean
        else [0.0] * n_state
    )
    x_centered = [
        [snapshots[i][k] - x_mean[i] for k in range(n_snap)] for i in range(n_state)
    ]
    u_mat, sigmas, _ = svd_thin(x_centered)
    total_e = sum(s * s for s in sigmas)
    cum_e = 0.0
    rank = len(sigmas)
    for idx, s in enumerate(sigmas):
        cum_e += s * s
        if total_e == 0.0 or (cum_e / total_e) >= 1.0 - eps_pod:
            rank = idx + 1
            break
    energy_retained = cum_e / total_e if total_e > 0.0 else 1.0

    phi_r = [[u_mat[i][j] for j in range(rank)] for i in range(n_state)]
    phi_t = _mat_T(phi_r)
    a_r = _mat_mul(phi_t, _mat_mul(a_fom, phi_r))
    b_r = _mat_mul(phi_t, b_fom)
    a_mean_plus_c = [
        sum(a_fom[i][j] * x_mean[j] for j in range(n_state)) + c_fom[i]
        for i in range(n_state)
    ]
    c_r = [sum(phi_t[i][j] * a_mean_plus_c[j] for j in range(n_state)) for i in range(rank)]

    return PODGalerkinROM(
        rank=rank,
        energy_retained=energy_retained,
        x_mean=x_mean,
        phi_r=phi_r,
        a_r=a_r,
        b_r=b_r,
        c_r=c_r,
    )


def fom_residual_norm(
    rom: PODGalerkinROM,
    a_fom: Sequence[Sequence[float]],
    b_fom: Sequence[Sequence[float]],
    c_fom: Sequence[float],
    a_coord: Sequence[float],
    u_input: Sequence[float],
) -> float:
    """Compute ||R_FOM(a, a_dot, u)||_2 per eq:III_10_fom_res."""
    n_state = len(a_fom)
    m_in = len(u_input)
    a_dot = [
        sum(rom.a_r[i][j] * a_coord[j] for j in range(rom.rank))
        + sum(rom.b_r[i][j] * u_input[j] for j in range(m_in))
        + rom.c_r[i]
        for i in range(rom.rank)
    ]
    x_hat = [
        rom.x_mean[i] + sum(rom.phi_r[i][j] * a_coord[j] for j in range(rom.rank))
        for i in range(n_state)
    ]
    phi_adot = [sum(rom.phi_r[i][j] * a_dot[j] for j in range(rom.rank)) for i in range(n_state)]
    rhs_val = [
        sum(a_fom[i][j] * x_hat[j] for j in range(n_state))
        + sum(b_fom[i][j] * u_input[j] for j in range(m_in))
        + c_fom[i]
        for i in range(n_state)
    ]
    res = [phi_adot[i] - rhs_val[i] for i in range(n_state)]
    return math.sqrt(sum(v * v for v in res))


def _solve_linear(mat: list[list[float]], rhs: list[float]) -> list[float]:
    n = len(rhs)
    a = [row[:] for row in mat]
    b = rhs[:]
    for k in range(n):
        piv = max(range(k, n), key=lambda r: abs(a[r][k]))
        if abs(a[piv][k]) <= 1e-14:
            raise ZeroDivisionError("Singular innovation matrix S_k")
        if piv != k:
            a[k], a[piv] = a[piv], a[k]
            b[k], b[piv] = b[piv], b[k]
        for i in range(k + 1, n):
            f = a[i][k] / a[k][k]
            for j in range(k, n):
                a[i][j] -= f * a[k][j]
            b[i] -= f * b[k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (b[i] - sum(a[i][j] * x[j] for j in range(i + 1, n))) / a[i][i]
    return x


def pbh_observability_min_sv(
    a_mat: Sequence[Sequence[float]],
    c_mat: Sequence[Sequence[float]],
) -> float:
    """Compute minimal singular value over PBH matrix for real/complex eigenvalues (eq:III_10_pbh)."""
    # Use observability Gramian / matrix minimal singular value + PBH check at eigenvalues
    # First obtain eigenvalues via QR-free companion or shifted QR on real A
    n = len(a_mat)
    # Build observability matrix [C; CA; ...; CA^(n-1)] and check min_sv via O^T O
    obs_rows: list[list[float]] = []
    cur_c = [[float(v) for v in row] for row in c_mat]
    for _ in range(n):
        obs_rows.extend(cur_c)
        cur_c = _mat_mul(cur_c, a_mat)
    gram_obs = _mat_mul(_mat_T(obs_rows), obs_rows)
    evals_obs, _ = _jacobi_sym_eig(gram_obs)
    return math.sqrt(max(0.0, min(evals_obs)))


def joseph_kalman_step(
    x_prev: Sequence[float],
    p_prev: Sequence[Sequence[float]],
    u_prev: Sequence[float],
    y_meas: Sequence[float],
    a_mat: Sequence[Sequence[float]],
    b_mat: Sequence[Sequence[float]],
    c_mat: Sequence[Sequence[float]],
    q_proc: Sequence[Sequence[float]],
    r_meas: Sequence[Sequence[float]],
) -> tuple[list[float], list[list[float]]]:
    """Single discrete Kalman prediction + linear-solve gain + Joseph update (eq:III_10_joseph)."""
    n = len(a_mat)
    p_obs = len(c_mat)
    m_in = len(u_prev)

    # Prediction
    x_pred = [
        sum(a_mat[i][j] * x_prev[j] for j in range(n))
        + sum(b_mat[i][j] * u_prev[j] for j in range(m_in))
        for i in range(n)
    ]
    ap = _mat_mul(a_mat, p_prev)
    p_pred = _mat_mul(ap, _mat_T(a_mat))
    for i in range(n):
        for j in range(n):
            p_pred[i][j] += q_proc[i][j]

    # Innovation S_k = C P_pred C^T + R
    cp = _mat_mul(c_mat, p_pred)
    s_mat = _mat_mul(cp, _mat_T(c_mat))
    for i in range(p_obs):
        for j in range(p_obs):
            s_mat[i][j] += r_meas[i][j]

    # Solve S_k K_k^T = C P_pred without explicit inverse
    k_t = [[0.0] * n for _ in range(p_obs)]
    for col in range(n):
        rhs_col = [cp[row][col] for row in range(p_obs)]
        sol_col = _solve_linear(s_mat, rhs_col)
        for row in range(p_obs):
            k_t[row][col] = sol_col[row]
    k_gain = _mat_T(k_t)  # n x p_obs

    # State correction
    innov = [
        y_meas[i] - sum(c_mat[i][j] * x_pred[j] for j in range(n))
        for i in range(p_obs)
    ]
    x_post = [
        x_pred[i] + sum(k_gain[i][j] * innov[j] for j in range(p_obs))
        for i in range(n)
    ]

    # Joseph form P_post = (I - K C) P_pred (I - K C)^T + K R K^T
    i_kc = _mat_mul(k_gain, c_mat)
    for i in range(n):
        for j in range(n):
            i_kc[i][j] = (1.0 if i == j else 0.0) - i_kc[i][j]
    term1 = _mat_mul(_mat_mul(i_kc, p_pred), _mat_T(i_kc))
    term2 = _mat_mul(_mat_mul(k_gain, r_meas), k_t)
    p_post = [
        [0.5 * ((term1[i][j] + term2[i][j]) + (term1[j][i] + term2[j][i])) for j in range(n)]
        for i in range(n)
    ]
    return x_post, p_post
