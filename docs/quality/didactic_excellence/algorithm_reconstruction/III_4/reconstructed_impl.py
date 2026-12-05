"""Blind textbook reconstruction for III_4: Conservative 2D TVD MOL for C19R."""

from __future__ import annotations

from dataclasses import dataclass
import math


def minmod(r: float) -> float:
    """Minmod TVD flux limiter psi(r) = max(0, min(1, r)) (alg:III_4_tvd_c19r)."""
    return max(0.0, min(1.0, r))


def c19r_positivity_step_limit(
    vx: float,
    dx: float,
    dy: float,
    d_x: float,
    d_y: float,
    lam: float = 0.0,
) -> float:
    """Sufficient positivity CFL-diffusion limit (eq:III_4_positivity)."""
    rate = (2.0 * abs(vx) / dx) + (2.0 * d_x / (dx * dx)) + (2.0 * d_y / (dy * dy)) + lam
    if rate <= 0.0:
        return math.inf
    return 1.0 / rate


def c19r_green_exact(
    x: float,
    y: float,
    t: float,
    *,
    vx: float = 0.864,
    d_x: float = 0.0432,
    d_y: float = 0.0432,
    m_dot: float = 172_800.0,
    eta_b: float = 2.5,
    lam: float = 0.0,
    n_quad: int = 800,
) -> float:
    """Closed-form Green integral solution eq:III_4_green via composite midpoint/Simpson."""
    if t <= 0.0:
        return 0.0
    # Change variable a = u^2 to remove 1/a singularity near a -> 0
    u_max = math.sqrt(t)
    du = u_max / n_quad
    acc = 0.0
    pref = m_dot / (eta_b * 4.0 * math.pi * math.sqrt(d_x * d_y))
    for k in range(n_quad):
        u = (k + 0.5) * du
        a = u * u
        if a <= 1e-18:
            continue
        exponent = (
            -lam * a
            - ((x - vx * a) ** 2) / (4.0 * d_x * a)
            - (y * y) / (4.0 * d_y * a)
        )
        if exponent > -700.0:
            # da = 2*u du -> 2*u / (4*pi*a*sqrt(Dx*Dy)) = 2/(4*pi*u*sqrt(...))
            acc += (2.0 * u / a) * math.exp(exponent) * du
    return pref * acc


@dataclass(frozen=True)
class C19RGridResult:
    """Result of 2D TVD MOL simulation for C19R."""

    xs: list[float]
    ys: list[float]
    c: list[list[float]]  # shape [ny][nx]
    dx: float
    dy: float
    total_mass: float
    min_conc: float
    x_com: float
    sigma_y: float


