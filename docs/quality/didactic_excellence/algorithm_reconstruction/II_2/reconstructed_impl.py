"""Blind textbook reconstruction for II_2: Adaptive FSAL step loop & dense output."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Sequence


@dataclass(frozen=True)
class EmbeddedFSALTableau:
    """Butcher tableau for embedded FSAL solver."""

    c: tuple[float, ...]
    a: tuple[tuple[float, ...], ...]
    b_high: tuple[float, ...]
    b_low: tuple[float, ...]
    error_order: int
    alpha_max: float = 5.0
    name: str = "BS3(2)"


BS32 = EmbeddedFSALTableau(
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
    alpha_max=5.0,
    name="BS3(2)",
)

DP54 = EmbeddedFSALTableau(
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
    alpha_max=10.0,
    name="DP5(4)",
)


@dataclass(frozen=True)
class DenseSegment:
    """Cubic Hermite dense output segment (t_n, h_n, y_n, y_{n+1}, f_n, f_{n+1})."""

    t0: float
    h: float
    y0: tuple[float, ...]
    y1: tuple[float, ...]
    f0: tuple[float, ...]
    f1: tuple[float, ...]

    def eval_at(self, t: float) -> list[float]:
        theta = (t - self.t0) / self.h
        om = 1.0 - theta
        h00 = (1.0 + 2.0 * theta) * om * om
        h10 = theta * om * om
        h01 = theta * theta * (3.0 - 2.0 * theta)
        h11 = theta * theta * (theta - 1.0)
        return [
            h00 * self.y0[i]
            + h10 * self.h * self.f0[i]
            + h01 * self.y1[i]
            + h11 * self.h * self.f1[i]
            for i in range(len(self.y0))
        ]


@dataclass(frozen=True)
class AdaptiveFSALResult:
    """Result of alg:II_2_adaptive_fsal."""

    t: list[float]
    y: list[list[float]]
    segments: list[DenseSegment]
    accepted_steps: int
    rejected_steps: int
    rhs_evals: int

    def interpolate(self, t_query: float) -> list[float]:
        if not self.segments:
            return self.y[0][:]
        for seg in self.segments:
            if seg.t0 - 1e-14 <= t_query <= seg.t0 + seg.h + 1e-14:
                return seg.eval_at(t_query)
        raise ValueError(f"Query time {t_query} outside integration span")


def _hypot_rms_error(
    delta: Sequence[float],
    y_old: Sequence[float],
    y_new: Sequence[float],
    atol: float | Sequence[float],
    rtol: float,
) -> float:
    dim = len(delta)
    atol_v = [float(atol)] * dim if isinstance(atol, (int, float)) else list(atol)
    scaled = [
        delta[i] / (atol_v[i] + rtol * max(abs(y_old[i]), abs(y_new[i])))
        for i in range(dim)
    ]
    return math.hypot(*scaled) / math.sqrt(dim)


def solve_adaptive_fsal(
    rhs: Callable[[float, Sequence[float]], Sequence[float]],
    t_span: tuple[float, float],
    y0: Sequence[float],
    tableau: EmbeddedFSALTableau = DP54,
    *,
    atol: float | Sequence[float] = 1e-9,
    rtol: float = 1e-6,
    h0: float | None = None,
    h_min: float = 1e-14,
    h_max: float | None = None,
    max_steps: int = 100_000,
    controller: str = "I",
) -> AdaptiveFSALResult:
    """Adaptive FSAL RK solver supporting I-controller (eq:II_2_i_regler) or PI."""
    t0, t_end = float(t_span[0]), float(t_span[1])
    if t_end <= t0:
        raise ValueError("Require t_end > t0")
    if controller not in {"I", "PI"}:
        raise ValueError("controller must be 'I' or 'PI'")
    h_cap = (t_end - t0) if h_max is None else float(h_max)
    h_raw = (t_end - t0) / 100.0 if h0 is None else float(h0)
    h = min(max(h_raw, h_min), h_cap, t_end - t0)

    t = t0
    y = [float(v) for v in y0]
    dim = len(y)
    s = len(tableau.c)
    q = tableau.error_order
    e_old = 1.0
    n_acc = 0
    n_rej = 0

    k1 = [float(v) for v in rhs(t, y)]
    evals = 1
    ts = [t]
    ys = [y[:]]
    segments: list[DenseSegment] = []

    while t < t_end:
        if n_acc + n_rej >= max_steps:
            raise RuntimeError("max_steps exceeded")
        h = min(h, h_cap, t_end - t)
        if (h < h_min and h < t_end - t) or t + h == t:
            raise FloatingPointError("min_step or time underflow reached")

        ks = [k1]
        for i in range(1, s):
            u_i = y[:]
            row = tableau.a[i]
            for j in range(i):
                a_ij = row[j]
                if a_ij != 0.0:
                    kj = ks[j]
                    for m in range(dim):
                        u_i[m] += h * a_ij * kj[m]
            ks.append([float(v) for v in rhs(t + tableau.c[i] * h, u_i)])
            evals += 1

        y_hi = y[:]
        y_lo = y[:]
        for i in range(s):
            bh = tableau.b_high[i]
            bl = tableau.b_low[i]
            ki = ks[i]
            for m in range(dim):
                y_hi[m] += h * bh * ki[m]
                y_lo[m] += h * bl * ki[m]

        if not (all(math.isfinite(v) for v in y_hi) and all(math.isfinite(v) for v in y_lo)):
            n_rej += 1
            h = max(h_min, 0.2 * h)
            continue

        delta = [y_hi[m] - y_lo[m] for m in range(dim)]
        err = _hypot_rms_error(delta, y, y_hi, atol, rtol)

        if err <= 1.0:
            segments.append(
                DenseSegment(
                    t0=t,
                    h=h,
                    y0=tuple(y),
                    y1=tuple(y_hi),
                    f0=tuple(k1),
                    f1=tuple(ks[-1]),
                )
            )
            t = min(t_end, t + h)
            y = y_hi
            k1 = ks[-1]
            n_acc += 1
            ts.append(t)
            ys.append(y[:])
            if err == 0.0:
                factor = tableau.alpha_max if controller == "I" else 5.0
            elif controller == "I":
                factor = max(0.2, min(tableau.alpha_max, 0.9 * (err ** (-1.0 / q))))
            else:
                factor = max(
                    0.2,
                    min(5.0, 0.9 * (err ** (-0.7 / q)) * (e_old ** (0.4 / q))),
                )
            h = min(h_cap, h * factor)
            e_old = max(err, 1e-14)
        else:
            n_rej += 1
            factor = max(0.2, min(0.9, 0.9 * (err ** (-1.0 / q))))
            h = max(h_min, h * factor)

    return AdaptiveFSALResult(
        t=ts,
        y=ys,
        segments=segments,
        accepted_steps=n_acc,
        rejected_steps=n_rej,
        rhs_evals=evals,
    )
