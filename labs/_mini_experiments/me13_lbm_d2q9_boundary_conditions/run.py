"""Mini-experiment me13: D2Q9 Lattice-Boltzmann boundary conditions."""

from __future__ import annotations

import argparse
import json
import math
import time

# D2Q9 lattice vectors: 0=(0,0), 1=(1,0), 2=(0,1), 3=(-1,0), 4=(0,-1),
# 5=(1,1), 6=(-1,1), 7=(-1,-1), 8=(1,-1)
CX = (0, 1, 0, -1, 0, 1, -1, -1, 1)
CY = (0, 0, 1, 0, -1, 1, 1, -1, -1)
W = (
    4.0 / 9.0,
    1.0 / 9.0,
    1.0 / 9.0,
    1.0 / 9.0,
    1.0 / 9.0,
    1.0 / 36.0,
    1.0 / 36.0,
    1.0 / 36.0,
    1.0 / 36.0,
)
OPP = (0, 3, 4, 1, 2, 7, 8, 5, 6)
MIRROR_Y = (0, 1, 4, 3, 2, 8, 7, 6, 5)


def feq(rho: float, ux: float, uy: float) -> list[float]:
    u2 = ux * ux + uy * uy
    out = [0.0] * 9
    for i in range(9):
        cu = CX[i] * ux + CY[i] * uy
        out[i] = W[i] * rho * (1.0 + 3.0 * cu + 4.5 * cu * cu - 1.5 * u2)
    return out


def run_poiseuille(bc_mode: str, nx: int = 8, ny: int = 17, steps: int = 800) -> dict[str, object]:
    tau = 0.8
    omega = 1.0 / tau
    gx = 1.0e-5
    rho0 = 1.0
    nu = (tau - 0.5) / 3.0

    # Grid f[y][x][i]
    f = [[feq(rho0, 0.0, 0.0) for _ in range(nx)] for _ in range(ny)]
    m0 = sum(sum(cell) for y in range(1, ny - 1) for cell in f[y])

    for _ in range(steps):
        f_post = [[list(f[y][x]) for x in range(nx)] for y in range(ny)]
        for y in range(1, ny - 1):
            for x in range(nx):
                cell = f[y][x]
                rho = sum(cell)
                jx = sum(cell[i] * CX[i] for i in range(9))
                jy = sum(cell[i] * CY[i] for i in range(9))
                ux = (jx + 0.5 * rho * gx) / rho
                uy = jy / rho
                eq = feq(rho, ux, uy)
                u2 = ux * ux + uy * uy
                for i in range(9):
                    cu = CX[i] * ux + CY[i] * uy
                    # Guo body force term
                    fi = (
                        (1.0 - 0.5 * omega)
                        * W[i]
                        * rho
                        * (3.0 * (CX[i] - ux) + 9.0 * cu * CX[i])
                        * gx
                    )
                    _ = u2
                    f_post[y][x][i] = cell[i] - omega * (cell[i] - eq[i]) + fi

        f_next = [[[0.0] * 9 for _ in range(nx)] for _ in range(ny)]
        for y in range(1, ny - 1):
            for x in range(nx):
                for i in range(9):
                    xn = (x + CX[i]) % nx
                    yn = y + CY[i]
                    if 1 <= yn <= ny - 2:
                        f_next[yn][xn][i] = f_post[y][x][i]
                    else:
                        if bc_mode == "halfway_bounce_back":
                            f_next[y][x][OPP[i]] = f_post[y][x][i]
                        elif bc_mode == "free_slip":
                            f_next[y][xn][MIRROR_Y[i]] = f_post[y][x][i]
        f = f_next

    m_end = sum(sum(cell) for y in range(1, ny - 1) for cell in f[y])
    ux_profile = []
    exact_profile = []
    for y in range(1, ny - 1):
        cell = f[y][0]
        rho = sum(cell)
        jx = sum(cell[i] * CX[i] for i in range(9))
        ux_profile.append((jx + 0.5 * rho * gx) / rho)
        exact_profile.append((gx / (2.0 * nu)) * (y - 0.5) * ((ny - 1.5) - y))

    num = math.sqrt(sum((a - b) ** 2 for a, b in zip(ux_profile, exact_profile)))
    den = math.sqrt(sum(b * b for b in exact_profile))
    return {
        "mass_rel_err": abs(m_end - m0) / m0,
        "rel_l2_err": num / den,
        "u_center": ux_profile[(ny - 2) // 2],
        "u_exact_center": exact_profile[(ny - 2) // 2],
        "u_wall_adjacent": ux_profile[0],
        "symmetry_err": max(
            abs(ux_profile[k] - ux_profile[-1 - k]) for k in range(len(ux_profile))
        ),
        "mach_max": max(abs(u) for u in ux_profile) * math.sqrt(3.0),
    }


def check_zou_he_west_inlet(ux_target: float = 0.05, uy_target: float = 0.0) -> dict[str, float]:
    """Verify Zou-He velocity BC moment conservation on a single west boundary node."""
    # Start with known incoming distributions from fluid (0, 2, 3, 4, 6, 7) from eq(1.0, ux, uy)
    f = feq(1.0, ux_target, uy_target)
    # Perturb unknown (1, 5, 8) to zero before applying Zou-He reconstruction
    f[1] = 0.0
    f[5] = 0.0
    f[8] = 0.0
    rho = (f[0] + f[2] + f[4] + 2.0 * (f[3] + f[6] + f[7])) / (1.0 - ux_target)
    f[1] = f[3] + (2.0 / 3.0) * rho * ux_target
    f[5] = f[7] - 0.5 * (f[2] - f[4]) + (1.0 / 6.0) * rho * ux_target + 0.5 * rho * uy_target
    f[8] = f[6] + 0.5 * (f[2] - f[4]) + (1.0 / 6.0) * rho * ux_target - 0.5 * rho * uy_target

    rho_out = sum(f)
    ux_out = sum(f[i] * CX[i] for i in range(9)) / rho_out
    uy_out = sum(f[i] * CY[i] for i in range(9)) / rho_out
    return {
        "rho_err": abs(rho_out - 1.0),
        "ux_err": abs(ux_out - ux_target),
        "uy_err": abs(uy_out - uy_target),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    hbb = run_poiseuille("halfway_bounce_back", nx=3, ny=17, steps=1500)
    slip = run_poiseuille("free_slip", nx=3, ny=17, steps=400)
    zou_he = check_zou_he_west_inlet()

    checks = {
        "hbb_mass_conserved": float(hbb["mass_rel_err"]) < 1e-12,
        "hbb_poiseuille_profile_accurate": float(hbb["rel_l2_err"]) < 0.005,
        "hbb_symmetric_channel": float(hbb["symmetry_err"]) < 1e-13,
        "hbb_low_mach_incompressible": float(hbb["mach_max"]) < 0.05,
        "free_slip_fails_poiseuille": float(slip["rel_l2_err"]) > 0.5,
        "zou_he_exact_moments": (
            zou_he["rho_err"] < 1e-14
            and zou_he["ux_err"] < 1e-14
            and zou_he["uy_err"] < 1e-14
        ),
    }
    passed = all(checks.values())
    elapsed_s = time.perf_counter() - t0

    report = {
        "mini_experiment_id": "me13_lbm_d2q9_boundary_conditions",
        "seed": args.seed,
        "rng_used": False,
        "status": "PASS" if passed else "FAIL",
        "elapsed_s": round(elapsed_s, 6),
        "halfway_bounce_back": hbb,
        "free_slip_contrast": slip,
        "zou_he_inlet_check": zou_he,
        "checks": checks,
    }
    print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
