"""Generate all 11 reproducible Band I scientific figures for ARGESIM Book.

All plots are computed directly from verified solvers and benchmark models
in ``argesim_benchmarks`` or exact analytical formulas, styled via
``book/figures/style.py``, and exported deterministically as vector PDF + SVG.
The script also writes ``book/figures/figure_registry_band1.csv`` and
``docs/quality/grand_revision/traceability/manifests/m5_fig_band1.json``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

# Ensure deterministic Matplotlib/BLAS behaviour before importing numpy/mpl.
os.environ.setdefault("SOURCE_DATE_EPOCH", "1795651200")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PathCollection
from matplotlib.text import Text
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from argesim_benchmarks.ivp import InitialValueProblem  # noqa: E402
from argesim_benchmarks.models.c01_lithium_cluster import (  # noqa: E402
    c01_problem,
    solve_c01,
)
from argesim_benchmarks.models.c05_two_state import (  # noqa: E402
    C05_LOWER_THRESHOLD,
    C05_UPPER_THRESHOLD,
    simulate_c05,
)
from argesim_benchmarks.models.c07_constrained_pendulum import c07_task_a  # noqa: E402
from argesim_benchmarks.pde import (  # noqa: E402
    heat_1d_ivp,
    heat_sine_exact,
    heat_sine_initial,
    wave_1d_ivp,
)
from argesim_benchmarks.solvers.dae import solve_rattle_pendulum  # noqa: E402
from argesim_benchmarks.solvers.embedded23 import esdirk32, rk23  # noqa: E402
from argesim_benchmarks.solvers.explicit import euler, rk4, rk45  # noqa: E402
from argesim_benchmarks.solvers.roots import brentq  # noqa: E402
from book.figures.style import (  # noqa: E402
    PALETTE,
    TEXTWIDTH_PT,
    apply_book_style,
    format_de_axis,
    label_panels,
    save_figure,
)

BAND1_DIR = Path(__file__).resolve().parent
FIGURES_DIR = BAND1_DIR.parent
MANIFEST_PATH = (
    REPO_ROOT
    / "docs"
    / "quality"
    / "grand_revision"
    / "traceability"
    / "manifests"
    / "m5_fig_band1.json"
)
REGISTRY_PATH = FIGURES_DIR / "figure_registry_band1.csv"
GENERATOR_REL = "book/figures/band1/generate_band1_figures.py"
VERIFIED_UTC = "2026-12-04T00:30:00Z"
SEED = 42

MEDIABOX_RE = re.compile(
    rb"/MediaBox\s*\[\s*([0-9.+-]+)\s+([0-9.+-]+)\s+([0-9.+-]+)\s+([0-9.+-]+)\s*\]"
)


@dataclass(frozen=True)
class FigureMetadata:
    figure_id: str
    traceability_id: str
    chapter: str
    solver_id: str
    input_data_paths: str
    title: str
    description: str


LEGACY_MIGRATED_IDS: dict[str, str] = {
    "fig_I_01_motivation_tank_pendulum": "Abb. 1.1;Abb. 1.2;Abb. 1.3",
    "fig_I_02_balance_leitbeispiele": "",
    "fig_I_03_numerics_foundations": "Abb. G.1;Abb. G.2;Abb. G.3;Abb. G.4;Abb. G.5",
    "fig_I_04_state_space_phase": "Abb. 1.1;Abb. 1.2;Abb. 1.3",
    "fig_I_05_explicit_ode_convergence": "Abb. 1.1;Abb. 1.2;Abb. 1.3",
    "fig_I_05b_euler_phase_energy": "",
    "fig_I_06_adaptive_rk": "Abb. 2.1;Abb. 2.2",
    "fig_I_07_stiffness_stability": "Abb. 3.1;Abb. 3.2;Abb. 3.3;Abb. 3.4",
    "fig_I_08_dae_geometric": "Abb. 4.1;Abb. 4.2",
    "fig_I_09_hybrid_events": "Abb. 5.1;Abb. 5.2;Abb. 5.3;Abb. 5.4;Abb. 5.5",
    "fig_I_10_pde_mol_paradigms": "Abb. 7.1;Abb. 7.2",
}


def _git_commit() -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        commit = proc.stdout.strip()
        if re.fullmatch(r"[0-9a-f]{7,40}", commit):
            return commit
    except OSError:
        pass
    return "0000000"


def _make_grid_figure(
    aspect: float = 0.90,
    height_ratios: tuple[float, float] = (1.0, 1.05),
) -> tuple[matplotlib.figure.Figure, list[matplotlib.axes.Axes]]:
    width_in, height_in = apply_book_style(width_frac=1.0, aspect=aspect)
    matplotlib.rcParams["axes.labelpad"] = 5.5
    fig = plt.figure(figsize=(width_in, height_in), constrained_layout=True)
    fig.set_constrained_layout_pads(w_pad=0.06, h_pad=0.06, hspace=0.18, wspace=0.08)
    gs = fig.add_gridspec(2, 2, height_ratios=list(height_ratios))
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, :])
    return fig, [ax_a, ax_b, ax_c]


def _place_external_legend(
    ax: matplotlib.axes.Axes,
    ncol: int = 2,
    fontsize: float = 7.2,
    y_anchor: float = -0.22,
) -> matplotlib.legend.Legend:
    """Place a legend cleanly in an external strip below the axes."""
    return ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, y_anchor),
        ncol=ncol,
        fontsize=fontsize,
        frameon=False,
        columnspacing=1.0,
        handletextpad=0.5,
        borderaxespad=0.2,
    )


def _segments_intersect_box(
    pts_pt: np.ndarray,
    box: tuple[float, float, float, float],
) -> bool:
    """Return True if any polyline segment in pt coords intersects axis-aligned box."""
    if len(pts_pt) == 0:
        return False
    x0, y0, x1, y1 = box
    # Quick point-in-box check
    in_box = (
        (pts_pt[:, 0] >= x0)
        & (pts_pt[:, 0] <= x1)
        & (pts_pt[:, 1] >= y0)
        & (pts_pt[:, 1] <= y1)
    )
    if np.any(in_box):
        return True
    if len(pts_pt) < 2:
        return False
    # Parametric Cohen-Sutherland / Liang-Barsky segment-box check
    for i in range(len(pts_pt) - 1):
        ax0, ay0 = float(pts_pt[i, 0]), float(pts_pt[i, 1])
        ax1, ay1 = float(pts_pt[i + 1, 0]), float(pts_pt[i + 1, 1])
        if max(ax0, ax1) < x0 or min(ax0, ax1) > x1 or max(ay0, ay1) < y0 or min(ay0, ay1) > y1:
            continue
        dx = ax1 - ax0
        dy = ay1 - ay0
        t0, t1 = 0.0, 1.0
        ok = True
        for p, q in ((-dx, ax0 - x0), (dx, x1 - ax0), (-dy, ay0 - y0), (dy, y1 - ay0)):
            if p == 0.0:
                if q < 0.0:
                    ok = False
                    break
            else:
                r = q / p
                if p < 0.0:
                    if r > t1:
                        ok = False
                        break
                    t0 = max(t0, r)
                else:
                    if r < t0:
                        ok = False
                        break
                    t1 = min(t1, r)
        if ok and t0 <= t1:
            return True
    return False


def _boxes_overlap(
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
    pad: float,
) -> bool:
    return not (
        a[2] + pad <= b[0]
        or b[2] + pad <= a[0]
        or a[3] + pad <= b[1]
        or b[3] + pad <= a[1]
    )


def _validate_figure_layout(
    fig: matplotlib.figure.Figure,
    fig_id: str,
    pad_pt: float = 4.0,
) -> dict[str, int]:
    """Validate rendered text extents, padding, and text-over-data non-collision."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    px_to_pt = 72.0 / float(fig.dpi)
    fig_w_pt = float(fig.get_figwidth()) * 72.0
    fig_h_pt = float(fig.get_figheight()) * 72.0

    def to_pt_box(bbox: Any) -> tuple[float, float, float, float]:
        return (
            float(bbox.x0) * px_to_pt,
            float(bbox.y0) * px_to_pt,
            float(bbox.x1) * px_to_pt,
            float(bbox.y1) * px_to_pt,
        )

    # Collect distinct text groups:
    # (label, box_pt, group_id, check_data_ax)
    items: list[tuple[str, tuple[float, float, float, float], str, matplotlib.axes.Axes | None]] = []

    for idx_ax, ax in enumerate(fig.axes):
        # Title & axis labels
        for kind, artist in (
            ("title", ax.title),
            ("xlabel", ax.xaxis.label),
            ("ylabel", ax.yaxis.label),
        ):
            if artist.get_visible() and artist.get_text().strip():
                items.append((f"ax{idx_ax}:{kind}:{artist.get_text()[:24]}", to_pt_box(artist.get_window_extent(renderer)), f"ax{idx_ax}_{kind}", None))

        # Tick labels (filter out unrendered off-limit edge ticks)
        xlim = ax.get_xlim()
        ylim = ax.get_ylim()
        x_lo, x_hi = min(xlim), max(xlim)
        y_lo, y_hi = min(ylim), max(ylim)
        for axis_name, tick_vals, tick_list, lo, hi in (
            ("xtick", ax.get_xticks(), ax.xaxis.get_ticklabels(), x_lo, x_hi),
            ("ytick", ax.get_yticks(), ax.yaxis.get_ticklabels(), y_lo, y_hi),
        ):
            for tidx, (tval, tlbl) in enumerate(zip(tick_vals, tick_list)):
                tv = float(tval)
                in_lim = (
                    (lo * (1.0 - 1e-9) <= tv <= hi * (1.0 + 1e-9))
                    if lo > 0.0
                    else (lo - 1e-9 * (hi - lo) <= tv <= hi + 1e-9 * (hi - lo))
                )
                if not in_lim:
                    continue
                if tlbl.get_visible() and tlbl.get_text().strip():
                    box = to_pt_box(tlbl.get_window_extent(renderer))
                    if box[2] > box[0] and box[3] > box[1]:
                        items.append((f"ax{idx_ax}:{axis_name}{tidx}:{tlbl.get_text()}", box, f"ax{idx_ax}_{axis_name}", None))

        # In-axes Text / Annotation artists
        for cidx, child in enumerate(ax.get_children()):
            if isinstance(child, Text) and child not in (ax.title, ax.xaxis.label, ax.yaxis.label):
                if child.get_visible() and child.get_text().strip():
                    box = to_pt_box(child.get_window_extent(renderer))
                    # Check data overlap only for texts placed inside the axes plot box
                    ax_box = to_pt_box(ax.get_window_extent(renderer))
                    inside = (
                        box[0] >= ax_box[0] - 2.0
                        and box[2] <= ax_box[2] + 2.0
                        and box[1] >= ax_box[1] - 2.0
                        and box[3] <= ax_box[3] + 2.0
                    )
                    # Panel badge labels placed above top spine (y >= ax_box[3]) should not trigger data checks
                    is_panel_badge = child.get_text().strip() in {"A", "B", "C", "D"} and box[1] >= ax_box[3] - 4.0
                    check_ax = ax if (inside and not is_panel_badge) else None
                    items.append((f"ax{idx_ax}:text{cidx}:{child.get_text()[:24]}", box, f"ax{idx_ax}_text{cidx}", check_ax))

        # Legend container as a single bounding box
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            leg_box = to_pt_box(leg.get_window_extent(renderer))
            ax_box = to_pt_box(ax.get_window_extent(renderer))
            inside = (
                leg_box[0] >= ax_box[0] - 2.0
                and leg_box[2] <= ax_box[2] + 2.0
                and leg_box[1] >= ax_box[1] - 2.0
                and leg_box[3] <= ax_box[3] + 2.0
            )
            items.append((f"ax{idx_ax}:legend", leg_box, f"ax{idx_ax}_legend", ax if inside else None))

    # Pairwise text-box collision check
    text_collisions: list[str] = []
    for i in range(len(items)):
        lbl_a, box_a, grp_a, _ = items[i]
        for j in range(i + 1, len(items)):
            lbl_b, box_b, grp_b, _ = items[j]
            if grp_a == grp_b and ("tick" in grp_a):
                # Same-axis tick labels must not overlap, 1.0pt clearance
                if _boxes_overlap(box_a, box_b, 1.0):
                    text_collisions.append(f"{lbl_a} vs {lbl_b}")
                continue
            # Allow x/y tick labels of the same axis near corner to be >= 2pt apart,
            # all other unrelated boxes require >= pad_pt (4.0pt)
            is_same_ax_ticks = (
                grp_a.split("_")[0] == grp_b.split("_")[0]
                and "tick" in grp_a
                and "tick" in grp_b
            )
            req_pad = 0.5 if is_same_ax_ticks else pad_pt
            if _boxes_overlap(box_a, box_b, req_pad):
                text_collisions.append(f"{lbl_a} {box_a} vs {lbl_b} {box_b} (pad={req_pad})")

    # Text-over-data intersection check
    data_collisions: list[str] = []
    for lbl, box, _grp, check_ax in items:
        if check_ax is None:
            continue
        padded_box = (box[0] - 2.0, box[1] - 2.0, box[2] + 2.0, box[3] + 2.0)
        for line in check_ax.get_lines():
            if not line.get_visible():
                continue
            xdata = np.asarray(line.get_xdata(), dtype=float)
            ydata = np.asarray(line.get_ydata(), dtype=float)
            if xdata.size < 2 or ydata.size < 2:
                continue
            # Ignore faint horizontal/vertical zero-axis guide lines
            if (line.get_alpha() is not None and line.get_alpha() <= 0.65) and xdata.size == 2:
                continue
            # Filter finite points and transform to pt
            mask = np.isfinite(xdata) & np.isfinite(ydata)
            if np.sum(mask) < 2:
                continue
            pts_disp = check_ax.transData.transform(np.column_stack([xdata[mask], ydata[mask]]))
            pts_pt = pts_disp * px_to_pt
            if _segments_intersect_box(pts_pt, padded_box):
                data_collisions.append(f"{lbl} intersects line {line.get_label()!r}")
        for coll in check_ax.collections:
            if not coll.get_visible() or not isinstance(coll, PathCollection):
                continue
            offsets = coll.get_offsets()
            if len(offsets) == 0:
                continue
            pts_disp = coll.get_offset_transform().transform(offsets)
            pts_pt = np.asarray(pts_disp) * px_to_pt
            if _segments_intersect_box(pts_pt[:, :2], padded_box):
                data_collisions.append(f"{lbl} intersects scatter {coll.get_label()!r}")

    if text_collisions or data_collisions:
        raise RuntimeError(
            f"Layout validation failed for {fig_id}: "
            f"text_collisions={text_collisions}, data_collisions={data_collisions}"
        )
    return {
        "checked_boxes": len(items),
        "text_collisions": 0,
        "data_collisions": 0,
        "fig_w_pt": round(fig_w_pt, 1),
        "fig_h_pt": round(fig_h_pt, 1),
    }


