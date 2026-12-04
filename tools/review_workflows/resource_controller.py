"""Dynamic host resource admission controller with 4-tier backpressure and hysteresis."""

from __future__ import annotations

import argparse
import json
import os
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

KIB_PER_GIB = 1024 * 1024
DEFAULT_HYSTERESIS_SECONDS = 120.0

STATE_ORDER: tuple[str, ...] = ("GREEN", "YELLOW", "ORANGE", "RED")
STATE_RANK: dict[str, int] = {name: idx for idx, name in enumerate(STATE_ORDER)}

STATE_LIMITS: dict[str, dict[str, int]] = {
    "GREEN": {"max_workers": 3, "max_light_tasks": 2, "max_heavy_tasks": 1},
    "YELLOW": {"max_workers": 2, "max_light_tasks": 1, "max_heavy_tasks": 0},
    "ORANGE": {"max_workers": 1, "max_light_tasks": 1, "max_heavy_tasks": 0},
    "RED": {"max_workers": 0, "max_light_tasks": 0, "max_heavy_tasks": 0},
}

MEM_GREEN_MIN_GIB = 2.5
MEM_YELLOW_MIN_GIB = 1.5
MEM_ORANGE_MIN_GIB = 0.75

TASK_KIND_ALIASES: dict[str, str] = {
    "worker": "worker",
    "workers": "worker",
    "light": "light",
    "light_task": "light",
    "light_tasks": "light",
    "heavy": "heavy",
    "heavy_task": "heavy",
    "heavy_tasks": "heavy",
}

TASK_LIMIT_KEY: dict[str, str] = {
    "worker": "max_workers",
    "light": "max_light_tasks",
    "heavy": "max_heavy_tasks",
}


class AdmissionDeniedError(RuntimeError):
    """Raised when an operation cannot be admitted under current resource limits."""


@dataclass(frozen=True)
class SlotLease:
    slot_id: str
    task_kind: str
    label: str
    acquired_at: float
    state_at_acquire: str


def normalize_task_kind(task_kind: str) -> str:
    key = task_kind.strip().lower()
    if key not in TASK_KIND_ALIASES:
        raise ValueError(
            f"Unsupported task_kind {task_kind!r}; expected one of {sorted(TASK_KIND_ALIASES)}"
        )
    return TASK_KIND_ALIASES[key]


def _more_restrictive(state_a: str, state_b: str) -> str:
    return state_a if STATE_RANK[state_a] >= STATE_RANK[state_b] else state_b


def _read_meminfo(proc_root: Path) -> dict[str, int]:
    path = proc_root / "meminfo"
    values: dict[str, int] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="ascii", errors="replace").splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        parts = rest.strip().split()
        if parts and parts[0].isdigit():
            values[key.strip()] = int(parts[0])
    return values


def _read_psi_file(path: Path) -> dict[str, dict[str, float]] | None:
    if not path.is_file():
        return None
    try:
        text = path.read_text(encoding="ascii", errors="replace")
    except OSError:
        return None
    parsed: dict[str, dict[str, float]] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        tokens = line.split()
        kind = tokens[0]
        if kind not in {"some", "full"}:
            continue
        metrics: dict[str, float] = {}
        for tok in tokens[1:]:
            if "=" not in tok:
                continue
            k, v = tok.split("=", 1)
            try:
                metrics[k] = float(v)
            except ValueError:
                continue
        parsed[kind] = metrics
    return parsed or None


def _read_vmstat(proc_root: Path) -> dict[str, int]:
    path = proc_root / "vmstat"
    result: dict[str, int] = {"pswpin": 0, "pswpout": 0, "oom_kill": 0}
    if not path.is_file():
        return result
    for line in path.read_text(encoding="ascii", errors="replace").splitlines():
        parts = line.strip().split()
        if len(parts) == 2 and parts[0] in result and parts[1].isdigit():
            result[parts[0]] = int(parts[1])
    return result


