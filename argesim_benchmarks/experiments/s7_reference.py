"""Isolated S7 reconstruction reference. No solver coupling or network I/O.

All numerics are FP64. For incoming mass S, optimization uses p=f/S and
alpha=a/S. Target moments are divided by S, and the objective is
  (B p_new - target/S)' W (B p_new - target/S)
  + entropy_weight H(p_new|w) + regularization ||alpha||^2.
An entropy_budget is in the original H(f|w) units: its normalized value is
budget/S. A trust_radius is a population-space Euclidean radius in f units.
This explicit normalization is part of the API, not an implicit unit change.

QP solutions use deterministic active-set enumeration. Nonlinear solutions
use SLSQP only as a candidate generator, then independently check actual
feasibility and KKT conditions. Invalid baselines raise; invalid proposals or
uncertified solves return the unchanged valid baseline with FALLBACK status.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from itertools import combinations, product
import math
from typing import Any

import numpy as np
from scipy.optimize import minimize, nnls, root, NonlinearConstraint

FP = np.finfo(np.float64).eps
PRIMAL_TOL = 3e-12
KKT_TOL = 2e-8
ACTIVE_TOL = 2e-8


class ContractError(ValueError):
    """The classical baseline, convention, or configuration is invalid."""


@dataclass(frozen=True)
class Convention:
    pressure_gauge: str = "absolute_kinetic"
    force_scheme: str = "unforced"
    time_location: str = "same_face_same_time"
    units: str = "lattice_density"
    equation_of_state: str = "isothermal_cs2_1_over_3"


@dataclass(frozen=True)
class Stencil:
    name: str
    velocities: np.ndarray
    N: np.ndarray
    B: np.ndarray
    weights: np.ndarray

    @property
    def C(self):
        # Independent rows; normal momentum duplicates mass on this face.
        return np.vstack((np.ones(len(self.velocities)), self.velocities[:, 1:].T))


def _readonly(x):
    a = np.array(x, dtype=np.float64)
    a.flags.writeable = False
    return a


def d2q9():
    return Stencil(
        "D2Q9",
        _readonly([[1, 0], [1, 1], [1, -1]]),
        _readonly([[-2], [1], [1]]),
        _readonly([[0, 1, 1]]),
        _readonly([1 / 9, 1 / 36, 1 / 36]),
    )


def d3q27():
    yz = np.array(list(product((-1, 0, 1), repeat=2)), dtype=np.float64)
    y, z = yz.T
    b0, b1, b2 = (
        np.array(a, dtype=np.float64)
        for a in ((0, 1, 0), (-0.5, 0, 0.5), (0.5, -1, 0.5))
    )
    N = np.column_stack(
        [
            np.kron(a, b)
            for a, b in ((b2, b0), (b0, b2), (b1, b1), (b2, b1), (b1, b2), (b2, b2))
        ]
    )
    B = np.array([y * y, z * z, y * z, y * y * z, y * z * z, y * y * z * z])
    w1 = np.array([1 / 6, 2 / 3, 1 / 6])
    return Stencil(
        "D3Q27",
        _readonly(np.column_stack((np.ones(9), yz))),
        _readonly(N),
        _readonly(B),
        _readonly(np.kron(w1, w1) / 6),
    )


D2, D27 = d2q9(), d3q27()


def _array(x, shape=None):
    a = np.asarray(x, dtype=np.float64)
    if shape is not None and a.shape != shape:
        raise ContractError(f"shape {a.shape}, expected {shape}")
    if not np.all(np.isfinite(a)):
        raise ContractError("nonfinite array")
    return a.copy()


def entropy(f, w):
    """H(f|w), including the continuous 0 log 0 = 0 convention."""
    f, w = _array(f), _array(w)
    if f.shape != w.shape or np.any(f < 0) or np.any(w <= 0):
        raise ContractError("entropy requires f>=0 and w>0 with matching shape")
    terms = [
        float(x) * (math.log(float(x)) - math.log(float(y)))
        for x, y in zip(f, w)
        if x > 0
    ]
    return math.fsum(terms)


def entropy_difference(new, old, w):
    """Stable H(new|w)-H(old|w), including actual FP64 mass drift."""
    new, old, w = _array(new), _array(old), _array(w)
    if (
        new.shape != old.shape
        or new.shape != w.shape
        or np.any(new < 0)
        or np.any(old < 0)
        or np.any(w <= 0)
    ):
        raise ContractError("invalid entropy-difference arguments")
    terms = []
    for x, y, wi in zip(map(float, new), map(float, old), map(float, w)):
        if x == y:
            terms.append(0.0)
        elif y == 0:
            terms.append(x * (math.log(x) - math.log(wi)))
        elif x == 0:
            terms.append(-y * (math.log(y) - math.log(wi)))
        else:
            d = x - y
            lr = math.log1p(d / y) if abs(d) <= 0.5 * y else math.log(x) - math.log(y)
            terms.append(d * (math.log(y) - math.log(wi)) + x * lr)
    return math.fsum(terms)


def invariant_vector(stencil, f):
    f = _array(f, (len(stencil.weights),))
    return np.array(
        [
            math.fsum(float(ci) * float(fi) for ci, fi in zip(row, f))
            for row in stencil.C
        ],
        dtype=np.float64,
    )


def normal_flux(stencil, f, lattice_speed=1.0):
    """Incoming contribution for n=e_x: mass, normal and tangential momentum."""
    c = float(lattice_speed)
    if not math.isfinite(c) or c <= 0:
        raise ContractError("invalid lattice speed")
    m = invariant_vector(stencil, f)
    with np.errstate(over="ignore", invalid="ignore"):
        out = np.r_[c * m[0], c * c * m]
    if not np.all(np.isfinite(out)):
        raise ContractError("physical flux overflow")
    return out


@dataclass
class Result:
    populations: np.ndarray
    amplitudes: np.ndarray
    status: str
    reason: str
    diagnostics: dict[str, Any] = field(default_factory=dict)

    @property
    def is_optimal(self):
        return self.status in {"OPTIMAL", "OPTIMAL_ROUNDOFF_RETREAT"}


def _baseline(
    stencil,
    f,
    eps,
    *,
    expected_flux=None,
    fixed_flux=None,
    convention=None,
    expected_convention=None,
    lattice_speed=1.0,
):
    f = _array(f, (len(stencil.weights),))
    eps = float(eps)
    if not math.isfinite(eps) or eps < 0 or np.any(f < eps):
        raise ContractError("invalid classical baseline or population floor")
    try:
        S = math.fsum(map(float, f))
    except OverflowError as exc:
        raise ContractError("baseline mass overflow") from exc
    if not math.isfinite(S):
        raise ContractError("baseline mass overflow")
    if (convention is None) != (expected_convention is None):
        raise ContractError("both convention records are required for comparison")
    if convention is not None and convention != expected_convention:
        raise ContractError("pressure/force/time/unit/EOS convention mismatch")
    if expected_flux is not None:
        calculated = normal_flux(stencil, f, lattice_speed)
        fixed = (
            np.zeros_like(calculated)
            if fixed_flux is None
            else _array(fixed_flux, calculated.shape)
        )
        desired = _array(expected_flux, calculated.shape)
        actual = calculated + fixed
        if not np.all(np.isfinite(actual)):
            raise ContractError("full baseline flux overflow")
        tol = (
            128
            * FP
            * np.maximum(
                np.abs(calculated) + np.abs(fixed) + np.abs(desired),
                np.finfo(float).tiny,
            )
        )
        if np.any(np.abs(actual - desired) > tol):
            raise ContractError(
                "classical normal flux incompatible; correction cannot repair it"
            )
    elif fixed_flux is not None:
        raise ContractError("fixed flux supplied without an agreed total flux")
    return f, S


def _unchanged(stencil, f, status, reason, **diag):
    return Result(
        f.copy(),
        np.zeros(stencil.N.shape[1], dtype=np.float64),
        status,
        reason,
        {"scope": "isolated_algebra", **diag},
    )


def _kernel_exact(A):
    """Small exact-rational RREF, used only to remove forced-zero directions."""
    a = [[Fraction(float(x)) for x in row] for row in np.asarray(A)]
    n = len(a[0])
    pivots = []
    r = 0
    for j in range(n):
        q = next((k for k in range(r, len(a)) if a[k][j]), None)
        if q is None:
            continue
        a[r], a[q] = a[q], a[r]
        d = a[r][j]
        a[r] = [v / d for v in a[r]]
        for k in range(len(a)):
            if k != r:
                d = a[k][j]
                a[k] = [v - d * w for v, w in zip(a[k], a[r])]
        pivots.append(j)
        r += 1
        if r == len(a):
            break
    free = [j for j in range(n) if j not in pivots]
    K = np.zeros((n, len(free)), dtype=np.float64)
    for k, j in enumerate(free):
        K[j, k] = 1
        for row, pivot in enumerate(pivots):
            K[pivot, k] = float(-a[row][j])
    return K


def _directions(stencil, f, eps):
    """Restrict to the relative interior of the first-moment polytope.

    Only exact zero residual populations establish an exposed face. Merely
    small populations are never classified as forced zeros.
    """
    at_floor = f == eps
    allowed = np.ones(len(f), dtype=bool)
    if np.all(at_floor):
        allowed[:] = False
    else:
        for v in stencil.velocities[:, 1:].T:
            for sign in (-1, 1):
                if np.all(at_floor[v != sign]):
                    allowed &= v == sign
    if np.all(allowed):
        return stencil.N.copy(), np.eye(stencil.N.shape[1]), allowed
    K = np.zeros((len(f), 0))
    if np.any(allowed):
        Ks = _kernel_exact(stencil.C[:, allowed])
        K = np.zeros((len(f), Ks.shape[1]))
        K[allowed] = Ks
    T = np.linalg.lstsq(stencil.N, K, rcond=None)[0]
    return K, T, allowed


@dataclass
class _Problem:
    stencil: Stencil
    f: np.ndarray
    S: float
    eps: float
    p: np.ndarray
    K: np.ndarray
    T: np.ndarray
    allowed: np.ndarray
    B: np.ndarray
    target: np.ndarray
    W: np.ndarray
    lam: float
    mu: float
    cap: float | None
    radius: float | None
    zero_budget: bool
    attempts: list = field(default_factory=list)

    def state(self, z):
        return self.p + self.K @ z

    def h(self, z):
        return entropy(self.state(z), self.stencil.weights)

    def entropy_grad_hess(self, z):
        f = self.state(z)
        # Smooth extension is for candidate generation outside the feasible
        # set only. No final entropy certificate uses this extension at zero.
        q = np.maximum(f[self.allowed], 1e-100)
        k = self.K[self.allowed]
        grad = k.T @ (np.log(q) - np.log(self.stencil.weights[self.allowed]) + 1)
        hess = (k.T / q) @ k
        return grad, hess

    def exact_entropy_grad(self, state):
        q = state[self.allowed]
        movable = np.any(self.K[self.allowed] != 0, axis=1)
        if np.any(q[movable] <= 0):
            raise ArithmeticError(
                "entropy derivative at a movable zero population is not finite"
            )
        q = q[movable]
        k = self.K[self.allowed][movable]
        return k.T @ (
            np.log(q) - np.log(self.stencil.weights[self.allowed][movable]) + 1
        )

    def exact_gradient(self, z, state):
        D = self.B @ self.K
        grad = (
            2 * D.T @ self.W @ (self.B @ state - self.target)
            + 2 * self.mu * self.T.T @ self.T @ z
        )
        if self.lam:
            grad += self.lam * self.exact_entropy_grad(state)
        return grad

    def smooth_h(self, z):
        f = self.state(z)
        w = self.stencil.weights
        q = np.maximum(f, 1e-100)
        # Convex C1 linear extension below positive threshold, for optimizer
        # trial evaluations. Accepted states are evaluated with entropy().
        h = q * (np.log(q) - np.log(w))
        h += (f - q) * (np.log(q) - np.log(w) + 1)
        return float(np.sum(h))

    def objective(self, z):
        r = self.B @ self.state(z) - self.target
        return float(
            r @ self.W @ r
            + self.mu * np.dot(self.T @ z, self.T @ z)
            + self.lam * self.smooth_h(z)
        )

    def grad_hess(self, z):
        D = self.B @ self.K
        r = self.B @ self.state(z) - self.target
        grad = 2 * D.T @ self.W @ r + 2 * self.mu * self.T.T @ self.T @ z
        hess = 2 * D.T @ self.W @ D + 2 * self.mu * self.T.T @ self.T
        if self.lam:
            gh, hh = self.entropy_grad_hess(z)
            grad += self.lam * gh
            hess += self.lam * hh
        return grad, hess

    def constraints(self, z, exact_state=None):
        # All constraints are written g(z)<=0; every multiplier is >=0.
        state = self.state(z) if exact_state is None else exact_state
        vals = list(self.eps / self.S - state)
        grads = list(-self.K)
        labels = [f"population_{i}" for i in range(len(self.p))]
        if self.cap is not None:
            vals.append(
                (
                    self.smooth_h(z)
                    if exact_state is None
                    else entropy(state, self.stencil.weights)
                )
                - self.cap
            )
            grads.append(
                self.entropy_grad_hess(z)[0]
                if exact_state is None
                else self.exact_entropy_grad(state)
            )
            labels.append("entropy")
        if self.radius is not None:
            d = self.K @ z
            vals.append(float(d @ d - self.radius**2))
            grads.append(2 * self.K.T @ d)
            labels.append("trust")
        return np.array(vals), np.array(grads), labels


def _certificate(prob, z, actual_state=None):
    state = prob.state(z) if actual_state is None else actual_state
    vals, grads, labels = prob.constraints(z, exact_state=state)
    grad = prob.exact_gradient(z, state)
    active = np.where(vals >= -ACTIVE_TOL)[0]
    dual = np.zeros(len(vals))
    if len(active) and len(z):
        try:
            dual[active] = nnls(grads[active].T, -grad, maxiter=300)[0]
        except RuntimeError:
            pass
    stationarity = (
        float(np.linalg.norm(grad + grads.T @ dual, ord=np.inf)) if len(z) else 0.0
    )
    return {
        "primal": float(max(0.0, np.max(vals))),
        "stationarity": stationarity,
        "stationarity_scaled": stationarity
        / max(1.0, float(np.linalg.norm(grad, ord=np.inf)))
        if len(z)
        else 0.0,
        "dual_feasibility": float(max(0.0, -np.min(dual))),
        "complementarity": float(np.max(np.abs(vals * dual))),
        "multipliers": dict(zip(labels, map(float, dual))),
        "active_constraints": [labels[i] for i in active],
    }


def _qp_active_sets(prob):
    n = prob.K.shape[1]
    zero = np.zeros(n)
    linear, Q = prob.grad_hess(zero)
    lower = prob.eps / prob.S - prob.p
    tried = 0
    for count in range(n + 1):
        for active in combinations(range(len(prob.p)), count):
            tried += 1
            A = prob.K[list(active)]
            if count and np.linalg.matrix_rank(A, tol=1e-12) < count:
                continue
            M = np.block([[Q, -A.T], [A, np.zeros((count, count))]])
            rhs = np.r_[-linear, lower[list(active)]]
            try:
                sol = np.linalg.solve(M, rhs)
            except np.linalg.LinAlgError:
                sol = np.linalg.lstsq(M, rhs, rcond=None)[0]
            if np.linalg.norm(M @ sol - rhs, ord=np.inf) > 2e-10 * max(
                1.0, np.linalg.norm(rhs, ord=np.inf)
            ):
                continue
            z, dual = sol[:n], sol[n:]
            if np.min(prob.K @ z - lower) >= -PRIMAL_TOL and (
                not count or np.min(dual) >= -PRIMAL_TOL
            ):
                return z, tried
    raise ArithmeticError("no certifiable active set")


def _bisect_monotone(fun, lo, hi, iterations=110):
    for _ in range(iterations):
        mid = lo + (hi - lo) / 2
        if mid == lo or mid == hi:
            break
        if fun(mid) < 0:
            lo = mid
        else:
            hi = mid
    return lo + (hi - lo) / 2


def _scalar_solve(prob):
    k = prob.K[:, 0]
    floor = prob.eps / prob.S
    lo = max((floor - prob.p[i]) / x for i, x in enumerate(k) if x > 0)
    hi = min((floor - prob.p[i]) / x for i, x in enumerate(k) if x < 0)
    if prob.radius is not None:
        r = prob.radius / np.linalg.norm(k)
        lo, hi = max(lo, -r), min(hi, r)
    if lo >= hi:
        return np.array([lo]), "SINGLETON"

    def h(a):
        # At exact affine endpoints, tiny negative evaluation errors are
        # handled by an inward amplitude, never population clipping.
        x = float(a)
        for _ in range(8):
            if np.min(prob.state(np.array([x]))) >= 0:
                return prob.h(np.array([x]))
            x = np.nextafter(x, 0.0)
        raise ArithmeticError("entropy endpoint rounding")

    def dh(a):
        f = prob.state(np.array([a]))
        pieces = []
        for fi, wi, ki in zip(f, prob.stencil.weights, k):
            if ki == 0:
                continue
            if fi <= 0:
                return -math.inf if ki > 0 else math.inf
            pieces.append(float(ki) * (math.log(float(fi)) - math.log(float(wi)) + 1))
        return math.fsum(pieces)

    if prob.cap is not None:
        hm = lo if dh(lo) >= 0 else hi if dh(hi) <= 0 else _bisect_monotone(dh, lo, hi)
        hmin = h(hm)
        if prob.cap < hmin - PRIMAL_TOL:
            raise ArithmeticError("entropy sublevel infeasible")
        if (
            prob.zero_budget
            and abs(prob.cap - hmin) <= 16 * FP
            and abs(dh(0.0)) <= 64 * FP
        ):
            return np.zeros(1), "ENTROPY_STATIONARY_BASELINE"
        if h(lo) > prob.cap:
            # h decreases on [lo,hm].
            lo = _bisect_monotone(lambda x: prob.cap - h(x), lo, hm)
        if h(hi) > prob.cap:
            hi = _bisect_monotone(lambda x: h(x) - prob.cap, hm, hi)
    grad0, Q = prob.grad_hess(np.zeros(1))
    if not prob.lam:
        a = -grad0[0] / Q[0, 0] if Q[0, 0] > 0 else 0.0
        return np.array([min(hi, max(lo, a))]), "OPTIMAL"
    D = prob.B @ prob.K
    q = float(2 * (D.T @ prob.W @ D + prob.mu * prob.T.T @ prob.T)[0, 0])
    c = float((2 * D.T @ prob.W @ (prob.B @ prob.p - prob.target))[0])

    def deriv(a):
        return q * a + c + prob.lam * dh(a)

    a = (
        lo
        if deriv(lo) >= 0
        else hi
        if deriv(hi) <= 0
        else _bisect_monotone(deriv, lo, hi)
    )
    return np.array([a]), "OPTIMAL"


def _polish(prob, z):
    vals, grads, _ = prob.constraints(z)
    active = np.where(vals >= -ACTIVE_TOL)[0]
    if len(active):
        dual = nnls(grads[active].T, -prob.grad_hess(z)[0], maxiter=300)[0]
        # Dependent inactive constraints with zero multiplier need not enter.
        active = active[dual > 1e-10]
        dual = dual[dual > 1e-10]
    else:
        dual = np.zeros(0)
    n = len(z)

    def equations(v):
        zz, ll = v[:n], v[n:]
        vv, gg, _ = prob.constraints(zz)
        return np.r_[prob.grad_hess(zz)[0] + gg[active].T @ ll, vv[active]]

    sol = root(
        equations, np.r_[z, dual], method="hybr", options={"xtol": 1e-10, "maxfev": 300}
    )
    candidate = sol.x[:n]
    if np.all(np.isfinite(candidate)) and np.min(prob.state(candidate)) >= 0:
        cert = _certificate(prob, candidate)
        if (
            cert["primal"] <= PRIMAL_TOL
            and cert["stationarity_scaled"] < KKT_TOL
            and prob.objective(candidate) <= prob.objective(z) + 1e-11
        ):
            return candidate
    return z


def _nonlinear_solve(prob, maxiter):
    zero = np.zeros(prob.K.shape[1])
    if (
        prob.zero_budget
        and prob.cap is not None
        and abs(prob.cap - prob.h(zero)) <= 16 * FP
    ):
        gh = prob.exact_entropy_grad(prob.p)
        if np.linalg.norm(gh, ord=np.inf) <= 64 * FP:
            return zero, "ENTROPY_STATIONARY_BASELINE", 0
    constraints = {
        "type": "ineq",
        "fun": lambda z: -prob.constraints(z)[0],
        "jac": lambda z: -prob.constraints(z)[1],
    }
    start = zero
    last = None
    total_iterations = 0
    for attempt in range(3):
        scale = (
            1.0
            if attempt == 0
            else max(1.0, np.linalg.norm(prob.grad_hess(zero)[0], ord=np.inf))
        )
        if attempt < 2:
            ans = minimize(
                lambda z: prob.objective(z) / scale,
                start,
                jac=lambda z: prob.grad_hess(z)[0] / scale,
                method="SLSQP",
                constraints=constraints,
                options={"ftol": 2e-14, "maxiter": maxiter, "disp": False},
            )
        else:

            def constraint_hessian(z, multipliers):
                h = np.zeros((len(z), len(z)))
                offset = len(prob.p)
                if prob.cap is not None:
                    h += multipliers[offset] * prob.entropy_grad_hess(z)[1]
                    offset += 1
                if prob.radius is not None:
                    h += multipliers[offset] * 2 * prob.K.T @ prob.K
                return h

            nonlinear = NonlinearConstraint(
                lambda z: prob.constraints(z)[0],
                -np.inf,
                0.0,
                jac=lambda z: prob.constraints(z)[1],
                hess=constraint_hessian,
            )
            ans = minimize(
                prob.objective,
                start,
                jac=lambda z: prob.grad_hess(z)[0],
                hess=lambda z: prob.grad_hess(z)[1],
                method="trust-constr",
                constraints=nonlinear,
                options={
                    "maxiter": maxiter,
                    "gtol": 1e-12,
                    "xtol": 1e-14,
                    "barrier_tol": 1e-14,
                },
            )
        total_iterations += int(ans.nit)
        record = {
            "method": "SLSQP" if attempt < 2 else "trust-constr",
            "status": int(getattr(ans, "status", -1)),
            "success": bool(ans.success),
            "message": str(ans.message),
            "iterations": int(ans.nit),
            "start": start.tolist(),
            "objective_scale": float(scale),
            "candidate": np.asarray(ans.x).tolist(),
            "checks": [],
        }
        prob.attempts.append(record)
        if np.all(np.isfinite(ans.x)):
            values, gradients, labels = prob.constraints(ans.x)
            record.update(
                constraint_values=values.tolist(),
                constraint_gradients=gradients.tolist(),
                constraint_labels=labels,
                objective_gradient=prob.grad_hess(ans.x)[0].tolist(),
            )
            try:
                record["candidate_kkt"] = _certificate(prob, ans.x)
            except (
                ArithmeticError,
                ValueError,
                RuntimeError,
                np.linalg.LinAlgError,
            ) as exc:
                record["candidate_kkt_error"] = str(exc)
            try:
                polished = _polish(prob, ans.x)
            except (
                ArithmeticError,
                ValueError,
                RuntimeError,
                np.linalg.LinAlgError,
            ) as exc:
                record["polish_error"] = str(exc)
                polished = ans.x
            for z in (polished, ans.x):
                try:
                    result = _finish(prob, z, "OPTIMAL", total_iterations)
                except (
                    ArithmeticError,
                    ValueError,
                    RuntimeError,
                    np.linalg.LinAlgError,
                ) as exc:
                    record["checks"].append(
                        {
                            "coordinates": z.tolist(),
                            "status": "REJECTED",
                            "reason": f"{type(exc).__name__}: {exc}",
                        }
                    )
                    continue
                last = z
                record["checks"].append(
                    {
                        "coordinates": z.tolist(),
                        "status": result.status,
                        "reason": result.reason,
                        "diagnostics": result.diagnostics,
                    }
                )
                if result.is_optimal:
                    return z, "OPTIMAL", total_iterations
            # Zero is feasible. A convex combination retains the nullspace;
            # verify feasibility before using it as a new solver start.
            start = ans.x.copy()
            for _ in range(64):
                start *= 0.5
                if np.max(prob.constraints(start)[0]) <= 0:
                    break
            else:
                start = zero
    if last is not None:
        return last, "OPTIMAL", total_iterations  # _finish must reject this again.
    raise ArithmeticError("bounded recovery exhausted without certification")


def _finish(prob, z, status, work):
    delta = prob.S * (prob.K @ z)
    g = prob.f + delta
    retreat = 1.0
    # A tiny inward move of the entire correction preserves its nullspace.
    # A materially invalid candidate is rejected instead of repaired.
    tol = 128 * math.ulp(prob.S)
    if not np.all(np.isfinite(g)) or np.min(g - prob.eps) < -tol:
        return _unchanged(
            prob.stencil, prob.f, "FALLBACK", "invalid optimizer populations"
        )
    if np.any(g < prob.eps):
        # Compute the limiting fraction directly. Merely decrementing 1 by
        # a fixed number of ULPs can be insufficient when a small population
        # sits on the floor, even for an admissible roundoff-size residual.
        fractions = [
            (float(fi) - prob.eps) / (-float(di))
            for fi, di in zip(prob.f, delta)
            if di < 0
        ]
        retreat = min([1.0] + fractions)
        for _ in range(64):
            retreat = np.nextafter(retreat, 0.0)
            g = prob.f + retreat * delta
            if np.all(g >= prob.eps):
                break
        else:
            return _unchanged(
                prob.stencil,
                prob.f,
                "FALLBACK",
                "positivity rounding unresolved by a conservative ray retreat",
            )
        z = retreat * z
    if not np.all(g >= prob.eps):
        return _unchanged(
            prob.stencil, prob.f, "FALLBACK", "positivity verification failed"
        )
    before = invariant_vector(prob.stencil, prob.f)
    after = invariant_vector(prob.stencil, g)
    residual = float(np.max(np.abs(after - before)))
    if residual > tol:
        return _unchanged(
            prob.stencil, prob.f, "FALLBACK", "FP64 invariant check failed"
        )
    pn = g / prob.S
    hnew = entropy(pn, prob.stencil.weights)
    actual_entropy_change = entropy_difference(g, prob.f, prob.stencil.weights)
    entropy_tol_normalized = (
        128 * FP * max(1.0, abs(hnew), abs(entropy(prob.p, prob.stencil.weights)))
    )
    entropy_tol_normalized += (
        abs(math.log(prob.S)) * abs(math.fsum(g) - prob.S) / prob.S
    )
    if prob.cap is not None and hnew > prob.cap + 128 * FP * max(1.0, abs(prob.cap)):
        return _unchanged(
            prob.stencil, prob.f, "FALLBACK", "actual entropy budget failed"
        )
    budget_normalized = (
        None if prob.cap is None else prob.cap - entropy(prob.p, prob.stencil.weights)
    )
    if (
        budget_normalized is not None
        and actual_entropy_change / prob.S > budget_normalized + entropy_tol_normalized
    ):
        return _unchanged(
            prob.stencil, prob.f, "FALLBACK", "original-unit entropy budget failed"
        )
    radius_residual = 0.0
    if prob.radius is not None:
        radius_residual = max(
            0.0, float(np.linalg.norm((g - prob.f) / prob.S) - prob.radius)
        )
        if radius_residual > 128 * FP:
            return _unchanged(
                prob.stencil, prob.f, "FALLBACK", "actual trust-region check failed"
            )
    # Recompute coordinates of the delivered FP64 populations; certificate
    # cannot be inherited blindly from an optimizer's unrounded candidate.
    delivered_z = np.linalg.lstsq(prob.K, pn - prob.p, rcond=None)[0]
    certificate = _certificate(prob, delivered_z, actual_state=pn)
    if status == "OPTIMAL":
        if (
            certificate["primal"] > PRIMAL_TOL
            or certificate["stationarity_scaled"] > KKT_TOL
            or certificate["complementarity"] > KKT_TOL
        ):
            return _unchanged(
                prob.stencil,
                prob.f,
                "FALLBACK",
                "independent KKT certificate failed",
                kkt=certificate,
            )
        if retreat != 1.0:
            status = "OPTIMAL_ROUNDOFF_RETREAT"
    else:
        certificate = {
            "status": "NOT_APPLICABLE",
            "reason": "degenerate/stationary baseline policy; no regular KKT claim",
        }
    a = prob.S * (prob.T @ z)
    mismatch = prob.B @ g - prob.S * prob.target
    actual_target_residual = prob.B @ pn - prob.target
    actual_amplitudes = prob.T @ delivered_z
    actual_objective = float(
        actual_target_residual @ prob.W @ actual_target_residual
        + prob.mu * (actual_amplitudes @ actual_amplitudes)
        + prob.lam * hnew
    )
    return Result(
        g,
        a,
        status,
        "local convex reconstruction",
        {
            "scope": "isolated_algebra",
            "objective": actual_objective,
            "target_residual": mismatch.tolist(),
            "target_error_norm": math.hypot(*map(float, mismatch)),
            "invariant_residual": residual,
            "invariant_tolerance": tol,
            "min_population": float(np.min(g)),
            "positivity_margin": float(np.min(g - prob.eps)),
            "entropy_change": actual_entropy_change,
            "entropy_budget_tolerance": prob.S * entropy_tol_normalized,
            "entropy_budget_residual_normalized": 0.0
            if prob.cap is None
            else max(0.0, hnew - prob.cap),
            "trust_residual_normalized": radius_residual,
            "roundoff_retreat": float(retreat),
            "work_units": work,
            "effective_dimension": prob.K.shape[1],
            "kkt": certificate,
        },
    )


def reconstruct(
    stencil,
    f,
    target=None,
    *,
    B=None,
    W=None,
    eps=0.0,
    entropy_weight=0.0,
    regularization=0.0,
    entropy_budget=None,
    trust_radius=None,
    accepted_equilibrium=None,
    maxiter=400,
    expected_flux=None,
    fixed_flux=None,
    convention=None,
    expected_convention=None,
    lattice_speed=1.0,
):
    """S7.1/2/3/4 local solve. A learned target can later use this same decoder.

    accepted_equilibrium is a caller-owned accepted equilibrium state; an
    exact array match forces alpha=0 before solving any conflicting objective.
    No tolerant near-equilibrium bypass is hidden in this routine.
    """
    f, S = _baseline(
        stencil,
        f,
        eps,
        expected_flux=expected_flux,
        fixed_flux=fixed_flux,
        convention=convention,
        expected_convention=expected_convention,
        lattice_speed=lattice_speed,
    )
    B = stencil.B.copy() if B is None else _array(B)
    if B.ndim != 2 or B.shape[1] != len(f):
        raise ContractError("invalid moment map")
    W = np.eye(len(B)) if W is None else _array(W, (len(B), len(B)))
    if not np.array_equal(W, W.T) or np.min(np.linalg.eigvalsh(W)) < 0:
        raise ContractError("objective metric must be symmetric positive semidefinite")
    lam, mu = float(entropy_weight), float(regularization)
    if not all(math.isfinite(x) and x >= 0 for x in (lam, mu)):
        raise ContractError("nonnegative finite objective coefficients required")
    for value, name in (
        (entropy_budget, "entropy budget"),
        (trust_radius, "trust radius"),
    ):
        if value is not None and (not math.isfinite(float(value)) or value < 0):
            raise ContractError(f"invalid {name}: zero correction must remain feasible")
    if accepted_equilibrium is not None:
        eq = _array(accepted_equilibrium, f.shape)
        if np.any(eq < eps):
            raise ContractError("invalid accepted equilibrium")
        if np.array_equal(f, eq):
            return _unchanged(
                stencil,
                f,
                "EQUILIBRIUM",
                "exact accepted-equilibrium bypass",
                kkt={"status": "NOT_APPLICABLE", "reason": "policy constraint a=0"},
            )
    if S == 0 or trust_radius == 0:
        return _unchanged(
            stencil,
            f,
            "SINGLETON",
            "zero mass or zero trust radius",
            kkt={"status": "NOT_APPLICABLE"},
        )
    if maxiter <= 0:
        return _unchanged(stencil, f, "FALLBACK", "solver iteration budget exhausted")
    try:
        target = B @ f if target is None else _array(target, (len(B),))
        target_n = target / S
        if not np.all(np.isfinite(target_n)):
            raise ContractError("normalized target overflow")
    except (ContractError, OverflowError):
        return _unchanged(stencil, f, "FALLBACK", "invalid proposed target")
    p = f / S
    if (
        np.any((f > 0) & (p == 0))
        or (eps > 0 and eps / S == 0)
        or np.any((f > eps) & (p <= eps / S))
    ):
        return _unchanged(
            stencil,
            f,
            "FALLBACK",
            "normalization loses positive population or floor-slack information",
        )
    K, T, allowed = _directions(stencil, f, eps)
    if K.shape[1] == 0:
        return _unchanged(
            stencil,
            f,
            "SINGLETON",
            "first-moment polytope is a point",
            kkt={"status": "NOT_APPLICABLE"},
            effective_dimension=0,
        )
    cap = (
        None
        if entropy_budget is None
        else entropy(p, stencil.weights) + float(entropy_budget) / S
    )
    if (
        entropy_budget is not None
        and entropy_budget > 0
        and cap == entropy(p, stencil.weights)
    ):
        return _unchanged(
            stencil,
            f,
            "FALLBACK",
            "positive entropy budget below normalized FP64 resolution",
        )
    radius = None if trust_radius is None else float(trust_radius) / S
    prob = _Problem(
        stencil,
        f,
        S,
        float(eps),
        p,
        K,
        T,
        allowed,
        B,
        target_n,
        W,
        lam,
        mu,
        cap,
        radius,
        entropy_budget == 0.0,
    )
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            if K.shape[1] == 1:
                z, status = _scalar_solve(prob)
                work = 1
            elif lam == 0 and cap is None and radius is None:
                z, work = _qp_active_sets(prob)
                status = "OPTIMAL"
            else:
                z, status, work = _nonlinear_solve(prob, maxiter)
            result = _finish(prob, z, status, work)
            result.diagnostics["attempts"] = prob.attempts
            if prob.attempts:
                result.diagnostics["work_units"] = sum(
                    a["iterations"] for a in prob.attempts
                )
            return result
    except (ArithmeticError, ValueError, np.linalg.LinAlgError, RuntimeError) as exc:
        return _unchanged(
            stencil,
            f,
            "FALLBACK",
            f"uncertified solve: {type(exc).__name__}: {exc}",
            attempts=prob.attempts,
            work_units=sum(a["iterations"] for a in prob.attempts),
        )


def baseline_control(stencil, f, *, eps=0.0, **validation):
    f, _ = _baseline(stencil, f, eps, **validation)
    return _unchanged(stencil, f, "BASELINE", "S7.0 zero correction")


def target_stress_d2(
    f,
    target_total,
    *,
    fixed_other=0.0,
    lattice_speed=1.0,
    weight=1.0,
    regularization=0.0,
    **kwargs,
):
    """Physical scalar objective weight*(2*c^2*a-Delta)^2+regularization*a^2.

    target_total and fixed_other are physical second moments. Populations
    have density units. Dividing the complete objective by c^4*S^2 yields
    the normalized API weights weight and regularization/c^4.
    """
    c = float(lattice_speed)
    if not math.isfinite(c) or c <= 0:
        raise ContractError("invalid lattice speed")
    if not math.isfinite(weight) or weight <= 0:
        raise ContractError("positive finite target weight required")
    c2 = c * c
    c4 = c2 * c2
    if not math.isfinite(c4) or c4 == 0:
        raise ContractError("physical scaling outside supported FP64 range")
    target = np.array([(float(target_total) - float(fixed_other)) / c2])
    return reconstruct(
        D2,
        f,
        target,
        W=np.array([[weight]]),
        regularization=regularization / c4,
        lattice_speed=c,
        **kwargs,
    )


def entropy_minimum(stencil, f, **kwargs):
    return reconstruct(
        stencil,
        f,
        W=np.zeros((len(stencil.B), len(stencil.B))),
        entropy_weight=1.0,
        **kwargs,
    )


def construct_d27(S, Ty, Tz, eps=0.0):
    """Constructive sufficiency of S>=9eps+max(|Ty|,|Tz|).

    Four corner mixtures plus the uniform floor; not an optimizer or a
    validated classical interface reconstruction.
    """
    vals = (float(S), float(Ty), float(Tz), float(eps))
    if not all(math.isfinite(v) for v in vals) or eps < 0:
        raise ContractError("invalid realizability data")
    S, Ty, Tz, eps = vals
    residual = S - 9 * eps
    if residual < 0 or abs(Ty) > residual or abs(Tz) > residual:
        raise ContractError("unrealizable first moments")
    f = np.full(9, eps, dtype=np.float64)
    if residual:
        for i, (_, y, z) in enumerate(D27.velocities):
            if y and z:
                f[i] += (
                    residual
                    * ((1 + y * (Ty / residual)) / 2)
                    * ((1 + z * (Tz / residual)) / 2)
                )
    return f
