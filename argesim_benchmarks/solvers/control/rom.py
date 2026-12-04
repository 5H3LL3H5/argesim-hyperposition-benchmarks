"""Proper Orthogonal Decomposition (POD) and Galerkin Reduced-Order Models."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class PODBasis:
    """Orthonormal Proper Orthogonal Decomposition basis computed from snapshots."""

    mean: np.ndarray
    modes: np.ndarray
    singular_values: np.ndarray
    energy_cumulative: np.ndarray
    retained_energy: float
    centered: bool

    @property
    def state_dim(self) -> int:
        return int(self.modes.shape[0])

    @property
    def rank(self) -> int:
        return int(self.modes.shape[1])

    def encode(self, states: np.ndarray) -> np.ndarray:
        """Project full-order state vector or snapshot matrix onto reduced space.

        Accepts shape ``(n,)`` or ``(n, m)`` and returns ``(r,)`` or ``(r, m)``.
        """
        arr = np.asarray(states, dtype=np.float64)
        if arr.ndim == 1:
            if arr.shape[0] != self.state_dim:
                raise ValueError(
                    f"expected state length {self.state_dim}, got {arr.shape[0]}"
                )
            return self.modes.T @ (arr - self.mean)
        if arr.ndim == 2 and arr.shape[0] == self.state_dim:
            return self.modes.T @ (arr - self.mean[:, None])
        raise ValueError(
            f"expected shape ({self.state_dim},) or ({self.state_dim}, m), got {arr.shape}"
        )

    def decode(self, reduced: np.ndarray) -> np.ndarray:
        """Reconstruct full-order state vector or snapshot matrix from reduced coords."""
        arr = np.asarray(reduced, dtype=np.float64)
        if arr.ndim == 1:
            if arr.shape[0] != self.rank:
                raise ValueError(f"expected reduced length {self.rank}, got {arr.shape[0]}")
            return self.mean + self.modes @ arr
        if arr.ndim == 2 and arr.shape[0] == self.rank:
            return self.mean[:, None] + self.modes @ arr
        raise ValueError(
            f"expected shape ({self.rank},) or ({self.rank}, m), got {arr.shape}"
        )

    def projection_error(self, snapshots: np.ndarray) -> dict[str, float]:
        """Compute exact projection errors and Eckart-Young-Mirsky tail bound."""
        arr = np.asarray(snapshots, dtype=np.float64)
        if arr.ndim != 2 or arr.shape[0] != self.state_dim:
            raise ValueError(
                f"snapshots must have shape ({self.state_dim}, m), got {arr.shape}"
            )
        reconstructed = self.decode(self.encode(arr))
        diff = arr - reconstructed
        abs_frob = float(np.linalg.norm(diff, ord="fro"))
        ref_frob = float(np.linalg.norm(arr, ord="fro"))
        tail_sq = float(np.sum(self.singular_values[self.rank :] ** 2))
        return {
            "abs_frobenius": abs_frob,
            "rel_frobenius": abs_frob / ref_frob if ref_frob > 0.0 else 0.0,
            "eckart_young_bound": float(np.sqrt(max(tail_sq, 0.0))),
            "max_abs": float(np.max(np.abs(diff))),
        }


def compute_pod(
    snapshots: np.ndarray,
    *,
    energy_threshold: float = 0.999,
    max_modes: int | None = None,
    center: bool = True,
    sample_axis: int = 1,
) -> PODBasis:
    """Compute SVD-based POD basis from a 2D snapshot matrix.

    By default ``snapshots`` has shape ``(state_dim, n_snapshots)`` (``sample_axis=1``).
    """
    arr = np.asarray(snapshots, dtype=np.float64)
    if arr.ndim != 2 or not np.isfinite(arr).all():
        raise ValueError("snapshots must be a finite 2D array")
    if sample_axis == 0:
        arr = arr.T
    elif sample_axis != 1:
        raise ValueError("sample_axis must be 0 or 1")
    n_state, n_snap = arr.shape
    if n_state < 1 or n_snap < 1:
        raise ValueError("snapshots cannot be empty")
    if not (0.0 < energy_threshold <= 1.0):
        raise ValueError("energy_threshold must lie in (0, 1]")
    if max_modes is not None and (
        isinstance(max_modes, bool) or not isinstance(max_modes, int) or max_modes < 1
    ):
        raise ValueError("max_modes must be a positive integer")

    mean = np.mean(arr, axis=1) if center else np.zeros(n_state, dtype=np.float64)
    centered = arr - mean[:, None]
    u_mat, svals, _ = np.linalg.svd(centered, full_matrices=False)
    energies = svals**2
    total_energy = float(np.sum(energies))
    if total_energy <= 0.0:
        cum = np.ones_like(svals)
        rank = 1 if max_modes is None else min(max_modes, len(svals))
    else:
        cum = np.cumsum(energies) / total_energy
        if max_modes is not None:
            rank = min(max_modes, len(svals))
        else:
            hits = np.flatnonzero(cum >= energy_threshold - 1e-15)
            rank = int(hits[0] + 1) if len(hits) > 0 else len(svals)

    modes = u_mat[:, :rank].copy()
    retained = float(cum[rank - 1])
    return PODBasis(
        mean=mean,
        modes=modes,
        singular_values=svals,
        energy_cumulative=cum,
        retained_energy=retained,
        centered=center,
    )


@dataclass(frozen=True)
class ROMSimulationResult:
    """Trajectory produced by integrating a Galerkin Reduced-Order Model."""

    times: np.ndarray
    reduced_states: np.ndarray
    reconstructed_states: np.ndarray
    residual_norms: np.ndarray


class GalerkinROM:
    """Discrete/continuous Galerkin projection ROM for linear/affine ODE/PDE systems.

    Full-order system: ``dx/dt = A x + B u + c``, projected onto ``x = x_ref + Phi z``
    where ``Phi`` has orthonormal columns:
    ``dz/dt = (Phi^T A Phi) z + (Phi^T B) u + Phi^T (A x_ref + c)``.
    """

    def __init__(
        self,
        basis: PODBasis,
        a_full: np.ndarray,
        b_full: np.ndarray | None = None,
        c_full: np.ndarray | None = None,
    ) -> None:
        a_mat = np.asarray(a_full, dtype=np.float64)
        n = basis.state_dim
        if a_mat.shape != (n, n):
            raise ValueError(f"a_full must have shape ({n}, {n}), got {a_mat.shape}")
        if not np.isfinite(a_mat).all():
            raise ValueError("a_full must be finite")

        phi = basis.modes
        self.basis = basis
        self.a_full = a_mat
        self.a_red = phi.T @ a_mat @ phi

        if b_full is None:
            self.b_full = np.zeros((n, 0), dtype=np.float64)
            self.b_red = np.zeros((basis.rank, 0), dtype=np.float64)
        else:
            b_mat = np.asarray(b_full, dtype=np.float64)
            if b_mat.ndim == 1:
                b_mat = b_mat[:, None]
            if b_mat.shape[0] != n:
                raise ValueError(f"b_full must have {n} rows, got {b_mat.shape}")
            self.b_full = b_mat
            self.b_red = phi.T @ b_mat

        if c_full is None:
            self.c_full = np.zeros(n, dtype=np.float64)
        else:
            c_vec = np.asarray(c_full, dtype=np.float64).reshape(-1)
            if c_vec.shape != (n,):
                raise ValueError(f"c_full must have length {n}, got {c_vec.shape}")
            self.c_full = c_vec

        self.c_red = phi.T @ (self.a_full @ basis.mean + self.c_full)

    def rhs(self, z: np.ndarray, u: np.ndarray | None = None) -> np.ndarray:
        dz = self.a_red @ z + self.c_red
        if self.b_red.shape[1] > 0:
            if u is None:
                u_vec = np.zeros(self.b_red.shape[1], dtype=np.float64)
            else:
                u_vec = np.asarray(u, dtype=np.float64).reshape(-1)
                if u_vec.shape[0] != self.b_red.shape[1]:
                    raise ValueError(
                        f"expected control dim {self.b_red.shape[1]}, got {u_vec.shape[0]}"
                    )
            dz = dz + self.b_red @ u_vec
        return dz

    def full_residual(self, z: np.ndarray, u: np.ndarray | None = None) -> np.ndarray:
        """Compute full-order PDE/ODE residual of the Galerkin trajectory."""
        z_vec = np.asarray(z, dtype=np.float64).reshape(-1)
        dz = self.rhs(z_vec, u)
        x_hat = self.basis.decode(z_vec)
        dx_full = self.a_full @ x_hat + self.c_full
        if self.b_full.shape[1] > 0 and u is not None:
            u_vec = np.asarray(u, dtype=np.float64).reshape(-1)
            dx_full = dx_full + self.b_full @ u_vec
        return self.basis.modes @ dz - dx_full

    def step_rk4(
        self, z: np.ndarray, dt: float, u: np.ndarray | None = None
    ) -> np.ndarray:
        if dt <= 0.0 or not np.isfinite(dt):
            raise ValueError("dt must be positive and finite")
        k1 = self.rhs(z, u)
        k2 = self.rhs(z + 0.5 * dt * k1, u)
        k3 = self.rhs(z + 0.5 * dt * k2, u)
        k4 = self.rhs(z + dt * k3, u)
        return z + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

    def simulate(
        self,
        x0: np.ndarray,
        times: np.ndarray,
        u_seq: np.ndarray | None = None,
    ) -> ROMSimulationResult:
        t_arr = np.asarray(times, dtype=np.float64)
        if t_arr.ndim != 1 or len(t_arr) < 2 or not np.all(np.diff(t_arr) > 0.0):
            raise ValueError("times must be strictly increasing 1D array of length >= 2")
        z = self.basis.encode(np.asarray(x0, dtype=np.float64).reshape(-1))
        steps = len(t_arr)
        z_hist = np.zeros((steps, self.basis.rank), dtype=np.float64)
        res_norms = np.zeros(steps, dtype=np.float64)
        z_hist[0] = z
        u0 = None if u_seq is None else np.asarray(u_seq[0], dtype=np.float64)
        res_norms[0] = float(np.linalg.norm(self.full_residual(z, u0)))
        for idx in range(steps - 1):
            dt = float(t_arr[idx + 1] - t_arr[idx])
            u_k = None if u_seq is None else np.asarray(u_seq[idx], dtype=np.float64)
            z = self.step_rk4(z, dt, u_k)
            z_hist[idx + 1] = z
            u_next = (
                None
                if u_seq is None
                else np.asarray(u_seq[min(idx + 1, len(u_seq) - 1)], dtype=np.float64)
            )
            res_norms[idx + 1] = float(np.linalg.norm(self.full_residual(z, u_next)))
        reconstructed = self.basis.decode(z_hist.T).T
        return ROMSimulationResult(
            times=t_arr,
            reduced_states=z_hist,
            reconstructed_states=reconstructed,
            residual_norms=res_norms,
        )


def build_heat_1d_operators(
    n_interior: int,
    *,
    diffusivity: float = 1.0,
    length: float = 1.0,
    boundary_actuation: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(A, B)`` FD discretization matching ``argesim_benchmarks.pde``."""
    if n_interior < 2:
        raise ValueError("n_interior must be >= 2")
    if diffusivity <= 0.0 or length <= 0.0:
        raise ValueError("diffusivity and length must be positive")
    h = float(length) / (n_interior + 1)
    coeff = float(diffusivity) / (h * h)
    diag = np.full(n_interior, -2.0 * coeff, dtype=np.float64)
    off = np.full(n_interior - 1, coeff, dtype=np.float64)
    a_mat = np.diag(diag) + np.diag(off, k=1) + np.diag(off, k=-1)
    if boundary_actuation:
        b_mat = np.zeros((n_interior, 2), dtype=np.float64)
        b_mat[0, 0] = coeff
        b_mat[-1, 1] = coeff
    else:
        b_mat = np.zeros((n_interior, 1), dtype=np.float64)
        b_mat[n_interior // 2, 0] = 1.0
    return a_mat, b_mat


def build_diffusion_2d_operator(
    nx_interior: int,
    ny_interior: int,
    *,
    diffusivity: float = 1.0,
    length: float = 1.0,
) -> np.ndarray:
    """Return 5-point Dirichlet Laplacian matrix on an ``(ny, nx)`` interior grid."""
    if nx_interior < 2 or ny_interior < 2:
        raise ValueError("nx_interior and ny_interior must be >= 2")
    hx = float(length) / (nx_interior + 1)
    hy = float(length) / (ny_interior + 1)
    cx = float(diffusivity) / (hx * hx)
    cy = float(diffusivity) / (hy * hy)
    ax = (
        np.diag(np.full(nx_interior, -2.0 * cx))
        + np.diag(np.full(nx_interior - 1, cx), 1)
        + np.diag(np.full(nx_interior - 1, cx), -1)
    )
    ay = (
        np.diag(np.full(ny_interior, -2.0 * cy))
        + np.diag(np.full(ny_interior - 1, cy), 1)
        + np.diag(np.full(ny_interior - 1, cy), -1)
    )
    return np.kron(np.eye(ny_interior), ax) + np.kron(ay, np.eye(nx_interior))
