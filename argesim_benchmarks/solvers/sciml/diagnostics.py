"""Leakage-free splits, rollout accumulation tracking, OOD shift, and compute budgets."""

from __future__ import annotations

import hashlib
import math
from collections.abc import Hashable, Sequence
from dataclasses import dataclass

import numpy as np


def _to_numpy(arr: object) -> np.ndarray:
    if hasattr(arr, "detach"):
        return arr.detach().cpu().numpy()  # type: ignore[union-attr]
    return np.asarray(arr)


def assert_disjoint_splits(
    train_keys: Sequence[Hashable] | np.ndarray,
    val_keys: Sequence[Hashable] | np.ndarray,
    test_keys: Sequence[Hashable] | np.ndarray,
    *,
    label: str = "split",
) -> None:
    """Raise ``ValueError`` if train, validation, and test sets overlap."""
    tr = set(train_keys.tolist() if isinstance(train_keys, np.ndarray) else train_keys)
    va = set(val_keys.tolist() if isinstance(val_keys, np.ndarray) else val_keys)
    te = set(test_keys.tolist() if isinstance(test_keys, np.ndarray) else test_keys)
    if not tr or not va or not te:
        raise ValueError(f"{label}: train, val, and test splits must all be non-empty")
    tr_va = tr & va
    tr_te = tr & te
    va_te = va & te
    if tr_va or tr_te or va_te:
        raise ValueError(
            f"{label}: data leakage detected "
            f"(train&val={len(tr_va)}, train&test={len(tr_te)}, val&test={len(va_te)})"
        )


def array_row_hashes(arr: object) -> list[str]:
    """Return SHA-256 hashes per sample row to detect duplicate-sample leakage."""
    data = np.ascontiguousarray(_to_numpy(arr), dtype=np.float64)
    return [hashlib.sha256(row.tobytes()).hexdigest() for row in data]