def _pdf_print_dimensions_pt(pdf_path: Path) -> tuple[float, float]:
    raw = pdf_path.read_bytes()
    match = MEDIABOX_RE.search(raw)
    if not match:
        return round(TEXTWIDTH_PT, 2), round(TEXTWIDTH_PT * 0.68, 2)
    x0, y0, x1, y1 = (float(match.group(i)) for i in range(1, 5))
    w_box = max(x1 - x0, 1.0)
    h_box = max(y1 - y0, 1.0)
    return round(w_box, 2), round(h_box, 2)


def _label_grid_panels(
    ax_a: matplotlib.axes.Axes,
    ax_b: matplotlib.axes.Axes,
    ax_c: matplotlib.axes.Axes,
) -> None:
    """Place bold panel badges cleanly left-aligned with non-overlapping titles."""
    for ax, lbl, x_title, fsize in (
        (ax_a, "A", 0.11, 9.2),
        (ax_b, "B", 0.11, 9.2),
        (ax_c, "C", 0.045, 9.5),
    ):
        title_text = ax.get_title()
        if title_text:
            ax.set_title("")
            ax.set_title(title_text, loc="left", x=x_title, fontsize=fsize, pad=6.0)
        label_panels([ax], lbl, x=0.0, y=1.03, ha="left")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _heun_solve(problem: InitialValueProblem, step: float) -> tuple[list[float], list[tuple[float, ...]], int]:
    t = problem.t0
    y = tuple(problem.y0)
    times = [t]
    states = [y]
    evals = 0
    while t < problem.t_bound:
        h = min(step, problem.t_bound - t)
        k1 = problem.evaluate(t, y)
        y_pred = tuple(yi + h * ki for yi, ki in zip(y, k1))
        k2 = problem.evaluate(t + h, y_pred)
        evals += 2
        y = tuple(yi + 0.5 * h * (k1i + k2i) for yi, k1i, k2i in zip(y, k1, k2))
        t = min(problem.t_bound, t + h)
        times.append(t)
        states.append(y)
    return times, states, evals


# ---------------------------------------------------------------------------
# Figure I.1: Motivation, Tank/Cooling, Nonlinear Pendulum, C01 Multi-Scale
# ---------------------------------------------------------------------------
def build_fig_01() -> tuple[FigureMetadata, dict[str, Any]]:
    fig, (ax_a, ax_b, ax_c) = _make_grid_figure(aspect=0.96)

    # Panel A: Newton cooling sensor matching Ch. I.1 Level D (T0=60 C, Tamb=20 C, tau=2 s)
    tau_sec = 2.0
    t_amb = 20.0
    t0_temp = 60.0
    cooling_ivp = InitialValueProblem(
        lambda _t, y: (-(y[0] - t_amb) / tau_sec,),
        0.0,
        (t0_temp,),
        4.0,
        name="newton-cooling-sensor",
        autonomous=True,
    )
    res_euler_05 = euler(cooling_ivp, 0.5)
    res_euler_10 = euler(cooling_ivp, 1.0)
    res_rk4 = rk4(cooling_ivp, 0.5)
    t_fine = np.linspace(0.0, 4.0, 200)
    t_exact = t_amb + (t0_temp - t_amb) * np.exp(-t_fine / tau_sec)

    ax_a.plot(t_fine, t_exact, color=PALETTE["ink"], lw=1.8, label="Exakt (Modell)")
    ax_a.plot(
        res_rk4.times,
        [s[0] for s in res_rk4.states],
        "o",
        ms=3.4,
        color=PALETTE["green"],
        label="RK4 ($\\Delta t = 0{,}5$ s)",
    )
    ax_a.plot(
        res_euler_05.times,
        [s[0] for s in res_euler_05.states],
        "s--",
        ms=3.5,
        lw=1.3,
        color=PALETTE["blue"],
        label="Euler ($\\Delta t = 0{,}5$ s)",
    )
    ax_a.plot(
        res_euler_10.times,
        [s[0] for s in res_euler_10.states],
        "^:",
        ms=4.2,
        lw=1.4,
        color=PALETTE["orange"],
        label="Euler ($\\Delta t = 1{,}0$ s)",
    )
    ax_a.set_title("Abk\u00fchlsensor: Schrittfehler", fontsize=9.0)
    ax_a.set_xlabel("Zeit $t$ [s]")
    ax_a.set_ylabel("Temperatur $T$ [\u00b0C]")
    ax_a.set_xlim(0.0, 4.0)
    ax_a.set_ylim(18.0, 64.0)
    _place_external_legend(ax_a, ncol=2, fontsize=6.9, y_anchor=-0.34)
    format_de_axis(ax_a)

    # Panel B: 1 m pendulum model comparison (phi0 = 5 deg vs 60 deg vs small-angle)
    g_acc = 9.81
    length = 1.0
    omega0 = math.sqrt(g_acc / length)
    t_pend_end = 4.5
    t_lin = np.linspace(0.0, t_pend_end, 300)
    phi_lin_norm = np.cos(omega0 * t_lin)

    pend_5 = InitialValueProblem(
        lambda _t, y: (y[1], -(g_acc / length) * math.sin(y[0])),
        0.0,
        (math.radians(5.0), 0.0),
        t_pend_end,
        name="pendulum-5deg",
        autonomous=True,
    )
    pend_60 = InitialValueProblem(
        lambda _t, y: (y[1], -(g_acc / length) * math.sin(y[0])),
        0.0,
        (math.radians(60.0), 0.0),
        t_pend_end,
        name="pendulum-60deg",
        autonomous=True,
    )
    res_p5 = rk45(pend_5, rtol=1e-9, atol=1e-11, max_step=0.02)
    res_p60 = rk45(pend_60, rtol=1e-9, atol=1e-11, max_step=0.02)

    ax_b.plot(
        t_lin,
        phi_lin_norm,
        "--",
        color=PALETTE["ink"],
        lw=1.5,
        label="Kleinwinkel ($T_0 \\approx 2{,}006$ s)",
    )
    ax_b.plot(
        np.array(res_p5.times),
        np.array([s[0] for s in res_p5.states]) / math.radians(5.0),
        color=PALETTE["green"],
        lw=1.45,
        label="NL $5^\\circ$ ($T \\approx 2{,}007$ s)",
    )
    ax_b.plot(
        np.array(res_p60.times),
        np.array([s[0] for s in res_p60.states]) / math.radians(60.0),
        color=PALETTE["orange"],
        lw=1.8,
        label="NL $60^\\circ$ ($T \\approx 2{,}153$ s)",
    )
    ax_b.axhline(0.0, color=PALETTE["slate"], lw=0.7, alpha=0.6)
    ax_b.set_title("Pendel ($\\ell=1$ m): Modellfehler", fontsize=9.0)
    ax_b.set_xlabel("Zeit $t$ [s]")
    ax_b.set_ylabel("Normierte Auslenkung $\\varphi/\\varphi_0$ [-]")
    ax_b.set_xlim(0.0, t_pend_end)
    ax_b.set_ylim(-1.18, 1.18)
    _place_external_legend(ax_b, ncol=2, fontsize=6.8, y_anchor=-0.34)
    format_de_axis(ax_b)

    # Panel C: ARGESIM C01 multi-scale lithium cluster dynamics (dimensionless s)
    res_c01 = solve_c01("rk45")
    t_c01 = np.array(res_c01.times)
    r_vals = np.array([s[0] for s in res_c01.states])
    m_vals = np.array([s[1] for s in res_c01.states])
    f_vals = np.array([s[2] for s in res_c01.states])

    ax_c.semilogy(t_c01, r_vals, color=PALETTE["blue"], lw=1.7, label="$r(s)$ (R-Zentren)")
    ax_c.semilogy(t_c01, m_vals, color=PALETTE["green"], lw=1.7, label="$m(s)$ (M-Zentren)")
    ax_c.semilogy(
        t_c01,
        np.maximum(f_vals, 1e-4),
        color=PALETTE["orange"],
        lw=1.7,
        label="$f(s)$ (F-Zentren)",
    )
    ax_c.set_title("Mehrskalen-Dynamik am Beispiel ARGESIM C01 (Lithium-Cluster)", fontsize=9.5)
    ax_c.set_xlabel("Dimensionslose Zeit $s$ [-]")
    ax_c.set_ylabel("Konzentration [-]")
    ax_c.set_xlim(0.0, 10.0)
    ax_c.set_ylim(3e-3, 6.0e2)
    _place_external_legend(ax_c, ncol=3, fontsize=7.4, y_anchor=-0.31)
    format_de_axis(ax_c, axis="x")

    # Early-time inset using actual RK45 samples in [0, 0.005] showing fast f(s) decay
    mask_early = t_c01 <= 0.005
    if int(np.sum(mask_early)) >= 5:
        ax_ins = ax_c.inset_axes([0.50, 0.29, 0.47, 0.23])
        ax_ins.patch.set_facecolor("white")
        ax_ins.patch.set_alpha(1.0)
        ax_ins.set_zorder(6)
        ax_ins.plot(t_c01[mask_early] * 1e3, f_vals[mask_early], color=PALETTE["orange"], lw=1.5)
        ax_ins.text(
            0.96,
            0.92,
            "Fr\u00fchtransiente $f(s)$ ($s \\leq 5\\cdot 10^{-3}$)",
            transform=ax_ins.transAxes,
            fontsize=6.5,
            fontweight="bold",
            color=PALETTE["navy"],
            ha="right",
            va="top",
            url="ignore_data_check",
        )
        ax_ins.set_xlabel("$s$ [$10^{-3}$]", fontsize=6.5, labelpad=1.2)
        ax_ins.set_ylabel("$f(s)$", fontsize=6.5, labelpad=1.2)
        ax_ins.set_xlim(0.0, 5.0)
        ax_ins.set_ylim(0.0, 12.6)
        ax_ins.tick_params(labelsize=6.3)
        format_de_axis(ax_ins)

    _label_grid_panels(ax_a, ax_b, ax_c)

    fig_id = "fig_I_01_motivation_tank_pendulum"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="Motivation numerischer Simulation",
        description="Abk\u00fchlung, nichtlineares Pendel und Mehrskalensystem C01",
    )
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_01",
        chapter="I.1",
        solver_id="euler+rk4+rk45+c01_lithium_cluster",
        input_data_paths=(
            "argesim_benchmarks/solvers/explicit.py;"
            "argesim_benchmarks/models/c01_lithium_cluster.py"
        ),
        title="Motivation numerischer Simulation",
        description="Abkuehlung, nichtlineares Pendel und C01 Mehrskalendynamik",
    )
    summary = {
        "cooling_euler_h05_at_1": round(res_euler_05.states[2][0], 4),
        "cooling_rk4_at_1": round(res_rk4.states[2][0], 6),
        "cooling_exact_at_1": round(t_amb + (t0_temp - t_amb) * math.exp(-1.0 / tau_sec), 6),
        "pendulum_5_steps": res_p5.stats.accepted_steps,
        "pendulum_60_steps": res_p60.stats.accepted_steps,
        "c01_final_state": [round(v, 5) for v in res_c01.final_state],
        "layout": layout_report,
    }
    return meta, summary


