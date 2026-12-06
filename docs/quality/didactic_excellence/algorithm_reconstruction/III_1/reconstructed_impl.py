"""Blind textbook reconstruction for III_1: Error budget, Pareto front & Dolan-More."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Callable, Sequence


@dataclass(frozen=True)
class CandidateRun:
    """Single candidate run (problem, solver, runtime, observables, events)."""

    problem: str
    solver: str
    runtime_s: float
    observables: tuple[float, ...]
    events: tuple[Any, ...]


@dataclass(frozen=True)
class ReferenceSpec:
    """Reference solution and error-budget tolerances for problem p."""

    problem: str
    q_star: tuple[float, ...]
    events_star: tuple[Any, ...]
    atol: tuple[float, ...]
    rtol: tuple[float, ...]


@dataclass(frozen=True)
class EvaluatedRun:
    """Evaluated candidate run with status, normalized score S, and Dolan-More ratio r."""

    problem: str
    solver: str
    status: str  # "pass", "event_mismatch", "accuracy_miss", "timeout"
    score_s: float
    runtime_s: float
    ratio_r: float


def evaluate_error_budget(
    runs: Sequence[CandidateRun],
    references: dict[str, ReferenceSpec],
    *,
    t_max: float = math.inf,
) -> list[EvaluatedRun]:
    """Two-stage validation + best-time ratios per alg:III_1_evaluation."""
    prelim: list[tuple[CandidateRun, str, float]] = []
    best_time: dict[str, float] = {}

    for run in runs:
        ref = references[run.problem]
        if tuple(run.events) != tuple(ref.events_star):
            prelim.append((run, "event_mismatch", math.inf))
            continue
        score_s = max(
            abs(run.observables[j] - ref.q_star[j])
            / (ref.atol[j] + ref.rtol[j] * abs(ref.q_star[j]))
            for j in range(len(ref.q_star))
        )
        if run.runtime_s > t_max:
            prelim.append((run, "timeout", score_s))
            continue
        if score_s <= 1.0:
            prelim.append((run, "pass", score_s))
            if run.problem not in best_time or run.runtime_s < best_time[run.problem]:
                best_time[run.problem] = run.runtime_s
        else:
            prelim.append((run, "accuracy_miss", score_s))

    evaluated: list[EvaluatedRun] = []
    for run, status, score_s in prelim:
        if status == "pass":
            t_star = best_time[run.problem]
            ratio_r = run.runtime_s / t_star if t_star > 0.0 else 1.0
        else:
            ratio_r = math.inf
        evaluated.append(
            EvaluatedRun(
                problem=run.problem,
                solver=run.solver,
                status=status,
                score_s=score_s,
                runtime_s=run.runtime_s,
                ratio_r=ratio_r,
            )
        )
    return evaluated


def dolan_more_profile(
    evaluated: Sequence[EvaluatedRun],
    solvers: Sequence[str],
    problems: Sequence[str],
) -> dict[str, Callable[[float], float]]:
    """Build Dolan-More performance profile rho_s(tau) (satz:III_1_dolan_more)."""
    n_p = len(problems)
    if n_p == 0:
        raise ValueError("Problem set must be non-empty")
    ratios_by_solver: dict[str, list[float]] = {s: [] for s in solvers}
    for ev in evaluated:
        if ev.solver in ratios_by_solver and math.isfinite(ev.ratio_r):
            ratios_by_solver[ev.solver].append(ev.ratio_r)
    for s in ratios_by_solver:
        ratios_by_solver[s].sort()

    profiles: dict[str, Callable[[float], float]] = {}
    for s in solvers:
        finite_r = ratios_by_solver[s]

        def rho(tau: float, vals: list[float] = finite_r) -> float:
            if tau < 1.0:
                return 0.0
            cnt = sum(1 for r in vals if r <= tau)
            return cnt / n_p

        profiles[s] = rho
    return profiles


def pareto_front(
    points: Sequence[tuple[float, float]],
    *,
    admissible_only: bool = False,
) -> list[tuple[float, float]]:
    """Lexicographic Pareto filter on (T, S) pairs (alg:III_1_evaluation step 5)."""
    filtered = [
        (float(t), float(s))
        for t, s in points
        if math.isfinite(t) and math.isfinite(s) and (not admissible_only or s <= 1.0)
    ]
    filtered.sort(key=lambda pair: (pair[0], pair[1]))
    front: list[tuple[float, float]] = []
    min_s = math.inf
    for t_val, s_val in filtered:
        if s_val < min_s:
            front.append((t_val, s_val))
            min_s = s_val
    return front
