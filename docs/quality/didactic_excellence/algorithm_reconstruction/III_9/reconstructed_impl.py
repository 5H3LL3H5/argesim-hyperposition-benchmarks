"""Blind textbook reconstruction for III_9: Hybrid OOD-guarded solver & UQ."""

from __future__ import annotations

import cmath
from dataclasses import dataclass
import math
from typing import Callable, Sequence


def compute_rms_and_hf(x: Sequence[float], k_cut: int = 2) -> tuple[float, float]:
    """Compute RMS amplitude and high-frequency spectral energy fraction HF(x)."""
    n = len(x)
    if n == 0:
        raise ValueError("Empty input vector")
    rms = math.sqrt(sum(v * v for v in x) / n)
    # Discrete Fourier power spectrum
    total_power = 0.0
    hf_power = 0.0
    for k in range(n):
        c_val = sum(x[j] * cmath.exp(-2j * math.pi * k * j / n) for j in range(n))
        p_k = (c_val.real * c_val.real) + (c_val.imag * c_val.imag)
        total_power += p_k
        k_freq = min(k, n - k)
        if k_freq > k_cut:
            hf_power += p_k
    hf = hf_power / total_power if total_power > 0.0 else 0.0
    return rms, hf


def ood_score(
    x: Sequence[float],
    *,
    e_train_mean: float,
    hf_train_mean: float,
    k_cut: int = 2,
) -> float:
    """Spectral-energetic OOD score eq:III_9_ood_score."""
    rms, hf = compute_rms_and_hf(x, k_cut=k_cut)
    return abs(rms - e_train_mean) / max(e_train_mean, 1e-6) + 4.0 * abs(hf - hf_train_mean)


def blend_weight(score: float, tau1: float, tau2: float) -> float:
    """Smooth-then-hard-cutoff blend weight alpha(s) (eq:III_9_blend)."""
    if not math.isfinite(score) or tau1 <= 0.0 or tau2 <= tau1:
        return 0.0
    if score <= tau1:
        return 1.0
    if score <= tau2:
        return math.exp(-(((score - tau1) / tau1) ** 2))
    return 0.0


def conformal_quantile(
    cal_residuals: Sequence[float],
    cal_scales: Sequence[float],
    alpha: float = 0.1,
) -> float:
    """Finite-sample conformal quantile q_alpha (satz:III_9_conformal)."""
    n = len(cal_residuals)
    if len(cal_scales) != n or n == 0 or not (0.0 < alpha < 1.0):
        raise ValueError("Invalid calibration set or alpha")
    scores = sorted(abs(r) / max(s, 1e-12) for r, s in zip(cal_residuals, cal_scales))
    rank = min(n, math.ceil((n + 1) * (1.0 - alpha)))
    return scores[rank - 1]


def _solve_dense(mat: list[list[float]], rhs: list[float]) -> list[float]:
    n = len(rhs)
    a = [row[:] for row in mat]
    b = rhs[:]
    for k in range(n):
        piv = max(range(k, n), key=lambda r: abs(a[r][k]))
        if abs(a[piv][k]) <= 1e-13:
            raise ZeroDivisionError("Singular system in projection")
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


def weighted_affine_projection(
    u_tilde: Sequence[float],
    a_mat: Sequence[Sequence[float]],
    d_vec: Sequence[float],
    m_diag: Sequence[float] | None = None,
) -> list[float]:
    """Weighted KKT affine constraint projection eq:III_9_lagrange_proj (M diagonal SPD)."""
    n = len(u_tilde)
    m_rows = len(a_mat)
    inv_m = [1.0 / float(v) for v in m_diag] if m_diag is not None else [1.0] * n
    # Form S = A M^{-1} A^T and r = A u_tilde - d
    s_mat = [[0.0] * m_rows for _ in range(m_rows)]
    for i in range(m_rows):
        for j in range(m_rows):
            s_mat[i][j] = sum(a_mat[i][k] * inv_m[k] * a_mat[j][k] for k in range(n))
    res = [sum(a_mat[i][k] * u_tilde[k] for k in range(n)) - d_vec[i] for i in range(m_rows)]
    lam = _solve_dense(s_mat, res)
    # u* = u_tilde - M^{-1} A^T lam
    return [
        u_tilde[k] - inv_m[k] * sum(a_mat[i][k] * lam[i] for i in range(m_rows))
        for k in range(n)
    ]


@dataclass(frozen=True)
class HybridSolveOutput:
    """Output of alg:III_9_hybrid."""

    u_final: list[float]
    ood_score: float
    alpha_blend: float
    used_hard_fallback: bool
    conformal_band_radius: float


def hybrid_guarded_solve(
    x: Sequence[float],
    *,
    g_phys: Callable[[Sequence[float]], Sequence[float]],
    r_theta: Callable[[Sequence[float]], Sequence[float]],
    g_fb: Callable[[Sequence[float]], Sequence[float]],
    e_train_mean: float,
    hf_train_mean: float,
    tau1: float,
    tau2: float,
    gamma_res: float = 1.0,
    conformal_q: float = 1.0,
    sigma_hat: float = 0.01,
    b_tol: float = math.inf,
    a_constraint: Sequence[Sequence[float]] | None = None,
    d_constraint: Sequence[float] | None = None,
    residual_norm_fn: Callable[[Sequence[float], Sequence[float]], float] | None = None,
    k_cut: int = 2,
) -> HybridSolveOutput:
    """Error-guarded hybrid solver with OOD monitor, projection, and UQ (alg:III_9_hybrid)."""
    score = ood_score(
        x, e_train_mean=e_train_mean, hf_train_mean=hf_train_mean, k_cut=k_cut
    )
    alpha = blend_weight(score, tau1, tau2)
    band = conformal_q * sigma_hat

    if alpha == 0.0:
        u_fb = [float(v) for v in g_fb(x)]
        return HybridSolveOutput(u_fb, score, 0.0, True, band)

    u_p = [float(v) for v in g_phys(x)]
    r_p = [float(v) for v in r_theta(x)]
    u_hyb = [u_p[i] + gamma_res * r_p[i] for i in range(len(u_p))]

    # Hard finite guard avoiding IEEE-754 0 * NaN == NaN
    if not all(math.isfinite(v) for v in u_hyb) or not math.isfinite(alpha):
        u_fb = [float(v) for v in g_fb(x)]
        return HybridSolveOutput(u_fb, score, 0.0, True, band)

    if alpha < 1.0:
        u_fb = [float(v) for v in g_fb(x)]
        u_blend = [alpha * u_hyb[i] + (1.0 - alpha) * u_fb[i] for i in range(len(u_hyb))]
    else:
        u_blend = u_hyb

    if a_constraint is not None and d_constraint is not None:
        u_proj = weighted_affine_projection(u_blend, a_constraint, d_constraint)
    else:
        u_proj = u_blend

    if residual_norm_fn is not None and residual_norm_fn(x, u_proj) > b_tol:
        u_fb = [float(v) for v in g_fb(x)]
        return HybridSolveOutput(u_fb, score, 0.0, True, band)

    return HybridSolveOutput(u_proj, score, alpha, False, band)