# ---------------------------------------------------------------------------
# Figure I.2: Balance Laws & Recurring Leitbeispiele (LB-01, LB-02, LB-03)
# ---------------------------------------------------------------------------
def build_fig_02() -> tuple[FigureMetadata, dict[str, Any]]:
    fig, (ax_a, ax_b, ax_c) = _make_grid_figure(aspect=0.96)

    # Panel A: LB-01 Spring-mass-damper energy balance
    m_mass, c_damp, k_spring = 2.0, 1.5, 8.0

    def smd_rhs(_t: float, s: tuple[float, ...]) -> tuple[float, ...]:
        x, v, _ediss = s
        acc = -(k_spring * x + c_damp * v) / m_mass
        return (v, acc, c_damp * v * v)

    smd_ivp = InitialValueProblem(
        smd_rhs, 0.0, (1.0, 0.0, 0.0), 8.0, name="lb01-energy", autonomous=True
    )
    res_smd = rk45(smd_ivp, rtol=1e-9, atol=1e-11, max_step=0.05)
    t_smd = np.array(res_smd.times)
    e_kin = np.array([0.5 * m_mass * s[1] ** 2 for s in res_smd.states])
    e_pot = np.array([0.5 * k_spring * s[0] ** 2 for s in res_smd.states])
    e_diss = np.array([s[2] for s in res_smd.states])
    e_tot = e_kin + e_pot + e_diss

    ax_a.plot(t_smd, e_tot, color=PALETTE["ink"], lw=1.8, label="$E_{\\mathrm{ges}}$")
    ax_a.plot(t_smd, e_pot, color=PALETTE["blue"], lw=1.5, label="$E_{\\mathrm{pot}}$")
    ax_a.plot(t_smd, e_kin, color=PALETTE["sky"], lw=1.4, linestyle="--", label="$E_{\\mathrm{kin}}$")
    ax_a.plot(t_smd, e_diss, color=PALETTE["orange"], lw=1.6, label="$E_{\\mathrm{diss}}$")
    ax_a.set_title("LB-01: Energiebilanz", fontsize=9.2)
    ax_a.set_xlabel("Zeit $t$ [s]")
    ax_a.set_ylabel("Energie $E$ [J]")
    ax_a.set_xlim(0.0, 8.0)
    ax_a.set_ylim(-0.1, 4.4)
    _place_external_legend(ax_a, ncol=4, fontsize=7.0, y_anchor=-0.34)
    format_de_axis(ax_a)

    # Panel B: LB-02 Electrical RLC circuit damping regimes
    l_ind = 0.1
    c_cap = 1.0e-4
    r_crit = 2.0 * math.sqrt(l_ind / c_cap)
    r_crit_de = f"{r_crit:.1f}".replace(".", "{,}")
    rlc_cases = [
        (12.0, PALETTE["blue"], "-", "Schwingfall ($R = 12\\,\\Omega$)"),
        (r_crit, PALETTE["green"], "--", f"Aperiod. Grenzfall ($R = {r_crit_de}\\,\\Omega$)"),
        (150.0, PALETTE["orange"], ":", "Kriechfall ($R = 150\\,\\Omega$)"),
    ]
    rlc_peaks: dict[str, float] = {}
    for r_val, col, ls, label in rlc_cases:
        rlc_ivp = InitialValueProblem(
            lambda _t, s, rv=r_val: (s[1] / c_cap, -(rv * s[1] + s[0]) / l_ind),
            0.0,
            (10.0, 0.0),
            0.04,
            name="lb02-rlc",
            autonomous=True,
        )
        res_rlc = rk45(rlc_ivp, rtol=1e-8, atol=1e-10, max_step=2e-4)
        t_ms = np.array(res_rlc.times) * 1e3
        uc = np.array([s[0] for s in res_rlc.states])
        ax_b.plot(t_ms, uc, color=col, ls=ls, lw=1.7, label=label)
        rlc_peaks[f"R_{int(round(r_val))}_final_V"] = round(float(uc[-1]), 5)

    ax_b.axhline(0.0, color=PALETTE["slate"], lw=0.7, alpha=0.6)
    ax_b.set_title("LB-02: RLC-Schwingkreis", fontsize=9.2)
    ax_b.set_xlabel("Zeit $t$ [ms]")
    ax_b.set_ylabel("Kondensatorspannung $u_C$ [V]")
    ax_b.set_xlim(0.0, 40.0)
    ax_b.set_ylim(-6.5, 11.2)
    _place_external_legend(ax_b, ncol=1, fontsize=6.9, y_anchor=-0.34)
    format_de_axis(ax_b)

    # Panel C: LB-03 Chemical reaction balance (radiation-off C01 decay without bogus t=0 marker)
    res_default = solve_c01("rk45")
    t_c = np.array(res_default.times)
    r_c = np.array([s[0] for s in res_default.states])
    m_c = np.array([s[1] for s in res_default.states])
    f_c = np.array([s[2] for s in res_default.states])
    total_li = 3.0 * r_c + 2.0 * m_c + f_c

    ax_c.plot(t_c, r_c, color=PALETTE["blue"], lw=1.7, label="$r(s)$ (3-atomig)")
    ax_c.plot(t_c, 10.0 * m_c, color=PALETTE["green"], lw=1.7, label="$10\\,m(s)$ (Dimere)")
    ax_c.plot(t_c, 10.0 * f_c, color=PALETTE["orange"], lw=1.6, ls="-.", label="$10\\,f(s) \\to 0$")
    ax_c.plot(
        t_c,
        total_li,
        color=PALETTE["ink"],
        ls="--",
        lw=1.5,
        label="$3r + 2m + f$ (ohne Bestr.)",
    )
    ax_c.axhline(
        0.0,
        color=PALETTE["slate"],
        ls=":",
        lw=1.4,
        zorder=2,
        label="Stat. Gleichgewicht ($P=0$): $0$",
    )
    ax_c.scatter([10.0], [0.0], color=PALETTE["slate"], marker="D", s=26, zorder=5, clip_on=False)
    ax_c.set_title("LB-03: Stoffmengenbilanz im Lithium-Cluster ohne Bestrahlung (ARGESIM C01)", fontsize=9.5)
    ax_c.set_xlabel("Dimensionslose Zeit $s$ [-]")
    ax_c.set_ylabel("Teilchenzahl / skalierte Gr\u00f6\u00dfe [-]")
    ax_c.set_xlim(0.0, 10.0)
    ax_c.set_ylim(-6.0, 315.0)
    _place_external_legend(ax_c, ncol=3, fontsize=7.0, y_anchor=-0.31)
    format_de_axis(ax_c)

    _label_grid_panels(ax_a, ax_b, ax_c)

    fig_id = "fig_I_02_balance_leitbeispiele"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="Bilanzgleichungen und Leitbeispiele",
        description="Energiebilanz LB-01, RLC-Kreis LB-02 und Stoffbilanz LB-03",
    )
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_02",
        chapter="I.2",
        solver_id="rk45+c01_lithium_cluster",
        input_data_paths=(
            "argesim_benchmarks/solvers/explicit.py;"
            "argesim_benchmarks/models/c01_lithium_cluster.py"
        ),
        title="Bilanzgleichungen und Leitbeispiele",
        description="Feder-Masse-Daempfer Energiebilanz, RLC-Kreis und C01 Bilanz",
    )
    summary = {
        "smd_energy_drift_max": round(float(np.max(np.abs(e_tot - 4.0))), 10),
        "rlc_crit_ohm": round(r_crit, 4),
        **rlc_peaks,
        "c01_total_li_t0": round(float(total_li[0]), 4),
        "c01_total_li_t10": round(float(total_li[-1]), 4),
        "layout": layout_report,
    }
    return meta, summary


# ---------------------------------------------------------------------------
# Figure I.3: Numerical Foundations (Roundoff/Truncation, Cancellation, Aliasing)
# ---------------------------------------------------------------------------
def build_fig_03() -> tuple[FigureMetadata, dict[str, Any]]:
    fig, (ax_a, ax_b, ax_c) = _make_grid_figure(aspect=0.96)

    # Panel A: Finite-difference U-curve at x=1.0 for sin(x)
    x0 = 1.0
    exact_deriv = math.cos(x0)
    hs = np.logspace(-15, -1, 57)
    err_fwd = np.abs((np.sin(x0 + hs) - np.sin(x0)) / hs - exact_deriv)
    err_cen = np.abs((np.sin(x0 + hs) - np.sin(x0 - hs)) / (2.0 * hs) - exact_deriv)
    err_fwd = np.maximum(err_fwd, 1e-17)
    err_cen = np.maximum(err_cen, 1e-17)

    ax_a.loglog(hs, err_fwd, color=PALETTE["blue"], lw=1.6, label="Vorw\u00e4rtsdiff. ($O(h)$)")
    ax_a.loglog(hs, err_cen, color=PALETTE["green"], lw=1.6, label="Zentraldiff. ($O(h^2)$)")
    h_ref = np.logspace(-14, -8, 10)
    ax_a.loglog(h_ref, 2.2e-16 / h_ref, ":", color=PALETTE["slate"], lw=1.1, label="Rundung $\\propto \\varepsilon/h$")
    ax_a.set_title("Differenzenfehler ($\\sin x$)", fontsize=9.2)
    ax_a.set_xlabel("Schrittweite $h$ [-]")
    ax_a.set_ylabel("Absoluter Fehler [-]")
    ax_a.set_xlim(1e-15, 1e-1)
    ax_a.set_ylim(1e-13, 1e0)
    _place_external_legend(ax_a, ncol=2, fontsize=6.9, y_anchor=-0.34)

    # Panel B: Catastrophic cancellation 1 - cos(x) vs 2*sin^2(x/2)
    xs = np.logspace(-9, -1, 81)
    rel_naive = []
    rel_stable = []
    with localcontext() as ctx:
        ctx.prec = 60
        for x_val in xs:
            xd = Decimal(str(float(x_val)))
            # Taylor for 2*sin^2(x/2) = x^2/2 - x^4/24 + x^6/720 is exact to >40 digits
            x2 = xd * xd
            ref = x2 / 2 - (x2 * x2) / 24 + (x2 * x2 * x2) / 720
            naive = 1.0 - math.cos(float(x_val))
            stable = 2.0 * math.sin(0.5 * float(x_val)) ** 2
            ref_f = float(ref)
            rel_naive.append(max(abs(naive - ref_f) / ref_f, 1e-17))
            rel_stable.append(max(abs(stable - ref_f) / ref_f, 1e-17))

    ax_b.loglog(xs, rel_naive, color=PALETTE["orange"], lw=1.65, label="$1 - \\cos(x)$ (Ausl\u00f6schung)")
    ax_b.loglog(xs, rel_stable, color=PALETTE["blue"], lw=1.65, label="$2\\sin^2(x/2)$ (stabil)")
    ax_b.set_title("Ausl\u00f6schung (IEEE-754)", fontsize=9.2)
    ax_b.set_xlabel("Argument $x$ [rad]")
    ax_b.set_ylabel("Relativer Fehler [-]")
    ax_b.set_xlim(1e-9, 1e-1)
    ax_b.set_ylim(1e-17, 5.0)
    _place_external_legend(ax_b, ncol=1, fontsize=7.0, y_anchor=-0.34)

    # Panel C: Sampling and aliasing (9 Hz signal sampled at 10 Hz -> -1 Hz alias)
    f_sig = 9.0
    f_samp = 10.0
    t_cont = np.linspace(0.0, 1.0, 1000)
    t_samples = np.arange(0.0, 1.0 + 1e-12, 1.0 / f_samp)
    y_true = np.sin(2.0 * np.pi * f_sig * t_cont)
    y_samp = np.sin(2.0 * np.pi * f_sig * t_samples)
    y_alias = -np.sin(2.0 * np.pi * 1.0 * t_cont)

    ax_c.plot(t_cont, y_true, color=PALETTE["sky"], lw=1.35, label="Originalsignal ($f = 9$ Hz)")
    ax_c.plot(
        t_cont,
        y_alias,
        "--",
        color=PALETTE["orange"],
        lw=1.8,
        label="Alias-Signal ($f_{\\mathrm{alias}} = 1$ Hz)",
    )
    ax_c.scatter(
        t_samples,
        y_samp,
        color=PALETTE["navy"],
        s=36,
        zorder=5,
        clip_on=False,
        label="Abtastpunkte ($f_{\\mathrm{s}} = 10$ Hz $< 2f$)",
    )
    ax_c.set_title("Abtasttheorem nach Nyquist-Shannon: Aliasing-Effekt", fontsize=9.5)
    ax_c.set_xlabel("Zeit $t$ [s]")
    ax_c.set_ylabel("Amplitude $y$ [-]")
    ax_c.set_xlim(-0.03, 1.03)
    ax_c.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_c.set_ylim(-1.25, 1.25)
    _place_external_legend(ax_c, ncol=3, fontsize=7.2, y_anchor=-0.31)
    format_de_axis(ax_c)

    _label_grid_panels(ax_a, ax_b, ax_c)

    fig_id = "fig_I_03_numerics_foundations"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="Mathematische Grundlagen des wissenschaftlichen Rechnens",
        description="Rundung vs. Trunkierung, Ausl\u00f6schung und Aliasing",
    )
    min_fwd_idx = int(np.argmin(err_fwd))
    min_cen_idx = int(np.argmin(err_cen))
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_03",
        chapter="I.3",
        solver_id="ieee754_decimal+analytic",
        input_data_paths="book/figures/band1/generate_band1_figures.py",
        title="Grundlagen des wissenschaftlichen Rechnens",
        description="Differenzenfehler, Ausloeschung und Nyquist-Aliasing",
    )
    summary = {
        "fd_fwd_opt_h": float(hs[min_fwd_idx]),
        "fd_fwd_min_err": float(err_fwd[min_fwd_idx]),
        "fd_cen_opt_h": float(hs[min_cen_idx]),
        "fd_cen_min_err": float(err_cen[min_cen_idx]),
        "cancel_naive_err_1e7": float(rel_naive[int(np.argmin(np.abs(xs - 1e-7)))]),
        "layout": layout_report,
    }
    return meta, summary


