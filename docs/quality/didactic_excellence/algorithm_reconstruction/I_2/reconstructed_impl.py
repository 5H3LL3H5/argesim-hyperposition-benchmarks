"""Blind textbook reconstruction for I_2: Systematic balance modeling."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable


@dataclass(frozen=True)
class ModelStructureReport:
    """Result of the 6-step systematic balance modeling check (alg:I_2_modellierung)."""

    formulation: str
    equilibrium_residual_inf: float
    is_consistent: bool
    unit_contract_ok: bool


def evaluate_general_balance(
    flow_in: float,
    flow_out: float,
    source_term: float = 0.0,
) -> float:
    """Evaluate dB/dt = B_dot_in - B_dot_out + Sigma_B (eq:I_2_allg_bilanz)."""
    return flow_in - flow_out + source_term


def spring_mass_damper_rhs(
    m: float,
    c: float,
    k: float,
) -> Callable[[float, tuple[float, float]], tuple[float, float]]:
    """Construct LB-01 spring-mass-damper RHS from momentum & force balances."""
    if m <= 0.0 or c < 0.0 or k < 0.0:
        raise ValueError("Require m > 0, c >= 0, k >= 0")

    def rhs(_t: float, y: tuple[float, float]) -> tuple[float, float]:
        q, v = y
        return (v, (-k * q - c * v) / m)

    return rhs


def spring_mass_damper_energy(
    m: float,
    k: float,
    y: tuple[float, float],
) -> float:
    """Total mechanical energy E = 0.5 * m * v^2 + 0.5 * k * q^2."""
    q, v = y
    return 0.5 * m * v * v + 0.5 * k * q * q


def rc_dae_residual(
    u_src: float,
    r_res: float,
    c_cap: float,
    state: tuple[float, float],
    state_dot: tuple[float, float],
) -> tuple[float, float]:
    """DAE residual F(t, y, y_dot) = (C * u_dot - i, u + R * i - U_src) = 0."""
    u_cap, i_curr = state
    u_dot, _ = state_dot
    return (c_cap * u_dot - i_curr, u_cap + r_res * i_curr - u_src)


def rc_consistent_initial_state(
    u0: float,
    u_src0: float,
    r_res: float,
    c_cap: float,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Enforce algebraic consistency at start: i(0) = (U_src(0) - u(0)) / R."""
    if r_res <= 0.0 or c_cap <= 0.0:
        raise ValueError("Require R > 0 and C > 0")
    i0 = (u_src0 - u0) / r_res
    u_dot0 = i0 / c_cap
    return (u0, i0), (u_dot0, 0.0)


def rc_switching_current_jump(u_src_minus: float, u_src_plus: float, r_res: float) -> float:
    """Compute instantaneous current jump (eq:I_2_rc_stromsprung): (U+ - U-)/R."""
    if r_res <= 0.0:
        raise ValueError("Resistance must be positive")
    return (u_src_plus - u_src_minus) / r_res


def c01_isomer_rhs(
    k_rate: float,
    gamma_loss: float,
    inflow_a: float = 0.0,
) -> Callable[[float, tuple[float, float]], tuple[float, float]]:
    """Construct LB-03 / ARGESIM C01 chemical isomer reaction RHS."""
    if k_rate < 0.0 or gamma_loss < 0.0:
        raise ValueError("Reaction rates must be non-negative")

    def rhs(_t: float, y: tuple[float, float]) -> tuple[float, float]:
        a, b = y
        flux_ab = k_rate * (a - b)
        da = inflow_a - flux_ab - gamma_loss * a
        db = flux_ab - gamma_loss * b
        return (da, db)

    return rhs


def c13_nonlinear_crane_rhs(
    *,
    mc: float = 100.0,
    ml: float = 1000.0,
    r_rope: float = 10.0,
    g_grav: float = 9.81,
    dc: float = 0.5,
    dl: float = 0.0,
    fc_desired: float = 0.0,
    fd: float = 0.0,
) -> Callable[[float, tuple[float, ...]], tuple[float, ...]]:
    """Construct LB-05 C13 crane Euler-Lagrange nonlinear RHS (ch02 line 455)."""

    def rhs(_t: float, st: tuple[float, ...]) -> tuple[float, ...]:
        _xc, xc_dot, alpha, alpha_dot = st[0], st[1], st[2], st[3]
        fc = st[4] if len(st) > 4 else fc_desired
        s_a = math.sin(alpha)
        c_a = math.cos(alpha)
        m11 = mc + ml
        m12 = ml * r_rope * c_a
        m22 = ml * r_rope * r_rope
        det_m = m11 * m22 - m12 * m12
        r1 = (
            ml * r_rope * s_a * alpha_dot * alpha_dot
            + fc
            - dc * xc_dot
            + fd
            - dl * (xc_dot + r_rope * c_a * alpha_dot)
        )
        r2 = (
            -ml * g_grav * r_rope * s_a
            + fd * r_rope * c_a
            - dl * (r_rope * c_a * xc_dot + r_rope * r_rope * alpha_dot)
        )
        xc_ddot = (m22 * r1 - m12 * r2) / det_m
        al_ddot = (m11 * r2 - m12 * r1) / det_m
        if len(st) > 4:
            return (xc_dot, xc_ddot, alpha_dot, al_ddot, 0.0)
        return (xc_dot, xc_ddot, alpha_dot, al_ddot)

    return rhs


def verify_model_structure(
    *,
    rhs: Callable[[float, tuple[float, ...]], tuple[float, ...]] | None = None,
    equilibrium_guess: tuple[float, ...] = (0.0, 0.0),
    is_dae: bool = False,
    consistent_residual: tuple[float, ...] | None = None,
    term_units: list[str] | None = None,
    tol: float = 1e-12,
) -> ModelStructureReport:
    """Run steps 4-6 of alg:I_2_modellierung: ODE/DAE check, equilibrium, units."""
    formulation = "DAE_residual" if is_dae else "explicit_ODE"
    eq_res = 0.0
    if rhs is not None:
        deriv = rhs(0.0, equilibrium_guess)
        eq_res = max((abs(v) for v in deriv), default=0.0)
    cons_ok = eq_res <= tol
    if is_dae and consistent_residual is not None:
        dae_res = max((abs(v) for v in consistent_residual), default=0.0)
        cons_ok = cons_ok and (dae_res <= tol)
    unit_ok = True
    if term_units:
        unit_ok = len(set(term_units)) == 1
    return ModelStructureReport(
        formulation=formulation,
        equilibrium_residual_inf=eq_res,
        is_consistent=cons_ok,
        unit_contract_ok=unit_ok,
    )
