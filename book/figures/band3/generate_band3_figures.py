"""Generate all 12 reproducible Band III figures (Anwendungen) in PDF and SVG."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib.container import BarContainer
from matplotlib.gridspec import GridSpec
from matplotlib.patches import FancyBboxPatch
from matplotlib.text import Text
from matplotlib.transforms import Bbox

matplotlib.use("Agg")

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from argesim_benchmarks.models.c01_lithium_cluster import solve_c01  # noqa: E402
from argesim_benchmarks.models.c02_transport import C02Plant  # noqa: E402
from argesim_benchmarks.models.c05_two_state import (  # noqa: E402
    C05_LOWER_THRESHOLD,
    C05_UPPER_THRESHOLD,
    simulate_c05,
)
from argesim_benchmarks.models.c07_constrained_pendulum import (  # noqa: E402
    C07Parameters,
    c07_task_a,
)
from argesim_benchmarks.models.c09_fuzzy_tanks import c09_run_benchmark  # noqa: E402
from argesim_benchmarks.models.c10_dining_philosophers import c10_task_a  # noqa: E402
from argesim_benchmarks.models.c12_collision import c12_task_a  # noqa: E402
from argesim_benchmarks.models.c18_nonlinear_identification import (  # noqa: E402
    c18_digitized_data,
)
from argesim_benchmarks.models.c19_groundwater import (  # noqa: E402
    c19_analytical_transient,
    c19_homogeneous_transient,
    c19_task_a,
)
from argesim_benchmarks.models.c21_state_events import (  # noqa: E402
    C21DiodeModel,
    C21RLCDiodeParameters,
    simulate_c21_rlc_diode,
)
from argesim_benchmarks.solvers.control.crane_c13 import (  # noqa: E402
    C13AntiSwayLQR,
    C13OffsetFreeMPC,
    C13StandardMPC,
    build_c13_surrogate_mpc,
    simulate_c13_closed_loop,
)
from argesim_benchmarks.solvers.control.estimators import (  # noqa: E402
    KalmanFilter,
    LuenbergerObserver,
)
from argesim_benchmarks.solvers.control.mpc import discretize_zoh  # noqa: E402
from argesim_benchmarks.solvers.control.rom import (  # noqa: E402
    GalerkinROM,
    build_heat_1d_operators,
    compute_pod,
)
from book.figures.style import (  # noqa: E402
    COLOR_CYCLE,
    PALETTE,
    apply_book_style,
    format_de_axis,
    format_de_number,
    label_panels,
    make_figure,
    save_figure,
)

OUT_DIR = Path(__file__).resolve().parent
DATA_DIR = REPO_ROOT / "docs" / "quality" / "grand_revision" / "traceability" / "data"
DATA_M3 = DATA_DIR / "m3_perf_scaling_study.json"
DATA_M4_SCIML = DATA_DIR / "m4_sciml_operator_study.json"
DATA_M4_MPC = DATA_DIR / "m4_mpc_crane_study.json"
QSS_DATA_DIR = REPO_ROOT / "docs" / "lehrbuch" / "gesamtausgabe" / "daten"
LAB_CP2_DIR = REPO_ROOT / "labs" / "cp2_genauigkeit" / "results"


def _panel_title(ax, label: str, title: str, pad: float = 8.0) -> None:
    """Set panel label and title cleanly without cross-subplot collision."""
    ax.set_title(title, loc="left", x=0.085, pad=pad, fontsize=9.0)
    label_panels([ax], label, x=0.0, y=1.03, ha="left", fontsize=10.0)


def _external_legend_below(
    ax,
    *,
    y_anchor: float = -0.22,
    ncol: int = 2,
    fontsize: float = 6.4,
    clearance_pt: float = 5.0,
    handles: list | None = None,
) -> object:
    """Place a clean external legend beneath an axes with >=4pt clearance."""
    fig = ax.figure
    leg_kw = {
        "loc": "upper center",
        "bbox_to_anchor": (0.5, y_anchor),
        "ncol": ncol,
        "fontsize": fontsize,
        "frameon": False,
        "borderaxespad": 0.25,
        "columnspacing": 1.0,
        "handlelength": 1.8,
        "handletextpad": 0.5,
    }
    if handles is not None:
        leg_kw["handles"] = handles
    leg = ax.legend(**leg_kw)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    px_per_pt = fig.dpi / 72.0
    ax_box = ax.get_window_extent(renderer)
    x_tight = ax.xaxis.get_tightbbox(renderer)
    if x_tight is not None and ax_box.height > 1.0:
        target_top_px = x_tight.y0 - clearance_pt * px_per_pt
        anchor_y = (target_top_px - ax_box.y0) / ax_box.height
        leg.set_bbox_to_anchor((0.5, min(y_anchor, anchor_y)), transform=ax.transAxes)
    return leg


def _bboxes_overlap(b1: Bbox, b2: Bbox, pad_px: float = 0.0) -> bool:
    return not (
        b1.x1 + pad_px <= b2.x0
        or b2.x1 + pad_px <= b1.x0
        or b1.y1 + pad_px <= b2.y0
        or b2.y1 + pad_px <= b1.y0
    )


def _place_collision_free_annotations(
    fig,
    ax,
    items: list[tuple[str, float, float]],
    *,
    ref_x: float | None = None,
    fontsize: float = 6.2,
    clearance_pt: float = 4.0,
) -> bool:
    """Deterministically place scatter annotations without label/marker/line overlap.

    Returns True if all full labels fit with >=clearance_pt, or False if caller
    should fall back to numbered markers + external keyed table.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    px_per_pt = fig.dpi / 72.0
    pad_px = clearance_pt * px_per_pt
    marker_rad_px = 4.2 * px_per_pt

    ax_box = ax.get_window_extent(renderer)
    pts_disp = [ax.transData.transform((xv, yv)) for _, xv, yv in items]
    marker_boxes = [
        Bbox.from_bounds(px - marker_rad_px, py - marker_rad_px, 2 * marker_rad_px, 2 * marker_rad_px)
        for px, py in pts_disp
    ]
    ref_x_disp = ax.transData.transform((ref_x, items[0][2]))[0] if ref_x is not None else None

    base_angles = [45, -45, 135, -135, 0, 180, 90, -90, 22, -22, 158, -158, 67, -67, 113, -113]
    radii = (10.0, 17.0, 25.0, 35.0, 46.0, 58.0, 72.0)

    placed_boxes: list[Bbox] = []
    placed_anns: list[object] = []
    # Prioritize points with the fewest nearby free directions (most crowded first)
    def crowd_score(idx: int) -> float:
        px, py = pts_disp[idx]
        return sum(
            1.0 / max(12.0, math.hypot(px - qx, py - qy))
            for j, (qx, qy) in enumerate(pts_disp)
            if j != idx
        )

    order = sorted(range(len(items)), key=crowd_score, reverse=True)

    for idx in order:
        label, xv, yv = items[idx]
        px, py = pts_disp[idx]
        # Order candidate angles to point away from nearby points
        best_ann = None
        best_box = None
        for rad in radii:
            scored_angles = []
            for deg in base_angles:
                ang = math.radians(deg)
                cx = px + rad * px_per_pt * math.cos(ang)
                cy = py + rad * px_per_pt * math.sin(ang)
                repulsion = sum(
                    1.0 / max(8.0, math.hypot(cx - qx, cy - qy))
                    for j, (qx, qy) in enumerate(pts_disp)
                    if j != idx
                )
                scored_angles.append((repulsion, deg))
            scored_angles.sort(key=lambda pair: pair[0])

            for _, deg in scored_angles:
                ang = math.radians(deg)
                dx_pt = rad * math.cos(ang)
                dy_pt = rad * math.sin(ang)
                ha_val = "left" if dx_pt > 2.0 else ("right" if dx_pt < -2.0 else "center")
                va_val = "bottom" if dy_pt > 2.0 else ("top" if dy_pt < -2.0 else "center")
                ann = ax.annotate(
                    label,
                    xy=(xv, yv),
                    xytext=(dx_pt, dy_pt),
                    textcoords="offset points",
                    fontsize=fontsize,
                    ha=ha_val,
                    va=va_val,
                    color=PALETTE["ink"],
                    arrowprops={
                        "arrowstyle": "-",
                        "color": PALETTE["slate"],
                        "lw": 0.65,
                        "shrinkA": 1.0,
                        "shrinkB": 3.0,
                    },
                    zorder=6,
                )
                ann.update_positions(renderer)
                tb = Text.get_window_extent(ann, renderer)
                inside = (
                    tb.x0 >= ax_box.x0 + 2.0 * px_per_pt
                    and tb.x1 <= ax_box.x1 - 2.0 * px_per_pt
                    and tb.y0 >= ax_box.y0 + 2.0 * px_per_pt
                    and tb.y1 <= ax_box.y1 - 2.0 * px_per_pt
                )
                hit_marker = any(_bboxes_overlap(tb, mb, pad_px=1.5 * px_per_pt) for mb in marker_boxes)
                hit_placed = any(_bboxes_overlap(tb, pb, pad_px=pad_px) for pb in placed_boxes)
                hit_ref = (
                    ref_x_disp is not None
                    and (tb.x0 - 2.0 * px_per_pt <= ref_x_disp <= tb.x1 + 2.0 * px_per_pt)
                )
                if inside and not hit_marker and not hit_placed and not hit_ref:
                    best_ann = ann
                    best_box = tb
                    break
                ann.remove()
            if best_ann is not None:
                break

        if best_ann is None or best_box is None:
            for a in placed_anns:
                a.remove()
            return False
        placed_boxes.append(best_box)
        placed_anns.append(best_ann)
    return True


