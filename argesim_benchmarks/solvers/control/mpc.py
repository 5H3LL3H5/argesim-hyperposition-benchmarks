"""Constrained MPC, Offset-Free MPC, and Neural-Operator Surrogate MPC."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .estimators import (
    KalmanFilter,
    _as_covariance,
    _solve_discrete_are,
    observability_diagnostics,
)


class InfeasibleConstraintsError(ValueError):
    """The hard actuator constraints have no feasible control sequence."""


class SurrogatePredictionError(RuntimeError):
    """A surrogate produced an invalid rollout, objective, or gradient."""


class ProjectionConvergenceError(RuntimeError):
    """The Euclidean projection iteration budget did not reach its tolerance."""


def _expm_pade6(mat: np.ndarray) -> np.ndarray:
    """Compute matrix exponential via scaling-and-squaring with Pade(6, 6)."""
    a = np.asarray(mat, dtype=np.float64)
    n = a.shape[0]
    norm1 = float(np.linalg.norm(a, ord=1))
    theta6 = 0.25
    squarings = max(0, int(np.ceil(np.log2(norm1 / theta6)))) if norm1 > theta6 else 0
    a_s = a / (2.0**squarings)

    # Pade(6, 6) coefficients c_k = (12 - k)! 6! / (12! k! (6 - k)!)
    coeffs = (
        1.0,
        0.5,
        5.0 / 44.0,
        1.0 / 66.0,
        1.0 / 792.0,
        1.0 / 15840.0,
        1.0 / 665280.0,
    )
    eye = np.eye(n, dtype=np.float64)
    a2 = a_s @ a_s
    a4 = a2 @ a2
    a6 = a4 @ a2

    u_even = coeffs[0] * eye + coeffs[2] * a2 + coeffs[4] * a4 + coeffs[6] * a6
    u_odd = a_s @ (coeffs[1] * eye + coeffs[3] * a2 + coeffs[5] * a4)

    n_mat = u_even + u_odd
    d_mat = u_even - u_odd
    r_mat = np.linalg.solve(d_mat, n_mat)
    for _ in range(squarings):
        r_mat = r_mat @ r_mat
    return r_mat


def discretize_zoh(
    a_cont: np.ndarray, b_cont: np.ndarray, dt: float
) -> tuple[np.ndarray, np.ndarray]:
    """Zero-order-hold discretization of continuous ``dx/dt = A x + B u``."""
    if dt <= 0.0 or not np.isfinite(dt):
        raise ValueError("dt must be positive and finite")
    a = np.asarray(a_cont, dtype=np.float64)
    b = np.asarray(b_cont, dtype=np.float64)
    if b.ndim == 1:
        b = b[:, None]
    n, m = b.shape
    if a.shape != (n, n):
        raise ValueError(f"A must have shape ({n}, {n}), got {a.shape}")
    block = np.zeros((n + m, n + m), dtype=np.float64)
    block[:n, :n] = a * dt
    block[:n, n:] = b * dt
    exp_block = _expm_pade6(block)
    return exp_block[:n, :n].copy(), exp_block[:n, n:].copy()


def dlqr(
    a_mat: np.ndarray,
    b_mat: np.ndarray,
    q_mat: np.ndarray,
    r_mat: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Solve infinite-horizon discrete LQR returning ``(K, P, eigs)``."""
    a = np.asarray(a_mat, dtype=np.float64)
    b = np.asarray(b_mat, dtype=np.float64)
    if b.ndim == 1:
        b = b[:, None]
    q = np.asarray(q_mat, dtype=np.float64)
    r = np.asarray(r_mat, dtype=np.float64)
    p, k = _solve_discrete_are(a, b, q, r)
    eigs = np.linalg.eigvals(a - b @ k)
    return k, p, eigs


@dataclass(frozen=True)
class MPCConstraints:
    """Hard actuator box/rate constraints and optional soft output bounds."""

    u_min: np.ndarray | float | None = None
    u_max: np.ndarray | float | None = None
    du_min: np.ndarray | float | None = None
    du_max: np.ndarray | float | None = None
    y_min: np.ndarray | float | None = None
    y_max: np.ndarray | float | None = None
    y_soft_weight: float = 1e4


def _expand_bound(
    val: np.ndarray | float | None, dim: int, default: float
) -> np.ndarray:
    if val is None:
        return np.full(dim, default, dtype=np.float64)
    arr = np.asarray(val, dtype=np.float64)
    if arr.ndim == 0:
        return np.full(dim, float(arr), dtype=np.float64)
    return arr.reshape(dim).copy()