# ---------------------------------------------------------------------------
# Figure I.4: State Space, Phase Portraits & Linearization Limits
# ---------------------------------------------------------------------------
def build_fig_04() -> tuple[FigureMetadata, dict[str, Any]]:
    fig, (ax_a, ax_b, ax_c) = _make_grid_figure(aspect=0.96)

    # Panel A: Phase portrait of damped oscillator (spiral vs node)
    m_mass, k_spring = 2.0, 8.0
    xg, vg = np.meshgrid(np.linspace(-1.3, 1.3, 13), np.linspace(-2.6, 2.6, 13))
    u_vec = vg
    v_vec = -(k_spring / m_mass) * xg - (0.8 / m_mass) * vg
    norm_vec = np.hypot(u_vec, v_vec) + 1e-12
    ax_a.quiver(
        xg,
        vg,
        u_vec / norm_vec,
        v_vec / norm_vec,
        color=PALETTE["slate"],
        alpha=0.58,
        scale=22,
        width=0.0046,
    )
    for c_val, col, label in (
        (0.8, PALETTE["blue"], "Strudel ($c=0{,}8$, $\\lambda_{1,2}=-0{,}2\\pm 1{,}99\\mathrm{i}$)"),
        (10.0, PALETTE["orange"], "Knoten ($c=10$, $\\lambda_1=-1, \\lambda_2=-4$)"),
    ):
        ivp = InitialValueProblem(
            lambda _t, s, cv=c_val: (s[1], -(k_spring / m_mass) * s[0] - (cv / m_mass) * s[1]),
            0.0,
            (1.1, 1.5),
            12.0,
            name="phase-osc",
            autonomous=True,
        )
        res = rk45(ivp, rtol=1e-8, atol=1e-10, max_step=0.04)
        ax_a.plot(
            [s[0] for s in res.states],
            [s[1] for s in res.states],
            color=col,
            lw=1.7,
            label=label,
        )
    ax_a.scatter([0.0], [0.0], color=PALETTE["ink"], s=25, zorder=5)
    ax_a.set_title("Strudel vs. Knoten", fontsize=9.2)
    ax_a.set_xlabel("Auslenkung $q$ [m]")
    ax_a.set_ylabel("Geschwindigkeit $v$ [m/s]")
    ax_a.set_xlim(-1.35, 1.35)
    ax_a.set_ylim(-2.7, 2.7)
    _place_external_legend(ax_a, ncol=1, fontsize=6.7, y_anchor=-0.34)
    format_de_axis(ax_a)

    # Panel B: Nonlinear pendulum phase portrait with separatrix
    g_acc, length = 9.81, 1.0
    omega0 = math.sqrt(g_acc / length)
    phi_grid = np.linspace(-1.4 * math.pi, 1.4 * math.pi, 200)
    sep = 2.0 * omega0 * np.cos(0.5 * phi_grid)
    ax_b.plot(
        np.degrees(phi_grid),
        sep,
        color=PALETTE["orange"],
        lw=1.6,
        ls="--",
        label="Separatrix",
    )
    ax_b.plot(np.degrees(phi_grid), -sep, color=PALETTE["orange"], lw=1.6, ls="--")

    for idx, (phi_init, v_init, t_end) in enumerate(
        ((0.9, 0.0, 2.13), (2.2, 0.0, 2.89), (-4.4, 7.2, 2.4), (4.4, -7.2, 2.4))
    ):
        ivp = InitialValueProblem(
            lambda _t, s: (s[1], -(g_acc / length) * math.sin(s[0])),
            0.0,
            (phi_init, v_init),
            t_end,
            name="pend-phase",
            autonomous=True,
        )
        res = rk45(ivp, rtol=1e-8, atol=1e-10, max_step=0.02)
        col = PALETTE["blue"] if v_init == 0.0 else PALETTE["green"]
        lbl = "Libration (geschlossen)" if idx == 0 else ("Rotation (offen)" if idx == 2 else None)
        ax_b.plot(
            np.degrees([s[0] for s in res.states]),
            [s[1] for s in res.states],
            color=col,
            lw=1.5,
            label=lbl,
        )
    ax_b.scatter([0.0], [0.0], color=PALETTE["ink"], s=25, zorder=5)
    ax_b.scatter([-180.0, 180.0], [0.0, 0.0], color=PALETTE["orange"], marker="x", s=36, zorder=5)
    ax_b.set_title("Pendel-Phasenportr\u00e4t", fontsize=9.2)
    ax_b.set_xlabel("Winkel $\\varphi$ [\u00b0]")
    ax_b.set_ylabel("Winkelgeschw. $\\dot{\\varphi}$ [rad/s]")
    ax_b.set_xlim(-250.0, 250.0)
    ax_b.set_ylim(-9.0, 9.0)
    _place_external_legend(ax_b, ncol=2, fontsize=6.7, y_anchor=-0.34)
    format_de_axis(ax_b)

    # Panel C: Divergence between nonlinear and linearized pendulum over initial angles
    angles_deg = [10.0, 45.0, 120.0]
    cols_c = [PALETTE["green"], PALETTE["blue"], PALETTE["orange"]]
    final_diffs: dict[str, float] = {}
    for deg, col in zip(angles_deg, cols_c):
        rad0 = math.radians(deg)
        ivp = InitialValueProblem(
            lambda _t, s: (s[1], -(g_acc / length) * math.sin(s[0])),
            0.0,
            (rad0, 0.0),
            6.0,
            name=f"pend-lin-{deg}",
            autonomous=True,
        )
        res = rk45(ivp, rtol=1e-9, atol=1e-11, max_step=0.02)
        t_arr = np.array(res.times)
        phi_nl = np.array([s[0] for s in res.states])
        phi_lin = rad0 * np.cos(omega0 * t_arr)
        rel_dev = np.degrees(np.abs(phi_nl - phi_lin))
        end_str = f"{rel_dev[-1]:.1f}".replace(".", ",")
        ax_c.semilogy(
            t_arr,
            np.maximum(rel_dev, 1e-4),
            color=col,
            lw=1.7,
            label=f"$\\varphi_0 = {int(deg)}^\\circ$ (Endabw. {end_str}\u00b0)",
        )
        final_diffs[f"deg_{int(deg)}_max_err_deg"] = round(float(np.max(rel_dev)), 3)

    ax_c.set_title("G\u00fcltigkeitsgrenze der Linearisierung: $|\\varphi_{\\mathrm{NL}}(t) - \\varphi_{\\mathrm{lin}}(t)|$", fontsize=9.5)
    ax_c.set_xlabel("Zeit $t$ [s]")
    ax_c.set_ylabel("Abweichung [\u00b0]")
    ax_c.set_xlim(0.0, 6.0)
    ax_c.set_ylim(1e-3, 1.5e3)
    _place_external_legend(ax_c, ncol=3, fontsize=7.2, y_anchor=-0.31)
    format_de_axis(ax_c, axis="x")

    _label_grid_panels(ax_a, ax_b, ax_c)

    fig_id = "fig_I_04_state_space_phase"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="Zustandsraum und Phasenportr\u00e4ts",
        description="Phasenportr\u00e4t ged\u00e4mpfter Schwinger, Pendel-Separatrix, Linearisierungsgrenze",
    )
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_04",
        chapter="I.4",
        solver_id="rk45",
        input_data_paths="argesim_benchmarks/solvers/explicit.py",
        title="Zustandsraum und Phasenportraets",
        description="Strudel/Knoten, Pendel-Separatrix und Linearisierungsabweichung",
    )
    final_diffs["layout"] = layout_report  # type: ignore[assignment]
    return meta, final_diffs


# ---------------------------------------------------------------------------
# Figure I.5: Explicit One-Step ODE Solvers & Convergence Orders
# ---------------------------------------------------------------------------
def build_fig_05() -> tuple[FigureMetadata, dict[str, Any]]:
    fig, (ax_a, ax_b, ax_c) = _make_grid_figure(aspect=0.96)

    # Exact ODE matching Ch. I.5 Level D: y' = -2*y, y(0)=1 -> y(t) = exp(-2*t)
    def exact_y(t: float) -> float:
        return math.exp(-2.0 * t)

    t_end = 1.0
    ode_ivp = InitialValueProblem(
        lambda _t, y: (-2.0 * y[0],),
        0.0,
        (1.0,),
        t_end,
        name="conv-test-ode",
        autonomous=True,
    )

    # Panel A: Trajectory comparison at coarse step h = 0.25 (Level D)
    h_coarse = 0.25
    t_dense = np.linspace(0.0, t_end, 250)
    y_dense = np.array([exact_y(t) for t in t_dense])
    r_eu = euler(ode_ivp, h_coarse)
    t_hn, s_hn, _ = _heun_solve(ode_ivp, h_coarse)
    r_rk = rk4(ode_ivp, h_coarse)

    ax_a.plot(t_dense, y_dense, color=PALETTE["ink"], lw=1.8, label="Exakt")
    ax_a.plot(
        r_eu.times,
        [s[0] for s in r_eu.states],
        "s--",
        ms=3.5,
        color=PALETTE["orange"],
        label="Euler ($p=1$)",
    )
    ax_a.plot(
        t_hn,
        [s[0] for s in s_hn],
        "^:",
        ms=4.0,
        color=PALETTE["green"],
        label="Heun ($p=2$)",
    )
    ax_a.plot(
        r_rk.times,
        [s[0] for s in r_rk.states],
        "o-",
        ms=3.2,
        lw=1.3,
        color=PALETTE["blue"],
        label="RK4 ($p=4$)",
    )
    ax_a.set_title("Grobschritt ($h = 0{,}25$ s)", fontsize=9.2)
    ax_a.set_xlabel("Zeit $t$ [s]")
    ax_a.set_ylabel("Zustand $y(t)$ [-]")
    ax_a.set_xlim(0.0, t_end)
    ax_a.set_ylim(0.0, 1.08)
    _place_external_legend(ax_a, ncol=2, fontsize=6.9, y_anchor=-0.34)
    format_de_axis(ax_a)

    # Panel B: Empirical convergence order (log-log error vs h)
    hs = [0.25 / (2**k) for k in range(7)]
    y_ref = exact_y(t_end)
    err_eu, evals_eu = [], []
    err_hn, evals_hn = [], []
    err_rk, evals_rk = [], []
    for h_val in hs:
        re_ = euler(ode_ivp, h_val)
        err_eu.append(abs(re_.final_state[0] - y_ref))
        evals_eu.append(re_.stats.rhs_evaluations)

        _, sh_, ev_h = _heun_solve(ode_ivp, h_val)
        err_hn.append(abs(sh_[-1][0] - y_ref))
        evals_hn.append(ev_h)

        rr_ = rk4(ode_ivp, h_val)
        err_rk.append(max(abs(rr_.final_state[0] - y_ref), 1e-16))
        evals_rk.append(rr_.stats.rhs_evaluations)

    ax_b.loglog(hs, err_eu, "s-", color=PALETTE["orange"], lw=1.6, label="Euler (Ordnung $1$)")
    ax_b.loglog(hs, err_hn, "^-", color=PALETTE["green"], lw=1.6, label="Heun (Ordnung $2$)")
    ax_b.loglog(hs, err_rk, "o-", color=PALETTE["blue"], lw=1.6, label="RK4 (Ordnung $4$)")
    h_arr = np.array(hs)
    ax_b.loglog(h_arr, 0.35 * h_arr, ":", color=PALETTE["orange"], lw=1.0, alpha=0.8)
    ax_b.loglog(h_arr, 0.45 * h_arr**2, ":", color=PALETTE["green"], lw=1.0, alpha=0.8)
    ax_b.loglog(h_arr, 0.25 * h_arr**4, ":", color=PALETTE["blue"], lw=1.0, alpha=0.8)
    ax_b.set_title("Konvergenzordnung ($t = 1{,}0$ s)", fontsize=9.2)
    ax_b.set_xlabel("Schrittweite $h$ [s]")
    ax_b.set_ylabel("Globaler Fehler $|e(1{,}0)|$ [-]")
    ax_b.set_ylim(1e-14, 1.0)
    _place_external_legend(ax_b, ncol=2, fontsize=6.9, y_anchor=-0.34)

    # Panel C: Work-precision diagram (error vs RHS evaluations)
    ax_c.loglog(evals_eu, err_eu, "s-", color=PALETTE["orange"], lw=1.65, label="Euler ($1$ Ausw./Schritt)")
    ax_c.loglog(evals_hn, err_hn, "^-", color=PALETTE["green"], lw=1.65, label="Heun ($2$ Ausw./Schritt)")
    ax_c.loglog(evals_rk, err_rk, "o-", color=PALETTE["blue"], lw=1.65, label="RK4 ($4$ Ausw./Schritt)")
    ax_c.set_title("Aufwands-Genauigkeits-Diagramm (Work-Precision)", fontsize=9.5)
    ax_c.set_xlabel("Anzahl Funktionsauswertungen (RHS) [-]")
    ax_c.set_ylabel("Globaler Endfehler $|e(1{,}0)|$ [-]")
    ax_c.set_ylim(1e-15, 1.0)
    _place_external_legend(ax_c, ncol=3, fontsize=7.2, y_anchor=-0.31)

    _label_grid_panels(ax_a, ax_b, ax_c)

    slope_eu = math.log(err_eu[1] / err_eu[5]) / math.log(hs[1] / hs[5])
    slope_hn = math.log(err_hn[1] / err_hn[5]) / math.log(hs[1] / hs[5])
    slope_rk = math.log(err_rk[1] / err_rk[5]) / math.log(hs[1] / hs[5])

    fig_id = "fig_I_05_explicit_ode_convergence"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="Explizite Einschrittverfahren und Konvergenz",
        description="Euler, Heun und RK4 Grobschrittvergleich, Konvergenzordnung und Work-Precision",
    )
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_05",
        chapter="I.5",
        solver_id="euler+heun+rk4",
        input_data_paths="argesim_benchmarks/solvers/explicit.py",
        title="Explizite Einschrittverfahren",
        description="Euler, Heun, RK4 Fehlerkonvergenz und Work-Precision",
    )
    summary = {
        "observed_slope_euler": round(slope_eu, 3),
        "observed_slope_heun": round(slope_hn, 3),
        "observed_slope_rk4": round(slope_rk, 3),
        "err_euler_h04": round(err_eu[0], 6),
        "err_rk4_h04": round(err_rk[0], 7),
        "layout": layout_report,
    }
    return meta, summary


