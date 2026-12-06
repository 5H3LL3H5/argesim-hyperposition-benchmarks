"""Blind textbook reconstruction for I_8: RATTLE circle integrator for pendulum."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Sequence


@dataclass(frozen=True)
class RATTLEResult:
    """Trajectory produced by alg:I_8_rattle."""

    t: list[float]
    q: list[tuple[float, float]]
    v: list[tuple[float, float]]


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return a[0] * b[0] + a[1] * b[1]


def integrate_rattle_pendulum(
    q0: Sequence[float],
    v0: Sequence[float],
    *,
    length: float,
    gravity: float = 9.81,
    t_end: float = 1.0,
    h: float = 0.01,
    start_tol: float = 1e-10,
    accel_fn: Callable[[tuple[float, float]], tuple[float, float]] | None = None,
) -> RATTLEResult:
    """RATTLE symplectic index-1/3 circle integrator (alg:I_8_rattle, eq:I_8_rattle_q/v)."""
    if length <= 0.0 or gravity < 0.0 or h <= 0.0 or t_end < 0.0:
        raise ValueError("Invalid physical or step parameters for RATTLE")

    q = (float(q0[0]), float(q0[1]))
    v = (float(v0[0]), float(v0[1]))
    pos_res = abs(0.5 * (_dot(q, q) - length * length))
    vel_res = abs(_dot(q, v))
    if pos_res > start_tol or vel_res > start_tol:
        raise ValueError("Inconsistent initial pendulum state (constraint violated)")

    def default_accel(_q: tuple[float, float]) -> tuple[float, float]:
        return (0.0, -gravity)

    a_fn = accel_fn or default_accel
    t = 0.0
    ts = [t]
    qs = [q]
    vs = [v]

    while t < t_end:
        h_act = min(h, t_end - t)
        if t + h_act == t:
            raise FloatingPointError("Step size underflow in RATTLE")
        q_norm = math.hypot(q[0], q[1])
        n = (q[0] / q_norm, q[1] / q_norm)

        a_curr = a_fn(q)
        a_star = (
            q[0] + h_act * v[0] + 0.5 * h_act * h_act * a_curr[0],
            q[1] + h_act * v[1] + 0.5 * h_act * h_act * a_curr[1],
        )
        proj = _dot(n, a_star)
        b = (a_star[0] - proj * n[0], a_star[1] - proj * n[1])
        disc = length * length - _dot(b, b)
        if disc <= 0.0:
            raise RuntimeError("RATTLE discriminant <= 0; reduce step size h")
        alpha = math.sqrt(disc)
        q_new = (b[0] + alpha * n[0], b[1] + alpha * n[1])

        a_new = a_fn(q_new)
        w = (
            (q_new[0] - q[0]) / h_act + 0.5 * h_act * a_new[0],
            (q_new[1] - q[1]) / h_act + 0.5 * h_act * a_new[1],
        )
        q_new_norm2 = _dot(q_new, q_new)
        mu_scale = _dot(q_new, w) / q_new_norm2
        v_new = (w[0] - mu_scale * q_new[0], w[1] - mu_scale * q_new[1])

        t = min(t_end, t + h_act)
        q = q_new
        v = v_new
        ts.append(t)
        qs.append(q)
        vs.append(v)

    return RATTLEResult(t=ts, q=qs, v=vs)