def _project_box_and_rate(
    u_seq: np.ndarray,
    u_prev: np.ndarray,
    u_min: np.ndarray,
    u_max: np.ndarray,
    du_min: np.ndarray,
    du_max: np.ndarray,
    dykstra_iters: int = 80,
    *,
    require_convergence: bool = False,
) -> np.ndarray:
    """Project controls, or return a feasible repair if projection is unfinished.

    ``require_convergence`` disables the feasible-only repair for callers using
    this operation in an optimality residual.
    """
    horizon, _ = u_seq.shape
    if horizon < 1 or not np.isfinite(u_seq).all() or not np.isfinite(u_prev).all():
        raise ValueError("control sequence and previous input must be nonempty and finite")
    for lower, upper in ((u_min, u_max), (du_min, du_max)):
        if np.isnan(lower).any() or np.isnan(upper).any() or np.any(lower > upper):
            raise ValueError("constraint bounds must be ordered and must not contain NaN")
        if np.isposinf(lower).any() or np.isneginf(upper).any():
            raise InfeasibleConstraintsError("hard constraints require a finite input")
    # Reachable intervals are exact for independent scalar box/rate constraints.
    # Checking only the first input misses horizons such as 0 <= u <= 1,
    # du >= 0.6, u_previous = 0, N = 2.
    reachable_lo = np.empty_like(u_seq)
    reachable_hi = np.empty_like(u_seq)
    lo, hi = u_prev.copy(), u_prev.copy()
    for k in range(horizon):
        lo = np.maximum(u_min, lo + du_min)
        hi = np.minimum(u_max, hi + du_max)
        if np.any(lo > hi):
            raise InfeasibleConstraintsError(
                f"hard box/rate constraints are infeasible at horizon index {k}"
            )
        reachable_lo[k], reachable_hi[k] = lo, hi
    # Backward viable intervals prevent a numerical repair at one step from
    # making a later step infeasible. No rate bound is silently relaxed.
    for k in range(horizon - 2, -1, -1):
        reachable_lo[k] = np.maximum(reachable_lo[k], reachable_lo[k + 1] - du_max)
        reachable_hi[k] = np.minimum(reachable_hi[k], reachable_hi[k + 1] - du_min)
    has_rate = np.any(np.isfinite(du_min)) or np.any(np.isfinite(du_max))
    u0_min = np.maximum(u_min, u_prev + du_min)
    u0_max = np.minimum(u_max, u_prev + du_max)

    clipped = np.clip(u_seq, u_min[None, :], u_max[None, :])
    clipped[0] = np.clip(u_seq[0], u0_min, u0_max)
    if not has_rate or horizon == 1:
        return clipped

    diffs0 = np.diff(clipped, axis=0)
    if np.all(diffs0 <= du_max[None, :] + 1e-12) and np.all(
        diffs0 >= du_min[None, :] - 1e-12
    ):
        return clipped

    # Initialize Dykstra from the original unclipped input with zero dual corrections.
    x = u_seq.astype(np.float64, copy=True)
    p0 = np.zeros_like(x)
    p1 = np.zeros_like(x)
    p2 = np.zeros_like(x)

    def proj_pairs(arr: np.ndarray, start: int) -> np.ndarray:
        res = arr.copy()
        n_pairs = (horizon - 1 - start + 1) // 2
        if n_pairs <= 0:
            return res
        end_l = start + 2 * n_pairs
        end_r = start + 1 + 2 * n_pairs
        diff = res[start + 1 : end_r : 2] - res[start:end_l:2]
        over = np.maximum(0.0, diff - du_max)
        under = np.maximum(0.0, du_min - diff)
        shift = 0.5 * (over - under)
        res[start:end_l:2] += shift
        res[start + 1 : end_r : 2] -= shift
        return res

    primal_gap = float("inf")
    dual_change = float("inf")
    for _ in range(dykstra_iters):
        p0_prev = p0.copy()
        p1_prev = p1.copy()
        p2_prev = p2.copy()

        y = np.clip(x + p0, u_min[None, :], u_max[None, :])
        y[0] = np.clip((x + p0)[0], u0_min, u0_max)
        p0 = x + p0 - y

        z = proj_pairs(y + p1, 0)
        p1 = y + p1 - z

        x = proj_pairs(z + p2, 1)
        p2 = z + p2 - x

        dual_change = max(
            float(np.max(np.abs(p0 - p0_prev))),
            float(np.max(np.abs(p1 - p1_prev))),
            float(np.max(np.abs(p2 - p2_prev))),
        )
        primal_gap = max(
            float(np.max(np.abs(y - x))),
            float(np.max(np.abs(z - x))),
        )
        if dual_change <= 1e-9 and primal_gap <= 1e-9:
            break

    diffs_fin = np.diff(x, axis=0)
    box_viol = max(
        float(np.max(np.maximum(0.0, u_min[None, :] - x))),
        float(np.max(np.maximum(0.0, x - u_max[None, :]))),
        float(np.max(np.maximum(0.0, u0_min - x[0]))),
        float(np.max(np.maximum(0.0, x[0] - u0_max))),
    )
    rate_viol = max(
        float(np.max(np.maximum(0.0, du_min[None, :] - diffs_fin))),
        float(np.max(np.maximum(0.0, diffs_fin - du_max[None, :]))),
    )
    if require_convergence:
        if max(primal_gap, dual_change, box_viol, rate_viol) > 1e-9:
            raise ProjectionConvergenceError("box/rate projection iteration budget exhausted")
        return x
    if primal_gap > 1e-10 or box_viol > 1e-10 or rate_viol > 1e-10:
        x[0] = np.clip(x[0], reachable_lo[0], reachable_hi[0])
        for k in range(1, horizon):
            lo = np.maximum(reachable_lo[k], x[k - 1] + du_min)
            hi = np.minimum(reachable_hi[k], x[k - 1] + du_max)
            if np.any(lo > hi + 1e-12):
                raise InfeasibleConstraintsError("hard-constraint repair failed")
            x[k] = np.clip(x[k], lo, hi)
    return x


@dataclass(frozen=True)
class MPCSolution:
    u0: np.ndarray
    u_sequence: np.ndarray
    predicted_states: np.ndarray
    predicted_outputs: np.ndarray
    cost: float
    iterations: int
    converged: bool = False
    optimality_residual: float = float("inf")
    constraint_violation: float = float("inf")
    status: str = "iteration_limit"


