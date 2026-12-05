"""Blind textbook reconstruction for I_5: Generic explicit Runge-Kutta integrator."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Sequence


@dataclass(frozen=True)
class ButcherTableau:
    """Explicit Runge-Kutta Butcher tableau (A, b, c)."""

    a: tuple[tuple[float, ...], ...]
    b: tuple[float, ...]
    c: tuple[float, ...]
    name: str = "custom"


EULER_TABLEAU = ButcherTableau(
    a=((0.0,),),
    b=(1.0,),
    c=(0.0,),
    name="Euler",
)

HEUN_TABLEAU = ButcherTableau(
    a=((0.0, 0.0), (1.0, 0.0)),
    b=(0.5, 0.5),
    c=(0.0, 1.0),
    name="Heun",
)

MIDPOINT_TABLEAU = ButcherTableau(
    a=((0.0, 0.0), (0.5, 0.0)),
    b=(0.0, 1.0),
    c=(0.0, 0.5),
    name="Midpoint",
)

RK4_TABLEAU = ButcherTableau(
    a=(
        (0.0, 0.0, 0.0, 0.0),
        (0.5, 0.0, 0.0, 0.0),
        (0.0, 0.5, 0.0, 0.0),
        (0.0, 0.0, 1.0, 0.0),
    ),
    b=(1.0 / 6.0, 1.0 / 3.0, 1.0 / 3.0, 1.0 / 6.0),
    c=(0.0, 0.5, 0.5, 1.0),
    name="RK4",
)


@dataclass(frozen=True)
class ERKResult:
    """Output of alg:I_5_erk."""

    t: list[float]
    y: list[list[float]]
    accepted_steps: int
    rhs_evals: int


def integrate_erk(
    rhs: Callable[[float, Sequence[float]], Sequence[float]],
    t_span: tuple[float, float],
    y0: Sequence[float],
    h_nom: float,
    tableau: ButcherTableau,
    *,
    max_steps: int = 1_000_000,
) -> ERKResult:
    """Generic explicit s-stage Runge-Kutta integrator (alg:I_5_erk)."""
    t0, t_end = float(t_span[0]), float(t_span[1])
    if h_nom <= 0.0 or not math.isfinite(h_nom):
        raise ValueError("Nominal step size h_nom must be finite and > 0")
    if t_end < t0:
        raise ValueError("t_end must be >= t0")
    s = len(tableau.b)
    if len(tableau.c) != s or len(tableau.a) != s:
        raise ValueError("Inconsistent Butcher tableau dimensions")

    y = [float(val) for val in y0]
    dim = len(y)
    t = t0
    n_steps = 0
    evals = 0
    ts = [t]
    ys = [y[:]]

    while t < t_end:
        if n_steps >= max_steps:
            raise RuntimeError("max_steps exceeded in integrate_erk")
        h = min(h_nom, t_end - t)
        if t + h == t:
            raise FloatingPointError("Step size underflowed floating-point resolution")

        stages: list[list[float]] = []
        for i in range(s):
            u_i = y[:]
            row = tableau.a[i]
            for j in range(i):
                a_ij = row[j]
                if a_ij != 0.0:
                    kj = stages[j]
                    for m in range(dim):
                        u_i[m] += h * a_ij * kj[m]
            k_i = [float(val) for val in rhs(t + tableau.c[i] * h, u_i)]
            if len(k_i) != dim:
                raise ValueError("RHS output dimension mismatch")
            stages.append(k_i)
            evals += 1

        y_next = y[:]
        for i in range(s):
            b_i = tableau.b[i]
            if b_i != 0.0:
                ki = stages[i]
                for m in range(dim):
                    y_next[m] += h * b_i * ki[m]

        if not all(math.isfinite(val) for val in y_next):
            raise FloatingPointError("Non-finite state encountered in ERK step")

        t = min(t_end, t + h)
        y = y_next
        n_steps += 1
        ts.append(t)
        ys.append(y[:])

    return ERKResult(t=ts, y=ys, accepted_steps=n_steps, rhs_evals=evals)
