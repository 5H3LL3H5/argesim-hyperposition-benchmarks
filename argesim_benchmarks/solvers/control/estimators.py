"""State estimation, observability analysis, Luenberger, Kalman, and EKF."""

from __future__ import annotations

import importlib.util
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np


def _has_scipy_signal() -> bool:
    try:
        return (
            importlib.util.find_spec("scipy") is not None
            and importlib.util.find_spec("scipy.signal") is not None
        )
    except (ModuleNotFoundError, ValueError):
        return False


_SCIPY_SIGNAL_AVAILABLE = _has_scipy_signal()


def _as_2d_square(matrix: np.ndarray, name: str) -> np.ndarray:
    arr = np.asarray(matrix, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] != arr.shape[1] or arr.shape[0] < 1:
        raise ValueError(f"{name} must be a non-empty square 2D array")
    if not np.isfinite(arr).all():
        raise ValueError(f"{name} must be finite")
    return arr


def _as_covariance(
    matrix: np.ndarray, dim: int, name: str, *, positive_definite: bool = False
) -> np.ndarray:
    """Validate covariance with a scale-relative roundoff allowance for PSD.

    Only eigenvalues within 64*n*eps*max(abs(P)) below zero are treated as
    roundoff. Scaling before the eigenvalue check avoids an absolute tolerance
    in physical units. Measurement covariance must be strictly positive definite.
    """
    arr = _as_2d_square(matrix, name)
    if arr.shape != (dim, dim):
        raise ValueError(f"{name} must have shape ({dim}, {dim})")
    scale = float(np.max(np.abs(arr)))
    if scale == 0.0:
        if positive_definite:
            raise ValueError(f"{name} must be positive definite")
        return arr.copy()
    scaled = arr / scale
    tolerance = 64.0 * dim * np.finfo(float).eps
    if not np.allclose(scaled, scaled.T, rtol=0.0, atol=tolerance):
        raise ValueError(f"{name} must be symmetric")
    sym = 0.5 * scaled + 0.5 * scaled.T
    eigenvalues, vectors = np.linalg.eigh(sym)
    if positive_definite:
        if eigenvalues[0] <= 0.0:
            raise ValueError(f"{name} must be positive definite")
    elif eigenvalues[0] < -tolerance:
        raise ValueError(f"{name} must be positive semidefinite")
    elif eigenvalues[0] < 0.0:
        sym = (vectors * np.maximum(eigenvalues, 0.0)) @ vectors.T
    return sym * scale


def _as_matrix(matrix: np.ndarray, rows: int | None, cols: int | None, name: str) -> np.ndarray:
    arr = np.asarray(matrix, dtype=np.float64)
    if arr.ndim == 1:
        arr = arr[None, :] if rows == 1 else arr[:, None]
    if arr.ndim != 2:
        raise ValueError(f"{name} must be 2D")
    if rows is not None and arr.shape[0] != rows:
        raise ValueError(f"{name} expected {rows} rows, got {arr.shape[0]}")
    if cols is not None and arr.shape[1] != cols:
        raise ValueError(f"{name} expected {cols} cols, got {arr.shape[1]}")
    if not np.isfinite(arr).all():
        raise ValueError(f"{name} must be finite")
    return arr


def observability_matrix(a_mat: np.ndarray, c_mat: np.ndarray) -> np.ndarray:
    """Build the Kalman observability matrix ``[C; C A; ...; C A^(n-1)]``."""
    a = _as_2d_square(a_mat, "A")
    n = a.shape[0]
    c = _as_matrix(c_mat, None, n, "C")
    blocks = [c]
    curr = c
    for _ in range(1, n):
        curr = curr @ a
        blocks.append(curr)
    return np.vstack(blocks)


def controllability_matrix(a_mat: np.ndarray, b_mat: np.ndarray) -> np.ndarray:
    """Build the Kalman controllability matrix ``[B, A B, ..., A^(n-1) B]``."""
    a = _as_2d_square(a_mat, "A")
    n = a.shape[0]
    b = _as_matrix(b_mat, n, None, "B")
    blocks = [b]
    curr = b
    for _ in range(1, n):
        curr = a @ curr
        blocks.append(curr)
    return np.hstack(blocks)


