"""Generate all 12 reproducible Band II figures (Solvertechnik) in PDF and SVG."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib.patches import FancyBboxPatch

matplotlib.use("Agg")

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from argesim_benchmarks.ivp import InitialValueProblem  # noqa: E402
from argesim_benchmarks.models.c19_groundwater import (  # noqa: E402
    C19Parameters,
    c19_rhs,
)
from argesim_benchmarks.models.cp2_parallel_and_distributed import (  # noqa: E402
    CP2_LBM_VELOCITIES,
    CP2_LBM_WEIGHTS,
    cp2_task2_lid_driven_cavity,
)
from argesim_benchmarks.solvers import (  # noqa: E402
    brentq,
    cqss1,
    liqss1,
    liqss_bdf,
    mliqss1,
    qss1,
    qss2,
    qss3,
    qss4,
    rk23,
    rk45,
    solve_rattle_pendulum,
)
from book.figures.style import (  # noqa: E402
    COLOR_CYCLE,
    PALETTE,
    format_de_axis,
    format_de_number,
    label_panels,
    make_figure,
    save_figure,
)
from nsa_devs import (  # noqa: E402
    ConservativePdesEngine,
    HyperTime,
    InitialPdesEvent,
    LogicalProcessSpec,
    PdesModel,
    TimeWarpPdesEngine,
    run_sequential_pdes,
)

OUT_DIR = Path(__file__).resolve().parent
DATA_M3 = (
    REPO_ROOT
    / "docs"
    / "quality"
    / "grand_revision"
    / "traceability"
    / "data"
    / "m3_perf_scaling_study.json"
)
QSS_DATA_DIR = REPO_ROOT / "docs" / "lehrbuch" / "gesamtausgabe" / "daten"


def _draw_box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str,
    facecolor: str,
    edgecolor: str,
) -> None:
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=1.3,
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2.0,
        y + h * 0.65,
        title,
        ha="center",
        va="center",
        fontsize=7.7,
        fontweight="bold",
        color=PALETTE["navy"],
    )
    ax.text(
        x + w / 2.0,
        y + h * 0.28,
        subtitle,
        ha="center",
        va="center",
        fontsize=6.6,
        color=PALETTE["ink"],
    )


def _panel_title(ax, label: str, title: str) -> None:
    """Set panel label and title cleanly without cross-subplot collision."""
    ax.set_title(title, loc="left", x=0.07, pad=8, fontsize=9.0)
    label_panels([ax], label, x=0.0, y=1.03, ha="left", fontsize=10.0)


def fig_01_software_architecture(out_dir: Path) -> tuple[float, float]:
    """II.1: Model-Solver decoupling and stateless vs stateful RHS contracts."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    # Panel A: Separation of concerns architecture diagram
    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.axis("off")
    _panel_title(ax_a, "A", "Modell-Solver-Architektur")

    _draw_box(
        ax_a,
        0.02,
        0.62,
        0.43,
        0.27,
        "Modellvertrag (IVP)",
        "t0, y0, t_bound\nrhs(t, y) (zustandslos)",
        "#EAF2F8",
        PALETTE["blue"],
    )
    _draw_box(
        ax_a,
        0.55,
        0.62,
        0.43,
        0.27,
        "Ereignis-Protokoll",
        "HybridMode, StateEvent\nGuard g(t, y), Reset R(y)",
        "#EBF5F3",
        PALETTE["green"],
    )
    _draw_box(
        ax_a,
        0.02,
        0.14,
        0.43,
        0.27,
        "Solver-Kern (stdlib)",
        "euler, rk4, rk23, rk45\nesdirk32, qss1..4, liqss",
        "#FDF6E7",
        PALETTE["amber"],
    )
    _draw_box(
        ax_a,
        0.55,
        0.14,
        0.43,
        0.27,
        "Experiment & Manifest",
        "Seed, JSON-Manifest\nSHA-256, Konvergenztest",
        "#F4EEF7",
        PALETTE["purple"],
    )

    arrow_kw = {
        "arrowstyle": "-|>",
        "lw": 1.3,
        "color": PALETTE["slate"],
        "shrinkA": 2,
        "shrinkB": 2,
    }
    ax_a.annotate("", xy=(0.235, 0.43), xytext=(0.235, 0.60), arrowprops=arrow_kw)
    ax_a.annotate("", xy=(0.54, 0.27), xytext=(0.46, 0.27), arrowprops=arrow_kw)
    ax_a.annotate("", xy=(0.54, 0.75), xytext=(0.46, 0.75), arrowprops=arrow_kw)
    ax_a.annotate("", xy=(0.765, 0.43), xytext=(0.765, 0.60), arrowprops=arrow_kw)
    ax_a.text(
        0.50,
        0.50,
        "reine Wertsemantik (keine globalen Seiteneffekte)",
        ha="center",
        va="center",
        fontsize=7.3,
        style="italic",
        color=PALETTE["slate"],
    )

    # Panel B: Quantitative stateless vs stateful RHS bug on rejected RK45 steps
    def stateless_rhs(_t: float, y: tuple[float, ...]) -> tuple[float, float]:
        return (y[1], -y[0])

    mutated_counter = {"n": 0}

    def stateful_bug_rhs(_t: float, y: tuple[float, ...]) -> tuple[float, float]:
        # Typical bug: hidden drift accumulated on every stage/rejected trial call.
        mutated_counter["n"] += 1
        drift = 0.0025 * mutated_counter["n"]
        return (y[1], -y[0] - drift * y[1])

    prob_ok = InitialValueProblem(stateless_rhs, 0.0, (1.0, 0.0), 10.0)
    prob_bad = InitialValueProblem(stateful_bug_rhs, 0.0, (1.0, 0.0), 10.0)
    res_ok = rk45(prob_ok, rtol=1e-6, atol=1e-9)
    res_bad = rk45(prob_bad, rtol=1e-6, atol=1e-9)

    t_fine = np.linspace(0.0, 10.0, 400)
    ax_b.plot(
        t_fine,
        np.cos(t_fine),
        ":",
        color=PALETTE["slate"],
        lw=1.3,
        label="Exakt cos(t)",
    )
    ax_b.plot(
        res_ok.times,
        [s[0] for s in res_ok.states],
        color=PALETTE["blue"],
        label=f"Zustandslose RHS ({res_ok.stats.rhs_evaluations} Ausw.)",
    )
    ax_b.plot(
        res_bad.times,
        [s[0] for s in res_bad.states],
        "--",
        color=PALETTE["orange"],
        label=f"Zustandsbehaftete RHS ({res_bad.stats.rhs_evaluations} Ausw.)",
    )
    _panel_title(ax_b, "B", "Vertragsbruch (Zustandsmutation)")
    ax_b.set_xlabel("Zeit t [s]")
    ax_b.set_ylabel("Auslenkung y [1]")
    ax_b.set_ylim(-1.18, 1.35)
    format_de_axis(ax_b)
    ax_b.legend(loc="upper right", fontsize=7.4)

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_01_software_architecture",
        out_dir,
        title="Softwarearchitektur und RHS-Vertrag",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_02_adaptive_fsal_dense(out_dir: Path) -> tuple[float, float]:
    """II.2: FSAL reuse, step rejections, and cubic Hermite dense output."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    # Sharp transient pulse to trigger step rejections and adaptation
    def pulse_rhs(t: float, y: tuple[float, ...]) -> tuple[float, float]:
        # Damped oscillator forced by narrow Gaussian pulse centered at t=3.0
        force = 18.0 * math.exp(-((t - 3.0) / 0.16) ** 2)
        return (y[1], -4.0 * y[0] - 0.5 * y[1] + force)

    prob = InitialValueProblem(pulse_rhs, 0.0, (0.2, 0.0), 6.0)
    res23 = rk23(prob, initial_step=0.45, rtol=1e-4, atol=1e-7)
    res45 = rk45(prob, initial_step=0.45, rtol=1e-5, atol=1e-8)

    t23 = np.asarray(res23.times[:-1])
    h23 = np.diff(res23.times)
    t45 = np.asarray(res45.times[:-1])
    h45 = np.diff(res45.times)

    ax_a.semilogy(
        t23,
        h23,
        "o-",
        ms=3.2,
        color=PALETTE["blue"],
        label=(
            f"RK23 FSAL: {res23.stats.accepted_steps} ann., "
            f"{res23.stats.rejected_steps} abg., {res23.stats.rhs_evaluations} RHS"
        ),
    )
    ax_a.semilogy(
        t45,
        h45,
        "s--",
        ms=3.2,
        color=PALETTE["orange"],
        label=(
            f"RK45 FSAL: {res45.stats.accepted_steps} ann., "
            f"{res45.stats.rejected_steps} abg., {res45.stats.rhs_evaluations} RHS"
        ),
    )
    ax_a.axvline(3.0, color=PALETTE["slate"], ls=":", lw=1.0)
    ax_a.text(3.08, 1.5e-2, "Puls bei t = 3 s", fontsize=7.6, color=PALETTE["slate"])
    _panel_title(ax_a, "A", "Schrittadaption und FSAL")
    ax_a.set_xlabel("Schrittbeginn t [s]")
    ax_a.set_ylabel("Schrittweite h [s]")
    format_de_axis(ax_a, axis="x")
    ax_a.legend(loc="lower right", fontsize=7.2)

    # Panel B: Cubic Hermite dense output vs linear interpolation on coarse step
    def osc_rhs(_t: float, y: tuple[float, ...]) -> tuple[float, float]:
        return (y[1], -y[0])

    # Single wide interval [0, h_step] with exact derivatives at endpoints
    h_step = 1.2
    t0, t1 = 0.0, h_step
    y0, dy0 = math.cos(t0), -math.sin(t0)
    y1, dy1 = math.cos(t1), -math.sin(t1)
    tau = np.linspace(0.0, 1.0, 121)
    t_grid = t0 + tau * h_step
    exact = np.cos(t_grid)
    linear = (1.0 - tau) * y0 + tau * y1
    h00 = 2 * tau**3 - 3 * tau**2 + 1
    h10 = tau**3 - 2 * tau**2 + tau
    h01 = -2 * tau**3 + 3 * tau**2
    h11 = tau**3 - tau**2
    hermite = h00 * y0 + h10 * h_step * dy0 + h01 * y1 + h11 * h_step * dy1

    err_lin = np.abs(linear - exact)
    err_her = np.abs(hermite - exact)
    ax_b.plot(
        t_grid,
        err_lin * 1e2,
        "--",
        color=PALETTE["orange"],
        label="Lineare Interpolation (O(h\u00b2))",
    )
    ax_b.plot(
        t_grid,
        err_her * 1e2,
        "-",
        color=PALETTE["green"],
        label="Kubische Hermite-Ausgabe (O(h\u2074))",
    )
    _panel_title(ax_b, "B", "Dichte Ausgabe (h = 1,2 s)")
    ax_b.set_xlabel("Zeit im Schritt t [s]")
    ax_b.set_ylabel("Interpolationsfehler [\u00d710\u207b\u00b2]")
    format_de_axis(ax_b)
    ax_b.legend(loc="upper center", fontsize=7.6)

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_02_adaptive_fsal_dense",
        out_dir,
        title="Adaptive Integration, FSAL und dichte Ausgabe",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_03_implicit_newton_jacobian(out_dir: Path) -> tuple[float, float]:
    """II.3: Modified Newton defect convergence & banded Jacobian sparsity."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    # Panel A: Full vs Simplified (Frozen) Newton on stiff implicit Euler stage
    # G(z) = z - y0 - h * f(z) = 0, with f(z) = -100 * (z - cos(t)) - z^3
    y0 = 1.25
    h = 0.25
    rhs_target = math.cos(h)

    def g_func(z: float) -> float:
        return z - y0 - h * (-100.0 * (z - rhs_target) - z**3)

    def g_prime(z: float) -> float:
        return 1.0 - h * (-100.0 - 3.0 * z**2)

    # Full Newton
    z = y0
    full_errs = []
    for _ in range(7):
        val = g_func(z)
        full_errs.append(max(abs(val), 1e-16))
        z -= val / g_prime(z)

    # Modified (frozen Jacobian at z0) Newton
    z = y0
    j0 = g_prime(y0)
    mod_errs = []
    for _ in range(7):
        val = g_func(z)
        mod_errs.append(max(abs(val), 1e-16))
        z -= val / j0

    # Frozen Jacobian with stale factor (0.75 * j0) illustrating slower linear rate
    z = y0
    j_stale = 0.72 * j0
    stale_errs = []
    for _ in range(7):
        val = g_func(z)
        stale_errs.append(max(abs(val), 1e-16))
        z -= val / j_stale

    iters = np.arange(len(full_errs))
    ax_a.semilogy(
        iters,
        full_errs,
        "o-",
        color=PALETTE["blue"],
        label="Volles Newton (quadratisch)",
    )
    ax_a.semilogy(
        iters,
        mod_errs,
        "s--",
        color=PALETTE["green"],
        label="Vereinfachtes Newton J(z\u2080) (1 LU)",
    )
    ax_a.semilogy(
        iters,
        stale_errs,
        "^:",
        color=PALETTE["orange"],
        label="Gealterte Jacobi-Faktorisierung",
    )
    _panel_title(ax_a, "A", "Defektkonvergenz (Newton)")
    ax_a.set_xlabel("Newton-Iteration k [1]")
    ax_a.set_ylabel("Defektnorm |G(z\u207d\u1d4f\u207e)| [1]")
    ax_a.set_xticks(iters)
    format_de_axis(ax_a, axis="x")
    ax_a.legend(loc="lower left", fontsize=7.4)

    # Panel B: Actual Jacobian sparsity pattern of C19R 2D MOL (nx=7, ny=5 -> N=35)
    nx, ny = 7, 5
    rhs_c19 = c19_rhs(C19Parameters(), nx=nx, ny=ny, dx=5.0, dy=5.0)
    n_tot = nx * ny
    base_state = np.linspace(0.2, 1.0, n_tot)
    f0 = np.asarray(rhs_c19(0.0, base_state))
    jac = np.zeros((n_tot, n_tot), dtype=float)
    eps = 1e-6
    for j in range(n_tot):
        pert = base_state.copy()
        pert[j] += eps
        jac[:, j] = (np.asarray(rhs_c19(0.0, pert)) - f0) / eps

    nz_r, nz_c = np.nonzero(np.abs(jac) > 1e-14)
    ax_b.scatter(nz_c, nz_r, s=11, color=PALETTE["blue"], marker="s", label="Nichtnull")
    ax_b.set_xlim(-0.5, n_tot - 0.5)
    ax_b.set_ylim(n_tot - 0.5, -0.5)
    ax_b.set_aspect("equal")
    nnz = len(nz_r)
    fill_pct = 100.0 * nnz / (n_tot * n_tot)
    _panel_title(
        ax_b,
        "B",
        f"Jacobi-Sparsity ({n_tot}\u00d7{n_tot}, {format_de_number(fill_pct, 3)} %)",
    )
    ax_b.set_xlabel("Spaltenindex j [1]")
    ax_b.set_ylabel("Zeilenindex i [1]")
    format_de_axis(ax_b)

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_03_implicit_newton_jacobian",
        out_dir,
        title="Implizite Newton-Konvergenz und Jacobi-Struktur",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def _baumgarte_pendulum(
    h: float, t_end: float, alpha: float, beta: float, *, q0=(1.0, 0.0), v0=(0.0, 0.0)
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Index-1 reduction + Baumgarte stabilization with RK4."""
    g = 9.81
    length = 1.0

    def rhs(_t: float, state: np.ndarray) -> np.ndarray:
        x, y, vx, vy = state
        r2 = x * x + y * y
        c_pos = 0.5 * (r2 - length * length)
        c_vel = x * vx + y * vy
        v2 = vx * vx + vy * vy
        lam = (v2 - g * y + 2.0 * alpha * c_vel + beta * beta * c_pos) / r2
        return np.array([vx, vy, -lam * x, -g - lam * y], dtype=float)

    n_steps = int(round(t_end / h))
    ts = np.linspace(0.0, n_steps * h, n_steps + 1)
    y_curr = np.array([q0[0], q0[1], v0[0], v0[1]], dtype=float)
    states = np.zeros((n_steps + 1, 4), dtype=float)
    states[0] = y_curr
    for k in range(n_steps):
        k1 = rhs(ts[k], y_curr)
        k2 = rhs(ts[k] + 0.5 * h, y_curr + 0.5 * h * k1)
        k3 = rhs(ts[k] + 0.5 * h, y_curr + 0.5 * h * k2)
        k4 = rhs(ts[k] + h, y_curr + h * k3)
        y_curr = y_curr + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        states[k + 1] = y_curr

    pos_drift = np.abs(0.5 * (states[:, 0] ** 2 + states[:, 1] ** 2 - length**2))
    vel_drift = np.abs(states[:, 0] * states[:, 2] + states[:, 1] * states[:, 3])
    energy = 0.5 * (states[:, 2] ** 2 + states[:, 3] ** 2) + g * states[:, 1]
    return ts, pos_drift, vel_drift, energy - energy[0]


def fig_04_dae_init_baumgarte(out_dir: Path) -> tuple[float, float]:
    """II.4: DAE consistent initialization, Baumgarte stabilization vs RATTLE."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    h = 0.04
    t_end = 10.0
    ts0, drift_unstab, _, e_unstab = _baumgarte_pendulum(h, t_end, 0.0, 0.0)
    _, drift_bg1, _, e_bg1 = _baumgarte_pendulum(h, t_end, 5.0, 5.0)
    # Inconsistent initial velocity v=(0.12, 0) shows Baumgarte transient recovery
    _, drift_inc, _, _ = _baumgarte_pendulum(
        h, t_end, 5.0, 5.0, q0=(1.0, 0.0), v0=(0.12, 0.0)
    )
    rattle = solve_rattle_pendulum(
        initial_position=(1.0, 0.0),
        initial_velocity=(0.0, 0.0),
        t_bound=t_end,
        step=h,
    )
    t_rat = np.asarray(rattle.times)
    s_rat = np.asarray(rattle.differential)
    drift_rat = np.maximum(np.abs([a[0] for a in rattle.algebraic]), 1e-16)
    e_rat = 0.5 * (s_rat[:, 2] ** 2 + s_rat[:, 3] ** 2) + 9.81 * s_rat[:, 1]
    e_rat -= e_rat[0]

    ax_a.semilogy(
        ts0,
        np.maximum(drift_unstab, 1e-16),
        color=PALETTE["orange"],
        label="Index-1 ohne Stabilisierung",
    )
    ax_a.semilogy(
        ts0,
        np.maximum(drift_bg1, 1e-16),
        "--",
        color=PALETTE["blue"],
        label="Baumgarte (\u03b1 = \u03b2 = 5 s\u207b\u00b9)",
    )
    ax_a.semilogy(
        ts0,
        np.maximum(drift_inc, 1e-16),
        ":",
        color=PALETTE["purple"],
        label="Inkonsistenter Start + Baumgarte",
    )
    ax_a.semilogy(
        t_rat,
        drift_rat,
        color=PALETTE["green"],
        label="RATTLE (symplektisch, exakt auf Mannigf.)",
    )
    _panel_title(ax_a, "A", "Zwangsbedingungs-Drift |g(q)|")
    ax_a.set_xlabel("Zeit t [s]")
    ax_a.set_ylabel("|(x\u00b2 + y\u00b2 \u2212 L\u00b2)/2| [m\u00b2]")
    ax_a.set_ylim(5e-17, 1.0)
    format_de_axis(ax_a, axis="x")
    ax_a.legend(loc="center right", fontsize=6.9)

    ax_b.semilogy(
        ts0, np.maximum(np.abs(e_unstab), 1e-10), color=PALETTE["orange"], label="Index-1 (unstabilisiert)"
    )
    ax_b.semilogy(ts0, np.maximum(np.abs(e_bg1), 1e-10), "--", color=PALETTE["blue"], label="Baumgarte (RK4)")
    ax_b.semilogy(
        t_rat, np.maximum(np.abs(e_rat), 1e-10), color=PALETTE["green"], label="RATTLE (beschr. Osz.)"
    )
    _panel_title(ax_b, "B", "Energiefehler |\u0394E(t)| (h = 0,04 s)")
    ax_b.set_xlabel("Zeit t [s]")
    ax_b.set_ylabel("Energiefehler |\u0394E| [J/kg]")
    ax_b.set_ylim(1e-5, 2.0)
    format_de_axis(ax_b, axis="x")
    ax_b.legend(loc="upper right", fontsize=7.0)

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_04_dae_init_baumgarte",
        out_dir,
        title="DAE-Initialisierung, Baumgarte und RATTLE",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_05_event_localization_brent(out_dir: Path) -> tuple[float, float]:
    """II.5: Brent bracketing, asymmetric ULP resolution, and grazing contact."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    # Panel A: Crossing vs grazing guard function & Brent vs Bisection width
    ts = np.linspace(0.0, 1.0, 250)
    g_cross = np.sin(2.4 * (ts - 0.37)) - 0.12 * (ts - 0.37)
    g_graze = (ts - 0.68) ** 2

    ax_a.axhline(0.0, color=PALETTE["slate"], lw=0.9)
    ax_a.plot(
        ts,
        g_cross,
        color=PALETTE["blue"],
        label="Transversaler Nulldurchgang (Vorzeichenwechsel $g$)",
    )
    ax_a.plot(
        ts,
        g_graze,
        "--",
        color=PALETTE["orange"],
        label="Streifkontakt (grazing, g \u2265 0 ohne Vorzeichenwechsel)",
    )
    root_x = float(
        brentq(lambda t: math.sin(2.4 * (t - 0.37)) - 0.12 * (t - 0.37), 0.1, 0.8)
    )
    ax_a.plot(root_x, 0.0, "o", mfc="white", mec=PALETTE["blue"], ms=6.5, zorder=5)
    ax_a.plot(0.68, 0.0, "D", mfc="white", mec=PALETTE["orange"], ms=5.8, zorder=5)
    _panel_title(ax_a, "A", "Durchgang vs. Streifkontakt")
    ax_a.set_xlabel("Zeit t [s]")
    ax_a.set_ylabel("W\u00e4chterwert $g(t)$ [1]")
    ax_a.set_ylim(-0.9, 1.05)
    format_de_axis(ax_a)
    ax_a.legend(loc="lower left", fontsize=7.1)

    # Panel B: Asymmetric ULP time resolution & Brent vs Bisection bracket width
    def f_root(t: float) -> float:
        return math.cos(t) - 0.35

    # Track bisection vs Brent iteration bracket widths on [0.2, 1.5]
    a_b, b_b = 0.2, 1.5
    bis_widths = [b_b - a_b]
    fa = f_root(a_b)
    for _ in range(25):
        mid = 0.5 * (a_b + b_b)
        fm = f_root(mid)
        if (fa > 0) == (fm > 0):
            a_b, fa = mid, fm
        else:
            b_b = mid
        bis_widths.append(b_b - a_b)

    # Record Brent evaluations via wrapper
    eval_pts: list[float] = []

    def tracked_f(t: float) -> float:
        eval_pts.append(t)
        return f_root(t)

    root_brent = float(brentq(tracked_f, 0.2, 1.5, tol=1e-13))
    brent_errs = [max(abs(x - root_brent), 1e-16) for x in eval_pts[2:]]

    # Also test genuine IEEE-754 EventBracket at large t = 1e8 s
    t_big = 1.0e8
    half_ulp = 0.5 * math.ulp(t_big)
    bracket = brentq(
        lambda t: (t - t_big) - half_ulp,
        t_big,
        t_big + 16.0 * math.ulp(t_big),
        tol=1e-12,
        return_bracket=True,
    )

    ax_b.semilogy(
        range(len(bis_widths)),
        bis_widths,
        "--",
        color=PALETTE["slate"],
        label="Bisektion: Intervallbreite",
    )
    ax_b.semilogy(
        range(1, len(brent_errs) + 1),
        brent_errs,
        "o-",
        ms=4.0,
        color=PALETTE["green"],
        label=f"Brent (brentq): {len(brent_errs)} Schritte",
    )
    ulp_val = abs(bracket.right - bracket.left)
    ax_b.axhline(ulp_val, color=PALETTE["orange"], ls=":", lw=1.2)
    ax_b.text(
        1.5,
        ulp_val * 0.14,
        f"ULP-Grenze ($t=10^8$ s):\n{format_de_number(ulp_val, 2)} s",
        fontsize=6.9,
        color=PALETTE["orange"],
        ha="left",
        va="top",
    )
    _panel_title(ax_b, "B", "Brent-Konvergenz & ULP-Grenze")
    ax_b.set_xlabel("Iteration / Auswertung k [1]")
    ax_b.set_ylabel("Abstand zur Nullstelle [s]")
    ax_b.set_ylim(1e-16, 2.0)
    format_de_axis(ax_b, axis="x")
    ax_b.legend(loc="upper right", fontsize=7.2)

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_05_event_localization_brent",
        out_dir,
        title="Ereignislokalisierung mit Brent und ULP-Grenze",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_06_devs_hypertime(out_dir: Path) -> tuple[float, float]:
    """II.6: Superdense HyperTime (t, micro) cascade and coupled DEVS timeline."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    # Panel A: Superdense HyperTime causal cascade from real HyperTime operations
    t0 = HyperTime.at(1)
    t1 = t0.after_finite(1)  # 2+0epsilon
    t2 = t1.after_epsilon()  # 2+1epsilon
    t3 = t2.after_epsilon()  # 2+2epsilon
    t4 = t3.after_epsilon()  # 2+3epsilon
    t5 = t4.after_finite("0.8")  # 2.8+0epsilon
    events = [
        (t0, 0, "Generator: out(job)"),
        (t1, 1, "Puffer: $\\delta_{\\mathrm{ext}} \\to \\sigma=0$"),
        (t2, 2, "Puffer: $\\mathrm{out} \\to$ Server"),
        (t3, 3, "Server: $\\delta_{\\mathrm{ext}}$ (Start)"),
        (t4, 4, "Monitor: Z\u00e4hler $+1$"),
        (t5, 5, "Server: $\\delta_{\\mathrm{int}}$ (Fertig)"),
    ]
    assert all(events[i][0] < events[i + 1][0] for i in range(len(events) - 1))

    # Plot on lifted visual axis (macro + 0.14*micro) while labeling exact HyperTime
    xs = [float(ht.macro) + 0.14 * ht.micro for ht, _, _ in events]
    ys = [idx for _, idx, _ in events]

    def _fmt_ht(ht: HyperTime) -> str:
        macro_str = f"{float(ht.macro):g}".replace(".", ",")
        return f"({macro_str}; {ht.micro}\u03b5)"

    ax_a.axvspan(1.94, 2.48, color="#EAF2F8", alpha=0.85, zorder=0)
    ax_a.text(
        2.21,
        0.15,
        "Superdichte\nKaskade (t = 2 s)",
        ha="center",
        va="bottom",
        fontsize=6.9,
        color=PALETTE["blue"],
        fontweight="bold",
    )
    ax_a.step(xs, ys, where="post", color=PALETTE["slate"], lw=1.2, ls=":")
    ax_a.scatter(xs, ys, color=PALETTE["blue"], s=36, zorder=5)
    for x, y, (ht, _, desc) in zip(xs, ys, events):
        label_txt = f"{_fmt_ht(ht)}: {desc}"
        if y == 0:
            ax_a.annotate(
                label_txt,
                xy=(x, y),
                xytext=(0.94, 0.90),
                ha="left",
                va="center",
                fontsize=6.4,
                arrowprops={"arrowstyle": "-", "color": PALETTE["slate"], "lw": 0.6},
            )
        elif y == 5:
            ax_a.text(
                2.68,
                y,
                label_txt,
                ha="right",
                va="center",
                fontsize=6.4,
            )
        else:
            ax_a.annotate(
                label_txt,
                xy=(x, y),
                xytext=(2.58, y),
                ha="left",
                va="center",
                fontsize=6.4,
                arrowprops={"arrowstyle": "-", "color": PALETTE["slate"], "lw": 0.6},
            )

    ax_a.set_xlim(0.85, 4.65)
    ax_a.set_ylim(-0.5, 5.7)
    ax_a.set_yticks(range(6))
    ax_a.set_yticklabels([f"E{i}" for i in range(6)])
    _panel_title(ax_a, "A", "Superdichte HyperTime (t, \u03b5)")
    ax_a.set_xlabel("Kausale Projektion $t + k\\cdot\\varepsilon$ [s]")
    ax_a.set_ylabel("Kausaler Ereignisschritt [1]")
    format_de_axis(ax_a, axis="x")

    # Panel B: Atomic DEVS sigma & phase timeline across coupled components
    # Generator (period 1.0), Queue (capacity), Processor (service 0.8)
    t_axis = [0.0, 1.0, 1.0, 2.0, 2.0, 2.8, 2.8, 3.0, 3.0, 3.8]
    gen_sig = [1.0, 0.0, 1.0, 0.0, 1.0, 0.2, 0.2, 0.0, 1.0, 0.2]
    proc_busy = [0, 1, 1, 1, 1, 0, 0, 1, 1, 0]

    ax_b.plot(
        t_axis,
        gen_sig,
        color=PALETTE["blue"],
        label="Generator Restzeit $\\sigma_{\\mathrm{gen}}$ [s]",
    )
    ax_b.step(
        t_axis,
        proc_busy,
        where="post",
        color=PALETTE["green"],
        lw=1.8,
        label="Prozessor Aktivphase (0/1)",
    )
    ax_b.annotate(
        "$\\delta_{\\mathrm{int}} + \\mathrm{out} \\to \\delta_{\\mathrm{ext}}$\nbei HyperTime $(2, k\\varepsilon)$",
        xy=(2.0, 1.0),
        xytext=(2.15, 1.24),
        arrowprops={"arrowstyle": "-|>", "color": PALETTE["orange"], "lw": 1.1},
        fontsize=7.3,
        color=PALETTE["orange"],
    )
    _panel_title(ax_b, "B", "Gekoppelte DEVS-Komponenten")
    ax_b.set_xlabel("Simulationszeit t [s]")
    ax_b.set_ylabel("Zustand / Restzeit \u03c3 [s, 1]")
    ax_b.set_ylim(-0.12, 1.48)
    format_de_axis(ax_b)
    ax_b.legend(loc="lower right", fontsize=7.2)

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_06_devs_hypertime",
        out_dir,
        title="DEVS-Kausalit\u00e4t und HyperTime",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_07_qss_order_hysteresis(out_dir: Path) -> tuple[float, float]:
    """II.7: QSS1-QSS4 order trajectories and QSS1 4/a hysteresis vs CQSS1."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    # Panel A: QSS1-QSS4 accuracy & event count on dy/dt = -y, y(0)=1, t in [0, 3]
    prob = InitialValueProblem(
        lambda _t, y: (-y[0],), 0.0, (1.0,), 3.0, autonomous=True
    )
    quantum = 0.08
    solvers = [
        ("QSS1", qss1, PALETTE["orange"], ":"),
        ("QSS2", qss2, PALETTE["blue"], "--"),
        ("QSS3", qss3, PALETTE["green"], "-."),
        ("QSS4", qss4, PALETTE["purple"], "-"),
    ]
    t_ref = np.linspace(0.0, 3.0, 300)
    ax_a.plot(t_ref, np.exp(-t_ref), color=PALETTE["slate"], lw=1.2, label="Exakt e\u207b\u1d57")
    for label, fn, col, ls in solvers:
        res = fn(prob, quantum)
        ts = np.asarray(res.times)
        xs = np.asarray([s[0] for s in res.states])
        err = float(np.max(np.abs(xs - np.exp(-ts))))
        ax_a.plot(
            ts,
            xs,
            ls=ls,
            marker="o" if len(ts) < 25 else None,
            ms=3.2,
            color=col,
            label=f"{label} ({len(ts)-1} E., max {format_de_number(err, 2)})",
        )
    _panel_title(ax_a, "A", "QSS1\u2013QSS4 (\u0394Q = 0,08)")
    ax_a.set_xlabel("Zeit t [s]")
    ax_a.set_ylabel("Zustand x(t) [1]")
    format_de_axis(ax_a)
    ax_a.legend(loc="upper right", fontsize=7.0)

    # Panel B: QSS1 hysteresis bound vs CQSS1 zero-time cycle / oscillation
    # For dy/dt = -a*y, QSS1 oscillates around 0 with bound |x| <= dq and period >= 4/a
    a_rate = 4.0
    dq = 0.25
    prob_hys = InitialValueProblem(
        lambda _t, y: (-a_rate * y[0],), 0.0, (0.6,), 4.0, autonomous=True
    )
    res_qss = qss1(prob_hys, dq)
    t_q = np.asarray(res_qss.times)
    x_q = np.asarray([s[0] for s in res_qss.states])

    # Load measured 6.4 CQSS1 vs exact vs Zustand from bildkurven.csv if present,
    # or run cqss1 to show legitimate failure vs QSS1 bounded hysteresis
    cqss_msg = "cqss1: Nullzeit-Zyklus ohne Hysterese"
    try:
        cqss1(prob_hys, dq, max_events=500)
    except Exception as exc:  # IntegrationError expected when hitting 0
        cqss_msg = str(exc).split(";")[0]

    ax_b.axhspan(-dq, dq, color="#EAF2F8", alpha=0.85, label="Hysterese-Band \u00b1\u0394Q")
    ax_b.plot(
        t_q,
        x_q,
        "o-",
        ms=3.5,
        color=PALETTE["blue"],
        label=f"QSS1: beschr\u00e4nkt, $T \\geq 4/a =$ {format_de_number(4.0/a_rate, 2)} s",
    )
    t_ex = np.linspace(0.0, 4.0, 200)
    ax_b.plot(
        t_ex, 0.6 * np.exp(-a_rate * t_ex), ":", color=PALETTE["slate"], label="Exakt"
    )
    ax_b.text(
        2.2,
        0.48,
        f"CQSS1 bricht ab:\n{cqss_msg}",
        fontsize=6.8,
        color=PALETTE["orange"],
        ha="center",
        bbox={"boxstyle": "round,pad=0.25", "fc": "#FCEEE8", "ec": PALETTE["orange"]},
    )
    _panel_title(ax_b, "B", "QSS1-Hysterese vs. CQSS1")
    ax_b.set_xlabel("Zeit t [s]")
    ax_b.set_ylabel("Zustand x(t) [1]")
    ax_b.set_ylim(-0.42, 0.72)
    format_de_axis(ax_b)
    ax_b.legend(loc="lower right", fontsize=6.6)

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_07_qss_order_hysteresis",
        out_dir,
        title="QSS-Ordnungen und Hysterese-Schranke",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_08_liqss_stiff_qss(out_dir: Path) -> tuple[float, float]:
    """II.8: Stiff QSS comparison (QSS1 vs LIQSS/mLIQSS/LIQSS-BDF)."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    # Panel A: Stiff coupled 2-mode system dx1/dt = -50 x1 + 49 x2, dx2/dt = -x2
    def stiff_rhs(_t: float, y: tuple[float, ...]) -> tuple[float, float]:
        return (-50.0 * y[0] + 49.0 * y[1], -1.0 * y[1])

    prob = InitialValueProblem(
        stiff_rhs, 0.0, (1.5, 1.0), 1.5, autonomous=True
    )
    dq = 0.02
    r_qss1 = qss1(prob, dq)
    r_liq1 = liqss1(prob, dq)
    r_mliq1 = mliqss1(prob, dq)
    r_lbdf = liqss_bdf(prob, dq, bdf_partition=(0,))

    # Exact: x2(t) = e^-t, x1(t) = e^-t + 0.5 e^-50t
    t_ex = np.linspace(0.0, 1.5, 300)
    x1_ex = np.exp(-t_ex) + 0.5 * np.exp(-50.0 * t_ex)
    ax_a.plot(t_ex, x1_ex, color=PALETTE["slate"], lw=1.2, label="Exakt x\u2081(t)")
    ax_a.plot(
        r_qss1.times,
        [s[0] for s in r_qss1.states],
        color=PALETTE["orange"],
        alpha=0.85,
        lw=1.0,
        label=f"QSS1 ({r_qss1.stats.accepted_steps} Ereignisse)",
    )
    ax_a.plot(
        r_liq1.times,
        [s[0] for s in r_liq1.states],
        "o-",
        ms=3.0,
        color=PALETTE["blue"],
        label=f"LIQSS1 ({r_liq1.stats.accepted_steps} Ereignisse)",
    )
    ax_a.plot(
        r_mliq1.times,
        [s[0] for s in r_mliq1.states],
        "s--",
        ms=3.0,
        color=PALETTE["green"],
        label=f"mLIQSS1 ({r_mliq1.stats.accepted_steps} Ereignisse)",
    )
    ax_a.plot(
        r_lbdf.times,
        [s[0] for s in r_lbdf.states],
        "^:",
        ms=3.0,
        color=PALETTE["purple"],
        label=f"LIQSS-BDF ({r_lbdf.stats.accepted_steps} Schr.)",
    )
    _panel_title(ax_a, "A", "Steifes System: QSS1 vs. LIQSS")
    ax_a.set_xlabel("Zeit t [s]")
    ax_a.set_ylabel("Schnelle Komponente x\u2081(t) [1]")
    format_de_axis(ax_a)
    ax_a.legend(loc="upper right", fontsize=6.9)

    # Panel B: Empirical dataset from qss-selection.csv (stiff rotated case, level=1)
    sel_csv = QSS_DATA_DIR / "qss-selection.csv"
    rows_by_method: dict[str, tuple[float, float]] = {}
    with sel_csv.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["case"] == "rotated" and row["level"] == "1" and row["status"] == "pass":
                rhs_cnt = float(row["rhs"])
                err = float(row["error_over_limit"])
                rows_by_method[row["method"]] = (rhs_cnt, err)

    order = ["qss1", "qss2", "qss3", "bqss1", "mliqss1", "cheqss1", "cheqss3", "liqss-bdf", "Radau"]
    present = [(m, *rows_by_method[m]) for m in order if m in rows_by_method]
    if not present:
        present = [(k, v[0], v[1]) for k, v in sorted(rows_by_method.items())[:8]]

    names = [p[0] for p in present]
    rhs_vals = [p[1] for p in present]
    err_vals = [p[2] for p in present]
    markers_b = ["o", "s", "^", "D", "v", "P", "X", "*", "h"]
    for idx, (name, rhs_v, err_v) in enumerate(zip(names, rhs_vals, err_vals)):
        col = COLOR_CYCLE[idx % len(COLOR_CYCLE)]
        ax_b.loglog(
            rhs_v,
            err_v,
            marker=markers_b[idx % len(markers_b)],
            ls="none",
            ms=6.5,
            color=col,
            label=name,
        )

    ax_b.axhline(1.0, color=PALETTE["slate"], ls="--", lw=0.9)
    _panel_title(ax_b, "B", "Messreihe 'rotated' (qss-selection)")
    ax_b.set_xlabel("RHS-Auswertungen [1]")
    ax_b.set_ylabel("Normierter Fehler / Grenzwert [1]")
    ax_b.set_xlim(150, 1.5e5)
    ax_b.set_ylim(1e-6, 3.0)
    ax_b.legend(loc="lower left", fontsize=6.7, ncol=2)

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_08_liqss_stiff_qss",
        out_dir,
        title="Steife QSS-Varianten: LIQSS, mLIQSS und LIQSS-BDF",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_09_event_calendars(out_dir: Path) -> tuple[float, float]:
    """II.9: 7-way Python + 5-way C++20 event calendar throughput from M3 dataset."""
    payload = json.loads(DATA_M3.read_text(encoding="ascii"))
    ec = payload["benchmarks"]["event_calendar_7way"]
    py_cals = ec["python_calendars"]
    cpp_cals = ec["cpp_calendars"]

    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.47)

    # Panel A: 7-way Python calendars
    py_sorted = sorted(py_cals, key=lambda r: r["ops_per_s"])
    labels_py = [r["calendar"].replace("Calendar", "") for r in py_sorted]
    ops_py = [r["ops_per_s"] / 1e3 for r in py_sorted]
    skips_py = [r["telemetry"]["stale_skips"] for r in py_sorted]
    bars_a = ax_a.barh(
        labels_py,
        ops_py,
        color=[PALETTE["green"] if o > 50 else PALETTE["blue"] for o in ops_py],
        height=0.62,
    )
    for bar, skip in zip(bars_a, skips_py):
        w = bar.get_width()
        ax_a.text(
            w + 1.4,
            bar.get_y() + bar.get_height() / 2.0,
            f"{format_de_number(w, 3)} k/s (skip {skip})",
            va="center",
            ha="left",
            fontsize=7.0,
        )
    ax_a.set_xlim(0.0, max(ops_py) * 1.42)
    _panel_title(ax_a, "A", "Python: 7 Kalender (N = 3000)")
    ax_a.set_xlabel("Durchsatz [10\u00b3 Ops/s]")
    format_de_axis(ax_a, axis="x")

    # Panel B: 5-way C++20 calendars (million ops/s + RSS KB)
    cpp_sorted = sorted(cpp_cals, key=lambda r: r["ops_per_s"])
    labels_cpp = [r["calendar"] for r in cpp_sorted]
    ops_cpp = [r["ops_per_s"] / 1e6 for r in cpp_sorted]
    comps_cpp = [r["comparisons"] / 1e3 for r in cpp_sorted]
    bars_b = ax_b.barh(
        labels_cpp,
        ops_cpp,
        color=[PALETTE["orange"] if "Dary" in lbl or "Bucket" in lbl else PALETTE["blue"] for lbl in labels_cpp],
        height=0.58,
    )
    for bar, cmp_k in zip(bars_b, comps_cpp):
        w = bar.get_width()
        ax_b.text(
            w + 0.14,
            bar.get_y() + bar.get_height() / 2.0,
            f"{format_de_number(w, 3)} M/s ({format_de_number(cmp_k, 3)}k Vgl.)",
            va="center",
            ha="left",
            fontsize=7.0,
        )
    ax_b.set_xlim(0.0, max(ops_cpp) * 1.48)
    _panel_title(ax_b, "B", "C++20: 5 Kalender (N = 20000)")
    ax_b.set_xlabel("Durchsatz [10\u2076 Ops/s]")
    format_de_axis(ax_b, axis="x")

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_09_event_calendars",
        out_dir,
        title="Ereigniskalender in Python und C++20",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def _run_pdes_imbalance_study(lookahead_val: float, skew: float) -> tuple[int, int, int]:
    """Run Conservative CMB & Time Warp on a 4-LP asymmetric ring to measure real counts."""
    def handler(state: int, t: HyperTime, payload: object, _sender: int | None):
        emissions = []
        # Self-advance fast on LP 0 so Time Warp LVT leaps ahead and catches stragglers.
        if state == 0 and payload in ("seed", "tick"):
            t_self = t.after_finite(0.5)
            if t_self.macro <= 16:
                emissions.append((0, t_self, "tick"))
        if payload in ("seed", "ping"):
            next_t = t.after_finite(lookahead_val if state != 3 else lookahead_val * skew)
            if next_t.macro <= 16:
                target = (state + 1) % 4
                emissions.append((target, next_t, "ping"))
        return state, emissions

    lps = [
        LogicalProcessSpec(
            lp_id=i,
            initial_state=i,
            handler=handler,
            lookahead=HyperTime.at(min(0.5, lookahead_val) if i == 0 else lookahead_val),
            out_neighbors=((0, 1) if i == 0 else ((i + 1) % 4,)),
        )
        for i in range(4)
    ]
    init = [InitialPdesEvent(i, HyperTime.at(i * 0.25), "seed") for i in range(4)]
    model = PdesModel(lps, init)
    seq = run_sequential_pdes(model, until=16.0)
    cmb = ConservativePdesEngine(model).run(until=16.0)
    tw = TimeWarpPdesEngine(
        model, cancellation_mode="aggressive", schedule_policy="seeded_random", seed=7
    ).run(until=16.0)
    assert seq.checksum == cmb.checksum == tw.checksum
    return (
        cmb.telemetry.null_messages_sent,
        tw.telemetry.rollbacks,
        seq.telemetry.committed_events,
    )


