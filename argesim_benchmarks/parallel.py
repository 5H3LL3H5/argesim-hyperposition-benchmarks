"""Reusable execution, host-topology, and scaling support for ARGESIM benchmarks.

The timing layer deliberately keeps model code separate from execution policy.
It preserves input order, uses the same callable and inputs for serial and
parallel runs, and verifies that both paths produce equivalent results.
"""

from __future__ import annotations

import math
import os
import statistics
import time
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Generic, NamedTuple, TypeVar

InputT = TypeVar("InputT")
OutputT = TypeVar("OutputT")
_ExecutorT = TypeVar("_ExecutorT", bound="OrderedExecutor")


@dataclass(frozen=True)
class HostTopology:
    """Explicit CPU core, SMT, and thread-pinning environment snapshot."""

    physical_cores: int
    logical_cpus: int
    smt_threads: int
    omp_num_threads: str | None
    openblas_num_threads: str | None
    mkl_num_threads: str | None

    def to_dict(self) -> dict[str, int | str | None]:
        return {
            "physical_cores": self.physical_cores,
            "logical_cpus": self.logical_cpus,
            "smt_threads": self.smt_threads,
            "omp_num_threads": self.omp_num_threads,
            "openblas_num_threads": self.openblas_num_threads,
            "mkl_num_threads": self.mkl_num_threads,
        }


