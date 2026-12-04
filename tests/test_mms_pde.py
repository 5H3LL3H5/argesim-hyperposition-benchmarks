"""Method of Manufactured Solutions (MMS) tests for 1D PDEs and C++20 kernels."""

from __future__ import annotations

import concurrent.futures
import math
import shutil
import subprocess
import unittest
from pathlib import Path

from argesim_benchmarks import (
    InitialValueProblem,
    heat_1d_ivp,
    heat_sine_exact,
    heat_sine_initial,
    wave_1d_ivp,
)
from argesim_benchmarks.kernels.build_kernels import (
    CXXFLAGS,
    DEFAULT_OUT_DIR,
    KERNELS_DIR,
)
from argesim_benchmarks.models.cp2_parallel_and_distributed import (
    cp2_task2_lid_driven_cavity,
)
from argesim_benchmarks.solvers import esdirk32, euler, rk4, rk45

HAS_GPP = shutil.which("g++") is not None


def _ensure_kernels_built(names: tuple[str, ...]) -> dict[str, Path]:
    """Compile requested C++20 kernels via build_kernels CXXFLAGS if missing/stale."""
    compiler = shutil.which("g++")
    if not compiler:
        raise RuntimeError("g++ not available")
    DEFAULT_OUT_DIR.mkdir(parents=True, exist_ok=True)
    to_build: list[tuple[str, Path, Path]] = []
    paths: dict[str, Path] = {}
    for name in names:
        src = KERNELS_DIR / f"{name}.cpp"
        exe = DEFAULT_OUT_DIR / name
        paths[name] = exe
        if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime:
            to_build.append((name, src, exe))

    if to_build:
        def _compile(item: tuple[str, Path, Path]) -> None:
            _name, src, exe = item
            proc = subprocess.run(
                [compiler, *CXXFLAGS, str(src), "-o", str(exe)],
                cwd=KERNELS_DIR,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                raise AssertionError(f"compile failed for {src.name}: {proc.stderr}")

        with concurrent.futures.ThreadPoolExecutor(max_workers=len(to_build)) as pool:
            list(pool.map(_compile, to_build))
    return paths


def _parse_kv_lines(stdout: str) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    for line in stdout.strip().splitlines():
        row: dict[str, str] = {}
        for token in line.strip().split():
            if "=" in token:
                key, value = token.split("=", 1)
                row[key] = value
        if row:
            records.append(row)
    return records


class PdeMmsVerificationTests(unittest.TestCase):
    def test_heat_1d_spatial_second_order_exact_mode(self) -> None:
        t_bound = 0.05
        alpha = 0.4
        errors: list[float] = []
        for interior_points in (7, 15, 31):
            y0 = heat_sine_initial(interior_points)
            prob = heat_1d_ivp(y0, t_bound, diffusivity=alpha)
            res = esdirk32(prob, rtol=1e-7, atol=1e-9)
            exact = heat_sine_exact(interior_points, t_bound, diffusivity=alpha)
            max_err = max(abs(a - b) for a, b in zip(res.final_state, exact))
            errors.append(max_err)

        orders = [math.log2(errors[i] / errors[i + 1]) for i in range(len(errors) - 1)]
        for ord_val in orders:
            self.assertGreater(ord_val, 1.9)
            self.assertLess(ord_val, 2.1)

    def test_heat_1d_manufactured_solution_with_source_spatial_order_2(self) -> None:
        # Manufactured solution u(x, t) = exp(-0.5*t)*sin(2*pi*x) + (1+t)*x*(1-x)
        # satisfying homogeneous Dirichlet BCs u(0, t) = u(1, t) = 0.
        alpha = 0.25
        t_bound = 0.2

        def u_exact(x: float, t: float) -> float:
            return math.exp(-0.5 * t) * math.sin(2.0 * math.pi * x) + (1.0 + t) * x * (1.0 - x)

        def source_term(x: float, t: float) -> float:
            u_t = -0.5 * math.exp(-0.5 * t) * math.sin(2.0 * math.pi * x) + x * (1.0 - x)
            u_xx = -4.0 * (math.pi**2) * math.exp(-0.5 * t) * math.sin(2.0 * math.pi * x) - 2.0 * (
                1.0 + t
            )
            return u_t - alpha * u_xx

        errors: list[float] = []
        for n_int in (7, 15, 31):
            dx = 1.0 / (n_int + 1)
            xs = [(i + 1) * dx for i in range(n_int)]
            y0 = tuple(u_exact(x, 0.0) for x in xs)
            coef = alpha / (dx * dx)

            def mms_rhs(t: float, vals: tuple[float, ...], c: float = coef, grid: list[float] = xs) -> tuple[float, ...]:
                padded = (0.0, *vals, 0.0)
                return tuple(
                    c * (padded[i] - 2.0 * padded[i + 1] + padded[i + 2]) + source_term(x, t)
                    for i, x in enumerate(grid)
                )

            prob = InitialValueProblem(mms_rhs, 0.0, y0, t_bound, name="heat-mms", autonomous=False)
            res = esdirk32(prob, rtol=1e-7, atol=1e-9)
            exact_final = [u_exact(x, t_bound) for x in xs]
            max_err = max(abs(a - b) for a, b in zip(res.final_state, exact_final))
            errors.append(max_err)

        orders = [math.log2(errors[i] / errors[i + 1]) for i in range(len(errors) - 1)]
        for ord_val in orders:
            self.assertGreater(ord_val, 1.9)
            self.assertLess(ord_val, 2.1)

    def test_heat_1d_temporal_convergence_orders(self) -> None:
        # Compare temporal discretization error against exact semi-discrete MOL eigenvalue.
        n_int = 15
        dx = 1.0 / (n_int + 1)
        alpha = 0.1
        t_bound = 0.2
        lambda_disc = (4.0 * alpha / (dx * dx)) * (math.sin(0.5 * math.pi * dx) ** 2)
        y0 = heat_sine_initial(n_int)
        mol_exact = tuple(math.exp(-lambda_disc * t_bound) * v for v in y0)
        prob = heat_1d_ivp(y0, t_bound, diffusivity=alpha)

        euler_errs = [
            max(abs(a - b) for a, b in zip(euler(prob, h).final_state, mol_exact))
            for h in (0.01, 0.005, 0.0025)
        ]
        for i in range(2):
            ord_e = math.log2(euler_errs[i] / euler_errs[i + 1])
            self.assertGreater(ord_e, 0.85)
            self.assertLess(ord_e, 1.15)

        esdirk_errs = [
            max(
                abs(a - b)
                for a, b in zip(
                    esdirk32(prob, max_step=h, rtol=1e3, atol=1e3, initial_step=h).final_state,
                    mol_exact,
                )
            )
            for h in (0.05, 0.025, 0.0125)
        ]
        for i in range(2):
            ord_s = math.log2(esdirk_errs[i] / esdirk_errs[i + 1])
            self.assertGreater(ord_s, 2.7)
            self.assertLess(ord_s, 3.3)

    def test_wave_1d_spatial_order_2_and_temporal_order_4(self) -> None:
        # Standing wave u(x, t) = sin(2*pi*x) * cos(2*pi*c*t), c = 0.8
        c_wave = 0.8
        t_bound = 0.25
        errors: list[float] = []
        for n_int in (15, 31, 63):
            dx = 1.0 / (n_int + 1)
            xs = [(i + 1) * dx for i in range(n_int)]
            u0 = tuple(math.sin(2.0 * math.pi * x) for x in xs)
            v0 = (0.0,) * n_int
            prob = wave_1d_ivp(u0, v0, t_bound, wave_speed=c_wave)
            res = rk45(prob, rtol=1e-7, atol=1e-9)
            exact_u = [math.sin(2.0 * math.pi * x) * math.cos(2.0 * math.pi * c_wave * t_bound) for x in xs]
            max_err = max(abs(a - b) for a, b in zip(res.final_state[:n_int], exact_u))
            errors.append(max_err)

        orders = [math.log2(errors[i] / errors[i + 1]) for i in range(len(errors) - 1)]
        for ord_val in orders:
            self.assertGreater(ord_val, 1.9)
            self.assertLess(ord_val, 2.1)

        # Temporal 4th-order RK4 convergence against exact semi-discrete MOL frequency.
        n_int = 15
        dx = 1.0 / (n_int + 1)
        omega_disc = (2.0 * c_wave / dx) * math.sin(math.pi * dx)
        xs = [(i + 1) * dx for i in range(n_int)]
        u0 = tuple(math.sin(2.0 * math.pi * x) for x in xs)
        prob_t = wave_1d_ivp(u0, (0.0,) * n_int, 0.2, wave_speed=c_wave)
        mol_u_exact = [v * math.cos(omega_disc * 0.2) for v in u0]
        rk4_errs = [
            max(abs(a - b) for a, b in zip(rk4(prob_t, h).final_state[:n_int], mol_u_exact))
            for h in (0.02, 0.01, 0.005)
        ]
        for i in range(2):
            ord_t = math.log2(rk4_errs[i] / rk4_errs[i + 1])
            self.assertGreater(ord_t, 3.85)
            self.assertLess(ord_t, 4.15)


@unittest.skipUnless(HAS_GPP, "g++ is required for C++20 kernel parity verification")
class CppKernelMmsParityTests(unittest.TestCase):
    def test_cavity_d2q9_mass_layout_and_python_parity(self) -> None:
        bins = _ensure_kernels_built(("cavity_d2q9",))
        proc = subprocess.run(
            [str(bins["cavity_d2q9"]), "--verify", "--n", "17", "--steps", "60"],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        rows = _parse_kv_lines(proc.stdout)
        self.assertGreaterEqual(len(rows), 3)
        aos_row, soa_row, diff_row = rows[0], rows[1], rows[2]
        self.assertLess(float(diff_row["aos_soa_max_rho_diff"]), 1e-12)
        # C++20 kernel uses Zou-He moving lid (tiny startup density transient < 2e-3).
        self.assertLess(float(aos_row["mass_rel_err"]), 2e-3)
        self.assertLess(float(soa_row["mass_rel_err"]), 2e-3)
        self.assertGreater(float(soa_row["ke"]), 0.0)

        # Verify Python bounce-back LBM shares exact mass conservation & positive flow KE.
        py_res = cp2_task2_lid_driven_cavity(
            nx=17, iterations=60, reynolds=100.0, u0_x=0.1, boundary="bounce-back"
        )
        self.assertLess(abs(py_res.mass_error) / (17 * 17), 1e-11)
        self.assertGreater(py_res.maximum_speed, 0.0)

    def test_gruppen_qss34_poisson_mms_and_order3_vs_order4_parity(self) -> None:
        bins = _ensure_kernels_built(("gruppen_qss34",))
        exe = str(bins["gruppen_qss34"])

        # Self-check validates AoS/SoA parity (<1e-12) and discrete Poisson residual (<1e-10).
        proc = subprocess.run(
            [exe, "--self-check", "--n", "13", "--t-end", "0.05"],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        rows = _parse_kv_lines(proc.stdout)
        q3_diff = next(r["qss3_aos_soa_max_diff"] for r in rows if "qss3_aos_soa_max_diff" in r)
        q4_diff = next(r["qss4_aos_soa_max_diff"] for r in rows if "qss4_aos_soa_max_diff" in r)
        self.assertLess(float(q3_diff), 1e-12)
        self.assertLess(float(q4_diff), 1e-12)

        # Cross-order QSS3 vs QSS4 parity on peak_vorticity at refined quantum.
        out3 = subprocess.run(
            [exe, "--order", "3", "--n", "11", "--quantum", "1e-4", "--t-end", "0.02"],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        out4 = subprocess.run(
            [exe, "--order", "4", "--n", "11", "--quantum", "1e-4", "--t-end", "0.02"],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        r3 = _parse_kv_lines(out3.stdout)[0]
        r4 = _parse_kv_lines(out4.stdout)[0]
        self.assertLess(float(r3["max_poisson_res"]), 1e-10)
        self.assertLess(float(r4["max_poisson_res"]), 1e-10)
        self.assertAlmostEqual(
            float(r3["peak_vorticity"]),
            float(r4["peak_vorticity"]),
            delta=1e-3,
        )
        self.assertLessEqual(int(r4["segments"]), int(r3["segments"]))


if __name__ == "__main__":
    unittest.main()
