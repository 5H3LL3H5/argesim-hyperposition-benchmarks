"""Reproducible, leakage-free SciML & Neural Operator comparative study (Phase 9)."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from ..models.c18_nonlinear_identification import (
    C18DataSet,
    c18_synthetic_data,
    run_c18_tasks,
)
from ..solvers.control.rom import build_heat_1d_operators, compute_pod
from ..solvers.sciml.diagnostics import (
    ChronologicalGroupSplit,
    ComputeBudgetRecord,
    ParameterHoldoutSplit,
    compute_ood_shift,
    evaluate_rollout,
)
from ..solvers.sciml.operators import (
    NEURALOP_AVAILABLE,
    TORCH_AVAILABLE,
    build_neuralop_reference,
    build_operator,
    count_parameters,
    estimate_forward_flops,
)

if TORCH_AVAILABLE:
    import torch
    import torch.nn.functional as F

    from ..solvers.sciml.operators import ConformalUQCalibrator, HybridCorrectedSolver

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "docs" / "quality" / "grand_revision" / "traceability" / "data"
MANIFEST_DIR = (
    ROOT / "docs" / "quality" / "grand_revision" / "traceability" / "manifests"
)

DIFFUSION_HORIZON = 0.4
DIFFUSION_MODES = ((1, 1), (2, 1), (1, 2), (2, 2), (3, 1), (1, 3))
OOD_MODES = ((3, 2), (2, 3), (4, 1))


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


def _coupled_diffusion_basis(n: int, modes: tuple[tuple[int, int], ...]) -> np.ndarray:
    grid = np.linspace(0.0, 1.0, n)
    cols = []
    for kx, ky in modes:
        sx = np.sin(np.pi * kx * grid)
        sy = np.sin(np.pi * ky * grid)
        sx[[0, -1]] = 0.0
        sy[[0, -1]] = 0.0
        cols.append(np.outer(sx, sy).reshape(-1))
    return np.stack(cols)


def _coupled_diffusion_propagator(
    modes: tuple[tuple[int, int], ...],
    *,
    du: float = 0.03,
    dv: float = 0.06,
    rate: float = 1.25,
    horizon: float = DIFFUSION_HORIZON,
) -> np.ndarray:
    k = np.asarray(modes, dtype=np.float64)
    lam = (np.pi**2) * np.sum(k * k, axis=1)
    mats = np.broadcast_to([[0.0, rate], [rate, 0.0]], (len(k), 2, 2)).copy()
    mats[:, 0, 0] = -rate - du * lam
    mats[:, 1, 1] = -rate - dv * lam
    evals, evecs = np.linalg.eigh(mats)
    return (evecs * np.exp(horizon * evals)[:, None, :]) @ evecs.transpose(0, 2, 1)


def generate_coupled_diffusion_dataset(
    n_samples: int,
    n_grid: int,
    *,
    seed: int,
    modes: tuple[tuple[int, int], ...] = DIFFUSION_MODES,
    du: float = 0.03,
    dv: float = 0.06,
    rate: float = 1.25,
    horizon: float = DIFFUSION_HORIZON,
) -> tuple[np.ndarray, np.ndarray, list[int]]:
    rng = np.random.default_rng(seed)
    decay = np.arange(1, len(modes) + 1, dtype=np.float64) ** 1.2
    coeffs = rng.normal(size=(n_samples, 2, len(modes))) / decay
    prop = _coupled_diffusion_propagator(
        modes, du=du, dv=dv, rate=rate, horizon=horizon
    )
    future = np.einsum("kij,bjk->bik", prop, coeffs)
    basis = _coupled_diffusion_basis(n_grid, modes)
    x = (coeffs @ basis).reshape(n_samples, 2, n_grid, n_grid).astype(np.float32)
    y = (future @ basis).reshape(n_samples, 2, n_grid, n_grid).astype(np.float32)
    keys = [seed * 10000 + i for i in range(n_samples)]
    return x, y, keys


def _strang_coupled_step(
    x: np.ndarray,
    *,
    du: float = 0.03,
    dv: float = 0.06,
    rate: float = 1.25,
    horizon: float = DIFFUSION_HORIZON,
) -> np.ndarray:
    """Classical discrete-sine Strang-splitting propagator on grid."""
    n = x.shape[-1]
    grid = np.arange(1, n - 1, dtype=np.float64)
    freq = grid**2
    lam = (np.pi**2) * (freq[:, None] + freq[None, :])
    hu = np.exp(-0.5 * horizon * du * lam)
    hv = np.exp(-0.5 * horizon * dv * lam)
    off = -0.5 * np.expm1(-2.0 * rate * horizon)
    a = (1.0 - off) * (hu**2)
    b = off * hu * hv
    c = (1.0 - off) * (hv**2)

    # Orthogonal DST-I via sine matrix for zero external dependency
    pts = np.linspace(0.0, 1.0, n)[1:-1]
    s_mat = math.sqrt(2.0 / (n - 1)) * np.sin(np.pi * np.outer(grid, pts))
    interior = x[..., 1:-1, 1:-1].astype(np.float64)
    z = np.einsum("pi,bcij,qj->bcpq", s_mat, interior, s_mat)
    out_z = np.stack((a * z[:, 0] + b * z[:, 1], b * z[:, 0] + c * z[:, 1]), axis=1)
    out_int = np.einsum("pi,bcpq,qj->bcij", s_mat, out_z, s_mat)
    out = np.zeros_like(x, dtype=np.float64)
    out[..., 1:-1, 1:-1] = out_int
    return out.astype(np.float32)


def _rel_l2(pred: np.ndarray, truth: np.ndarray) -> float:
    p = pred.reshape(len(pred), -1).astype(np.float64)
    y = truth.reshape(len(truth), -1).astype(np.float64)
    norms = np.maximum(np.linalg.norm(y, axis=1), 1e-12)
    return float(np.mean(np.linalg.norm(p - y, axis=1) / norms))


def _train_torch_operator(
    family: str,
    x_tr: np.ndarray,
    y_tr: np.ndarray,
    x_val: np.ndarray,
    y_val: np.ndarray,
    *,
    seed: int,
    epochs: int,
    lr: float = 3e-3,
) -> tuple[Any, float, int]:
    if epochs <= 0:
        raise ValueError("epochs must be positive to select a validation checkpoint")
    torch.manual_seed(seed)
    gen = torch.Generator().manual_seed(seed)
    if family == "FNO2d":
        model = build_operator("FNO2d", in_channels=2, out_channels=2, hidden_channels=10, modes=(6, 6), n_layers=2)
    elif family == "TFNO2d":
        model = build_operator("TFNO2d", in_channels=2, out_channels=2, hidden_channels=10, modes=(6, 6), n_layers=2, rank_ratio=0.5)
    elif family == "SFNO2d":
        model = build_operator("SFNO2d", in_channels=2, out_channels=2, hidden_channels=10, modes=(6, 6), n_layers=2)
    elif family == "UNO2d":
        model = build_operator("UNO2d", in_channels=2, out_channels=2, hidden_channels=8, modes=(6, 6))
    elif family == "UQNO2d":
        model = build_operator("UQNO2d", in_channels=2, out_channels=2, hidden_channels=10, modes=(6, 6), n_layers=2)
    elif family == "LocalNO2d":
        model = build_operator("LocalNO2d", in_channels=2, out_channels=2, hidden_channels=10, modes=(6, 6), n_layers=2)
    elif family == "CoDANO2d":
        model = build_operator("CoDANO2d", n_variables=2, codim=8, modes=(6, 6), n_layers=2, n_heads=2)
    elif family == "ModalPhysicsOperator":
        model = build_operator("ModalPhysicsOperator", n_channels=2, init_diffusivities=(0.04, 0.04), init_rate=0.8, horizon=0.4)
    elif family == "HybridCorrectedSolver":
        strang_cache: dict[bytes, np.ndarray] = {}

        def _strang_lookup(inp: torch.Tensor) -> torch.Tensor:
            arr = np.ascontiguousarray(inp.detach().cpu().numpy(), dtype=np.float32)
            out = np.empty_like(arr)
            missing_idx = []
            keys_b = []
            for idx_item in range(len(arr)):
                key_b = arr[idx_item].tobytes()
                keys_b.append(key_b)
                if key_b in strang_cache:
                    out[idx_item] = strang_cache[key_b]
                else:
                    missing_idx.append(idx_item)
            if missing_idx:
                computed = _strang_coupled_step(arr[missing_idx])
                for pos, orig_idx in enumerate(missing_idx):
                    if len(strang_cache) < 256:
                        strang_cache[keys_b[orig_idx]] = computed[pos]
                    out[orig_idx] = computed[pos]
            return torch.from_numpy(out).to(inp.device)

        res_net = build_operator("FNO2d", in_channels=2, out_channels=2, hidden_channels=8, modes=(6, 6), n_layers=2)
        model = HybridCorrectedSolver(
            physics_op=_strang_lookup,
            residual_op=res_net,
            residual_scale=1.0,
            fallback_fn=_strang_lookup,
            ood_threshold=0.25,
            hard_switch_threshold=0.6,
        )
        model.calibrate_ood_baseline(torch.from_numpy(x_tr))
    else:
        raise ValueError(f"unsupported family {family!r}")

    tx = torch.from_numpy(x_tr)
    ty = torch.from_numpy(y_tr)
    vx = torch.from_numpy(x_val)
    vy = torch.from_numpy(y_val)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    best_loss = float("inf")
    best_state = None
    t0 = time.perf_counter()

    for _ in range(epochs):
        model.train()
        for idx in torch.randperm(len(tx), generator=gen).split(16):
            opt.zero_grad(set_to_none=True)
            if family == "UQNO2d":
                mu, sig = model.forward_with_uncertainty(tx[idx])
                loss = (
                    0.5 * ((ty[idx] - mu) / sig).square() + torch.log(sig)
                ).mean()
            else:
                pred = model(tx[idx])
                loss = F.mse_loss(pred, ty[idx])
            loss.backward()
            opt.step()
        model.eval()
        with torch.inference_mode():
            v_pred = model(vx)
            v_loss = float(F.mse_loss(v_pred, vy).item())
        if math.isfinite(v_loss) and v_loss < best_loss:
            best_loss = v_loss
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}

    train_s = time.perf_counter() - t0
    if best_state is None:
        raise RuntimeError(f"{family}: no valid checkpoint with finite validation loss")
    model.load_state_dict(best_state)
    model.eval()
    return model, train_s, epochs * ((len(tx) + 15) // 16)


def split_train_select_cal_test(
    keys: list[int],
    inputs: np.ndarray,
    *,
    seed: int = 2027,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Split unique samples into four partitions grouped by trajectory ID."""
    if inputs.ndim < 1 or len(inputs) != len(keys):
        raise ValueError("one trajectory ID is required for each input sample")
    # Hash before partitioning: equal rows within one trajectory are duplicates too.
    rows = np.ascontiguousarray(inputs)
    hashes = {hashlib.sha256(row.tobytes()).digest() for row in rows}
    if len(hashes) != len(keys):
        raise ValueError("duplicate input samples are not allowed")

    outer = ParameterHoldoutSplit(train_frac=0.55, val_frac=0.28, seed=seed)
    tr_idx, hold_val_idx, te_idx = outer.split(keys)
    hold_groups: dict[int, list[int]] = {}
    for idx in hold_val_idx.tolist():
        hold_groups.setdefault(keys[idx], []).append(idx)
    if len(hold_groups) < 2:
        raise ValueError("need two held-out trajectory IDs for selection and calibration")

    groups = list(hold_groups.values())
    perm = np.random.default_rng(seed + 1).permutation(len(groups))
    half = len(groups) // 2
    sel_idx = np.array([idx for group in perm[:half] for idx in groups[group]], dtype=np.int64)
    cal_idx = np.array([idx for group in perm[half:] for idx in groups[group]], dtype=np.int64)
    return tr_idx, sel_idx, cal_idx, te_idx


