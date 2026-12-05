"""Blind textbook reconstruction for III_6: Systematic parallel scaling diagnosis."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import statistics
from typing import Mapping, Sequence


REQUIRED_SINGLE_THREAD_ENV = (
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
)


@dataclass(frozen=True)
class ScalingDiagnosticPoint:
    """Computed metrics for worker count p (eq:III_6_scaling_metrics)."""

    workers: int
    is_smt: bool
    runtime_median_s: float
    speedup: float
    efficiency: float
    overhead_s: float
    karp_flatt_fe: float | None


def validate_single_thread_env(env: Mapping[str, str]) -> list[str]:
    """Verify BLAS/OpenMP single-thread pinning (alg:III_6_diagnosis step 1)."""
    missing_or_wrong: list[str] = []
    for var in REQUIRED_SINGLE_THREAD_ENV:
        if env.get(var) != "1":
            missing_or_wrong.append(var)
    return missing_or_wrong


def trace_checksum(trace_items: Sequence[object]) -> str:
    """Deterministic SHA-256 checksum of trace against p=1 baseline (step 5)."""
    encoded = json.dumps(list(trace_items), sort_keys=True).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def diagnose_scaling_curve(
    runtimes_by_p: Mapping[int, Sequence[float]],
    *,
    p_phys: int,
    checksum_by_p: Mapping[int, str] | None = None,
) -> dict[str, object]:
    """Execute alg:III_6_diagnosis: median T1, physical vs SMT, Karp-Flatt, classification."""
    if 1 not in runtimes_by_p:
        raise ValueError("Sequential baseline p=1 missing")
    t1_samples = list(runtimes_by_p[1])
    if len(t1_samples) < 5:
        raise ValueError("alg:III_6_diagnosis requires >= 5 runs for p=1 median")
    t1 = statistics.median(t1_samples)
    if t1 <= 0.0:
        raise ValueError("Baseline runtime T1 must be positive")

    points: list[ScalingDiagnosticPoint] = []
    phys_fes: list[float] = []
    for p in sorted(runtimes_by_p):
        tp = statistics.median(runtimes_by_p[p])
        if tp <= 0.0:
            raise ValueError(f"Runtime at p={p} must be positive")
        speedup = t1 / tp
        eff = speedup / p
        overhead = p * tp - t1
        fe = None if p == 1 else (p * tp - t1) / ((p - 1) * t1)
        is_smt = p > p_phys
        if fe is not None and not is_smt:
            phys_fes.append(fe)
        points.append(
            ScalingDiagnosticPoint(
                workers=p,
                is_smt=is_smt,
                runtime_median_s=tp,
                speedup=speedup,
                efficiency=eff,
                overhead_s=overhead,
                karp_flatt_fe=fe,
            )
        )

    if not phys_fes:
        bottleneck = "single_worker_only"
    elif max(phys_fes) > 1.0:
        bottleneck = "lock_or_gil_contention"
    elif len(phys_fes) >= 2 and (phys_fes[-1] - phys_fes[0]) > 0.05:
        bottleneck = "growing_comm_or_bandwidth_overhead"
    else:
        bottleneck = "amdahl_serial_bound"

    checksum_ok = True
    if checksum_by_p is not None and 1 in checksum_by_p:
        ref_sum = checksum_by_p[1]
        checksum_ok = all(checksum_by_p.get(p) == ref_sum for p in runtimes_by_p)

    return {
        "t1_median_s": t1,
        "points": points,
        "bottleneck": bottleneck,
        "checksum_match": checksum_ok,
    }
