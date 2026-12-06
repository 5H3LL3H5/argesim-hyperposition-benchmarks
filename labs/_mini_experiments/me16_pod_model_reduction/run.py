"""Mini-experiment me16: POD model reduction, Eckart-Young & Galerkin ROM."""

from __future__ import annotations

import argparse
import json
import math
import time


def mat_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    rows, inner, cols = len(a), len(b), len(b[0])
    out = [[0.0] * cols for _ in range(rows)]
    for i in range(rows):
        for k in range(inner):
            aik = a[i][k]
            if aik == 0.0:
                continue
            for j in range(cols):
                out[i][j] += aik * b[k][j]
    return out


def transpose(a: list[list[float]]) -> list[list[float]]:
    rows, cols = len(a), len(a[0])
    return [[a[r][c] for r in range(rows)] for c in range(cols)]


def solve_linear_system(mat: list[list[float]], rhs: list[float]) -> list[float]:
    n = len(rhs)
    aug = [mat[i][:] + [rhs[i]] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[piv] = aug[piv], aug[col]
        div = aug[col][col]
        for j in range(col, n + 1):
            aug[col][j] /= div
        for r in range(n):
            if r != col and aug[r][col] != 0.0:
                fac = aug[r][col]
                for j in range(col, n + 1):
                    aug[r][j] -= fac * aug[col][j]
    return [aug[i][n] for i in range(n)]


def jacobi_symmetric_eig(a_in: list[list[float]], max_sweeps: int = 25) -> tuple[list[float], list[list[float]]]:
    """Full-sweep cyclic Jacobi eigensolver returning eigenvalues (desc) & eigenvectors."""
    n = len(a_in)
    a = [row[:] for row in a_in]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]

    for _ in range(max_sweeps):
        max_off = 0.0
        for p in range(n):
            for q in range(p + 1, n):
                apq = a[p][q]
                if abs(apq) <= 1e-15:
                    continue
                max_off = max(max_off, abs(apq))
                app, aqq = a[p][p], a[q][q]
                tau = (aqq - app) / (2.0 * apq)
                t = (1.0 / (abs(tau) + math.sqrt(1.0 + tau * tau))) * (1.0 if tau >= 0 else -1.0)
                c = 1.0 / math.sqrt(1.0 + t * t)
                s = t * c

                a[p][p] = app - t * apq
                a[q][q] = aqq + t * apq
                a[p][q] = 0.0
                a[q][p] = 0.0
                for r in range(n):
                    if r != p and r != q:
                        arp, arq = a[r][p], a[r][q]
                        a[r][p] = c * arp - s * arq
                        a[p][r] = a[r][p]
                        a[r][q] = s * arp + c * arq
                        a[q][r] = a[r][q]
                for r in range(n):
                    vrp, vrq = v[r][p], v[r][q]
                    v[r][p] = c * vrp - s * vrq
                    v[r][q] = s * vrp + c * vrq
        if max_off < 1e-14:
            break

    pairs = sorted(
        [(max(0.0, a[i][i]), [v[r][i] for r in range(n)]) for i in range(n)],
        key=lambda item: item[0],
        reverse=True,
    )
    evals = [p[0] for p in pairs]
    evecs = [[pairs[col][1][row] for col in range(n)] for row in range(n)]
    return evals, evecs