def _run_coupled_diffusion_benchmark(
    *,
    seeds: tuple[int, ...],
    epochs: int,
    n_train: int,
) -> dict[str, Any]:
    t_gen0 = time.perf_counter()
    x_all, y_all, keys = generate_coupled_diffusion_dataset(
        n_train + 56, 13, seed=42201
    )
    data_gen_s = time.perf_counter() - t_gen0
    tr_idx, sel_idx, cal_idx, te_idx = split_train_select_cal_test(
        keys, x_all, seed=2027
    )

    x_tr, y_tr = x_all[tr_idx], y_all[tr_idx]
    x_sel, y_sel = x_all[sel_idx], y_all[sel_idx]
    x_cal, y_cal = x_all[cal_idx], y_all[cal_idx]
    cal_trajectory_ids = [keys[i] for i in cal_idx]
    x_te, y_te = x_all[te_idx], y_all[te_idx]

    # Untouched conformal calibration holdout (x_cal, y_cal) excluded from training/selection.
    x_te25, y_te25, _ = generate_coupled_diffusion_dataset(24, 25, seed=42299)
    x_ood_hf, y_ood_hf, _ = generate_coupled_diffusion_dataset(
        24, 13, seed=62203, modes=OOD_MODES
    )
    x_ood_p, y_ood_p, _ = generate_coupled_diffusion_dataset(
        24, 13, seed=62204, du=0.06, dv=0.03, rate=2.5
    )

    # Classical baselines (Strang-FD and POD linear map fit strictly on train)
    t_cl0 = time.perf_counter()
    strang_te = _strang_coupled_step(x_te)
    classical_s_per_query = (time.perf_counter() - t_cl0) / len(x_te)
    strang_25 = _strang_coupled_step(x_te25)
    strang_ood_hf = _strang_coupled_step(x_ood_hf)

    # Classical POD surrogate (SVD strictly on x_tr / y_tr, zero test leakage)
    pod_t0 = time.perf_counter()
    pod_x = compute_pod(x_tr.reshape(len(x_tr), -1).T, energy_threshold=0.9999)
    pod_y = compute_pod(y_tr.reshape(len(y_tr), -1).T, energy_threshold=0.9999)
    z_tr = pod_x.encode(x_tr.reshape(len(x_tr), -1).T).T
    w_tr = pod_y.encode(y_tr.reshape(len(y_tr), -1).T).T
    pod_map, _, _, _ = np.linalg.lstsq(z_tr, w_tr, rcond=None)
    pod_train_s = time.perf_counter() - pod_t0

    t_pi0 = time.perf_counter()
    pod_pred_te = pod_y.decode((pod_x.encode(x_te.reshape(len(x_te), -1).T).T @ pod_map).T).T.reshape(x_te.shape)
    pod_inf_s = (time.perf_counter() - t_pi0) / len(x_te)
    pod_pred_hf = pod_y.decode((pod_x.encode(x_ood_hf.reshape(len(x_ood_hf), -1).T).T @ pod_map).T).T.reshape(x_ood_hf.shape)

    families = (
        "FNO2d",
        "TFNO2d",
        "SFNO2d",
        "UNO2d",
        "UQNO2d",
        "LocalNO2d",
        "CoDANO2d",
        "ModalPhysicsOperator",
        "HybridCorrectedSolver",
    )

    rows: list[dict[str, Any]] = [
        {
            "model": "Classical-Strang-FD",
            "seed": None,
            "real_parameters": 0,
            "in_dist_rel_l2_13": _rel_l2(strang_te, y_te),
            "res_transfer_rel_l2_25": _rel_l2(strang_25, y_te25),
            "ood_high_freq_rel_l2": _rel_l2(strang_ood_hf, y_ood_hf),
            "ood_param_shift_rel_l2": None,
            "budget": ComputeBudgetRecord(
                "Classical-Strang-FD", 0, 0.0, 0.0, 0.0, classical_s_per_query, classical_s_per_query
            ).to_dict(),
        },
        {
            "model": "Classical-POD-Linear",
            "seed": None,
            "real_parameters": int(pod_map.size),
            "in_dist_rel_l2_13": _rel_l2(pod_pred_te, y_te),
            "res_transfer_rel_l2_25": None,
            "ood_high_freq_rel_l2": _rel_l2(pod_pred_hf, y_ood_hf),
            "ood_param_shift_rel_l2": None,
            "budget": ComputeBudgetRecord(
                "Classical-POD-Linear", int(pod_map.size), float(pod_map.size * len(x_tr)), pod_train_s, data_gen_s, pod_inf_s, classical_s_per_query
            ).to_dict(),
        },
    ]

    uq_calibration_summary: dict[str, Any] = {}
    hybrid_fallback_summary: dict[str, Any] = {}

    for family in families:
        for seed in seeds:
            model, train_s, _ = _train_torch_operator(
                family, x_tr, y_tr, x_sel, y_sel, seed=seed, epochs=epochs
            )
            params = count_parameters(model)
            flops_fwd = estimate_forward_flops(model, tuple(x_tr[:1].shape))
            train_flops = float(epochs * len(x_tr) * 3.0 * flops_fwd)

            with torch.inference_mode():
                t0 = time.perf_counter()
                pred_te = model(torch.from_numpy(x_te)).numpy()
                inf_s = (time.perf_counter() - t0) / len(x_te)
                pred_25 = model(torch.from_numpy(x_te25)).numpy()
                pred_hf = model(torch.from_numpy(x_ood_hf)).numpy()
                pred_p = model(torch.from_numpy(x_ood_p)).numpy()

                if family == "UQNO2d" and seed == seeds[0]:
                    cal = ConformalUQCalibrator(alpha=0.10, mode="sample_max")
                    mu_cal, sig_cal = model.forward_with_uncertainty(torch.from_numpy(x_cal))
                    q_hat = cal.fit_trajectories(
                        mu_cal, sig_cal, y_cal, trajectory_ids=cal_trajectory_ids
                    )
                    mu_te, sig_te = model.forward_with_uncertainty(torch.from_numpy(x_te))
                    lo_te, hi_te = cal.intervals(mu_te, sig_te)
                    cov_in = float(np.mean((y_te >= lo_te) & (y_te <= hi_te)))
                    field_cov_in = float(
                        np.mean(
                            np.all(
                                (y_te >= lo_te) & (y_te <= hi_te),
                                axis=tuple(range(1, y_te.ndim)),
                            )
                        )
                    )
                    mu_hf, sig_hf = model.forward_with_uncertainty(torch.from_numpy(x_ood_hf))
                    lo_hf, hi_hf = cal.intervals(mu_hf, sig_hf)
                    cov_ood = float(np.mean((y_ood_hf >= lo_hf) & (y_ood_hf <= hi_hf)))
                    uq_calibration_summary = {
                        **cal.calibration_metadata,
                        "coverage_target": "simultaneous_field_at_fixed_horizon",
                        "observation_rule": "all_channels_and_grid_coordinates_at_fixed_horizon_per_trajectory",
                        "observation_horizon": DIFFUSION_HORIZON,
                        "target_coverage": 0.90,
                        "conformal_mode": "sample_max",
                        "conformal_cal_samples": len(x_cal),
                        "conformal_q_hat": q_hat,
                        "in_dist_empirical_coverage": cov_in,
                        "in_dist_simultaneous_field_coverage": field_cov_in,
                        "ood_high_freq_empirical_coverage": cov_ood,
                    }

                if family == "HybridCorrectedSolver" and seed == seeds[0]:
                    _, diag_in = model.forward_with_diagnostics(torch.from_numpy(x_te))
                    # Create an energy-amplified + HF OOD probe to trigger hybrid fallback
                    x_ood_amp = 2.5 * x_ood_hf
                    _, diag_ood = model.forward_with_diagnostics(torch.from_numpy(x_ood_amp))
                    hybrid_fallback_summary = {
                        "in_dist_mean_alpha": float(np.mean(diag_in["blend_alpha"])),
                        "in_dist_fallback_evaluated": diag_in["fallback_evaluated_count"],
                        "ood_mean_alpha": float(np.mean(diag_ood["blend_alpha"])),
                        "ood_fallback_triggered": bool(diag_ood["fallback_triggered"]),
                        "ood_fallback_evaluated": diag_ood["fallback_evaluated_count"],
                    }

            rows.append(
                {
                    "model": family,
                    "seed": seed,
                    "real_parameters": params,
                    "in_dist_rel_l2_13": _rel_l2(pred_te, y_te),
                    "res_transfer_rel_l2_25": _rel_l2(pred_25, y_te25),
                    "ood_high_freq_rel_l2": _rel_l2(pred_hf, y_ood_hf),
                    "ood_param_shift_rel_l2": _rel_l2(pred_p, y_ood_p),
                    "budget": ComputeBudgetRecord(
                        family, params, train_flops, train_s, data_gen_s, inf_s, classical_s_per_query
                    ).to_dict(),
                }
            )

    neuralop_parity: dict[str, Any] = {"available": NEURALOP_AVAILABLE}
    if NEURALOP_AVAILABLE:
        parity_models = {}
        for no_name in ("FNO", "TFNO", "UNO"):
            no_model = build_neuralop_reference(no_name, in_channels=2, out_channels=2, hidden_channels=6, modes=(6, 6))
            with torch.inference_mode():
                out = no_model(torch.from_numpy(x_te[:2]))
            parity_models[no_name] = {
                "parameters": count_parameters(no_model),
                "output_shape": list(out.shape),
            }
        neuralop_parity["models"] = parity_models

    return {
        "split_guarantee": (
            "ParameterHoldoutSplit 4-way disjoint "
            "(train/select_val/conformal_cal/test)"
        ),
        "counts": {
            "train": len(x_tr),
            "select_val": len(x_sel),
            "conformal_cal": len(x_cal),
            "test": len(x_te),
        },
        "ood_shift_high_freq": compute_ood_shift(x_tr, x_ood_hf),
        "rows": rows,
        "uq_calibration": uq_calibration_summary,
        "hybrid_fallback": hybrid_fallback_summary,
        "neuralop_parity": neuralop_parity,
    }


