"""Blind textbook reconstruction for III_11: Offset-free MPC & SDA DARE & FISTA."""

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
    return [[a[i][j] for i in range(len(a))] for j in range(len(a[0]))]


def _mat_inv(mat: Sequence[Sequence[float]]) -> list[list[float]]:
    n = len(mat)
    aug = [[float(mat[i][j]) for j in range(n)] + [1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for k in range(n):
        piv = max(range(k, n), key=lambda r: abs(aug[r][k]))
        if abs(aug[piv][k]) <= 1e-13:
            raise ZeroDivisionError("Singular matrix in inversion")
        if piv != k:
            aug[k], aug[piv] = aug[piv], aug[k]
        inv_d = 1.0 / aug[k][k]
        for j in range(2 * n):
            aug[k][j] *= inv_d
        for i in range(n):
            if i != k and aug[i][k] != 0.0:
                f = aug[i][k]
                for j in range(2 * n):
                    aug[i][j] -= f * aug[k][j]
    return [row[n:] for row in aug]


def _solve_linear(mat: Sequence[Sequence[float]], rhs: Sequence[float]) -> list[float]:
    n = len(rhs)
    a = [[float(mat[i][j]) for j in range(n)] for i in range(n)]
    b = [float(v) for v in rhs]
    for k in range(n):
        piv = max(range(k, n), key=lambda r: abs(a[r][k]))
        if abs(a[piv][k]) <= 1e-13:
            raise ZeroDivisionError("Singular system")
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


def solve_dare_sda(
    a: Sequence[Sequence[float]],
    b: Sequence[Sequence[float]],
    q: Sequence[Sequence[float]],
    r: Sequence[Sequence[float]],
    *,
    max_iter: int = 40,
    tol: float = 1e-12,
) -> list[list[float]]:
    """Structured Doubling Algorithm (SDA) for DARE (eq:III_11_dare)."""
    n = len(a)
    r_inv = _mat_inv(r)
    g_k = _mat_mul(_mat_mul(b, r_inv), _mat_T(b))
    a_k = [[float(a[i][j]) for j in range(n)] for i in range(n)]
    h_k = [[float(q[i][j]) for j in range(n)] for i in range(n)]

    for _ in range(max_iter):
        # W = I + G_k H_k
        w_mat = _mat_mul(g_k, h_k)
        for i in range(n):
            w_mat[i][i] += 1.0
        w_inv = _mat_inv(w_mat)
        a_k_t = _mat_T(a_k)
        a_next = _mat_mul(a_k, _mat_mul(w_inv, a_k))
        g_next = _mat_mul(a_k, _mat_mul(w_inv, _mat_mul(g_k, a_k_t)))
        g_next = [[g_k[i][j] + g_next[i][j] for j in range(n)] for i in range(n)]
        # W^T = I + H_k G_k -> (W^T)^{-1} H_k = H_k W^{-1}
        hw = _mat_mul(h_k, w_inv)
        h_next = _mat_mul(a_k_t, _mat_mul(hw, a_k))
        h_next = [[0.5 * ((h_k[i][j] + h_next[i][j]) + (h_k[j][i] + h_next[j][i])) for j in range(n)] for i in range(n)]
        diff = max(abs(h_next[i][j] - h_k[i][j]) for i in range(n) for j in range(n))
        a_k, g_k, h_k = a_next, g_next, h_next
        if diff <= tol:
            break
    return h_k


def target_calculation(
    a: Sequence[Sequence[float]],
    b: Sequence[Sequence[float]],
    b_d: Sequence[Sequence[float]],
    c_track: Sequence[Sequence[float]],
    c_d: Sequence[Sequence[float]],
    d_hat: Sequence[float],
    y_ref: Sequence[float],
    u_min: Sequence[float],
    u_max: Sequence[float],
) -> tuple[list[float], list[float]]:
    """Solve offset-free steady-state target system eq:III_11_target_calc."""
    n = len(a)
    m = len(b[0])
    p = len(c_track)
    # Build (n+p) x (n+m) system; when p == m square linear solve
    k_mat = [[0.0] * (n + m) for _ in range(n + p)]
    rhs = [0.0] * (n + p)
    for i in range(n):
        for j in range(n):
            k_mat[i][j] = (1.0 if i == j else 0.0) - a[i][j]
        for j in range(m):
            k_mat[i][n + j] = -b[i][j]
        rhs[i] = sum(b_d[i][j] * d_hat[j] for j in range(len(d_hat)))
    for i in range(p):
        for j in range(n):
            k_mat[n + i][j] = c_track[i][j]
        rhs[n + i] = y_ref[i] - sum(c_d[i][j] * d_hat[j] for j in range(len(d_hat)))

    sol = _solve_linear(k_mat, rhs)
    x_ss = sol[:n]
    u_ss = [max(u_min[j], min(u_max[j], sol[n + j])) for j in range(m)]
    return x_ss, u_ss


def dykstra_box_rate_projection(
    v_unclamped: Sequence[float],
    u_prev: Sequence[float],
    u_min: Sequence[float],
    u_max: Sequence[float],
    du_min: Sequence[float],
    du_max: Sequence[float],
    horizon: int,
    m_in: int,
    *,
    max_iters: int = 25,
) -> list[float]:
    """Dykstra projection onto box + rate constraints initialized at v_unclamped (ch33)."""
    dim = horizon * m_in
    x = [float(v) for v in v_unclamped]
    p_box = [0.0] * dim
    p_rate = [0.0] * dim

    def clamp_box(vec: list[float]) -> list[float]:
        out = vec[:]
        for k in range(horizon):
            for j in range(m_in):
                idx = k * m_in + j
                out[idx] = max(u_min[j], min(u_max[j], out[idx]))
        return out

    def project_rate_seq(vec: list[float]) -> list[float]:
        out = vec[:]
        for j in range(m_in):
            prev = u_prev[j]
            for k in range(horizon):
                idx = k * m_in + j
                lo = prev + du_min[j]
                hi = prev + du_max[j]
                out[idx] = max(lo, min(hi, out[idx]))
                prev = out[idx]
        return out

    for _ in range(max_iters):
        x_old = x[:]
        y = clamp_box([x[i] + p_box[i] for i in range(dim)])
        p_box = [x[i] + p_box[i] - y[i] for i in range(dim)]
        x = project_rate_seq([y[i] + p_rate[i] for i in range(dim)])
        p_rate = [y[i] + p_rate[i] - x[i] for i in range(dim)]
        if max(abs(x[i] - x_old[i]) for i in range(dim)) <= 1e-9:
            break

    # Safety sequential sweep if residual violation > 1e-10
    for k in range(horizon):
        for j in range(m_in):
            idx = k * m_in + j
            prev = u_prev[j] if k == 0 else x[(k - 1) * m_in + j]
            lo = max(u_min[j], prev + du_min[j])
            hi = min(u_max[j], prev + du_max[j])
            if lo <= hi:
                x[idx] = max(lo, min(hi, x[idx]))
    return x


def _power_max_eigenvalue(mat: Sequence[Sequence[float]], iters: int = 40) -> float:
    n = len(mat)
    v = [1.0 / math.sqrt(n)] * n
    lam = 1.0
    for _ in range(iters):
        w = [sum(mat[i][j] * v[j] for j in range(n)) for i in range(n)]
        norm_w = math.sqrt(sum(val * val for val in w))
        if norm_w == 0.0:
            return 1.0
        lam = norm_w
        v = [val / norm_w for val in w]
    return lam


def solve_condensed_qp_fista(
    h_mat: Sequence[Sequence[float]],
    g_vec: Sequence[float],
    u_prev: Sequence[float],
    u_min: Sequence[float],
    u_max: Sequence[float],
    du_min: Sequence[float],
    du_max: Sequence[float],
    horizon: int,
    m_in: int,
    *,
    max_iters: int = 120,
    eps_qp: float = 1e-7,
) -> list[float]:
    """Solve condensed QP via FISTA with adaptive gradient restart & Dykstra projection."""
    dim = horizon * m_in
    l_h = _power_max_eigenvalue(h_mat)
    eta = 1.0 / max(l_h, 1e-12)
    u_k = [max(u_min[i % m_in], min(u_max[i % m_in], u_prev[i % m_in])) for i in range(dim)]
    y_k = u_k[:]
    t_k = 1.0

    for _ in range(max_iters):
        grad = [sum(h_mat[i][j] * y_k[j] for j in range(dim)) + g_vec[i] for i in range(dim)]
        v_unclamped = [y_k[i] - eta * grad[i] for i in range(dim)]
        u_next = dykstra_box_rate_projection(
            v_unclamped, u_prev, u_min, u_max, du_min, du_max, horizon, m_in
        )
        step_norm = math.sqrt(sum((u_next[i] - u_k[i]) ** 2 for i in range(dim)))
        u_norm = math.sqrt(sum(v * v for v in u_next))
        if step_norm <= eps_qp * max(1.0, u_norm):
            u_k = u_next
            break
        # Adaptive gradient restart: <y_k - u_next, u_next - u_k> > 0
        restart_dot = sum((y_k[i] - u_next[i]) * (u_next[i] - u_k[i]) for i in range(dim))
        if restart_dot > 0.0:
            t_k = 1.0
            y_k = u_next[:]
        else:
            t_next = 0.5 * (1.0 + math.sqrt(1.0 + 4.0 * t_k * t_k))
            beta = (t_k - 1.0) / t_next
            y_k = [u_next[i] + beta * (u_next[i] - u_k[i]) for i in range(dim)]
            t_k = t_next
        u_k = u_next
    return u_k


@dataclass
class OffsetFreeMPCController:
    """Offset-free MPC with augmented Joseph KF & surrogate residual monitor (alg:III_11_mpc)."""

    a: list[list[float]]
    b: list[list[float]]
    b_d: list[list[float]]
    c_obs: list[list[float]]
    c_track: list[list[float]]
    c_d: list[list[float]]
    q_state: list[list[float]]
    r_input: list[list[float]]
    u_min: list[float]
    u_max: list[float]
    du_min: list[float]
    du_max: list[float]
    horizon: int = 8
    tau_mpc: float = 0.25

    def __post_init__(self) -> None:
        self.n = len(self.a)
        self.m = len(self.b[0])
        self.nd = len(self.b_d[0])
        self.p_term = solve_dare_sda(self.a, self.b, self.q_state, self.r_input)
        self.x_hat = [0.0] * self.n
        self.d_hat = [0.0] * self.nd
        self.u_prev = [0.0] * self.m
        # Augmented covariance P_aug
        na = self.n + self.nd
        self.p_aug = [[1.0 if i == j else 0.0 for j in range(na)] for i in range(na)]

    def observe_only(self, y_meas: Sequence[float], u_applied: Sequence[float]) -> tuple[list[float], list[float]]:
        """Update augmented (x_hat, d_hat) via Joseph Kalman filter (step 1)."""
        na = self.n + self.nd
        p_obs = len(self.c_obs)
        # Augmented matrices
        a_aug = [[0.0] * na for _ in range(na)]
        for i in range(self.n):
            for j in range(self.n):
                a_aug[i][j] = self.a[i][j]
            for j in range(self.nd):
                a_aug[i][self.n + j] = self.b_d[i][j]
        for j in range(self.nd):
            a_aug[self.n + j][self.n + j] = 1.0
        b_aug = [self.b[i][:] for i in range(self.n)] + [[0.0] * self.m for _ in range(self.nd)]
        c_aug = [self.c_obs[i][:] + self.c_d[i][:] for i in range(p_obs)]
        q_aug = [[1e-4 if i == j else 0.0 for j in range(na)] for i in range(na)]
        r_meas = [[1e-3 if i == j else 0.0 for j in range(p_obs)] for i in range(p_obs)]

        z_prev = self.x_hat + self.d_hat
        z_pred = [
            sum(a_aug[i][j] * z_prev[j] for j in range(na))
            + sum(b_aug[i][j] * u_applied[j] for j in range(self.m))
            for i in range(na)
        ]
        p_pred = _mat_mul(_mat_mul(a_aug, self.p_aug), _mat_T(a_aug))
        for i in range(na):
            for j in range(na):
                p_pred[i][j] += q_aug[i][j]

        cp = _mat_mul(c_aug, p_pred)
        s_mat = _mat_mul(cp, _mat_T(c_aug))
        for i in range(p_obs):
            for j in range(p_obs):
                s_mat[i][j] += r_meas[i][j]
        k_t = [[0.0] * na for _ in range(p_obs)]
        for col in range(na):
            sol_col = _solve_linear(s_mat, [cp[row][col] for row in range(p_obs)])
            for row in range(p_obs):
                k_t[row][col] = sol_col[row]
        k_gain = _mat_T(k_t)
        innov = [y_meas[i] - sum(c_aug[i][j] * z_pred[j] for j in range(na)) for i in range(p_obs)]
        z_post = [z_pred[i] + sum(k_gain[i][j] * innov[j] for j in range(p_obs)) for i in range(na)]
        i_kc = _mat_mul(k_gain, c_aug)
        for i in range(na):
            for j in range(na):
                i_kc[i][j] = (1.0 if i == j else 0.0) - i_kc[i][j]
        p_post = _mat_mul(_mat_mul(i_kc, p_pred), _mat_T(i_kc))
        krkt = _mat_mul(_mat_mul(k_gain, r_meas), k_t)
        self.p_aug = [
            [0.5 * ((p_post[i][j] + krkt[i][j]) + (p_post[j][i] + krkt[j][i])) for j in range(na)]
            for i in range(na)
        ]
        self.x_hat = z_post[: self.n]
        self.d_hat = z_post[self.n :]
        return self.x_hat[:], self.d_hat[:]

    def step(
        self,
        y_meas: Sequence[float],
        y_ref: Sequence[float],
        *,
        u_surrogate: Sequence[float] | None = None,
        x_surr_pred: Sequence[float] | None = None,
    ) -> tuple[list[float], bool]:
        """Run observe + residual guard + target calc + condensed QP FISTA."""
        self.observe_only(y_meas, self.u_prev)
        fallback_active = True
        if u_surrogate is not None and x_surr_pred is not None:
            e_surr = math.sqrt(sum((self.x_hat[i] - x_surr_pred[i]) ** 2 for i in range(self.n)))
            if e_surr <= self.tau_mpc:
                fallback_active = False
                u_out = [
                    max(self.u_min[j], min(self.u_max[j], float(u_surrogate[j])))
                    for j in range(self.m)
                ]
                self.u_prev = u_out
                return u_out, fallback_active

        x_ss, u_ss = target_calculation(
            self.a,
            self.b,
            self.b_d,
            self.c_track,
            self.c_d,
            self.d_hat,
            y_ref,
            self.u_min,
            self.u_max,
        )
        # Condense QP around (x_ss, u_ss): dx_{k+1} = A dx_k + B du_k
        dx0 = [self.x_hat[i] - x_ss[i] for i in range(self.n)]
        n_hor = self.horizon
        # Build Phi (N*n x n) and Gamma (N*n x N*m)
        a_pows: list[list[list[float]]] = [[[1.0 if i == j else 0.0 for j in range(self.n)] for i in range(self.n)]]
        for _ in range(n_hor):
            a_pows.append(_mat_mul(a_pows[-1], self.a))

        phi_dx0: list[float] = []
        gamma = [[0.0] * (n_hor * self.m) for _ in range(n_hor * self.n)]
        for k in range(1, n_hor + 1):
            for i in range(self.n):
                phi_dx0.append(sum(a_pows[k][i][j] * dx0[j] for j in range(self.n)))
            for j in range(k):
                blk = _mat_mul(a_pows[k - 1 - j], self.b)
                for r_i in range(self.n):
                    for c_j in range(self.m):
                        gamma[(k - 1) * self.n + r_i][j * self.m + c_j] = blk[r_i][c_j]

        q_bar = [[0.0] * (n_hor * self.n) for _ in range(n_hor * self.n)]
        for k in range(n_hor):
            w_blk = self.p_term if k == n_hor - 1 else self.q_state
            for r_i in range(self.n):
                for c_j in range(self.n):
                    q_bar[k * self.n + r_i][k * self.n + c_j] = w_blk[r_i][c_j]

        r_bar = [[0.0] * (n_hor * self.m) for _ in range(n_hor * self.m)]
        for k in range(n_hor):
            for r_i in range(self.m):
                for c_j in range(self.m):
                    r_bar[k * self.m + r_i][k * self.m + c_j] = self.r_input[r_i][c_j]

        # H = Gamma^T Q_bar Gamma + R_bar, g = Gamma^T Q_bar (Phi dx0 + Gamma U_ss) + R_bar(-U_ss)
        gt_q = _mat_mul(_mat_T(gamma), q_bar)
        h_mat = _mat_mul(gt_q, gamma)
        for i in range(n_hor * self.m):
            for j in range(n_hor * self.m):
                h_mat[i][j] += r_bar[i][j]

        u_ss_stack = u_ss * n_hor
        gamma_uss = [
            sum(gamma[r][c] * u_ss_stack[c] for c in range(n_hor * self.m))
            for r in range(n_hor * self.n)
        ]
        err_free = [phi_dx0[i] - gamma_uss[i] for i in range(n_hor * self.n)]
        g_vec = [
            sum(gt_q[i][j] * err_free[j] for j in range(n_hor * self.n))
            - sum(r_bar[i][j] * u_ss_stack[j] for j in range(n_hor * self.m))
            for i in range(n_hor * self.m)
        ]

        u_seq = solve_condensed_qp_fista(
            h_mat,
            g_vec,
            self.u_prev,
            self.u_min,
            self.u_max,
            self.du_min,
            self.du_max,
            n_hor,
            self.m,
        )
        u_apply = u_seq[: self.m]
        self.u_prev = u_apply[:]
        return u_apply, fallback_active