def observability_diagnostics(
    a_mat: np.ndarray,
    c_mat: np.ndarray,
    *,
    tol: float | None = None,
) -> dict[str, object]:
    """Compute observability rank, condition number, and PBH minimum singular value."""
    a = _as_2d_square(a_mat, "A")
    n = a.shape[0]
    c = _as_matrix(c_mat, None, n, "C")
    obsv = observability_matrix(a, c)
    svals = np.linalg.svd(obsv, compute_uv=False)
    thresh = (
        float(tol)
        if tol is not None
        else float(max(obsv.shape) * np.finfo(np.float64).eps * svals[0])
    )
    rank = int(np.sum(svals > thresh))
    cond = float(svals[0] / svals[-1]) if svals[-1] > 0.0 else float("inf")

    eigs = np.linalg.eigvals(a)
    if tol is not None and (not math.isfinite(tol) or tol <= 0.0):
        raise ValueError("observability tolerance must be positive and finite")
    pbh_min = float("inf")
    pbh_rank = n
    eye_n = np.eye(n, dtype=np.complex128)
    for lam in eigs:
        pbh = np.vstack((lam * eye_n - a.astype(np.complex128), c.astype(np.complex128)))
        pbh_svals = np.linalg.svd(pbh, compute_uv=False)
        pbh_threshold = (float(tol) if tol is not None else
                         max(pbh.shape) * np.finfo(float).eps * float(pbh_svals[0]))
        pbh_rank = min(pbh_rank, int(np.sum(pbh_svals > pbh_threshold)))
        sv = float(pbh_svals[-1])
        if sv < pbh_min:
            pbh_min = sv

    return {
        "state_dim": n,
        "output_dim": int(c.shape[0]),
        "rank": rank,
        "is_observable": pbh_rank == n,
        "classification_method": "PBH with per-matrix singular-value tolerance",
        "pbh_min_rank": pbh_rank,
        "kalman_is_observable": rank == n,
        "rank_diagnostics_agree": (rank == n) == (pbh_rank == n),
        "singular_values": svals.tolist(),
        "condition_number": cond,
        "pbh_min_singular_value": pbh_min,
    }


def _solve_discrete_are(
    a: np.ndarray,
    b: np.ndarray,
    q: np.ndarray,
    r: np.ndarray,
    max_iter: int = 60,
    tol: float = 1e-8,
) -> tuple[np.ndarray, np.ndarray]:
    """Solve DARE via Structure-Preserving Doubling Algorithm (SDA) with checks."""
    n = a.shape[0]
    r_sym = 0.5 * (r + r.T)
    q_sym = 0.5 * (q + q.T)
    g = b @ np.linalg.solve(r_sym, b.T)
    g = 0.5 * (g + g.T)
    ak = a.astype(np.float64, copy=True)
    hk = q_sym.astype(np.float64, copy=True)
    eye = np.eye(n, dtype=np.float64)

    for _ in range(max_iter):
        with np.errstate(over="ignore", invalid="ignore"):
            w = eye + g @ hk
            try:
                inv_w_ak = np.linalg.solve(w, ak)
                inv_w_g = np.linalg.solve(w, g)
            except np.linalg.LinAlgError as exc:
                raise RuntimeError("DARE SDA encountered singular doubling matrix") from exc
            ak_next = ak @ inv_w_ak
            g_next = g + ak @ inv_w_g @ ak.T
            hk_next = hk + ak.T @ hk @ inv_w_ak
        g_next = 0.5 * (g_next + g_next.T)
        hk_next = 0.5 * (hk_next + hk_next.T)
        if not (np.isfinite(hk_next).all() and np.isfinite(g_next).all()):
            raise RuntimeError("DARE SDA diverged; system may be unstabilizable")
        diff = float(np.max(np.abs(hk_next - hk)))
        scale = max(1.0, float(np.max(np.abs(hk_next))))
        ak, g, hk = ak_next, g_next, hk_next
        if diff <= 1e-12 * scale:
            break

    p = hk
    s = r_sym + b.T @ p @ b
    try:
        k = np.linalg.solve(s, b.T @ p @ a)
    except np.linalg.LinAlgError as exc:
        raise RuntimeError("DARE gain solve failed") from exc

    res = p - (q_sym + a.T @ p @ a - a.T @ p @ b @ k)
    rel_res = float(np.linalg.norm(res)) / max(
        1.0, float(np.linalg.norm(p)), float(np.linalg.norm(q_sym))
    )
    if not math.isfinite(rel_res) or rel_res > tol:
        raise RuntimeError(
            f"DARE failed to converge to residual tol={tol:.1e} (rel_res={rel_res:.3e})"
        )

    max_eig = float(np.max(np.abs(np.linalg.eigvals(a - b @ k))))
    if not math.isfinite(max_eig) or max_eig >= 1.0 - 1e-12:
        raise ValueError(
            f"DARE failed to yield a Schur-stable closed loop (max |eig|={max_eig:.6f})"
        )
    return p, k