def _run_pointcloud_geometry_benchmark(*, seed: int, epochs: int) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    n_samples, n_src, n_tgt = 40, 48, 36
    src_coords = rng.uniform(0.0, 1.0, size=(n_samples, n_src, 2)).astype(np.float32)
    tgt_coords = rng.uniform(0.0, 1.0, size=(n_samples, n_tgt, 2)).astype(np.float32)
    # Smooth field operator: u(x,y) = a * sin(pi x) sin(pi y) -> damped decay
    a_amp = rng.uniform(0.5, 1.5, size=(n_samples, 1)).astype(np.float32)
    b_amp = rng.uniform(-1.0, 1.0, size=(n_samples, 1)).astype(np.float32)

    def eval_field(pts: np.ndarray, decay: float) -> np.ndarray:
        px = pts[..., 0]
        py = pts[..., 1]
        u = decay * a_amp * np.sin(np.pi * px) * np.sin(np.pi * py)
        v = decay * b_amp * np.sin(2.0 * np.pi * px) * np.sin(np.pi * py)
        return np.stack((u, v), axis=-1).astype(np.float32)

    src_feat = eval_field(src_coords, 1.0)
    tgt_feat = eval_field(tgt_coords, math.exp(-0.4))
    keys = list(range(n_samples))
    splitter = ParameterHoldoutSplit(train_frac=0.65, val_frac=0.15, seed=seed)
    tr_idx, va_idx, te_idx = splitter.split(keys)

    results = {}
    for fam in ("FNOGNO", "GINO"):
        torch.manual_seed(seed)
        model = build_operator(
            fam,
            in_channels=2,
            out_channels=2,
            hidden_channels=12,
            latent_grid_size=10,
            modes=(4, 4),
            radius=0.38,
        )
        opt = torch.optim.Adam(model.parameters(), lr=4e-3)
        t0 = time.perf_counter()
        s_tr = torch.from_numpy(src_coords[tr_idx])
        f_tr = torch.from_numpy(src_feat[tr_idx])
        q_tr = torch.from_numpy(tgt_coords[tr_idx])
        y_tr = torch.from_numpy(tgt_feat[tr_idx])
        for _ in range(epochs):
            model.train()
            opt.zero_grad(set_to_none=True)
            pred = model(s_tr, f_tr, q_tr)
            loss = F.mse_loss(pred, y_tr)
            loss.backward()
            opt.step()
        train_s = time.perf_counter() - t0
        model.eval()
        with torch.inference_mode():
            pred_te = model(
                torch.from_numpy(src_coords[te_idx]),
                torch.from_numpy(src_feat[te_idx]),
                torch.from_numpy(tgt_coords[te_idx]),
            ).numpy()
        results[fam] = {
            "real_parameters": count_parameters(model),
            "train_wall_s": train_s,
            "test_rel_l2": _rel_l2(pred_te, tgt_feat[te_idx]),
        }
    return results


