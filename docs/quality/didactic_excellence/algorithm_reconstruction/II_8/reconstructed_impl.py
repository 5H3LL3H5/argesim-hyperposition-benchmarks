"""Blind textbook reconstruction for II_8: LIQSSp and mLIQSSp stiff QSS solvers."""

from __future__ import annotations

from dataclasses import dataclass
import heapq
import math
from typing import Sequence


def _eval_poly(coeffs: Sequence[float], s: float) -> float:
    acc = 0.0
    for c in reversed(coeffs):
        acc = acc * s + c
    return acc


def _shift_poly(coeffs: Sequence[float], dt: float) -> list[float]:
    p = len(coeffs) - 1
    if dt == 0.0:
        return list(coeffs)
    out = [0.0] * (p + 1)
    for m in range(p + 1):
        acc = 0.0
        pdt = 1.0
        for j in range(m, p + 1):
            acc += coeffs[j] * math.comb(j, m) * pdt
            pdt *= dt
        out[m] = acc
    return out


def _solve_linear(mat: list[list[float]], rhs: list[float]) -> list[float]:
    n = len(rhs)
    a = [row[:] for row in mat]
    b = rhs[:]
    for k in range(n):
        piv = max(range(k, n), key=lambda r: abs(a[r][k]))
        if abs(a[piv][k]) <= 1e-14:
            raise ZeroDivisionError("Singular linear system in mLIQSS")
        if piv != k:
            a[k], a[piv] = a[piv], a[k]
            b[k], b[piv] = b[piv], b[k]
        inv_p = 1.0 / a[k][k]
        for i in range(k + 1, n):
            f = a[i][k] * inv_p
            for j in range(k, n):
                a[i][j] -= f * a[k][j]
            b[i] -= f * b[k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (b[i] - sum(a[i][j] * x[j] for j in range(i + 1, n))) / a[i][i]
    return x


def _smallest_pos_root(coeffs: Sequence[float]) -> float:
    c = list(coeffs)
    while len(c) > 1 and abs(c[-1]) <= 1e-15:
        c.pop()
    deg = len(c) - 1
    if deg <= 0:
        return math.inf
    if deg == 1:
        r = -c[0] / c[1]
        return r if r > 0.0 else math.inf
    if deg == 2:
        c0, b, a = c[0], c[1], c[2]
        disc = b * b - 4.0 * a * c0
        if disc < 0.0:
            return math.inf
        sq = math.sqrt(disc)
        if b != 0.0:
            w = -0.5 * (b + math.copysign(sq, b))
            cands = [w / a] + ([c0 / w] if w != 0.0 else [])
        else:
            cands = [-sq / (2.0 * a), sq / (2.0 * a)]
        pos = [r for r in cands if r > 0.0 and math.isfinite(r)]
        return min(pos) if pos else math.inf
    bound = 1.0 + max(abs(v) for v in c[:-1]) / abs(c[-1])
    pts = sorted({0.0, bound} | {1.35**k for k in range(-30, 20) if 1.35**k <= bound})
    for i in range(len(pts) - 1):
        fa = _eval_poly(c, pts[i])
        fb = _eval_poly(c, pts[i + 1])
        if pts[i] > 0.0 and abs(fa) <= 1e-15:
            return pts[i]
        if (fa > 0.0) != (fb > 0.0) or fb == 0.0:
            lo, hi = pts[i], pts[i + 1]
            flo = fa
            for _ in range(64):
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


def liqss_single_candidate(
    x_poly: Sequence[float],
    a_ii: float,
    u_poly: Sequence[float],
    dq: float,
    order: int,
    *,
    eps_diag: float = 1e-14,
) -> list[float]:
    """Single-component LIQSSp candidate polynomial (def:II_8_liqss)."""
    d0 = math.factorial(order) * x_poly[order]
    direction = 1.0 if d0 > 0.0 else (-1.0 if d0 < 0.0 else 0.0)
    if direction == 0.0:
        return [x_poly[0]] + list(x_poly[1:order])

    q_fut = x_poly[0] + direction * dq
    # eq:II_8_dfut
    d_fut = (a_ii**order) * q_fut
    for m in range(1, order + 1):
        u_pm = u_poly[order - m] if (order - m) < len(u_poly) else 0.0
        d_fut += (a_ii ** (m - 1)) * math.factorial(order - m) * u_pm

    if d0 * d_fut > 0.0 or abs(a_ii) <= eps_diag:
        return [q_fut] + list(x_poly[1:order])

    # eq:II_8_liqss_poly backward equilibrium matching
    q_cand = [0.0] * order
    u_last = u_poly[order - 1] if (order - 1) < len(u_poly) else 0.0
    q_cand[order - 1] = -u_last / a_ii
    for k in range(order - 2, -1, -1):
        u_k = u_poly[k] if k < len(u_poly) else 0.0
        q_cand[k] = ((k + 1) * q_cand[k + 1] - u_k) / a_ii

    if abs(q_cand[0] - x_poly[0]) <= dq:
        return q_cand
    return [q_fut] + list(x_poly[1:order])


def _solve_mliqss_pair_at_horizon(
    a22: Sequence[Sequence[float]],
    x_pair0: Sequence[float],
    u_pair: Sequence[Sequence[float]],
    horizon: float,
    order: int,
) -> tuple[list[float], list[float]] | None:
    """Solve 2p x 2p linear matching system q_alpha^(m)(H) = x_alpha^(m)(H) (eq:II_8_mliqss_matching)."""
    # Unknown vector: [q_i_0..q_i_{p-1}, q_j_0..q_j_{p-1}]
    # From dx_a/ds = a_{a,i} q_i(s) + a_{a,j} q_j(s) + u_a(s):
    # q_a^(m)(H) = sum_{k=m}^{p-1} (k!/(k-m)!) q_{a,k} H^{k-m}
    # For m == 0: x_a(H) = x_a(0) + sum_{k=0}^{p-1} (a_{a,i} q_{i,k} + a_{a,j} q_{j,k} + u_{a,k}) H^{k+1}/(k+1)
    # For m >= 1: x_a^(m)(H) = sum_{k=m-1}^{p-1} (k!/(k-m+1)!) (a_{a,i} q_{i,k} + a_{a,j} q_{j,k} + u_{a,k}) H^{k-m+1}
    n_eq = 2 * order
    mat = [[0.0] * n_eq for _ in range(n_eq)]
    rhs = [0.0] * n_eq

    for alpha in (0, 1):
        for m in range(order):
            row = alpha * order + m
            # LHS q_alpha^(m)(H)
            for k in range(m, order):
                coeff_q = math.factorial(k) / math.factorial(k - m) * (horizon ** (k - m))
                mat[row][alpha * order + k] += coeff_q

            if m == 0:
                rhs[row] = x_pair0[alpha]
                for k in range(order):
                    u_ak = u_pair[alpha][k] if k < len(u_pair[alpha]) else 0.0
                    factor = (horizon ** (k + 1)) / (k + 1)
                    rhs[row] += factor * u_ak
                    mat[row][0 * order + k] -= factor * a22[alpha][0]
                    mat[row][1 * order + k] -= factor * a22[alpha][1]
            else:
                for k in range(m - 1, order):
                    u_ak = u_pair[alpha][k] if k < len(u_pair[alpha]) else 0.0
                    factor = (
                        math.factorial(k)
                        / math.factorial(k - m + 1)
                        * (horizon ** (k - m + 1))
                    )
                    rhs[row] += factor * u_ak
                    mat[row][0 * order + k] -= factor * a22[alpha][0]
                    mat[row][1 * order + k] -= factor * a22[alpha][1]

    try:
        sol = _solve_linear(mat, rhs)
    except ZeroDivisionError:
        return None
    return sol[:order], sol[order:]


def bounded_coupled_update(
    a22: Sequence[Sequence[float]],
    x_pair0: Sequence[float],
    u_pair: Sequence[Sequence[float]],
    dq_pair: Sequence[float],
    h_rem: float,
    order: int,
) -> tuple[list[float], list[float]] | None:
    """72-step bisection on H in (0, t_end - t] for band admissibility (ch18)."""
    if h_rem <= 0.0:
        return None
    sol = _solve_mliqss_pair_at_horizon(a22, x_pair0, u_pair, h_rem, order)
    if sol is not None:
        if (
            abs(sol[0][0] - x_pair0[0]) <= dq_pair[0]
            and abs(sol[1][0] - x_pair0[1]) <= dq_pair[1]
        ):
            return sol

    h_min_limit = 1024.0 * (2.0**-52) * max(1.0, h_rem)
    h = h_rem
    for _ in range(72):
        h *= 0.5
        if h <= h_min_limit:
            break
        cand = _solve_mliqss_pair_at_horizon(a22, x_pair0, u_pair, h, order)
        if cand is not None:
            if (
                abs(cand[0][0] - x_pair0[0]) <= dq_pair[0]
                and abs(cand[1][0] - x_pair0[1]) <= dq_pair[1]
            ):
                return cand
    return None


@dataclass(frozen=True)
class MLIQSSResult:
    """Output of alg:II_8_mliqss."""

    t: list[float]
    x: list[list[float]]
    events_count: int
    pair_updates: int


def simulate_mliqss_linear(
    a_mat: Sequence[Sequence[float]],
    u_const: Sequence[float],
    y0: Sequence[float],
    t_span: tuple[float, float],
    dq: float | Sequence[float],
    *,
    order: int = 2,
    tol_cpl: float = 0.05,
    max_events: int = 200_000,
) -> MLIQSSResult:
    """Linear stiff simulator using LIQSSp / mLIQSSp pair matching (alg:II_8_mliqss)."""
    if order not in {1, 2, 3}:
        raise ValueError("mLIQSS order must be in {1, 2, 3}")
    t0, t_end = float(t_span[0]), float(t_span[1])
    dim = len(y0)
    dq_vec = [float(dq)] * dim if isinstance(dq, (int, float)) else [float(v) for v in dq]

    # Cached row scales S_i = max(1, ||J_{i,:}||_inf) for O(N) pair detection
    row_scales = [max(1.0, max((abs(v) for v in a_mat[i]), default=0.0)) for i in range(dim)]
    adj = [
        [j for j in range(dim) if j != i and a_mat[i][j] != 0.0] for i in range(dim)
    ]

    t = t0
    x_polys = [[float(y0[i])] + [0.0] * order for i in range(dim)]
    q_polys = [[float(y0[i])] + [0.0] * (order - 1) for i in range(dim)]
    q_ref = [q_polys[i][:] for i in range(dim)]
    versions = [0] * dim
    heap: list[tuple[float, int, int]] = []

    def external_u(idx: int) -> list[float]:
        u_p = [float(u_const[idx])] + [0.0] * (order - 1)
        for j in adj[idx]:
            aij = a_mat[idx][j]
            for m in range(order):
                u_p[m] += aij * q_polys[j][m]
        return u_p

    def update_x_poly(idx: int) -> None:
        u_p = external_u(idx)
        aii = a_mat[idx][idx]
        new_x = [x_polys[idx][0]]
        for m in range(1, order + 1):
            rhs_coeff = aii * q_polys[idx][m - 1] + u_p[m - 1]
            new_x.append(rhs_coeff / m)
        x_polys[idx] = new_x

    def schedule_comp(idx: int) -> None:
        versions[idx] += 1
        # Min of band crossing |x_k - q_k^-| = dq_k and direction change d_hat(s) = 0
        diff = [
            x_polys[idx][m] - (q_ref[idx][m] if m < len(q_ref[idx]) else 0.0)
            for m in range(order + 1)
        ]
        dp = diff[:]
        dp[0] -= dq_vec[idx]
        dm = diff[:]
        dm[0] += dq_vec[idx]
        dt_band = min(_smallest_pos_root(dp), _smallest_pos_root(dm))
        # Direction change: x_idx^(p)(s) = 0 -> deriv of order p
        # x^(p)(s) is linear in s if order+1 coeffs? Wait: x has degree p, so x^(p) is constant!
        # Next derivative change for x' = 0 is degree p-1 polynomial
        x_deriv = [m * x_polys[idx][m] for m in range(1, order + 1)]
        dt_dir = _smallest_pos_root(x_deriv) if order >= 2 else math.inf
        dt_ev = min(dt_band, dt_dir)
        if math.isfinite(dt_ev):
            heapq.heappush(heap, (t + dt_ev, idx, versions[idx]))

    for i in range(dim):
        update_x_poly(i)
    for i in range(dim):
        q_polys[i] = liqss_single_candidate(
            x_polys[i], a_mat[i][i], external_u(i), dq_vec[i], order
        )
        q_ref[i] = [x_polys[i][0]] + q_polys[i][1:]
    for i in range(dim):
        update_x_poly(i)
        schedule_comp(i)

    ts = [t]
    xs = [[x_polys[i][0] for i in range(dim)]]
    events = 0
    pair_updates = 0

    while heap:
        t_next, idx0, ver0 = heapq.heappop(heap)
        if ver0 != versions[idx0]:
            continue
        if t_next > t_end:
            break
        if events >= max_events:
            raise RuntimeError("max_events exceeded in simulate_mliqss_linear")

        due = {idx0}
        while heap and abs(heap[0][0] - t_next) <= 1e-15:
            _, idx_o, ver_o = heapq.heappop(heap)
            if ver_o == versions[idx_o]:
                due.add(idx_o)

        dt_el = t_next - t
        t = t_next
        # Shift all components to current time t (since dense pair lookup uses row i)
        for k in range(dim):
            x_polys[k] = _shift_poly(x_polys[k], dt_el)
            q_polys[k] = _shift_poly(q_polys[k], dt_el)
            q_ref[k] = _shift_poly(q_ref[k], dt_el)

        # Step 1: single LIQSS candidates
        cands: dict[int, list[float]] = {}
        deltas: dict[int, float] = {}
        for i in sorted(due):
            cand = liqss_single_candidate(
                x_polys[i], a_mat[i][i], external_u(i), dq_vec[i], order
            )
            cands[i] = cand
            deltas[i] = max(abs(cand[m] - q_polys[i][m]) for m in range(order))

        # Step 2: O(N) pair detection & mLIQSS matching
        paired: set[int] = set()
        updated = set(due)
        for i in sorted(due):
            if i in paired or deltas[i] == 0.0:
                continue
            s_i = row_scales[i]
            best_j = -1
            best_score = 0.0
            for j in adj[i]:
                if j in paired:
                    continue
                if (
                    abs(a_mat[i][j]) > tol_cpl * s_i
                    and abs(a_mat[j][i]) > tol_cpl * row_scales[j]
                ):
                    score = abs(a_mat[i][j] * a_mat[j][i])
                    if score > best_score:
                        best_score = score
                        best_j = j
            if best_j >= 0:
                j = best_j
                u_i_ext = [float(u_const[i])] + [0.0] * (order - 1)
                u_j_ext = [float(u_const[j])] + [0.0] * (order - 1)
                for k in adj[i]:
                    if k != j:
                        for m in range(order):
                            u_i_ext[m] += a_mat[i][k] * q_polys[k][m]
                for k in adj[j]:
                    if k != i:
                        for m in range(order):
                            u_j_ext[m] += a_mat[j][k] * q_polys[k][m]
                a22 = [[a_mat[i][i], a_mat[i][j]], [a_mat[j][i], a_mat[j][j]]]
                pair_sol = bounded_coupled_update(
                    a22,
                    [x_polys[i][0], x_polys[j][0]],
                    [u_i_ext, u_j_ext],
                    [dq_vec[i], dq_vec[j]],
                    t_end - t,
                    order,
                )
                if pair_sol is not None:
                    q_polys[i], q_polys[j] = pair_sol
                    q_ref[i] = [x_polys[i][0]] + q_polys[i][1:]
                    q_ref[j] = [x_polys[j][0]] + q_polys[j][1:]
                    paired.update((i, j))
                    updated.update((i, j))
                    pair_updates += 1

        for i in sorted(due):
            if i not in paired:
                q_polys[i] = cands[i]
                q_ref[i] = [x_polys[i][0]] + q_polys[i][1:]

        affected = set(updated)
        for i in updated:
            for k in range(dim):
                if a_mat[k][i] != 0.0:
                    affected.add(k)

        for k in sorted(affected):
            update_x_poly(k)
            schedule_comp(k)

        events += len(due)
        ts.append(t)
        xs.append([x_polys[i][0] for i in range(dim)])

    if t < t_end:
        rem = t_end - t
        ts.append(t_end)
        xs.append([_eval_poly(x_polys[i], rem) for i in range(dim)])

    return MLIQSSResult(t=ts, x=xs, events_count=events, pair_updates=pair_updates)
