"""Blind textbook reconstruction for III_2: Event-driven Newton's Cradle (C12)."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence


@dataclass(frozen=True)
class CollisionEvent:
    """Recorded pair collision event in C12."""

    t: float
    pair_index: int
    v_left_after: float
    v_right_after: float


@dataclass(frozen=True)
class C12SimulationResult:
    """Final state and collision history of alg:III_2_c12."""

    t_end: float
    x: list[float]
    v: list[float]
    collisions: list[CollisionEvent]


def simulate_c12_cradle(
    x0: Sequence[float],
    v0: Sequence[float],
    *,
    radius: float,
    restitution: float = 1.0,
    t_end: float = 10.0,
    max_collisions: int = 100_000,
) -> C12SimulationResult:
    """Event-driven 1D Newton's Cradle simulator (alg:III_2_c12, eq:III_2_c12)."""
    n = len(x0)
    if len(v0) != n or n < 2:
        raise ValueError("Require at least 2 balls with matching x0 and v0 lengths")
    if radius <= 0.0 or not (0.0 <= restitution <= 1.0) or t_end < 0.0:
        raise ValueError("Invalid physical parameters for C12")

    x = [float(val) for val in x0]
    v = [float(val) for val in v0]
    diameter = 2.0 * radius
    for i in range(n - 1):
        if x[i + 1] - x[i] < diameter - 1e-12:
            raise ValueError(f"Initial overlap between balls {i} and {i + 1}")

    def pair_dt(idx: int) -> float:
        rel_v = v[idx] - v[idx + 1]
        if rel_v <= 0.0:
            return math.inf
        gap = max(0.0, x[idx + 1] - x[idx] - diameter)
        return gap / rel_v

    dt_pairs = [pair_dt(i) for i in range(n - 1)]
    t = 0.0
    events: list[CollisionEvent] = []

    while t < t_end:
        if len(events) >= max_collisions:
            break
        k = min(range(n - 1), key=lambda idx: dt_pairs[idx])
        dt_min = dt_pairs[k]
        if not math.isfinite(dt_min) or t + dt_min > t_end:
            rem = t_end - t
            for j in range(n):
                x[j] += v[j] * rem
            t = t_end
            break

        # Free drift
        for j in range(n):
            x[j] += v[j] * dt_min
        t += dt_min

        # Restitution law (eq:III_2_c12)
        vk_m, vkp1_m = v[k], v[k + 1]
        v[k] = 0.5 * ((1.0 - restitution) * vk_m + (1.0 + restitution) * vkp1_m)
        v[k + 1] = 0.5 * ((1.0 + restitution) * vk_m + (1.0 - restitution) * vkp1_m)
        events.append(CollisionEvent(t=t, pair_index=k, v_left_after=v[k], v_right_after=v[k + 1]))

        # Update affected neighbor pairs (k-1, k), (k, k+1), (k+1, k+2)
        # Remaining pairs had dt reduced by dt_min
        for idx in range(n - 1):
            if idx in (k - 1, k, k + 1):
                dt_pairs[idx] = pair_dt(idx)
            elif math.isfinite(dt_pairs[idx]):
                dt_pairs[idx] = max(0.0, dt_pairs[idx] - dt_min)

    return C12SimulationResult(t_end=t, x=x, v=v, collisions=events)