def _load_c18_negative_study_data() -> tuple[C18DataSet, C18DataSet]:
    """Use independent synthetic training/validation signals on the 5 Hz grid."""
    return c18_synthetic_data(sampling_hz=5)


def _run_negative_results_study(*, seed: int, epochs: int) -> dict[str, Any]:
    """Document explicit SciML negative results: rollout blowup, small-N, C18 gap."""
    # 1. Long-horizon 1D heat/advection autoregressive rollout blowup
    n_x = 32
    a_mat, _ = build_heat_1d_operators(n_x, diffusivity=0.08, length=1.0)
    dt = 0.04
    # Exact discrete matrix exponential e^(A dt)
    eigvals, eigvecs = np.linalg.eigh(a_mat)
    prop = (eigvecs * np.exp(dt * eigvals)) @ eigvecs.T

    rng = np.random.default_rng(seed)
    n_traj = 24
    n_steps = 30
    x_grid = np.linspace(0.0, 1.0, n_x + 2)[1:-1]
    trajs = np.zeros((n_traj, n_steps + 1, n_x), dtype=np.float32)
    for b in range(n_traj):
        u = (
            rng.normal() * np.sin(np.pi * x_grid)
            + 0.5 * rng.normal() * np.sin(2.0 * np.pi * x_grid)
            + 0.25 * rng.normal() * np.sin(3.0 * np.pi * x_grid)
        )
        trajs[b, 0] = u
        for t_idx in range(n_steps):
            u = prop @ u
            trajs[b, t_idx + 1] = u

    splitter = ChronologicalGroupSplit(train_frac=0.6, val_frac=0.2, embargo=1)
    tr_idx, va_idx, te_idx = splitter.split(n_traj)
    # Train slightly under-regularized 1-step FNO1d (with small noise) on 1-step pairs
    torch.manual_seed(seed)
    fno1d = build_operator("FNO1d", in_channels=1, out_channels=1, hidden_channels=12, modes=8, n_layers=2)
    opt = torch.optim.Adam(fno1d.parameters(), lr=4e-3)
    x_pairs = torch.from_numpy(trajs[tr_idx, :10].reshape(-1, 1, n_x))
    y_pairs = torch.from_numpy(trajs[tr_idx, 1:11].reshape(-1, 1, n_x))
    for _ in range(max(20, epochs)):
        fno1d.train()
        opt.zero_grad(set_to_none=True)
        F.mse_loss(fno1d(x_pairs), y_pairs).backward()
        opt.step()

    fno1d.eval()
    rollout_preds = np.zeros((len(te_idx), n_steps, n_x), dtype=np.float32)
    with torch.inference_mode():
        curr = torch.from_numpy(trajs[te_idx, 0:1])  # (B, 1, X)
        for step in range(n_steps):
            nxt = fno1d(curr)
            rollout_preds[:, step] = nxt[:, 0].numpy()
            curr = nxt
    rollout_report = evaluate_rollout(rollout_preds, trajs[te_idx, 1:], blowup_threshold=0.25)

    # 2. Small-N budget failure: N=8 training fields (classical modal/POD beats FNO2d)
    x_sm, y_sm, k_sm = generate_coupled_diffusion_dataset(16, 13, seed=55101)
    s_sm = ParameterHoldoutSplit(train_frac=0.5, val_frac=0.25, seed=55101)
    tr_s, va_s, te_s = s_sm.split(k_sm, inputs=x_sm)
    fno_sm, _, _ = _train_torch_operator(
        "FNO2d", x_sm[tr_s], y_sm[tr_s], x_sm[va_s], y_sm[va_s], seed=seed, epochs=epochs
    )
    modal_sm, _, _ = _train_torch_operator(
        "ModalPhysicsOperator", x_sm[tr_s], y_sm[tr_s], x_sm[va_s], y_sm[va_s], seed=seed, epochs=epochs
    )
    with torch.inference_mode():
        fno_sm_err = _rel_l2(fno_sm(torch.from_numpy(x_sm[te_s])).numpy(), y_sm[te_s])
        modal_sm_err = _rel_l2(modal_sm(torch.from_numpy(x_sm[te_s])).numpy(), y_sm[te_s])

    # 3. C18 nonlinear identification: teacher-forced vs free-run gap & data provenance
    tr_c18, va_c18 = _load_c18_negative_study_data()
    c18_res = run_c18_tasks(tr_c18, va_c18, epochs=25)

    return {
        "autoregressive_rollout_1d": {
            "steps": n_steps,
            "initial_rel_l2": rollout_report.step_rel_l2[0],
            "final_rel_l2": rollout_report.final_rel_l2,
            "error_growth_ratio": rollout_report.error_growth_ratio,
            "blowup_step": rollout_report.blowup_step,
            "blew_up": rollout_report.blew_up,
        },
        "small_sample_budget_n8": {
            "fno2d_test_rel_l2": fno_sm_err,
            "modal_physics_test_rel_l2": modal_sm_err,
            "classical_strang_rel_l2": _rel_l2(_strang_coupled_step(x_sm[te_s]), y_sm[te_s]),
            "classical_wins": modal_sm_err < fno_sm_err,
        },
        "c18_identification_gap": {
            "kind": c18_res.training_data.kind,
            "training_signal_sha256": c18_res.training_data.signal_sha256,
            "validation_signal_sha256": c18_res.validation_data.signal_sha256,
            "provenance": c18_res.training_data.provenance,
            "sampling_hz": c18_res.training_data.sampling_hz,
            "linear_arx_val_corr": c18_res.linear.validation_correlation,
            "parallel_ann_val_corr": c18_res.parallel_ann.validation_correlation,
            "dynamic_ann_one_step_val_corr": c18_res.dynamic_ann_one_step.validation_correlation,
            "dynamic_ann_free_run_val_corr": c18_res.dynamic_ann.validation_correlation,
        },
    }


