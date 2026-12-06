"""Blind textbook reconstruction for II_1: Stateless RHS contract & invariance guard."""

from __future__ import annotations

from dataclasses import dataclass
import math
import tracemalloc
from typing import Callable, Sequence


@dataclass(frozen=True)
class RHSGuardResult:
    """Outcome of alg:II_1_rhs_guard."""

    passed: bool
    max_reproducibility_diff: float
    peak_traced_bytes: int
    diagnostics: tuple[str, ...]


def make_guarded_rhs(
    raw_rhs: Callable[[float, Sequence[float]], Sequence[float]],
    dim: int,
) -> Callable[[float, Sequence[float]], tuple[float, ...]]:
    """Wrap raw_rhs with strict boundary & output checks (alg:II_1_rhs_guard step 1)."""

    def guarded(t: float, y: Sequence[float]) -> tuple[float, ...]:
        if not math.isfinite(t):
            raise ValueError("Time t must be finite")
        if len(y) != dim:
            raise ValueError(f"Expected state dimension {dim}, got {len(y)}")
        if not all(math.isfinite(v) for v in y):
            raise ValueError("Input state contains NaN or Inf")
        out = tuple(float(v) for v in raw_rhs(t, tuple(y)))
        if len(out) != dim:
            raise ValueError(f"RHS returned dimension {len(out)}, expected {dim}")
        if not all(math.isfinite(v) for v in out):
            raise ValueError("RHS returned non-finite derivative")
        return out

    return guarded


def verify_rhs_contract(
    rhs: Callable[[float, Sequence[float]], Sequence[float]],
    dim: int,
    test_points: Sequence[tuple[float, Sequence[float]]],
    *,
    eps_rep: float = 0.0,
    perturbation_points: Sequence[tuple[float, Sequence[float]]] | None = None,
    check_allocations: bool = False,
) -> RHSGuardResult:
    """Verify negative boundary probes, const-invariance, and value semantics."""
    diags: list[str] = []

    # 1. Negative probes at boundary: NaN input and dim+1 input
    nan_vec = [math.nan] + [0.0] * max(0, dim - 1)
    dim_vec = [0.0] * (dim + 1)
    for label, probe in (("NaN_input", nan_vec), ("dim_mismatch", dim_vec)):
        try:
            rhs(0.0, probe)
        except (ValueError, TypeError, IndexError):
            pass
        else:
            diags.append(f"Negative probe {label} was not rejected")

    # 2. Value semantics and const-invariance
    perturbs = (
        list(perturbation_points)
        if perturbation_points is not None
        else [(0.123, [0.5 + 0.1 * i for i in range(dim)]), (9.87, [-0.3] * dim)]
    )
    max_diff = 0.0
    peak_bytes = 0

    for t_m, u_m in test_points:
        u_ref = tuple(float(v) for v in u_m)
        u_mut = list(u_ref)
        if check_allocations:
            tracemalloc.start()
            r1 = tuple(float(v) for v in rhs(t_m, u_mut))
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            peak_bytes = max(peak_bytes, peak)
        else:
            r1 = tuple(float(v) for v in rhs(t_m, u_mut))

        if tuple(u_mut) != u_ref:
            diags.append(f"Input vector mutated at t={t_m}")

        for t_p, v_p in perturbs:
            try:
                rhs(t_p, tuple(v_p))
            except Exception:
                pass

        r2 = tuple(float(v) for v in rhs(t_m, u_mut))
        if len(r1) != dim or len(r2) != dim:
            diags.append(f"Unexpected output dimension at t={t_m}")
            continue
        diff = max((abs(a - b) for a, b in zip(r1, r2)), default=0.0)
        max_diff = max(max_diff, diff)
        if diff > eps_rep:
            diags.append(
                f"Reproducibility violation at t={t_m}: diff={diff} > {eps_rep}"
            )

    # 3. End-value budget probe on y' = -2y, y(0) = 1, h = 0.01 (RK4)
    def rk4_exp_decay(t_end: float = 1.0, h: float = 0.01) -> float:
        y = 1.0
        t = 0.0
        n = int(round(t_end / h))
        for _ in range(n):
            k1 = -2.0 * y
            k2 = -2.0 * (y + 0.5 * h * k1)
            k3 = -2.0 * (y + 0.5 * h * k2)
            k4 = -2.0 * (y + h * k3)
            y += (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            t += h
        return abs(y - math.exp(-2.0 * t))

    if rk4_exp_decay() > 1e-8:
        diags.append("End-value budget check on y'=-2y failed")

    return RHSGuardResult(
        passed=len(diags) == 0,
        max_reproducibility_diff=max_diff,
        peak_traced_bytes=peak_bytes,
        diagnostics=tuple(diags),
    )
