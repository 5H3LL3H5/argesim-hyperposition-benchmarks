"""Blind textbook reconstruction for II_5: ULP Brent, hybrid event runtime, C13 ZOH."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from typing import Callable, Sequence


@dataclass(frozen=True)
class EventBracket:
    """Bracket at IEEE-754 floating-point resolution limit (alg:II_5_brent_ulp)."""

    lo: float
    hi: float
    flo: float
    fhi: float
    diagnosis: str = "time_resolution"


def brent_bracketed(
    func: Callable[[float], float],
    a: float,
    b: float,
    *,
    tol: float = 1e-12,
    max_iter: int = 100,
    return_bracket: bool = False,
) -> float | EventBracket:
    """Safeguarded Brent-Dekker root finder with scaled IQI and ULP guard."""
    fa = float(func(a))
    fb = float(func(b))
    if fa == 0.0:
        return float(a)
    if fb == 0.0:
        return float(b)
    if (fa > 0.0) == (fb > 0.0):
        raise ValueError("Bracket endpoints must have opposite signs")

    if abs(fa) < abs(fb):
        a, b = b, a
        fa, fb = fb, fa
    c, fc = a, fa
    d = c
    bisected = True
    tol_frac = Fraction(tol)

    for _ in range(max_iter):
        if a < b:
            lo, flo, hi, fhi = a, fa, b, fb
        else:
            lo, flo, hi, fhi = b, fb, a, fa
        mid = lo + 0.5 * (hi - lo)

        if max(abs(mid - lo), abs(hi - mid)) <= tol:
            if (
                Fraction(mid) - Fraction(lo) <= tol_frac
                and Fraction(hi) - Fraction(mid) <= tol_frac
            ):
                return float(mid)

        if mid == lo or mid == hi:
            if return_bracket:
                return EventBracket(lo, hi, flo, fhi, "time_resolution")
            return float(lo if abs(flo) <= abs(fhi) else hi)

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

        previous = abs(b - c) if bisected else abs(c - d)
        g_guard = b + 0.75 * (a - b)
        safe = (
            math.isfinite(s)
            and math.isfinite(previous)
            and min(b, g_guard) < s < max(b, g_guard)
            and abs(s - b) < 0.5 * previous
            and previous > tol
        )
        bisected = not safe
        if bisected:
            s = mid

        fs = float(func(s))
        if fs == 0.0:
            return float(s)
        d = c
        c, fc = b, fb
        if (fa > 0.0) != (fs > 0.0):
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b = b, a
            fa, fb = fb, fa

    raise RuntimeError("IntegrationError: Brent-Dekker exceeded max_iter")


def _unit_interval_roots(c0: float, c1: float, c2: float) -> list[float]:
    """Real roots of c0 + c1*theta + c2*theta^2 = 0 strictly inside (0, 1)."""
    roots: list[float] = []
    if abs(c2) <= 1e-15:
        if abs(c1) > 1e-15:
            r = -c0 / c1
            if 0.0 < r < 1.0:
                roots.append(r)
    else:
        disc = c1 * c1 - 4.0 * c2 * c0
        if disc >= 0.0:
            sq = math.sqrt(disc)
            for r in ((-c1 - sq) / (2.0 * c2), (-c1 + sq) / (2.0 * c2)):
                if 0.0 < r < 1.0:
                    roots.append(r)
    return sorted(set(roots))


def _hermite_eval(
    theta: float,
    dt: float,
    x_l: Sequence[float],
    f_l: Sequence[float],
    x_r: Sequence[float],
    f_r: Sequence[float],
) -> list[float]:
    om = 1.0 - theta
    h00 = (1.0 + 2.0 * theta) * om * om
    h10 = theta * om * om
    h01 = theta * theta * (3.0 - 2.0 * theta)
    h11 = theta * theta * (theta - 1.0)
    return [
        h00 * x_l[i] + h10 * dt * f_l[i] + h01 * x_r[i] + h11 * dt * f_r[i]
        for i in range(len(x_l))
    ]


def _crosses(g_before: float, g_after: float, direction: int, eps_tol: float) -> bool:
    if direction <= 0 and g_before > eps_tol and g_after <= eps_tol:
        return True
    if direction >= 0 and g_before < -eps_tol and g_after >= -eps_tol:
        return True
    return False


@dataclass(frozen=True)
class StateThreshold:
    """Coordinate threshold guard y[coord] - level = 0."""

    name: str
    coord: int
    level: float
    direction: int
    reset_fn: Callable[[float, Sequence[float]], tuple[str, list[float], bool]]


@dataclass(frozen=True)
class StateEvent:
    """General callback guard g(t, y) = 0."""

    name: str
    guard_fn: Callable[[float, Sequence[float]], float]
    direction: int
    reset_fn: Callable[[float, Sequence[float]], tuple[str, list[float], bool]]


@dataclass(frozen=True)
class HybridMode:
    """ODE right-hand side and active event guards."""

    rhs: Callable[[float, Sequence[float]], Sequence[float]]
    guards: tuple[StateThreshold | StateEvent, ...] = ()


@dataclass(frozen=True)
class HybridEventRecord:
    """Superdense HyperTime event log entry."""

    t_macro: float
    microstep: int
    guard_name: str
    from_mode: str
    to_mode: str
    x_minus: tuple[float, ...]
    x_plus: tuple[float, ...]


def simulate_hybrid(
    modes: dict[str, HybridMode],
    initial_mode: str,
    x0: Sequence[float],
    t_span: tuple[float, float],
    *,
    h_step: float = 0.02,
    eps_tol: float = 1e-12,
    max_events: int = 5000,
) -> tuple[list[float], list[list[float]], list[HybridEventRecord]]:
    """Hybrid event localization and runtime loop (alg:II_5_simulate_hybrid)."""
    t, t_end = float(t_span[0]), float(t_span[1])
    x = [float(v) for v in x0]
    mode = initial_mode
    ts = [t]
    xs = [x[:]]
    events: list[HybridEventRecord] = []
    last_t: float | None = None
    micro = 0

    while t < t_end:
        h = min(h_step, t_end - t)
        if t + h == t:
            raise FloatingPointError("Step size underflow in simulate_hybrid")
        spec = modes[mode]
        f_l = [float(v) for v in spec.rhs(t, x)]
        k2 = [float(v) for v in spec.rhs(t + 0.5 * h, [x[i] + 0.5 * h * f_l[i] for i in range(len(x))])]
        k3 = [float(v) for v in spec.rhs(t + 0.5 * h, [x[i] + 0.5 * h * k2[i] for i in range(len(x))])]
        k4 = [float(v) for v in spec.rhs(t + h, [x[i] + h * k3[i] for i in range(len(x))])]
        x_r = [
            x[i] + (h / 6.0) * (f_l[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
            for i in range(len(x))
        ]
        f_r = [float(v) for v in spec.rhs(t + h, x_r)]

        best_hit: tuple[float, StateThreshold | StateEvent, float] | None = None
        for guard in spec.guards:
            if isinstance(guard, StateThreshold):
                idx = guard.coord
                ci = x_r[idx] - x[idx]
                ai = h * f_l[idx]
                bi = h * f_r[idx]
                extrema = _unit_interval_roots(
                    ai,
                    2.0 * (3.0 * ci - 2.0 * ai - bi),
                    3.0 * (ai + bi - 2.0 * ci),
                )
                knots = [0.0] + extrema + [1.0]

                def g_eval(th: float, gd: StateThreshold = guard) -> float:
                    return _hermite_eval(th, h, x, f_l, x_r, f_r)[gd.coord] - gd.level

            else:
                knots = [0.0, 1.0]

                def g_eval(th: float, gd: StateEvent = guard) -> float:
                    return gd.guard_fn(t + th * h, _hermite_eval(th, h, x, f_l, x_r, f_r))

            if abs(g_eval(knots[0])) <= eps_tol:
                probe = 0.5
                while probe >= 2.0**-48:
                    if abs(g_eval(probe)) > eps_tol:
                        knots[0] = probe
                        break
                    probe *= 0.5
            for j in range(len(knots) - 1):
                ta, tb = knots[j], knots[j + 1]
                if ta >= tb:
                    continue
                ga, gb = g_eval(ta), g_eval(tb)
                if _crosses(ga, gb, guard.direction, eps_tol):
                    th_star = brent_bracketed(
                        g_eval, ta, tb, tol=max(1e-14, eps_tol) / max(h, 1.0)
                    )
                    assert isinstance(th_star, float)
                    t_star = t + th_star * h
                    if best_hit is None or t_star < best_hit[0]:
                        best_hit = (t_star, guard, th_star)
                    break

        if best_hit is None:
            t = min(t_end, t + h)
            x = x_r
            ts.append(t)
            xs.append(x[:])
        else:
            if len(events) >= max_events:
                raise RuntimeError("max_events exceeded")
            t_star, guard, th_star = best_hit
            x_minus = _hermite_eval(th_star, h, x, f_l, x_r, f_r)
            new_mode, x_plus, terminate = guard.reset_fn(t_star, x_minus)
            if t_star <= t and x_plus == x and new_mode == mode:
                raise RuntimeError("IntegrationError: hybrid transition made no progress")
            micro = micro + 1 if (last_t is not None and abs(t_star - last_t) <= 1e-14) else 1
            last_t = t_star
            events.append(
                HybridEventRecord(
                    t_macro=t_star,
                    microstep=micro,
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
            if terminate:
                break

    return ts, xs, events


def c13_nonlinear_rhs(
    *,
    mc: float = 100.0,
    ml: float = 1000.0,
    r_rope: float = 10.0,
    g_grav: float = 9.81,
    dc: float = 0.5,
    dl: float = 0.0,
    fc_desired: float = 0.0,
    fd: float = 0.0,
) -> Callable[[float, Sequence[float]], tuple[float, float, float, float]]:
    """Stateless C13 crane nonlinear Euler-Lagrange RHS."""

    def rhs(_t: float, st: Sequence[float]) -> tuple[float, float, float, float]:
        _xc, xc_dot, alpha, alpha_dot = st[0], st[1], st[2], st[3]
        s_a, c_a = math.sin(alpha), math.cos(alpha)
        m11 = mc + ml
        m12 = ml * r_rope * c_a
        m22 = ml * r_rope * r_rope
        det_m = m11 * m22 - m12 * m12
        r1 = (
            ml * r_rope * s_a * alpha_dot * alpha_dot
            + fc_desired
            - dc * xc_dot
            + fd
            - dl * (xc_dot + r_rope * c_a * alpha_dot)
        )
        r2 = (
            -ml * g_grav * r_rope * s_a
            + fd * r_rope * c_a
            - dl * (r_rope * c_a * xc_dot + r_rope * r_rope * alpha_dot)
        )
        return (
            xc_dot,
            (m22 * r1 - m12 * r2) / det_m,
            alpha_dot,
            (m11 * r2 - m12 * r1) / det_m,
        )

    return rhs


def run_c13_zoh_controller(
    y0: Sequence[float],
    *,
    m_obs: Sequence[Sequence[float]],
    d_vec: Sequence[float],
    b_vec: Sequence[float],
    h_gain: Sequence[float],
    v_ff: float,
    x_soll_fn: Callable[[float], float],
    fd_fn: Callable[[float], float],
    dt: float = 0.1,
    t_end: float = 60.0,
    force_max: float = 160.0,
    max_pos: float = 5.0,
    brake_condition: float = 0.01,
    brake_timeout: float = 3.0,
    with_diagnosis: bool = True,
    continuous_guard: bool = False,
) -> dict[str, object]:
    """C13Controller ZOH clocked loop with brake timer & emergency stop (alg:II_5_c13_zoh)."""
    y = [float(v) for v in y0]
    q = [0.0] * len(d_vec)
    fc_soll = 0.0
    n_small = 0
    brake = False
    emerg = False
    n_ticks = int(round(t_end / dt))
    brake_history: list[bool] = []
    emerg_history: list[bool] = []
    trajectory: list[list[float]] = [y[:]]

    for k in range(n_ticks):
        tk = k * dt
        x_soll = x_soll_fn(tk)
        fd_val = fd_fn(tk)

        if with_diagnosis and (abs(y[0]) > max_pos or emerg):
            emerg = True
            brake = True
            fc_soll = 0.0
        else:
            xc = y[0]
            q = [
                sum(m_obs[i][j] * q[j] for j in range(len(q)))
                + d_vec[i] * xc
                + b_vec[i] * fc_soll
                for i in range(len(q))
            ]
            req_raw = v_ff * x_soll - sum(h_gain[j] * q[j] for j in range(len(q)))
            req = max(-force_max, min(force_max, req_raw))
            if k > 0 and abs(fc_soll) < brake_condition and abs(req) < brake_condition:
                n_small += 1
            else:
                n_small = 0
            brake = (n_small * dt) > brake_timeout
            fc_soll = 0.0 if brake else req

        dc_act = 1e5 if brake else 0.5
        rhs = c13_nonlinear_rhs(dc=dc_act, fc_desired=fc_soll, fd=fd_val)
        # Adaptive DP5(4) (rk45) on [t_k, t_{k+1}] with h_max <= 0.01 (alg:II_5_c13_zoh)
        t_sub = tk
        t_seg_end = tk + dt
        h_sub = min(0.01, dt)
        dp_c = (0.0, 0.2, 0.3, 0.8, 8.0 / 9.0, 1.0, 1.0)
        dp_a = (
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
        )
        dp_bh = (
            35.0 / 384.0,
            0.0,
            500.0 / 1113.0,
            125.0 / 192.0,
            -2187.0 / 6784.0,
            11.0 / 84.0,
            0.0,
        )
        dp_bl = (
            5179.0 / 57600.0,
            0.0,
            7571.0 / 16695.0,
            393.0 / 640.0,
            -92097.0 / 339200.0,
            187.0 / 2100.0,
            1.0 / 40.0,
        )
        k1 = rhs(t_sub, y)
        while t_sub < t_seg_end - 1e-14:
            h_sub = min(h_sub, 0.01, t_seg_end - t_sub)
            ks = [k1]
            for st_i in range(1, 7):
                u_i = [
                    y[m] + h_sub * sum(dp_a[st_i][j] * ks[j][m] for j in range(st_i))
                    for m in range(4)
                ]
                ks.append(rhs(t_sub + dp_c[st_i] * h_sub, u_i))
            y_new = [
                y[m] + h_sub * sum(dp_bh[j] * ks[j][m] for j in range(7))
                for m in range(4)
            ]
            y_low = [
                y[m] + h_sub * sum(dp_bl[j] * ks[j][m] for j in range(7))
                for m in range(4)
            ]
            if not all(math.isfinite(val) for val in y_new):
                h_sub *= 0.2
                continue
            err_rms = math.sqrt(
                sum(
                    ((y_new[m] - y_low[m]) / (1e-9 + 1e-6 * max(abs(y[m]), abs(y_new[m]))))
                    ** 2
                    for m in range(4)
                )
                / 4.0
            )
            if err_rms <= 1.0:
                y_prev = y[:]
                t_sub = min(t_seg_end, t_sub + h_sub)
                y = y_new
                k1 = ks[6]
                if with_diagnosis and continuous_guard and not emerg:
                    if abs(y_prev[0]) <= max_pos < abs(y[0]):
                        emerg = True
                        brake = True
                        fc_soll = 0.0
                        y[0] = math.copysign(max_pos, y[0])
                        y[1] = 0.0
                        break
                fac = 10.0 if err_rms == 0.0 else max(0.2, min(5.0, 0.9 * (err_rms**-0.2)))
                h_sub = min(0.01, h_sub * fac)
            else:
                h_sub *= max(0.2, min(0.9, 0.9 * (err_rms**-0.2)))
        brake_history.append(brake)
        emerg_history.append(emerg)
        trajectory.append(y[:])

    return {
        "trajectory": trajectory,
        "brake_history": brake_history,
        "emerg_history": emerg_history,
    }
