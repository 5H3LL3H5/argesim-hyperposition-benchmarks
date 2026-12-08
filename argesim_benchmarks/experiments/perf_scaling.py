"""Band II/III performance engineering and scaling benchmark suite.

Covers:
1. LBM D2Q9 C++20 AoS vs SoA memory-layout comparison
2. 7-way EventCalendar throughput & telemetry benchmark (+ C++20 calendar_bench)
3. PDES Conservative (CMB) vs Time Warp (aggressive & lazy) synchronization
4. QSS (qss1..3, liqss1..2) vs classical RK45 scaling on coupled diffusion
5. CP1/CP2 strong & weak worker scaling (serial vs physical_cores vs smt)
   with Karp-Flatt serial fraction f_e and negative-speedup detection.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import shutil
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from nsa_devs import (
    ConservativePdesEngine,
    HyperTime,
    InitialPdesEvent,
    LogicalProcessSpec,
    PdesModel,
    TimeWarpPdesEngine,
    run_sequential_pdes,
    sorted_calendar_classes,
)

from ..kernels.build_kernels import CXXFLAGS, KERNELS_DIR
from ..models.cp1_parallel import cp1_task_b_compare_execution
from ..models.cp2_parallel_and_distributed import (
    CP2MonteCarloParameters,
    cp2_monte_carlo_problem,
)
from ..parallel import (
    HostTopology,
    OrderedExecutor,
    compute_scaling_metrics,
    detect_host_topology,
)
from ..pde import heat_1d_ivp, heat_sine_exact, heat_sine_initial
from ..performance import capture_topology_metadata, compute_scaling_series
from ..runtime import solve_ivp

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_KERNEL_OUT_DIR = REPO_ROOT / "build" / "kernels"
DEFAULT_CONFIG_PATH = REPO_ROOT / "labs" / "_shared" / "perf_scaling_config.json"
DEFAULT_OUTPUT_PATH = REPO_ROOT / "labs" / "_shared" / "perf_scaling_smoke.json"
DEFAULT_MANIFEST_PATH = (
    REPO_ROOT
    / "docs"
    / "quality"
    / "grand_revision"
    / "traceability"
    / "manifests"
    / "m3_perf_scaling.json"
)

PROFILE_PARAMS: dict[str, dict[str, Any]] = {
    "smoke": {
        "lbm_n": 33,
        "lbm_steps": 150,
        "calendar_events": 600,
        "cpp_calendar_events": 4000,
        "pdes_lps": 4,
        "pdes_until": 12.0,
        "qss_nodes": 10,
        "qss_t_end": 0.15,
        "cp_samples_per_worker": 8,
        "cp_repeats": 3,
    },
    "study": {
        "lbm_n": 65,
        "lbm_steps": 400,
        "calendar_events": 3000,
        "cpp_calendar_events": 20000,
        "pdes_lps": 8,
        "pdes_until": 24.0,
        "qss_nodes": 20,
        "qss_t_end": 0.25,
        "cp_samples_per_worker": 32,
        "cp_repeats": 5,
    },
    "extended": {
        "lbm_n": 65,
        "lbm_steps": 400,
        "lbm_sweep_sizes": [65, 256, 512],
        "lbm_sweep_steps": 50,
        "gruppen_qss_n": 65,
        "gruppen_qss_order": 3,
        "gruppen_qss_quantum": 1.0e-4,
        "gruppen_qss_t_end": 0.05,
        "calendar_events": 3000,
        "cpp_calendar_events": 20000,
        "pdes_lps": 8,
        "pdes_until": 24.0,
        "qss_nodes": 20,
        "qss_t_end": 0.25,
        "cp_samples_per_worker": 32,
        "cp_repeats": 5,
    },
}


def _ensure_perf_kernels(out_dir: Path = DEFAULT_KERNEL_OUT_DIR) -> bool:
    """Compile cavity_d2q9, calendar_bench, and gruppen_qss34 if needed."""
    compiler = shutil.which("g++")
    if not compiler:
        return False
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in ("cavity_d2q9", "calendar_bench", "gruppen_qss34"):
        src = KERNELS_DIR / f"{name}.cpp"
        exe = out_dir / name
        if exe.is_file() and exe.stat().st_mtime >= src.stat().st_mtime:
            continue
        proc = subprocess.run(
            [compiler, *CXXFLAGS, str(src), "-o", str(exe)],
            cwd=KERNELS_DIR,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            return False
    return True


def _git_source_metadata() -> dict[str, Any]:
    """Capture HEAD commit SHA and whether tracked solver/model/kernel sources are dirty."""
    head = "0000000"
    dirty = True
    dirty_paths: list[str] = []
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        sha = proc.stdout.strip()
        if proc.returncode == 0 and len(sha) >= 7:
            head = sha
        status_proc = subprocess.run(
            [
                "git",
                "status",
                "--porcelain",
                "--",
                "argesim_benchmarks",
                "nsa_devs",
                "pyproject.toml",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if status_proc.returncode == 0:
            dirty_paths = [
                line[3:].strip()
                for line in status_proc.stdout.splitlines()
                if line.strip()
            ]
            dirty = len(dirty_paths) > 0
    except OSError:
        pass
    return {
        "git_commit": head,
        "source_dirty": dirty,
        "dirty_paths": dirty_paths,
    }


def _git_head_sha() -> str:
    return str(_git_source_metadata()["git_commit"])


def _parse_kv_line(line: str) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for token in line.strip().split():
        if "=" not in token:
            continue
        k, v = token.split("=", 1)
        try:
            if any(ch in v for ch in (".", "e", "E")):
                parsed[k] = float(v)
            else:
                parsed[k] = int(v)
        except ValueError:
            parsed[k] = v
    return parsed


def run_lbm_aos_vs_soa(params: dict[str, Any], kernel_dir: Path) -> dict[str, Any]:
    """Benchmark C++20 D2Q9 cavity kernel in AoS vs SoA memory layouts."""
    n = int(params["lbm_n"])
    steps = int(params["lbm_steps"])
    exe = kernel_dir / "cavity_d2q9"
    if not exe.is_file():
        return {"status": "skipped", "reason": "cavity_d2q9 binary unavailable"}
    proc = subprocess.run(
        [str(exe), "--bench", "--n", str(n), "--steps", str(steps)],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    rows: dict[str, dict[str, Any]] = {}
    for line in proc.stdout.splitlines():
        if line.startswith("layout="):
            kv = _parse_kv_line(line)
            rows[str(kv["layout"])] = kv
    aos = rows.get("aos", {})
    soa = rows.get("soa", {})
    soa_speedup = None
    if aos.get("wall_s") and soa.get("wall_s") and float(soa["wall_s"]) > 0.0:
        soa_speedup = float(aos["wall_s"]) / float(soa["wall_s"])
    return {
        "status": "ok",
        "n": n,
        "steps": steps,
        "aos": aos,
        "soa": soa,
        "soa_over_aos_speedup": soa_speedup,
    }


def run_lbm_sweep(params: dict[str, Any], kernel_dir: Path) -> dict[str, Any]:
    """Sweep C++20 D2Q9 AoS vs SoA across L2/L3-resident to out-of-cache grids."""
    exe = kernel_dir / "cavity_d2q9"
    if not exe.is_file():
        return {"status": "skipped", "reason": "cavity_d2q9 binary unavailable"}
    steps = int(params.get("lbm_sweep_steps", 50))
    sizes = [int(n) for n in params.get("lbm_sweep_sizes", (65, 256, 512))]
    sweeps: list[dict[str, Any]] = []
    for n in sizes:
        sweeps.append(run_lbm_aos_vs_soa({"lbm_n": n, "lbm_steps": steps}, kernel_dir))
    return {"status": "ok", "steps": steps, "sweeps": sweeps}


def run_gruppen_qss_aos_vs_soa(params: dict[str, Any], kernel_dir: Path) -> dict[str, Any]:
    """Benchmark C++20 gruppen_qss34 AoS vs SoA layouts with fast O(N^2 log N) Poisson."""
    exe = kernel_dir / "gruppen_qss34"
    if not exe.is_file():
        return {"status": "skipped", "reason": "gruppen_qss34 binary unavailable"}
    n = int(params.get("gruppen_qss_n", 65))
    order = int(params.get("gruppen_qss_order", 3))
    quantum = float(params.get("gruppen_qss_quantum", 1.0e-4))
    t_end = float(params.get("gruppen_qss_t_end", 0.05))
    proc = subprocess.run(
        [
            str(exe),
            "--bench",
            "--n",
            str(n),
            "--order",
            str(order),
            "--quantum",
            str(quantum),
            "--t-end",
            str(t_end),
        ],
        capture_output=True,
        text=True,
        timeout=120,
        check=True,
    )
    rows: dict[str, dict[str, Any]] = {}
    for line in proc.stdout.splitlines():
        if line.startswith("layout="):
            kv = _parse_kv_line(line)
            rows[str(kv["layout"])] = kv
    aos = rows.get("aos", {})
    soa = rows.get("soa", {})
    soa_speedup = None
    if aos.get("wall_s") and soa.get("wall_s") and float(soa["wall_s"]) > 0.0:
        soa_speedup = float(aos["wall_s"]) / float(soa["wall_s"])
    return {
        "status": "ok",
        "n": n,
        "order": order,
        "quantum": quantum,
        "t_end": t_end,
        "aos": aos,
        "soa": soa,
        "soa_over_aos_speedup": soa_speedup,
    }


def run_event_calendar_benchmark(
    params: dict[str, Any], kernel_dir: Path, seed: int = 12345
) -> dict[str, Any]:
    """Compare all 7 Python EventCalendar architectures + C++20 calendar_bench."""
    n_events = int(params["calendar_events"])
    rng = random.Random(seed)
    increments = [rng.expovariate(1.0) for _ in range(n_events)]
    priorities = [rng.randint(-2, 2) for _ in range(n_events)]

    def noop(*_args: object) -> None:
        return None

    results: list[dict[str, Any]] = []
    reference_trace: list[tuple[float, int, str]] | None = None

    for cls in sorted_calendar_classes():
        cal = cls()
        t0 = time.perf_counter()
        handles = []
        t_cur = 0.0
        for idx, (dt, prio) in enumerate(zip(increments, priorities)):
            t_cur += dt * 0.1
            h = cal.push(HyperTime.at(round(t_cur, 9)), f"e{idx}", noop, priority=prio)
            handles.append(h)
            if idx % 5 == 4 and len(handles) >= 2:
                target = handles[-2]
                cal.cancel(target)
        trace: list[tuple[float, int, str]] = []
        while not cal.is_empty():
            ev = cal.pop()
            assert ev is not None
            trace.append((float(ev.time.macro), ev.priority, ev.name))
        wall_s = time.perf_counter() - t0
        if reference_trace is None:
            reference_trace = trace
        elif trace != reference_trace:
            raise AssertionError(f"Calendar trace mismatch for {cls.__name__}")
        results.append(
            {
                "calendar": cls.__name__,
                "events": n_events,
                "popped": len(trace),
                "wall_s": wall_s,
                "ops_per_s": (n_events + len(trace)) / max(wall_s, 1e-12),
                "telemetry": cal.telemetry.snapshot(),
            }
        )

    cpp_results: list[dict[str, Any]] = []
    cpp_exe = kernel_dir / "calendar_bench"
    if cpp_exe.is_file():
        cpp_events = int(params["cpp_calendar_events"])
        proc = subprocess.run(
            [str(cpp_exe), "--workload", "qss", "--events", str(cpp_events)],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )
        for line in proc.stdout.splitlines():
            if line.startswith("calendar="):
                cpp_results.append(_parse_kv_line(line))

    return {
        "status": "ok",
        "python_calendars": results,
        "cpp_calendars": cpp_results,
    }


def _build_pdes_ring_model(num_lps: int, until: float) -> PdesModel:
    from fractions import Fraction

    until_ht = HyperTime.at(Fraction(until).limit_denominator(1000))
    lps = []
    for i in range(num_lps):
        nxt = (i + 1) % num_lps
        cross = (i + 2) % num_lps
        la = Fraction(2 + (i % 3), 4)
        cross_extra = Fraction(1, 4)

        def make_handler(
            lp_idx: int, out_a: int, out_b: int, lookahead: Fraction
        ):
            def handler(state: int, t: HyperTime, _payload: Any, _sender: int | None):
                new_state = state + 1
                emissions: list[tuple[Any, ...]] = []
                next_t = t.macro + lookahead
                if next_t <= until_ht.macro:
                    emissions.append(
                        (out_a, HyperTime.at(next_t), f"msg-{lp_idx}-{new_state}", 0)
                    )
                    if new_state % 3 == 0:
                        emissions.append(
                            (
                                out_b,
                                HyperTime.at(next_t + cross_extra),
                                f"cross-{lp_idx}-{new_state}",
                                1,
                            )
                        )
                return new_state, emissions

            return handler

        lps.append(
            LogicalProcessSpec(
                lp_id=i,
                initial_state=0,
                handler=make_handler(i, nxt, cross, la),
                lookahead=HyperTime.at(la),
                out_neighbors=(nxt, cross),
            )
        )
    seeds = [
        InitialPdesEvent(
            target_lp=i, time=HyperTime.at(Fraction(i, 10)), payload=f"seed-{i}"
        )
        for i in range(num_lps)
    ]
    return PdesModel(lps, seeds)


def run_pdes_comparison(params: dict[str, Any], seed: int = 42) -> dict[str, Any]:
    """Benchmark sequential, Conservative CMB, and Time Warp PDES parity."""
    num_lps = int(params["pdes_lps"])
    until = float(params["pdes_until"])
    model = _build_pdes_ring_model(num_lps, until)

    t0 = time.perf_counter()
    seq_res = run_sequential_pdes(model, until=until)
    seq_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    cmb_res = ConservativePdesEngine(model).run(until=until)
    cmb_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    tw_aggr = TimeWarpPdesEngine(
        model,
        cancellation_mode="aggressive",
        schedule_policy="seeded_random",
        seed=seed,
    ).run(until=until)
    tw_aggr_s = time.perf_counter() - t0

    t0 = time.perf_counter()
    tw_lazy = TimeWarpPdesEngine(
        model,
        cancellation_mode="lazy",
        schedule_policy="seeded_random",
        seed=seed,
    ).run(until=until)
    tw_lazy_s = time.perf_counter() - t0

    if any(result.trace != seq_res.trace or result.final_states != seq_res.final_states
           for result in (cmb_res, tw_aggr, tw_lazy)):
        raise AssertionError("PDES synchronization engines diverged from sequential oracle")

    return {
        "status": "ok",
        "num_lps": num_lps,
        "until": until,
        "trace_checksum": seq_res.checksum,
        "committed_events": seq_res.telemetry.committed_events,
        "engines": {
            "sequential": {"wall_s": seq_s, "committed": seq_res.telemetry.committed_events},
            "conservative_cmb": {
                "wall_s": cmb_s,
                "committed": cmb_res.telemetry.committed_events,
                "null_messages_sent": cmb_res.telemetry.null_messages_sent,
            },
            "time_warp_aggressive": {
                "wall_s": tw_aggr_s,
                "committed": tw_aggr.telemetry.committed_events,
                "rollbacks": tw_aggr.telemetry.rollbacks,
                "anti_messages_sent": tw_aggr.telemetry.anti_messages_sent,
            },
            "time_warp_lazy": {
                "wall_s": tw_lazy_s,
                "committed": tw_lazy.telemetry.committed_events,
                "rollbacks": tw_lazy.telemetry.rollbacks,
                "anti_messages_sent": tw_lazy.telemetry.anti_messages_sent,
                "lazy_hits": tw_lazy.telemetry.lazy_hits,
            },
        },
    }


def run_qss_vs_classical_scaling(params: dict[str, Any]) -> dict[str, Any]:
    """Compare QSS1-3, LIQSS1-2, and RK45 on 1D heat equation MOL."""
    n = int(params["qss_nodes"])
    t_end = float(params["qss_t_end"])
    alpha = 0.05
    length = 1.0
    initial = heat_sine_initial(n, length=length)
    ivp = heat_1d_ivp(initial, t_end, diffusivity=alpha, length=length)
    exact = heat_sine_exact(n, t_end, diffusivity=alpha, length=length)
    exact_norm = math.sqrt(sum(v * v for v in exact))

    configs = [
        ("rk45", {"rtol": 1e-4, "atol": 1e-6}),
        ("qss1", {"quantum": 1e-3, "max_events": 100000}),
        ("qss2", {"quantum": 1e-3, "max_events": 100000}),
        ("qss3", {"quantum": 1e-3, "max_events": 100000}),
        ("liqss1", {"quantum": 1e-3, "max_events": 100000}),
        ("liqss2", {"quantum": 1e-3, "max_events": 100000}),
    ]
    rows: list[dict[str, Any]] = []
    for method, kwargs in configs:
        t0 = time.perf_counter()
        res = solve_ivp(ivp, method=method, options=kwargs)
        wall_s = time.perf_counter() - t0
        y_end = res.states[-1]
        l2_err = math.sqrt(sum((a - b) ** 2 for a, b in zip(y_end, exact)))
        rel_l2 = l2_err / max(exact_norm, 1e-12)
        rows.append(
            {
                "method": method,
                "n_interior": n,
                "wall_s": wall_s,
                "rel_l2_error": rel_l2,
                "accepted_steps": res.stats.accepted_steps,
                "rhs_evaluations": res.stats.rhs_evaluations,
            }
        )
    return {"status": "ok", "n_interior": n, "t_end": t_end, "solvers": rows}


def _cp2_mc_sample(damping: float) -> float:
    ivp = cp2_monte_carlo_problem(
        parameters=CP2MonteCarloParameters(damping=damping),
        t_bound=0.5,
    )
    res = solve_ivp(ivp, method="rk45", options={"rtol": 1e-5, "atol": 1e-7})
    return float(res.states[-1][0])


def select_scaling_worker_counts(topology: HostTopology) -> list[int]:
    """Derive serial, physical-core, and SMT worker counts from detected topology."""
    counts = {1}
    if topology.physical_cores > 1:
        if topology.physical_cores >= 4:
            counts.add(2)
        counts.add(topology.physical_cores)
    if topology.logical_cpus > 1:
        counts.add(topology.logical_cpus)
    return sorted(counts)


def run_worker_scaling(params: dict[str, Any], topology: HostTopology) -> dict[str, Any]:
    """Measure strong & weak worker scaling across serial, physical-core, and SMT tiers."""
    from ..parallel import classify_worker_mode

    base_samples = int(params["cp_samples_per_worker"])
    repeats = int(params["cp_repeats"])
    worker_counts = select_scaling_worker_counts(topology)
    smt_exercised = any(
        classify_worker_mode(w, topology) == "smt" for w in worker_counts
    )
    smt_reason = (
        f"Exercised SMT at {topology.logical_cpus} logical CPUs over "
        f"{topology.physical_cores} physical cores"
        if smt_exercised
        else (
            f"SMT not exercised: logical_cpus ({topology.logical_cpus}) <= "
            f"physical_cores ({topology.physical_cores})"
        )
    )

    # 1. Strong scaling on CP2 Monte Carlo across backends (thread vs process)
    strong_inputs = tuple(800.0 + 400.0 * (i / max(1, base_samples * 2 - 1)) for i in range(base_samples * 2))
    strong_reports: dict[str, Any] = {}
    for backend in ("thread", "process"):
        observations: list[tuple[int, float]] = []
        parity_ref: tuple[float, ...] | None = None
        for w in worker_counts:
            samples_t: list[float] = []
            with OrderedExecutor(w, backend=backend) as executor:
                executor.map(_cp2_mc_sample, strong_inputs[:4])  # warmup
                for _ in range(repeats):
                    t0 = time.perf_counter()
                    vals = executor.map(_cp2_mc_sample, strong_inputs)
                    samples_t.append(time.perf_counter() - t0)
                    if parity_ref is None:
                        parity_ref = vals
                    elif any(abs(a - b) > 1e-12 for a, b in zip(vals, parity_ref)):
                        raise AssertionError("Parallel CP2 MC result parity failure")
            observations.append((w, statistics.median(samples_t)))
        strong_reports[backend] = compute_scaling_series(
            observations, scaling_type="strong", topology=topology
        )

    # 2. Weak scaling (Gustafson): workload proportional to workers (base_samples * w)
    weak_observations: list[tuple[int, float]] = []
    for w in worker_counts:
        weak_inputs = tuple(
            800.0 + 400.0 * ((i % base_samples) / max(1, base_samples - 1))
            for i in range(base_samples * w)
        )
        samples_t = []
        with OrderedExecutor(w, backend="process") as executor:
            executor.map(_cp2_mc_sample, weak_inputs[:4])
            for _ in range(repeats):
                t0 = time.perf_counter()
                executor.map(_cp2_mc_sample, weak_inputs)
                samples_t.append(time.perf_counter() - t0)
        weak_observations.append((w, statistics.median(samples_t)))
    weak_report = compute_scaling_series(
        weak_observations, scaling_type="weak", topology=topology
    )

    # 3. CP1 Task B serial vs threaded fine-grained decomposition (negative-speedup probe)
    cp1_workers = min(2, topology.logical_cpus)
    cp1_t_bound = 2.0 if base_samples <= 10 else 10.0
    cp1_comp = cp1_task_b_compare_execution(
        t_bound=cp1_t_bound,
        step=0.01,
        workers=cp1_workers,
        backend="thread",
    )
    cp1_metrics = compute_scaling_metrics(
        cp1_comp.serial_seconds,
        cp1_comp.parallel_seconds,
        cp1_workers,
        scaling_type="strong",
        topology=topology,
    ).to_dict()

    return {
        "status": "ok",
        "worker_counts_tested": worker_counts,
        "smt_exercised": smt_exercised,
        "smt_reason": smt_reason,
        "cp2_strong_scaling": strong_reports,
        "cp2_weak_scaling_process": weak_report,
        "cp1_task_b_thread": cp1_metrics,
    }


def run_scaling_suite(
    *,
    profile: str = "smoke",
    output_path: Path = DEFAULT_OUTPUT_PATH,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    config_path: Path = DEFAULT_CONFIG_PATH,
    write: bool = False,
) -> dict[str, Any]:
    if profile not in PROFILE_PARAMS:
        raise ValueError(f"profile must be one of {sorted(PROFILE_PARAMS)}")
    params = PROFILE_PARAMS[profile]
    topology = detect_host_topology()
    git_meta = _git_source_metadata()

    kernel_dir = DEFAULT_KERNEL_OUT_DIR
    kernels_ok = _ensure_perf_kernels(kernel_dir)
    lbm = (
        run_lbm_aos_vs_soa(params, kernel_dir)
        if kernels_ok
        else {"status": "skipped", "reason": "C++20 compiler unavailable"}
    )
    cals = run_event_calendar_benchmark(params, kernel_dir)

    pdes_report = run_pdes_comparison(params)
    qss_report = run_qss_vs_classical_scaling(params)
    worker_report = run_worker_scaling(params, topology)

    benchmarks: dict[str, Any] = {
        "lbm_d2q9_aos_vs_soa": lbm,
        "event_calendar_7way": cals,
        "pdes_conservative_vs_timewarp": pdes_report,
        "qss_vs_classical_scaling": qss_report,
        "cp1_cp2_worker_scaling": worker_report,
    }
    if "lbm_sweep_sizes" in params:
        benchmarks["lbm_out_of_cache_sweep"] = (
            run_lbm_sweep(params, kernel_dir)
            if kernels_ok
            else {"status": "skipped", "reason": "C++20 compiler unavailable"}
        )
    if "gruppen_qss_n" in params:
        benchmarks["gruppen_qss34_aos_vs_soa"] = (
            run_gruppen_qss_aos_vs_soa(params, kernel_dir)
            if kernels_ok
            else {"status": "skipped", "reason": "C++20 compiler unavailable"}
        )

    report: dict[str, Any] = {
        "schema_version": "1.0",
        "profile": profile,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_provenance": git_meta,
        "topology": capture_topology_metadata(workers=1),
        "parameters": params,
        "benchmarks": benchmarks,
    }

    if write:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(
            json.dumps(PROFILE_PARAMS, indent=2, sort_keys=True) + "\n",
            encoding="ascii",
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
        output_path.write_text(encoded, encoding="ascii")
        data_sha = hashlib.sha256(encoded.encode("ascii")).hexdigest()

        rel_data = output_path.resolve().relative_to(REPO_ROOT).as_posix()
        rel_cfg = config_path.resolve().relative_to(REPO_ROOT).as_posix()
        notes = (
            "Physical-core vs SMT scaling, Karp-Flatt f_e, negative-speedup "
            "detection, AoS vs SoA LBM, 7-way calendars, and PDES parity."
        )
        if git_meta["source_dirty"]:
            notes += " [source_dirty=true: uncommitted workspace modifications present]"
        manifest = {
            "schema_version": "1.0",
            "generated_utc": report["generated_utc"],
            "records": [
                {
                    "artifact_id": f"m3:perf_scaling:{profile}",
                    "artifact_type": "dataset",
                    "git_commit": git_meta["git_commit"],
                    "source_dirty": git_meta["source_dirty"],
                    "dirty_paths": git_meta["dirty_paths"],
                    "experiment_id": f"perf_scaling_{profile}",
                    "config_path": rel_cfg,
                    "solver_id": "d2q9+calendars+pdes+qss+ordered_executor",
                    "solver_version": "m3-1.0",
                    "seed": 42,
                    "command": [
                        "python3",
                        "-m",
                        "argesim_benchmarks.experiments.perf_scaling",
                        "--profile",
                        profile,
                        "--write",
                    ],
                    "data_path": rel_data,
                    "data_sha256": data_sha,
                    "figure_id": None,
                    "book_section": "II.9-II.12, III.6",
                    "verified_utc": report["generated_utc"],
                    "notes": notes,
                }
            ],
        }
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            encoding="ascii",
        )

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--profile",
        choices=("smoke", "study", "extended"),
        default="smoke",
        help="Execution profile (smoke < 15s, study = benchmark suite, extended = +n>=512 LBM & gruppen_qss34)",
    )
    parser.add_argument(
        "--mode",
        dest="profile",
        choices=("smoke", "study", "extended"),
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Output JSON path when --write is enabled",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=DEFAULT_MANIFEST_PATH,
        help="Traceability manifest output path when --write is enabled",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help="Config JSON path when --write is enabled",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write JSON results and traceability manifest to disk",
    )
    args = parser.parse_args(argv)

    env_overrides = {
        "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS", "1"),
        "OPENBLAS_NUM_THREADS": os.environ.get("OPENBLAS_NUM_THREADS", "1"),
        "MKL_NUM_THREADS": os.environ.get("MKL_NUM_THREADS", "1"),
    }
    for k, v in env_overrides.items():
        os.environ[k] = v

    report = run_scaling_suite(
        profile=args.profile,
        output_path=args.output.resolve(),
        manifest_path=args.manifest.resolve(),
        config_path=args.config.resolve(),
        write=args.write,
    )
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