def _read_cpu_topology(proc_root: Path) -> dict[str, int | None]:
    cpuinfo = proc_root / "cpuinfo"
    logical_from_os = os.cpu_count() or 1
    if not cpuinfo.is_file():
        return {"logical_cpus": logical_from_os, "physical_cores": None}
    pairs: set[tuple[str, str]] = set()
    processor_count = 0
    phys_id = "0"
    core_id = ""
    for line in cpuinfo.read_text(encoding="ascii", errors="replace").splitlines():
        if not line.strip():
            if core_id:
                pairs.add((phys_id, core_id))
            phys_id = "0"
            core_id = ""
        elif ":" in line:
            key, val = [p.strip() for p in line.split(":", 1)]
            if key == "processor":
                processor_count += 1
            elif key == "physical id":
                phys_id = val
            elif key == "core id":
                core_id = val
    if core_id:
        pairs.add((phys_id, core_id))
    logical = processor_count if processor_count > 0 else logical_from_os
    physical = len(pairs) if pairs else None
    return {"logical_cpus": logical, "physical_cores": physical}


def sample_host_resources(
    *,
    proc_root: Path = Path("/proc"),
    prev_vmstat: dict[str, int] | None = None,
    interval_s: float = 0.0,
    active_workers: int = 0,
    active_light_tasks: int = 0,
    active_heavy_tasks: int = 0,
) -> dict[str, Any]:
    """Sample live host memory, PSI, vmstat deltas, CPU topology, and active counts."""
    measured_interval_s = max(0.0, float(interval_s))
    baseline_vmstat = prev_vmstat
    if baseline_vmstat is None and measured_interval_s > 0.0:
        baseline_vmstat = _read_vmstat(proc_root)
        time.sleep(measured_interval_s)

    meminfo = _read_meminfo(proc_root)
    mem_total_kib = int(meminfo.get("MemTotal", 0))
    mem_free_kib = int(meminfo.get("MemFree", 0))
    # Strictly prefer MemAvailable over MemFree for OOM/pressure admission.
    mem_available_kib = int(meminfo.get("MemAvailable", mem_free_kib))
    swap_total_kib = int(meminfo.get("SwapTotal", 0))
    swap_free_kib = int(meminfo.get("SwapFree", 0))
    swap_used_kib = max(0, swap_total_kib - swap_free_kib)

    pressure = {
        "memory": _read_psi_file(proc_root / "pressure" / "memory"),
        "cpu": _read_psi_file(proc_root / "pressure" / "cpu"),
        "io": _read_psi_file(proc_root / "pressure" / "io"),
    }

    vm_now = _read_vmstat(proc_root)
    if baseline_vmstat is not None:
        pswpin_delta = max(0, vm_now["pswpin"] - int(baseline_vmstat.get("pswpin", 0)))
        pswpout_delta = max(0, vm_now["pswpout"] - int(baseline_vmstat.get("pswpout", 0)))
        oom_kill_delta = max(0, vm_now["oom_kill"] - int(baseline_vmstat.get("oom_kill", 0)))
    else:
        pswpin_delta = 0
        pswpout_delta = 0
        oom_kill_delta = 0

    if measured_interval_s > 0.0:
        pswpin_per_s = pswpin_delta / measured_interval_s
        pswpout_per_s = pswpout_delta / measured_interval_s
    else:
        pswpin_per_s = 0.0
        pswpout_per_s = 0.0

    cpu_info = _read_cpu_topology(proc_root)

    return {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mem_total_kib": mem_total_kib,
        "mem_free_kib": mem_free_kib,
        "mem_available_kib": mem_available_kib,
        "mem_available_gib": round(mem_available_kib / KIB_PER_GIB, 4),
        "mem_free_gib": round(mem_free_kib / KIB_PER_GIB, 4),
        "swap_total_kib": swap_total_kib,
        "swap_free_kib": swap_free_kib,
        "swap_used_gib": round(swap_used_kib / KIB_PER_GIB, 4),
        "swap_total_gib": round(swap_total_kib / KIB_PER_GIB, 4),
        "cpu": cpu_info,
        "pressure": pressure,
        "vmstat": {
            "pswpin": vm_now["pswpin"],
            "pswpout": vm_now["pswpout"],
            "oom_kill": vm_now["oom_kill"],
            "pswpin_delta": pswpin_delta,
            "pswpout_delta": pswpout_delta,
            "oom_kill_delta": oom_kill_delta,
            "pswpin_per_s": round(pswpin_per_s, 3),
            "pswpout_per_s": round(pswpout_per_s, 3),
            "interval_s": round(measured_interval_s, 4),
        },
        "active_counts": {
            "workers": int(active_workers),
            "light_tasks": int(active_light_tasks),
            "heavy_tasks": int(active_heavy_tasks),
        },
    }