# ---------------------------------------------------------------------------
# Figure I.5b: Normalized Phase Circle, Tangent Euler Step & Energy Drift
# ---------------------------------------------------------------------------
def build_fig_05b() -> tuple[FigureMetadata, dict[str, Any]]:
    width_in, height_in = apply_book_style(width_frac=1.0, aspect=0.66)
    matplotlib.rcParams["axes.labelpad"] = 5.5
    fig = plt.figure(figsize=(width_in, height_in), constrained_layout=True)
    fig.set_constrained_layout_pads(w_pad=0.06, h_pad=0.06, hspace=0.10, wspace=0.08)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.25])
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])

    # Panel A: Normalized phase plane unit circle and outward Euler steps
    theta = np.linspace(0.0, 2.0 * np.pi, 400)
    ax_a.plot(
        np.cos(theta),
        np.sin(theta),
        color=PALETTE["ink"],
        lw=1.7,
        label="Exakt ($\\xi^2 + \\eta^2 = 1$)",
    )
    ax_a.axhline(0.0, color=PALETTE["slate"], lw=0.6, alpha=0.5)
    ax_a.axvline(0.0, color=PALETTE["slate"], lw=0.6, alpha=0.5)

    hw = 0.45
    z_pts = [(1.0, 0.0)]
    for _ in range(5):
        qh, vh = z_pts[-1]
        z_pts.append((qh + hw * vh, vh - hw * qh))
    z_arr = np.array(z_pts)
    ax_a.plot(
        z_arr[:, 0],
        z_arr[:, 1],
        "o-",
        ms=4.0,
        lw=1.4,
        color=PALETTE["orange"],
        label="Euler ($h\\omega = 0{,}45$)",
    )
    # Highlight the first orthogonal step triangle (0,0) -> (1,0) -> (1,-hw)
    ax_a.plot([0.0, 1.0], [0.0, 0.0], color=PALETTE["blue"], lw=1.4)
    ax_a.plot([0.0, 1.0], [0.0, -hw], "--", color=PALETTE["blue"], lw=1.2)
    sq = 0.09
    ax_a.plot([1.0 - sq, 1.0 - sq, 1.0], [0.0, -sq, -sq], color=PALETTE["blue"], lw=1.0)
    ax_a.text(0.45, 0.14, "$\\mathbf{w}_0$", color=PALETTE["blue"], fontsize=8.0, ha="center")
    ax_a.text(1.12, -0.22, "$h\\omega$", color=PALETTE["orange"], fontsize=8.0, va="center")
    ax_a.text(
        1.05,
        -1.22,
        "$\\sqrt{1+(h\\omega)^2}$",
        color=PALETTE["blue"],
        fontsize=7.3,
        ha="left",
        va="top",
    )
    ax_a.annotate(
        "",
        xy=(0.50, -0.50 * hw),
        xycoords="data",
        xytext=(1.05, -1.20),
        textcoords="data",
        arrowprops={"arrowstyle": "->", "color": PALETTE["blue"], "lw": 0.9},
    )

    ax_a.set_aspect("equal", adjustable="box")
    ax_a.set_xlim(-1.45, 2.05)
    ax_a.set_ylim(-1.65, 1.55)
    ax_a.set_title("Normierter Phasenraum", fontsize=9.0)
    ax_a.set_xlabel("Normierte Auslenkung $\\xi$ [-]")
    ax_a.set_ylabel("Normierte Geschw. $\\eta$ [-]")
    _place_external_legend(ax_a, ncol=1, fontsize=7.0, y_anchor=-0.31)
    format_de_axis(ax_a)

    # Panel B: Undamped LB-01 energy ratio E(t)/E0 over [0, 10 s]
    k_val, m_val = 8.0, 2.0
    q0, v0 = 0.25, 0.0
    e0 = 0.5 * k_val * q0**2
    lb01_ivp = InitialValueProblem(
        lambda _t, s: (s[1], -(k_val / m_val) * s[0]),
        0.0,
        (q0, v0),
        10.0,
        name="lb01-undamped-energy",
        autonomous=True,
    )
    r_eu05 = euler(lb01_ivp, 0.05)
    r_eu01 = euler(lb01_ivp, 0.01)
    r_rk4 = rk4(lb01_ivp, 0.05)
    r_rk45_coarse = rk45(lb01_ivp, rtol=1e-4, atol=1e-7)

    def _energy_ratio(res):
        return np.array(
            [(0.5 * k_val * s[0] ** 2 + 0.5 * m_val * s[1] ** 2) / e0 for s in res.states]
        )

    e_eu05 = _energy_ratio(r_eu05)
    e_eu01 = _energy_ratio(r_eu01)
    e_rk4 = _energy_ratio(r_rk4)
    e_rk45c = _energy_ratio(r_rk45_coarse)

    ax_b.axhline(1.0, color=PALETTE["ink"], lw=1.5, label="Exakt ($E/E_0 = 1$)")
    ax_b.plot(r_eu05.times, e_eu05, color=PALETTE["orange"], lw=1.7, label="Euler ($h=0{,}05$ s)")
    ax_b.plot(
        r_eu01.times,
        e_eu01,
        "--",
        color=PALETTE["blue"],
        lw=1.6,
        label="Euler ($h=0{,}01$ s)",
    )
    ax_b.plot(
        r_rk4.times,
        e_rk4,
        ":",
        color=PALETTE["green"],
        lw=1.7,
        label="RK4 ($h=0{,}05$ s, $-0{,}0003\\%$)",
    )
    ax_b.plot(
        r_rk45_coarse.times,
        e_rk45c,
        "-.",
        color=PALETTE["purple"],
        lw=1.3,
        label="RK45 ($\\mathrm{rtol}=10^{-4}$, $-0{,}04\\%$)",
    )
    ax_b.axvline(1.0, color=PALETTE["slate"], ls="--", lw=1.0, alpha=0.8)
    ax_b.text(
        1.85,
        6.8,
        "Intervall $[0, 1$ s$]$:\n$E \\to E_0$ f\u00fcr $h \\to 0$",
        fontsize=7.0,
        color=PALETTE["slate"],
        va="center",
        ha="left",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": PALETTE["grid"], "lw": 0.8},
    )
    ax_b.annotate(
        "",
        xy=(1.02, 6.8),
        xytext=(1.82, 6.8),
        arrowprops={"arrowstyle": "->", "color": PALETTE["slate"], "lw": 0.9},
    )
    ax_b.text(
        2.5,
        4.6,
        "Langzeitdrift\nf\u00fcr festes $h > 0$",
        fontsize=7.1,
        color=PALETTE["orange"],
        ha="left",
        va="center",
    )
    ax_b.set_title("Konvergenz vs. Langzeitdrift (LB-01)", fontsize=9.0)
    ax_b.set_xlabel("Zeit $t$ [s]")
    ax_b.set_ylabel("Normierte Energie $E(t)/E_0$ [-]")
    ax_b.set_xlim(0.0, 10.0)
    ax_b.set_ylim(0.5, 8.2)
    _place_external_legend(ax_b, ncol=2, fontsize=6.7, y_anchor=-0.31)
    format_de_axis(ax_b)

    for ax, lbl, x_title in ((ax_a, "A", 0.12), (ax_b, "B", 0.09)):
        title_text = ax.get_title()
        if title_text:
            ax.set_title("")
            ax.set_title(title_text, loc="left", x=x_title, fontsize=9.2, pad=6.0)
        label_panels([ax], lbl, x=0.0, y=1.03, ha="left")

    fig_id = "fig_I_05b_euler_phase_energy"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="Euler-Phasenkreis und Energiedrift",
        description="Normierter Phasenraum und Langzeit-Energiewachstum am Federwagen LB-01",
    )
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_05b",
        chapter="I.5",
        solver_id="euler+rk4+rk45",
        input_data_paths="argesim_benchmarks/solvers/explicit.py",
        title="Phasenkreis und Energiedrift",
        description="Normierter Phasenraum, Tangentenfehler und Langzeitdrift",
    )
    summary = {
        "euler_h005_ratio_10s": round(float(e_eu05[-1]), 6),
        "euler_h001_ratio_10s": round(float(e_eu01[-1]), 6),
        "rk4_h005_ratio_10s": round(float(e_rk4[-1]), 8),
        "rk45_coarse_ratio_10s": round(float(e_rk45c[-1]), 8),
        "layout": layout_report,
    }
    return meta, summary