def _assert_figure_layout_clean(fig, fig_id: str) -> dict[str, int]:
    """Verify via Agg renderer extents that text/legends/bar labels do not collide."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    px_per_pt = fig.dpi / 72.0
    text_boxes: list[tuple[str, Bbox, object]] = []
    bar_collisions = 0
    text_collisions = 0

    for ax in fig.axes:
        # Collect annotations & custom texts (excluding tick labels)
        for txt in list(ax.texts):
            if not txt.get_visible() or not txt.get_text().strip():
                continue
            tb = Text.get_window_extent(txt, renderer) if isinstance(txt, Text) else txt.get_window_extent(renderer)
            text_boxes.append((txt.get_text().strip(), tb, ax))
        # Check axis label & title vs legend
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            lb = leg.get_window_extent(renderer)
            xlb = ax.xaxis.label.get_window_extent(renderer)
            if ax.xaxis.label.get_text().strip() and _bboxes_overlap(lb, xlb, pad_px=2.0 * px_per_pt):
                text_collisions += 1
                raise RuntimeError(f"{fig_id}: legend collides with x-axis label")
            tb_title = ax.title.get_window_extent(renderer)
            if ax.title.get_text().strip() and _bboxes_overlap(lb, tb_title, pad_px=2.0 * px_per_pt):
                text_collisions += 1
                raise RuntimeError(f"{fig_id}: legend collides with panel title")

        # Check bar labels / ax.texts inside bar axes against adjacent BarContainer patches
        bar_patches = [
            p
            for c in ax.containers
            if isinstance(c, BarContainer)
            for p in c.patches
        ]
        if bar_patches:
            for txt in list(ax.texts):
                if not txt.get_visible() or not txt.get_text().strip():
                    continue
                if txt.get_color() == "white":
                    continue
                tb = Text.get_window_extent(txt, renderer) if isinstance(txt, Text) else txt.get_window_extent(renderer)
                for p in bar_patches:
                    pb = p.get_window_extent(renderer)
                    if _bboxes_overlap(tb, pb, pad_px=1.0 * px_per_pt):
                        bar_collisions += 1
                        raise RuntimeError(
                            f"{fig_id}: text {txt.get_text()!r} overlaps bar patch"
                        )

    for i in range(len(text_boxes)):
        lbl_i, bi, ax_i = text_boxes[i]
        for j in range(i + 1, len(text_boxes)):
            lbl_j, bj, ax_j = text_boxes[j]
            if ax_i is not ax_j:
                continue
            if _bboxes_overlap(bi, bj, pad_px=1.5 * px_per_pt):
                text_collisions += 1
                raise RuntimeError(f"{fig_id}: overlapping labels {lbl_i!r} and {lbl_j!r}")

    return {"text_collisions": text_collisions, "bar_collisions": bar_collisions}


def fig_01_comparison_methodology(out_dir: Path) -> tuple[float, float]:
    """III.1: Accuracy-Cost Pareto (456 runs) & Dolan-More profiles (57 configs x 8 cases)."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.52)

    with (QSS_DATA_DIR / "qss-extension.csv").open(encoding="utf-8") as fh:
        ext_rows = list(csv.DictReader(fh))

    # Panel A: All 350 completed (median_ms, error_over_limit) pairs from 456 runs
    pass_pos_pts = [
        (float(r["median_ms"]), float(r["error_over_limit"]))
        for r in ext_rows
        if r["median_ms"] and r["error_over_limit"] and r["status"] == "pass" and float(r["error_over_limit"]) > 0.0
    ]
    pass_zero_pts = [
        (float(r["median_ms"]), 1e-12)
        for r in ext_rows
        if r["median_ms"] and r["error_over_limit"] and r["status"] == "pass" and float(r["error_over_limit"]) <= 0.0
    ]
    miss_pts = [
        (float(r["median_ms"]), max(float(r["error_over_limit"]), 1e-12))
        for r in ext_rows
        if r["median_ms"] and r["error_over_limit"] and r["status"] != "pass"
    ]
    pass_all_pts = pass_pos_pts + pass_zero_pts
    all_pts = pass_all_pts + miss_pts
    # Compute non-dominated admissible Pareto front strictly across pass (S <= 1) pairs
    pareto: list[tuple[float, float]] = []
    best_err = math.inf
    for t_val, e_val in sorted(
        [
            (float(r["median_ms"]), float(r["error_over_limit"]))
            for r in ext_rows
            if r["median_ms"] and r["error_over_limit"] and r["status"] == "pass"
        ],
        key=lambda p: (p[0], p[1]),
    ):
        if e_val < best_err:
            pareto.append((t_val, max(e_val, 1e-12)))
            best_err = e_val

    ax_a.loglog(
        [p[0] for p in miss_pts],
        [p[1] for p in miss_pts],
        "x",
        ms=3.8,
        color=PALETTE["orange"],
        alpha=0.65,
        label=f"Budget \u00fcberschr. ({len(miss_pts)})",
    )
    ax_a.loglog(
        [p[0] for p in pass_pos_pts],
        [p[1] for p in pass_pos_pts],
        "o",
        ms=3.5,
        color=PALETTE["blue"],
        alpha=0.72,
        label=f"Bestanden $0 < S \\leq 1$ ({len(pass_pos_pts)})",
    )
    ax_a.loglog(
        [p[0] for p in pass_zero_pts],
        [p[1] for p in pass_zero_pts],
        "s",
        ms=3.4,
        mfc="white",
        mec=PALETTE["blue"],
        alpha=0.85,
        label=f"Exakt $S = 0$ ({len(pass_zero_pts)}; Plot $10^{{-12}}$)",
    )
    ax_a.loglog(
        [p[0] for p in pareto],
        [p[1] for p in pareto],
        "D-",
        ms=4.5,
        lw=1.3,
        color=PALETTE["green"],
        label=f"Zul. Pareto-Front ({len(pareto)})",
    )
    ax_a.axhline(1.0, color=PALETTE["slate"], ls="--", lw=0.9)
    all_t = [p[0] for p in all_pts]
    all_e = [p[1] for p in all_pts]
    ax_a.set_xlim(min(all_t) * 0.7, max(all_t) * 1.4)
    ax_a.set_ylim(min(all_e) * 0.4, max(all_e) * 2.5)
    _panel_title(ax_a, "A", "Pareto: 350 Paare (aus 456 L\u00e4ufen)")
    ax_a.set_xlabel("Mediane Laufzeit [ms]")
    ax_a.set_ylabel("Normierter Fehler S = e / Limit [1]")
    _external_legend_below(ax_a, y_anchor=-0.24, ncol=2, fontsize=7.2)

    # Panel B: Dolan-More performance profile across all 57 fixed configs x 8 benchmarks
    cases = sorted({r["case"] for r in ext_rows})
    configs = sorted({(r["method"], r["quantum_factor"]) for r in ext_rows})
    best_per_case: dict[str, float] = {}
    for c in cases:
        pt = [float(r["median_ms"]) for r in ext_rows if r["case"] == c and r["status"] == "pass"]
        if pt:
            best_per_case[c] = min(pt)

    taus = np.logspace(0.0, 3.7, 120)
    n_cases = len(cases)
    highlights = {
        ("rk45", ""): ("rk45 (7/8)", PALETTE["blue"], 1.9),
        ("qss2", "0.0002"): ("qss2 (0,0002)", PALETTE["green"], 1.7),
        ("liqss-bdf", "0.005"): ("liqss-bdf (0,005)", PALETTE["orange"], 1.6),
        ("cheqss2", "0.001"): ("cheqss2 (0,001)", PALETTE["purple"], 1.5),
    }
    row_lookup = {(r["case"], r["method"], r["quantum_factor"]): r for r in ext_rows}
    for cfg in configs:
        ratios = []
        for c in cases:
            row = row_lookup.get((c, cfg[0], cfg[1]))
            if row and row["status"] == "pass" and c in best_per_case:
                ratios.append(float(row["median_ms"]) / best_per_case[c])
            else:
                ratios.append(np.inf)
        r_arr = np.asarray(ratios)
        rho = [float(np.sum(r_arr <= tau)) / n_cases for tau in taus]
        if cfg not in highlights:
            ax_b.semilogx(taus, rho, color=PALETTE["grid"], lw=0.75, zorder=1)

    for cfg, (lbl, col, lw) in highlights.items():
        ratios = []
        for c in cases:
            row = row_lookup.get((c, cfg[0], cfg[1]))
            if row and row["status"] == "pass" and c in best_per_case:
                ratios.append(float(row["median_ms"]) / best_per_case[c])
            else:
                ratios.append(np.inf)
        r_arr = np.asarray(ratios)
        rho = [float(np.sum(r_arr <= tau)) / n_cases for tau in taus]
        ax_b.semilogx(taus, rho, color=col, lw=lw, label=lbl, zorder=4)

    ax_b.set_xlim(1.0, float(taus[-1]) * 1.05)
    ax_b.set_ylim(-0.02, 1.02)
    _panel_title(ax_b, "B", "Dolan\u2013Mor\u00e9 (57 Konfig. \u00d7 8 Fenster)")
    ax_b.set_xlabel("Laufzeitfaktor $\\tau = t / t_{\\min}$ [1]")
    ax_b.set_ylabel("Gel\u00f6ster Anteil \u03c1(\u03c4) [1]")
    format_de_axis(ax_b, axis="y")
    _external_legend_below(ax_b, y_anchor=-0.22, ncol=2, fontsize=6.4)

    _assert_figure_layout_clean(fig, "fig_III_01_comparison_methodology")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_01_comparison_methodology",
        out_dir,
        title="Vergleichsmethodik: 456 L\u00e4ufe Pareto und Dolan\u2013Mor\u00e9",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_02_argesim_classic_benchmarks(out_dir: Path) -> tuple[float, float]:
    """III.2: ARGESIM C01 (chemical), C05 (hysteresis), C07 (pendulum), C12 (collision)."""
    fig, axes = make_figure(2, 2, width_frac=1.0, aspect=0.88)
    fig.set_constrained_layout_pads(h_pad=0.06, hspace=0.10)
    ax_a, ax_b, ax_c, ax_d = axes.flat

    # Panel A: C01 lithium-cluster kinetics
    r01 = solve_c01("esdirk32")
    t01 = np.asarray(r01.times)
    s01 = np.asarray(r01.states)
    ax_a.plot(t01, s01[:, 0], color=PALETTE["blue"], label="r(t) (Trimer)")
    ax_a.plot(t01, s01[:, 1] * 10.0, "--", color=PALETTE["orange"], label="10\u00b7m(t)")
    ax_a.plot(t01, s01[:, 2] * 10.0, ":", color=PALETTE["green"], label="10\u00b7f(t)")
    _panel_title(ax_a, "A", "C01: Defektzentren in LiF", pad=6.0)
    ax_a.set_xlabel("Zeit t [1]")
    ax_a.set_ylabel("Konzentration [1]")
    format_de_axis(ax_a)
    _external_legend_below(ax_a, y_anchor=-0.24, ncol=3, fontsize=7.3)

    # Panel B: C05 two-state hysteresis phase portrait (Abb. 11.2, t in [0, 3.5] s)
    r05 = simulate_c05(t_bound=3.5, output_step=0.01)
    s05 = np.asarray(r05.states)
    modes05 = np.asarray(r05.modes)
    # Plot contiguous mode segments cleanly without jumping across mode transitions
    m1_mask = modes05 == "state-1"
    m2_mask = modes05 == "state-2"
    ax_b.plot(
        np.where(m1_mask, s05[:, 0], np.nan),
        np.where(m1_mask, s05[:, 1], np.nan),
        "-",
        color=PALETTE["blue"],
        label="Modus 1",
    )
    ax_b.plot(
        np.where(m2_mask, s05[:, 0], np.nan),
        np.where(m2_mask, s05[:, 1], np.nan),
        "--",
        color=PALETTE["orange"],
        label="Modus 2",
    )
    ax_b.axvline(C05_UPPER_THRESHOLD, color=PALETTE["slate"], ls=":", lw=1.0, label="Schwellen 2,5 / 5,8")
    ax_b.axvline(C05_LOWER_THRESHOLD, color=PALETTE["slate"], ls=":", lw=1.0)
    for ev in r05.events:
        ax_b.plot(ev.state[0], ev.state[1], "o", ms=5.0, mfc="white", mec=PALETTE["green"], zorder=5)
    _panel_title(ax_b, "B", "C05: Phasenbahn der Hysterese", pad=6.0)
    ax_b.set_xlabel("Zustand y\u2081 [1]")
    ax_b.set_ylabel("Zustand y\u2082 [1]")
    ax_b.set_xlim(2.1, 6.2)
    format_de_axis(ax_b)
    _external_legend_below(ax_b, y_anchor=-0.24, ncol=3, fontsize=7.3)

    # Panel C: C07 constrained pin pendulum phase portrait
    r07 = c07_task_a()
    phi_p = C07Parameters().phi_p
    for key, label, col, ls in (
        ("task_a_i", "Start \u03c6\u2080 = +\u03c0/6", PALETTE["blue"], "-"),
        ("task_a_ii", "Start \u03c6\u2080 = \u2212\u03c0/6", PALETTE["orange"], "--"),
    ):
        res = r07[key]
        st = np.asarray(res.states)
        ax_c.plot(st[:, 0], st[:, 1], ls=ls, color=col, label=label)
    ax_c.axvline(phi_p, color=PALETTE["purple"], ls="-.", lw=1.6, label="Stiftwinkel $\\varphi_p$")
    _panel_title(ax_c, "C", "C07: Stiftpendel-Phasenraum", pad=6.0)
    ax_c.set_xlabel("Winkel \u03c6 [rad]")
    ax_c.set_ylabel("Winkelgeschw. d\u03c6/dt [rad/s]")
    ax_c.set_ylim(-5.2, 4.4)
    format_de_axis(ax_c)
    _external_legend_below(ax_c, y_anchor=-0.24, ncol=3, fontsize=7.3)

    # Panel D: C12 4-sphere collision gaps y1, y2, y3
    r12 = c12_task_a()
    hist = r12["a1_trajectory"]
    t12 = np.asarray([h[0] for h in hist])
    y12 = np.asarray([h[1] for h in hist])
    for idx, (col, lbl) in enumerate(
        ((PALETTE["blue"], "y\u2081 (1\u20132)"), (PALETTE["orange"], "y\u2082 (2\u20133)"), (PALETTE["green"], "y\u2083 (3\u20134)"))
    ):
        ax_d.plot(t12, y12[:, idx], color=col, label=lbl)
    _panel_title(ax_d, "D", "C12: Sto\u00dfkette (e = 0,2)", pad=6.0)
    ax_d.set_xlabel("Zeit t [s]")
    ax_d.set_ylabel("Kugel-Abstand y\u1d62 [m]")
    format_de_axis(ax_d)
    _external_legend_below(ax_d, y_anchor=-0.24, ncol=3, fontsize=7.3)

    _assert_figure_layout_clean(fig, "fig_III_02_argesim_classic_benchmarks")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_02_argesim_classic_benchmarks",
        out_dir,
        title="Klassische ARGESIM-Benchmarks C01, C05, C07, C12",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_03_argesim_des_hybrid(out_dir: Path) -> tuple[float, float]:
    """III.3: C02 assembly, C09 fuzzy tanks, C10 philosophers, C21 diode fold."""
    fig, axes = make_figure(2, 2, width_frac=1.0, aspect=0.88)
    fig.set_constrained_layout_pads(h_pad=0.06, hspace=0.10)
    ax_a, ax_b, ax_c, ax_d = axes.flat

    # Panel A: C02 flexible assembly pallet sweep (10..36)
    pallets = list(range(10, 38, 2))
    throughputs = []
    deadlocks = []
    for n in pallets:
        res = C02Plant(n, controller="first-eligible", unit_timing="exclusive").run()
        throughputs.append(res["throughput"])
        deadlocks.append(bool(res["deadlock"]))

    ok_x = [n for n, dl in zip(pallets, deadlocks) if not dl]
    ok_y = [tp for tp, dl in zip(throughputs, deadlocks) if not dl]
    dl_x = [n for n, dl in zip(pallets, deadlocks) if dl]
    dl_y = [tp for tp, dl in zip(throughputs, deadlocks) if dl]
    ax_a.plot(ok_x, ok_y, "o-", color=PALETTE["blue"], ms=4.2, label="Produktiv (first-excl.)")
    if dl_x:
        ax_a.plot(dl_x, dl_y, "X", color=PALETTE["orange"], ms=6.0, label="Deadlock")
    _panel_title(ax_a, "A", "C02: Montage (ohne Blockade)", pad=6.0)
    ax_a.set_xlabel("Anzahl Paletten N [1]")
    ax_a.set_ylabel("Durchsatz [Paletten / 480 min]")
    format_de_axis(ax_a)
    _external_legend_below(ax_a, y_anchor=-0.24, ncol=2, fontsize=6.7)

    # Panel B: C09 fuzzy two-tank control
    r09 = c09_run_benchmark()
    first = r09.transients[0]
    t09_k = np.asarray(first.times) / 1000.0
    ax_b.plot(t09_k, first.setpoint, ":", color=PALETTE["slate"], lw=1.2, label="Sollwert")
    for res, col in zip(r09.transients, (PALETTE["blue"], PALETTE["orange"], PALETTE["green"])):
        ax_b.plot(np.asarray(res.times) / 1000.0, res.h2, color=col, label=res.controller.value)
    _panel_title(ax_b, "B", "C09: Fuzzy-Zweitankregelung", pad=6.0)
    ax_b.set_xlabel("Zeit t [10\u00b3 s]")
    ax_b.set_ylabel("F\u00fcllstand h\u2082 [m]")
    format_de_axis(ax_b)
    _external_legend_below(ax_b, y_anchor=-0.24, ncol=4, fontsize=6.6)

    # Panel C: C10 dining philosophers chopstick utilization & phase averages
    r10 = c10_task_a()
    phils = [f"P{i}" for i in range(5)]
    x_idx = np.arange(5)
    w = 0.28
    ax_c.bar(x_idx - w, r10.avg_thinking_time_per_philosopher, width=w, color=PALETTE["blue"], label="Denken")
    ax_c.bar(x_idx, r10.avg_waiting_time_per_philosopher, width=w, color=PALETTE["orange"], label="Warten")
    ax_c.bar(x_idx + w, r10.avg_eating_time_per_philosopher, width=w, color=PALETTE["green"], label="Essen")
    ax_c.set_xticks(x_idx)
    ax_c.set_xticklabels(phils)
    max_c = max(
        max(r10.avg_thinking_time_per_philosopher),
        max(r10.avg_waiting_time_per_philosopher),
        max(r10.avg_eating_time_per_philosopher),
    )
    ax_c.set_ylim(0.0, max_c * 1.12)
    _panel_title(ax_c, "C", "C10: Philosophen (Deadlock)", pad=6.0)
    t_dl_str = f"{r10.termination_time:,}".replace(",", ".")
    ax_c.set_xlabel(f"Philosoph ($t_{{\\mathrm{{DL}}}} = {t_dl_str}$)")
    ax_c.set_ylabel("Mittlere Phasendauer [Takte]")
    format_de_axis(ax_c, axis="y")
    _external_legend_below(ax_c, y_anchor=-0.24, ncol=3, fontsize=7.3)

    # Panel D: C21 RLC + Shockley Diode Fold & Operating Trajectory (Abb. 13.2)
    params21 = C21RLCDiodeParameters()
    z_turn = params21.u_t * math.log(params21.u_t / (params21.r2 * params21.i_s))
    b_turn = z_turn - params21.r2 * params21.i_s * (math.exp(z_turn / params21.u_t) - 1.0)

    z_low = np.linspace(-0.04, z_turn, 180)
    b_low = z_low - params21.r2 * params21.i_s * (np.exp(z_low / params21.u_t) - 1.0)
    z_high = np.linspace(z_turn, z_turn + 0.055, 120)
    b_high = z_high - params21.r2 * params21.i_s * (np.exp(z_high / params21.u_t) - 1.0)

    ax_d.plot(b_low, z_low, color=PALETTE["blue"], label="Physik. Ast")
    ax_d.plot(b_high, z_high, "--", color=PALETTE["orange"], label="Instabil (Falte)")
    ax_d.plot(
        b_turn,
        z_turn,
        "D",
        ms=5.5,
        color=PALETTE["purple"],
        label=f"Falte ({format_de_number(b_turn, 3)}; {format_de_number(z_turn, 3)} V)",
    )
    res21 = simulate_c21_rlc_diode(
        C21DiodeModel.SHOCKLEY_DAE, parameters=params21, t_bound=1.5 / params21.f
    )
    b_traj = np.asarray(
        [
            params21.r2 * cur + uc
            for cur, uc in zip(res21.current, res21.capacitor_voltage)
        ]
    )
    ax_d.plot(b_traj, res21.diode_voltage, "-.", lw=2.0, color=PALETTE["green"], label="Betriebsbahn (DAE)", zorder=4)
    _panel_title(ax_d, "D", "C21: Diodenfalte & Betriebsbahn", pad=6.0)
    ax_d.set_xlabel("$b = R_2\\cdot i_L + u_C$ [V]")
    ax_d.set_ylabel("Diodenspannung $u_D$ [V]")
    ax_d.set_xlim(-0.05, 0.31)
    ax_d.set_ylim(-0.05, 0.38)
    format_de_axis(ax_d)
    _external_legend_below(ax_d, y_anchor=-0.24, ncol=2, fontsize=6.6)

    _assert_figure_layout_clean(fig, "fig_III_03_argesim_des_hybrid")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_03_argesim_des_hybrid",
        out_dir,
        title="ARGESIM DES- und Hybrid-Benchmarks C02, C09, C10, C21",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_04_c19r_groundwater(out_dir: Path) -> tuple[float, float]:
    """III.4: C19R groundwater advection-dispersion profile & grid convergence."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.52)

    # Panel A: Transverse concentration profile at x=50 m for t = 50, 100, 150 days
    rows_4m = c19_task_a(nx=19, ny=11, dx=4.0, dy=4.0, profiles=True)
    for day, col, marker, ls, mfc, ms, zord in (
        (150, PALETTE["green"], "s", "-", PALETTE["green"], 5.2, 3),
        (100, PALETTE["blue"], "o", "--", "white", 3.8, 5),
        (50, PALETTE["amber"], "^", ":", PALETTE["amber"], 4.2, 6),
    ):
        sub = [r for r in rows_4m if r["day"] == day]
        ys = [r["y_m"] for r in sub]
        mol_vals = [r["mol"] for r in sub]
        ana_vals = [c19_analytical_transient(50.0, y, day * 86400.0) for y in ys]
        ax_a.plot(ys, ana_vals, ls=ls, color=col, lw=1.4, zorder=zord, label=f"t = {day} d (analyt.)")
        ax_a.plot(
            ys,
            mol_vals,
            marker,
            ls="none",
            ms=ms,
            mfc=mfc,
            mec=col,
            color=col,
            zorder=zord,
            label=f"t = {day} d (MOL 4m)",
        )

    _panel_title(ax_a, "A", "C19R Querprofil (x = 50 m)")
    ax_a.set_xlabel("Querkoordinate y [m]")
    ax_a.set_ylabel("Konzentration C [mg/m\u00b3]")
    ax_a.set_xlim(-21.0, 21.0)
    ax_a.set_ylim(-500.0, 17500.0)
    format_de_axis(ax_a)
    ax_a.legend(loc="upper left", fontsize=6.1, ncol=1)

    # Panel B: Grid convergence at x = 50 m, t = 150 days across dx = 8, 4, 2 m
    grids = [
        (10, 6, 8.0),
        (19, 11, 4.0),
        (36, 21, 2.0),
    ]
    dxs = []
    l2_errs = []
    peak_errs = []
    for nx, ny, dx in grids:
        rows = c19_task_a(nx=nx, ny=ny, dx=dx, dy=dx, profiles=True)
        sub150 = [r for r in rows if r["day"] == 150]
        mol_c = np.asarray([r["mol"] for r in sub150])
        ref_c = np.asarray([c19_homogeneous_transient(50.0, r["y_m"], 150 * 86400.0) for r in sub150])
        rel_l2 = float(np.linalg.norm(mol_c - ref_c) / max(np.linalg.norm(ref_c), 1e-12))
        pk_err = float(abs(np.max(mol_c) - np.max(ref_c)) / max(np.max(ref_c), 1e-12))
        dxs.append(dx)
        l2_errs.append(rel_l2)
        peak_errs.append(pk_err)

    ax_b.loglog(dxs, l2_errs, "o-", color=PALETTE["blue"], label="Rel. L\u2082-Profilfehler (t = 150 d)")
    ax_b.loglog(dxs, peak_errs, "s--", color=PALETTE["orange"], label="Rel. Peakfehler bei y = 0")
    ref_line = [l2_errs[0] * (dx / dxs[0]) for dx in dxs]
    ax_b.loglog(dxs, ref_line, ":", color=PALETTE["slate"], label="Steigung O(\u0394x)")
    ax_b.set_xticks(dxs)
    ax_b.set_xticklabels([format_de_number(dx, 2) for dx in dxs])
    ax_b.minorticks_off()
    _panel_title(ax_b, "B", "C19R Gitterkonvergenz (x = 50 m)")
    ax_b.set_xlabel("Gitterweite \u0394x = \u0394y [m]")
    ax_b.set_ylabel("Relativer Fehler zur Referenz [1]")
    ax_b.legend(loc="upper left", fontsize=6.9)

    _assert_figure_layout_clean(fig, "fig_III_04_c19r_groundwater")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_04_c19r_groundwater",
        out_dir,
        title="C19R Grundwassertransport und Gitterkonvergenz",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_05_cp2_cavity_study(out_dir: Path) -> tuple[float, float]:
    """III.5: CP2 lid-driven cavity Ghia centerline u(y)/v(x) & grid convergence."""
    prof = np.load(LAB_CP2_DIR / "kavitaet_profile.npz")
    stat = json.loads((LAB_CP2_DIR / "kavitaet_stationaer.json").read_text(encoding="ascii"))

    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.58)
    fig.set_constrained_layout_pads(h_pad=0.06, hspace=0.08)

    # Panel A: Centerlines u(y) and v(x) vs Ghia 1982
    ghia_u = prof["ghia_u"]
    ghia_v = prof["ghia_v"]
    for key, label, col, ls in (
        ("profile_65", "D2Q9 65\u00b2", PALETTE["amber"], ":"),
        ("profile_129", "D2Q9 129\u00b2", PALETTE["orange"], "--"),
        ("profile_257", "D2Q9 257\u00b2", PALETTE["blue"], "-"),
    ):
        arr = prof[key]
        ax_a.plot(arr[0], arr[1], ls=ls, color=col, label=f"{label}: u(0,5; y)")
        if key == "profile_257":
            ax_a.plot(arr[0], arr[2], "-", color=PALETTE["green"], label=f"{label}: v(x; 0,5)")

    ax_a.plot(ghia_u[:, 0], ghia_u[:, 1], "o", ms=5.0, mfc="white", mec=PALETTE["navy"], label="Ghia u (Re=1000)")
    ax_a.plot(ghia_v[:, 0], ghia_v[:, 1], "D", ms=4.8, mfc="white", mec=PALETTE["green"], label="Ghia v (Re=1000)")
    ax_a.axhline(0.0, color=PALETTE["slate"], lw=0.7)
    _panel_title(ax_a, "A", "CP2 Kavit\u00e4t: Ghia-Mittellinien")
    ax_a.set_xlabel("Normierte Koordinate y/L bzw. x/L [1]")
    ax_a.set_ylabel("Normierte Geschwindigkeit u/U\u2080, v/U\u2080 [1]")
    ax_a.set_ylim(-0.62, 1.25)
    format_de_axis(ax_a)
    _external_legend_below(ax_a, y_anchor=-0.22, ncol=2, fontsize=6.9)

    # Panel B: Transient approach to steady state from kavitaet_stationaer.json
    for grid_info, col, marker in zip(
        stat["grids"], (PALETTE["amber"], PALETTE["orange"], PALETTE["blue"]), ("^", "s", "o")
    ):
        n_val = grid_info["n"]
        pts = [(s, max(val, 1e-7)) for s, val in grid_info["approach_to_last"] if val > 0]
        if not pts:
            continue
        # The archived equilibrium-lid campaign normalizes its last saved step
        # by the distance between wall nodes. Reuse its recorded time scale.
        tick_duration = grid_info["t_convective"] / grid_info["steps"]
        ts_conv = [step * tick_duration for step, _ in pts]
        vals = [v for _, v in pts]
        ax_b.semilogy(
            ts_conv,
            vals,
            marker=marker,
            ls="-",
            color=col,
            label=f"Gitter {n_val}\u00d7{n_val}",
        )
    _panel_title(ax_b, "B", "Station\u00e4rer Anlauf (Re = 1000)")
    ax_b.set_xlabel("Wandknoten: t* = n\u00b7U\u2080/(N\u22121)")
    ax_b.set_ylabel("Rel. Differenz zum Endfeld [1]")
    format_de_axis(ax_b, axis="x")
    ax_b.legend(loc="upper right", fontsize=7.2)

    _assert_figure_layout_clean(fig, "fig_III_05_cp2_cavity_study")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_05_cp2_cavity_study",
        out_dir,
        title="CP2 Lid-Driven-Cavity Vergleichsstudie",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_06_parallel_studies(out_dir: Path) -> tuple[float, float]:
    """III.6: CP1 & CP2 parallel scaling (threads vs processes) + QSS diffusion scaling."""
    payload = json.loads(DATA_M3.read_text(encoding="ascii"))
    scaling = payload["benchmarks"]["cp1_cp2_worker_scaling"]
    qss_sc = payload["benchmarks"]["qss_vs_classical_scaling"]

    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.56)

    # Panel A: CP1 & CP2 speedup bar/line summary at physical (p=2) vs SMT (p=4)
    categories = [
        "CP1-B\nThr\np=2",
        "CP2-S\nThr\np=2",
        "CP2-S\nThr\np=4",
        "CP2-S\nProz\np=2",
        "CP2-S\nProz\np=4",
        "CP2-W\nProz\np=2",
        "CP2-W\nProz\np=4",
    ]
    vals = [
        scaling["cp1_task_b_thread"]["speedup"],
        scaling["cp2_strong_scaling"]["thread"]["points"][1]["speedup"],
        scaling["cp2_strong_scaling"]["thread"]["points"][2]["speedup"],
        scaling["cp2_strong_scaling"]["process"]["points"][1]["speedup"],
        scaling["cp2_strong_scaling"]["process"]["points"][2]["speedup"],
        scaling["cp2_weak_scaling_process"]["points"][1]["speedup"],
        scaling["cp2_weak_scaling_process"]["points"][2]["speedup"],
    ]
    cols = [
        PALETTE["orange"] if v < 1.0 else PALETTE["green"]
        for v in vals
    ]
    bars = ax_a.bar(range(len(categories)), vals, color=cols, width=0.6)
    ax_a.axhline(1.0, color=PALETTE["slate"], ls="--", lw=1.0)
    for bar, v in zip(bars, vals):
        ax_a.text(
            bar.get_x() + bar.get_width() / 2.0,
            v + 0.05,
            format_de_number(v, 3),
            ha="center",
            va="bottom",
            fontsize=7.2,
        )
    ax_a.set_xticks(range(len(categories)))
    ax_a.set_xticklabels(categories, fontsize=7.2)
    ax_a.set_ylim(0.0, max(vals) * 1.18)
    _panel_title(ax_a, "A", "CP1/CP2: Threads vs. Prozesse")
    ax_a.set_ylabel("Speedup S(p) [1]")
    format_de_axis(ax_a, axis="y")

    # Panel B: QSS vs classical RK45 on 20-node diffusion (wall time vs RHS calls)
    solvers = qss_sc["solvers"]
    wall_by_method = {row["method"]: row["wall_s"] * 1e3 for row in solvers}
    rk45_higher = wall_by_method.get("rk45", 0.0) >= wall_by_method.get("qss3", 0.0)
    b_offsets = {
        "rk45": (1.28, 2.25 if rk45_higher else 0.78, "left"),
        "qss3": (1.18, 0.78 if rk45_higher else 2.25, "left"),
        "qss2": (1.22, 0.88, "left"),
        "qss1": (1.22, 1.12, "left"),
        "liqss2": (0.76, 0.90, "right"),
        "liqss1": (0.76, 0.88, "right"),
    }
    for idx, row in enumerate(solvers):
        m = row["method"]
        rhs = max(row["rhs_evaluations"], 1)
        wall_ms = row["wall_s"] * 1e3
        col = COLOR_CYCLE[idx % len(COLOR_CYCLE)]
        ax_b.loglog(rhs, wall_ms, "o", ms=7.0, color=col)
        xm, ym, ha_val = b_offsets.get(m, (1.15 if rhs < 5000 else 0.78, 1.0, "left" if rhs < 5000 else "right"))
        ax_b.annotate(
            f"{m}\n(L\u2082={format_de_number(row['rel_l2_error'], 2)})",
            xy=(rhs, wall_ms),
            xytext=(rhs * xm, wall_ms * ym),
            fontsize=7.0,
            ha=ha_val,
            va="center",
            color=PALETTE["ink"],
            arrowprops={"arrowstyle": "-", "color": PALETTE["slate"], "lw": 0.6} if m in ("rk45", "qss3") else None,
        )
    ax_b.set_xlim(10, 2.2e5)
    ax_b.set_ylim(0.35, 3500.0)
    _panel_title(ax_b, "B", "Diffusion N = 20: QSS vs. RK45")
    ax_b.set_xlabel("RHS-Auswertungen [1]")
    ax_b.set_ylabel("Laufzeit [ms]")

    _assert_figure_layout_clean(fig, "fig_III_06_parallel_studies")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_06_parallel_studies",
        out_dir,
        title="Parallelisierungsstudien CP1, CP2 und QSS",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_07_sciml_c18_ident(out_dir: Path) -> tuple[float, float]:
    """III.7: C18 digitized 100 Hz identification (ARX vs static/recurrent ANN)."""
    train_ds, val_ds = c18_digitized_data()
    sciml = json.loads(DATA_M4_SCIML.read_text(encoding="ascii"))
    c18_gap = sciml["negative_results"]["c18_identification_gap"]

    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.58)
    fig.set_constrained_layout_pads(h_pad=0.06, hspace=0.08)

    # Panel A: Digitized 100 Hz force signal (validation segment) & thickening
    t_val = np.arange(len(val_ds.force)) / val_ds.sampling_hz
    t_tr = np.arange(len(train_ds.force)) / train_ds.sampling_hz
    ax_a.plot(t_tr[:800], train_ds.force[:800], color=PALETTE["slate"], alpha=0.75, lw=1.0, label="Training: Kraft F (100 Hz)")
    ax_a.plot(t_val[:800], val_ds.force[:800], color=PALETTE["blue"], lw=1.2, label="Validierung: Kraft F (100 Hz)")
    ax_a.plot(t_val[:800], np.asarray(val_ds.thickening[:800]) * 5.0, "--", color=PALETTE["orange"], lw=1.0, label="Validierung: 5\u00b7Verdickung u(t)")
    _panel_title(ax_a, "A", "C18: 100-Hz-Signale (digitalisiert)")
    ax_a.set_xlabel("Zeit t [s]")
    ax_a.set_ylabel("Normierte Amplitude [1]")
    ax_a.set_ylim(-0.3, 5.5)
    format_de_axis(ax_a)
    _external_legend_below(ax_a, y_anchor=-0.24, ncol=2, fontsize=7.2)

    # Panel B: Validation correlation comparison (ARX vs Parallel ANN vs Dynamic ANN)
    models = [
        "ARX\n(linear)",
        "Par.\nANN",
        "Dyn. ANN\n(1-Schritt)",
        "Dyn. ANN\n(Freilauf)",
    ]
    corrs = [
        c18_gap["linear_arx_val_corr"],
        c18_gap["parallel_ann_val_corr"],
        c18_gap["dynamic_ann_one_step_val_corr"],
        c18_gap["dynamic_ann_free_run_val_corr"],
    ]
    pub_refs = [0.94, 0.98, 0.98, 0.98]
    x_pos = np.arange(len(models)) * 1.75
    w = 0.36
    b1 = ax_b.bar(
        x_pos - w * 1.12,
        corrs,
        width=w,
        color=PALETTE["blue"],
        label="5-Hz-Unterabtastung (Rekonstr.)",
    )
    b2 = ax_b.bar(
        x_pos + w * 1.12,
        pub_refs,
        width=w,
        color=PALETTE["grid"],
        edgecolor=PALETTE["slate"],
        label="Histor. 100-Hz-Lit. (Beli\u010d)",
    )
    ax_b.bar_label(
        b1,
        labels=[format_de_number(v, 3) for v in corrs],
        padding=4,
        fontsize=6.2,
        color=PALETTE["ink"],
    )
    ax_b.bar_label(
        b2,
        labels=[format_de_number(v, 3) for v in pub_refs],
        padding=4,
        fontsize=6.2,
        color=PALETTE["slate"],
    )
    ax_b.set_xticks(x_pos)
    ax_b.set_xticklabels(models, fontsize=7.2)
    ax_b.set_xlim(-0.88, x_pos[-1] + 0.88)
    ax_b.set_ylim(0.0, 1.22)
    _panel_title(ax_b, "B", "Identifikationsl\u00fccke (Validierung)")
    ax_b.set_ylabel("Korrelationskoeffizient r [1]")
    format_de_axis(ax_b, axis="y")
    _external_legend_below(ax_b, y_anchor=-0.24, ncol=1, fontsize=7.2)

    _assert_figure_layout_clean(fig, "fig_III_07_sciml_c18_ident")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_07_sciml_c18_ident",
        out_dir,
        title="SciML Systemidentifikation an C18",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_08_neural_operators_compare(out_dir: Path) -> tuple[float, float]:
    """III.8: Multi-seed Neural Operator comparison & resolution transfer."""
    sciml = json.loads(DATA_M4_SCIML.read_text(encoding="ascii"))
    rows = sciml["coupled_diffusion_study"]["rows"]
    pc = sciml["pointcloud_geometry_study"]

    # Aggregate mean over seeds per model
    by_model: dict[str, list[dict]] = {}
    for r in rows:
        by_model.setdefault(r["model"], []).append(r)

    order = [
        "Classical-Strang-FD",
        "Classical-POD-Linear",
        "ModalPhysicsOperator",
        "HybridCorrectedSolver",
        "TFNO2d",
        "SFNO2d",
        "CoDANO2d",
        "UNO2d",
        "FNO2d",
        "UQNO2d",
        "LocalNO2d",
    ]
    names = []
    in13 = []
    res25 = []
    params = []
    infer_ms = []
    for m in order:
        if m not in by_model:
            continue
        grp = by_model[m]
        names.append(m.replace("Classical-Strang-FD", "DST-Strang").replace("Classical-", "").replace("Operator", ""))
        params.append(max(int(grp[0]["real_parameters"]), 1))
        in13.append(float(np.mean([g["in_dist_rel_l2_13"] for g in grp])))
        r25_vals = [g["res_transfer_rel_l2_25"] for g in grp if g["res_transfer_rel_l2_25"] is not None]
        res25.append(float(np.mean(r25_vals)) if r25_vals else float("nan"))
        infer_ms.append(float(np.mean([g["budget"]["inference_wall_s_per_query"] for g in grp])) * 1e3)

    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.68)
    fig.set_constrained_layout_pads(h_pad=0.06, hspace=0.08)

    # Panel A: Error comparison (13x13 vs 25x25 resolution transfer) + point-cloud FNOGNO/GINO
    y_pos = np.arange(len(names) + 2)
    full_names = names + ["FNOGNO (Punktwolke)", "GINO (Punktwolke)"]
    full_in = in13 + [pc["FNOGNO"]["test_rel_l2"], pc["GINO"]["test_rel_l2"]]
    full_res = res25 + [float("nan"), float("nan")]

    h_bar = 0.36
    ax_a.barh(y_pos - h_bar / 2, full_in, height=h_bar, color=PALETTE["blue"], label="In-Dist. (13\u00d713 oder Punktwolke)")
    valid_res_y = [yp + h_bar / 2 for yp, v in zip(y_pos, full_res) if not math.isnan(v)]
    valid_res_v = [v for v in full_res if not math.isnan(v)]
    ax_a.barh(valid_res_y, valid_res_v, height=h_bar, color=PALETTE["orange"], label="Aufl\u00f6sungstransfer (25\u00d725)")
    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels(full_names, fontsize=6.6)
    ax_a.invert_yaxis()
    _panel_title(ax_a, "A", "Rel. L\u2082-Fehler (Operatorklassen)")
    ax_a.set_xlabel("Relativer L\u2082-Testfehler [1]")
    ax_a.set_xlim(0.0, max(full_in) * 1.15)
    format_de_axis(ax_a, axis="x")
    _external_legend_below(ax_a, y_anchor=-0.18, ncol=2, fontsize=6.8)

    # Panel B: Amortized batch time per profile vs Error (log-log) with deterministic collision-free placement
    ax_b.set_xscale("log")
    ax_b.set_yscale("log")
    ax_b.set_xlim(0.0028, 14.0)
    ax_b.set_ylim(0.0028, 0.90)
    ax_b.axvline(infer_ms[0], color=PALETTE["slate"], ls=":", lw=1.0)

    model_styles = {
        "DST-Strang": ("s", PALETTE["green"], PALETTE["green"], 5.8),
        "POD-Linear": ("D", PALETTE["green"], "white", 5.5),
        "ModalPhysics": ("^", "#006B52", "#006B52", 6.2),
        "HybridCorrectedSolver": ("P", PALETTE["green"], PALETTE["green"], 6.4),
        "TFNO2d": ("o", PALETTE["blue"], PALETTE["blue"], 5.8),
        "SFNO2d": ("^", PALETTE["orange"], PALETTE["orange"], 6.2),
        "CoDANO2d": ("v", PALETTE["purple"], PALETTE["purple"], 6.2),
        "UNO2d": ("D", PALETTE["amber"], PALETTE["amber"], 5.4),
        "FNO2d": ("s", PALETTE["sky"], PALETTE["sky"], 5.6),
        "UQNO2d": ("P", PALETTE["indigo"], PALETTE["indigo"], 6.4),
        "LocalNO2d": ("*", "#882255", "#882255", 7.8),
    }

    phys_items: list[tuple[str, float, float]] = []
    neural_items: list[tuple[str, float, float]] = []
    keyed_handles = []

    from matplotlib.patches import Rectangle
    from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator

    ax_ins = ax_b.inset_axes([0.18, 0.56, 0.35, 0.40])
    ax_ins.set_xscale("log")
    ax_ins.set_yscale("log")
    ax_ins.set_xlim(0.28, 1.25)
    ax_ins.set_ylim(0.148, 0.265)
    ax_ins.set_facecolor("#FAFBFD")
    for sp in ax_ins.spines.values():
        sp.set_edgecolor(PALETTE["slate"])
        sp.set_linewidth(0.8)

    for idx_m, (nm, inf_t, err_v, _p_cnt) in enumerate(zip(names, infer_ms, in13, params), start=1):
        is_phys = ("Strang" in nm) or ("Hybrid" in nm) or ("Modal" in nm) or ("POD" in nm)
        marker, col, mfc, msize = model_styles.get(nm, ("o", PALETTE["blue"], PALETTE["blue"], 5.8))
        short_nm = nm
        line_h, = ax_b.loglog(
            inf_t,
            err_v,
            marker=marker,
            ls="none",
            ms=msize,
            color=col,
            mfc=mfc,
            mec=PALETTE["ink"],
            mew=0.65,
            label=f"({idx_m}) {short_nm}",
            zorder=4,
        )
        keyed_handles.append(line_h)
        if is_phys:
            phys_items.append((f"({idx_m})", inf_t, err_v))
        else:
            ax_ins.loglog(
                inf_t,
                err_v,
                marker=marker,
                ls="none",
                ms=msize + 0.4,
                color=col,
                mfc=mfc,
                mec=PALETTE["ink"],
                mew=0.70,
                zorder=4,
            )
            neural_items.append((f"({idx_m})", inf_t, err_v))

    # Configure inset locators/formatters AFTER loglog() calls so Matplotlib does not reset them
    ax_ins.minorticks_off()
    ax_ins.xaxis.set_minor_locator(NullLocator())
    ax_ins.yaxis.set_minor_locator(NullLocator())
    ax_ins.xaxis.set_major_locator(FixedLocator([0.4, 0.6, 1.0]))
    ax_ins.xaxis.set_major_formatter(FixedFormatter(["0,4", "0,6", "1,0"]))
    ax_ins.yaxis.set_major_locator(FixedLocator([0.16, 0.20, 0.24]))
    ax_ins.yaxis.set_major_formatter(FixedFormatter(["0,16", "0,20", "0,24"]))
    ax_ins.tick_params(labelsize=5.5, pad=1.5, length=2.5, width=0.6)
    ax_ins.grid(True, which="major", color=PALETTE["grid"], lw=0.5)

    zoom_box = Rectangle(
        (0.28, 0.148),
        1.25 - 0.28,
        0.265 - 0.148,
        fill=False,
        edgecolor=PALETTE["slate"],
        linestyle="--",
        linewidth=0.8,
        zorder=3,
    )
    ax_b.add_patch(zoom_box)
    ax_b.annotate(
        "",
        xy=(0.28, 0.265),
        xytext=(0.18 + 0.35, 0.56 + 0.40),
        xycoords="data",
        textcoords=ax_b.transAxes,
        arrowprops={"arrowstyle": "-", "color": PALETTE["slate"], "lw": 0.65, "ls": ":"},
        zorder=2,
    )
    ax_b.annotate(
        "",
        xy=(0.28, 0.148),
        xytext=(0.18 + 0.35, 0.56),
        xycoords="data",
        textcoords=ax_b.transAxes,
        arrowprops={"arrowstyle": "-", "color": PALETTE["slate"], "lw": 0.65, "ls": ":"},
        zorder=2,
    )

    _panel_title(ax_b, "B", "Batch-Zeit vs. Genauigkeit")
    ax_b.set_xlabel("Batch-Zeit je Profil [ms]")
    ax_b.set_ylabel("In-Distribution Rel. L\u2082-Fehler [1]")
    _external_legend_below(ax_b, y_anchor=-0.19, ncol=2, fontsize=6.6)
    ok_phys = _place_collision_free_annotations(
        fig,
        ax_b,
        phys_items,
        ref_x=infer_ms[0],
        fontsize=6.8,
        clearance_pt=4.5,
    )
    ok_ins = _place_collision_free_annotations(
        fig,
        ax_ins,
        neural_items,
        ref_x=None,
        fontsize=5.8,
        clearance_pt=2.5,
    )
    if not ok_phys or not ok_ins:
        raise RuntimeError("fig_III_08: numbered point markers collided")

    _assert_figure_layout_clean(fig, "fig_III_08_neural_operators_compare")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_08_neural_operators_compare",
        out_dir,
        title="Vergleich klassischer und neuronaler Operatoren",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_09_rollout_ood_uq_hybrid(out_dir: Path) -> tuple[float, float]:
    """III.9: OOD error, split Conformal UQ (%) & dimensionless Hybrid alpha in separate panels."""
    import matplotlib.pyplot as plt

    sciml = json.loads(DATA_M4_SCIML.read_text(encoding="ascii"))
    study = sciml["coupled_diffusion_study"]
    rows = study["rows"]
    uq = study["uq_calibration"]
    hb = study["hybrid_fallback"]
    roll = sciml["negative_results"]["autoregressive_rollout_1d"]

    width_in, height_in = apply_book_style(width_frac=1.0, aspect=0.60)
    fig = plt.figure(figsize=(width_in, height_in), constrained_layout=True)
    fig.set_constrained_layout_pads(h_pad=0.06, hspace=0.10, wspace=0.06)
    gs = GridSpec(2, 2, figure=fig, width_ratios=[1.10, 1.0], height_ratios=[1.0, 1.0])

    ax_a = fig.add_subplot(gs[:, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, 1])

    # Panel A: In-Distribution vs OOD High-Frequency Error across key models
    sel_models = [
        "Classical-Strang-FD",
        "HybridCorrectedSolver",
        "ModalPhysicsOperator",
        "CoDANO2d",
        "FNO2d",
        "TFNO2d",
        "SFNO2d",
    ]
    labels = []
    err_in = []
    err_ood = []
    for m in sel_models:
        grp = [r for r in rows if r["model"] == m]
        labels.append(m.replace("Classical-Strang-FD", "DST-Strang").replace("Classical-", "").replace("Operator", "").replace("CorrectedSolver", ""))
        err_in.append(float(np.mean([g["in_dist_rel_l2_13"] for g in grp])))
        err_ood.append(float(np.mean([g["ood_high_freq_rel_l2"] for g in grp])))

    x = np.arange(len(labels))
    w = 0.36
    ax_a.bar(x - w / 2, err_in, width=w, color=PALETTE["blue"], label="In-Distribution")
    ax_a.bar(x + w / 2, err_ood, width=w, color=PALETTE["orange"], label="OOD Hochfrequenz")
    ax_a.set_xticks(x)
    ax_a.set_xticklabels(
        [lbl.replace("ModalPhysics", "Modal") for lbl in labels],
        fontsize=6.9,
        rotation=32,
        ha="right",
    )
    ax_a.set_ylabel("Relativer L\u2082-Fehler [1]")
    ax_a.set_ylim(0.0, max(err_ood) * 1.12)
    format_de_axis(ax_a, axis="y")
    _panel_title(ax_a, "A", "Feldfehler bei h\u00f6heren Frequenzen")
    _external_legend_below(ax_a, y_anchor=-0.20, ncol=2, fontsize=6.9)

    # Panel B: Conformal UQ Coverage ONLY ([%], with 90% target line ONLY here)
    uq_labels = [
        "In-Dist\n(punktweise)",
        "In-Dist\n(simultan)",
        "OOD HF\n(punktweise)",
    ]
    uq_vals = [
        uq["in_dist_empirical_coverage"] * 100.0,
        uq["in_dist_simultaneous_field_coverage"] * 100.0,
        uq["ood_high_freq_empirical_coverage"] * 100.0,
    ]
    uq_cols = [PALETTE["green"], PALETTE["sky"], PALETTE["orange"]]
    bars_b = ax_b.bar(np.arange(3), uq_vals, color=uq_cols, width=0.52)
    target_pct = uq["target_coverage"] * 100.0
    ax_b.axhline(
        target_pct,
        color=PALETTE["slate"],
        ls="--",
        lw=1.1,
        label=f"UQ-Ziel {format_de_number(target_pct, 2)} %",
    )
    ax_b.bar_label(
        bars_b,
        labels=[
            f"{format_de_number(uq_vals[0], 3)} %",
            "",
            "",
        ],
        padding=3,
        fontsize=7.0,
        color=PALETTE["ink"],
    )
    ax_b.text(
        bars_b[1].get_x() + bars_b[1].get_width() / 2.0,
        uq_vals[1] + 2.2,
        f"{format_de_number(uq_vals[1], 3)} %",
        ha="center",
        va="bottom",
        fontsize=7.0,
        color=PALETTE["ink"],
    )
    ax_b.text(
        bars_b[2].get_x() + bars_b[2].get_width() / 2.0,
        uq_vals[2] - 6.0,
        f"{format_de_number(uq_vals[2], 3)} %",
        ha="center",
        va="top",
        fontsize=7.0,
        fontweight="bold",
        color="white",
    )
    ax_b.set_xticks(np.arange(3))
    ax_b.set_xticklabels(uq_labels, fontsize=7.0)
    ax_b.set_ylim(0.0, 126.0)
    ax_b.set_ylabel("Abdeckung [%]")
    format_de_axis(ax_b, axis="y")
    _panel_title(ax_b, "B", "Conformal UQ-Abdeckung (sample_max)")
    ax_b.legend(loc="upper right", fontsize=7.0, frameon=True, facecolor="white", edgecolor="none")

    # Panel C: Dimensionless Hybrid Blend Weight alpha in [0, 1] ONLY (NO percent, NO 90% line)
    alpha_labels = ["In-Dist\n(nominal)", "HF + Amplitude\nmal 2,5"]
    alpha_vals = [hb["in_dist_mean_alpha"], hb["ood_mean_alpha"]]
    alpha_cols = [PALETTE["blue"], PALETTE["purple"]]
    bars_c = ax_c.bar(np.arange(2), alpha_vals, color=alpha_cols, width=0.42)
    ax_c.bar_label(
        bars_c,
        labels=[format_de_number(v, 3) for v in alpha_vals],
        padding=4,
        fontsize=7.0,
        color=PALETTE["ink"],
    )
    ax_c.text(
        1.0,
        0.96,
        f"FNO1d-Rollout (30 Schr.):\n{format_de_number(roll['initial_rel_l2'], 3)} \u2192 "
        f"{format_de_number(roll['final_rel_l2'], 3)} "
        f"({format_de_number(roll['error_growth_ratio'], 4)}\u00d7)",
        ha="center",
        va="center",
        fontsize=7.0,
        color=PALETTE["orange"],
        bbox={"boxstyle": "round,pad=0.25", "fc": "#FCEEE8", "ec": PALETTE["orange"], "lw": 0.9},
    )
    ax_c.set_xticks(np.arange(2))
    ax_c.set_xticklabels(alpha_labels, fontsize=7.0)
    ax_c.set_xlim(-0.55, 1.65)
    ax_c.set_ylim(0.0, 1.28)
    ax_c.set_ylabel("Mischgewicht \u03b1 [1]")
    format_de_axis(ax_c, axis="y")
    _panel_title(ax_c, "C", "Hybrid-Gewicht \u03b1 & 1D-Rollout")

    _assert_figure_layout_clean(fig, "fig_III_09_rollout_ood_uq_hybrid")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_09_rollout_ood_uq_hybrid",
        out_dir,
        title="Rollout-Instabilit\u00e4t, OOD-Versagen, UQ und Hybrid-Fallback",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_10_pod_rom_kalman(out_dir: Path) -> tuple[float, float]:
    """III.10: POD singular value decay, Galerkin ROM error & Luenberger/Kalman estimation."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.52)

    # Panel A: 1D Heat POD singular values & Galerkin ROM error for ranks r=1,2,4,8
    n_int = 24
    a_full, b_full = build_heat_1d_operators(n_int, diffusivity=0.25, length=1.0)
    dt = 0.01
    a_d, b_d = discretize_zoh(a_full, b_full, dt)
    snaps = []
    for u_val in ((1.0, 0.0), (0.0, 1.0), (0.8, 0.5)):
        x = np.zeros(n_int, dtype=np.float64)
        u_vec = np.asarray(u_val, dtype=np.float64)
        for _ in range(60):
            x = a_d @ x + b_d @ u_vec
            snaps.append(x.copy())
    snap_mat = np.column_stack(snaps)
    pod_full = compute_pod(snap_mat, max_modes=12, center=False)
    svals = pod_full.singular_values[:12]
    ranks = np.arange(1, len(svals) + 1)

    ax_a.semilogy(ranks, svals / svals[0], "o-", color=PALETTE["blue"], label="Norm. Singul\u00e4rwerte $\\sigma_k / \\sigma_1$")

    # Compute Galerkin ROM trajectory error for r=1, 2, 4, 6, 8 on test input u=(1, 0.3)
    rom_ranks = [1, 2, 4, 6, 8]
    rom_errs = []
    x_fom = np.zeros(n_int, dtype=np.float64)
    u_test = np.array([1.0, 0.3], dtype=np.float64)
    fom_traj = []
    for _ in range(80):
        x_fom = a_d @ x_fom + b_d @ u_test
        fom_traj.append(x_fom.copy())
    fom_mat = np.column_stack(fom_traj)

    for r in rom_ranks:
        pod_r = compute_pod(snap_mat, max_modes=r, center=False)
        rom = GalerkinROM(pod_r, a_full, b_full)
        ar_d, br_d = discretize_zoh(rom.a_red, rom.b_red, dt)
        z = np.zeros(r, dtype=np.float64)
        rom_traj = []
        for _ in range(80):
            z = ar_d @ z + br_d @ u_test
            rom_traj.append(pod_r.decode(z))
        rom_mat = np.column_stack(rom_traj)
        rom_errs.append(float(np.linalg.norm(rom_mat - fom_mat) / np.linalg.norm(fom_mat)))

    ax_a.semilogy(rom_ranks, rom_errs, "s--", color=PALETTE["orange"], label="Galerkin-ROM Rel. Fehler")
    _panel_title(ax_a, "A", "POD-Zerfall & Galerkin-ROM")
    ax_a.set_xlabel("Modenindex / ROM-Rang r [1]")
    ax_a.set_ylabel("Normierte Amplitude / Fehler [1]")
    format_de_axis(ax_a, axis="x")
    ax_a.legend(loc="upper right", fontsize=6.9)

    # Panel B: Luenberger observer vs Kalman filter under measurement noise
    rng = np.random.default_rng(42)
    a_c = np.array([[0.0, 1.0], [-4.0, -0.4]], dtype=np.float64)
    b_c = np.array([[0.0], [1.0]], dtype=np.float64)
    c_m = np.array([[1.0, 0.0]], dtype=np.float64)
    dt_obs = 0.05
    a_o, b_o = discretize_zoh(a_c, b_c, dt_obs)
    q_cov = np.diag([1e-4, 2e-3])
    r_cov = np.array([[4e-3]])

    kf = KalmanFilter(a_o, b_o, c_m, q_cov, r_cov, x0=np.array([0.0, 0.0]))
    obs_fast = LuenbergerObserver.synthesize(a_o, b_o, c_m, poles=[0.35, 0.40], mode="discrete")
    obs_slow = LuenbergerObserver.synthesize(a_o, b_o, c_m, poles=[0.82, 0.85], mode="discrete")

    x_true = np.array([1.0, 0.0], dtype=np.float64)
    err_kf, err_fast, err_slow = [], [], []
    steps = 120
    ts = np.arange(steps) * dt_obs
    for k in range(steps):
        u_val = np.array([math.sin(1.2 * ts[k])], dtype=np.float64)
        w_noise = rng.multivariate_normal(np.zeros(2), q_cov)
        v_noise = float(rng.normal(0.0, math.sqrt(r_cov[0, 0])))
        y_meas = float((c_m @ x_true)[0] + v_noise)

        xh_kf, _ = kf.step(y_meas, u_val)
        xh_f = obs_fast.step(u_val, y_meas)
        xh_s = obs_slow.step(u_val, y_meas)

        err_kf.append(float(np.linalg.norm(xh_kf - x_true)))
        err_fast.append(float(np.linalg.norm(xh_f - x_true)))
        err_slow.append(float(np.linalg.norm(xh_s - x_true)))

        x_true = a_o @ x_true + b_o @ u_val + w_noise

    ax_b.plot(ts, err_fast, color=PALETTE["orange"], alpha=0.85, label="Luenberger schnell (Rauschverst.)")
    ax_b.plot(ts, err_slow, "--", color=PALETTE["purple"], label="Luenberger moderat")
    ax_b.plot(ts, err_kf, color=PALETTE["green"], lw=1.8, label="Kalman-Filter (optimal)")
    _panel_title(ax_b, "B", "Zustandssch\u00e4tzung mit Rauschen")
    ax_b.set_xlabel("Zeit t [s]")
    ax_b.set_ylabel("Sch\u00e4tzfehler $\\|\\hat{x} - x\\|$ [1]")
    format_de_axis(ax_b)
    ax_b.legend(loc="upper right", fontsize=6.9)

    _assert_figure_layout_clean(fig, "fig_III_10_pod_rom_kalman")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_10_pod_rom_kalman",
        out_dir,
        title="POD-Modellreduktion und Kalman-Zustandssch\u00e4tzung",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def fig_11_mpc_c13_crane(out_dir: Path) -> tuple[float, float]:
    """III.11: C13 crane Standard vs Offset-free MPC + Surrogate-MPC mismatch recovery."""
    mpc_data = json.loads(DATA_M4_MPC.read_text(encoding="ascii"))
    s1 = mpc_data["c13_nominal_pulse_disturbance"]
    s2 = mpc_data["c13_constant_disturbance_offset_test"]

    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.62)
    fig.set_constrained_layout_pads(h_pad=0.06, hspace=0.08)

    # Panel A: Live Scenario 2 constant disturbance fd = -40 N (t >= 8s)
    const_dist = lambda t: -40.0 if t >= 8.0 else 0.0  # noqa: E731
    res_std = simulate_c13_closed_loop(
        C13StandardMPC(horizon=25, f_max=160.0, du_max=40.0),
        "Standard-MPC",
        t_end=25.0,
        disturbance_fn=const_dist,
        f_max=160.0,
        du_max=40.0,
    )
    res_off = simulate_c13_closed_loop(
        C13OffsetFreeMPC(horizon=25, f_max=160.0, du_max=40.0),
        "OffsetFree-MPC",
        t_end=25.0,
        disturbance_fn=const_dist,
        f_max=160.0,
        du_max=40.0,
    )

    off_std = f"{s2['Standard-MPC']['steady_state_offset_m']:.3f}".replace(".", ",")
    off_free = f"{s2['OffsetFree-MPC']['steady_state_offset_m']:.3f}".replace(".", ",")
    ax_a.plot(res_off.times, res_off.references, ":", color=PALETTE["slate"], label="Sollposition $x_{\\mathrm{ref}} = 3{,}0$ m")
    ax_a.plot(res_std.times, res_std.states[:, 0], "--", color=PALETTE["orange"], label=f"Standard-MPC (Offset {off_std} m)")
    ax_a.plot(res_off.times, res_off.states[:, 0], color=PALETTE["blue"], label=f"Offset-Free MPC (Offset {off_free} m)")
    ax_a.axvline(8.0, color=PALETTE["green"], ls="-.", lw=1.0)
    ax_a.text(8.3, 1.55, "St\u00f6rkraft\n$f_d = -40$ N", fontsize=7.2, fontweight="bold", color="#065F46")
    _panel_title(ax_a, "A", "C13 Kran: St\u00f6rgr\u00f6\u00dfenkomp.")
    ax_a.set_xlabel("Zeit t [s]")
    ax_a.set_ylabel("Katzenposition $x_c(t)$ [m]")
    format_de_axis(ax_a)
    _external_legend_below(ax_a, y_anchor=-0.22, ncol=1, fontsize=7.0)

    # Panel B: Scenario 1 tracking RMSE & max sway comparison from m4_mpc_crane_study.json
    # Also run live guarded fallback vs no-fallback or bar chart from verified M4 dataset
    surr_nofb, _ = build_c13_surrogate_mpc(
        horizon=12, payload_scale_mismatch=3.0, with_fallback=False
    )
    surr_fb, _ = build_c13_surrogate_mpc(
        horizon=12, payload_scale_mismatch=3.0, residual_threshold=0.05, with_fallback=True
    )
    pulse_dist = lambda t: -120.0 if 12.0 <= t < 13.0 else 0.0  # noqa: E731
    res_lqr = simulate_c13_closed_loop(
        C13AntiSwayLQR(f_max=160.0, du_max=40.0),
        "LQR",
        t_end=22.0,
        disturbance_fn=pulse_dist,
        f_max=160.0,
        du_max=40.0,
    )
    res_nofb = simulate_c13_closed_loop(
        surr_nofb,
        "Surrogate-Mismatch-NoFB",
        t_end=22.0,
        disturbance_fn=pulse_dist,
        f_max=160.0,
        du_max=40.0,
    )
    res_fb = simulate_c13_closed_loop(
        surr_fb,
        "Surrogate-Mismatch-FB",
        t_end=22.0,
        disturbance_fn=pulse_dist,
        f_max=160.0,
        du_max=40.0,
    )

    lqr_sway_str = f"{s1['LQR-AntiSway']['max_abs_sway_rad']:.3f}".replace(".", ",")
    fb_sway_str = f"{s1['Surrogate-MPC-Mismatch-GuardedFallback']['max_abs_sway_rad']:.3f}".replace(".", ",")
    ax_b.axvspan(12.0, 13.0, color=PALETTE["green"], alpha=0.12, zorder=0)
    ax_b.plot(
        res_lqr.times,
        res_lqr.states[:, 2],
        ":",
        color=PALETTE["slate"],
        label=f"LQR-AntiSway (max {lqr_sway_str} rad; Pos.-RMSE {format_de_number(s1['LQR-AntiSway']['tracking_rmse_m'], 3)} m)",
    )
    ax_b.plot(
        res_nofb.times,
        res_nofb.states[:, 2],
        "--",
        color=PALETTE["orange"],
        label=f"Surrogat-Mismatch ohne Fallback (max {format_de_number(s1['Surrogate-MPC-Mismatch-NoFallback']['max_abs_sway_rad'], 3)} rad)",
    )
    ax_b.plot(
        res_fb.times,
        res_fb.states[:, 2],
        color=PALETTE["green"],
        label=(
            f"Surrogat + Guarded Fallback (max {fb_sway_str} rad, "
            + f"{s1['Surrogate-MPC-Mismatch-GuardedFallback']['fallback_count']} Fallback-Takte)"
        ),
    )
    ax_b.text(13.3, -1.75, "Lastpuls\n12\u201313 s", fontsize=7.2, fontweight="bold", color="#065F46", ha="left", va="center")
    _panel_title(ax_b, "B", "Lastpendelwinkel bei Fehlanpassung")
    ax_b.set_xlabel("Zeit t [s]")
    ax_b.set_ylabel("Pendelwinkel \u03b1(t) [rad]")
    ax_b.set_ylim(-2.45, 2.75)
    format_de_axis(ax_b)
    _external_legend_below(ax_b, y_anchor=-0.22, ncol=1, fontsize=6.8)

    _assert_figure_layout_clean(fig, "fig_III_11_mpc_c13_crane")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_11_mpc_c13_crane",
        out_dir,
        title="MPC und Kranregelung (C13)",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