def detect_host_topology() -> HostTopology:
    """Detect physical core count, logical CPUs, SMT factor, and BLAS/OMP env."""

    logical_cpus = max(1, os.cpu_count() or 1)
    physical_cores: int | None = None
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        pairs: set[tuple[str, str]] = set()
        phys_id = "0"
        core_id = ""
        try:
            text = cpuinfo.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        for line in text.splitlines():
            if not line.strip():
                if core_id:
                    pairs.add((phys_id, core_id))
                phys_id = "0"
                core_id = ""
            elif ":" in line:
                key, val = (part.strip() for part in line.split(":", 1))
                if key == "physical id":
                    phys_id = val
                elif key == "core id":
                    core_id = val
        if core_id:
            pairs.add((phys_id, core_id))
        if pairs:
            physical_cores = len(pairs)
    if physical_cores is None or physical_cores <= 0:
        physical_cores = logical_cpus
    smt_threads = max(1, logical_cpus // physical_cores)
    return HostTopology(
        physical_cores=physical_cores,
        logical_cpus=logical_cpus,
        smt_threads=smt_threads,
        omp_num_threads=os.environ.get("OMP_NUM_THREADS"),
        openblas_num_threads=os.environ.get("OPENBLAS_NUM_THREADS"),
        mkl_num_threads=os.environ.get("MKL_NUM_THREADS"),
    )


def classify_worker_mode(
    workers: int, topology: HostTopology | None = None
) -> str:
    """Classify worker count into 'serial', 'physical_cores', or 'smt'."""

    worker_count = _positive_integer(workers, name="workers")
    if worker_count == 1:
        return "serial"
    topo = topology or detect_host_topology()
    if worker_count <= topo.physical_cores:
        return "physical_cores"
    return "smt"


@dataclass(frozen=True)
class ScalingMetrics:
    """Strong/weak scaling summary with Karp-Flatt fraction and slowdown detection."""

    workers: int
    worker_mode: str
    scaling_type: str
    serial_seconds: float
    parallel_seconds: float
    speedup: float
    efficiency: float
    karp_flatt_fe: float | None
    negative_speedup: bool

    def to_dict(self) -> dict[str, int | float | str | bool | None]:
        return {
            "workers": self.workers,
            "worker_mode": self.worker_mode,
            "scaling_type": self.scaling_type,
            "serial_seconds": self.serial_seconds,
            "parallel_seconds": self.parallel_seconds,
            "speedup": self.speedup,
            "efficiency": self.efficiency,
            "karp_flatt_fe": self.karp_flatt_fe,
            "negative_speedup": self.negative_speedup,
        }


class _ScalingValues(NamedTuple):
    speedup: float
    efficiency: float
    karp_flatt_fe: float | None
    negative_speedup: bool


def _rounded_metric(value: Fraction) -> float:
    try:
        return float(value)
    except OverflowError:
        return math.inf if value > 0 else -math.inf


def _scaling_values(t1: float, tp: float, workers: int, *, weak: bool) -> _ScalingValues:
    if tp == 0.0:
        return _ScalingValues(math.inf, math.inf, None, False)

    # Work with the measured binary64 values exactly. Intermediate products
    # such as workers * tp may overflow even when every metric is finite.
    baseline = Fraction(t1) * (workers if weak else 1)
    elapsed = Fraction(tp)
    ratio = baseline / elapsed
    speedup = _rounded_metric(ratio)
    efficiency = _rounded_metric(ratio / workers)
    fraction = None
    if workers > 1 and math.isfinite(speedup) and speedup > 0.0:
        # (p/S - 1)/(p - 1) applies to both choices of the baseline.
        fraction = _rounded_metric((workers / ratio - 1) / (workers - 1))
    return _ScalingValues(speedup, efficiency, fraction, workers > 1 and elapsed > baseline)


def compute_scaling_metrics(
    serial_seconds: float,
    parallel_seconds: float,
    workers: int,
    *,
    scaling_type: str = "strong",
    topology: HostTopology | None = None,
) -> ScalingMetrics:
    """Compute speedup, parallel efficiency, Karp-Flatt f_e, and negative-speedup flag."""

    worker_count = _positive_integer(workers, name="workers")
    if scaling_type not in {"strong", "weak"}:
        raise ValueError("scaling_type must be 'strong' or 'weak'")
    t1 = float(serial_seconds)
    tp = float(parallel_seconds)
    if not math.isfinite(t1) or t1 < 0.0:
        raise ValueError("serial_seconds must be non-negative and finite")
    if not math.isfinite(tp) or tp < 0.0:
        raise ValueError("parallel_seconds must be non-negative and finite")

    worker_mode = classify_worker_mode(worker_count, topology)
    values = _scaling_values(t1, tp, worker_count, weak=scaling_type == "weak")
    return ScalingMetrics(
        workers=worker_count,
        worker_mode=worker_mode,
        scaling_type=scaling_type,
        serial_seconds=t1,
        parallel_seconds=tp,
        speedup=values.speedup,
        efficiency=values.efficiency,
        karp_flatt_fe=values.karp_flatt_fe,
        negative_speedup=values.negative_speedup,
    )


class OrderedExecutor:
    """Reusable ordered executor; create worker processes/threads only once."""

    def __init__(self, workers: int | None = None, *, backend: str = "thread") -> None:
        worker_count = workers if workers is not None else min(32, os.cpu_count() or 1)
        self.workers = _positive_integer(worker_count, name="workers")
        if backend not in {"serial", "thread", "process"}:
            raise ValueError("backend must be 'serial', 'thread', or 'process'")
        self.backend = backend
        self._executor: ThreadPoolExecutor | ProcessPoolExecutor | None = None

    def __enter__(self: _ExecutorT) -> _ExecutorT:
        if self.backend == "thread" and self.workers > 1:
            self._executor = ThreadPoolExecutor(max_workers=self.workers)
        elif self.backend == "process" and self.workers > 1:
            self._executor = ProcessPoolExecutor(max_workers=self.workers)
        return self

    def map(
        self,
        function: Callable[[InputT], OutputT],
        inputs: Iterable[InputT],
    ) -> tuple[OutputT, ...]:
        items = tuple(inputs)
        if self._executor is None:
            return tuple(function(item) for item in items)
        return tuple(self._executor.map(function, items))

    def __exit__(self, _type: object, _value: object, _traceback: object) -> None:
        if self._executor is not None:
            self._executor.shutdown(wait=True)
            self._executor = None


@dataclass(frozen=True)
class TimingSummary:
    """Robust wall-clock summary for repeated executions."""

    samples: tuple[float, ...]

    def __post_init__(self) -> None:
        values = tuple(float(value) for value in self.samples)
        if not values or any(not math.isfinite(value) or value < 0.0 for value in values):
            raise ValueError("timing samples must be non-negative finite values")
        object.__setattr__(self, "samples", values)

    @property
    def median(self) -> float:
        middle = float(statistics.median(self.samples))
        if math.isfinite(middle):
            return middle
        # The sum of the two central observations overflowed before averaging.
        return float(statistics.median(map(Fraction, self.samples)))

    @property
    def minimum(self) -> float:
        return min(self.samples)

    @property
    def maximum(self) -> float:
        return max(self.samples)


@dataclass(frozen=True)
class ParallelRun(Generic[OutputT]):
    """Results and timings from equivalent serial and parallel workloads."""

    serial_values: tuple[OutputT, ...]
    parallel_values: tuple[OutputT, ...]
    serial_timing: TimingSummary
    parallel_timing: TimingSummary
    workers: int
    backend: str
    maximum_error: float

    def _effective_workers(self) -> int:
        return 1 if self.backend == "serial" else self.workers

    def _strong_values(self) -> _ScalingValues:
        return _scaling_values(
            self.serial_timing.median, self.parallel_timing.median,
            self._effective_workers(), weak=False,
        )

    @property
    def speedup(self) -> float:
        return self._strong_values().speedup

    @property
    def efficiency(self) -> float:
        return self._strong_values().efficiency

    @property
    def karp_flatt_fe(self) -> float | None:
        return self._strong_values().karp_flatt_fe

    @property
    def negative_speedup(self) -> bool:
        return self._strong_values().negative_speedup

    def worker_mode(self, topology: HostTopology | None = None) -> str:
        if self.backend == "serial":
            return "serial"
        return classify_worker_mode(self.workers, topology)

    def scaling_metrics(
        self,
        *,
        scaling_type: str = "strong",
        topology: HostTopology | None = None,
    ) -> ScalingMetrics:
        return compute_scaling_metrics(
            self.serial_timing.median,
            self.parallel_timing.median,
            self._effective_workers(),
            scaling_type=scaling_type,
            topology=topology,
        )


def _positive_integer(value: int, *, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{name} must be an integer")
    if value <= 0:
        raise ValueError(f"{name} must be positive")
    return value


def _default_error(left: object, right: object) -> float:
    """Return a recursive maximum absolute error for numeric structures."""

    if isinstance(left, (int, float)) and not isinstance(left, bool):
        if not isinstance(right, (int, float)) or isinstance(right, bool):
            return math.inf
        return abs(float(left) - float(right))
    if isinstance(left, Sequence) and not isinstance(left, (str, bytes)):
        if not isinstance(right, Sequence) or isinstance(right, (str, bytes)):
            return math.inf
        if len(left) != len(right):
            return math.inf
        return max(
            (_default_error(a, b) for a, b in zip(left, right)), default=0.0
        )
    return 0.0 if left == right else math.inf


def ordered_map(
    function: Callable[[InputT], OutputT],
    inputs: Iterable[InputT],
    *,
    workers: int | None = None,
    backend: str = "thread",
) -> tuple[OutputT, ...]:
    """Evaluate a workload concurrently while preserving input order."""

    items = tuple(inputs)
    worker_count = workers if workers is not None else min(32, os.cpu_count() or 1)
    worker_count = _positive_integer(worker_count, name="workers")
    if backend == "serial" or worker_count == 1:
        return tuple(function(item) for item in items)
    executors = {
        "thread": ThreadPoolExecutor,
        "process": ProcessPoolExecutor,
    }
    try:
        executor_type = executors[backend]
    except KeyError as exc:
        raise ValueError("backend must be 'serial', 'thread', or 'process'") from exc
    with executor_type(max_workers=worker_count) as executor:
        return tuple(executor.map(function, items))


def benchmark_ordered_map(
    function: Callable[[InputT], OutputT],
    inputs: Iterable[InputT],
    *,
    workers: int | None = None,
    backend: str = "thread",
    warmups: int = 1,
    repeats: int = 3,
    error: Callable[[OutputT, OutputT], float] | None = None,
    tolerance: float = 0.0,
) -> ParallelRun[OutputT]:
    """Time and validate serial and parallel executions of one workload.

    Timing is intentionally reported, never asserted to be faster: speedup is
    hardware-, interpreter-, and workload-dependent.
    """

    items = tuple(inputs)
    worker_count = workers if workers is not None else min(32, os.cpu_count() or 1)
    worker_count = _positive_integer(worker_count, name="workers")
    if not isinstance(warmups, int) or isinstance(warmups, bool):
        raise TypeError("warmups must be an integer")
    if warmups < 0:
        raise ValueError("warmups must be non-negative")
    warmup_count = warmups
    repeat_count = _positive_integer(repeats, name="repeats")
    if isinstance(tolerance, bool):
        raise TypeError("tolerance must be a real number")
    tolerance = float(tolerance)
    if not math.isfinite(tolerance) or tolerance < 0.0:
        raise ValueError("tolerance must be non-negative and finite")
    if error is not None and not callable(error):
        raise TypeError("error must be callable")
    error_function = error or _default_error

    serial_samples: list[float] = []
    parallel_samples: list[float] = []
    serial_values: tuple[OutputT, ...] = ()
    parallel_values: tuple[OutputT, ...] = ()
    # Keep one pool alive for all warm-ups and measurements.  This measures
    # the reusable execution path rather than repeatedly charging process or
    # thread creation to the simulated workload.
    with OrderedExecutor(worker_count, backend=backend) as executor:
        for _ in range(warmup_count):
            tuple(function(item) for item in items)
            executor.map(function, items)

        for _ in range(repeat_count):
            started = time.perf_counter()
            serial_values = tuple(function(item) for item in items)
            serial_samples.append(time.perf_counter() - started)

            started = time.perf_counter()
            parallel_values = executor.map(function, items)
            parallel_samples.append(time.perf_counter() - started)

    errors = tuple(
        float(error_function(a, b))
        for a, b in zip(serial_values, parallel_values)
    )
    if any(not math.isfinite(value) or value < 0.0 for value in errors):
        raise ValueError("error metric must return non-negative finite values")
    maximum_error = max(errors, default=0.0)
    if len(serial_values) != len(parallel_values) or maximum_error > tolerance:
        raise ValueError(
            "serial and parallel results differ: "
            f"maximum error {maximum_error!r} exceeds {tolerance!r}"
        )
    return ParallelRun(
        serial_values,
        parallel_values,
        TimingSummary(tuple(serial_samples)),
        TimingSummary(tuple(parallel_samples)),
        worker_count,
        backend,
        maximum_error,
    )