class ChronologicalGroupSplit:
    """Leakage-free chronological splitter with optional embargo gap and group guard."""

    def __init__(
        self,
        train_frac: float = 0.6,
        val_frac: float = 0.2,
        *,
        embargo: int = 0,
    ) -> None:
        if not (0.0 < train_frac < 1.0 and 0.0 < val_frac < 1.0):
            raise ValueError("train_frac and val_frac must be in (0, 1)")
        if train_frac + val_frac >= 1.0:
            raise ValueError("train_frac + val_frac must be < 1.0")
        if embargo < 0:
            raise ValueError("embargo must be non-negative")
        self.train_frac = float(train_frac)
        self.val_frac = float(val_frac)
        self.embargo = int(embargo)

    def split(
        self,
        n_samples: int,
        *,
        timestamps: Sequence[float] | np.ndarray | None = None,
        groups: Sequence[Hashable] | None = None,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        if n_samples < 6:
            raise ValueError("need at least 6 samples for chronological train/val/test split")
        if timestamps is not None:
            t_arr = np.asarray(timestamps, dtype=np.float64)
            if len(t_arr) != n_samples or not np.all(np.isfinite(t_arr)):
                raise ValueError("timestamps must match n_samples and be finite")
            order = np.argsort(t_arr, kind="mergesort")
        else:
            t_arr = np.arange(n_samples, dtype=np.float64)
            order = np.arange(n_samples, dtype=np.int64)

        n_train = max(1, int(math.floor(self.train_frac * n_samples)))
        n_val = max(1, int(math.floor(self.val_frac * n_samples)))
        tr_end = n_train
        va_start = tr_end + self.embargo
        va_end = va_start + n_val
        te_start = va_end + self.embargo
        if te_start >= n_samples:
            raise ValueError("insufficient samples after embargo for non-empty test split")

        train_idx = order[:tr_end]
        val_idx = order[va_start:va_end]
        test_idx = order[te_start:]
        self.validate(train_idx, val_idx, test_idx, timestamps=t_arr, groups=groups)
        return train_idx, val_idx, test_idx

    def validate(
        self,
        train_idx: np.ndarray,
        val_idx: np.ndarray,
        test_idx: np.ndarray,
        *,
        timestamps: Sequence[float] | np.ndarray | None = None,
        groups: Sequence[Hashable] | None = None,
    ) -> None:
        assert_disjoint_splits(train_idx, val_idx, test_idx, label="ChronologicalGroupSplit")
        if timestamps is not None:
            t_arr = np.asarray(timestamps, dtype=np.float64)
            if float(np.max(t_arr[train_idx])) >= float(np.min(t_arr[val_idx])):
                raise ValueError("chronological leakage: train timestamps overlap or follow val")
            if float(np.max(t_arr[val_idx])) >= float(np.min(t_arr[test_idx])):
                raise ValueError("chronological leakage: val timestamps overlap or follow test")
        if groups is not None:
            tr_g = [groups[int(i)] for i in train_idx]
            va_g = [groups[int(i)] for i in val_idx]
            te_g = [groups[int(i)] for i in test_idx]
            assert_disjoint_splits(tr_g, va_g, te_g, label="ChronologicalGroupSplit.groups")


class ParameterHoldoutSplit:
    """Leakage-free splitter ensuring zero parameter-key or sample-hash overlap."""

    def __init__(
        self,
        train_frac: float = 0.65,
        val_frac: float = 0.15,
        *,
        seed: int = 2027,
    ) -> None:
        if not (0.0 < train_frac < 1.0 and 0.0 < val_frac < 1.0):
            raise ValueError("train_frac and val_frac must be in (0, 1)")
        if train_frac + val_frac >= 1.0:
            raise ValueError("train_frac + val_frac must be < 1.0")
        self.train_frac = float(train_frac)
        self.val_frac = float(val_frac)
        self.seed = int(seed)

    def split(
        self,
        parameter_keys: Sequence[Hashable],
        *,
        inputs: object | None = None,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        n = len(parameter_keys)
        if n < 3:
            raise ValueError("need at least 3 samples to split")
        unique_keys: list[Hashable] = []
        key_to_indices: dict[Hashable, list[int]] = {}
        for idx, key in enumerate(parameter_keys):
            if key not in key_to_indices:
                unique_keys.append(key)
                key_to_indices[key] = []
            key_to_indices[key].append(idx)

        if len(unique_keys) < 3:
            raise ValueError("need at least 3 distinct parameter keys for train/val/test")

        rng = np.random.default_rng(self.seed)
        perm = rng.permutation(len(unique_keys))
        n_tr_k = max(1, int(round(self.train_frac * len(unique_keys))))
        n_va_k = max(1, int(round(self.val_frac * len(unique_keys))))
        if n_tr_k + n_va_k >= len(unique_keys):
            n_va_k = max(1, len(unique_keys) - n_tr_k - 1)
            if n_tr_k + n_va_k >= len(unique_keys):
                n_tr_k = len(unique_keys) - 2
                n_va_k = 1

        tr_keys = [unique_keys[int(i)] for i in perm[:n_tr_k]]
        va_keys = [unique_keys[int(i)] for i in perm[n_tr_k : n_tr_k + n_va_k]]
        te_keys = [unique_keys[int(i)] for i in perm[n_tr_k + n_va_k :]]

        train_idx = np.array([i for k in tr_keys for i in key_to_indices[k]], dtype=np.int64)
        val_idx = np.array([i for k in va_keys for i in key_to_indices[k]], dtype=np.int64)
        test_idx = np.array([i for k in te_keys for i in key_to_indices[k]], dtype=np.int64)
        self.validate(parameter_keys, train_idx, val_idx, test_idx, inputs=inputs)
        return train_idx, val_idx, test_idx

    def validate(
        self,
        parameter_keys: Sequence[Hashable],
        train_idx: np.ndarray,
        val_idx: np.ndarray,
        test_idx: np.ndarray,
        *,
        inputs: object | None = None,
    ) -> None:
        assert_disjoint_splits(train_idx, val_idx, test_idx, label="ParameterHoldoutSplit.idx")
        assert_disjoint_splits(
            [parameter_keys[int(i)] for i in train_idx],
            [parameter_keys[int(i)] for i in val_idx],
            [parameter_keys[int(i)] for i in test_idx],
            label="ParameterHoldoutSplit.keys",
        )
        if inputs is not None:
            hashes = array_row_hashes(inputs)
            assert_disjoint_splits(
                [hashes[int(i)] for i in train_idx],
                [hashes[int(i)] for i in val_idx],
                [hashes[int(i)] for i in test_idx],
                label="ParameterHoldoutSplit.hashes",
            )


@dataclass(frozen=True)
class RolloutReport:
    step_rel_l2: list[float]
    step_max_abs: list[float]
    step_energy_ratio: list[float]
    final_rel_l2: float
    error_growth_ratio: float
    blowup_step: int | None
    blew_up: bool


def evaluate_rollout(
    predictions: object,
    references: object,
    *,
    blowup_threshold: float = 0.5,
) -> RolloutReport:
    """Track autoregressive rollout error growth across time steps.

    Expects shape ``(batch, steps, ...)`` or ``(steps, ...)``.
    """
    pred = _to_numpy(predictions).astype(np.float64)
    ref = _to_numpy(references).astype(np.float64)
    if pred.shape != ref.shape or pred.ndim < 2:
        raise ValueError(f"shape mismatch or ndim < 2: {pred.shape} vs {ref.shape}")
    if pred.ndim == 2:
        pred = pred[None, :, :]
        ref = ref[None, :, :]

    n_steps = pred.shape[1]
    rel_l2: list[float] = []
    max_abs: list[float] = []
    energy_ratio: list[float] = []
    blowup_step: int | None = None

    for step in range(n_steps):
        p_t = pred[:, step]
        r_t = ref[:, step]
        if not np.isfinite(p_t).all():
            rel_l2.append(float("inf"))
            max_abs.append(float("inf"))
            energy_ratio.append(float("inf"))
            if blowup_step is None:
                blowup_step = step
            continue
        diff_norm = np.linalg.norm((p_t - r_t).reshape(len(p_t), -1), axis=1)
        ref_norm = np.linalg.norm(r_t.reshape(len(r_t), -1), axis=1)
        pred_norm = np.linalg.norm(p_t.reshape(len(p_t), -1), axis=1)
        denom = np.maximum(ref_norm, 1e-12)
        step_rel = float(np.mean(diff_norm / denom))
        rel_l2.append(step_rel)
        max_abs.append(float(np.max(np.abs(p_t - r_t))))
        energy_ratio.append(float(np.mean((pred_norm / denom) ** 2)))
        if blowup_step is None and step_rel > blowup_threshold:
            blowup_step = step

    finite_rels = [v for v in rel_l2 if math.isfinite(v)]
    first_rel = max(1e-12, rel_l2[0]) if math.isfinite(rel_l2[0]) else 1.0
    final_rel = rel_l2[-1]
    growth = final_rel / first_rel if math.isfinite(final_rel) else float("inf")
    return RolloutReport(
        step_rel_l2=rel_l2,
        step_max_abs=max_abs,
        step_energy_ratio=energy_ratio,
        final_rel_l2=final_rel,
        error_growth_ratio=growth if finite_rels else float("inf"),
        blowup_step=blowup_step,
        blew_up=blowup_step is not None,
    )


def compute_ood_shift(train_inputs: object, eval_inputs: object) -> dict[str, float]:
    """Measure standardized feature shift and high-frequency spectral shift."""
    tr = _to_numpy(train_inputs).astype(np.float64)
    ev = _to_numpy(eval_inputs).astype(np.float64)
    tr_flat = tr.reshape(len(tr), -1)
    ev_flat = ev.reshape(len(ev), -1)
    tr_mean = np.mean(tr_flat, axis=0)
    tr_std = np.maximum(np.std(tr_flat, axis=0), 1e-8)
    z_mean_shift = float(np.sqrt(np.mean(((np.mean(ev_flat, axis=0) - tr_mean) / tr_std) ** 2)))
    ev_rms = float(np.sqrt(np.mean(ev_flat**2)))
    tr_rms = max(1e-12, float(np.sqrt(np.mean(tr_flat**2))))
    rms_ratio = ev_rms / tr_rms

    # High-frequency energy ratio along spatial axes if spatial dims exist
    if tr.ndim >= 3:
        axes = tuple(range(2, tr.ndim)) if tr.ndim >= 3 else (-1,)
        tr_spec = np.abs(np.fft.rfftn(tr, axes=axes)) ** 2
        ev_spec = np.abs(np.fft.rfftn(ev, axes=axes)) ** 2
        half = max(1, tr_spec.shape[-1] // 2)
        tr_hf = float(np.sum(tr_spec[..., half:]) / max(1e-12, np.sum(tr_spec)))
        ev_hf = float(np.sum(ev_spec[..., half:]) / max(1e-12, np.sum(ev_spec)))
        hf_shift = abs(ev_hf - tr_hf)
    else:
        hf_shift = 0.0

    return {
        "standardized_mean_shift": z_mean_shift,
        "rms_scale_ratio": rms_ratio,
        "high_freq_energy_shift": hf_shift,
        "combined_ood_score": z_mean_shift + abs(rms_ratio - 1.0) + 5.0 * hf_shift,
    }


@dataclass(frozen=True)
class ComputeBudgetRecord:
    """Transparent compute-budget accounting for learned vs classical solvers."""

    model_name: str
    real_parameters: int
    train_flops_est: float
    train_wall_s: float
    data_gen_wall_s: float
    inference_wall_s_per_query: float
    classical_wall_s_per_query: float

    @property
    def speedup_inference_only(self) -> float:
        if self.inference_wall_s_per_query <= 0.0:
            return float("inf")
        return self.classical_wall_s_per_query / self.inference_wall_s_per_query

    @property
    def breakeven_queries(self) -> float:
        saving = self.classical_wall_s_per_query - self.inference_wall_s_per_query
        if saving <= 0.0:
            return float("inf")
        return (self.train_wall_s + self.data_gen_wall_s) / saving

    def to_dict(self) -> dict[str, object]:
        be = self.breakeven_queries
        sp = self.speedup_inference_only
        return {
            "model_name": self.model_name,
            "real_parameters": self.real_parameters,
            "train_flops_est": self.train_flops_est,
            "train_wall_s": self.train_wall_s,
            "data_gen_wall_s": self.data_gen_wall_s,
            "inference_wall_s_per_query": self.inference_wall_s_per_query,
            "classical_wall_s_per_query": self.classical_wall_s_per_query,
            "speedup_inference_only": sp if math.isfinite(sp) else None,
            "breakeven_queries": be if math.isfinite(be) else None,
        }
