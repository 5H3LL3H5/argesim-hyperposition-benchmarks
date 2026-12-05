"""Mini-experiment me15: Elementary 1D Fourier Neural Operator (FNO) layer."""

from __future__ import annotations

import argparse
import cmath
import json
import math
import time


def dft_channels(v: list[list[float]]) -> list[list[complex]]:
    """Compute DFT along spatial axis N for tensor of shape (N, d_v)."""
    n = len(v)
    dv = len(v[0])
    out = [[0j] * dv for _ in range(n)]
    for k in range(n):
        for j in range(n):
            e = cmath.exp(-2j * math.pi * k * j / n)
            for c in range(dv):
                out[k][c] += v[j][c] * e
    return out


def idft_channels(v_hat: list[list[complex]]) -> list[list[float]]:
    """Compute inverse DFT along spatial axis N for tensor of shape (N, d_v)."""
    n = len(v_hat)
    dv = len(v_hat[0])
    out = [[0.0] * dv for _ in range(n)]
    for j in range(n):
        for k in range(n):
            e = cmath.exp(2j * math.pi * k * j / n)
            for c in range(dv):
                out[j][c] += (v_hat[k][c] * e / n).real
    return out


def fno_1d_forward(
    a_grid: list[float],
    x_grid: list[float],
    p_mat: list[list[float]],
    w_mat: list[list[float]],
    r_spec: list[list[list[complex]]],
    q_vec: list[float],
    k_max: int,
    use_tanh: bool = False,
) -> list[float]:
    """Pure-Python 1D FNO forward pass: Lifting P -> Spectral Conv R + Local W -> Q."""
    n = len(a_grid)
    dv = len(p_mat)
    # 1. Lifting P: (N, 2) -> (N, dv)
    v0 = [
        [p_mat[c][0] * a_grid[j] + p_mat[c][1] * x_grid[j] for c in range(dv)]
        for j in range(n)
    ]

    # 2. Spectral convolution: DFT -> mode truncation |k| <= k_max -> multiply R_k -> IDFT
    v0_hat = dft_channels(v0)
    z_hat = [[0j] * dv for _ in range(n)]
    for k in range(k_max + 1):
        for c in range(dv):
            acc = 0j
            for d in range(dv):
                acc += r_spec[k][c][d] * v0_hat[k][d]
            z_hat[k][c] = acc
            if 0 < k < n - k:
                # Conjugate symmetry for real-valued output
                z_hat[n - k][c] = acc.conjugate()
    z_spec = idft_channels(z_hat)

    # 3. Local pointwise linear W * v0 + spectral branch + optional activation
    v1 = [[0.0] * dv for _ in range(n)]
    for j in range(n):
        for c in range(dv):
            local_val = sum(w_mat[c][d] * v0[j][d] for d in range(dv))
            val = local_val + z_spec[j][c]
            v1[j][c] = math.tanh(val) if use_tanh else val

    # 4. Projection Q: (N, dv) -> (N,)
    return [sum(q_vec[c] * v1[j][c] for c in range(dv)) for j in range(n)]


def input_field(x: float) -> float:
    return math.sin(x) + 0.5 * math.cos(2.0 * x) + 0.25 * math.sin(3.0 * x)


def exact_helmholtz_field(x: float, alpha: float = 0.25) -> float:
    return (
        math.sin(x) / (1.0 + alpha * 1.0)
        + 0.5 * math.cos(2.0 * x) / (1.0 + alpha * 4.0)
        + 0.25 * math.sin(3.0 * x) / (1.0 + alpha * 9.0)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    alpha = 0.25
    k_max = 4
    # Lifting P: channel 0 = a(x), channel 1 = 0.1*x (coordinate feature)
    p_mat = [[1.0, 0.0], [0.0, 0.1]]
    w_zero = [[0.0, 0.0], [0.0, 0.0]]
    w_local_only = [[1.0, 0.0], [0.0, 0.0]]
    # Mesh-independent spectral weights R[k][c][d] for k = 0..k_max
    r_helmholtz = [
        [[complex(1.0 / (1.0 + alpha * k * k), 0.0), 0j], [0j, 0j]]
        for k in range(k_max + 1)
    ]
    r_zero = [[[0j, 0j], [0j, 0j]] for _ in range(k_max + 1)]
    q_vec = [1.0, 0.0]

    # Evaluate same weights on N=32 and N=64 using smooth periodic coordinate cos(x)
    xs32 = [2.0 * math.pi * j / 32 for j in range(32)]
    pos32 = [math.cos(x) for x in xs32]
    a32 = [input_field(x) for x in xs32]
    u32 = fno_1d_forward(a32, pos32, p_mat, w_zero, r_helmholtz, q_vec, k_max)
    ref32 = [exact_helmholtz_field(x, alpha) for x in xs32]
    err32 = max(abs(u - r) for u, r in zip(u32, ref32))

    xs64 = [2.0 * math.pi * j / 64 for j in range(64)]
    pos64 = [math.cos(x) for x in xs64]
    a64 = [input_field(x) for x in xs64]
    u64 = fno_1d_forward(a64, pos64, p_mat, w_zero, r_helmholtz, q_vec, k_max)
    ref64 = [exact_helmholtz_field(x, alpha) for x in xs64]
    err64 = max(abs(u - r) for u, r in zip(u64, ref64))

    # Discretization-invariance discrepancy between N=64 (subsampled) and N=32
    res_transfer_err = max(abs(u64[2 * j] - u32[j]) for j in range(32))

    # Ablation: pointwise W without spectral branch fails nonlocal smoothing
    u32_local = fno_1d_forward(a32, pos32, p_mat, w_local_only, r_zero, q_vec, k_max)
    ablation_err = max(abs(u - r) for u, r in zip(u32_local, ref32))

    # Nonlinear multi-channel FNO layer check (tanh + W + R coupling)
    w_nl = [[0.2, 0.05], [0.1, 0.3]]
    r_nl = [
        [[complex(0.8 / (1.0 + alpha * k * k), 0.0), 0.05j], [-0.05j, complex(0.4 / (1.0 + k), 0.0)]]
        for k in range(k_max + 1)
    ]
    q_nl = [0.7, 0.3]
    u32_nl = fno_1d_forward(a32, pos32, p_mat, w_nl, r_nl, q_nl, k_max, use_tanh=True)
    u64_nl = fno_1d_forward(a64, pos64, p_mat, w_nl, r_nl, q_nl, k_max, use_tanh=True)
    nl_transfer_err = max(abs(u64_nl[2 * j] - u32_nl[j]) for j in range(32))

    checks = {
        "fno_n32_matches_helmholtz": err32 < 1e-12,
        "fno_n64_matches_helmholtz": err64 < 1e-12,
        "discretization_invariance_linear": res_transfer_err < 1e-12,
        "discretization_invariance_nonlinear_tanh": nl_transfer_err < 1e-12,
        "local_only_ablation_fails": ablation_err > 0.1,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me15_elementary_neural_operator",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "metrics": {
            "fno_n32_helmholtz_err": err32,
            "fno_n64_helmholtz_err": err64,
            "linear_resolution_transfer_err": res_transfer_err,
            "nonlinear_tanh_transfer_err": nl_transfer_err,
            "local_only_ablation_err": ablation_err,
            "parameter_count_r_spec": (k_max + 1) * 2 * 2,
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