# ---------------------------------------------------------------------------
# Figure I.6: Adaptive Runge-Kutta Methods (BS3(2) & DP5(4) on Kepler Orbit)
# ---------------------------------------------------------------------------
def build_fig_06() -> tuple[FigureMetadata, dict[str, Any]]:
    fig, (ax_a, ax_b, ax_c) = _make_grid_figure(aspect=0.96)

    ecc = 0.65
    y0_kep = (1.0 - ecc, 0.0, 0.0, math.sqrt((1.0 + ecc) / (1.0 - ecc)))
    t_period = 2.0 * math.pi

    def kepler_rhs(_t: float, s: tuple[float, ...]) -> tuple[float, ...]:
        qx, qy, vx, vy = s
        r2 = qx * qx + qy * qy
        inv_r3 = r2 ** (-1.5)
        return (vx, vy, -qx * inv_r3, -qy * inv_r3)

    kep_ivp = InitialValueProblem(
        kepler_rhs, 0.0, y0_kep, t_period, name="kepler-e065", autonomous=True
    )
    res_rk23 = rk23(kep_ivp, rtol=1e-5, atol=1e-8)
    res_rk45 = rk45(kep_ivp, rtol=1e-5, atol=1e-8)

    # Panel A: Adaptive step sizes h_k over one period
    t_mid_23 = 0.5 * (np.array(res_rk23.times[:-1]) + np.array(res_rk23.times[1:]))
    h_23 = np.diff(res_rk23.times)
    t_mid_45 = 0.5 * (np.array(res_rk45.times[:-1]) + np.array(res_rk45.times[1:]))
    h_45 = np.diff(res_rk45.times)

    ax_a.semilogy(t_mid_23, h_23, ".-", ms=3.5, color=PALETTE["green"], lw=1.3, label="RK23 (BS3(2))")
    ax_a.semilogy(t_mid_45, h_45, "o-", ms=3.2, color=PALETTE["blue"], lw=1.6, label="RK45 (DP5(4))")
    ax_a.set_title("Schrittweite $h_k$ ($e = 0{,}65$)", fontsize=9.2)
    ax_a.set_xlabel("Zeit $t$ [-]")
    ax_a.set_ylabel("Schrittweite $h_k$ [-]")
    ax_a.set_xlim(0.0, t_period)
    ax_a.set_ylim(5e-3, 1.0)
    _place_external_legend(ax_a, ncol=2, fontsize=7.0, y_anchor=-0.34)
    format_de_axis(ax_a, axis="x")

    # Panel B: Orbit in configuration space showing adaptive sample placement
    qx_45 = np.array([s[0] for s in res_rk45.states])
    qy_45 = np.array([s[1] for s in res_rk45.states])
    ax_b.plot(qx_45, qy_45, color=PALETTE["blue"], lw=1.4, label="Bahnkurve")
    ax_b.scatter(
        qx_45,
        qy_45,
        color=PALETTE["orange"],
        s=18,
        zorder=4,
        label=f"RK45-St\u00fctzstellen ($N={res_rk45.stats.accepted_steps}$)",
    )
    ax_b.scatter([0.0], [0.0], color=PALETTE["ink"], marker="*", s=70, zorder=5, label="Zentralmasse")
    ax_b.set_title("Orbit: Perihel vs. Aphel", fontsize=9.2)
    ax_b.set_xlabel("Koordinate $q_x$ [-]")
    ax_b.set_ylabel("Koordinate $q_y$ [-]")
    ax_b.set_xlim(-1.95, 0.65)
    ax_b.set_ylim(-1.05, 1.05)
    ax_b.set_aspect("equal", adjustable="box")
    _place_external_legend(ax_b, ncol=2, fontsize=6.7, y_anchor=-0.34)
    format_de_axis(ax_b)

    # Panel C: Work-precision comparison (rk4 fixed vs rk23 vs rk45)
    tols = [1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 1e-8]
    wp_23_e, wp_23_err = [], []
    wp_45_e, wp_45_err = [], []
    for tol in tols:
        r2 = rk23(kep_ivp, rtol=tol, atol=tol * 1e-3)
        r5 = rk45(kep_ivp, rtol=tol, atol=tol * 1e-3)
        e2 = math.sqrt(sum((a - b) ** 2 for a, b in zip(r2.final_state, y0_kep)))
        e5 = math.sqrt(sum((a - b) ** 2 for a, b in zip(r5.final_state, y0_kep)))
        wp_23_e.append(r2.stats.rhs_evaluations)
        wp_23_err.append(max(e2, 1e-15))
        wp_45_e.append(r5.stats.rhs_evaluations)
        wp_45_err.append(max(e5, 1e-15))

    wp_rk4_e, wp_rk4_err = [], []
    for n_steps in (80, 160, 320, 640, 1280):
        r4 = rk4(kep_ivp, t_period / n_steps)
        e4 = math.sqrt(sum((a - b) ** 2 for a, b in zip(r4.final_state, y0_kep)))
        wp_rk4_e.append(r4.stats.rhs_evaluations)
        wp_rk4_err.append(max(e4, 1e-15))

    ax_c.loglog(wp_rk4_e, wp_rk4_err, "^--", color=PALETTE["orange"], lw=1.6, label="RK4 (feste Schrittweite)")
    ax_c.loglog(wp_23_e, wp_23_err, "s-", color=PALETTE["green"], lw=1.6, label="RK23 adaptiv (BS3(2))")
    ax_c.loglog(wp_45_e, wp_45_err, "o-", color=PALETTE["blue"], lw=1.7, label="RK45 adaptiv (DP5(4), FSAL)")
    ax_c.set_title("Work-Precision auf Kepler-Orbit ($t = 2\\pi$, Periodenfehler)", fontsize=9.5)
    ax_c.set_xlabel("Anzahl RHS-Auswertungen [-]")
    ax_c.set_ylabel("Endfehler $\\|y(2\\pi) - y(0)\\|_2$ [-]")
    ax_c.set_ylim(1e-10, 5.0)
    _place_external_legend(ax_c, ncol=3, fontsize=7.2, y_anchor=-0.31)

    _label_grid_panels(ax_a, ax_b, ax_c)

    fig_id = "fig_I_06_adaptive_rk"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="Adaptive Runge-Kutta-Verfahren",
        description="Schrittweitenverlauf, Orbit-St\u00fctzstellen und Work-Precision auf Kepler-Orbit",
    )
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_06",
        chapter="I.6",
        solver_id="rk23+rk45+rk4",
        input_data_paths=(
            "argesim_benchmarks/solvers/embedded23.py;"
            "argesim_benchmarks/solvers/explicit.py"
        ),
        title="Adaptive Runge-Kutta-Verfahren",
        description="Kepler-Orbit Schrittweitenadaption und Work-Precision",
    )
    summary = {
        "rk23_accepted_1e5": res_rk23.stats.accepted_steps,
        "rk23_rejected_1e5": res_rk23.stats.rejected_steps,
        "rk45_accepted_1e5": res_rk45.stats.accepted_steps,
        "rk45_rejected_1e5": res_rk45.stats.rejected_steps,
        "rk45_h_ratio": round(float(np.max(h_45) / np.min(h_45)), 2),
        "layout": layout_report,
    }
    return meta, summary


# ---------------------------------------------------------------------------
# Figure I.7: Stability Regions, Stiffness & Implicit ESDIRK32 vs RK45 on C01
# ---------------------------------------------------------------------------
def _esdirk32_amp(z: np.ndarray) -> np.ndarray:
    """Exact stability function R(z) of Kvaerno's ESDIRK 3/2a in embedded23.py."""
    gamma = 0.435866521508459
    a21 = gamma
    a31, a32 = 0.490563388421781, 0.073570090069760
    a41, a42, a43 = 0.308809969976747, 1.490563388421781, -1.235239879906987
    denom = 1.0 - z * gamma
    y1 = 1.0
    k1 = 1.0
    y2 = (y1 + z * a21 * k1) / denom
    k2 = y2
    y3 = (y1 + z * (a31 * k1 + a32 * k2)) / denom
    k3 = y3
    y4 = (y1 + z * (a41 * k1 + a42 * k2 + a43 * k3)) / denom
    return y4


def build_fig_07() -> tuple[FigureMetadata, dict[str, Any]]:
    fig, (ax_a, ax_b, ax_c) = _make_grid_figure(aspect=0.96)

    # Panel A: Stability regions in complex plane z = h*lambda
    # Fine grid preserves genuine disconnected ESDIRK32 stability island around Re(z) ~ 1.5
    re = np.linspace(-4.2, 4.4, 640)
    im = np.linspace(-3.2, 3.2, 480)
    rr, ii = np.meshgrid(re, im)
    zz = rr + 1j * ii

    r_euler = np.abs(1.0 + zz)
    r_rk4 = np.abs(1.0 + zz + 0.5 * zz**2 + (1.0 / 6.0) * zz**3 + (1.0 / 24.0) * zz**4)
    r_esdirk = np.abs(_esdirk32_amp(zz))

    ax_a.contourf(re, im, r_esdirk, levels=[0.0, 1.0], colors=[PALETTE["grid"]], alpha=0.55)
    ax_a.contour(re, im, r_esdirk, levels=[1.0], colors=[PALETTE["green"]], linewidths=1.5, linestyles="-")
    ax_a.contourf(re, im, r_rk4, levels=[0.0, 1.0], colors=[PALETTE["sky"]], alpha=0.35)
    ax_a.contour(re, im, r_rk4, levels=[1.0], colors=[PALETTE["blue"]], linewidths=1.6)
    ax_a.contourf(re, im, r_euler, levels=[0.0, 1.0], colors=[PALETTE["amber"]], alpha=0.35)
    ax_a.contour(re, im, r_euler, levels=[1.0], colors=[PALETTE["orange"]], linewidths=1.6, linestyles="--")

    ax_a.plot([], [], color=PALETTE["orange"], ls="--", lw=1.6, label="Expl. Euler")
    ax_a.plot([], [], color=PALETTE["blue"], lw=1.6, label="RK4")
    ax_a.plot([], [], color=PALETTE["green"], lw=1.6, label="ESDIRK32 (L-stabil)")
    ax_a.axhline(0.0, color=PALETTE["slate"], lw=0.7, alpha=0.6)
    ax_a.axvline(0.0, color=PALETTE["slate"], lw=0.7, alpha=0.6)
    ax_a.text(
        2.10,
        -1.65,
        "Nullstellen-Insel\n$|R(z)| \\leq 1$\n($\\mathrm{Re}(z) \\approx 1{,}5$)",
        fontsize=7.3,
        fontweight="bold",
        color="#065F46",
        ha="left",
        va="center",
    )
    ax_a.annotate(
        "",
        xy=(1.50, -0.05),
        xytext=(2.08, -1.25),
        arrowprops={"arrowstyle": "->", "color": "#065F46", "lw": 1.1},
    )
    ax_a.set_title("Stabilit\u00e4tsgebiete $|R(z)| \\leq 1$", fontsize=9.2)
    ax_a.set_xlabel("$\\mathrm{Re}(z) = \\mathrm{Re}(h\\lambda)$ [-]")
    ax_a.set_ylabel("$\\mathrm{Im}(z) = \\mathrm{Im}(h\\lambda)$ [-]")
    ax_a.set_xlim(-4.2, 4.4)
    ax_a.set_ylim(-3.2, 3.2)
    _place_external_legend(ax_a, ncol=3, fontsize=7.1, y_anchor=-0.34)
    format_de_axis(ax_a)

    # Panel B: Stiff test ODE y' = -500*(y - cos(t)) - sin(t), y(0)=2
    lam = 500.0
    stiff_ivp = InitialValueProblem(
        lambda t, y: (-lam * (y[0] - math.cos(t)) - math.sin(t),),
        0.0,
        (2.0,),
        0.05,
        name="stiff-dahlquist",
    )
    t_exact = np.linspace(0.0, 0.05, 300)
    y_exact = np.cos(t_exact) + np.exp(-lam * t_exact)
    r_eu_stab = euler(stiff_ivp, 0.0036)
    r_eu_instab = euler(stiff_ivp, 0.00412)
    r_esd = esdirk32(stiff_ivp, rtol=1e-3, atol=1e-6)

    ax_b.plot(t_exact * 1e3, y_exact, color=PALETTE["ink"], lw=1.8, label="Exakt ($\\lambda = -500$)")
    ax_b.plot(
        np.array(r_eu_stab.times) * 1e3,
        [s[0] for s in r_eu_stab.states],
        "s--",
        ms=3.0,
        color=PALETTE["blue"],
        label="Euler ($h\\lambda=-1{,}80$, stabil)",
    )
    ax_b.plot(
        np.array(r_eu_instab.times) * 1e3,
        [s[0] for s in r_eu_instab.states],
        "^:",
        ms=3.4,
        color=PALETTE["orange"],
        label="Euler ($h\\lambda=-2{,}06$, instabil)",
    )
    ax_b.plot(
        np.array(r_esd.times) * 1e3,
        [s[0] for s in r_esd.states],
        "o-",
        ms=3.4,
        color=PALETTE["green"],
        label=f"ESDIRK32 ($N={r_esd.stats.accepted_steps}$ Schritte)",
    )
    ax_b.set_title("Steifheits-Instabilit\u00e4t (Euler)", fontsize=9.2)
    ax_b.set_xlabel("Zeit $t$ [ms]")
    ax_b.set_ylabel("Zustand $y(t)$ [-]")
    ax_b.set_xlim(0.0, 50.0)
    ax_b.set_ylim(-1.15, 5.25)
    _place_external_legend(ax_b, ncol=2, fontsize=6.7, y_anchor=-0.34)
    format_de_axis(ax_b)

    # Panel C: ARGESIM C01 stiffness comparison rk45 vs esdirk32 across rtol
    c01 = c01_problem()
    ref_c01 = solve_c01("rk45").final_state
    rtols = [1e-2, 1e-3, 1e-4, 1e-5, 1e-6]
    rk45_evals, rk45_errs = [], []
    esd_evals, esd_errs = [], []
    for rt in rtols:
        r_ex = rk45(c01, rtol=rt, atol=rt * 1e-3)
        r_im = esdirk32(c01, rtol=rt, atol=rt * 1e-3)
        e_ex = max(abs(a - b) for a, b in zip(r_ex.final_state, ref_c01))
        e_im = max(abs(a - b) for a, b in zip(r_im.final_state, ref_c01))
        rk45_evals.append(r_ex.stats.rhs_evaluations)
        rk45_errs.append(max(e_ex, 1e-10))
        esd_evals.append(r_im.stats.rhs_evaluations)
        esd_errs.append(max(e_im, 1e-10))

    ax_c.loglog(
        rk45_evals,
        rk45_errs,
        "o-",
        color=PALETTE["orange"],
        lw=1.7,
        label="RK45 explizit (Stabilit\u00e4tsbarriere $\\approx 19\\,000$ Ausw.)",
    )
    ax_c.loglog(
        esd_evals,
        esd_errs,
        "s-",
        color=PALETTE["green"],
        lw=1.7,
        label="ESDIRK32 implizit (L-stabil, frei von Schrittweiten-Deckel)",
    )
    ax_c.set_title("Steifes System ARGESIM C01: Aufwand RK45 vs. ESDIRK32", fontsize=9.5)
    ax_c.set_xlabel("RHS-Auswertungen (inkl. FD-Jacobi) [-]")
    ax_c.set_ylabel("Max. Endfehler bei $s=10$ [-]")
    ax_c.set_xlim(4e2, 4e4)
    ax_c.set_ylim(1e-7, 1e-1)
    _place_external_legend(ax_c, ncol=2, fontsize=7.0, y_anchor=-0.31)

    _label_grid_panels(ax_a, ax_b, ax_c)

    fig_id = "fig_I_07_stiffness_stability"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="Stabilit\u00e4t, Steifigkeit und implizite Solver",
        description="Stabilit\u00e4tsgebiete, Steifheitsgrenze und ARGESIM C01 RK45 vs. ESDIRK32",
    )
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_07",
        chapter="I.7",
        solver_id="euler+rk45+esdirk32+c01_lithium_cluster",
        input_data_paths=(
            "argesim_benchmarks/solvers/embedded23.py;"
            "argesim_benchmarks/solvers/explicit.py;"
            "argesim_benchmarks/models/c01_lithium_cluster.py"
        ),
        title="Stabilitaet und Steifigkeit",
        description="Stabilitaetsgebiete und Vergleich RK45 vs ESDIRK32 auf C01",
    )
    summary = {
        "c01_rk45_evals_rtol_1e3": rk45_evals[1],
        "c01_esdirk32_evals_rtol_1e3": esd_evals[1],
        "c01_rk45_evals_rtol_1e6": rk45_evals[4],
        "c01_esdirk32_evals_rtol_1e6": esd_evals[4],
        "layout": layout_report,
    }
    return meta, summary


