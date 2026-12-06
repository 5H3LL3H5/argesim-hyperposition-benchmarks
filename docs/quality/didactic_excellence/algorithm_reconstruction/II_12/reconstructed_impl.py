"""Blind textbook reconstruction for II_12: Parallel scaling metrics & AoS/SoA."""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class HostTopology:
    """Host CPU topology (ch22: physical_cores, logical_cpus)."""

    physical_cores: int
    logical_cpus: int


@dataclass(frozen=True)
class ScalingMetrics:
    """Parallel scaling summary returned by compute_scaling_metrics (alg:II_12_scaling_metrics)."""

    workers: int
    worker_mode: str
    scaling_type: str
    serial_seconds: float
    parallel_seconds: float
    speedup: float
    efficiency: float
    karp_flatt_fe: float | None
    negative_speedup: bool


def _positive_integer(value: int, *, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def classify_worker_mode(workers: int, topology: HostTopology | None) -> str:
    """Classify worker count against physical cores vs SMT logical CPUs."""
    if workers == 1:
        return "serial"
    if topology is None:
        return "parallel_unknown_topology"
    if workers <= topology.physical_cores:
        return "physical_cores"
    if workers <= topology.logical_cpus:
        return "smt_threads"
    return "oversubscribed"


def compute_scaling_metrics(
    serial_seconds: float,
    parallel_seconds: float,
    workers: int,
    *,
    scaling_type: str = "strong",
    topology: HostTopology | None = None,
) -> ScalingMetrics:
    """Compute speedup, efficiency, Karp-Flatt f_e, and negative speedup (alg:II_12_scaling_metrics)."""
    worker_count = _positive_integer(workers, name="workers")
    if scaling_type not in {"strong", "weak"}:
        raise ValueError("scaling_type must be 'strong' or 'weak'")
    t1, tp = float(serial_seconds), float(parallel_seconds)
    if not math.isfinite(t1) or t1 < 0.0 or not math.isfinite(tp) or tp < 0.0:
        raise ValueError("Runtimes must be finite and >= 0")
    worker_mode = classify_worker_mode(worker_count, topology)
    if tp == 0.0:
        speedup, efficiency = math.inf, math.inf
    elif scaling_type == "strong":
        speedup = t1 / tp
        efficiency = speedup / worker_count
    else:
        efficiency = t1 / tp
        speedup = worker_count * efficiency
    if worker_count == 1 or t1 == 0.0 or not math.isfinite(speedup) or speedup == 0.0:
        karp_flatt_fe = None
    elif scaling_type == "strong":
        karp_flatt_fe = (worker_count * tp - t1) / ((worker_count - 1) * t1)
    else:
        karp_flatt_fe = (tp / t1 - 1.0) / (worker_count - 1)
    negative_speedup = bool(
        worker_count > 1
        and (tp > worker_count * t1 if scaling_type == "weak" else tp > t1)
    )
    return ScalingMetrics(
        workers=worker_count,
        worker_mode=worker_mode,
        scaling_type=scaling_type,
        serial_seconds=t1,
        parallel_seconds=tp,
        speedup=speedup,
        efficiency=efficiency,
        karp_flatt_fe=karp_flatt_fe,
        negative_speedup=negative_speedup,
    )


def idx_aos(x: int, y: int, k: int, nx: int) -> int:
    """AoS layout index (eq:II_12_idx_aos)."""
    return (y * nx + x) * 9 + k


def idx_soa(x: int, y: int, k: int, nx: int, ny: int) -> int:
    """SoA layout index (eq:II_12_idx_soa)."""
    return k * (nx * ny) + (y * nx + x)