def fig_10_pdes_conservative_timewarp(out_dir: Path) -> tuple[float, float]:
    """II.10: Conservative Lookahead vs Time Warp rollbacks & commit parity."""
    payload = json.loads(DATA_M3.read_text(encoding="ascii"))
    pdes = payload["benchmarks"]["pdes_conservative_vs_timewarp"]
    engines = pdes["engines"]

    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    # Panel A: M3 PDES benchmark parity & runtime (8 LPs, 133,472 committed events)
    labels = [
        "Sequenziell",
        "Konservativ\n(CMB)",
        "Time Warp\n(Aggressiv)",
        "Time Warp\n(Lazy)",
    ]
    keys = ["sequential", "conservative_cmb", "time_warp_aggressive", "time_warp_lazy"]
    walls = [engines[k]["wall_s"] for k in keys]
    colors = [PALETTE["slate"], PALETTE["blue"], PALETTE["orange"], PALETTE["green"]]
    bars = ax_a.bar(labels, walls, color=colors, width=0.58)
    for bar, key in zip(bars, keys):
        h = bar.get_height()
        extra = ""
        if "null_messages_sent" in engines[key]:
            extra = f"\n({engines[key]['null_messages_sent']} Nulln.)"
        elif "rollbacks" in engines[key]:
            extra = f"\n({engines[key]['rollbacks']} Rollb.)"
        ax_a.text(
            bar.get_x() + bar.get_width() / 2.0,
            h + 0.8,
            f"{format_de_number(h, 3)} s{extra}",
            ha="center",
            va="bottom",
            fontsize=7.0,
        )
    ax_a.set_ylim(0.0, max(walls) * 1.24)
    _panel_title(
        ax_a,
        "A",
        f"PDES ({pdes['committed_events']:,} Ereignisse)".replace(",", "."),
    )
    ax_a.set_ylabel("Laufzeit [s]")
    ax_a.tick_params(axis="x", labelsize=7.5)
    format_de_axis(ax_a, axis="y")

    # Panel B: Live Lookahead sensitivity in Conservative CMB vs Time Warp on nsa_devs.pdes
    lookaheads = [0.25, 0.5, 1.0, 2.0]
    null_msgs = []
    rollbacks = []
    for la in lookaheads:
        nm, rb, _ = _run_pdes_imbalance_study(la, skew=2.0)
        null_msgs.append(nm)
        rollbacks.append(rb)

    ax_b.plot(
        lookaheads,
        null_msgs,
        "o-",
        color=PALETTE["blue"],
        label="Konservativ CMB: Nullnachrichten",
    )
    ax_b.plot(
        lookaheads,
        rollbacks,
        "s--",
        color=PALETTE["orange"],
        label="Time Warp: Rollbacks (ident. Checksum)",
    )
    _panel_title(ax_b, "B", "Lookahead-Synchronisationslast")
    ax_b.set_xlabel("Lookahead $\\Delta t_L$ [s]")
    ax_b.set_ylabel("Zusatzereignisse [1]")
    format_de_axis(ax_b)
    ax_b.legend(loc="upper right", fontsize=7.2)

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_10_pdes_conservative_timewarp",
        out_dir,
        title="PDES: Konservativ (CMB) vs. Optimistisch (Time Warp)",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_11_lbm_d2q9(out_dir: Path) -> tuple[float, float]:
    """II.11: D2Q9 stencil and Bounce-Back vs Equilibrium lid mass conservation."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    # Panel A: D2Q9 discrete velocity vectors & weights
    ax_a.set_xlim(-1.45, 1.45)
    ax_a.set_ylim(-1.45, 1.45)
    ax_a.set_aspect("equal")
    ax_a.set_xticks([-1, 0, 1])
    ax_a.set_yticks([-1, 0, 1])
    for idx, ((cx, cy), w) in enumerate(zip(CP2_LBM_VELOCITIES, CP2_LBM_WEIGHTS)):
        if idx == 0:
            ax_a.plot(0.0, 0.0, "o", ms=7.0, color=PALETTE["slate"])
            ax_a.text(-0.22, -0.22, "0 (4/9)", fontsize=7.0, color=PALETTE["slate"], ha="right")
        else:
            col = PALETTE["blue"] if idx <= 4 else PALETTE["green"]
            ax_a.annotate(
                "",
                xy=(cx, cy),
                xytext=(0.0, 0.0),
                arrowprops={"arrowstyle": "-|>", "color": col, "lw": 1.6},
            )
            w_str = "1/9" if idx <= 4 else "1/36"
            ax_a.text(
                1.18 * cx,
                1.18 * cy,
                f"{idx} ({w_str})",
                ha="center",
                va="center",
                fontsize=7.0,
                color=col,
                fontweight="bold",
            )
            _ = w
    _panel_title(ax_a, "A", "D2Q9-Stern c\u1d62 & Gewichte w\u1d62")
    ax_a.set_xlabel("c\u1d62\u2093 / c [1]")
    ax_a.set_ylabel("c\u1d62\u1d67 / c [1]")
    format_de_axis(ax_a)

    # Panel B: Mass conservation & max speed across steps (equilibrium vs bounce-back)
    step_counts = [50, 100, 200, 300]
    nx = 21
    mass_eq = []
    mass_bb = []
    for steps in step_counts:
        r_eq = cp2_task2_lid_driven_cavity(
            nx=nx, iterations=steps, reynolds=100.0, workers=1, backend="serial", boundary="equilibrium"
        )
        r_bb = cp2_task2_lid_driven_cavity(
            nx=nx, iterations=steps, reynolds=100.0, workers=1, backend="serial", boundary="bounce-back"
        )
        m0 = float(nx * nx)
        mass_eq.append(max(abs(r_eq.mass_error) / m0, 1e-16))
        mass_bb.append(max(abs(r_bb.mass_error) / m0, 1e-16))

    ax_b.semilogy(
        step_counts,
        mass_eq,
        "s--",
        color=PALETTE["orange"],
        label="Deckel-Equilibrium (Massenverlust)",
    )
    ax_b.semilogy(
        step_counts,
        mass_bb,
        "o-",
        color=PALETTE["green"],
        label="Half-Way Bounce-Back + Ladd (exakt)",
    )
    _panel_title(ax_b, "B", "Massenerhaltung (N = 21, Re = 100)")
    ax_b.set_xlabel("Zeitschritte [1]")
    ax_b.set_ylabel("Rel. Massenfehler |\u0394M / M\u2080| [1]")
    ax_b.set_ylim(1e-17, 1e-1)
    format_de_axis(ax_b, axis="x")
    ax_b.legend(loc="center right", fontsize=7.2)

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_11_lbm_d2q9",
        out_dir,
        title="D2Q9-Lattice-Boltzmann und Randbedingungen",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_12_hpc_scaling_aos_soa(out_dir: Path) -> tuple[float, float]:
    """II.12: Strong/Weak scaling (physical vs SMT), Karp-Flatt f_e, AoS vs SoA."""
    payload = json.loads(DATA_M3.read_text(encoding="ascii"))
    scaling = payload["benchmarks"]["cp1_cp2_worker_scaling"]
    strong_proc = scaling["cp2_strong_scaling"]["process"]["points"]
    strong_thrd = scaling["cp2_strong_scaling"]["thread"]["points"]
    weak_proc = scaling["cp2_weak_scaling_process"]["points"]
    lbm = payload["benchmarks"]["lbm_d2q9_aos_vs_soa"]

    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.46)

    # Panel A: Strong & Weak scaling highlighting physical cores (1,2) vs SMT (4)
    w_counts = [p["workers"] for p in strong_proc]
    sp_proc = [p["speedup"] for p in strong_proc]
    sp_thrd = [p["speedup"] for p in strong_thrd]
    sp_weak = [p["speedup"] for p in weak_proc]

    ax_a.axvspan(2.5, 4.3, color="#FCEEE8", alpha=0.85, label="SMT-Bereich (4 log. CPUs)")
    ax_a.plot(w_counts, w_counts, ":", color=PALETTE["slate"], label="Ideal (linear)")
    ax_a.plot(
        w_counts,
        sp_weak,
        "D-",
        color=PALETTE["green"],
        label="Weak Scaling (Prozesse)",
    )
    ax_a.plot(
        w_counts,
        sp_proc,
        "o-",
        color=PALETTE["blue"],
        label="Strong Scaling (Prozesse)",
    )
    ax_a.plot(
        w_counts,
        sp_thrd,
        "s--",
        color=PALETTE["orange"],
        label="Strong Scaling (Threads / GIL)",
    )
    ax_a.set_xticks([1, 2, 4])
    ax_a.set_xticklabels(["1 (seriell)", "2 (phys.)", "4 (SMT)"])
    _panel_title(ax_a, "A", "Skalierung: Kerne vs. SMT")
    ax_a.set_xlabel("Worker-Anzahl [1]")
    ax_a.set_ylabel("Speedup S(p) [1]")
    ax_a.set_ylim(0.0, 4.3)
    format_de_axis(ax_a, axis="y")
    ax_a.legend(loc="upper left", fontsize=6.9)

    # Panel B: Karp-Flatt f_e & AoS vs SoA MLUPS inset/comparison
    labels_b = [
        "Strong\nProz.\np=2",
        "Strong\nProz.\np=4",
        "Weak\nProz.\np=2",
        "Weak\nProz.\np=4",
        "LBM\nAoS\n(65\u00b2)",
        "LBM\nSoA\n(65\u00b2)",
    ]
    fe_sp2 = strong_proc[1]["karp_flatt_fe"]
    fe_sp4 = strong_proc[2]["karp_flatt_fe"]
    fe_wp2 = weak_proc[1]["karp_flatt_fe"]
    fe_wp4 = weak_proc[2]["karp_flatt_fe"]

    # Plot Karp-Flatt on left axis and MLUPS on twin axis cleanly separated by x position
    x_fe = [0, 1, 2, 3]
    vals_fe = [fe_sp2, fe_sp4, fe_wp2, fe_wp4]
    bars_fe = ax_b.bar(
        x_fe,
        vals_fe,
        width=0.55,
        color=[PALETTE["blue"], PALETTE["orange"], PALETTE["green"], PALETTE["purple"]],
    )
    for bar, v in zip(bars_fe, vals_fe):
        ax_b.text(
            bar.get_x() + bar.get_width() / 2.0,
            v + 0.08,
            format_de_number(v, 3),
            ha="center",
            va="bottom",
            fontsize=7.0,
        )
    ax_b.set_ylabel("Karp-Flatt-Anteil $f_{\\mathrm{e}}$ [1]")
    ax_b.set_ylim(0.0, max(vals_fe) * 1.25)
    format_de_axis(ax_b, axis="y")

    ax_b2 = ax_b.twinx()
    ax_b2.spines["top"].set_visible(False)
    x_ml = [4, 5]
    vals_ml = [lbm["aos"]["mlups"], lbm["soa"]["mlups"]]
    bars_ml = ax_b2.bar(
        x_ml,
        vals_ml,
        width=0.55,
        color=[PALETTE["sky"], PALETTE["indigo"]],
        alpha=0.88,
    )
    for bar, v in zip(bars_ml, vals_ml):
        ax_b2.text(
            bar.get_x() + bar.get_width() / 2.0,
            v + 0.6,
            f"{format_de_number(v, 4)}",
            ha="center",
            va="bottom",
            fontsize=7.0,
        )
    ax_b2.set_ylabel("LBM-Durchsatz [MLUPS]")
    ax_b2.set_ylim(0.0, max(vals_ml) * 1.25)
    format_de_axis(ax_b2, axis="y")

    ax_b.axvline(3.5, color=PALETTE["slate"], ls="--", lw=1.0)
    ax_b.set_xticks(range(6))
    ax_b.set_xticklabels(labels_b, fontsize=6.4)
    _panel_title(ax_b, "B", "Karp-Flatt $f_{\\mathrm{e}}$ & AoS vs. SoA")

    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_II_12_hpc_scaling_aos_soa",
        out_dir,
        title="HPC-Skalierung, Karp-Flatt und AoS vs. SoA",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


GENERATORS = [
    ("fig_II_01_software_architecture", "II.1", fig_01_software_architecture),
    ("fig_II_02_adaptive_fsal_dense", "II.2", fig_02_adaptive_fsal_dense),
    ("fig_II_03_implicit_newton_jacobian", "II.3", fig_03_implicit_newton_jacobian),
    ("fig_II_04_dae_init_baumgarte", "II.4", fig_04_dae_init_baumgarte),
    ("fig_II_05_event_localization_brent", "II.5", fig_05_event_localization_brent),
    ("fig_II_06_devs_hypertime", "II.6", fig_06_devs_hypertime),
    ("fig_II_07_qss_order_hysteresis", "II.7", fig_07_qss_order_hysteresis),
    ("fig_II_08_liqss_stiff_qss", "II.8", fig_08_liqss_stiff_qss),
    ("fig_II_09_event_calendars", "II.9", fig_09_event_calendars),
    ("fig_II_10_pdes_conservative_timewarp", "II.10", fig_10_pdes_conservative_timewarp),
    ("fig_II_11_lbm_d2q9", "II.11", fig_11_lbm_d2q9),
    ("fig_II_12_hpc_scaling_aos_soa", "II.12", fig_12_hpc_scaling_aos_soa),
]


def generate_all(out_dir: Path = OUT_DIR) -> list[dict[str, str]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for fig_id, chapter, fn in GENERATORS:
        w_pt, h_pt = fn(out_dir)
        records.append(
            {
                "figure_id": fig_id,
                "chapter": chapter,
                "print_width_pt": f"{w_pt:.2f}",
                "print_height_pt": f"{h_pt:.2f}",
            }
        )
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args(argv)
    recs = generate_all(args.out_dir)
    print(f"Generated {len(recs)} Band II figures in {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
