"""Blind textbook reconstruction for III_7: Leakage-free identification & rollout."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Sequence


@dataclass(frozen=True)
class ChronologicalSplit:
    """Chronological split with embargo E >= max(na, nb) and train-only stats."""

    train_u: list[float]
    train_y: list[float]
    test_u: list[float]
    test_y: list[float]
    mu_u: float
    sigma_u: float
    mu_y: float
    sigma_y: float
    embargo: int


def chronological_group_split(
    u: Sequence[float],
    y: Sequence[float],
    *,
    train_frac: float = 0.7,
    embargo: int = 2,
) -> ChronologicalSplit:
    """Split series chronologically with embargo gap and train-only normalization."""
    n = len(u)
    if len(y) != n or n < 10:
        raise ValueError("Require matching series of length >= 10")
    n_train = int(n * train_frac)
    test_start = n_train + embargo
    if test_start >= n - 2:
        raise ValueError("Insufficient samples after embargo")

    tr_u = [float(v) for v in u[:n_train]]
    tr_y = [float(v) for v in y[:n_train]]
    te_u = [float(v) for v in u[test_start:]]
    te_y = [float(v) for v in y[test_start:]]

    mu_u = sum(tr_u) / len(tr_u)
    mu_y = sum(tr_y) / len(tr_y)
    sig_u = math.sqrt(sum((v - mu_u) ** 2 for v in tr_u) / len(tr_u)) or 1.0
    sig_y = math.sqrt(sum((v - mu_y) ** 2 for v in tr_y) / len(tr_y)) or 1.0

    return ChronologicalSplit(
        train_u=tr_u,
        train_y=tr_y,
        test_u=te_u,
        test_y=te_y,
        mu_u=mu_u,
        sigma_u=sig_u,
        mu_y=mu_y,
        sigma_y=sig_y,
        embargo=embargo,
    )


def _householder_qr_least_squares(
    a_rows: Sequence[Sequence[float]],
    b_vec: Sequence[float],
) -> list[float]:
    """Column-scaled Householder QR least squares solver (alg:III_7_ident step 2)."""
    m = len(a_rows)
    n = len(a_rows[0])
    # Column scaling
    col_norms = [
        math.sqrt(sum(a_rows[i][j] ** 2 for i in range(m))) or 1.0 for j in range(n)
    ]
    a = [[a_rows[i][j] / col_norms[j] for j in range(n)] for i in range(m)]
    b = [float(v) for v in b_vec]

    for k in range(n):
        x = [a[i][k] for i in range(k, m)]
        norm_x = math.sqrt(sum(v * v for v in x))
        if norm_x == 0.0:
            continue
        sign = 1.0 if x[0] >= 0.0 else -1.0
        x[0] += sign * norm_x
        v2 = sum(v * v for v in x)
        if v2 == 0.0:
            continue
        for j in range(k, n):
            dot = sum(x[i - k] * a[i][j] for i in range(k, m))
            sc = 2.0 * dot / v2
            for i in range(k, m):
                a[i][j] -= sc * x[i - k]
        dot_b = sum(x[i - k] * b[i] for i in range(k, m))
        sc_b = 2.0 * dot_b / v2
        for i in range(k, m):
            b[i] -= sc_b * x[i - k]

    # Back-substitution on R
    theta_scaled = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = b[i] - sum(a[i][j] * theta_scaled[j] for j in range(i + 1, n))
        theta_scaled[i] = s / a[i][i]
    return [theta_scaled[j] / col_norms[j] for j in range(n)]


def fit_arx_qr(
    u: Sequence[float],
    y: Sequence[float],
    na: int = 2,
    nb: int = 2,
) -> list[float]:
    """Fit ARX(na, nb) model via column-scaled Householder QR (def:III_7_arx)."""
    start = max(na, nb - 1)
    rows: list[list[float]] = []
    targets: list[float] = []
    for n in range(start, len(y)):
        reg = [y[n - i] for i in range(1, na + 1)] + [u[n - j] for j in range(nb)]
        rows.append(reg)
        targets.append(y[n])
    return _householder_qr_least_squares(rows, targets)


def arx_teacher_forcing(
    theta: Sequence[float],
    u: Sequence[float],
    y: Sequence[float],
    na: int = 2,
    nb: int = 2,
) -> list[float]:
    """One-step ahead (teacher-forced) predictions."""
    start = max(na, nb - 1)
    preds = [float(y[k]) for k in range(start)]
    for n in range(start, len(y)):
        reg = [y[n - i] for i in range(1, na + 1)] + [u[n - j] for j in range(nb)]
        preds.append(sum(theta[k] * reg[k] for k in range(len(theta))))
    return preds


def arx_free_run(
    theta: Sequence[float],
    u: Sequence[float],
    y_init: Sequence[float],
    na: int = 2,
    nb: int = 2,
) -> list[float]:
    """Closed-loop free rollout without measured feedback (eq:III_7_c18_arx)."""
    start = max(na, nb - 1)
    y_hat = [float(y_init[k]) for k in range(start)]
    for n in range(start, len(u)):
        reg = [y_hat[n - i] for i in range(1, na + 1)] + [u[n - j] for j in range(nb)]
        y_hat.append(sum(theta[k] * reg[k] for k in range(len(theta))))
    return y_hat


def rmse(a: Sequence[float], b: Sequence[float], offset: int = 0) -> float:
    """Root-mean-square error from index offset."""
    diffs = [(a[i] - b[i]) ** 2 for i in range(offset, len(a))]
    return math.sqrt(sum(diffs) / len(diffs))


def identify_and_evaluate(
    u: Sequence[float],
    y: Sequence[float],
    *,
    na: int = 2,
    nb: int = 2,
    embargo: int = 4,
) -> dict[str, object]:
    """Full leakage-free ARX identification & rollout evaluation (alg:III_7_ident)."""
    split = chronological_group_split(u, y, embargo=embargo)
    theta = fit_arx_qr(split.train_u, split.train_y, na=na, nb=nb)
    start = max(na, nb - 1)
    tf_pred = arx_teacher_forcing(theta, split.test_u, split.test_y, na=na, nb=nb)
    fr_pred = arx_free_run(theta, split.test_u, split.test_y[:start], na=na, nb=nb)

    checksum = hashlib.sha256(
        json.dumps({"theta": theta, "embargo": embargo}, sort_keys=True).encode("ascii")
    ).hexdigest()
    return {
        "theta": theta,
        "teacher_forcing_rmse": rmse(tf_pred, split.test_y, offset=start),
        "free_run_rmse": rmse(fr_pred, split.test_y, offset=start),
        "checksum_sha256": checksum,
    }


def compute_breakeven_queries(
    c_data: float,
    c_train: float,
    c_inf: float,
    c_ref: float,
) -> float | None:
    """Amortization break-even query count m* (eq:III_7_breakeven)."""
    if c_inf >= c_ref:
        return None
    return (c_data + c_train) / (c_ref - c_inf)
