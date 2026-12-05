"""Blind textbook reconstruction for III_8: Neural Operator training & cost pipeline."""

from __future__ import annotations

import cmath
from dataclasses import dataclass
import hashlib
import math
import random
import struct
from typing import Sequence


def array_row_hashes(rows: Sequence[Sequence[float]]) -> list[str]:
    """Compute SHA-256 hash per sample row to prove zero cross-split leakage (alg:III_8_pipeline)."""
    hashes: list[str] = []
    for row in rows:
        buf = b"".join(struct.pack("<d", float(v)) for v in row)
        hashes.append(hashlib.sha256(buf).hexdigest())
    return hashes


def parameter_holdout_split(
    x_rows: Sequence[Sequence[float]],
    y_rows: Sequence[Sequence[float]],
    param_keys: Sequence[object],
    *,
    val_keys: set[object],
    test_keys: set[object],
) -> dict[str, tuple[list[list[float]], list[list[float]]]]:
    """Disjoint ParameterHoldoutSplit with SHA-256 row deduplication check."""
    if val_keys & test_keys:
        raise ValueError("Validation and test parameter keys must be disjoint")
    splits: dict[str, tuple[list[list[float]], list[list[float]]]] = {
        "train": ([], []),
        "val": ([], []),
        "test": ([], []),
    }
    for x, y, key in zip(x_rows, y_rows, param_keys):
        if key in test_keys:
            bucket = "test"
        elif key in val_keys:
            bucket = "val"
        else:
            bucket = "train"
        splits[bucket][0].append([float(v) for v in x])
        splits[bucket][1].append([float(v) for v in y])

    h_train = set(array_row_hashes(splits["train"][0]))
    h_val = set(array_row_hashes(splits["val"][0]))
    h_test = set(array_row_hashes(splits["test"][0]))
    if (h_train & h_val) or (h_train & h_test) or (h_val & h_test):
        raise ValueError("Data leakage detected: identical input sample across splits")
    return splits


def count_parameters(weights: Sequence[object]) -> int:
    """Count real scalar parameters; complex weights count as 2 (alg:III_8_pipeline)."""
    total = 0
    for w in weights:
        if isinstance(w, complex):
            total += 2
        elif isinstance(w, (int, float)):
            total += 1
        elif isinstance(w, Sequence):
            total += count_parameters(w)
        else:
            raise TypeError(f"Unsupported weight type: {type(w)}")
    return total


def _dft1d(x: Sequence[float]) -> list[complex]:
    n = len(x)
    out: list[complex] = []
    for k in range(n):
        acc = 0j
        for j in range(n):
            acc += x[j] * cmath.exp(-2j * math.pi * k * j / n)
        out.append(acc / n)
    return out


def _idft1d(x_hat: Sequence[complex], n_out: int) -> list[float]:
    n = len(x_hat)
    out: list[float] = []
    for j in range(n_out):
        acc = 0j
        for k in range(n):
            acc += x_hat[k] * cmath.exp(2j * math.pi * k * j / n)
        out.append(acc.real)
    return out


