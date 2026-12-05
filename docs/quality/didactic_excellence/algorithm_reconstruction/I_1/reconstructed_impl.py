"""Blind textbook reconstruction for I_1: Five-stage simulation workflow."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Callable


@dataclass(frozen=True)
class ProblemClassification:
    """Result of classifying a dynamic model per def:I_1_klassen."""

    problem_class: str
    recommended_solver: str
    rationale: str


def classify_problem(
    *,
    has_spatial_derivatives: bool = False,
    has_algebraic_constraints: bool = False,
    has_discrete_events: bool = False,
    is_pure_event_driven: bool = False,
    stiffness_ratio: float = 1.0,
) -> ProblemClassification:
    """Classify a model into ODE, stiff ODE, DAE, PDE, DES, or hybrid."""
    if has_spatial_derivatives:
        return ProblemClassification(
            problem_class="PDE",
            recommended_solver="MOL_ESDIRK_or_LBM",
            rationale="Spatial derivatives require MOL or LBM discretization.",
        )
    if has_discrete_events and is_pure_event_driven:
        return ProblemClassification(
            problem_class="DES",
            recommended_solver="HyperTime_DEVS_or_QSS",
            rationale="Countable discrete state transitions without continuous ODE.",
        )
    if has_discrete_events:
        return ProblemClassification(
            problem_class="hybrid",
            recommended_solver="adaptive_RK_with_brentq_reset",
            rationale="Continuous dynamics coupled with guarded discrete resets.",
        )
    if has_algebraic_constraints:
        return ProblemClassification(
            problem_class="DAE",
            recommended_solver="Radau_BDF_or_RATTLE",
            rationale="Singular mass matrix / algebraic constraints present.",
        )
    if stiffness_ratio >= 50.0:
        return ProblemClassification(
            problem_class="stiff_ODE",
            recommended_solver="ESDIRK32_or_BDF",
            rationale="Large eigenvalue spread requires L-stable implicit solver.",
        )
    return ProblemClassification(
        problem_class="nonstiff_ODE",
        recommended_solver="DP54_or_RK4",
        rationale="Smooth non-stiff explicit initial value problem.",
    )


def exact_cooling_temperature(
    t: float,
    *,
    t_env: float = 20.0,
    t0: float = 60.0,
    tau: float = 2.0,
) -> float:
    """Analytical solution eq:I_1_temp_exakt for linear sensor cooling."""
    if tau <= 0.0:
        raise ValueError("Time constant tau must be positive")
    return t_env + (t0 - t_env) * math.exp(-t / tau)


def exact_pendulum_period(length: float, gravity: float, phi0: float) -> float:
    """Compute exact nonlinear pendulum period via AGM for eq:I_1_elliptisch.

    T(phi0) = 4 * sqrt(L / g) * K(mu), where mu = sin^2(phi0 / 2) and
    K(mu) = pi / (2 * AGM(1, sqrt(1 - mu))).
    """
    if length <= 0.0 or gravity <= 0.0:
        raise ValueError("Length and gravity must be positive")
    if not (0.0 <= abs(phi0) < math.pi):
        raise ValueError("Initial angle must satisfy |phi0| < pi")
    mu = math.sin(0.5 * phi0) ** 2
    a = 1.0
    b = math.sqrt(max(0.0, 1.0 - mu))
    for _ in range(64):
        a_next = 0.5 * (a + b)
        b_next = math.sqrt(a * b)
        if abs(a_next - b_next) <= 1e-15 * a_next:
            a = a_next
            break
        a, b = a_next, b_next
    k_val = math.pi / (2.0 * a)
    return 4.0 * math.sqrt(length / gravity) * k_val


def integrate_euler_scalar(
    rhs: Callable[[float, float], float],
    t0: float,
    y0: float,
    t_end: float,
    n_steps: int,
) -> tuple[list[float], list[float]]:
    """Reference explicit Euler integrator for convergence order verification."""
    if n_steps <= 0 or t_end <= t0:
        raise ValueError("Require n_steps > 0 and t_end > t0")
    h = (t_end - t0) / n_steps
    ts = [t0]
    ys = [y0]
    t = t0
    y = y0
    for step in range(n_steps):
        h_curr = (t_end - t) if step == n_steps - 1 else h
        y = y + h_curr * rhs(t, y)
        t = t_end if step == n_steps - 1 else t + h_curr
        ts.append(t)
        ys.append(y)
    return ts, ys


def integrate_heun_scalar(
    rhs: Callable[[float, float], float],
    t0: float,
    y0: float,
    t_end: float,
    n_steps: int,
) -> tuple[list[float], list[float]]:
    """Second-order Heun integrator as independent verification cross-check."""
    if n_steps <= 0 or t_end <= t0:
        raise ValueError("Require n_steps > 0 and t_end > t0")
    h = (t_end - t0) / n_steps
    ts = [t0]
    ys = [y0]
    t = t0
    y = y0
    for step in range(n_steps):
        h_curr = (t_end - t) if step == n_steps - 1 else h
        k1 = rhs(t, y)
        k2 = rhs(t + h_curr, y + h_curr * k1)
        y = y + 0.5 * h_curr * (k1 + k2)
        t = t_end if step == n_steps - 1 else t + h_curr
        ts.append(t)
        ys.append(y)
    return ts, ys


def estimate_convergence_order(errors: list[float], ratio: float = 2.0) -> list[float]:
    """Estimate empirical order log(e_k / e_{k+1}) / log(ratio)."""
    orders: list[float] = []
    for idx in range(len(errors) - 1):
        e_coarse = abs(errors[idx])
        e_fine = abs(errors[idx + 1])
        if e_coarse <= 0.0 or e_fine <= 0.0:
            raise ValueError("Errors must be strictly positive for order estimation")
        orders.append(math.log(e_coarse / e_fine) / math.log(ratio))
    return orders


def run_five_stage_workflow(
    *,
    rhs: Callable[[float, float], float],
    exact_fn: Callable[[float], float],
    t0: float,
    y0: float,
    t_end: float,
    tol: float,
    base_steps: int = 20,
    seed: int = 0,
    parameters: dict[str, float] | None = None,
) -> dict[str, object]:
    """Execute the five-stage workflow from alg:I_1_workflow."""
    classification = classify_problem()
    step_counts = [base_steps, 2 * base_steps, 4 * base_steps]
    euler_errors: list[float] = []
    heun_errors: list[float] = []
    y_exact = exact_fn(t_end)
    for n_steps in step_counts:
        _, ys_e = integrate_euler_scalar(rhs, t0, y0, t_end, n_steps)
        _, ys_h = integrate_heun_scalar(rhs, t0, y0, t_end, n_steps)
        euler_errors.append(abs(ys_e[-1] - y_exact))
        heun_errors.append(abs(ys_h[-1] - y_exact))

    euler_orders = estimate_convergence_order(euler_errors)
    heun_orders = estimate_convergence_order(heun_errors)
    cross_diff = abs(
        integrate_heun_scalar(rhs, t0, y0, t_end, step_counts[-1])[1][-1] - y_exact
    )
    verified = euler_orders[-1] >= 0.9 and heun_orders[-1] >= 1.9
    validated = cross_diff <= tol

    payload = {
        "parameters": parameters or {},
        "seed": seed,
        "t0": t0,
        "t_end": t_end,
        "y0": y0,
        "tol": tol,
        "euler_errors": euler_errors,
        "heun_errors": heun_errors,
    }
    checksum = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode("ascii")
    ).hexdigest()

    return {
        "classification": classification.problem_class,
        "solver": classification.recommended_solver,
        "euler_orders": euler_orders,
        "heun_orders": heun_orders,
        "final_error": cross_diff,
        "verified": verified,
        "validated": validated,
        "checksum_sha256": checksum,
    }
