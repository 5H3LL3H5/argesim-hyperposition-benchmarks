"""Dynamic host resource admission controller with 4-tier backpressure and hysteresis."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import tempfile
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
BYTES_PER_GIB = 1024 * 1024 * 1024
DEFAULT_HYSTERESIS_SECONDS = 120.0
DEFAULT_TMPDIR_MIN_AVAIL_GIB = 1.0
DEFAULT_TMPDIR_ROOT = Path("/home/lstenzel/.cache/argesim-tmp")
DEFAULT_STATE_FILENAME = "resource_controller_state.json"

STATE_ORDER: tuple[str, ...] = ("GREEN", "YELLOW", "ORANGE", "RED")
STATE_RANK: dict[str, int] = {name: idx for idx, name in enumerate(STATE_ORDER)}

STATE_LIMITS: dict[str, dict[str, int]] = {
    "GREEN": {"max_workers": 3, "max_light_tasks": 2, "max_heavy_tasks": 1},
    "YELLOW": {"max_workers": 2, "max_light_tasks": 1, "max_heavy_tasks": 0},
    "ORANGE": {"max_workers": 1, "max_light_tasks": 1, "max_heavy_tasks": 0},
    "RED": {"max_workers": 0, "max_light_tasks": 0, "max_heavy_tasks": 0},
}

SINGLE_THREAD_ENV: dict[str, str] = {
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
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


def default_tmpdir_root() -> Path:
    env_root = os.environ.get("ARGESIM_TMPDIR_ROOT", "").strip()
    if env_root:
        return Path(env_root)
    if DEFAULT_TMPDIR_ROOT.parent.exists():
        return DEFAULT_TMPDIR_ROOT
    return Path.home() / ".cache" / "argesim-tmp"


def default_state_path() -> Path:
    env_state = os.environ.get("ARGESIM_RESOURCE_STATE_FILE", "").strip()
    if env_state:
        return Path(env_state)
    return default_tmpdir_root() / DEFAULT_STATE_FILENAME


def _unescape_mount_path(raw: str) -> str:
    return (
        raw.replace("\\040", " ")
        .replace("\\011", "\t")
        .replace("\\012", "\n")
        .replace("\\134", "\\")
    )


def _lookup_mount_fstype(
    target_path: Path,
    *,
    mounts_path: Path = Path("/proc/mounts"),
) -> tuple[str, str]:
    """Return (mountpoint, fstype) for target_path by longest prefix in mounts_path."""
    if not mounts_path.is_file():
        return "/", "unknown"
    try:
        resolved = target_path.resolve()
    except OSError:
        resolved = target_path
    resolved_str = resolved.as_posix()
    best_mp = "/"
    best_fs = "unknown"
    best_len = -1
    for line in mounts_path.read_text(encoding="ascii", errors="replace").splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        mp = _unescape_mount_path(parts[1])
        fs = parts[2]
        if mp == "/":
            matches = resolved_str.startswith("/")
        else:
            matches = resolved_str == mp or resolved_str.startswith(mp.rstrip("/") + "/")
        if matches and len(mp) >= best_len:
            best_len = len(mp)
            best_mp = mp
            best_fs = fs
    return best_mp, best_fs


def _statvfs_metrics(
    target_path: Path,
    *,
    statvfs_fn: Callable[[Path], Any] | None = None,
) -> dict[str, Any]:
    probe = target_path
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    fn = statvfs_fn or os.statvfs
    st = fn(probe)
    frsize = int(getattr(st, "f_frsize", 0) or getattr(st, "f_bsize", 4096))
    total_bytes = int(st.f_blocks) * frsize
    avail_bytes = int(st.f_bavail) * frsize
    free_bytes = int(st.f_bfree) * frsize
    used_bytes = max(0, total_bytes - free_bytes)
    used_pct = round((used_bytes / total_bytes) * 100.0, 2) if total_bytes > 0 else 0.0
    return {
        "total_bytes": total_bytes,
        "used_bytes": used_bytes,
        "avail_bytes": avail_bytes,
        "total_gib": round(total_bytes / BYTES_PER_GIB, 4),
        "used_gib": round(used_bytes / BYTES_PER_GIB, 4),
        "avail_gib": round(avail_bytes / BYTES_PER_GIB, 4),
        "used_pct": used_pct,
    }


def sample_tmp_tmpfs_usage(
    *,
    tmp_path: Path = Path("/tmp"),
    mounts_path: Path = Path("/proc/mounts"),
    statvfs_fn: Callable[[Path], Any] | None = None,
) -> dict[str, Any]:
    """Collect filesystem type and capacity usage telemetry for /tmp."""
    mountpoint, fstype = _lookup_mount_fstype(tmp_path, mounts_path=mounts_path)
    metrics: dict[str, Any] = {
        "path": tmp_path.as_posix(),
        "mountpoint": mountpoint,
        "fstype": fstype,
        "is_tmpfs": fstype == "tmpfs",
    }
    try:
        metrics.update(_statvfs_metrics(tmp_path, statvfs_fn=statvfs_fn))
    except OSError as exc:
        metrics.update(
            {
                "total_bytes": 0,
                "used_bytes": 0,
                "avail_bytes": 0,
                "total_gib": 0.0,
                "used_gib": 0.0,
                "avail_gib": 0.0,
                "used_pct": 0.0,
                "error": str(exc),
            }
        )
    return metrics


def validate_tmpdir(
    tmpdir: Path | str | None = None,
    *,
    mounts_path: Path = Path("/proc/mounts"),
    statvfs_fn: Callable[[Path], Any] | None = None,
    min_avail_gib: float = DEFAULT_TMPDIR_MIN_AVAIL_GIB,
    allow_tmpfs: bool = False,
) -> dict[str, Any]:
    """Validate that TMPDIR resides on disk-backed storage with sufficient free space."""
    if tmpdir is not None:
        target = Path(tmpdir)
    else:
        env_tmp = os.environ.get("TMPDIR", "").strip()
        target = Path(env_tmp) if env_tmp else default_tmpdir_root()

    mountpoint, fstype = _lookup_mount_fstype(target, mounts_path=mounts_path)
    is_tmpfs = fstype == "tmpfs"
    errors: list[str] = []
    metrics: dict[str, Any] = {
        "total_bytes": 0,
        "used_bytes": 0,
        "avail_bytes": 0,
        "total_gib": 0.0,
        "used_gib": 0.0,
        "avail_gib": 0.0,
        "used_pct": 0.0,
    }
    try:
        metrics = _statvfs_metrics(target, statvfs_fn=statvfs_fn)
    except OSError as exc:
        errors.append(f"statvfs failed for {target}: {exc}")

    if is_tmpfs and not allow_tmpfs:
        errors.append(
            f"TMPDIR {target.as_posix()} is on RAM-backed tmpfs (mountpoint={mountpoint}); "
            "disk-backed storage required"
        )
    if float(metrics["avail_gib"]) < float(min_avail_gib):
        errors.append(
            f"TMPDIR {target.as_posix()} free space {metrics['avail_gib']:.3f} GiB "
            f"< minimum {float(min_avail_gib):.3f} GiB"
        )

    writable = False
    if target.exists():
        writable = os.access(target, os.W_OK | os.X_OK)
    else:
        parent = target.parent
        while not parent.exists() and parent != parent.parent:
            parent = parent.parent
        writable = parent.exists() and os.access(parent, os.W_OK | os.X_OK)
    if not writable:
        errors.append(f"TMPDIR {target.as_posix()} is not writable")

    return {
        "path": target.as_posix(),
        "mountpoint": mountpoint,
        "fstype": fstype,
        "is_tmpfs": is_tmpfs,
        "exists": target.exists(),
        "writable": writable,
        "min_avail_gib": float(min_avail_gib),
        **metrics,
        "ok": len(errors) == 0,
        "errors": errors,
    }


def resolve_disk_tmpdir(
    tmpdir: Path | str | None = None,
    *,
    create: bool = True,
    ensure_disk_backed: bool = True,
    min_avail_gib: float = DEFAULT_TMPDIR_MIN_AVAIL_GIB,
    mounts_path: Path = Path("/proc/mounts"),
    statvfs_fn: Callable[[Path], Any] | None = None,
) -> Path:
    """Resolve and optionally create an owner-only disk-backed TMPDIR."""
    if tmpdir is not None:
        candidate = Path(tmpdir)
    else:
        env_tmp = os.environ.get("TMPDIR", "").strip()
        if env_tmp:
            cand = Path(env_tmp)
            _, fstype = _lookup_mount_fstype(cand, mounts_path=mounts_path)
            if ensure_disk_backed and fstype == "tmpfs":
                candidate = default_tmpdir_root() / "default"
            else:
                candidate = cand
        else:
            candidate = default_tmpdir_root() / "default"

    if create:
        candidate.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(candidate, 0o700)
        except OSError:
            pass

    if ensure_disk_backed:
        telemetry = validate_tmpdir(
            candidate,
            mounts_path=mounts_path,
            statvfs_fn=statvfs_fn,
            min_avail_gib=min_avail_gib,
            allow_tmpfs=False,
        )
        if not telemetry["ok"]:
            raise AdmissionDeniedError("; ".join(telemetry["errors"]))

    return candidate


def build_controlled_env(
    tmpdir: Path | str | None = None,
    *,
    base_env: dict[str, str] | None = None,
    extra_env: dict[str, str] | None = None,
    create: bool = True,
    ensure_disk_backed: bool = True,
    min_avail_gib: float = DEFAULT_TMPDIR_MIN_AVAIL_GIB,
    mounts_path: Path = Path("/proc/mounts"),
    statvfs_fn: Callable[[Path], Any] | None = None,
) -> dict[str, str]:
    """Build subprocess environment enforcing disk-backed TMPDIR/TMP/TEMP and single-thread BLAS."""
    resolved_tmp = resolve_disk_tmpdir(
        tmpdir,
        create=create,
        ensure_disk_backed=ensure_disk_backed,
        min_avail_gib=min_avail_gib,
        mounts_path=mounts_path,
        statvfs_fn=statvfs_fn,
    )
    tmp_str = str(resolved_tmp)
    env = dict(base_env if base_env is not None else os.environ)
    env.update(SINGLE_THREAD_ENV)
    env["TMPDIR"] = tmp_str
    env["TMP"] = tmp_str
    env["TEMP"] = tmp_str
    if extra_env:
        env.update(extra_env)
        if ensure_disk_backed:
            for key in ("TMPDIR", "TMP", "TEMP"):
                val = env.get(key, "")
                if val:
                    check = validate_tmpdir(
                        val,
                        mounts_path=mounts_path,
                        statvfs_fn=statvfs_fn,
                        min_avail_gib=min_avail_gib,
                        allow_tmpfs=False,
                    )
                    if not check["ok"]:
                        raise AdmissionDeniedError("; ".join(check["errors"]))
    return env


def pytest_basetemp_arg(tmpdir: Path | str | None = None) -> str:
    """Return --basetemp=<disk-backed-tmpdir>/pytest argument for pytest invocations."""
    base = resolve_disk_tmpdir(tmpdir, create=True, ensure_disk_backed=True)
    return f"--basetemp={(base / 'pytest').as_posix()}"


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
    tmp_path: Path = Path("/tmp"),
    tmpdir: Path | str | None = None,
    mounts_path: Path | None = None,
    statvfs_fn: Callable[[Path], Any] | None = None,
    min_tmpdir_avail_gib: float = DEFAULT_TMPDIR_MIN_AVAIL_GIB,
) -> dict[str, Any]:
    """Sample live host memory, PSI, vmstat deltas, CPU topology, /tmp tmpfs, and TMPDIR."""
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
    eff_mounts = mounts_path or (
        proc_root / "mounts" if (proc_root / "mounts").is_file() else Path("/proc/mounts")
    )
    tmp_tmpfs_usage = sample_tmp_tmpfs_usage(
        tmp_path=tmp_path,
        mounts_path=eff_mounts,
        statvfs_fn=statvfs_fn,
    )
    tmpdir_telemetry = validate_tmpdir(
        tmpdir,
        mounts_path=eff_mounts,
        statvfs_fn=statvfs_fn,
        min_avail_gib=min_tmpdir_avail_gib,
        allow_tmpfs=False,
    )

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
        "tmp_tmpfs_usage": tmp_tmpfs_usage,
        "tmpdir_telemetry": tmpdir_telemetry,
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


def _evaluate_tmpdir_and_tmpfs(sample: dict[str, Any]) -> tuple[str, str | None]:
    tmpdir_tel = sample.get("tmpdir_telemetry")
    if isinstance(tmpdir_tel, dict) and not tmpdir_tel.get("ok", True):
        errs = "; ".join(str(e) for e in tmpdir_tel.get("errors", []))
        avail = float(tmpdir_tel.get("avail_gib", 0.0))
        if avail < 0.25 or tmpdir_tel.get("is_tmpfs"):
            return "ORANGE", f"tmpdir unsafe: {errs or 'tmpfs or low disk capacity'}"
        return "YELLOW", f"tmpdir capacity warning: {errs}"
    tmp_usage = sample.get("tmp_tmpfs_usage")
    if isinstance(tmp_usage, dict) and tmp_usage.get("is_tmpfs"):
        used_pct = float(tmp_usage.get("used_pct", 0.0))
        if used_pct >= 90.0:
            return "RED", f"/tmp tmpfs critical usage={used_pct:.1f}%"
        if used_pct >= 75.0:
            return "ORANGE", f"/tmp tmpfs high usage={used_pct:.1f}%"
        if used_pct >= 50.0:
            return "YELLOW", f"/tmp tmpfs elevated usage={used_pct:.1f}%"
    return "GREEN", None


def evaluate_resource_state(sample: dict[str, Any]) -> dict[str, Any]:
    """Evaluate 4-tier state machine taking most restrictive signal across MemAvailable, PSI, swap, OOM, tmpdir."""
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
    tmpdir_state, tmpdir_reason = _evaluate_tmpdir_and_tmpfs(sample)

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
        "tmpdir": tmpdir_state,
    }

    overall = "GREEN"
    for comp in component_states.values():
        overall = _more_restrictive(overall, comp)

    reasons = [
        r
        for r in (
            mem_reason,
            psi_mem_reason,
            psi_io_reason,
            psi_cpu_reason,
            swap_reason,
            oom_reason,
            tmpdir_reason,
        )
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
        wall_clock: Callable[[], float] | None = None,
        sampler: Callable[[], dict[str, Any]] | None = None,
        proc_root: Path = Path("/proc"),
        state_path: Path | None = None,
        initial_sample: dict[str, Any] | None = None,
    ) -> None:
        if hysteresis_seconds < 0.0:
            raise ValueError("hysteresis_seconds must be >= 0.0")
        self.hysteresis_seconds = float(hysteresis_seconds)
        self.state_path = Path(state_path) if state_path is not None else None
        if self.state_path is not None:
            self._clock: Callable[[], float] = wall_clock or clock or time.time
        else:
            self._clock = clock or wall_clock or time.monotonic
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

        if self.state_path is not None:
            self._load_persisted_state_locked()

        if initial_sample is not None:
            self.update(sample=initial_sample)

    @contextmanager
    def _state_file_lock(self) -> Iterator[None]:
        if self.state_path is None:
            yield
            return
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        lock_file = self.state_path.with_name(self.state_path.name + ".lock")
        with lock_file.open("a+", encoding="ascii") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def _apply_persisted_payload(self, data: Any) -> None:
        if not isinstance(data, dict):
            return
        eff = data.get("effective_state")
        if eff in STATE_RANK:
            self._effective_state = eff
        raw = data.get("raw_state")
        if raw in STATE_RANK:
            self._raw_state = raw
        lraw = data.get("last_raw_state")
        if lraw in STATE_RANK:
            self._last_raw_state = lraw
        safer_since = data.get("safer_since")
        self._safer_since = float(safer_since) if isinstance(safer_since, (int, float)) else None
        last_time = data.get("last_sample_time")
        self._last_sample_time = float(last_time) if isinstance(last_time, (int, float)) else None
        vm = data.get("last_vmstat")
        if isinstance(vm, dict) and {"pswpin", "pswpout", "oom_kill"}.issubset(vm):
            self._last_vmstat = {
                "pswpin": int(vm["pswpin"]),
                "pswpout": int(vm["pswpout"]),
                "oom_kill": int(vm["oom_kill"]),
            }

    def _load_persisted_state_locked(self) -> None:
        if self.state_path is None or not self.state_path.is_file():
            return
        try:
            raw_bytes = self.state_path.read_bytes()
            if any(b > 0x7F for b in raw_bytes):
                return
            data = json.loads(raw_bytes.decode("ascii"))
            self._apply_persisted_payload(data)
        except (OSError, ValueError, json.JSONDecodeError):
            return

    def _save_persisted_state_locked(self, now: float) -> None:
        if self.state_path is None:
            return
        payload = {
            "schema_version": "1.0",
            "updated_at_epoch": now,
            "updated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "hysteresis_seconds": self.hysteresis_seconds,
            "effective_state": self._effective_state,
            "raw_state": self._raw_state,
            "last_raw_state": self._last_raw_state,
            "safer_since": self._safer_since,
            "last_sample_time": self._last_sample_time,
            "last_vmstat": self._last_vmstat,
        }
        encoded = (json.dumps(payload, indent=2, ensure_ascii=True) + "\n").encode("ascii")
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            prefix=".rc_state_", suffix=".tmp", dir=str(self.state_path.parent)
        )
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, self.state_path)
        finally:
            if os.path.exists(tmp_name):
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass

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
            max(0.0, min(5.0, now - self._last_sample_time))
            if self._last_sample_time is not None
            else 0.0
        )
        return sample_host_resources(
            proc_root=self._proc_root,
            prev_vmstat=self._last_vmstat,
            interval_s=0.0 if self._last_vmstat is None else elapsed,
            active_workers=counts["workers"],
            active_light_tasks=counts["light_tasks"],
            active_heavy_tasks=counts["heavy_tasks"],
        )

    def update(self, *, sample: dict[str, Any] | None = None) -> dict[str, Any]:
        """Sample host resources, evaluate raw state, and apply backpressure/hysteresis."""
        with self._lock:
            with self._state_file_lock():
                if self.state_path is not None:
                    self._load_persisted_state_locked()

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
                    if self._safer_since is not None and now < self._safer_since:
                        self._safer_since = now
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

                if self.state_path is not None:
                    self._save_persisted_state_locked(now)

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
            "state_path": self.state_path.as_posix() if self.state_path else None,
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

            tmpdir_tel = (snap.get("sample") or {}).get("tmpdir_telemetry")
            tmpdir_ok = True
            tmpdir_err = ""
            if isinstance(tmpdir_tel, dict) and not tmpdir_tel.get("ok", True):
                if norm_kind == "heavy" or tmpdir_tel.get("is_tmpfs"):
                    tmpdir_ok = False
                    tmpdir_err = "; ".join(str(e) for e in tmpdir_tel.get("errors", []))

            if not tmpdir_ok:
                admitted = False
                reason = f"denied {norm_kind} due to unsafe TMPDIR: {tmpdir_err}"
            else:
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
                "state_path": snap.get("state_path"),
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
    parser.add_argument(
        "--state-file",
        type=Path,
        default=None,
        help="Persistent hysteresis state JSON path (defaults to ARGESIM_RESOURCE_STATE_FILE or ~/.cache/argesim-tmp/resource_controller_state.json)",
    )
    parser.add_argument(
        "--tmpdir",
        type=Path,
        default=None,
        help="Explicit TMPDIR path to validate in telemetry",
    )
    args = parser.parse_args(argv)

    sample = sample_host_resources(
        proc_root=args.proc_root.resolve(),
        interval_s=max(0.0, args.interval),
        tmpdir=args.tmpdir,
    )
    state_path = args.state_file.resolve() if args.state_file else default_state_path()
    controller = AdmissionController(
        proc_root=args.proc_root.resolve(),
        state_path=state_path,
        initial_sample=sample,
    )
    report = controller.status(refresh=False)

    if args.json or not args.status:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    else:
        lim = report["limits"]
        mem_gib = report["sample"]["mem_available_gib"]
        tmp_usage = report["sample"].get("tmp_tmpfs_usage", {})
        tmpdir_tel = report["sample"].get("tmpdir_telemetry", {})
        print(
            f"state={report['effective_state']} mem_available={mem_gib:.3f}GiB "
            f"workers={lim['max_workers']} light={lim['max_light_tasks']} "
            f"heavy={lim['max_heavy_tasks']} "
            f"/tmp={tmp_usage.get('fstype', '?')}({tmp_usage.get('used_pct', 0.0):.1f}%) "
            f"tmpdir={tmpdir_tel.get('fstype', '?')}({tmpdir_tel.get('avail_gib', 0.0):.1f}GiB)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
