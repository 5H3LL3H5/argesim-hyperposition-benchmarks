"""Residual-form DAE integration (optional IDAS) and native RATTLE solver."""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from ..ivp import IntegrationError, Vector, _finite_vector


@dataclass(frozen=True)
class DAEResult:
    times: tuple[float, ...]
    differential: tuple[Vector, ...]
    algebraic: tuple[Vector, ...]
    derivatives: tuple[Vector, ...]
    max_residual: float


_CIRCLE_TOL = 256.0 * math.ulp(1.0)


def _circle_tangent(q: Vector, v: Vector, trial: Vector = ()) -> bool:
    """Compare |q.v| to tol * |q| * max(|v|, |trial|) without underflow."""
    if not any(v):
        return True
    # Finite binary floats share a power-of-two denominator. It cancels
    # from both sides, so the squared inequality can use exact integers.
    ratios = [x.as_integer_ratio() for x in (*q, *v, *trial)]
    scale = max(d for _, d in ratios)
    values = [n * (scale // d) for n, d in ratios]
    size = len(q)
    pos = values[:size]
    vel = values[size : 2 * size]
    dot = sum(x * y for x, y in zip(pos, vel))
    pos_sq = sum(x * x for x in pos)
    vel_sq = sum(x * x for x in vel)
    trial_sq = sum(x * x for x in values[2 * size :])
    num, den = _CIRCLE_TOL.as_integer_ratio()
    return (den * dot) ** 2 <= num**2 * pos_sq * max(vel_sq, trial_sq)


def _check_circle_initial_state(q: Vector, v: Vector, radius: float) -> None:
    """Require position and tangency consistency up to scaled roundoff."""
    norm_q = math.hypot(*q)
    if norm_q == 0.0 or abs(norm_q - radius) > _CIRCLE_TOL * radius:
        raise ValueError("RATTLE position must satisfy the circle constraint")
    speed = math.hypot(*v)
    if not math.isfinite(speed) or not _circle_tangent(q, v):
        raise ValueError("RATTLE initial velocity must be tangent to the circle")


def _finish_circle_velocity(q: Vector, v: Vector, trial: Vector, radius: float) -> Vector:
    """Remove only a roundoff-size normal remainder of the velocity projection."""
    norm_q = math.hypot(*q)
    if norm_q == 0.0 or abs(norm_q - radius) > _CIRCLE_TOL * radius:
        raise IntegrationError("RATTLE projection lost the circle constraint")
    speed = math.hypot(*v)
    incoming = math.hypot(*trial)
    if not math.isfinite(speed) or not math.isfinite(incoming):
        raise IntegrationError("RATTLE projected speed overflow")
    if _circle_tangent(q, v):
        return v
    # Near a turning point, subtracting nearly equal velocities loses relative
    # precision. The incoming state's tangency check must remain strict.
    if not _circle_tangent(q, v, trial):
        raise IntegrationError("RATTLE projection lost tangency")
    pivot = max(range(len(q)), key=lambda i: abs(q[i]))
    # Solve q.v = 0 for the best-scaled component. All ratios are at most one.
    fixed = list(v)
    fixed[pivot] = -math.fsum(
        (qi / q[pivot]) * vi for i, (qi, vi) in enumerate(zip(q, v)) if i != pivot
    )
    result = tuple(fixed)
    corrected_speed = math.hypot(*result)
    if not math.isfinite(corrected_speed) or not _circle_tangent(q, result):
        raise IntegrationError("RATTLE velocity correction lost tangency")
    return result


def rattle_circle_step(
    position: Sequence[float],
    velocity: Sequence[float],
    step: float,
    *,
    acceleration: Sequence[float] = (0.0, -9.81),
    length: float = 1.0,
) -> tuple[Vector, Vector]:
    """Advance a constrained point mass on a circle of radius ``length`` via RATTLE.

    Checks the holonomic constraint ``|q| = length`` and the hidden constraint
    ``q . v = 0`` to scaled roundoff. In exact arithmetic, negating ``step``
    reverses the update on the same regular branch.
    Inconsistent positions or radial initial velocities are rejected; this
    step does not silently initialize or project arbitrary input data.
    """
    q = _finite_vector(position, name="position")
    v = _finite_vector(velocity, name="velocity")
    acc = _finite_vector(acceleration, name="acceleration")
    if not (len(q) == len(v) == len(acc)) or len(q) < 2:
        raise ValueError("position, velocity, and acceleration must share dimension >= 2")
    if isinstance(step, bool) or not math.isfinite(float(step)) or float(step) == 0.0:
        raise ValueError("step must be finite and non-zero")
    if isinstance(length, bool) or not math.isfinite(float(length)) or float(length) <= 0.0:
        raise ValueError("length must be positive and finite")
    h = float(step)
    radius = float(length)
    _check_circle_initial_state(q, v, radius)
    norm_q = math.hypot(*q)
    if norm_q == 0.0:
        raise ValueError("position must be non-zero")
    unit = tuple(coord / norm_q for coord in q)
    trial = tuple(
        coord + h * vel + 0.5 * h * h * force
        for coord, vel, force in zip(q, v, acc)
    )
    proj = math.fsum(val * n for val, n in zip(trial, unit))
    perp = tuple(val - proj * n for val, n in zip(trial, unit))
    discriminant = radius * radius - math.fsum(val * val for val in perp)
    if discriminant <= 0.0:
        raise IntegrationError("local RATTLE branch is non-unique or unreachable")
    root = math.sqrt(discriminant)
    q_next = tuple(val + root * n for val, n in zip(perp, unit))
    unconstrained_v = tuple(
        (q_new - q_old) / h + 0.5 * h * force
        for q_new, q_old, force in zip(q_next, q, acc)
    )
    denom = math.fsum(val * val for val in q_next)
    multiplier = math.fsum(vel * pos for vel, pos in zip(unconstrained_v, q_next)) / denom
    v_next = tuple(vel - multiplier * pos for vel, pos in zip(unconstrained_v, q_next))
    if not all(math.isfinite(val) for val in (*q_next, *v_next)):
        raise IntegrationError("RATTLE step produced non-finite values")
    return q_next, _finish_circle_velocity(q_next, v_next, unconstrained_v, radius)


def solve_rattle_pendulum(
    *,
    initial_position: Sequence[float] = (1.0, 0.0),
    initial_velocity: Sequence[float] = (0.0, 0.0),
    t_bound: float = 1.0,
    step: float = 0.01,
    length: float = 1.0,
    gravity: float = 9.81,
    damping: float = 0.0,
) -> DAEResult:
    """Solve the Cartesian index-3 pendulum with pure-Python symplectic RATTLE."""
    q = _finite_vector(initial_position, name="initial_position")
    v = _finite_vector(initial_velocity, name="initial_velocity")
    if len(q) != 2 or len(v) != 2:
        raise ValueError("planar pendulum requires 2D position and velocity")
    if isinstance(t_bound, bool) or not math.isfinite(float(t_bound)) or float(t_bound) <= 0.0:
        raise ValueError("t_bound must be positive and finite")
    if isinstance(step, bool) or not math.isfinite(float(step)) or float(step) <= 0.0:
        raise ValueError("step must be positive and finite")
    if isinstance(length, bool) or not math.isfinite(float(length)) or float(length) <= 0.0:
        raise ValueError("length must be positive and finite")
    if isinstance(gravity, bool) or not math.isfinite(float(gravity)) or float(gravity) < 0.0:
        raise ValueError("gravity must be finite and non-negative")
    if isinstance(damping, bool) or not math.isfinite(float(damping)) or float(damping) < 0.0:
        raise ValueError("damping must be finite and non-negative")

    radius = float(length)
    _check_circle_initial_state(q, v, radius)
    g = float(gravity)
    drag = float(damping)
    t_end = float(t_bound)
    nominal_h = float(step)

    def residuals(pos: Vector, vel: Vector) -> tuple[float, float]:
        return (
            0.5 * (math.fsum(c * c for c in pos) - radius * radius),
            math.fsum(c * w for c, w in zip(pos, vel)),
        )

    def damp_velocity(pos: Vector, vel: Vector, factor: float) -> Vector:
        scaled = (factor * vel[0], factor * vel[1])
        if not _circle_tangent(pos, scaled):
            raise IntegrationError("RATTLE damping lost tangency")
        return scaled

    def acc_from(pos: Vector, vel: Vector) -> Vector:
        raw_x = -drag * vel[0] if drag > 0.0 else 0.0
        raw_y = -g - drag * vel[1]
        denom = math.fsum(c * c for c in pos)
        if denom == 0.0:
            return (raw_x, raw_y)
        lam = (
            pos[0] * raw_x + pos[1] * raw_y + math.fsum(w * w for w in vel)
        ) / denom
        return (raw_x - lam * pos[0], raw_y - lam * pos[1])

    t = 0.0
    times = [t]
    states: list[Vector] = [(*q, *v)]
    alg: list[Vector] = [residuals(q, v)]
    derivs: list[Vector] = [(*v, *acc_from(q, v))]
    max_res = max(abs(alg[0][0]), abs(alg[0][1]))

    step_idx = 0
    while t < t_end:
        step_idx += 1
        nominal_next = step_idx * nominal_h
        if nominal_next >= t_end or (t_end - nominal_next) <= 1.0e-12 * nominal_h:
            next_t = t_end
        else:
            next_t = nominal_next
        h = next_t - t
        if h <= 0.0 or t + h == t:
            raise IntegrationError("RATTLE step no longer advances time")
        if drag > 0.0:
            half_damp = math.exp(-0.5 * drag * h)
            v_damped = damp_velocity(q, v, half_damp)
            q, v_mid = rattle_circle_step(q, v_damped, h, acceleration=(0.0, -g), length=radius)
            v = damp_velocity(q, v_mid, half_damp)
        else:
            q, v = rattle_circle_step(q, v, h, acceleration=(0.0, -g), length=radius)
        t = next_t
        res_pair = residuals(q, v)
        max_res = max(max_res, abs(res_pair[0]), abs(res_pair[1]))
        times.append(t)
        states.append((*q, *v))
        alg.append(res_pair)
        derivs.append((*v, *acc_from(q, v)))

    return DAEResult(
        tuple(times),
        tuple(states),
        tuple(alg),
        tuple(derivs),
        max_res,
    )


def solve_dae(
    residual: Callable,
    *,
    times: Sequence[float],
    x0: Sequence[float],
    z0: Sequence[float],
    xdot0: Sequence[float],
    rtol: float = 1e-8,
    atol: float = 1e-10,
    initial_residual_tolerance: float = 1e-9,
    max_steps: int = 10000,
) -> DAEResult:
    """Solve F(t,x,xdot,z)=0. The supplied initial tuple must be consistent.

    The callback receives CasADi symbols and returns a column or a sequence
    with len(x0)+len(z0) residuals. Scale equations to comparable units.
    The Jacobian with respect to (z,xdot) must be nonsingular on the branch.
    times includes the initial time followed by strictly increasing outputs.
    """
    try:
        import casadi as ca
        import numpy as np
    except ImportError as exc:
        raise ImportError(
            "Install the optional DAE backend with pip install '.[dae]'"
        ) from exc
    grid = _finite_vector(times, name="times")
    x_init = _finite_vector(x0, name="x0")
    z_init = _finite_vector(z0, name="z0")
    v_init = _finite_vector(xdot0, name="xdot0")
    if len(grid) < 2 or any(a >= b for a, b in itertools.pairwise(grid)):
        raise ValueError("times must contain at least two strictly increasing entries")
    if len(x_init) != len(v_init):
        raise ValueError("x0 and xdot0 dimensions must match")
    if any(
        isinstance(v, bool) or not math.isfinite(v) or v <= 0
        for v in (rtol, atol, initial_residual_tolerance)
    ):
        raise ValueError("positive finite tolerances required")
    if type(max_steps) is not int or max_steps < 1:
        raise ValueError("max_steps must be a positive integer")

    nx, nz = len(x_init), len(z_init)
    t = ca.MX.sym("time")
    x = ca.MX.sym("x", nx)
    aux = ca.MX.sym("aux", nz + nx)
    z, v = aux[:nz], aux[nz:]
    equations = residual(t, x, v, z)
    if isinstance(equations, (list, tuple)):
        equations = ca.vertcat(*equations)
    if equations.shape != (nx + nz, 1):
        raise ValueError("residual must be a column with one equation per unknown")
    evaluate = ca.Function("residual", [t, x, aux], [equations])
    initial_aux = (*z_init, *v_init)
    initial_norm = float(np.max(np.abs(evaluate(grid[0], x_init, initial_aux).full())))
    if not math.isfinite(initial_norm) or initial_norm > initial_residual_tolerance:
        raise ValueError("initial tuple does not satisfy the residual tolerance")
    jac = ca.Function("initial_jacobian", [t, x, aux], [ca.jacobian(equations, aux)])
    matrix = jac(grid[0], x_init, initial_aux).full()
    if not np.isfinite(matrix).all() or np.linalg.slogdet(matrix)[0] == 0:
        raise ValueError("singular initial residual Jacobian in (z, xdot)")

    try:
        backend = ca.integrator(
            "dae",
            "idas",
            {"t": t, "x": x, "z": aux, "ode": v, "alg": equations},
            grid[0],
            list(grid[1:]),
            {
                "abstol": atol,
                "reltol": rtol,
                "calc_ic": True,
                "max_num_steps": max_steps,
            },
        )
        sol = backend(x0=x_init, z0=initial_aux)
    except RuntimeError as exc:
        raise IntegrationError(f"IDAS integration failed: {exc}") from exc
    states = (x_init, *(tuple(row) for row in sol["xf"].full().T.tolist()))
    auxiliary = (initial_aux, *(tuple(row) for row in sol["zf"].full().T.tolist()))
    maximum = initial_norm
    for time_value, state, values in zip(grid, states, auxiliary):
        residual_value = evaluate(time_value, state, values).full()
        if (
            not all(math.isfinite(y) for y in (*state, *values))
            or not np.isfinite(residual_value).all()
        ):
            raise IntegrationError("non-finite IDAS output or residual")
        maximum = max(maximum, float(np.max(np.abs(residual_value))))
    return DAEResult(
        grid,
        states,
        tuple(a[:nz] for a in auxiliary),
        tuple(a[nz:] for a in auxiliary),
        maximum,
    )
