"""Closed-loop C13 crane control & POD-ROM Offset-Free MPC comparative study."""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from ..solvers.control.crane_c13 import (
    C13AntiSwayLQR,
    C13OffsetFreeMPC,
    C13StandardMPC,
    build_c13_surrogate_mpc,
    simulate_c13_closed_loop,
)
from ..solvers.control.mpc import MPCConstraints, OffsetFreeMPC, discretize_zoh
from ..solvers.control.rom import GalerkinROM, build_heat_1d_operators, compute_pod

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "docs" / "quality" / "grand_revision" / "traceability" / "data"
MANIFEST_DIR = (
    ROOT / "docs" / "quality" / "grand_revision" / "traceability" / "manifests"
)


def _git_commit() -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and len(proc.stdout.strip()) >= 7:
            return proc.stdout.strip()
    except OSError:
        pass
    return "0000000"


def run_thermal_pod_mpc_study() -> dict[str, Any]:
    """POD/Galerkin ROM + Offset-Free MPC on 1D heat boundary control."""
    n_int = 15
    a_full, b_full = build_heat_1d_operators(n_int, diffusivity=0.25, length=1.0)
    # Generate training snapshots with rich boundary excitations (step & sinusoid)
    dt = 0.02
    a_d_full, b_d_full = discretize_zoh(a_full, b_full, dt)
    snaps = []
    for u_val in ((1.0, 0.0), (0.0, 1.0), (0.8, 0.8)):
        x = np.zeros(n_int, dtype=np.float64)
        u_vec = np.array(u_val, dtype=np.float64)
        for _ in range(40):
            x = a_d_full @ x + b_d_full @ u_vec
            snaps.append(x.copy())
    snap_mat = np.column_stack(snaps)
    pod = compute_pod(snap_mat, max_modes=4, center=False)
    rom = GalerkinROM(pod, a_full, b_full)

    a_rom_d, b_rom_d = discretize_zoh(rom.a_red, rom.b_red, dt)
    mid_idx = n_int // 3
    c_mid_full = np.zeros((1, n_int), dtype=np.float64)
    c_mid_full[0, mid_idx] = 1.0
    c_rom = c_mid_full @ pod.modes

    ctrl = OffsetFreeMPC(
        a_rom_d,
        b_rom_d,
        c_rom,
        b_dist=np.sum(b_rom_d, axis=1, keepdims=True),
        horizon=15,
        q_output=np.array([[1000.0]]),
        r_u=0.01 * np.eye(2),
        r_du=0.05 * np.eye(2),
        constraints=MPCConstraints(u_min=0.0, u_max=2.0, du_min=-0.5, du_max=0.5),
    )

    # Simulate true full-order plant with constant unmeasured internal heat disturbance
    x_true = np.zeros(n_int, dtype=np.float64)
    dist_full = np.zeros(n_int, dtype=np.float64)
    dist_full[mid_idx] = 0.15
    _, bd_full = discretize_zoh(a_full, dist_full[:, None], dt)
    y_ref = 0.6
    u_hist = []
    y_hist = []
    for step in range(200):
        y_meas = float(x_true[mid_idx])
        u_cmd, _, _ = ctrl.step(np.array([y_meas]), np.array([y_ref]))
        u_hist.append(u_cmd.copy())
        y_hist.append(y_meas)
        d_on = 1.0 if step >= 40 else 0.0
        x_true = a_d_full @ x_true + b_d_full @ u_cmd + d_on * bd_full[:, 0]

    u_arr = np.asarray(u_hist)
    return {
        "full_state_dim": n_int,
        "pod_rank": pod.rank,
        "pod_retained_energy": pod.retained_energy,
        "pod_projection_rel_error": pod.projection_error(snap_mat)["rel_frobenius"],
        "target_midpoint_temp": y_ref,
        "final_midpoint_temp": float(y_hist[-1]),
        "steady_state_offset": abs(float(y_hist[-1]) - y_ref),
        "u_min_observed": float(np.min(u_arr)),
        "u_max_observed": float(np.max(u_arr)),
        "constraints_satisfied": bool(np.all(u_arr >= -1e-9) and np.all(u_arr <= 2.0 + 1e-9)),
    }