def _evaluate_memory_state(mem_available_gib: float) -> tuple[str, str]:
    if mem_available_gib < MEM_ORANGE_MIN_GIB:
        return "RED", f"mem_available_gib={mem_available_gib:.3f} < {MEM_ORANGE_MIN_GIB}"
    if mem_available_gib < MEM_YELLOW_MIN_GIB:
        return (
            "ORANGE",
            f"mem_available_gib={mem_available_gib:.3f} in [{MEM_ORANGE_MIN_GIB}, {MEM_YELLOW_MIN_GIB})",
        )
    if mem_available_gib < MEM_GREEN_MIN_GIB:
        return (
            "YELLOW",
            f"mem_available_gib={mem_available_gib:.3f} in [{MEM_YELLOW_MIN_GIB}, {MEM_GREEN_MIN_GIB})",
        )
    return "GREEN", f"mem_available_gib={mem_available_gib:.3f} >= {MEM_GREEN_MIN_GIB}"


def _evaluate_psi_memory(psi: dict[str, dict[str, float]] | None) -> tuple[str, str | None]:
    if not psi:
        return "GREEN", None
    some = psi.get("some", {})
    full = psi.get("full", {})
    f10 = float(full.get("avg10", 0.0))
    f60 = float(full.get("avg60", 0.0))
    s10 = float(some.get("avg10", 0.0))
    s60 = float(some.get("avg60", 0.0))

    if f60 >= 10.0 or f10 >= 25.0 or s60 >= 40.0:
        return "RED", f"psi.memory severe (full avg10={f10:.2f}, avg60={f60:.2f}, some avg60={s60:.2f})"
    if f60 >= 2.0 or f10 >= 5.0 or s60 >= 15.0 or s10 >= 25.0:
        return "ORANGE", f"psi.memory sustained (full avg10={f10:.2f}, avg60={f60:.2f}, some avg10={s10:.2f})"
    if f10 >= 1.0 or s60 >= 5.0 or s10 >= 10.0:
        return "YELLOW", f"psi.memory elevated (full avg10={f10:.2f}, some avg10={s10:.2f}, avg60={s60:.2f})"
    return "GREEN", None


def _evaluate_psi_io(psi: dict[str, dict[str, float]] | None) -> tuple[str, str | None]:
    if not psi:
        return "GREEN", None
    some = psi.get("some", {})
    full = psi.get("full", {})
    f10 = float(full.get("avg10", 0.0))
    f60 = float(full.get("avg60", 0.0))
    s60 = float(some.get("avg60", 0.0))

    if f60 >= 30.0 or f10 >= 50.0:
        return "RED", f"psi.io severe (full avg10={f10:.2f}, avg60={f60:.2f})"
    if f60 >= 10.0 or s60 >= 35.0:
        return "ORANGE", f"psi.io sustained (full avg60={f60:.2f}, some avg60={s60:.2f})"
    if f10 >= 5.0 or s60 >= 15.0:
        return "YELLOW", f"psi.io elevated (full avg10={f10:.2f}, some avg60={s60:.2f})"
    return "GREEN", None


def _evaluate_psi_cpu(psi: dict[str, dict[str, float]] | None) -> tuple[str, str | None]:
    if not psi:
        return "GREEN", None
    some = psi.get("some", {})
    s10 = float(some.get("avg10", 0.0))
    s60 = float(some.get("avg60", 0.0))
    if s60 >= 50.0 and s10 >= 50.0:
        return "ORANGE", f"psi.cpu sustained contention (some avg10={s10:.2f}, avg60={s60:.2f})"
    if s60 >= 25.0 or s10 >= 35.0:
        return "YELLOW", f"psi.cpu elevated contention (some avg10={s10:.2f}, avg60={s60:.2f})"
    return "GREEN", None


