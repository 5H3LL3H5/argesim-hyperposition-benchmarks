"""Blind textbook reconstruction for I_9: Hybrid event loop and saltation matrix."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Sequence


@dataclass(frozen=True)
class GuardSpec:
    """Directed guard g(t, x) = 0 triggering mode transition."""

    name: str
    guard_fn: Callable[[float, Sequence[float]], float]
    direction: int  # -1 falling, +1 rising, 0 both
    reset_fn: Callable[[float, Sequence[float]], tuple[str, list[float], bool]]


@dataclass(frozen=True)
class HybridModeSpec:
    """Smooth ODE mode and its active guards."""

    rhs: Callable[[float, Sequence[float]], Sequence[float]]
    guards: tuple[GuardSpec, ...] = ()


@dataclass(frozen=True)
class HybridEventLog:
    """HyperTime event record (t_macro, micro_step)."""

    t_macro: float
    micro_step: int
    guard_name: str
    from_mode: str
    to_mode: str
    x_minus: tuple[float, ...]
    x_plus: tuple[float, ...]


@dataclass(frozen=True)
class HybridSimulationResult:
    """Result of alg:I_9_hybrid."""

    t: list[float]
    x: list[list[float]]
    modes: list[str]
    events: list[HybridEventLog]


def _brent_root(
    func: Callable[[float], float],
    a: float,
    b: float,
    tol: float,
    maxiter: int = 80,
) -> float:
    fa = func(a)
    fb = func(b)
    if fa == 0.0:
        return a
    if fb == 0.0:
        return b
    if (fa > 0.0) == (fb > 0.0):
        raise ValueError("Root not bracketed")
    if abs(fa) < abs(fb):
        a, b, fa, fb = b, a, fb, fa
    c, fc = a, fa
    d = c
    bisected = True
    for _ in range(maxiter):
        alo, ahi = (a, b) if a < b else (b, a)
        m = alo + 0.5 * (ahi - alo)
        if max(m - alo, ahi - m) <= tol or m == alo or m == ahi:
            return m
        scale = max(abs(fa), abs(fb), abs(fc))
        u, v, w = fa / scale, fb / scale, fc / scale
        s = math.nan
        if u != v and u != w and v != w:
            s = (
                a * (v / (u - v)) * (w / (u - w))
                + b * (u / (v - u)) * (w / (v - w))
                + c * (u / (w - u)) * (v / (w - v))
            )
        elif v != u:
            s = b - (b - a) * (v / (v - u))
        prev = abs(b - c) if bisected else abs(c - d)
        guard = b + 0.75 * (a - b)
        lo_g, hi_g = min(b, guard), max(b, guard)
        if (
            math.isfinite(s)
            and math.isfinite(prev)
            and lo_g < s < hi_g
            and abs(s - b) < 0.5 * prev
            and prev > tol
        ):
            bisected = False
        else:
            s = m
            bisected = True
        fs = func(s)
        if fs == 0.0:
            return s
        d = c
        c, fc = b, fb
        if (fa > 0.0) != (fs > 0.0):
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b, fa, fb = b, a, fb, fa
    return 0.5 * (a + b)


def _hermite_eval(
    s: float,
    h: float,
    y0: Sequence[float],
    f0: Sequence[float],
    y1: Sequence[float],
    f1: Sequence[float],
) -> list[float]:
    om = 1.0 - s
    h00 = (1.0 + 2.0 * s) * om * om
    h10 = s * om * om
    h01 = s * s * (3.0 - 2.0 * s)
    h11 = s * s * (s - 1.0)
    return [
        h00 * y0[i] + h10 * h * f0[i] + h01 * y1[i] + h11 * h * f1[i]
        for i in range(len(y0))
    ]


def _crosses(g_prev: float, g_curr: float, direction: int, eps_tol: float) -> bool:
    if direction <= 0 and g_prev > eps_tol and g_curr <= eps_tol:
        return True
    if direction >= 0 and g_prev < -eps_tol and g_curr >= -eps_tol:
        return True
    return False


def simulate_hybrid(
    modes: dict[str, HybridModeSpec],
    initial_mode: str,
    x0: Sequence[float],
    t_span: tuple[float, float],
    *,
    h_step: float = 0.02,
    eps_ev: float = 1e-12,
    max_events: int = 5000,
    time_events: Sequence[tuple[float, Callable[[float, Sequence[float], str], tuple[str, list[float]]]]] = (),
) -> HybridSimulationResult:
    """Hybrid event loop with dense output, Brent isolation, and restarts (alg:I_9_hybrid)."""
    t0, t_end = float(t_span[0]), float(t_span[1])
    t = t0
    x = [float(v) for v in x0]
    mode = initial_mode

    ts = [t]
    xs = [x[:]]
    mode_hist = [mode]
    events: list[HybridEventLog] = []
    sorted_te = sorted(time_events, key=lambda item: item[0])
    te_idx = 0
    last_ev_t: float | None = None
    micro_k = 0

    while t < t_end:
        while te_idx < len(sorted_te) and sorted_te[te_idx][0] <= t + 1e-15:
            t_ev, te_fn = sorted_te[te_idx]
            te_idx += 1
            new_mode, new_x = te_fn(t_ev, x, mode)
            micro_k = micro_k + 1 if (last_ev_t is not None and abs(t_ev - last_ev_t) <= 1e-14) else 1
            last_ev_t = t_ev
            events.append(
                HybridEventLog(
                    t_macro=t_ev,
                    micro_step=micro_k,
                    guard_name="time_event",
                    from_mode=mode,
                    to_mode=new_mode,
                    x_minus=tuple(x),
                    x_plus=tuple(new_x),
                )
            )
            mode, x = new_mode, new_x

        if t >= t_end:
            break
        t_next_cal = sorted_te[te_idx][0] if te_idx < len(sorted_te) else t_end
        t_bound = min(t_end, t_next_cal)
        h = min(h_step, t_bound - t)
        if t + h == t:
            raise FloatingPointError("Time resolution limit in simulate_hybrid")

        spec = modes[mode]
        f0 = [float(v) for v in spec.rhs(t, x)]
        k2 = [float(v) for v in spec.rhs(t + 0.5 * h, [x[i] + 0.5 * h * f0[i] for i in range(len(x))])]
        k3 = [float(v) for v in spec.rhs(t + 0.5 * h, [x[i] + 0.5 * h * k2[i] for i in range(len(x))])]
        k4 = [float(v) for v in spec.rhs(t + h, [x[i] + h * k3[i] for i in range(len(x))])]
        x_next = [
            x[i] + (h / 6.0) * (f0[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
            for i in range(len(x))
        ]
        f1 = [float(v) for v in spec.rhs(t + h, x_next)]

        # Check all active guards on dense output s in [0, 1]
        best_hit: tuple[float, GuardSpec] | None = None
        for guard in spec.guards:
            # Sample subgrid to detect interior extrema or departures from boundary
            samples = 8
            s_pts = [k / samples for k in range(samples + 1)]
            g_vals = [
                guard.guard_fn(
                    t + s * h, _hermite_eval(s, h, x, f0, x_next, f1)
                )
                for s in s_pts
            ]
            # Handle start on guard surface (|g(0)| <= eps_ev): probe inward
            if abs(g_vals[0]) <= eps_ev:
                probe = 0.5
                while probe >= 2.0**-40:
                    gp = guard.guard_fn(
                        t + probe * h, _hermite_eval(probe, h, x, f0, x_next, f1)
                    )
                    if abs(gp) > eps_ev:
                        s_pts[0] = probe
                        g_vals[0] = gp
                        break
                    probe *= 0.5
            for idx in range(len(s_pts) - 1):
                sa, sb = s_pts[idx], s_pts[idx + 1]
                if sa >= sb:
                    continue
                if _crosses(g_vals[idx], g_vals[idx + 1], guard.direction, eps_ev):
                    s_root = _brent_root(
                        lambda sv, gd=guard: gd.guard_fn(
                            t + sv * h, _hermite_eval(sv, h, x, f0, x_next, f1)
                        ),
                        sa,
                        sb,
                        tol=max(1e-14, eps_ev) / max(h, 1.0),
                    )
                    t_star = t + s_root * h
                    if best_hit is None or t_star < best_hit[0]:
                        best_hit = (t_star, guard)
                    break

        if best_hit is None:
            t = min(t_bound, t + h)
            x = x_next
            ts.append(t)
            xs.append(x[:])
            mode_hist.append(mode)
        else:
            if len(events) >= max_events:
                raise RuntimeError("max_events exceeded in simulate_hybrid")
            t_star, guard = best_hit
            s_star = (t_star - t) / h
            x_minus = _hermite_eval(s_star, h, x, f0, x_next, f1)
            new_mode, x_plus, terminate = guard.reset_fn(t_star, x_minus)
            micro_k = micro_k + 1 if (last_ev_t is not None and abs(t_star - last_ev_t) <= 1e-14) else 1
            last_ev_t = t_star
            events.append(
                HybridEventLog(
                    t_macro=t_star,
                    micro_step=micro_k,
                    guard_name=guard.name,
                    from_mode=mode,
                    to_mode=new_mode,
                    x_minus=tuple(x_minus),
                    x_plus=tuple(x_plus),
                )
            )
            t = t_star
            x = [float(v) for v in x_plus]
            mode = new_mode
            ts.append(t)
            xs.append(x[:])
            mode_hist.append(mode)
            if terminate:
                break

    return HybridSimulationResult(t=ts, x=xs, modes=mode_hist, events=events)


def saltation_matrix(
    f_minus: Sequence[float],
    f_plus: Sequence[float],
    d_reset_dx: Sequence[Sequence[float]],
    grad_g: Sequence[float],
    dg_dt: float = 0.0,
    d_reset_dt: Sequence[float] | None = None,
) -> list[list[float]]:
    """Compute saltation matrix S per satz:I_9_saltation (eq:I_9_saltation)."""
    d_out = len(f_plus)
    d_in = len(f_minus)
    dt_r = [0.0] * d_out if d_reset_dt is None else list(d_reset_dt)
    denom = dg_dt + sum(grad_g[j] * f_minus[j] for j in range(d_in))
    if abs(denom) <= 1e-15:
        raise ZeroDivisionError("Non-transversal event: zero crossing rate")

    dr_f = [
        sum(d_reset_dx[i][j] * f_minus[j] for j in range(d_in)) for i in range(d_out)
    ]
    diff = [f_plus[i] - dr_f[i] - dt_r[i] for i in range(d_out)]
    return [
        [d_reset_dx[i][j] + (diff[i] * grad_g[j]) / denom for j in range(d_in)]
        for i in range(d_out)
    ]