# ---------------------------------------------------------------------------
# Figure I.8: DAEs, Constraints, Drift & Symplectic RATTLE
# ---------------------------------------------------------------------------
def build_fig_08() -> tuple[FigureMetadata, dict[str, Any]]:
    fig, (ax_a, ax_b, ax_c) = _make_grid_figure(aspect=0.96)

    g_acc = 9.81
    length = 1.0
    t_end = 40.0
    h_step = 0.02
    q0 = (1.0, 0.0)
    v0 = (0.0, 0.0)

    def idx1_rhs(_t: float, s: tuple[float, ...], alpha_b: float = 0.0, beta_b: float = 0.0) -> tuple[float, ...]:
        x, y, vx, vy = s
        g_pos = 0.5 * (x * x + y * y - length * length)
        g_vel = x * vx + y * vy
        denom = max(x * x + y * y, 1e-12)
        lam = (vx * vx + vy * vy - g_acc * y + 2.0 * alpha_b * g_vel + beta_b * beta_b * g_pos) / denom
        return (vx, vy, -lam * x, -g_acc - lam * y)

    ivp_idx1 = InitialValueProblem(idx1_rhs, 0.0, (*q0, *v0), t_end, name="pend-idx1", autonomous=True)
    ivp_baum = InitialValueProblem(
        lambda t, s: idx1_rhs(t, s, alpha_b=8.0, beta_b=8.0),
        0.0,
        (*q0, *v0),
        t_end,
        name="pend-baumgarte",
        autonomous=True,
    )

    res_eu = euler(ivp_idx1, h_step)
    res_rk4 = rk4(ivp_idx1, h_step)
    res_baum = rk4(ivp_baum, h_step)
    res_rattle = solve_rattle_pendulum(
        initial_position=q0, initial_velocity=v0, t_bound=t_end, step=h_step, length=length, gravity=g_acc
    )

    def _metrics(states: tuple[tuple[float, ...], ...]) -> tuple[np.ndarray, np.ndarray]:
        drift = np.array([abs(math.hypot(s[0], s[1]) - length) for s in states])
        energy = np.array([0.5 * (s[2] ** 2 + s[3] ** 2) + g_acc * s[1] for s in states])
        return drift, energy

    d_eu, e_eu = _metrics(res_eu.states)
    d_rk4, e_rk4 = _metrics(res_rk4.states)
    d_baum, e_baum = _metrics(res_baum.states)
    d_rat, e_rat = _metrics(res_rattle.differential)

    # Panel A: Constraint drift | |q| - l |
    ax_a.semilogy(res_eu.times, np.maximum(d_eu, 1e-16), color=PALETTE["orange"], lw=1.5, label="Index-1 Euler")
    ax_a.semilogy(res_rk4.times, np.maximum(d_rk4, 1e-16), color=PALETTE["blue"], lw=1.6, label="Index-1 RK4")
    ax_a.semilogy(res_baum.times, np.maximum(d_baum, 1e-16), color=PALETTE["amber"], lw=1.6, label="Baumgarte-RK4")
    ax_a.semilogy(
        res_rattle.times,
        np.maximum(d_rat, 1e-16),
        color=PALETTE["green"],
        lw=1.6,
        label="RATTLE (sympl.)",
    )
    ax_a.set_title("Zwangsbedingungs-Drift", fontsize=9.2)
    ax_a.set_xlabel("Zeit $t$ [s]")
    ax_a.set_ylabel("Positionsfehler [m]")
    ax_a.set_xlim(0.0, t_end)
    ax_a.set_ylim(5e-17, 2e1)
    _place_external_legend(ax_a, ncol=2, fontsize=6.7, y_anchor=-0.34)
    format_de_axis(ax_a, axis="x")

    # Panel B: Energy drift relative to m*g*l (E0 = 0 J)
    e_scale = g_acc * length
    rel_e_rk4 = e_rk4 / e_scale
    rel_e_baum = e_baum / e_scale
    rel_e_rat = e_rat / e_scale
    ax_b.plot(
        res_rk4.times,
        rel_e_rk4,
        color=PALETTE["blue"],
        lw=1.5,
        label="Index-1 RK4 (Energiedrift)",
    )
    ax_b.plot(
        res_baum.times,
        rel_e_baum,
        color=PALETTE["amber"],
        lw=1.5,
        ls="--",
        label="Baumgarte-RK4",
    )
    ax_b.plot(
        res_rattle.times,
        rel_e_rat,
        color=PALETTE["green"],
        lw=1.4,
        label="RATTLE (keine s\u00e4kulare Drift)",
    )
    ax_b.axhline(0.0, color=PALETTE["slate"], lw=0.7)
    ax_b.set_title("Energiedrift $(E-E_0)/(mgl)$", fontsize=9.2)
    ax_b.set_xlabel("Zeit $t$ [s]")
    ax_b.set_ylabel("Normierte Energiedrift [-]")
    ax_b.set_xlim(0.0, t_end)
    e_max = max(float(np.max(rel_e_rk4)), float(np.max(rel_e_baum)), float(np.max(rel_e_rat)))
    ax_b.set_ylim(-0.025, max(0.016, round(e_max * 1.25, 3)))
    _place_external_legend(ax_b, ncol=1, fontsize=6.8, y_anchor=-0.34)
    format_de_axis(ax_b)

    # Panel C: Configuration space (x, y) showing Euler spiraling off manifold vs RATTLE on circle
    theta = np.linspace(-math.pi, 0.0, 200)
    ax_c.plot(np.cos(theta), np.sin(theta), ":", color=PALETTE["ink"], lw=1.4, label="Sollkreis $x^2+y^2=l^2$")
    n_eu_show = min(len(res_eu.times), 350)
    ax_c.plot(
        [s[0] for s in res_eu.states[:n_eu_show]],
        [s[1] for s in res_eu.states[:n_eu_show]],
        color=PALETTE["orange"],
        lw=1.4,
        label="Index-1 Euler ($h=0{,}02$ s, $t\\leq 7$ s): Ausbruch",
    )
    ax_c.plot(
        [s[0] for s in res_rattle.differential],
        [s[1] for s in res_rattle.differential],
        color=PALETTE["green"],
        lw=1.8,
        label="RATTLE ($t \\in [0, 40]$ s): exakte Kreisbahn",
    )
    ax_c.set_title("Konfigurationsraum: Mannigfaltigkeits-Treue", fontsize=9.5)
    ax_c.set_xlabel("Position $x$ [m]")
    ax_c.set_ylabel("Position $y$ [m]")
    ax_c.set_xlim(-2.25, 2.25)
    ax_c.set_ylim(-1.90, 0.80)
    ax_c.set_aspect("equal", adjustable="box")
    _place_external_legend(ax_c, ncol=3, fontsize=6.9, y_anchor=-0.34)
    format_de_axis(ax_c)

    _label_grid_panels(ax_a, ax_b, ax_c)
    ax_c.set_title("Konfigurationsraum: Mannigfaltigkeits-Treue", loc="left", x=0.075, fontsize=9.5, pad=6.0)

    fig_id = "fig_I_08_dae_geometric"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="DAEs, Zwangsbedingungen und geometrische Integration",
        description="Index-1 Drift, Baumgarte und symplektisches RATTLE auf kartesischem Pendel",
    )
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_08",
        chapter="I.8",
        solver_id="solve_rattle_pendulum+rk4+euler",
        input_data_paths=(
            "argesim_benchmarks/solvers/dae.py;"
            "argesim_benchmarks/solvers/explicit.py"
        ),
        title="DAEs und geometrische Integration",
        description="Zwangsbedingungsdrift und Energieerhaltung mit RATTLE",
    )
    summary = {
        "rattle_max_residual": float(res_rattle.max_residual),
        "rattle_max_drift_m": float(np.max(d_rat)),
        "rk4_max_drift_m": float(np.max(d_rk4)),
        "baumgarte_max_drift_m": float(np.max(d_baum)),
        "euler_final_drift_m": float(d_eu[-1]),
        "layout": layout_report,
    }
    return meta, summary


# ---------------------------------------------------------------------------
# Figure I.9: Hybrid Dynamic Systems, Events & Zeno Accumulation
# ---------------------------------------------------------------------------
def build_fig_09() -> tuple[FigureMetadata, dict[str, Any]]:
    fig, (ax_a, ax_b, ax_c) = _make_grid_figure(aspect=0.96)

    # Panel A: ARGESIM C07 constrained pendulum (pin impact at phi_p = -15 deg)
    res_c07 = c07_task_a()["task_a_i"]
    t_c07 = np.array(res_c07.times)
    phi_c07_deg = np.degrees([s[0] for s in res_c07.states])
    mask_5s = t_c07 <= 5.0
    t_show = t_c07[mask_5s]
    phi_show = phi_c07_deg[mask_5s]

    ax_a.plot(t_show, phi_show, color=PALETTE["blue"], lw=1.7, label="$\\varphi(t)$ (C07 Aufgabe A-i)")
    ax_a.axhline(-15.0, color=PALETTE["orange"], ls="--", lw=1.4, label="Stiftwinkel $\\varphi_p = -15^\\circ$")
    ax_a.axhspan(-47.0, -15.0, color=PALETTE["amber"], alpha=0.14, label="Verk\u00fcrztes Pendel ($l_s = 0{,}3$ m)")
    ax_a.set_title("C07: Stiftpendel", fontsize=9.2)
    ax_a.set_xlabel("Zeit $t$ [s]")
    ax_a.set_ylabel("Winkel $\\varphi$ [\u00b0]")
    ax_a.set_xlim(0.0, 5.0)
    ax_a.set_ylim(-47.0, 62.0)
    _place_external_legend(ax_a, ncol=2, fontsize=6.5, y_anchor=-0.34)
    format_de_axis(ax_a)

    # Panel B: ARGESIM C05 stiff hybrid switching + brentq root accuracy check
    res_c05 = simulate_c05(output_step=0.01)
    t_c05 = np.array(res_c05.times)
    y1_c05 = np.array([s[0] for s in res_c05.states])
    ev_t = [ev.time for ev in res_c05.events]
    ev_y = [ev.state[0] for ev in res_c05.events]

    ax_b.plot(t_c05, y1_c05, color=PALETTE["blue"], lw=1.65, label="$y_1(t)$ (C05)")
    ax_b.axhline(C05_UPPER_THRESHOLD, color=PALETTE["orange"], ls="--", lw=1.2, label="Schwellen $2{,}5$ / $5{,}8$")
    ax_b.axhline(C05_LOWER_THRESHOLD, color=PALETTE["orange"], ls="--", lw=1.2)
    ax_b.scatter(ev_t, ev_y, color=PALETTE["green"], s=32, zorder=5, label=f"Ereignisse ($N={len(ev_t)}$)")
    ax_b.set_title("C05: Schaltdynamik", fontsize=9.2)
    ax_b.set_xlabel("Zeit $t$ [s]")
    ax_b.set_ylabel("Zustand $y_1$ [-]")
    ax_b.set_xlim(0.0, 5.0)
    ax_b.set_ylim(0.8, 6.25)
    _place_external_legend(ax_b, ncol=2, fontsize=6.6, y_anchor=-0.34)
    format_de_axis(ax_b)

    # Panel C: Zeno accumulation on bouncing ball (h0=2.0 m, e=0.7)
    h0 = 2.0
    restitution = 0.7
    g_acc = 9.81
    t_zeno = math.sqrt(2.0 * h0 / g_acc) * (1.0 + restitution) / (1.0 - restitution)
    # Verify first impact root with brentq
    t1_brent = brentq(lambda t: h0 - 0.5 * g_acc * t * t, 0.1, 1.5, tol=1e-12)

    t_list: list[float] = []
    y_list: list[float] = []
    bounce_times = [0.0]
    t_curr = 0.0
    v_up = 0.0
    # First drop from rest
    dt_first = float(t1_brent)
    ts = np.linspace(0.0, dt_first, 60)
    t_list.extend((t_curr + ts).tolist())
    y_list.extend((h0 - 0.5 * g_acc * ts * ts).tolist())
    t_curr += dt_first
    bounce_times.append(t_curr)
    v_up = restitution * g_acc * dt_first

    for _ in range(18):
        dt_arc = 2.0 * v_up / g_acc
        ts = np.linspace(0.0, dt_arc, 35)
        t_list.extend((t_curr + ts).tolist())
        y_list.extend((v_up * ts - 0.5 * g_acc * ts * ts).tolist())
        t_curr += dt_arc
        bounce_times.append(t_curr)
        v_up *= restitution

    ax_c.plot(t_list, y_list, color=PALETTE["blue"], lw=1.65, label="Flugh\u00f6he $y(t)$ ($e = 0{,}7$)")
    ax_c.axvline(
        t_zeno,
        color=PALETTE["orange"],
        ls="--",
        lw=1.7,
        label=f"Zeno-H\u00e4ufungspunkt $T_\\infty = {t_zeno:.3f}$ s".replace(".", "{,}"),
    )
    ax_c.scatter(
        bounce_times[1:12],
        [0.0] * 11,
        color=PALETTE["green"],
        s=22,
        zorder=5,
        label="Sto\u00dfzeitpunkte $t_k \\to T_\\infty$",
    )
    ax_c.set_title("Zeno-Ph\u00e4nomen beim inelastischen Prellball ($h_0 = 2{,}0$ m, $e = 0{,}7$)", fontsize=9.5)
    ax_c.set_xlabel("Zeit $t$ [s]")
    ax_c.set_ylabel("H\u00f6he $y$ [m]")
    ax_c.set_xlim(0.0, 4.0)
    ax_c.set_ylim(-0.08, 2.25)
    _place_external_legend(ax_c, ncol=3, fontsize=7.2, y_anchor=-0.31)
    format_de_axis(ax_c)

    _label_grid_panels(ax_a, ax_b, ax_c)

    fig_id = "fig_I_09_hybrid_events"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="Hybride dynamische Systeme und Ereignisse",
        description="C07 Stiftpendel, C05 Schaltdynamik und Zeno-Ph\u00e4nomen beim Prellball",
    )
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_09",
        chapter="I.9",
        solver_id="c07_constrained_pendulum+c05_two_state+brentq",
        input_data_paths=(
            "argesim_benchmarks/models/c07_constrained_pendulum.py;"
            "argesim_benchmarks/models/c05_two_state.py;"
            "argesim_benchmarks/solvers/roots.py"
        ),
        title="Hybride dynamische Systeme",
        description="C07 Stiftpendel, C05 Ereignisse und Zeno-Haefungspunkt",
    )
    summary = {
        "c05_events": [round(t, 6) for t in ev_t],
        "brentq_first_bounce_s": round(float(t1_brent), 9),
        "zeno_limit_s": round(t_zeno, 6),
        "layout": layout_report,
    }
    return meta, summary