class LinearSpectralOperator1D:
    """Resolution-independent 1D spectral multiplier + local skip (prototype FNO1d)."""

    def __init__(self, k_max: int, seed: int = 0) -> None:
        self.k_max = k_max
        rng = random.Random(seed)
        # Complex weights for modes 0..k_max-1 plus real skip weight
        self.spectral_w: list[complex] = [
            complex(rng.gauss(0.0, 0.1), rng.gauss(0.0, 0.1)) for _ in range(k_max)
        ]
        self.skip_w: float = rng.gauss(0.0, 0.1)

    def forward(self, x: Sequence[float]) -> list[float]:
        n = len(x)
        x_hat = _dft1d(x)
        y_hat = [0j] * n
        for k in range(min(self.k_max, n // 2 + 1)):
            y_hat[k] = self.spectral_w[k] * x_hat[k]
            if k > 0 and n - k != k:
                y_hat[n - k] = self.spectral_w[k].conjugate() * x_hat[n - k]
        spec_part = _idft1d(y_hat, n)
        return [spec_part[j] + self.skip_w * x[j] for j in range(n)]

    def param_count(self) -> int:
        return count_parameters([self.spectral_w, self.skip_w])

    def forward_flops(self, n: int) -> int:
        # DFT + IDFT + mode products + skip
        return 4 * n * n + 6 * self.k_max + 2 * n


@dataclass(frozen=True)
class ComputeBudgetRecord:
    """Cost and amortization break-even summary (alg:III_8_pipeline step 4)."""

    param_count: int
    forward_flops: int
    c_data: float
    c_train: float
    c_inf: float
    c_ref: float
    breakeven_queries: float | None


def train_spectral_operator_adam(
    splits: dict[str, tuple[list[list[float]], list[list[float]]]],
    *,
    k_max: int = 4,
    epochs: int = 80,
    lr: float = 0.05,
    seed: int = 7,
    c_data: float = 1.0,
    c_train: float = 2.0,
    c_inf: float = 1e-4,
    c_ref: float = 1e-2,
) -> tuple[LinearSpectralOperator1D, dict[str, object]]:
    """Train operator with deterministic Adam and validation-only model selection."""
    train_x, train_y = splits["train"]
    val_x, val_y = splits["val"]
    test_x, test_y = splits["test"]

    model = LinearSpectralOperator1D(k_max=k_max, seed=seed)
    # Adam state for real/imag spectral weights + skip_w
    m_sr = [0.0] * k_max
    v_sr = [0.0] * k_max
    m_si = [0.0] * k_max
    v_si = [0.0] * k_max
    m_sk = 0.0
    v_sk = 0.0
    beta1, beta2, eps = 0.9, 0.999, 1e-8

    best_val_mse = math.inf
    best_weights = (model.spectral_w[:], model.skip_w)

    def eval_mse(xs: list[list[float]], ys: list[list[float]]) -> float:
        tot = 0.0
        cnt = 0
        for x, y in zip(xs, ys):
            pred = model.forward(x)
            for p_v, y_v in zip(pred, y):
                tot += (p_v - y_v) ** 2
                cnt += 1
        return tot / max(1, cnt)

    for epoch in range(1, epochs + 1):
        # Compute analytical gradients on training set
        g_sr = [0.0] * k_max
        g_si = [0.0] * k_max
        g_sk = 0.0
        total_pts = 0
        for x, y in zip(train_x, train_y):
            n = len(x)
            total_pts += n
            x_hat = _dft1d(x)
            pred = model.forward(x)
            err = [2.0 * (pred[j] - y[j]) for j in range(n)]
            g_sk += sum(err[j] * x[j] for j in range(n))
            err_hat = _dft1d(err)
            for k in range(min(k_max, n // 2 + 1)):
                # dL / dW_k using Parseval
                mult = 1.0 if (k == 0 or 2 * k == n) else 2.0
                grad_c = mult * n * err_hat[k] * x_hat[k].conjugate()
                g_sr[k] += grad_c.real
                g_si[k] += grad_c.imag

        inv_pts = 1.0 / max(1, total_pts)
        for k in range(k_max):
            gr = g_sr[k] * inv_pts
            gi = g_si[k] * inv_pts
            m_sr[k] = beta1 * m_sr[k] + (1.0 - beta1) * gr
            v_sr[k] = beta2 * v_sr[k] + (1.0 - beta2) * gr * gr
            m_si[k] = beta1 * m_si[k] + (1.0 - beta1) * gi
            v_si[k] = beta2 * v_si[k] + (1.0 - beta2) * gi * gi
            mh_r = m_sr[k] / (1.0 - beta1**epoch)
            vh_r = v_sr[k] / (1.0 - beta2**epoch)
            mh_i = m_si[k] / (1.0 - beta1**epoch)
            vh_i = v_si[k] / (1.0 - beta2**epoch)
            wr = model.spectral_w[k].real - lr * mh_r / (math.sqrt(vh_r) + eps)
            wi = model.spectral_w[k].imag - lr * mh_i / (math.sqrt(vh_i) + eps)
            model.spectral_w[k] = complex(wr, wi)

        gk = g_sk * inv_pts
        m_sk = beta1 * m_sk + (1.0 - beta1) * gk
        v_sk = beta2 * v_sk + (1.0 - beta2) * gk * gk
        mh_k = m_sk / (1.0 - beta1**epoch)
        vh_k = v_sk / (1.0 - beta2**epoch)
        model.skip_w -= lr * mh_k / (math.sqrt(vh_k) + eps)

        val_mse = eval_mse(val_x, val_y)
        if val_mse < best_val_mse:
            best_val_mse = val_mse
            best_weights = (model.spectral_w[:], model.skip_w)

    # Restore best validation checkpoint before touching test split
    model.spectral_w = best_weights[0][:]
    model.skip_w = best_weights[1]
    test_mse = eval_mse(test_x, test_y)
    breakeven = (c_data + c_train) / (c_ref - c_inf) if c_inf < c_ref else None
    budget = ComputeBudgetRecord(
        param_count=model.param_count(),
        forward_flops=model.forward_flops(len(test_x[0])),
        c_data=c_data,
        c_train=c_train,
        c_inf=c_inf,
        c_ref=c_ref,
        breakeven_queries=breakeven,
    )
    return model, {
        "best_val_mse": best_val_mse,
        "test_mse": test_mse,
        "budget": budget,
    }