def _solve_continuous_are_kleinman(
    a: np.ndarray,
    b: np.ndarray,
    q: np.ndarray,
    r: np.ndarray,
    max_iter: int = 80,
    tol: float = 1e-8,
) -> tuple[np.ndarray, np.ndarray]:
    """Solve CARE via Kleinman-Newton with convergence and stability checks."""
    n = a.shape[0]
    r_inv = np.linalg.inv(r)
    dt = 0.05 / max(1.0, float(np.linalg.norm(a, ord=2)))
    a_d = np.eye(n) + dt * a
    b_d = dt * b
    _, k = _solve_discrete_are(a_d, b_d, q * dt, r / dt)
    p = q.copy()
    eye_n = np.eye(n)
    for _ in range(max_iter):
        a_cl = a - b @ k
        rhs = -(q + k.T @ r @ k)
        kron = np.kron(eye_n, a_cl.T) + np.kron(a_cl.T, eye_n)
        p_next = np.linalg.solve(kron, rhs.reshape(-1)).reshape(n, n)
        p_next = 0.5 * (p_next + p_next.T)
        k_next = r_inv @ b.T @ p_next
        if np.max(np.abs(k_next - k)) <= 1e-11 * max(1.0, float(np.max(np.abs(k_next)))):
            p, k = p_next, k_next
            break
        p, k = p_next, k_next

    res = a.T @ p + p @ a - p @ b @ r_inv @ b.T @ p + q
    rel_res = float(np.linalg.norm(res)) / max(
        1.0, float(np.linalg.norm(p)), float(np.linalg.norm(q))
    )
    if not math.isfinite(rel_res) or rel_res > tol:
        raise RuntimeError(
            f"CARE failed to converge to residual tol={tol:.1e} (rel_res={rel_res:.3e})"
        )
    max_real = float(np.max(np.real(np.linalg.eigvals(a - b @ k))))
    if not math.isfinite(max_real) or max_real >= 0.0:
        raise ValueError(
            f"CARE failed to yield a Hurwitz-stable closed loop (max Re(eig)={max_real:.6f})"
        )
    return p, k


def _ackermann_observer_gain(
    a: np.ndarray, c: np.ndarray, poles: Sequence[complex]
) -> np.ndarray:
    """Exact Ackermann formula for single-output observable systems."""
    n = a.shape[0]
    if c.shape[0] != 1:
        raise ValueError("Ackermann formula requires single-output system (p=1)")
    if len(poles) != n:
        raise ValueError(f"expected {n} poles, got {len(poles)}")
    obsv = observability_matrix(a, c)
    if np.linalg.matrix_rank(obsv) < n:
        raise ValueError("system is not observable; cannot place poles")
    coeffs = np.real_if_close(np.poly(list(poles))).astype(np.float64)
    # Evaluate p(A) = A^n + c_1 A^(n-1) + ... + c_n I
    poly_a = np.zeros_like(a)
    power = np.eye(n, dtype=np.float64)
    for coeff in reversed(coeffs):
        poly_a = poly_a + float(coeff) * power
        power = power @ a
    e_n = np.zeros((n, 1), dtype=np.float64)
    e_n[-1, 0] = 1.0
    return poly_a @ np.linalg.solve(obsv, e_n)