class MPCController:
    """Linear receding-horizon MPC with hard box and rate constraints."""

    def __init__(
        self,
        a_mat: np.ndarray,
        b_mat: np.ndarray,
        *,
        c_mat: np.ndarray | None = None,
        horizon: int = 20,
        q_state: np.ndarray | None = None,
        q_output: np.ndarray | None = None,
        r_u: np.ndarray | None = None,
        r_du: np.ndarray | None = None,
        p_terminal: np.ndarray | None = None,
        constraints: MPCConstraints | None = None,
        max_qp_iters: int = 120,
        qp_tol: float = 1e-7,
    ) -> None:
        self.a_mat = np.asarray(a_mat, dtype=np.float64)
        self.b_mat = np.asarray(b_mat, dtype=np.float64)
        if self.b_mat.ndim == 1:
            self.b_mat = self.b_mat[:, None]
        self.n, self.m = self.b_mat.shape
        if self.a_mat.shape != (self.n, self.n):
            raise ValueError("A and B dimensions mismatch")
        self.c_mat = (
            np.eye(self.n, dtype=np.float64)
            if c_mat is None
            else np.asarray(c_mat, dtype=np.float64)
        )
        if self.c_mat.ndim == 1:
            self.c_mat = self.c_mat[None, :]
        if (self.c_mat.ndim != 2 or self.c_mat.shape[1] != self.n
                or not all(np.isfinite(v).all() for v in (self.a_mat, self.b_mat, self.c_mat))):
            raise ValueError("A, B, and C must be finite with compatible dimensions")
        self.p_out = self.c_mat.shape[0]
        if horizon < 1:
            raise ValueError("horizon must be >= 1")
        self.horizon = int(horizon)

        self.q_state = (
            np.zeros((self.n, self.n), dtype=np.float64)
            if q_state is None
            else np.asarray(q_state, dtype=np.float64)
        )
        self.q_output = (
            np.eye(self.p_out, dtype=np.float64)
            if q_output is None
            else np.asarray(q_output, dtype=np.float64)
        )
        self.r_u = (
            1e-2 * np.eye(self.m, dtype=np.float64)
            if r_u is None
            else np.asarray(r_u, dtype=np.float64)
        )
        self.r_du = (
            np.zeros((self.m, self.m), dtype=np.float64)
            if r_du is None
            else np.asarray(r_du, dtype=np.float64)
        )
        self.q_state = _as_covariance(self.q_state, self.n, "state weight")
        self.q_output = _as_covariance(self.q_output, self.p_out, "output weight")
        self.r_u = _as_covariance(self.r_u, self.m, "input weight")
        self.r_du = _as_covariance(self.r_du, self.m, "input-rate weight")
        q_eff = self.q_state + self.c_mat.T @ self.q_output @ self.c_mat
        if p_terminal is None:
            _, p_dare, _ = dlqr(self.a_mat, self.b_mat, q_eff, self.r_u + 1e-9 * np.eye(self.m))
            self.p_terminal = p_dare
        else:
            self.p_terminal = _as_covariance(p_terminal, self.n, "terminal weight")

        self.constraints = constraints or MPCConstraints()
        self.u_min = _expand_bound(self.constraints.u_min, self.m, -np.inf)
        self.u_max = _expand_bound(self.constraints.u_max, self.m, np.inf)
        self.du_min = _expand_bound(self.constraints.du_min, self.m, -np.inf)
        self.du_max = _expand_bound(self.constraints.du_max, self.m, np.inf)
        self.y_min = _expand_bound(self.constraints.y_min, self.p_out, -np.inf)
        self.y_max = _expand_bound(self.constraints.y_max, self.p_out, np.inf)
        if (not np.isfinite(self.constraints.y_soft_weight) or self.constraints.y_soft_weight < 0.0
                or np.isnan(self.y_min).any() or np.isnan(self.y_max).any()
                or np.any(self.y_min > self.y_max)):
            raise ValueError("soft-output bounds must be ordered and their weight nonnegative")
        self.has_soft_y = bool(
            np.any(np.isfinite(self.y_min)) or np.any(np.isfinite(self.y_max))
        )
        self.max_qp_iters = int(max_qp_iters)
        self.qp_tol = float(qp_tol)
        if self.max_qp_iters < 1 or not np.isfinite(self.qp_tol) or self.qp_tol <= 0.0:
            raise ValueError("QP iteration budget and tolerance must be positive")

        self._build_condensed_matrices(q_eff)
        self._warm_u = np.zeros((self.horizon, self.m), dtype=np.float64)

    def _build_condensed_matrices(self, q_eff: np.ndarray) -> None:
        n, m, h = self.n, self.m, self.horizon
        # X_stack = [x_1; ...; x_N] = Phi * x_0 + Gamma * U + Gamma_c * c_aff
        phi = np.zeros((h * n, n), dtype=np.float64)
        gamma = np.zeros((h * n, h * m), dtype=np.float64)
        gamma_c = np.zeros((h * n, n), dtype=np.float64)

        a_pow = np.eye(n, dtype=np.float64)
        for k in range(h):
            a_pow = a_pow @ self.a_mat
            phi[k * n : (k + 1) * n, :] = a_pow
            if k == 0:
                gamma_c[0:n, :] = np.eye(n, dtype=np.float64)
            else:
                gamma_c[k * n : (k + 1) * n, :] = (
                    self.a_mat @ gamma_c[(k - 1) * n : k * n, :] + np.eye(n, dtype=np.float64)
                )
            for j in range(k + 1):
                power_idx = k - j
                a_kj = np.linalg.matrix_power(self.a_mat, power_idx)
                gamma[k * n : (k + 1) * n, j * m : (j + 1) * m] = a_kj @ self.b_mat

        q_blocks = [q_eff for _ in range(h - 1)] + [self.p_terminal]
        q_bar = np.zeros((h * n, h * n), dtype=np.float64)
        for k, q_blk in enumerate(q_blocks):
            q_bar[k * n : (k + 1) * n, k * n : (k + 1) * n] = q_blk

        r_bar = np.kron(np.eye(h, dtype=np.float64), self.r_u)
        # Difference matrix D for du_k = u_k - u_{k-1}
        d_mat = np.zeros((h * m, h * m), dtype=np.float64)
        for k in range(h):
            d_mat[k * m : (k + 1) * m, k * m : (k + 1) * m] = np.eye(m, dtype=np.float64)
            if k > 0:
                d_mat[k * m : (k + 1) * m, (k - 1) * m : k * m] = -np.eye(
                    m, dtype=np.float64
                )
        r_du_bar = np.kron(np.eye(h, dtype=np.float64), self.r_du)
        h_mat = gamma.T @ q_bar @ gamma + r_bar + d_mat.T @ r_du_bar @ d_mat
        h_mat = 0.5 * (h_mat + h_mat.T)

        self._phi = phi
        self._gamma = gamma
        self._gamma_c = gamma_c
        self._q_bar = q_bar
        self._d_mat = d_mat
        self._r_du_bar = r_du_bar
        self._h_mat = h_mat
        self._lipschitz = max(1e-8, float(np.linalg.eigvalsh(h_mat)[-1]))
        self._c_bar = np.kron(np.eye(h, dtype=np.float64), self.c_mat)

    def reset(self) -> None:
        self._warm_u.fill(0.0)

    def solve(
        self,
        x0: np.ndarray,
        *,
        x_ref: np.ndarray | None = None,
        u_ref: np.ndarray | None = None,
        u_prev: np.ndarray | float | None = None,
        c_aff: np.ndarray | None = None,
        y_offset: np.ndarray | None = None,
        require_convergence: bool = False,
    ) -> MPCSolution:
        """Compute a feasible MPC candidate and report its numerical status.

        The iteration budget may expire before optimality. Callers requiring an
        optimal solution can set ``require_convergence=True``; other callers must
        inspect ``converged``/``status`` before treating the candidate as optimal.
        """
        x0_vec = np.asarray(x0, dtype=np.float64).reshape(self.n)
        h, n, m = self.horizon, self.n, self.m
        if x_ref is None:
            x_ref_stack = np.zeros(h * n, dtype=np.float64)
        else:
            xr = np.asarray(x_ref, dtype=np.float64)
            if xr.ndim == 1:
                x_ref_stack = np.tile(xr.reshape(n), h)
            else:
                x_ref_stack = xr.reshape(h * n)

        if u_ref is None:
            u_ref_stack = np.zeros(h * m, dtype=np.float64)
        else:
            ur = np.asarray(u_ref, dtype=np.float64)
            if ur.ndim == 1:
                u_ref_stack = np.tile(ur.reshape(m), h)
            else:
                u_ref_stack = ur.reshape(h * m)

        u_prev_vec = (
            np.zeros(m, dtype=np.float64)
            if u_prev is None
            else np.asarray(u_prev, dtype=np.float64).reshape(m)
        )
        c_vec = (
            np.zeros(n, dtype=np.float64)
            if c_aff is None
            else np.asarray(c_aff, dtype=np.float64).reshape(n)
        )
        if y_offset is None:
            y_offset_stack = np.zeros(h * self.p_out, dtype=np.float64)
        else:
            yo = np.asarray(y_offset, dtype=np.float64)
            if yo.ndim == 1:
                y_offset_stack = np.tile(yo.reshape(self.p_out), h)
            else:
                y_offset_stack = yo.reshape(h * self.p_out)

        if not all(np.isfinite(v).all() for v in (
            x0_vec, x_ref_stack, u_ref_stack, u_prev_vec, c_vec, y_offset_stack
        )):
            raise ValueError("MPC states, references, offsets, and previous input must be finite")

        x_free = self._phi @ x0_vec + self._gamma_c @ c_vec - x_ref_stack
        r_bar_uref = np.kron(np.eye(h), self.r_u) @ u_ref_stack
        du_offset = np.zeros(h * m, dtype=np.float64)
        du_offset[:m] = u_prev_vec
        g_vec = (
            self._gamma.T @ self._q_bar @ x_free
            - r_bar_uref
            - self._d_mat.T @ self._r_du_bar @ du_offset
        )

        # Shift warm start
        u_init = np.vstack((self._warm_u[1:], self._warm_u[-1:]))
        u_init = _project_box_and_rate(
            u_init, u_prev_vec, self.u_min, self.u_max, self.du_min, self.du_max
        )
        if not self.has_soft_y:
            # A feasible unconstrained minimizer is already the constrained
            # optimum. This also avoids scale-dependent slow starts when H is
            # ill-conditioned but no actuator constraint is active.
            try:
                free_u = np.linalg.solve(self._h_mat, -g_vec).reshape(h, m)
                free_projected = _project_box_and_rate(
                    free_u, u_prev_vec, self.u_min, self.u_max, self.du_min, self.du_max
                )
                if np.allclose(free_projected, free_u, rtol=0.0, atol=1e-10):
                    u_init = free_u
            except np.linalg.LinAlgError:
                pass
        y_vec = u_init.reshape(-1).copy()
        u_curr = y_vec.copy()
        t_fista = 1.0
        step = 1.0 / self._lipschitz
        y_min_stack = np.tile(self.y_min, h)
        y_max_stack = np.tile(self.y_max, h)

        has_hard_u = bool(
            np.any(np.isfinite(self.u_min))
            or np.any(np.isfinite(self.u_max))
            or np.any(np.isfinite(self.du_min))
            or np.any(np.isfinite(self.du_max))
        )

        def _obj_grad_hess(
            u_vec: np.ndarray, *, need_hess: bool = False
        ) -> tuple[float, np.ndarray, np.ndarray | None]:
            grad_q = self._h_mat @ u_vec + g_vec
            val = float(0.5 * u_vec @ self._h_mat @ u_vec + g_vec @ u_vec)
            hess_q = self._h_mat if need_hess else None
            if self.has_soft_y:
                x_pred = self._phi @ x0_vec + self._gamma @ u_vec + self._gamma_c @ c_vec
                y_pred = self._c_bar @ x_pred + y_offset_stack
                over = y_pred > y_max_stack
                under = y_pred < y_min_stack
                viol_over = np.where(over, y_pred - y_max_stack, 0.0)
                viol_under = np.where(under, y_min_stack - y_pred, 0.0)
                w_y = self.constraints.y_soft_weight
                val += 0.5 * w_y * float(
                    np.sum(viol_over * viol_over) + np.sum(viol_under * viol_under)
                )
                cg = self._c_bar @ self._gamma
                grad_q = grad_q + w_y * (cg.T @ (viol_over - viol_under))
                if need_hess:
                    active = over | under
                    if np.any(active):
                        cg_act = cg[active]
                        hess_q = self._h_mat + w_y * (cg_act.T @ cg_act)
                    else:
                        hess_q = self._h_mat
            return val, grad_q, hess_q

        iters = 0
        if not has_hard_u:
            # Semismooth Newton with Armijo line search: exact on unconstrained + soft-y.
            for iters in range(1, self.max_qp_iters + 1):
                val_c, grad_c, hess_c = _obj_grad_hess(u_curr, need_hess=True)
                if float(np.linalg.norm(grad_c)) <= self.qp_tol * max(
                    1.0, float(np.linalg.norm(u_curr))
                ):
                    break
                assert hess_c is not None
                direction = -np.linalg.solve(hess_c, grad_c)
                alpha_ls = 1.0
                for _ in range(15):
                    u_try = u_curr + alpha_ls * direction
                    val_try, _, _ = _obj_grad_hess(u_try)
                    if val_try <= val_c + 1e-4 * alpha_ls * float(np.dot(grad_c, direction)) + 1e-12:
                        u_curr = u_try
                        break
                    alpha_ls *= 0.5
                else:
                    u_curr = u_curr + alpha_ls * direction
        else:
            for iters in range(1, self.max_qp_iters + 1):
                val_y, grad, _ = _obj_grad_hess(y_vec)
                if self.has_soft_y:
                    # Backtracking line search for piecewise-quadratic soft output penalty.
                    step_try = min(1.0 / self._lipschitz, step * 1.1)
                    u_next = u_curr
                    for _bt in range(25):
                        u_cand = _project_box_and_rate(
                            (y_vec - step_try * grad).reshape(h, m),
                            u_prev_vec,
                            self.u_min,
                            self.u_max,
                            self.du_min,
                            self.du_max,
                            dykstra_iters=25,
                        ).reshape(-1)
                        val_cand, _, _ = _obj_grad_hess(u_cand)
                        du_cand = u_cand - y_vec
                        quad_ub = (
                            val_y
                            + float(np.dot(grad, du_cand))
                            + (0.5 / step_try) * float(np.dot(du_cand, du_cand))
                        )
                        if val_cand <= quad_ub + 1e-10:
                            u_next = u_cand
                            step = step_try
                            break
                        step_try *= 0.5
                    else:
                        u_next = u_cand
                else:
                    u_next = _project_box_and_rate(
                        (y_vec - step * grad).reshape(h, m),
                        u_prev_vec,
                        self.u_min,
                        self.u_max,
                        self.du_min,
                        self.du_max,
                        dykstra_iters=25,
                    ).reshape(-1)
                gradient_mapping = float(np.linalg.norm((y_vec - u_next) / step))
                t_next = 0.5 * (1.0 + np.sqrt(1.0 + 4.0 * t_fista * t_fista))
                # Adaptive restart if gradient and momentum oppose
                if float(np.dot(y_vec - u_next, u_next - u_curr)) > 0.0:
                    t_fista = 1.0
                    y_vec = u_next.copy()
                else:
                    y_vec = u_next + ((t_fista - 1.0) / t_next) * (u_next - u_curr)
                    t_fista = t_next
                u_curr = u_next
                if gradient_mapping <= self.qp_tol * max(1.0, float(np.linalg.norm(u_curr))):
                    break

        u_seq = u_curr.reshape(h, m)
        self._warm_u = u_seq.copy()
        x_stack = (self._phi @ x0_vec + self._gamma @ u_curr + self._gamma_c @ c_vec).reshape(h, n)
        y_stack = (self._c_bar @ x_stack.reshape(-1) + y_offset_stack).reshape(h, self.p_out)
        cost, final_grad, _ = _obj_grad_hess(u_curr)
        if not np.isfinite(cost) or not np.isfinite(final_grad).all():
            raise RuntimeError("MPC objective or gradient became non-finite")
        projection_converged = True
        try:
            projected = _project_box_and_rate(
                (u_curr - final_grad).reshape(h, m), u_prev_vec,
                self.u_min, self.u_max, self.du_min, self.du_max,
                dykstra_iters=200, require_convergence=True,
            ).reshape(-1)
            optimality_residual = float(np.linalg.norm(u_curr - projected, ord=np.inf))
        except ProjectionConvergenceError:
            # A feasible sequential repair is not an orthogonal projection and
            # must never be used to certify a projected-gradient fixed point.
            projection_converged = False
            optimality_residual = float("inf")
        diffs = np.diff(np.vstack((u_prev_vec[None, :], u_seq)), axis=0)
        violation = max(0.0, float(np.max(self.u_min - u_seq)),
                        float(np.max(u_seq - self.u_max)),
                        float(np.max(self.du_min - diffs)),
                        float(np.max(diffs - self.du_max)))
        converged = (optimality_residual <= self.qp_tol * max(1.0, float(np.linalg.norm(u_curr)))
                     and violation <= 1e-9)
        solution = MPCSolution(
            u0=u_seq[0].copy(),
            u_sequence=u_seq,
            predicted_states=x_stack,
            predicted_outputs=y_stack,
            cost=cost,
            iterations=iters,
            converged=converged,
            optimality_residual=optimality_residual,
            constraint_violation=violation,
            status=("converged" if converged else "iteration_limit"
                    if projection_converged else "projection_iteration_limit"),
        )
        if require_convergence and not converged:
            raise RuntimeError(
                f"MPC failed to converge: projected-gradient residual {optimality_residual:.3e}"
            )
        return solution