def run_mpc_crane_study(*, write_outputs: bool = True) -> dict[str, Any]:
    t0 = time.perf_counter()
    # Scenario 1: Nominal target step (0 -> 3.0 m) with pulse disturbance at t in [12, 13]
    pulse_dist = lambda t: -120.0 if 12.0 <= t < 13.0 else 0.0  # noqa: E731
    # Scenario 2: Constant unmeasured load disturbance fd = -40 N for t >= 8 s
    const_dist = lambda t: -40.0 if t >= 8.0 else 0.0  # noqa: E731

    controllers_s1 = [
        ("LQR-AntiSway", C13AntiSwayLQR(f_max=160.0, du_max=40.0)),
        ("Standard-MPC", C13StandardMPC(horizon=25, f_max=160.0, du_max=40.0)),
        ("OffsetFree-MPC", C13OffsetFreeMPC(horizon=25, f_max=160.0, du_max=40.0)),
    ]
    surr_matched, _ = build_c13_surrogate_mpc(
        horizon=12, payload_scale_mismatch=1.0, with_fallback=False
    )
    surr_mismatch_nofb, _ = build_c13_surrogate_mpc(
        horizon=12, payload_scale_mismatch=3.0, with_fallback=False
    )
    surr_mismatch_fb, _ = build_c13_surrogate_mpc(
        horizon=12,
        payload_scale_mismatch=3.0,
        residual_threshold=0.05,
        with_fallback=True,
    )
    controllers_s1.extend(
        [
            ("Surrogate-MPC-Matched", surr_matched),
            ("Surrogate-MPC-Mismatch-NoFallback", surr_mismatch_nofb),
            ("Surrogate-MPC-Mismatch-GuardedFallback", surr_mismatch_fb),
        ]
    )

    scenario1: dict[str, Any] = {}
    for label, ctrl in controllers_s1:
        res = simulate_c13_closed_loop(
            ctrl,
            label,
            t_end=22.0,
            disturbance_fn=pulse_dist,
            f_max=160.0,
            du_max=40.0,
        )
        scenario1[label] = dataclasses.asdict(res.metrics)

    scenario2: dict[str, Any] = {}
    for label, ctrl in (
        ("Standard-MPC", C13StandardMPC(horizon=25, f_max=160.0, du_max=40.0)),
        ("OffsetFree-MPC", C13OffsetFreeMPC(horizon=25, f_max=160.0, du_max=40.0)),
    ):
        res = simulate_c13_closed_loop(
            ctrl,
            label,
            t_end=25.0,
            disturbance_fn=const_dist,
            f_max=160.0,
            du_max=40.0,
        )
        m_dict = dataclasses.asdict(res.metrics)
        if label == "OffsetFree-MPC":
            m_dict["final_estimated_disturbance_n"] = float(
                res.estimated_disturbances[-1]
            )
        scenario2[label] = m_dict

    thermal_pod = run_thermal_pod_mpc_study()
    wall_s = time.perf_counter() - t0

    report: dict[str, Any] = {
        "experiment_id": "m4_mpc_crane_study",
        "wall_seconds": wall_s,
        "c13_nominal_pulse_disturbance": scenario1,
        "c13_constant_disturbance_offset_test": scenario2,
        "thermal_pod_galerkin_mpc": thermal_pod,
    }

    if write_outputs:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
        data_file = DATA_DIR / "m4_mpc_crane_study.json"
        data_file.write_text(
            json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False) + "\n",
            encoding="ascii",
        )
        sha256 = hashlib.sha256(data_file.read_bytes()).hexdigest()
        manifest = {
            "schema_version": "1.0",
            "records": [
                {
                    "artifact_id": "m4_mpc_c13_crane_and_pod_table",
                    "artifact_type": "table",
                    "git_commit": _git_commit(),
                    "experiment_id": "m4_mpc_crane_study",
                    "config_path": "argesim_benchmarks/experiments/mpc_crane_study.py",
                    "solver_id": "control-mpc-c13-v1",
                    "solver_version": f"numpy-{np.__version__}",
                    "seed": 0,
                    "command": [
                        "python3",
                        "-m",
                        "argesim_benchmarks.experiments.mpc_crane_study",
                    ],
                    "data_path": "docs/quality/grand_revision/traceability/data/m4_mpc_crane_study.json",
                    "data_sha256": sha256,
                    "figure_id": None,
                    "book_section": "III.11",
                    "verified_utc": datetime.now(timezone.utc).strftime(
                        "%Y-%m-%dT%H:%M:%SZ"
                    ),
                    "notes": "C13 nonlinear crane closed-loop comparison (LQR, Standard MPC, Offset-Free MPC, Surrogate MPC) + 1D heat POD-ROM MPC",
                }
            ],
        }
        (MANIFEST_DIR / "m4_mpc_crane_study.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="ascii"
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="write JSON results and traceability manifest",
    )
    args = parser.parse_args()
    res = run_mpc_crane_study(write_outputs=bool(args.write))
    print(
        json.dumps(
            {
                "experiment_id": res["experiment_id"],
                "offset_free_const_dist_offset_m": res[
                    "c13_constant_disturbance_offset_test"
                ]["OffsetFree-MPC"]["steady_state_offset_m"],
                "standard_mpc_const_dist_offset_m": res[
                    "c13_constant_disturbance_offset_test"
                ]["Standard-MPC"]["steady_state_offset_m"],
                "thermal_pod_offset": res["thermal_pod_galerkin_mpc"][
                    "steady_state_offset"
                ],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