def _evaluate_swap_thrashing(vmstat: dict[str, Any]) -> tuple[str, str | None]:
    in_rate = float(vmstat.get("pswpin_per_s", 0.0))
    out_rate = float(vmstat.get("pswpout_per_s", 0.0))
    total_rate = in_rate + out_rate
    if total_rate >= 500.0 or (in_rate >= 200.0 and out_rate >= 200.0):
        return (
            "RED",
            f"active swap thrashing severe (pswpin={in_rate:.1f}/s, pswpout={out_rate:.1f}/s)",
        )
    if total_rate >= 100.0:
        return (
            "ORANGE",
            f"active swap activity sustained (pswpin={in_rate:.1f}/s, pswpout={out_rate:.1f}/s)",
        )
    if total_rate >= 20.0:
        return (
            "YELLOW",
            f"active swap activity elevated (pswpin={in_rate:.1f}/s, pswpout={out_rate:.1f}/s)",
        )
    return "GREEN", None


def evaluate_resource_state(sample: dict[str, Any]) -> dict[str, Any]:
    """Evaluate 4-tier state machine taking most restrictive signal across MemAvailable, PSI, swap, OOM."""
    if "mem_available_gib" in sample:
        mem_avail_gib = float(sample["mem_available_gib"])
    elif "mem_available_kib" in sample:
        mem_avail_gib = float(sample["mem_available_kib"]) / KIB_PER_GIB
    else:
        raise KeyError("sample must provide 'mem_available_gib' or 'mem_available_kib'")

    pressure = sample.get("pressure") or {}
    vmstat = sample.get("vmstat") or {}

    mem_state, mem_reason = _evaluate_memory_state(mem_avail_gib)
    psi_mem_state, psi_mem_reason = _evaluate_psi_memory(pressure.get("memory"))
    psi_io_state, psi_io_reason = _evaluate_psi_io(pressure.get("io"))
    psi_cpu_state, psi_cpu_reason = _evaluate_psi_cpu(pressure.get("cpu"))
    swap_state, swap_reason = _evaluate_swap_thrashing(vmstat)

    oom_delta = int(vmstat.get("oom_kill_delta", 0))
    if oom_delta > 0:
        oom_state = "RED"
        oom_reason: str | None = f"active oom_kill surge detected (delta={oom_delta})"
    else:
        oom_state = "GREEN"
        oom_reason = None

    component_states = {
        "memory": mem_state,
        "psi_memory": psi_mem_state,
        "psi_io": psi_io_state,
        "psi_cpu": psi_cpu_state,
        "swap_thrashing": swap_state,
        "oom": oom_state,
    }

    overall = "GREEN"
    for comp in component_states.values():
        overall = _more_restrictive(overall, comp)

    reasons = [
        r
        for r in (mem_reason, psi_mem_reason, psi_io_reason, psi_cpu_reason, swap_reason, oom_reason)
        if r is not None
    ]

    return {
        "state": overall,
        "limits": dict(STATE_LIMITS[overall]),
        "component_states": component_states,
        "reasons": reasons,
    }