# ---------------------------------------------------------------------------
# Figure I.10: PDEs, Method of Lines, Spatial Convergence, CFL & 1D Wave
# ---------------------------------------------------------------------------
def build_fig_10() -> tuple[FigureMetadata, dict[str, Any]]:
    fig, (ax_a, ax_b, ax_c) = _make_grid_figure(aspect=0.96)

    # Panel A: 1D Heat Equation MOL vs exact sine mode
    n_pts = 25
    dx = 1.0 / (n_pts + 1)
    x_int = np.array([(i + 1) * dx for i in range(n_pts)])
    x_full = np.concatenate(([0.0], x_int, [1.0]))
    t_snaps = [0.0, 0.05, 0.15, 0.30]
    cols_snap = [PALETTE["ink"], PALETTE["blue"], PALETTE["green"], PALETTE["orange"]]

    ivp_heat = heat_1d_ivp(heat_sine_initial(n_pts), 0.30, diffusivity=1.0, length=1.0)
    res_heat = esdirk32(ivp_heat, rtol=1e-8, atol=1e-10)

    # Interpolate snapshots from dense exact + solver samples (or integrate directly to each snap)
    for idx, t_snap in enumerate(t_snaps):
        u_ex = np.concatenate(([0.0], heat_sine_exact(n_pts, t_snap), [0.0]))
        if t_snap == 0.0:
            u_num = np.concatenate(([0.0], heat_sine_initial(n_pts), [0.0]))
        else:
            sub_ivp = heat_1d_ivp(heat_sine_initial(n_pts), t_snap, diffusivity=1.0, length=1.0)
            sub_res = esdirk32(sub_ivp, rtol=1e-8, atol=1e-10)
            u_num = np.concatenate(([0.0], sub_res.final_state, [0.0]))
        ax_a.plot(x_full, u_ex, color=cols_snap[idx], lw=1.6, label=f"$t={t_snap:.2f}$ s".replace(".", "{,}"))
        ax_a.plot(x_full[::2], u_num[::2], "o", ms=3.2, color=cols_snap[idx])

    ax_a.set_title("1D-W\u00e4rmeleitung (MOL)", fontsize=9.2)
    ax_a.set_xlabel("Ort $x$ [m]")
    ax_a.set_ylabel("Temperatur $u(x, t)$ [-]")
    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(-0.04, 1.12)
    _place_external_legend(ax_a, ncol=2, fontsize=6.9, y_anchor=-0.34)
    format_de_axis(ax_a)

    # Panel B: Spatial O(dx^2) convergence + CFL limit (r = dt/dx^2 = 0.45 vs 0.52)
    grid_ns = [5, 10, 20, 40, 80]
    dxs = [1.0 / (n + 1) for n in grid_ns]
    err_esdirk = []
    err_eu_ok = []
    err_eu_bad = []
    t_check = 0.05

    for n in grid_ns:
        dx_n = 1.0 / (n + 1)
        ivp_n = heat_1d_ivp(heat_sine_initial(n), t_check, diffusivity=1.0, length=1.0)
        u_ref = heat_sine_exact(n, t_check)

        r_im = esdirk32(ivp_n, rtol=1e-9, atol=1e-11)
        err_esdirk.append(max(abs(a - b) for a, b in zip(r_im.final_state, u_ref)))

        r_ok = euler(ivp_n, 0.45 * dx_n * dx_n)
        err_eu_ok.append(max(abs(a - b) for a, b in zip(r_ok.final_state, u_ref)))

        # Exceeding CFL limit (r = 0.52 > 0.5) on fine grids blows up exponentially
        r_bad = euler(ivp_n, 0.52 * dx_n * dx_n)
        err_eu_bad.append(min(max(abs(a - b) for a, b in zip(r_bad.final_state, u_ref)), 1e4))

    ax_b.loglog(dxs, err_esdirk, "o-", color=PALETTE["blue"], lw=1.6, label="ESDIRK32 ($O(\\Delta x^2)$)")
    ax_b.loglog(dxs, err_eu_ok, "s--", color=PALETTE["green"], lw=1.5, label="Euler ($r=0{,}45 \\leq 0{,}5$)")
    ax_b.loglog(dxs, err_eu_bad, "^:", color=PALETTE["orange"], lw=1.6, label="Euler ($r=0{,}52 > 0{,}5$, CFL-Bruch)")
    ax_b.set_title("Konvergenz und CFL-Grenze", fontsize=9.2)
    ax_b.set_xlabel("Gitterweite $\\Delta x$ [m]")
    ax_b.set_ylabel("Max. Fehler bei $t=0{,}05$ s [-]")
    ax_b.set_ylim(1e-5, 4e4)
    _place_external_legend(ax_b, ncol=1, fontsize=6.7, y_anchor=-0.34)

    # Panel C: 1D Wave Equation space-time propagation via wave_1d_ivp + rk4
    n_wave = 100
    dx_w = 1.0 / (n_wave + 1)
    x_w = np.array([(i + 1) * dx_w for i in range(n_wave)])
    u0_w = tuple(float(math.exp(-150.0 * (xi - 0.5) ** 2)) for xi in x_w)
    v0_w = (0.0,) * n_wave
    wave_ivp = wave_1d_ivp(u0_w, v0_w, 1.0, wave_speed=1.0, length=1.0)
    res_wave = rk4(wave_ivp, 0.004)
    u_field = np.array([s[:n_wave] for s in res_wave.states])  # shape (nt, nx)

    im = ax_c.imshow(
        u_field.T,
        aspect="auto",
        origin="lower",
        extent=[0.0, 1.0, 0.0, 1.0],
        cmap="cividis",
        vmin=-0.6,
        vmax=1.0,
    )
    cbar = fig.colorbar(im, ax=ax_c, pad=0.02)
    cbar.set_label("Auslenkung $u(x, t)$ [-]")
    ax_c.set_title("1D-Wellengleichung (MOL + RK4): Charakteristiken und Reflexion", fontsize=9.5)
    ax_c.set_xlabel("Zeit $t$ [s]")
    ax_c.set_ylabel("Ort $x$ [m]")
    format_de_axis(ax_c)

    _label_grid_panels(ax_a, ax_b, ax_c)

    fig_id = "fig_I_10_pde_mol_paradigms"
    layout_report = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    save_figure(
        fig,
        fig_id,
        BAND1_DIR,
        title="PDEs, Method of Lines und Simulationsparadigmen",
        description="1D W\u00e4rmeleitung MOL, O(dx^2)/CFL-Grenze und 1D Wellengleichung",
    )
    slope_spatial = math.log(err_esdirk[1] / err_esdirk[4]) / math.log(dxs[1] / dxs[4])
    meta = FigureMetadata(
        figure_id=fig_id,
        traceability_id="m5:fig:I_10",
        chapter="I.10",
        solver_id="esdirk32+euler+rk4+pde_mol",
        input_data_paths=(
            "argesim_benchmarks/pde.py;"
            "argesim_benchmarks/solvers/embedded23.py;"
            "argesim_benchmarks/solvers/explicit.py"
        ),
        title="PDEs und Method of Lines",
        description="1D Waermeleitung, CFL-Bruch und 1D Wellengleichung",
    )
    summary = {
        "heat_esdirk_steps": res_heat.stats.accepted_steps,
        "spatial_order_esdirk": round(slope_spatial, 3),
        "cfl_bad_n80_err": round(err_eu_bad[-1], 2),
        "wave_rk4_steps": res_wave.stats.accepted_steps,
        "layout": layout_report,
    }
    return meta, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--figures-only",
        action="store_true",
        help="Regenerate SVG/PDF figures only without modifying CSV registry or manifest JSON.",
    )
    args = parser.parse_args(argv)

    BAND1_DIR.mkdir(parents=True, exist_ok=True)
    if not args.figures_only:
        MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)

    builders = [
        build_fig_01,
        build_fig_02,
        build_fig_03,
        build_fig_04,
        build_fig_05,
        build_fig_05b,
        build_fig_06,
        build_fig_07,
        build_fig_08,
        build_fig_09,
        build_fig_10,
    ]

    git_commit = _git_commit()
    registry_rows: list[dict[str, str]] = []
    manifest_records: list[dict[str, Any]] = []
    summaries: dict[str, Any] = {}

    for builder in builders:
        meta, summary = builder()
        pdf_path = BAND1_DIR / f"{meta.figure_id}.pdf"
        svg_path = BAND1_DIR / f"{meta.figure_id}.svg"
        if not pdf_path.is_file() or not svg_path.is_file():
            raise RuntimeError(f"Missing output files for {meta.figure_id}")

        print_w, print_h = _pdf_print_dimensions_pt(pdf_path)
        pdf_rel = pdf_path.relative_to(REPO_ROOT).as_posix()
        pdf_sha = _sha256_file(pdf_path)

        registry_rows.append(
            {
                "figure_id": meta.figure_id,
                "generator_script": GENERATOR_REL,
                "input_data_paths": meta.input_data_paths,
                "traceability_id": meta.traceability_id,
                "band": "I",
                "chapter": meta.chapter,
                "print_width_pt": f"{print_w:.2f}",
                "print_height_pt": f"{print_h:.2f}",
                "visual_check_status": "verified",
                "legacy_migrated_ids": LEGACY_MIGRATED_IDS.get(meta.figure_id, ""),
                "superseded_note": "",
            }
        )

        manifest_records.append(
            {
                "artifact_id": meta.traceability_id,
                "artifact_type": "figure",
                "book_section": meta.chapter,
                "command": ["python3", GENERATOR_REL],
                "config_path": GENERATOR_REL,
                "data_path": pdf_rel,
                "data_sha256": pdf_sha,
                "experiment_id": f"band1_{meta.figure_id}",
                "figure_id": meta.figure_id,
                "git_commit": git_commit,
                "notes": f"{meta.title}: {meta.description}",
                "seed": SEED,
                "solver_id": meta.solver_id,
                "solver_version": "argesim-m2-verified",
                "verified_utc": VERIFIED_UTC,
            }
        )
        summaries[meta.figure_id] = summary

    if not args.figures_only:
        # Write figure_registry_band1.csv (ASCII, deterministic LF line endings)
        columns = [
            "figure_id",
            "generator_script",
            "input_data_paths",
            "traceability_id",
            "band",
            "chapter",
            "print_width_pt",
            "print_height_pt",
            "visual_check_status",
            "legacy_migrated_ids",
            "superseded_note",
        ]
        with REGISTRY_PATH.open("w", encoding="ascii", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            for row in registry_rows:
                writer.writerow(row)

        # Write m5_fig_band1.json traceability manifest
        manifest_payload = {
            "schema_version": "1.0",
            "generated_utc": VERIFIED_UTC,
            "records": manifest_records,
        }
        MANIFEST_PATH.write_text(
            json.dumps(manifest_payload, indent=2, sort_keys=True) + "\n",
            encoding="ascii",
        )

    print(json.dumps(summaries, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