def _draw_zone(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    detail: str,
    fc: str,
    ec: str,
) -> None:
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.015,rounding_size=0.03",
        facecolor=fc,
        edgecolor=ec,
        linewidth=1.2,
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2.0,
        y + h * 0.75,
        title,
        ha="center",
        va="center",
        fontsize=7.0,
        fontweight="bold",
        color=PALETTE["navy"],
        linespacing=1.12,
    )
    ax.text(
        x + w / 2.0,
        y + h * 0.30,
        detail,
        ha="center",
        va="center",
        fontsize=7.0,
        color=PALETTE["ink"],
        linespacing=1.15,
    )


def fig_12_method_selection_map(out_dir: Path) -> tuple[float, float]:
    """III.12: Systematic decision map across stiffness, sparsity, events, constraints & OOD."""
    fig, (ax_a, ax_b) = make_figure(1, 2, width_frac=1.0, aspect=0.62)
    fig.set_constrained_layout_pads(w_pad=0.06, wspace=0.08)

    # Panel A: Classical Solver Selection Map (Stiffness vs Event/Coupling Sparsity)
    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.set_xticks([0.25, 0.75])
    ax_a.set_xticklabels(["Nichtsteif\n(\u03ba \u2248 1\u201310)", "Steif / DAE\n(\u03ba \u226b 10\u00b2)"], fontsize=7.5)
    ax_a.set_yticks([0.25, 0.74])
    ax_a.set_yticklabels(["Dicht\ngekoppelt", "Lokal /\nereignisdiskret"], fontsize=7.5)
    ax_a.grid(False)

    _draw_zone(
        ax_a,
        0.025,
        0.05,
        0.45,
        0.40,
        "Explizite RK",
        "rk23, rk45, FSAL\n+ Brent-Events",
        "#EAF2F8",
        PALETTE["blue"],
    )
    _draw_zone(
        ax_a,
        0.525,
        0.05,
        0.45,
        0.40,
        "Implizit & DAE",
        "esdirk32, Radau,\nBDF, RATTLE,\nIDAS",
        "#FCEEE8",
        PALETTE["orange"],
    )
    _draw_zone(
        ax_a,
        0.025,
        0.54,
        0.45,
        0.40,
        "Explizite\nQSS1\u20134",
        "Quantisierung,\nDEVS, HyperTime,\nD2Q9-LBM",
        "#EBF5F3",
        PALETTE["green"],
    )
    _draw_zone(
        ax_a,
        0.525,
        0.54,
        0.45,
        0.40,
        "Steife QSS /\nPDES",
        "LIQSS, mLIQSS,\nLIQSS-BDF,\nCMB / TW",
        "#FDF6E7",
        PALETTE["amber"],
    )
    _panel_title(ax_a, "A", "Methodenwahl: Klassische Solver")
    ax_a.set_xlabel("Steifigkeit & Zwangsbedingungen")
    ax_a.set_ylabel("Koppelstruktur & Ereignisdichte")

    # Panel B: SciML, ROM & Control Regime Map (Query Budget vs OOD / Safety Risk)
    ax_b.set_xlim(0.0, 1.0)
    ax_b.set_ylim(0.0, 1.0)
    ax_b.set_xticks([0.25, 0.75])
    ax_b.set_xticklabels(["Wenig Anfragen\n/ kleines N", "Viele Anfragen\n(> Break-Even)"], fontsize=7.5)
    ax_b.set_yticks([0.25, 0.74])
    ax_b.set_yticklabels(["In-Dist.\n(vertraut)", "OOD / Schranken\n& Sicherheit"], fontsize=7.5)
    ax_b.grid(False)

    _draw_zone(
        ax_b,
        0.025,
        0.05,
        0.45,
        0.40,
        "Klassisch /\nPOD",
        "DST-Strang,\nPOD-ROM\n(0 Training)",
        "#EAF2F8",
        PALETTE["blue"],
    )
    _draw_zone(
        ax_b,
        0.525,
        0.05,
        0.45,
        0.40,
        "Neural\nOperators",
        "FNO, TFNO,\nUNO, CoDA-NO,\nModal",
        "#F4EEF7",
        PALETTE["purple"],
    )
    _draw_zone(
        ax_b,
        0.025,
        0.54,
        0.45,
        0.40,
        "Kalman / MPC",
        "Offset-Free MPC,\nLuenberger /\nKalman",
        "#EBF5F3",
        PALETTE["green"],
    )
    _draw_zone(
        ax_b,
        0.525,
        0.54,
        0.45,
        0.40,
        "Hybrid + UQ",
        "Monitor testen,\nGrenzen und\nR\u00fcckfall pr\u00fcfen",
        "#FDF6E7",
        PALETTE["amber"],
    )
    _panel_title(ax_b, "B", "Methodenwahl: SciML & Regelung")
    ax_b.set_xlabel("Anfragebudget & Datenbasis")
    ax_b.set_ylabel("Generalisierung & Sicherheit")

    _assert_figure_layout_clean(fig, "fig_III_12_method_selection_map")
    w_in, h_in = fig.get_size_inches()
    save_figure(
        fig,
        "fig_III_12_method_selection_map",
        out_dir,
        title="Systematische Methodenwahl-Landkarte",
    )
    return float(w_in * 72.0), float(h_in * 72.0)


