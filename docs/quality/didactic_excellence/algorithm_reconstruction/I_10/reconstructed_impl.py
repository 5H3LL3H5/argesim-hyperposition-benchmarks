"""Blind textbook reconstruction for I_10: Systematic selection and MOL solver."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence


@dataclass(frozen=True)
class MethodSelectionDecision:
    """Output of alg:I_10_selection."""

    spatial_discretization: str
    dae_strategy: str
    hybrid_strategy: str
    time_integrator: str
    stiffness_indicator: float


def select_numerical_pipeline(
    *,
    has_spatial_derivatives: bool = False,
    complex_flow_geometry: bool = False,
    boundary_type: str = "Dirichlet",
    algebraic_index: int = 0,
    has_switching: bool = False,
    h_obs: float = 0.01,
    lambda_max: float = 1.0,
    alpha_diff: float = 0.0,
    dx: float = 1.0,
) -> MethodSelectionDecision:
    """Systematic solver selection according to alg:I_10_selection."""
    if not has_spatial_derivatives:
        spatial = "none"
        stiff_val = abs(h_obs * lambda_max)
    elif complex_flow_geometry:
        spatial = f"LBM_D2Q9({boundary_type})"
        stiff_val = abs(h_obs * lambda_max)
    else:
        spatial = f"MOL_FVM_FD({boundary_type})"
        stiff_val = max(
            abs(h_obs * lambda_max),
            4.0 * alpha_diff * h_obs / (dx * dx) if dx > 0.0 else 0.0,
        )

    if algebraic_index == 0:
        dae = "none"
    elif algebraic_index == 1:
        dae = "IDA_or_Radau"
    else:
        dae = "Index_reduction_or_RATTLE"

    hybrid = "Modes_directed_guards_resets_Zeno_guard" if has_switching else "none"
    integrator = "L_stable_ESDIRK32_Radau_BDF" if stiff_val >= 5.0 else "DP54_or_BS32"

    return MethodSelectionDecision(
        spatial_discretization=spatial,
        dae_strategy=dae,
        hybrid_strategy=hybrid,
        time_integrator=integrator,
        stiffness_indicator=stiff_val,
    )


def solve_1d_heat_mol_theta(
    n_interior: int,
    alpha: float,
    t_end: float,
    n_steps: int,
    u0_interior: Sequence[float],
    *,
    theta: float = 0.5,
) -> tuple[list[float], list[float]]:
    """Solve u_t = alpha * u_xx on (0, 1) with homogeneous Dirichlet BCs via MOL.

    Uses 2nd-order central finite differences in space and theta-method in time
    (theta = 0.5 Crank-Nicolson / theta = 1.0 implicit Euler for L-stability).
    """
    if n_interior < 1 or n_steps < 1 or alpha <= 0.0:
        raise ValueError("Invalid grid or diffusion parameters")
    dx = 1.0 / (n_interior + 1)
    dt = t_end / n_steps
    r = alpha * dt / (dx * dx)
    xs = [(i + 1) * dx for i in range(n_interior)]
    u = [float(v) for v in u0_interior]

    # Tridiagonal Thomas algorithm coefficients for (I - theta * r * L)
    a_sub = -theta * r
    b_diag = 1.0 + 2.0 * theta * r
    c_sup = -theta * r

    for _ in range(n_steps):
        rhs = [0.0] * n_interior
        for i in range(n_interior):
            u_left = u[i - 1] if i > 0 else 0.0
            u_right = u[i + 1] if i + 1 < n_interior else 0.0
            lap = u_left - 2.0 * u[i] + u_right
            rhs[i] = u[i] + (1.0 - theta) * r * lap

        # Thomas elimination
        c_prime = [0.0] * n_interior
        d_prime = [0.0] * n_interior
        c_prime[0] = c_sup / b_diag
        d_prime[0] = rhs[0] / b_diag
        for i in range(1, n_interior):
            denom = b_diag - a_sub * c_prime[i - 1]
            c_prime[i] = (c_sup / denom) if i + 1 < n_interior else 0.0
            d_prime[i] = (rhs[i] - a_sub * d_prime[i - 1]) / denom
        u_next = [0.0] * n_interior
        u_next[-1] = d_prime[-1]
        for i in range(n_interior - 2, -1, -1):
            u_next[i] = d_prime[i] - c_prime[i] * u_next[i + 1]
        u = u_next

    return xs, u


def separate_space_time_errors(
    alpha: float = 0.1,
    t_end: float = 0.5,
) -> dict[str, float]:
    """Demonstrate step 3 of alg:I_10_selection: separate dx and dt error orders."""
    def exact_mode1(x: float, t: float) -> float:
        return math.exp(-alpha * math.pi * math.pi * t) * math.sin(math.pi * x)

    # Spatial convergence with tiny dt
    errs_space = []
    for n_int in (15, 31):
        dx = 1.0 / (n_int + 1)
        xs = [(i + 1) * dx for i in range(n_int)]
        u0 = [math.sin(math.pi * x) for x in xs]
        _, u_num = solve_1d_heat_mol_theta(n_int, alpha, t_end, 4000, u0, theta=0.5)
        errs_space.append(max(abs(u_num[i] - exact_mode1(xs[i], t_end)) for i in range(n_int)))
    space_order = math.log2(errs_space[0] / errs_space[1])

    # Temporal convergence at fixed fine grid against exact semi-discrete MOL solution
    n_fix = 31
    dx_fix = 1.0 / (n_fix + 1)
    xs_fix = [(i + 1) * dx_fix for i in range(n_fix)]
    u0_fix = [math.sin(math.pi * x) for x in xs_fix]
    lam_mol = -4.0 * alpha / (dx_fix * dx_fix) * (math.sin(0.5 * math.pi * dx_fix) ** 2)
    u_mol_exact = [math.exp(lam_mol * t_end) * math.sin(math.pi * x) for x in xs_fix]
    errs_time = []
    for n_steps in (20, 40):
        _, u_num = solve_1d_heat_mol_theta(n_fix, alpha, t_end, n_steps, u0_fix, theta=0.5)
        errs_time.append(max(abs(u_num[i] - u_mol_exact[i]) for i in range(n_fix)))
    time_order = math.log2(errs_time[0] / errs_time[1])

    return {"space_order": space_order, "time_order": time_order}