@dataclass
class LuenbergerObserver:
    """State observer ``x_hat_{k+1} = A x_hat_k + B u_k + L (y_k - C x_hat_k)``."""

    a_mat: np.ndarray
    b_mat: np.ndarray
    c_mat: np.ndarray
    gain: np.ndarray
    mode: str = "discrete"
    x_hat: np.ndarray | None = None

    def __post_init__(self) -> None:
        self.a_mat = _as_2d_square(self.a_mat, "A")
        n = self.a_mat.shape[0]
        self.b_mat = _as_matrix(self.b_mat, n, None, "B")
        self.c_mat = _as_matrix(self.c_mat, None, n, "C")
        p = self.c_mat.shape[0]
        self.gain = _as_matrix(self.gain, n, p, "L")
        if self.mode not in ("discrete", "continuous"):
            raise ValueError("mode must be 'discrete' or 'continuous'")
        if self.x_hat is None:
            self.x_hat = np.zeros(n, dtype=np.float64)
        else:
            self.x_hat = np.asarray(self.x_hat, dtype=np.float64).reshape(n).copy()

    @classmethod
    def synthesize(
        cls,
        a_mat: np.ndarray,
        b_mat: np.ndarray,
        c_mat: np.ndarray,
        *,
        poles: Sequence[complex] | None = None,
        mode: str = "discrete",
        q_weight: float = 10.0,
        r_weight: float = 1.0,
        x0: np.ndarray | None = None,
    ) -> LuenbergerObserver:
        a = _as_2d_square(a_mat, "A")
        n = a.shape[0]
        b = _as_matrix(b_mat, n, None, "B")
        c = _as_matrix(c_mat, None, n, "C")
        diag = observability_diagnostics(a, c)
        if not diag["is_observable"]:
            raise ValueError("system (A, C) is not observable")
        p = c.shape[0]

        if poles is not None:
            if p == 1:
                gain = _ackermann_observer_gain(a, c, poles)
            elif _SCIPY_SIGNAL_AVAILABLE:
                from scipy.signal import place_poles

                res = place_poles(a.T, c.T, np.asarray(list(poles)))
                gain = np.asarray(res.gain_matrix, dtype=np.float64).T
            else:
                raise ValueError(
                    "MIMO explicit pole placement requires scipy.signal; "
                    "omit poles to synthesize via dual-LQR Riccati"
                )
        else:
            q = q_weight * np.eye(n, dtype=np.float64)
            r = r_weight * np.eye(p, dtype=np.float64)
            if mode == "discrete":
                _, k_dual = _solve_discrete_are(a.T, c.T, q, r)
            elif mode == "continuous":
                _, k_dual = _solve_continuous_are_kleinman(a.T, c.T, q, r)
            else:
                raise ValueError("mode must be 'discrete' or 'continuous'")
            gain = k_dual.T

        return cls(a, b, c, gain, mode=mode, x_hat=x0)

    def reset(self, x0: np.ndarray | None = None) -> None:
        n = self.a_mat.shape[0]
        if x0 is None:
            self.x_hat = np.zeros(n, dtype=np.float64)
        else:
            self.x_hat = np.asarray(x0, dtype=np.float64).reshape(n).copy()

    def closed_loop_eigenvalues(self) -> np.ndarray:
        return np.linalg.eigvals(self.a_mat - self.gain @ self.c_mat)

    def step(self, u: np.ndarray | float, y: np.ndarray | float) -> np.ndarray:
        """Advance discrete-time Luenberger observer by one sample."""
        if self.mode != "discrete":
            raise ValueError("step() requires discrete observer; use step_rk4()")
        u_vec = np.asarray(u, dtype=np.float64).reshape(self.b_mat.shape[1])
        y_vec = np.asarray(y, dtype=np.float64).reshape(self.c_mat.shape[0])
        assert self.x_hat is not None
        innovation = y_vec - self.c_mat @ self.x_hat
        self.x_hat = self.a_mat @ self.x_hat + self.b_mat @ u_vec + self.gain @ innovation
        return self.x_hat.copy()

    def step_rk4(
        self, u: np.ndarray | float, y: np.ndarray | float, dt: float
    ) -> np.ndarray:
        """Advance continuous-time Luenberger observer with RK4 over dt."""
        if self.mode != "continuous":
            raise ValueError("step_rk4() requires continuous observer")
        if dt <= 0.0 or not np.isfinite(dt):
            raise ValueError("dt must be positive and finite")
        u_vec = np.asarray(u, dtype=np.float64).reshape(self.b_mat.shape[1])
        y_vec = np.asarray(y, dtype=np.float64).reshape(self.c_mat.shape[0])
        assert self.x_hat is not None

        def deriv(x: np.ndarray) -> np.ndarray:
            return self.a_mat @ x + self.b_mat @ u_vec + self.gain @ (y_vec - self.c_mat @ x)

        k1 = deriv(self.x_hat)
        k2 = deriv(self.x_hat + 0.5 * dt * k1)
        k3 = deriv(self.x_hat + 0.5 * dt * k2)
        k4 = deriv(self.x_hat + dt * k3)
        self.x_hat = self.x_hat + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        return self.x_hat.copy()