def run_sciml_operator_study(
    *,
    seeds: tuple[int, ...] = (2027, 73),
    epochs: int = 35,
    n_train: int = 80,
    write_outputs: bool = True,
) -> dict[str, Any]:
    if not TORCH_AVAILABLE:
        raise RuntimeError("PyTorch is required to run sciml_operator_study")
    torch.set_num_threads(1)

    coupled = _run_coupled_diffusion_benchmark(
        seeds=seeds, epochs=epochs, n_train=n_train
    )
    pointcloud = _run_pointcloud_geometry_benchmark(seed=seeds[0], epochs=epochs)
    negatives = _run_negative_results_study(seed=seeds[0], epochs=epochs)

    report: dict[str, Any] = {
        "experiment_id": "m4_sciml_operator_study",
        "seeds": list(seeds),
        "epochs": epochs,
        "torch_version": str(torch.__version__),
        "neuralop_available": NEURALOP_AVAILABLE,
        "coupled_diffusion_study": coupled,
        "pointcloud_geometry_study": pointcloud,
        "negative_results": negatives,
    }

    if write_outputs:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
        data_file = DATA_DIR / "m4_sciml_operator_study.json"
        payload = json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False) + "\n"
        data_file.write_text(payload, encoding="ascii")
        sha256 = hashlib.sha256(data_file.read_bytes()).hexdigest()

        manifest = {
            "schema_version": "1.0",
            "records": [
                {
                    "artifact_id": "m4_sciml_operator_comparison_table",
                    "artifact_type": "table",
                    "git_commit": _git_commit(),
                    "experiment_id": "m4_sciml_operator_study",
                    "config_path": "argesim_benchmarks/experiments/sciml_operator_study.py",
                    "solver_id": "sciml-operator-suite-v1",
                    "solver_version": f"torch-{torch.__version__}",
                    "seed": int(seeds[0]),
                    "command": [
                        "python",
                        "-m",
                        "argesim_benchmarks.experiments.sciml_operator_study",
                    ],
                    "data_path": "docs/quality/grand_revision/traceability/data/m4_sciml_operator_study.json",
                    "data_sha256": sha256,
                    "figure_id": None,
                    "book_section": "III.8",
                    "verified_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "notes": "Leakage-free multi-seed comparison across 9+ operator families + negative results",
                }
            ],
        }
        (MANIFEST_DIR / "m4_sciml_operator_study.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="ascii"
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epochs", type=int, default=35)
    parser.add_argument("--seeds", type=int, nargs="+", default=[2027, 73])
    parser.add_argument("--n-train", type=int, default=80)
    parser.add_argument(
        "--write",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="write JSON results and traceability manifest",
    )
    args = parser.parse_args()
    result = run_sciml_operator_study(
        seeds=tuple(args.seeds),
        epochs=args.epochs,
        n_train=args.n_train,
        write_outputs=bool(args.write),
    )
    print(
        json.dumps(
            {
                "experiment_id": result["experiment_id"],
                "models_benchmarked": len(result["coupled_diffusion_study"]["rows"]),
                "pointcloud_models": list(result["pointcloud_geometry_study"].keys()),
                "negative_rollout_blew_up": result["negative_results"][
                    "autoregressive_rollout_1d"
                ]["blew_up"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
