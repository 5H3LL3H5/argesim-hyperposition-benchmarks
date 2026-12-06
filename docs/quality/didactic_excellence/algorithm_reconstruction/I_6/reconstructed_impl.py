"""Blind textbook reconstruction for I_6: Adaptive embedded RK with PI & FSAL."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Sequence


@dataclass(frozen=True)
class EmbeddedRKTableau:
    """Embedded explicit Runge-Kutta Butcher tableau with optional FSAL."""

    c: tuple[float, ...]
    a: tuple[tuple[float, ...], ...]
    b_high: tuple[float, ...]
    b_low: tuple[float, ...]
    error_order: int
    fsal: bool = True
    name: str = "custom"


BS32_TABLEAU = EmbeddedRKTableau(
    c=(0.0, 0.5, 0.75, 1.0),
    a=(
        (0.0, 0.0, 0.0, 0.0),
        (0.5, 0.0, 0.0, 0.0),
        (0.0, 0.75, 0.0, 0.0),
        (2.0 / 9.0, 1.0 / 3.0, 4.0 / 9.0, 0.0),
    ),
    b_high=(2.0 / 9.0, 1.0 / 3.0, 4.0 / 9.0, 0.0),
    b_low=(7.0 / 24.0, 0.25, 1.0 / 3.0, 0.125),
    error_order=3,
    fsal=True,
    name="BS3(2)",
)

DP54_TABLEAU = EmbeddedRKTableau(
    c=(0.0, 0.2, 0.3, 0.8, 8.0 / 9.0, 1.0, 1.0),
    a=(
        (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        (0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        (3.0 / 40.0, 9.0 / 40.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        (44.0 / 45.0, -56.0 / 15.0, 32.0 / 9.0, 0.0, 0.0, 0.0, 0.0),
        (
            19372.0 / 6561.0,
            -25360.0 / 2187.0,
            64448.0 / 6561.0,
            -212.0 / 729.0,
            0.0,
            0.0,
            0.0,
        ),
        (
            9017.0 / 3168.0,
            -355.0 / 33.0,
            46732.0 / 5247.0,
            49.0 / 176.0,
            -5103.0 / 18656.0,
            0.0,
            0.0,
        ),
        (
            35.0 / 384.0,
            0.0,
            500.0 / 1113.0,
            125.0 / 192.0,
            -2187.0 / 6784.0,
            11.0 / 84.0,
            0.0,
        ),
    ),
    b_high=(
        35.0 / 384.0,
        0.0,
        500.0 / 1113.0,
        125.0 / 192.0,
        -2187.0 / 6784.0,
        11.0 / 84.0,
        0.0,
    ),
    b_low=(
        5179.0 / 57600.0,
        0.0,
        7571.0 / 16695.0,
        393.0 / 640.0,
        -92097.0 / 339200.0,
        187.0 / 2100.0,
        1.0 / 40.0,
    ),
    error_order=5,
    fsal=True,
    name="DP5(4)",
)


@dataclass(frozen=True)
class HermiteSegment:
    """Dense output segment for cubic Hermite interpolation (eq:I_6_hermite)."""

    t_left: float
    h: float
    y_left: tuple[float, ...]
    y_right: tuple[float, ...]
    f_left: tuple[float, ...]
    f_right: tuple[float, ...]

    def evaluate(self, t: float) -> list[float]:
        theta = (t - self.t_left) / self.h
        one_m = 1.0 - theta
        h00 = (1.0 + 2.0 * theta) * one_m * one_m
        h10 = theta * one_m * one_m
        h01 = theta * theta * (3.0 - 2.0 * theta)
        h11 = theta * theta * (theta - 1.0)
        return [
            h00 * self.y_left[i]
            + h10 * self.h * self.f_left[i]
            + h01 * self.y_right[i]
            + h11 * self.h * self.f_right[i]
            for i in range(len(self.y_left))
        ]


@dataclass(frozen=True)
class AdaptiveRKResult:
    """Output of alg:I_6_adaptive_rk."""

    t: list[float]
    y: list[list[float]]
    segments: list[HermiteSegment]
    accepted_steps: int
    rejected_steps: int
    rhs_evals: int


def rms_error_norm(
    delta: Sequence[float],
    y_old: Sequence[float],
    y_new: Sequence[float],
    atol: float | Sequence[float],
    rtol: float,
) -> float:
    """Scaled RMS error norm E_n (def:I_6_error_norm, eq:I_6_rms)."""
    dim = len(delta)
    atol_vec = [float(atol)] * dim if isinstance(atol, (int, float)) else list(atol)
    acc = 0.0
    for i in range(dim):
        scale = atol_vec[i] + rtol * max(abs(y_old[i]), abs(y_new[i]))
        if scale <= 0.0:
            raise ValueError("Tolerance scale must be strictly positive")
        ratio = delta[i] / scale
        acc += ratio * ratio
    return math.sqrt(acc / dim)


def integrate_adaptive_rk(
    rhs: Callable[[float, Sequence[float]], Sequence[float]],
    t_span: tuple[float, float],
    y0: Sequence[float],
    tableau: EmbeddedRKTableau = DP54_TABLEAU,
    *,
    h0: float | None = None,
    atol: float | Sequence[float] = 1e-9,
    rtol: float = 1e-6,
    h_min: float = 1e-14,
    h_max: float | None = None,
    max_steps: int = 100_000,
    pi_alpha: float = 0.7,
    pi_beta: float = 0.4,
) -> AdaptiveRKResult:
    """Adaptive embedded RK solver with PI controller & FSAL (alg:I_6_adaptive_rk)."""
    t0, t_end = float(t_span[0]), float(t_span[1])
    if t_end <= t0:
        raise ValueError("Require t_end > t0")
    h_cap = (t_end - t0) if h_max is None else float(h_max)
    h_raw = (t_end - t0) / 100.0 if h0 is None else float(h0)
    h = min(h_cap, max(h_min, h_raw))

    t = t0
    y = [float(v) for v in y0]
    dim = len(y)
    s = len(tableau.c)
    q = tableau.error_order

    n_acc = 0
    n_rej = 0
    e_old = 1.0
    k1 = [float(v) for v in rhs(t, y)]
    evals = 1

    ts = [t]
    ys = [y[:]]
    segments: list[HermiteSegment] = []

    while t < t_end:
        if n_acc + n_rej >= max_steps:
            raise RuntimeError("max_steps exceeded in integrate_adaptive_rk")
        h = min(h, h_cap, t_end - t)
        if t + h == t or (h < h_min and h < t_end - t):
            raise FloatingPointError("Step size underflow or below h_min")

        stages = [k1]
        for i in range(1, s):
            u_i = y[:]
            row = tableau.a[i]
            for j in range(i):
                a_ij = row[j]
                if a_ij != 0.0:
                    kj = stages[j]
                    for m in range(dim):
                        u_i[m] += h * a_ij * kj[m]
            stages.append([float(v) for v in rhs(t + tableau.c[i] * h, u_i)])
            evals += 1

        y_new = y[:]
        delta = [0.0] * dim
        for i in range(s):
            bh = tableau.b_high[i]
            diff = bh - tableau.b_low[i]
            ki = stages[i]
            for m in range(dim):
                y_new[m] += h * bh * ki[m]
                delta[m] += h * diff * ki[m]

        if not all(math.isfinite(v) for v in y_new):
            n_rej += 1
            h *= 0.2
            continue

        err = rms_error_norm(delta, y, y_new, atol, rtol)
        if not math.isfinite(err):
            raise FloatingPointError("Non-finite RMS error norm")

        if err <= 1.0:
            t_old = t
            y_old = y[:]
            t = min(t_end, t + h)
            y = y_new
            n_acc += 1
            if tableau.fsal:
                k_end = stages[-1]
            else:
                k_end = [float(v) for v in rhs(t, y)]
                evals += 1
            segments.append(
                HermiteSegment(
                    t_left=t_old,
                    h=h,
                    y_left=tuple(y_old),
                    y_right=tuple(y),
                    f_left=tuple(k1),
                    f_right=tuple(k_end),
                )
            )
            k1 = k_end
            ts.append(t)
            ys.append(y[:])
            if err == 0.0:
                factor = 5.0
            else:
                factor = 0.9 * (err ** (-pi_alpha / q)) * (e_old ** (pi_beta / q))
                factor = max(0.2, min(5.0, factor))
            h = min(h_cap, h * factor)
            e_old = max(err, 1e-14)
        else:
            n_rej += 1
            factor = max(0.2, min(0.9, 0.9 * (err ** (-1.0 / q))))
            h *= factor

    return AdaptiveRKResult(
        t=ts,
        y=ys,
        segments=segments,
        accepted_steps=n_acc,
        rejected_steps=n_rej,
        rhs_evals=evals,
    )