class KalmanFilter:
    """Discrete-time linear Kalman filter using Joseph-form covariance update."""

    def __init__(
        self,
        a_mat: np.ndarray,
        b_mat: np.ndarray | None,
        c_mat: np.ndarray,
        q_cov: np.ndarray,
        r_cov: np.ndarray,
        *,
        x0: np.ndarray | None = None,
        p0: np.ndarray | None = None,
    ) -> None:
        self.a_mat = _as_2d_square(a_mat, "A")
        n = self.a_mat.shape[0]
        if b_mat is None:
            self.b_mat = np.zeros((n, 0), dtype=np.float64)
        else:
            self.b_mat = _as_matrix(b_mat, n, None, "B")
        self.c_mat = _as_matrix(c_mat, None, n, "C")
        p_out = self.c_mat.shape[0]
        self.q_cov = _as_covariance(q_cov, n, "Q")
        self.r_cov = _as_covariance(r_cov, p_out, "R", positive_definite=True)
        self.x = (
            np.zeros(n, dtype=np.float64)
            if x0 is None
            else np.asarray(x0, dtype=np.float64).reshape(n).copy()
        )
        self.p = (
            np.eye(n, dtype=np.float64)
            if p0 is None
            else _as_covariance(p0, n, "P0")
        )
        if self.p.shape[0] != n:
            raise ValueError(f"P0 must have shape ({n}, {n})")
        self._eye_n = np.eye(n, dtype=np.float64)

    def predict(self, u: np.ndarray | float | None = None) -> np.ndarray:
        self.x = self.a_mat @ self.x
        if self.b_mat.shape[1] > 0 and u is not None:
            u_vec = np.asarray(u, dtype=np.float64).reshape(self.b_mat.shape[1])
            self.x = self.x + self.b_mat @ u_vec
        self.p = self.a_mat @ self.p @ self.a_mat.T + self.q_cov
        self.p = _as_covariance(self.p, len(self.x), "predicted covariance")
        return self.x.copy()

    def update(self, y: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
        y_vec = np.asarray(y, dtype=np.float64).reshape(self.c_mat.shape[0])
        innovation = y_vec - self.c_mat @ self.x
        s_cov = self.c_mat @ self.p @ self.c_mat.T + self.r_cov
        s_cov = 0.5 * (s_cov + s_cov.T)
        # K = P C^T S^-1 via solve(S, C P)^T
        k_gain = np.linalg.solve(s_cov, self.c_mat @ self.p).T
        self.x = self.x + k_gain @ innovation
        # Joseph stabilized covariance update: (I - K C) P (I - K C)^T + K R K^T
        ikh = self._eye_n - k_gain @ self.c_mat
        self.p = ikh @ self.p @ ikh.T + k_gain @ self.r_cov @ k_gain.T
        self.p = _as_covariance(self.p, len(self.x), "updated covariance")
        return self.x.copy(), innovation

    def step(
        self, y: np.ndarray | float, u: np.ndarray | float | None = None
    ) -> tuple[np.ndarray, np.ndarray]:
        self.predict(u)
        return self.update(y)


class ExtendedKalmanFilter:
    """Discrete-time Extended Kalman Filter with Joseph covariance update."""

    def __init__(
        self,
        f_func: Callable[[np.ndarray, np.ndarray | None], np.ndarray],
        h_func: Callable[[np.ndarray], np.ndarray],
        state_dim: int,
        meas_dim: int,
        q_cov: np.ndarray,
        r_cov: np.ndarray,
        *,
        f_jac: Callable[[np.ndarray, np.ndarray | None], np.ndarray] | None = None,
        h_jac: Callable[[np.ndarray], np.ndarray] | None = None,
        x0: np.ndarray | None = None,
        p0: np.ndarray | None = None,
        fd_eps: float = 1e-6,
    ) -> None:
        self.f_func = f_func
        self.h_func = h_func
        self.n = int(state_dim)
        self.m = int(meas_dim)
        if self.n < 1 or self.m < 1:
            raise ValueError("state and measurement dimensions must be positive")
        self.f_jac = f_jac
        self.h_jac = h_jac
        self.fd_eps = float(fd_eps)
        if not math.isfinite(self.fd_eps) or self.fd_eps <= 0.0:
            raise ValueError("finite difference epsilon must be positive and finite")
        self.q_cov = _as_covariance(q_cov, self.n, "Q")
        self.r_cov = _as_covariance(r_cov, self.m, "R", positive_definite=True)
        self.x = (
            np.zeros(self.n, dtype=np.float64)
            if x0 is None
            else np.asarray(x0, dtype=np.float64).reshape(self.n).copy()
        )
        self.p = (
            np.eye(self.n, dtype=np.float64)
            if p0 is None
            else _as_covariance(p0, self.n, "P0")
        )
        self._eye_n = np.eye(self.n, dtype=np.float64)

    def _numerical_jac(
        self, fn: Callable[[np.ndarray], np.ndarray], x: np.ndarray, out_dim: int
    ) -> np.ndarray:
        jac = np.zeros((out_dim, self.n), dtype=np.float64)
        for j in range(self.n):
            step = self.fd_eps * max(1.0, abs(float(x[j])))
            dx = np.zeros(self.n, dtype=np.float64)
            dx[j] = step
            f_plus = np.asarray(fn(x + dx), dtype=np.float64).reshape(out_dim)
            f_minus = np.asarray(fn(x - dx), dtype=np.float64).reshape(out_dim)
            jac[:, j] = (f_plus - f_minus) / (2.0 * step)
        return jac

    def predict(self, u: np.ndarray | None = None) -> np.ndarray:
        f_mat = (
            np.asarray(self.f_jac(self.x, u), dtype=np.float64)
            if self.f_jac is not None
            else self._numerical_jac(lambda z: self.f_func(z, u), self.x, self.n)
        )
        self.x = np.asarray(self.f_func(self.x, u), dtype=np.float64).reshape(self.n)
        self.p = f_mat @ self.p @ f_mat.T + self.q_cov
        self.p = _as_covariance(self.p, self.n, "predicted covariance")
        return self.x.copy()

    def update(self, y: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
        y_vec = np.asarray(y, dtype=np.float64).reshape(self.m)
        h_mat = (
            np.asarray(self.h_jac(self.x), dtype=np.float64)
            if self.h_jac is not None
            else self._numerical_jac(self.h_func, self.x, self.m)
        )
        y_pred = np.asarray(self.h_func(self.x), dtype=np.float64).reshape(self.m)
        innovation = y_vec - y_pred
        s_cov = h_mat @ self.p @ h_mat.T + self.r_cov
        s_cov = 0.5 * (s_cov + s_cov.T)
        k_gain = np.linalg.solve(s_cov, h_mat @ self.p).T
        self.x = self.x + k_gain @ innovation
        ikh = self._eye_n - k_gain @ h_mat
        self.p = ikh @ self.p @ ikh.T + k_gain @ self.r_cov @ k_gain.T
        self.p = _as_covariance(self.p, self.n, "updated covariance")
        return self.x.copy(), innovation

    def step(
        self, y: np.ndarray | float, u: np.ndarray | None = None
    ) -> tuple[np.ndarray, np.ndarray]:
        self.predict(u)
        return self.update(y)
