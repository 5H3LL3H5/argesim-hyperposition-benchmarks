"""Blind textbook reconstruction for II_7: Event-driven QSSp simulator (p in 1..4)."""

from __future__ import annotations

from dataclasses import dataclass
import heapq
import math
from typing import Callable, Sequence


class TaylorPoly:
    """Truncated Taylor polynomial sum_{m=0}^{deg} c[m] * s^m for QSSp."""

    __slots__ = ("coeffs",)

    def __init__(self, coeffs: Sequence[float]) -> None:
        self.coeffs = [float(v) for v in coeffs]

    @property
    def order(self) -> int:
        return len(self.coeffs)

    def eval(self, s: float) -> float:
        res = 0.0
        for c in reversed(self.coeffs):
            res = res * s + c
        return res

    def __add__(self, other: TaylorPoly | float | int) -> TaylorPoly:
        if isinstance(other, (int, float)):
            out = self.coeffs[:]
            out[0] += float(other)
            return TaylorPoly(out)
        n = max(len(self.coeffs), len(other.coeffs))
        return TaylorPoly(
            [
                (self.coeffs[i] if i < len(self.coeffs) else 0.0)
                + (other.coeffs[i] if i < len(other.coeffs) else 0.0)
                for i in range(n)
            ]
        )

    def __radd__(self, other: float | int) -> TaylorPoly:
        return self + other

    def __sub__(self, other: TaylorPoly | float | int) -> TaylorPoly:
        if isinstance(other, (int, float)):
            out = self.coeffs[:]
            out[0] -= float(other)
            return TaylorPoly(out)
        n = max(len(self.coeffs), len(other.coeffs))
        return TaylorPoly(
            [
                (self.coeffs[i] if i < len(self.coeffs) else 0.0)
                - (other.coeffs[i] if i < len(other.coeffs) else 0.0)
                for i in range(n)
            ]
        )

    def __rsub__(self, other: float | int) -> TaylorPoly:
        return (-self) + other

    def __neg__(self) -> TaylorPoly:
        return TaylorPoly([-v for v in self.coeffs])

    def __mul__(self, other: TaylorPoly | float | int) -> TaylorPoly:
        if isinstance(other, (int, float)):
            f = float(other)
            return TaylorPoly([v * f for v in self.coeffs])
        n = len(self.coeffs)
        out = [0.0] * n
        for i in range(n):
            for j in range(min(len(other.coeffs), n - i)):
                out[i + j] += self.coeffs[i] * other.coeffs[j]
        return TaylorPoly(out)

    def __rmul__(self, other: float | int) -> TaylorPoly:
        return self * other


def shift_polynomial(coeffs: Sequence[float], dt: float) -> list[float]:
    """Re-anchor Taylor polynomial at s0 = dt via binomial formula (eq:II_7_shift)."""
    p = len(coeffs) - 1
    if dt == 0.0:
        return list(coeffs)
    out = [0.0] * (p + 1)
    for m in range(p + 1):
        acc = 0.0
        pow_dt = 1.0
        for j in range(m, p + 1):
            acc += coeffs[j] * math.comb(j, m) * pow_dt
            pow_dt *= dt
        out[m] = acc
    return out


def _eval_poly(coeffs: Sequence[float], s: float) -> float:
    acc = 0.0
    for c in reversed(coeffs):
        acc = acc * s + c
    return acc


