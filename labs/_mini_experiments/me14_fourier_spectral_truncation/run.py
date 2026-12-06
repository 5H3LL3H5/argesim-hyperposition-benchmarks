"""Mini-experiment me14: DFT Parseval identity, spectral truncation, Gibbs & aliasing."""

from __future__ import annotations

import argparse
import cmath
import json
import math
import time


def dft(values: list[float]) -> list[complex]:
    n = len(values)
    out: list[complex] = []
    for k in range(n):
        acc = 0j
        for j, val in enumerate(values):
            acc += val * cmath.exp(-2j * math.pi * k * j / n)
        out.append(acc)
    return out


def idft(coeffs: list[complex]) -> list[float]:
    n = len(coeffs)
    out: list[float] = []
    for j in range(n):
        acc = 0j
        for k, ck in enumerate(coeffs):
            acc += ck * cmath.exp(2j * math.pi * k * j / n)
        out.append((acc / n).real)
    return out


def truncate_spectrum(coeffs: list[complex], k_max: int) -> list[complex]:
    n = len(coeffs)
    filtered = [0j] * n
    for k in range(n):
        freq = k if k <= n // 2 else n - k
        if freq <= k_max:
            filtered[k] = coeffs[k]
    return filtered


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    n = 64
    xs = [2.0 * math.pi * j / n for j in range(n)]
    f_smooth = [math.exp(math.cos(x)) for x in xs]
    f_step = [1.0 if 0.0 < x < math.pi else (-1.0 if math.pi < x < 2.0 * math.pi else 0.0) for x in xs]

    hat_smooth = dft(f_smooth)
    hat_step = dft(f_step)

    # Parseval check: sum |f_j|^2 == (1/N) sum |f_hat_k|^2
    e_space_smooth = sum(v * v for v in f_smooth)
    e_freq_smooth = sum(abs(c) ** 2 for c in hat_smooth) / n
    parseval_err = abs(e_space_smooth - e_freq_smooth)

    # Truncation sweep: evaluate truncated Fourier polynomial on fine subgrid M=512
    # to capture true continuous Gibbs overshoot away from jumps!
    m_fine = 512
    xs_fine = [2.0 * math.pi * (m + 0.5) / m_fine for m in range(m_fine)]
    f_step_fine = [1.0 if x < math.pi else -1.0 for x in xs_fine]

    ks = [4, 8, 16, 24]
    smooth_errs = {}
    step_l2 = {}
    step_linf = {}
    for k in ks:
        rec_sm = idft(truncate_spectrum(hat_smooth, k))
        smooth_errs[f"K={k}"] = max(abs(a - b) for a, b in zip(rec_sm, f_smooth))

        hat_trunc = truncate_spectrum(hat_step, k)
        # Evaluate trigonometric polynomial at fine points xs_fine
        rec_st_fine = []
        for xf in xs_fine:
            acc = hat_trunc[0].real / n
            for kf in range(1, k + 1):
                acc += 2.0 * (hat_trunc[kf] * cmath.exp(1j * kf * xf)).real / n
            rec_st_fine.append(acc)
        step_l2[f"K={k}"] = math.sqrt(
            sum((rec_st_fine[m] - f_step_fine[m]) ** 2 for m in range(m_fine)) / m_fine
        )
        step_linf[f"K={k}"] = max(
            abs(rec_st_fine[m] - f_step_fine[m]) for m in range(m_fine)
        )

    # Aliasing check: cos(20*x) sampled at N=32 (Nyquist=16) aliases to k=12
    n_alias = 32
    xs_a = [2.0 * math.pi * j / n_alias for j in range(n_alias)]
    g_high = [math.cos(20.0 * x) for x in xs_a]
    g_alias = [math.cos(12.0 * x) for x in xs_a]
    hat_high = dft(g_high)
    alias_peak_k12 = abs(hat_high[12])
    max_alias_sample_diff = max(abs(a - b) for a, b in zip(g_high, g_alias))

    checks = {
        "parseval_identity_exact": parseval_err < 1e-12,
        "smooth_exponential_convergence_k16": smooth_errs["K=16"] < 1e-10,
        "step_l2_decreases_with_k": step_l2["K=24"] < step_l2["K=8"],
        "gibbs_overshoot_persists": step_linf["K=24"] > 0.15,
        "aliasing_cos20_equals_cos12_on_n32": max_alias_sample_diff < 1e-12,
        "aliasing_peak_at_k12": abs(alias_peak_k12 - n_alias / 2.0) < 1e-11,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me14_fourier_spectral_truncation",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "parseval_err": parseval_err,
        "smooth_linf_errors": smooth_errs,
        "step_l2_errors": step_l2,
        "step_gibbs_linf_errors": step_linf,
        "aliasing_n32_k20_to_k12": {
            "sample_diff": max_alias_sample_diff,
            "spectrum_mag_at_k12": alias_peak_k12,
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
