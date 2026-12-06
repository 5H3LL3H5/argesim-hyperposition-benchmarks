"""Blind textbook reconstruction for III_5: D2Q9 cavity & Hermite Hankel blending."""

from __future__ import annotations

import math
from typing import Sequence

KCX = (0, 1, 0, -1, 0, 1, -1, -1, 1)
KCY = (0, 0, 1, 0, -1, 1, 1, -1, -1)
KOPP = (0, 3, 4, 1, 2, 7, 8, 5, 6)
KW = (
    4.0 / 9.0,
    1.0 / 9.0,
    1.0 / 9.0,
    1.0 / 9.0,
    1.0 / 9.0,
    1.0 / 36.0,
    1.0 / 36.0,
    1.0 / 36.0,
    1.0 / 36.0,
)


def reynolds_scaling_tau(n_grid: int, reynolds: float, u0: float = 0.1) -> float:
    """Compute BGK relaxation time tau from Reynolds scaling (eq:III_5_reynolds_scaling)."""
    if n_grid < 3 or reynolds <= 0.0 or u0 <= 0.0:
        raise ValueError("Invalid Reynolds scaling parameters")
    return 0.5 + 3.0 * u0 * (n_grid - 1) / reynolds


def hermite_blend_weight(n: int, k1: int = 32768, k2: int = 65536) -> float:
    """Cubic Hermite blend weight w(s) = s^2(3 - 2s) (eq:III_5_hermite_blend)."""
    if k2 <= k1:
        raise ValueError("Require k2 > k1")
    s = max(0.0, min(1.0, (n - k1) / (k2 - k1)))
    return s * s * (3.0 - 2.0 * s)


def blend_velocity_fields(
    u_fine: Sequence[Sequence[float]],
    u_hankel: Sequence[Sequence[float]],
    n_tick: int,
    *,
    k1: int = 32768,
    k2: int = 65536,
) -> list[list[float]]:
    """Smoothly blend fine and Hankel-corrected coarse fields (eq:III_5_hermite_blend)."""
    w = hermite_blend_weight(n_tick, k1=k1, k2=k2)
    one_m = 1.0 - w
    return [
        [one_m * u_fine[y][x] + w * u_hankel[y][x] for x in range(len(u_fine[y]))]
        for y in range(len(u_fine))
    ]


def bilinear_prolongate_coarse_to_fine(
    u_coarse: Sequence[Sequence[float]],
    n_fine: int,
) -> list[list[float]]:
    """Interpolate coarse (Nc x Nc) field to fine (Nf x Nf) grid."""
    n_c = len(u_coarse)
    out = [[0.0] * n_fine for _ in range(n_fine)]
    scale = (n_c - 1) / (n_fine - 1)
    for yf in range(n_fine):
        yc = yf * scale
        y0 = min(n_c - 2, int(math.floor(yc)))
        ty = yc - y0
        for xf in range(n_fine):
            xc = xf * scale
            x0 = min(n_c - 2, int(math.floor(xc)))
            tx = xc - x0
            v00 = u_coarse[y0][x0]
            v10 = u_coarse[y0][x0 + 1]
            v01 = u_coarse[y0 + 1][x0]
            v11 = u_coarse[y0 + 1][x0 + 1]
            out[yf][xf] = (
                (1.0 - ty) * ((1.0 - tx) * v00 + tx * v10)
                + ty * ((1.0 - tx) * v01 + tx * v11)
            )
    return out


def run_d2q9_cavity(
    n_grid: int,
    *,
    reynolds: float = 1000.0,
    u0: float = 0.1,
    n_ticks: int = 20,
) -> tuple[list[list[float]], list[list[float]], float]:
    """Run D2Q9 lid-driven cavity with half-way bounce-back & Ladd lid (alg:III_5_d2q9_hermite)."""
    tau = reynolds_scaling_tau(n_grid, reynolds, u0)
    omega = 1.0 / tau
    nn = n_grid * n_grid
    f = [0.0] * (9 * nn)
    for y in range(n_grid):
        for x in range(n_grid):
            for k in range(9):
                f[k * nn + y * n_grid + x] = KW[k]
    f_next = [0.0] * (9 * nn)

    for _ in range(n_ticks):
        for y in range(n_grid):
            for x in range(n_grid):
                rho = 0.0
                ux = 0.0
                uy = 0.0
                for k in range(9):
                    fk = f[k * nn + y * n_grid + x]
                    rho += fk
                    ux += fk * KCX[k]
                    uy += fk * KCY[k]
                ux /= rho
                uy /= rho
                u2 = ux * ux + uy * uy
                for k in range(9):
                    pos = k * nn + y * n_grid + x
                    cu = KCX[k] * ux + KCY[k] * uy
                    feq = KW[k] * rho * (1.0 + 3.0 * cu + 4.5 * cu * cu - 1.5 * u2)
                    fpost = f[pos] + omega * (feq - f[pos])
                    nx = x + KCX[k]
                    ny = y + KCY[k]
                    if 0 <= nx < n_grid and 0 <= ny < n_grid:
                        f_next[k * nn + ny * n_grid + nx] = fpost
                    else:
                        lid_corr = 6.0 * KW[k] * rho * KCX[k] * u0 if ny == n_grid else 0.0
                        f_next[KOPP[k] * nn + y * n_grid + x] = fpost - lid_corr
        f, f_next = f_next, f

    ux_out = [[0.0] * n_grid for _ in range(n_grid)]
    uy_out = [[0.0] * n_grid for _ in range(n_grid)]
    mass = 0.0
    for y in range(n_grid):
        for x in range(n_grid):
            rho = 0.0
            ux = 0.0
            uy = 0.0
            for k in range(9):
                fk = f[k * nn + y * n_grid + x]
                rho += fk
                ux += fk * KCX[k]
                uy += fk * KCY[k]
            mass += rho
            ux_out[y][x] = ux / rho
            uy_out[y][x] = uy / rho
    return ux_out, uy_out, mass