def _smallest_positive_root_poly(coeffs: Sequence[float]) -> float:
    """Find smallest strictly positive real root of sum_{m=0}^d c[m] s^m = 0."""
    # Trim trailing near-zeros
    c = list(coeffs)
    while len(c) > 1 and abs(c[-1]) <= 1e-15:
        c.pop()
    deg = len(c) - 1
    if deg <= 0:
        return math.inf
    if deg == 1:
        if c[1] == 0.0:
            return math.inf
        r = -c[0] / c[1]
        return r if r > 0.0 else math.inf
    if deg == 2:
        # Cancellation-safe quadratic formula (ch17 sec:II_7_wurzeln)
        c_val, b_val, a_val = c[0], c[1], c[2]
        disc = b_val * b_val - 4.0 * a_val * c_val
        if disc < 0.0:
            return math.inf
        sq = math.sqrt(disc)
        if b_val != 0.0:
            w = -0.5 * (b_val + math.copysign(sq, b_val))
            candidates = [w / a_val] + ([c_val / w] if w != 0.0 else [])
        else:
            candidates = [-sq / (2.0 * a_val), sq / (2.0 * a_val)]
        pos = [r for r in candidates if r > 0.0 and math.isfinite(r)]
        return min(pos) if pos else math.inf

    # For deg 3 or 4: isolate via derivative extrema + bracketed bisection
    deriv = [m * c[m] for m in range(1, deg + 1)]
    crit: list[float] = [0.0]
    # Find positive critical points by recursive solver on derivative
    # Gather up to 2 critical points by sampling / recursive root of deriv
    if deg == 3:
        r_d = _smallest_positive_root_poly(deriv)
        if math.isfinite(r_d):
            crit.append(r_d)
        # Also check second root of quadratic derivative
        c_d, b_d, a_d = deriv[0], deriv[1], deriv[2]
        disc = b_d * b_d - 4.0 * a_d * c_d
        if disc >= 0.0:
            sq = math.sqrt(disc)
            for rr in ((-b_d - sq) / (2.0 * a_d), (-b_d + sq) / (2.0 * a_d)):
                if rr > 0.0:
                    crit.append(rr)
    else:
        # Sample critical regions logarithmically and linearly for deg == 4
        for exp in range(-12, 10):
            crit.append(10.0**exp)
    # Upper Cauchy bound on positive roots
    bound = 1.0 + max(abs(v) for v in c[:-1]) / abs(c[-1])
    pts = sorted({p for p in crit if 0.0 <= p <= bound} | {0.0, bound})
    # Add fine geometric grid near 0 to guarantee sign isolation
    for k in range(-30, 20):
        val = 1.4**k
        if val <= bound:
            pts.append(val)
    pts = sorted(set(pts))

    f0 = c[0]
    for idx in range(len(pts) - 1):
        a_pt, b_pt = pts[idx], pts[idx + 1]
        if b_pt <= 0.0:
            continue
        fa = _eval_poly(c, a_pt) if a_pt > 0.0 else f0
        fb = _eval_poly(c, b_pt)
        if a_pt > 0.0 and abs(fa) <= 1e-15:
            return a_pt
        if (fa > 0.0) != (fb > 0.0) or fb == 0.0:
            lo, hi = a_pt, b_pt
            flo = fa
            for _ in range(70):
                mid = 0.5 * (lo + hi)
                if mid == lo or mid == hi:
                    break
                fm = _eval_poly(c, mid)
                if fm == 0.0:
                    return mid
                if (flo > 0.0) != (fm > 0.0):
                    hi = mid
                else:
                    lo, flo = mid, fm
            res = 0.5 * (lo + hi)
            if res > 0.0:
                return res
    return math.inf


def next_quantization_time(
    x_coeffs: Sequence[float],
    q_coeffs: Sequence[float],
    dq: float,
) -> float:
    """Earliest positive root of |x_i(s) - q_i(s)| = dq (eq:II_7_root_eq)."""
    p = len(x_coeffs) - 1
    diff = [
        x_coeffs[m] - (q_coeffs[m] if m < len(q_coeffs) else 0.0) for m in range(p + 1)
    ]
    diff_plus = diff[:]
    diff_plus[0] -= dq
    diff_minus = diff[:]
    diff_minus[0] += dq
    r1 = _smallest_positive_root_poly(diff_plus)
    r2 = _smallest_positive_root_poly(diff_minus)
    return min(r1, r2)


@dataclass(frozen=True)
class QSSResult:
    """Output of alg:II_7_qss."""

    t: list[float]
    x: list[list[float]]
    events_count: int
    component_updates: list[int]