class OffsetFreeMPC:
    """Disturbance-augmented Offset-Free MPC with Kalman disturbance observer."""

    def __init__(
        self,
        a_mat: np.ndarray,
        b_mat: np.ndarray,
        c_mat: np.ndarray,
        *,
        b_dist: np.ndarray | None = None,
        c_dist: np.ndarray | None = None,
        horizon: int = 20,
        q_state: np.ndarray | None = None,
        q_output: np.ndarray | None = None,
        r_u: np.ndarray | None = None,
        r_du: np.ndarray | None = None,
        constraints: MPCConstraints | None = None,
        q_obs: np.ndarray | None = None,
        r_obs: np.ndarray | None = None,
    ) -> None:
        self.a_mat = np.asarray(a_mat, dtype=np.float64)
        self.b_mat = np.asarray(b_mat, dtype=np.float64)
        if self.b_mat.ndim == 1:
            self.b_mat = self.b_mat[:, None]
        self.c_mat = np.asarray(c_mat, dtype=np.float64)
        if self.c_mat.ndim == 1:
            self.c_mat = self.c_mat[None, :]

        self.n, self.m = self.b_mat.shape
        self.p_out = self.c_mat.shape[0]
        self.b_dist = (
            self.b_mat.copy()
            if b_dist is None
            else np.asarray(b_dist, dtype=np.float64)
        )
        if self.b_dist.ndim == 1:
            self.b_dist = self.b_dist[:, None]
        self.n_d = self.b_dist.shape[1]
        self.c_dist = (
            np.zeros((self.p_out, self.n_d), dtype=np.float64)
            if c_dist is None
            else np.asarray(c_dist, dtype=np.float64)
        )
        if self.c_dist.ndim == 1:
            self.c_dist = self.c_dist[:, None]

        # Augmented model [x; d]
        a_aug = np.block(
            [
                [self.a_mat, self.b_dist],
                [np.zeros((self.n_d, self.n)), np.eye(self.n_d)],
            ]
        )
        b_aug = np.vstack((self.b_mat, np.zeros((self.n_d, self.m))))
        c_aug = np.hstack((self.c_mat, self.c_dist))
        diag = observability_diagnostics(a_aug, c_aug)
        if not diag["is_observable"]:
            raise ValueError(
                "augmented (A_aug, C_aug) is not observable; check (B_dist, C_dist)"
            )

        q_kf = (
            np.diag(np.concatenate((np.full(self.n, 1e-4), np.full(self.n_d, 1e-1))))
            if q_obs is None
            else np.asarray(q_obs, dtype=np.float64)
        )
        r_kf = (
            1e-4 * np.eye(self.p_out, dtype=np.float64)
            if r_obs is None
            else np.asarray(r_obs, dtype=np.float64)
        )
        self.observer = KalmanFilter(a_aug, b_aug, c_aug, q_kf, r_kf)
        self.mpc = MPCController(
            self.a_mat,
            self.b_mat,
            c_mat=self.c_mat,
            horizon=horizon,
            q_state=q_state,
            q_output=q_output,
            r_u=r_u,
            r_du=r_du,
            constraints=constraints,
        )
        self._u_prev = np.zeros(self.m, dtype=np.float64)

    def reset(self, x0: np.ndarray | None = None) -> None:
        self.observer.x.fill(0.0)
        if x0 is not None:
            self.observer.x[: self.n] = np.asarray(x0, dtype=np.float64).reshape(self.n)
        self.observer.p = np.eye(self.n + self.n_d, dtype=np.float64)
        self._u_prev.fill(0.0)
        self.mpc.reset()

    def steady_state_targets(
        self, y_ref: np.ndarray | float, d_hat: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """Validate the unconstrained least-squares stationary target.

        A target outside the actuator box is rejected; this is not a constrained
        target optimizer or a proof that no other stationary allocation exists.
        """
        y_vec = np.asarray(y_ref, dtype=np.float64).reshape(self.p_out)
        lhs = np.block(
            [
                [np.eye(self.n) - self.a_mat, -self.b_mat],
                [self.c_mat, np.zeros((self.p_out, self.m))],
            ]
        )
        rhs = np.concatenate((self.b_dist @ d_hat, y_vec - self.c_dist @ d_hat))
        sol, _, _, _ = np.linalg.lstsq(lhs, rhs, rcond=None)
        x_ss = sol[: self.n]
        u_ss = sol[self.n :]
        if (not np.isfinite(sol).all()
                or np.linalg.norm(lhs @ sol - rhs, ord=np.inf) > 1e-8 * max(1.0, float(np.linalg.norm(rhs, ord=np.inf)))
                or np.any(u_ss < self.mpc.u_min - 1e-10)
                or np.any(u_ss > self.mpc.u_max + 1e-10)):
            raise ValueError(
                "computed steady-state target violates equilibrium or actuator bounds; "
                "constrained target optimization is not implemented"
            )
        return x_ss, u_ss

    def observe_only(
        self,
        y_meas: np.ndarray | float,
        u_applied_next: np.ndarray | float | None = None,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Advance Kalman disturbance observer using applied control and sync ``_u_prev``."""
        self.observer.predict(self._u_prev)
        x_aug, _ = self.observer.update(y_meas)
        if u_applied_next is not None:
            self._u_prev = (
                np.asarray(u_applied_next, dtype=np.float64).reshape(self.m).copy()
            )
        return x_aug[: self.n].copy(), x_aug[self.n :].copy()

    def step(
        self, y_meas: np.ndarray | float, y_ref: float | np.ndarray
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Update observer with ``y_meas``, solve MPC, and return ``(u, x_hat, d_hat)``."""
        self.observer.predict(self._u_prev)
        x_aug, _ = self.observer.update(y_meas)
        x_hat = x_aug[: self.n]
        d_hat = x_aug[self.n :]
        x_ss, u_ss = self.steady_state_targets(y_ref, d_hat)
        sol = self.mpc.solve(
            x_hat,
            x_ref=x_ss,
            u_ref=u_ss,
            u_prev=self._u_prev,
            c_aff=self.b_dist @ d_hat,
            y_offset=self.c_dist @ d_hat,
        )
        self._u_prev = sol.u0.copy()
        return sol.u0, x_hat.copy(), d_hat.copy()


@dataclass(frozen=True)
class SurrogateMPCStep:
    u0: np.ndarray
    used_fallback: bool
    surrogate_error: float


class NeuralOperatorMPC:
    """MPC using a learned surrogate rollout model with residual-guarded fallback."""

    def __init__(
        self,
        rollout_fn: Callable[[np.ndarray, np.ndarray], np.ndarray],
        *,
        state_dim: int,
        input_dim: int,
        horizon: int = 12,
        q_state: np.ndarray | None = None,
        r_u: np.ndarray | None = None,
        constraints: MPCConstraints | None = None,
        fallback_controller: MPCController | OffsetFreeMPC | None = None,
        residual_threshold: float = 0.25,
        opt_iters: int = 12,
        step_size: float = 1.0,
        batch_rollout_fn: Callable[[np.ndarray, np.ndarray], np.ndarray] | None = None,
    ) -> None:
        self.rollout_fn = rollout_fn
        self.batch_rollout_fn = batch_rollout_fn
        self.n = int(state_dim)
        self.m = int(input_dim)
        self.horizon = int(horizon)
        self.q_state = (
            np.eye(self.n, dtype=np.float64)
            if q_state is None
            else np.asarray(q_state, dtype=np.float64)
        )
        self.r_u = (
            1e-2 * np.eye(self.m, dtype=np.float64)
            if r_u is None
            else np.asarray(r_u, dtype=np.float64)
        )
        self.constraints = constraints or MPCConstraints()
        self.u_min = _expand_bound(self.constraints.u_min, self.m, -np.inf)
        self.u_max = _expand_bound(self.constraints.u_max, self.m, np.inf)
        self.du_min = _expand_bound(self.constraints.du_min, self.m, -np.inf)
        self.du_max = _expand_bound(self.constraints.du_max, self.m, np.inf)
        self.fallback_controller = fallback_controller
        self.residual_threshold = float(residual_threshold)
        self.opt_iters = int(opt_iters)
        self.step_size = float(step_size)
        self._warm_u = np.zeros((self.horizon, self.m), dtype=np.float64)
        self._u_prev = np.zeros(self.m, dtype=np.float64)
        self._last_predicted_next: np.ndarray | None = None

    def reset(self) -> None:
        self._warm_u.fill(0.0)
        self._u_prev.fill(0.0)
        self._last_predicted_next = None

    def _objective(
        self, x0: np.ndarray, u_seq: np.ndarray, x_ref: np.ndarray
    ) -> float:
        traj = np.asarray(self.rollout_fn(x0, u_seq), dtype=np.float64)
        if traj.shape != (self.horizon, self.n):
            raise SurrogatePredictionError(
                f"rollout_fn must return shape ({self.horizon}, {self.n}), got {traj.shape}"
            )
        if not np.isfinite(traj).all():
            raise SurrogatePredictionError("surrogate rollout must be finite")
        err = traj - x_ref[None, :]
        state_cost = float(np.sum((err @ self.q_state) * err))
        ctrl_cost = float(np.sum((u_seq @ self.r_u) * u_seq))
        cost = state_cost + ctrl_cost
        if not np.isfinite(cost):
            raise SurrogatePredictionError("surrogate objective must be finite")
        return cost

    def step(
        self,
        x_meas: np.ndarray,
        x_ref: np.ndarray,
        *,
        y_meas_for_fallback: np.ndarray | None = None,
        y_ref_for_fallback: np.ndarray | None = None,
    ) -> SurrogateMPCStep:
        """Use a valid surrogate prediction or select the fallback this tick."""
        if not np.isfinite(x_meas).all() or not np.isfinite(x_ref).all():
            raise ValueError("measured and reference states must be finite")
        try:
            return self._step_impl(
                x_meas, x_ref, y_meas_for_fallback=y_meas_for_fallback,
                y_ref_for_fallback=y_ref_for_fallback,
            )
        except SurrogatePredictionError:
            if self.fallback_controller is None:
                # External wrappers must handle this signal before applying a
                # control. No warm start, previous input, or observer is changed.
                raise
            self._last_predicted_next = np.full(self.n, np.nan)
            return self._step_impl(
                x_meas, x_ref, y_meas_for_fallback=y_meas_for_fallback,
                y_ref_for_fallback=y_ref_for_fallback,
            )

    def _step_impl(
        self,
        x_meas: np.ndarray,
        x_ref: np.ndarray,
        *,
        y_meas_for_fallback: np.ndarray | None = None,
        y_ref_for_fallback: np.ndarray | None = None,
    ) -> SurrogateMPCStep:
        x0 = np.asarray(x_meas, dtype=np.float64).reshape(self.n)
        xr = np.asarray(x_ref, dtype=np.float64).reshape(self.n)

        surr_err = 0.0
        if self._last_predicted_next is not None:
            surr_err = float(np.linalg.norm(x0 - self._last_predicted_next))

        if (
            self.fallback_controller is not None
            and self._last_predicted_next is not None
            and (not np.isfinite(surr_err) or surr_err > self.residual_threshold)
        ):
            if isinstance(self.fallback_controller, OffsetFreeMPC):
                y_m = (
                    (
                        x0
                        if self.fallback_controller.p_out == self.n
                        else self.fallback_controller.c_mat @ x0
                    )
                    if y_meas_for_fallback is None
                    else y_meas_for_fallback
                )
                y_r = (
                    (
                        xr
                        if self.fallback_controller.p_out == self.n
                        else self.fallback_controller.c_mat @ xr
                    )
                    if y_ref_for_fallback is None
                    else y_ref_for_fallback
                )
                self.fallback_controller._u_prev = self._u_prev.copy()
                u_fb, _, _ = self.fallback_controller.step(y_m, y_r)
            else:
                sol = self.fallback_controller.solve(x0, x_ref=xr, u_prev=self._u_prev)
                u_fb = sol.u0
            u_fb = _project_box_and_rate(
                u_fb[None, :],
                self._u_prev,
                self.u_min,
                self.u_max,
                self.du_min,
                self.du_max,
            )[0]
            self._u_prev = u_fb.copy()
            if isinstance(self.fallback_controller, OffsetFreeMPC):
                self.fallback_controller._u_prev = u_fb.copy()
            return SurrogateMPCStep(u0=u_fb, used_fallback=True, surrogate_error=surr_err)

        u_seq = np.vstack((self._warm_u[1:], self._warm_u[-1:]))
        u_seq = _project_box_and_rate(
            u_seq, self._u_prev, self.u_min, self.u_max, self.du_min, self.du_max
        )
        eps = 1e-4
        prev_u = None
        prev_grad = None
        for _ in range(self.opt_iters):
            if self.batch_rollout_fn is not None:
                n_vars = self.horizon * self.m
                u_flat = u_seq.reshape(-1)
                batch_u = np.repeat(u_flat[None, :], n_vars + 1, axis=0)
                for idx in range(n_vars):
                    batch_u[idx + 1, idx] += eps
                trajs = np.asarray(
                    self.batch_rollout_fn(x0, batch_u.reshape(n_vars + 1, self.horizon, self.m)),
                    dtype=np.float64,
                )
                if (trajs.shape != (n_vars + 1, self.horizon, self.n)
                        or not np.isfinite(trajs).all()):
                    raise SurrogatePredictionError("batch surrogate rollout has invalid shape or values")
                errs = trajs - xr[None, None, :]
                s_costs = np.einsum("bhni,ij,bhnj->b", errs[..., None, :], self.q_state, errs[..., None, :]) if False else np.sum(
                    (errs @ self.q_state) * errs, axis=(1, 2)
                )
                u_b = batch_u.reshape(n_vars + 1, self.horizon, self.m)
                c_costs = np.sum((u_b @ self.r_u) * u_b, axis=(1, 2))
                costs = s_costs + c_costs
                if not np.isfinite(costs).all():
                    raise SurrogatePredictionError("batch surrogate costs must be finite")
                j0 = float(costs[0])
                grad = ((costs[1:] - j0) / eps).reshape(self.horizon, self.m)
            else:
                grad = np.zeros_like(u_seq)
                j0 = self._objective(x0, u_seq, xr)
                for k in range(self.horizon):
                    for j in range(self.m):
                        u_pert = u_seq.copy()
                        u_pert[k, j] += eps
                        grad[k, j] = (self._objective(x0, u_pert, xr) - j0) / eps
            grad_norm = float(np.linalg.norm(grad))
            if not np.isfinite(grad_norm):
                raise SurrogatePredictionError("surrogate gradient must be finite")
            if grad_norm <= 1e-12:
                break
            if prev_u is not None and prev_grad is not None:
                du = (u_seq - prev_u).reshape(-1)
                dg = (grad - prev_grad).reshape(-1)
                denom = float(np.dot(du, dg))
                alpha_bb = (
                    float(np.dot(du, du)) / denom
                    if denom > 1e-12
                    else self.step_size / max(1.0, grad_norm)
                )
            else:
                alpha_bb = self.step_size / max(1.0, grad_norm)

            prev_u = u_seq.copy()
            prev_grad = grad.copy()
            # Backtracking line search along projected Barzilai-Borwein step
            step_try = min(max(alpha_bb, 1e-5), 100.0)
            accepted = False
            for _bt in range(5):
                u_cand = _project_box_and_rate(
                    u_seq - step_try * grad,
                    self._u_prev,
                    self.u_min,
                    self.u_max,
                    self.du_min,
                    self.du_max,
                )
                if self._objective(x0, u_cand, xr) <= j0 + 1e-12:
                    u_seq = u_cand
                    accepted = True
                    break
                step_try *= 0.3
            if not accepted:
                break

        pred_traj = np.asarray(self.rollout_fn(x0, u_seq), dtype=np.float64)
        if (pred_traj.shape != (self.horizon, self.n)
                or not np.isfinite(pred_traj).all() or not np.isfinite(u_seq).all()):
            raise SurrogatePredictionError("final surrogate rollout and control must be finite")
        self._warm_u = u_seq.copy()
        u0 = u_seq[0].copy()
        self._u_prev = u0.copy()
        if isinstance(self.fallback_controller, OffsetFreeMPC):
            y_m = (
                (
                    x0
                    if self.fallback_controller.p_out == self.n
                    else self.fallback_controller.c_mat @ x0
                )
                if y_meas_for_fallback is None
                else y_meas_for_fallback
            )
            self.fallback_controller.observe_only(y_m, u0)
        self._last_predicted_next = pred_traj[0].copy()
        return SurrogateMPCStep(u0=u0, used_fallback=False, surrogate_error=surr_err)