def integrate_linear_crank_nicolson(
    l_mat: list[list[float]], u0: list[float], dt: float, steps: int, snap_every: int = 5
) -> tuple[list[float], list[list[float]]]:
    n = len(u0)
    lhs = [
        [(1.0 if i == j else 0.0) - 0.5 * dt * l_mat[i][j] for j in range(n)]
        for i in range(n)
    ]
    rhs_mat = [
        [(1.0 if i == j else 0.0) + 0.5 * dt * l_mat[i][j] for j in range(n)]
        for i in range(n)
    ]
    u = u0[:]
    snaps = [u[:]]
    for step in range(1, steps + 1):
        b = [sum(rhs_mat[i][j] * u[j] for j in range(n)) for i in range(n)]
        u = solve_linear_system(lhs, b)
        if step % snap_every == 0:
            snaps.append(u[:])
    return u, snaps


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    nx = 24
    dx = 1.0 / (nx + 1)
    xs = [(i + 1) * dx for i in range(nx)]
    l_full = [[0.0] * nx for _ in range(nx)]
    inv_dx2 = 1.0 / (dx * dx)
    for i in range(nx):
        l_full[i][i] = -2.0 * inv_dx2
        if i > 0:
            l_full[i][i - 1] = inv_dx2
        if i + 1 < nx:
            l_full[i][i + 1] = inv_dx2

    u0 = [
        math.sin(math.pi * x) + 0.4 * math.sin(2.0 * math.pi * x) + 0.15 * math.sin(3.0 * math.pi * x)
        for x in xs
    ]
    dt = 0.002
    steps = 100  # T = 0.2 s
    u_fom_end, snaps = integrate_linear_crank_nicolson(l_full, u0, dt, steps, snap_every=5)
    # X has shape (nx, nt)
    x_mat = transpose(snaps)
    c_mat = mat_mul(x_mat, transpose(x_mat))
    evals, phi_full = jacobi_symmetric_eig(c_mat)

    # Check orthonormality ||Phi^T Phi - I||_F
    phi_t_phi = mat_mul(transpose(phi_full), phi_full)
    ortho_err = math.sqrt(
        sum(
            (phi_t_phi[i][j] - (1.0 if i == j else 0.0)) ** 2
            for i in range(nx)
            for j in range(nx)
        )
    )

    total_energy = sum(evals)
    ric = {
        f"r={r}": sum(evals[:r]) / total_energy for r in (1, 2, 3, 4)
    }

    # Verify Eckart-Young for r in {1, 2, 3}
    ey_errors = {}
    for r in (1, 2, 3):
        phi_r = [[phi_full[i][j] for j in range(r)] for i in range(nx)]
        proj = mat_mul(phi_r, mat_mul(transpose(phi_r), x_mat))
        frob_sq = sum(
            (x_mat[i][c] - proj[i][c]) ** 2
            for i in range(nx)
            for c in range(len(x_mat[0]))
        )
        tail_sum = sum(evals[r:])
        ey_errors[f"r={r}"] = abs(frob_sq - tail_sum)

    # Build r=3 Galerkin ROM: da/dt = (Phi_3^T L Phi_3) a
    r_rom = 3
    phi_3 = [[phi_full[i][j] for j in range(r_rom)] for i in range(nx)]
    l_rom = mat_mul(transpose(phi_3), mat_mul(l_full, phi_3))
    a0 = [sum(phi_3[i][k] * u0[i] for i in range(nx)) for k in range(r_rom)]
    a_end, _ = integrate_linear_crank_nicolson(l_rom, a0, dt, steps, snap_every=50)
    u_rom_end = [sum(phi_3[i][k] * a_end[k] for k in range(r_rom)) for i in range(nx)]
    rom_vs_fom_err = max(abs(a - b) for a, b in zip(u_rom_end, u_fom_end))

    checks = {
        "basis_orthonormal": ortho_err < 1e-12,
        "eckart_young_exact": max(ey_errors.values()) < 1e-10,
        "rank1_misses_energy": ric["r=1"] < 0.99,
        "rank3_captures_all_energy": ric["r=3"] > 0.999999 and evals[3] < 1e-10,
        "galerkin_rom_matches_fom": rom_vs_fom_err < 1e-11,
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me16_pod_model_reduction",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "metrics": {
            "top_5_eigenvalues": evals[:5],
            "orthonormality_err": ortho_err,
            "ric": ric,
            "eckart_young_abs_errors": ey_errors,
            "rom_r3_vs_fom_max_err": rom_vs_fom_err,
        },
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