def simulate_qss(
    rhs_poly: Sequence[Callable[[Sequence[TaylorPoly]], TaylorPoly]],
    y0: Sequence[float],
    t_span: tuple[float, float],
    dq: float | Sequence[float],
    *,
    order: int = 2,
    dependencies: Sequence[Sequence[int]] | None = None,
    relative_quantum: float = 0.0,
    max_events: int = 200_000,
) -> QSSResult:
    """Event-driven QSSp simulator (p in 1..4) with versioning (alg:II_7_qss)."""
    if order not in {1, 2, 3, 4}:
        raise ValueError("QSS order p must be in {1, 2, 3, 4}")
    t0, t_end = float(t_span[0]), float(t_span[1])
    dim = len(y0)
    dq_min = [float(dq)] * dim if isinstance(dq, (int, float)) else [float(v) for v in dq]
    deps = (
        [list(range(dim)) for _ in range(dim)]
        if dependencies is None
        else [list(d) for d in dependencies]
    )

    t = t0
    x_polys: list[list[float]] = [[float(y0[i])] + [0.0] * order for i in range(dim)]
    q_polys: list[list[float]] = [[float(y0[i])] + [0.0] * (order - 1) for i in range(dim)]
    dq_curr = [
        max(dq_min[i], relative_quantum * abs(y0[i])) for i in range(dim)
    ]
    versions = [0] * dim
    heap: list[tuple[float, int, int]] = []

    def recompute_state_poly(idx: int) -> None:
        q_tp = [TaylorPoly(q_polys[k]) for k in range(dim)]
        r_tp = rhs_poly[idx](q_tp)
        new_x = [x_polys[idx][0]]
        for m in range(1, order + 1):
            rm1 = r_tp.coeffs[m - 1] if (m - 1) < len(r_tp.coeffs) else 0.0
            new_x.append(rm1 / m)
        x_polys[idx] = new_x

    # Bootstrap: Picard-Taylor iteration up to order p so q_polys matches first p derivatives
    for _ in range(order):
        for i in range(dim):
            recompute_state_poly(i)
        for i in range(dim):
            q_polys[i] = x_polys[i][:order]
    for i in range(dim):
        recompute_state_poly(i)
        dt_next = next_quantization_time(x_polys[i], q_polys[i], dq_curr[i])
        if math.isfinite(dt_next):
            heapq.heappush(heap, (t + dt_next, i, versions[i]))

    ts = [t]
    xs = [[x_polys[i][0] for i in range(dim)]]
    updates = [0] * dim
    total_events = 0

    while heap:
        t_next, idx_first, ver_first = heapq.heappop(heap)
        if ver_first != versions[idx_first]:
            continue
        if t_next > t_end:
            break
        if total_events >= max_events:
            raise RuntimeError("max_events exceeded in simulate_qss")

        due_set = {idx_first}
        while heap and abs(heap[0][0] - t_next) <= 1e-15:
            _, idx_other, ver_other = heapq.heappop(heap)
            if ver_other == versions[idx_other]:
                due_set.add(idx_other)

        dt_el = t_next - t
        t = t_next
        affected = set(due_set)
        for i in due_set:
            affected.update(deps[i])

        # Phase 1: shift affected polynomials and update quantized outputs for due indices
        for j in affected:
            x_polys[j] = shift_polynomial(x_polys[j], dt_el)
            q_polys[j] = shift_polynomial(q_polys[j], dt_el)
        for i in due_set:
            q_polys[i] = x_polys[i][:order]
            dq_curr[i] = max(dq_min[i], relative_quantum * abs(x_polys[i][0]))
            updates[i] += 1
            total_events += 1

        # Phase 2: recompute RHS Taylor coeffs and reschedule
        for j in sorted(affected):
            recompute_state_poly(j)
            versions[j] += 1
            dt_ev = next_quantization_time(x_polys[j], q_polys[j], dq_curr[j])
            if math.isfinite(dt_ev):
                heapq.heappush(heap, (t + dt_ev, j, versions[j]))

        ts.append(t)
        xs.append([x_polys[i][0] for i in range(dim)])

    # Evaluate final state at t_end
    if t < t_end:
        rem = t_end - t
        ts.append(t_end)
        xs.append([_eval_poly(x_polys[i], rem) for i in range(dim)])

    return QSSResult(t=ts, x=xs, events_count=total_events, component_updates=updates)
