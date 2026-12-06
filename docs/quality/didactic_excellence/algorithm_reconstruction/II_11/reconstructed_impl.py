"""Blind textbook reconstruction for II_11: D2Q9-BGK LBM with push-streaming."""

from __future__ import annotations

import math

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


def idx_aos(x: int, y: int, k: int, n_x: int) -> int:
    """AoS indexing (eq:II_12_idx_aos)."""
    return (y * n_x + x) * 9 + k


def idx_soa(x: int, y: int, k: int, n_x: int, n_y: int) -> int:
    """SoA indexing (eq:II_12_idx_soa)."""
    return k * (n_x * n_y) + (y * n_x + x)


def init_d2q9_rest(n: int, *, rho0: float = 1.0, layout: str = "SoA") -> list[float]:
    """Initialize N x N D2Q9 field at rest (u = 0, f_k = rho0 * w_k)."""
    if layout not in {"AoS", "SoA"}:
        raise ValueError("layout must be 'AoS' or 'SoA'")
    f = [0.0] * (n * n * 9)
    for y in range(n):
        for x in range(n):
            for k in range(9):
                pos = idx_aos(x, y, k, n) if layout == "AoS" else idx_soa(x, y, k, n, n)
                f[pos] = rho0 * KW[k]
    return f


def d2q9_step(
    f: list[float],
    f_next: list[float],
    n: int,
    omega: float,
    u_lid: float,
    *,
    layout: str = "SoA",
) -> tuple[list[float], list[float]]:
    """Single D2Q9-BGK push-streaming step with half-way bounce-back + Ladd lid (alg:II_11_d2q9_step)."""
    is_aos = layout == "AoS"
    nn = n * n
    for y in range(n):
        for x in range(n):
            rho = 0.0
            ux = 0.0
            uy = 0.0
            for k in range(9):
                pos = (y * n + x) * 9 + k if is_aos else k * nn + (y * n + x)
                fk = f[pos]
                rho += fk
                ux += fk * KCX[k]
                uy += fk * KCY[k]
            inv_rho = 1.0 / rho
            ux *= inv_rho
            uy *= inv_rho
            u2 = ux * ux + uy * uy

            for k in range(9):
                pos = (y * n + x) * 9 + k if is_aos else k * nn + (y * n + x)
                cu = KCX[k] * ux + KCY[k] * uy
                feq = KW[k] * rho * (1.0 + 3.0 * cu + 4.5 * cu * cu - 1.5 * u2)
                fpost = f[pos] + omega * (feq - f[pos])
                nx = x + KCX[k]
                ny = y + KCY[k]
                if 0 <= nx < n and 0 <= ny < n:
                    dst = (ny * n + nx) * 9 + k if is_aos else k * nn + (ny * n + nx)
                    f_next[dst] = fpost
                else:
                    lid_corr = 6.0 * KW[k] * rho * KCX[k] * u_lid if ny == n else 0.0
                    opp = KOPP[k]
                    dst = (y * n + x) * 9 + opp if is_aos else opp * nn + (y * n + x)
                    f_next[dst] = fpost - lid_corr
    return f_next, f


def total_mass(f: list[float]) -> float:
    """Total fluid mass sum_{x,y,k} f."""
    return math.fsum(f)


def chapman_enskog_viscosity(tau_l: float) -> float:
    """Kinematic lattice viscosity nu_L = (tau_L - 0.5) / 3 (eq:II_11_chapman_nu)."""
    return (tau_l - 0.5) / 3.0


def macroscopic_fields(
    f: list[float], n: int, *, layout: str = "SoA"
) -> tuple[list[list[float]], list[list[float]], list[list[float]]]:
    """Extract rho, ux, uy grids."""
    is_aos = layout == "AoS"
    nn = n * n
    rho_g = [[0.0] * n for _ in range(n)]
    ux_g = [[0.0] * n for _ in range(n)]
    uy_g = [[0.0] * n for _ in range(n)]
    for y in range(n):
        for x in range(n):
            rho = 0.0
            ux = 0.0
            uy = 0.0
            for k in range(9):
                pos = (y * n + x) * 9 + k if is_aos else k * nn + (y * n + x)
                fk = f[pos]
                rho += fk
                ux += fk * KCX[k]
                uy += fk * KCY[k]
            rho_g[y][x] = rho
            ux_g[y][x] = ux / rho
            uy_g[y][x] = uy / rho
    return rho_g, ux_g, uy_g