GENERATORS = [
    ("fig_III_01_comparison_methodology", "III.1", fig_01_comparison_methodology),
    ("fig_III_02_argesim_classic_benchmarks", "III.2", fig_02_argesim_classic_benchmarks),
    ("fig_III_03_argesim_des_hybrid", "III.3", fig_03_argesim_des_hybrid),
    ("fig_III_04_c19r_groundwater", "III.4", fig_04_c19r_groundwater),
    ("fig_III_05_cp2_cavity_study", "III.5", fig_05_cp2_cavity_study),
    ("fig_III_06_parallel_studies", "III.6", fig_06_parallel_studies),
    ("fig_III_07_sciml_c18_ident", "III.7", fig_07_sciml_c18_ident),
    ("fig_III_08_neural_operators_compare", "III.8", fig_08_neural_operators_compare),
    ("fig_III_09_rollout_ood_uq_hybrid", "III.9", fig_09_rollout_ood_uq_hybrid),
    ("fig_III_10_pod_rom_kalman", "III.10", fig_10_pod_rom_kalman),
    ("fig_III_11_mpc_c13_crane", "III.11", fig_11_mpc_c13_crane),
    ("fig_III_12_method_selection_map", "III.12", fig_12_method_selection_map),
]


def generate_all(
    out_dir: Path = OUT_DIR,
    only: set[str] | None = None,
) -> list[dict[str, str]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for fig_id, chapter, fn in GENERATORS:
        if only is not None and fig_id not in only and chapter not in only:
            continue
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
    parser.add_argument(
        "--only",
        nargs="*",
        default=None,
        help="Optional figure_id or chapter subset (e.g. III.2 III.8)",
    )
    args = parser.parse_args(argv)
    only_set = set(args.only) if args.only else None
    recs = generate_all(args.out_dir, only=only_set)
    print(f"Generated {len(recs)} Band III figures in {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