def simulate_c19r_tvd(
    *,
    x_range: tuple[float, float] = (-2.0, 12.0),
    y_range: tuple[float, float] = (-5.0, 5.0),
    nx: int = 29,
    ny: int = 21,
    t_end_days: float = 10.0,
    vx: float = 0.864,
    d_x: float = 0.0432,
    d_y: float = 0.0432,
    m_dot: float = 172_800.0,
    eta_b: float = 2.5,
    lam: float = 0.0,
    smooth_source: bool = True,
) -> C19RGridResult:
    """Conservative 2D TVD MOL solver with SSP-RK3 time integration (alg:III_4_tvd_c19r)."""
    if nx % 2 == 0 or ny % 2 == 0:
        raise ValueError("Fixed-center grid requires odd (nx, ny)")
    dx = (x_range[1] - x_range[0]) / (nx - 1)
    dy = (y_range[1] - y_range[0]) / (ny - 1)
    xs = [x_range[0] + i * dx for i in range(nx)]
    ys = [y_range[0] + j * dy for j in range(ny)]

    # Locate source cell closest to (0, 0)
    i_src = min(range(nx), key=lambda i: abs(xs[i]))
    j_src = min(range(ny), key=lambda j: abs(ys[j]))
    src_field = [[0.0] * nx for _ in range(ny)]
    base_rate = m_dot / (eta_b * dx * dy)
    if smooth_source and 0 < j_src < ny - 1:
        src_field[j_src - 1][i_src] = 0.25 * base_rate
        src_field[j_src][i_src] = 0.50 * base_rate
        src_field[j_src + 1][i_src] = 0.25 * base_rate
    else:
        src_field[j_src][i_src] = base_rate

    def rhs(c_grid: list[list[float]]) -> list[list[float]]:
        out = [[0.0] * nx for _ in range(ny)]
        inv_dx = 1.0 / dx
        inv_dy = 1.0 / dy
        for j in range(ny):
            row = c_grid[j]
            # X-direction fluxes across internal faces i + 1/2 (i = 0..nx-2)
            fx = [0.0] * (nx + 1)
            for i in range(nx - 1):
                c_im1 = row[i - 1] if i > 0 else row[0]
                c_i = row[i]
                c_ip1 = row[i + 1]
                denom = c_ip1 - c_i
                r_i = (c_i - c_im1) / denom if abs(denom) > 1e-18 else 0.0
                c_face = c_i + 0.5 * minmod(r_i) * denom
                flux_adv = vx * c_face
                flux_disp = -d_x * (c_ip1 - c_i) * inv_dx
                fx[i + 1] = flux_adv + flux_disp
            # Homogeneous Neumann diffusive outflow / zero-inflow boundary
            fx[0] = 0.0
            fx[nx] = vx * row[nx - 1]
            for i in range(nx):
                out[j][i] -= (fx[i + 1] - fx[i]) * inv_dx

        # Y-direction dispersion fluxes across internal faces j + 1/2
        for i in range(nx):
            fy = [0.0] * (ny + 1)
            for j in range(ny - 1):
                fy[j + 1] = -d_y * (c_grid[j + 1][i] - c_grid[j][i]) * inv_dy
            for j in range(ny):
                out[j][i] -= (fy[j + 1] - fy[j]) * inv_dy

        for j in range(ny):
            for i in range(nx):
                out[j][i] += src_field[j][i] - lam * c_grid[j][i]
        return out

    h_max = c19r_positivity_step_limit(vx, dx, dy, d_x, d_y, lam)
    n_steps = max(1, math.ceil(t_end_days / (0.8 * h_max)))
    dt = t_end_days / n_steps

    c = [[0.0] * nx for _ in range(ny)]
    for _ in range(n_steps):
        # 3-stage SSP-RK3 (Shu-Osher)
        k1 = rhs(c)
        c1 = [[c[j][i] + dt * k1[j][i] for i in range(nx)] for j in range(ny)]
        k2 = rhs(c1)
        c2 = [
            [0.75 * c[j][i] + 0.25 * (c1[j][i] + dt * k2[j][i]) for i in range(nx)]
            for j in range(ny)
        ]
        k3 = rhs(c2)
        c = [
            [
                (1.0 / 3.0) * c[j][i] + (2.0 / 3.0) * (c2[j][i] + dt * k3[j][i])
                for i in range(nx)
            ]
            for j in range(ny)
        ]

    mass_sum = 0.0
    x_mom = 0.0
    y2_mom = 0.0
    min_c = math.inf
    cell_vol = eta_b * dx * dy
    for j in range(ny):
        for i in range(nx):
            val = c[j][i]
            min_c = min(min_c, val)
            m_cell = val * cell_vol
            mass_sum += m_cell
            x_mom += xs[i] * m_cell
            y2_mom += (ys[j] ** 2) * m_cell

    x_com = x_mom / mass_sum if mass_sum > 0.0 else 0.0
    sigma_y = math.sqrt(max(0.0, y2_mom / mass_sum)) if mass_sum > 0.0 else 0.0
    return C19RGridResult(
        xs=xs,
        ys=ys,
        c=c,
        dx=dx,
        dy=dy,
        total_mass=mass_sum,
        min_conc=min_c,
        x_com=x_com,
        sigma_y=sigma_y,
    )