class AdmissionController:
    """Stateful dynamic admission controller with immediate backpressure and >=120s step-up hysteresis."""

    def __init__(
        self,
        *,
        hysteresis_seconds: float = DEFAULT_HYSTERESIS_SECONDS,
        clock: Callable[[], float] | None = None,
        sampler: Callable[[], dict[str, Any]] | None = None,
        proc_root: Path = Path("/proc"),
        initial_sample: dict[str, Any] | None = None,
    ) -> None:
        if hysteresis_seconds < 0.0:
            raise ValueError("hysteresis_seconds must be >= 0.0")
        self.hysteresis_seconds = float(hysteresis_seconds)
        self._clock: Callable[[], float] = clock or time.monotonic
        self._sampler = sampler
        self._proc_root = proc_root
        self._lock = threading.RLock()

        self._active_slots: dict[str, SlotLease] = {}
        self._effective_state: str | None = None
        self._raw_state: str | None = None
        self._last_raw_state: str | None = None
        self._safer_since: float | None = None
        self._last_sample: dict[str, Any] | None = None
        self._last_evaluation: dict[str, Any] | None = None
        self._last_vmstat: dict[str, int] | None = None
        self._last_sample_time: float | None = None

        if initial_sample is not None:
            self.update(sample=initial_sample)

    def _active_counts_locked(self) -> dict[str, int]:
        counts = {"workers": 0, "light_tasks": 0, "heavy_tasks": 0}
        for lease in self._active_slots.values():
            if lease.task_kind == "worker":
                counts["workers"] += 1
            elif lease.task_kind == "light":
                counts["light_tasks"] += 1
            elif lease.task_kind == "heavy":
                counts["heavy_tasks"] += 1
        return counts

    def _obtain_sample_locked(self, now: float, sample: dict[str, Any] | None) -> dict[str, Any]:
        counts = self._active_counts_locked()
        if sample is not None:
            copied = dict(sample)
            copied["active_counts"] = dict(counts)
            return copied
        if self._sampler is not None:
            sampled = dict(self._sampler())
            sampled["active_counts"] = dict(counts)
            return sampled
        elapsed = (
            max(0.0, now - self._last_sample_time)
            if self._last_sample_time is not None
            else 0.0
        )
        return sample_host_resources(
            proc_root=self._proc_root,
            prev_vmstat=self._last_vmstat,
            interval_s=elapsed,
            active_workers=counts["workers"],
            active_light_tasks=counts["light_tasks"],
            active_heavy_tasks=counts["heavy_tasks"],
        )

    def update(self, *, sample: dict[str, Any] | None = None) -> dict[str, Any]:
        """Sample host resources, evaluate raw state, and apply backpressure/hysteresis."""
        with self._lock:
            now = float(self._clock())
            current_sample = self._obtain_sample_locked(now, sample)
            vmstat = current_sample.get("vmstat")
            if isinstance(vmstat, dict) and {"pswpin", "pswpout", "oom_kill"}.issubset(vmstat):
                self._last_vmstat = {
                    "pswpin": int(vmstat["pswpin"]),
                    "pswpout": int(vmstat["pswpout"]),
                    "oom_kill": int(vmstat["oom_kill"]),
                }
            self._last_sample_time = now
            self._last_sample = current_sample

            evaluation = evaluate_resource_state(current_sample)
            self._last_evaluation = evaluation
            raw_state = evaluation["state"]
            self._raw_state = raw_state

            if self._effective_state is None:
                self._effective_state = raw_state
                self._last_raw_state = raw_state
                self._safer_since = None
            else:
                raw_rank = STATE_RANK[raw_state]
                eff_rank = STATE_RANK[self._effective_state]
                if raw_rank > eff_rank:
                    # Immediate downgrade on worsening pressure; active tasks are never killed.
                    self._effective_state = raw_state
                    self._safer_since = None
                elif raw_rank == eff_rank:
                    self._safer_since = None
                else:
                    # Strictly safer than current effective state.
                    prev_raw_rank = (
                        STATE_RANK[self._last_raw_state]
                        if self._last_raw_state is not None
                        else raw_rank
                    )
                    if self._safer_since is None or raw_rank > prev_raw_rank:
                        self._safer_since = now
                    elif (now - self._safer_since) >= self.hysteresis_seconds:
                        # Step concurrency up by +1 tier (at most +1 slot per dimension).
                        self._effective_state = STATE_ORDER[eff_rank - 1]
                        if STATE_RANK[self._effective_state] > raw_rank:
                            self._safer_since = now
                        else:
                            self._safer_since = None
                self._last_raw_state = raw_state

            return self._snapshot_locked(now)

    def _snapshot_locked(self, now: float) -> dict[str, Any]:
        eff_state = self._effective_state or "RED"
        limits = dict(STATE_LIMITS[eff_state])
        counts = self._active_counts_locked()
        safer_elapsed = (
            round(max(0.0, now - self._safer_since), 3)
            if self._safer_since is not None
            else 0.0
        )
        return {
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "effective_state": eff_state,
            "raw_state": self._raw_state or eff_state,
            "limits": limits,
            "active_counts": counts,
            "hysteresis_seconds": self.hysteresis_seconds,
            "safer_state_elapsed_seconds": safer_elapsed,
            "sample": self._last_sample,
            "evaluation": self._last_evaluation,
        }

    def status(self, *, refresh: bool = True, sample: dict[str, Any] | None = None) -> dict[str, Any]:
        with self._lock:
            if refresh or self._effective_state is None or sample is not None:
                return self.update(sample=sample)
            return self._snapshot_locked(float(self._clock()))

    def check_admission(
        self, task_kind: str = "worker", *, sample: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        norm_kind = normalize_task_kind(task_kind)
        with self._lock:
            snap = self.update(sample=sample)
            eff_state = snap["effective_state"]
            limits = snap["limits"]
            counts = snap["active_counts"]
            limit_key = TASK_LIMIT_KEY[norm_kind]
            count_key = {
                "worker": "workers",
                "light": "light_tasks",
                "heavy": "heavy_tasks",
            }[norm_kind]
            limit = int(limits[limit_key])
            active = int(counts[count_key])
            admitted = active < limit
            reason = (
                f"admitted {norm_kind} ({active}/{limit} active in {eff_state})"
                if admitted
                else f"denied {norm_kind} ({active}/{limit} active in {eff_state})"
            )
            return {
                "admitted": admitted,
                "task_kind": norm_kind,
                "effective_state": eff_state,
                "raw_state": snap["raw_state"],
                "limits": limits,
                "active_counts": counts,
                "reason": reason,
                "safer_state_elapsed_seconds": snap["safer_state_elapsed_seconds"],
            }

    def can_admit(
        self, task_kind: str = "worker", *, sample: dict[str, Any] | None = None
    ) -> bool:
        return bool(self.check_admission(task_kind, sample=sample)["admitted"])

    def acquire_slot(
        self,
        task_kind: str = "worker",
        *,
        label: str = "",
        sample: dict[str, Any] | None = None,
        raise_on_deny: bool = False,
    ) -> SlotLease | None:
        norm_kind = normalize_task_kind(task_kind)
        with self._lock:
            decision = self.check_admission(norm_kind, sample=sample)
            if not decision["admitted"]:
                if raise_on_deny:
                    raise AdmissionDeniedError(decision["reason"])
                return None
            lease = SlotLease(
                slot_id=f"{norm_kind}-{uuid.uuid4().hex[:12]}",
                task_kind=norm_kind,
                label=label or norm_kind,
                acquired_at=float(self._clock()),
                state_at_acquire=decision["effective_state"],
            )
            self._active_slots[lease.slot_id] = lease
            return lease

    def release_slot(self, slot_or_id: SlotLease | str | None) -> bool:
        if slot_or_id is None:
            return False
        slot_id = slot_or_id.slot_id if isinstance(slot_or_id, SlotLease) else str(slot_or_id)
        with self._lock:
            return self._active_slots.pop(slot_id, None) is not None

    @contextmanager
    def slot(
        self,
        task_kind: str = "worker",
        *,
        label: str = "",
        sample: dict[str, Any] | None = None,
    ) -> Iterator[SlotLease]:
        lease = self.acquire_slot(
            task_kind, label=label, sample=sample, raise_on_deny=True
        )
        assert lease is not None
        try:
            yield lease
        finally:
            self.release_slot(lease)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true", help="Report current resource state")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable ASCII JSON")
    parser.add_argument(
        "--interval",
        type=float,
        default=0.1,
        help="Sampling window in seconds for vmstat swap/oom rate calculation",
    )
    parser.add_argument("--proc-root", type=Path, default=Path("/proc"))
    args = parser.parse_args(argv)

    sample = sample_host_resources(
        proc_root=args.proc_root.resolve(),
        interval_s=max(0.0, args.interval),
    )
    controller = AdmissionController(proc_root=args.proc_root.resolve(), initial_sample=sample)
    report = controller.status(refresh=False)

    if args.json or not args.status:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    else:
        lim = report["limits"]
        mem_gib = report["sample"]["mem_available_gib"]
        print(
            f"state={report['effective_state']} mem_available={mem_gib:.3f}GiB "
            f"workers={lim['max_workers']} light={lim['max_light_tasks']} "
            f"heavy={lim['max_heavy_tasks']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
