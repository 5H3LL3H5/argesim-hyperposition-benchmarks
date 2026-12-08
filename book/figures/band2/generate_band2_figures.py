"""Generate all 12 reproducible Band II figures (Solvertechnik) in PDF and SVG."""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

# Ensure deterministic single-threaded execution before importing numpy/matplotlib.
os.environ.setdefault("SOURCE_DATE_EPOCH", "1795651200")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.patches import FancyBboxPatch
from matplotlib.text import Text

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from argesim_benchmarks.ivp import InitialValueProblem, IntegrationError  # noqa: E402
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
    apply_book_style,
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


def _make_band2_figure(
    nrows: int = 1,
    ncols: int = 1,
    aspect: float = 0.54,
) -> tuple[matplotlib.figure.Figure, Any]:
    fig, axes = make_figure(nrows, ncols, width_frac=1.0, aspect=aspect)
    matplotlib.rcParams["axes.labelpad"] = 5.5
    return fig, axes


def _place_external_legend(
    ax: matplotlib.axes.Axes,
    *,
    ncol: int = 1,
    fontsize: float = 6.9,
    y_anchor: float = -0.28,
) -> matplotlib.legend.Legend:
    """Place a legend cleanly in an external strip below the axes."""
    return ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, y_anchor),
        ncol=ncol,
        fontsize=fontsize,
        frameon=False,
        columnspacing=0.9,
        handletextpad=0.45,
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
) -> dict[str, Any]:
    """Validate rendered text extents, >=4pt padding, and text-over-data non-collision."""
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

    items: list[tuple[str, tuple[float, float, float, float], str, matplotlib.axes.Axes | None]] = []
    for idx_ax, ax in enumerate(fig.axes):
        is_plot = ax.axison
        for kind, artist in (
            ("title", ax.title),
            ("xlabel", ax.xaxis.label),
            ("ylabel", ax.yaxis.label),
        ):
            if artist.get_visible() and artist.get_text().strip():
                items.append(
                    (
                        f"ax{idx_ax}:{kind}:{artist.get_text()[:24]}",
                        to_pt_box(artist.get_window_extent(renderer)),
                        f"ax{idx_ax}_{kind}",
                        None,
                    )
                )

        if is_plot:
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
                            items.append(
                                (
                                    f"ax{idx_ax}:{axis_name}{tidx}:{tlbl.get_text()}",
                                    box,
                                    f"ax{idx_ax}_{axis_name}",
                                    None,
                                )
                            )

        ax_box = to_pt_box(ax.get_window_extent(renderer))
        for cidx, child in enumerate(ax.get_children()):
            if isinstance(child, Text) and child not in (ax.title, ax.xaxis.label, ax.yaxis.label):
                if child.get_visible() and child.get_text().strip():
                    box = to_pt_box(child.get_window_extent(renderer))
                    inside = (
                        box[0] >= ax_box[0] - 2.0
                        and box[2] <= ax_box[2] + 2.0
                        and box[1] >= ax_box[1] - 2.0
                        and box[3] <= ax_box[3] + 2.0
                    )
                    is_panel_badge = (
                        child.get_text().strip() in {"A", "B", "C", "D"}
                        and box[1] >= ax_box[3] - 4.0
                    )
                    skip_data = child.get_url() == "ignore_data_check"
                    check_ax = ax if (is_plot and inside and not is_panel_badge and not skip_data) else None
                    items.append(
                        (
                            f"ax{idx_ax}:text{cidx}:{child.get_text()[:24]}",
                            box,
                            f"ax{idx_ax}_text{cidx}",
                            check_ax,
                        )
                    )

        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            leg_box = to_pt_box(leg.get_window_extent(renderer))
            inside = (
                leg_box[0] >= ax_box[0] - 2.0
                and leg_box[2] <= ax_box[2] + 2.0
                and leg_box[1] >= ax_box[1] - 2.0
                and leg_box[3] <= ax_box[3] + 2.0
            )
            items.append((f"ax{idx_ax}:legend", leg_box, f"ax{idx_ax}_legend", ax if inside else None))

    text_collisions: list[str] = []
    for i in range(len(items)):
        lbl_a, box_a, grp_a, _ = items[i]
        for j in range(i + 1, len(items)):
            lbl_b, box_b, grp_b, _ = items[j]
            if grp_a == grp_b and "tick" in grp_a:
                if _boxes_overlap(box_a, box_b, 1.0):
                    text_collisions.append(f"{lbl_a} vs {lbl_b}")
                continue
            is_same_ax_ticks = (
                grp_a.split("_")[0] == grp_b.split("_")[0]
                and "tick" in grp_a
                and "tick" in grp_b
            )
            req_pad = 0.5 if is_same_ax_ticks else pad_pt
            if _boxes_overlap(box_a, box_b, req_pad):
                text_collisions.append(f"{lbl_a} {box_a} vs {lbl_b} {box_b} (pad={req_pad})")

    data_collisions: list[str] = []
    for lbl, box, _grp, check_ax in items:
        if check_ax is None:
            continue
        padded_box = (box[0] - 2.0, box[1] - 2.0, box[2] + 2.0, box[3] + 2.0)
        for line in check_ax.get_lines():
            if not line.get_visible() or line.get_url() == "guide" or str(line.get_gid() or "").startswith("guide"):
                continue
            xdata = np.asarray(line.get_xdata(), dtype=float)
            ydata = np.asarray(line.get_ydata(), dtype=float)
            if xdata.size < 2 or ydata.size < 2:
                continue
            if (line.get_alpha() is not None and line.get_alpha() <= 0.65) and xdata.size == 2:
                continue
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


def _validate_svg_file(svg_path: Path) -> dict[str, Any]:
    raw_svg = svg_path.read_text(encoding="utf-8")
    root = ET.fromstring(raw_svg)
    vb = root.attrib.get("viewBox", "")
    if not vb:
        raise RuntimeError(f"{svg_path.name}: missing viewBox attribute")
    ids = [el.attrib["id"] for el in root.iter() if "id" in el.attrib]
    if len(ids) != len(set(ids)):
        raise RuntimeError(f"{svg_path.name}: duplicate XML id attributes")
    if "#000000" in raw_svg.lower():
        raise RuntimeError(f"{svg_path.name}: forbidden #000000 raw ink")
    return {"viewBox": vb, "unique_ids": len(ids)}


def _save_and_check(
    fig: matplotlib.figure.Figure,
    fig_id: str,
    out_dir: Path,
    title: str,
) -> tuple[float, float, dict[str, Any]]:
    layout_info = _validate_figure_layout(fig, fig_id, pad_pt=4.0)
    w_in, h_in = fig.get_size_inches()
    saved = save_figure(fig, fig_id, out_dir, title=title)
    svg_info = _validate_svg_file(saved["svg"])
    return float(w_in * 72.0), float(h_in * 72.0), {**layout_info, **svg_info}


def _draw_box(
    ax: matplotlib.axes.Axes,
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
    has_ml_title = "\n" in title
    ax.text(
        x + w / 2.0,
        y + h * (0.69 if has_ml_title else 0.66),
        title,
        ha="center",
        va="center",
        fontsize=7.6,
        fontweight="bold",
        color=PALETTE["navy"],
        linespacing=1.10,
    )
    ax.text(
        x + w / 2.0,
        y + h * (0.25 if has_ml_title else 0.28),
        subtitle,
        ha="center",
        va="center",
        fontsize=6.5,
        color=PALETTE["ink"],
    )


def _panel_title(
    ax: matplotlib.axes.Axes, label: str, title: str, *, title_x: float = 0.09
) -> None:
    """Set panel label and title cleanly without cross-subplot collision."""
    ax.set_title(title, loc="left", x=title_x, pad=8, fontsize=9.0)
    label_panels([ax], label, x=0.0, y=1.03, ha="left", fontsize=10.0)


def fig_01_software_architecture(out_dir: Path) -> tuple[float, float, dict[str, Any]]:
    """II.1: Model-Solver decoupling and stateless vs stateful RHS contracts."""
    fig, (ax_a, ax_b) = _make_band2_figure(1, 2, aspect=0.54)

    # Panel A: Separation of concerns architecture diagram (note pill clear of arrows)
    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.axis("off")
    _panel_title(ax_a, "A", "Modell-Solver-Architektur")

    _draw_box(
        ax_a,
        0.02,
        0.67,
        0.42,
        0.26,
        "Modellvertrag (IVP)",
        "t0, y0, t_bound\nrhs(t, y) (zustandslos)",
        "#EAF2F8",
        PALETTE["blue"],
    )
    _draw_box(
        ax_a,
        0.56,
        0.67,
        0.42,
        0.26,
        "Ereignis-Protokoll",
        "HybridMode, StateEvent\nGuard g(t, y), Reset R(y)",
        "#EBF5F3",
        PALETTE["green"],
    )
    _draw_box(
        ax_a,
        0.02,
        0.03,
        0.42,
        0.30,
        "Solver-Kern (stdlib)",
        "euler, rk4, rk23, rk45\nesdirk32, qss1..4, liqss",
        "#FDF6E7",
        PALETTE["amber"],
    )
    _draw_box(
        ax_a,
        0.56,
        0.03,
        0.42,
        0.30,
        "Experiment &\nManifest",
        "Seed, JSON-Manifest\nSHA-256, Konvergenztest",
        "#F4EEF7",
        PALETTE["purple"],
    )

    arrow_kw = {
        "arrowstyle": "-|>",
        "lw": 1.35,
        "color": PALETTE["slate"],
        "shrinkA": 2,
        "shrinkB": 2,
    }
    # Vertical arrows routed at outer edges x=0.14 and x=0.86 so center pill is completely clear
    ax_a.annotate("", xy=(0.14, 0.36), xytext=(0.14, 0.64), arrowprops=arrow_kw)
    ax_a.annotate("", xy=(0.86, 0.36), xytext=(0.86, 0.64), arrowprops=arrow_kw)
    # Horizontal arrows between upper and lower boxes
    ax_a.annotate("", xy=(0.54, 0.80), xytext=(0.46, 0.80), arrowprops=arrow_kw)
    ax_a.annotate("", xy=(0.54, 0.20), xytext=(0.46, 0.20), arrowprops=arrow_kw)
    # Value-semantics pill centered cleanly between vertical arrows
    ax_a.text(
        0.50,
        0.50,
        "reine Wertsemantik\n(keine Seiteneffekte)",
        ha="center",
        va="center",
        fontsize=6.9,
        style="italic",
        color=PALETTE["navy"],
        bbox={"boxstyle": "round,pad=0.30", "facecolor": "#F5F8FA", "edgecolor": PALETTE["slate"], "lw": 0.9},
    )

    # Panel B: Quantitative stateless vs stateful RHS bug on rejected RK45 steps
    def stateless_rhs(_t: float, y: tuple[float, ...]) -> tuple[float, float]:
        return (y[1], -y[0])

    mutated_counter = {"n": 0}

    def stateful_bug_rhs(_t: float, y: tuple[float, ...]) -> tuple[float, float]:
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
    ax_b.set_ylabel("Auslenkung y [1]", labelpad=6.0)
    ax_b.set_ylim(-1.18, 1.22)
    format_de_axis(ax_b)
    _place_external_legend(ax_b, ncol=1, fontsize=6.9, y_anchor=-0.26)

    return _save_and_check(
        fig,
        "fig_II_01_software_architecture",
        out_dir,
        "Softwarearchitektur und RHS-Vertrag",
    )


def fig_02_adaptive_fsal_dense(out_dir: Path) -> tuple[float, float, dict[str, Any]]:
    """II.2: FSAL reuse, step rejections, and cubic Hermite dense output."""
    fig, (ax_a, ax_b) = _make_band2_figure(1, 2, aspect=0.54)

    def pulse_rhs(t: float, y: tuple[float, ...]) -> tuple[float, float]:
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
        ms=3.0,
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
        ms=3.0,
        color=PALETTE["orange"],
        label=(
            f"RK45 FSAL: {res45.stats.accepted_steps} ann., "
            f"{res45.stats.rejected_steps} abg., {res45.stats.rhs_evaluations} RHS"
        ),
    )
    ax_a.axvline(3.0, color=PALETTE["slate"], ls=":", lw=1.0, alpha=0.6)
    ax_a.annotate(
        "Puls (t = 3 s)",
        xy=(3.0, 0.28),
        xytext=(1.65, 0.34),
        ha="center",
        va="center",
        fontsize=7.2,
        color=PALETTE["slate"],
        arrowprops={"arrowstyle": "-|>", "color": PALETTE["slate"], "lw": 0.9},
        url="ignore_data_check",
    )
    _panel_title(ax_a, "A", "Schrittadaption und FSAL")
    ax_a.set_xlabel("Schrittbeginn t [s]")
    ax_a.set_ylabel("Schrittweite h [s]")
    ax_a.set_ylim(3e-3, 0.75)
    format_de_axis(ax_a, axis="x")
    _place_external_legend(ax_a, ncol=1, fontsize=6.8, y_anchor=-0.26)

    # Panel B: Cubic Hermite dense output vs linear interpolation on coarse step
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
    _place_external_legend(ax_b, ncol=1, fontsize=6.9, y_anchor=-0.26)

    return _save_and_check(
        fig,
        "fig_II_02_adaptive_fsal_dense",
        out_dir,
        "Adaptive Integration, FSAL und dichte Ausgabe",
    )


def fig_03_implicit_newton_jacobian(out_dir: Path) -> tuple[float, float, dict[str, Any]]:
    """II.3: Modified Newton defect convergence & banded Jacobian sparsity."""
    fig, (ax_a, ax_b) = _make_band2_figure(1, 2, aspect=0.54)

    y0 = 1.25
    h = 0.25
    rhs_target = math.cos(h)

    def g_func(z: float) -> float:
        return z - y0 - h * (-100.0 * (z - rhs_target) - z**3)

    def g_prime(z: float) -> float:
        return 1.0 - h * (-100.0 - 3.0 * z**2)

    z = y0
    full_errs = []
    for _ in range(7):
        val = g_func(z)
        full_errs.append(max(abs(val), 1e-16))
        z -= val / g_prime(z)

    z = y0
    j0 = g_prime(y0)
    mod_errs = []
    for _ in range(7):
        val = g_func(z)
        mod_errs.append(max(abs(val), 1e-16))
        z -= val / j0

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
    _place_external_legend(ax_a, ncol=1, fontsize=6.9, y_anchor=-0.26)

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
    nnz = len(nz_r)
    fill_pct = 100.0 * nnz / (n_tot * n_tot)
    ax_b.scatter(
        nz_c,
        nz_r,
        s=11,
        color=PALETTE["blue"],
        marker="s",
        label=f"Nichtnull-Eintr\u00e4ge ({nnz} von {n_tot * n_tot})",
    )
    ax_b.set_xlim(-0.5, n_tot - 0.5)
    ax_b.set_ylim(n_tot - 0.5, -0.5)
    ax_b.set_aspect("equal")
    _panel_title(
        ax_b,
        "B",
        f"Jacobi-Sparsity ({n_tot}\u00d7{n_tot}, {format_de_number(fill_pct, 3)} %)",
    )
    ax_b.set_xlabel("Spaltenindex j [1]")
    ax_b.set_ylabel("Zeilenindex i [1]")
    format_de_axis(ax_b)
    _place_external_legend(ax_b, ncol=1, fontsize=6.9, y_anchor=-0.26)

    return _save_and_check(
        fig,
        "fig_II_03_implicit_newton_jacobian",
        out_dir,
        "Implizite Newton-Konvergenz und Jacobi-Struktur",
    )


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


def fig_04_dae_init_baumgarte(out_dir: Path) -> tuple[float, float, dict[str, Any]]:
    """II.4: DAE consistent initialization, Baumgarte stabilization vs RATTLE."""
    fig, (ax_a, ax_b) = _make_band2_figure(1, 2, aspect=0.55)

    h = 0.04
    t_end = 10.0
    ts0, drift_unstab, _, e_unstab = _baumgarte_pendulum(h, t_end, 0.0, 0.0)
    _, drift_bg1, _, e_bg1 = _baumgarte_pendulum(h, t_end, 5.0, 5.0)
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
        label="RATTLE (symplektisch, auf Mannigf.)",
    )
    _panel_title(ax_a, "A", "Zwangsbedingungs-Drift |g(q)|")
    ax_a.set_xlabel("Zeit t [s]")
    ax_a.set_ylabel("|(x\u00b2 + y\u00b2 \u2212 L\u00b2)/2| [m\u00b2]")
    ax_a.set_ylim(5e-17, 1.0)
    format_de_axis(ax_a, axis="x")
    _place_external_legend(ax_a, ncol=1, fontsize=6.7, y_anchor=-0.27)

    ax_b.semilogy(
        ts0,
        np.maximum(np.abs(e_unstab), 1e-10),
        color=PALETTE["orange"],
        label="Index-1 (unstabilisiert)",
    )
    ax_b.semilogy(
        ts0,
        np.maximum(np.abs(e_bg1), 1e-10),
        "--",
        color=PALETTE["blue"],
        label="Baumgarte (RK4)",
    )
    ax_b.semilogy(
        t_rat,
        np.maximum(np.abs(e_rat), 1e-10),
        color=PALETTE["green"],
        label="RATTLE (beschr. Oszillation)",
    )
    _panel_title(ax_b, "B", "Energiefehler |\u0394E(t)| (h = 0,04 s)")
    ax_b.set_xlabel("Zeit t [s]")
    ax_b.set_ylabel("Energiefehler |\u0394E| [J/kg]")
    ax_b.set_ylim(1e-5, 2.0)
    format_de_axis(ax_b, axis="x")
    _place_external_legend(ax_b, ncol=1, fontsize=6.7, y_anchor=-0.27)

    return _save_and_check(
        fig,
        "fig_II_04_dae_init_baumgarte",
        out_dir,
        "DAE-Initialisierung, Baumgarte und RATTLE",
    )


def fig_05_event_localization_brent(out_dir: Path) -> tuple[float, float, dict[str, Any]]:
    """II.5: Brent bracketing, asymmetric ULP resolution, and grazing contact."""
    fig, (ax_a, ax_b) = _make_band2_figure(1, 2, aspect=0.57)

    ts = np.linspace(0.0, 1.0, 250)
    g_cross = np.sin(2.4 * (ts - 0.37)) - 0.12 * (ts - 0.37)
    g_graze = (ts - 0.68) ** 2

    ax_a.axhline(0.0, color=PALETTE["slate"], lw=0.9, alpha=0.6)
    ax_a.plot(
        ts,
        g_cross,
        color=PALETTE["blue"],
        label="Transversaler Nulldurchgang (Vorzeichenwechsel g)",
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
    ax_a.set_ylabel("W\u00e4chterwert g(t) [1]")
    ax_a.set_ylim(-0.9, 1.05)
    format_de_axis(ax_a)
    _place_external_legend(ax_a, ncol=1, fontsize=6.7, y_anchor=-0.27)

    # Panel B: Asymmetric ULP time resolution & Brent vs Bisection bracket width
    def f_root(t: float) -> float:
        return math.cos(t) - 0.35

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

    eval_pts: list[float] = []

    def tracked_f(t: float) -> float:
        eval_pts.append(t)
        return f_root(t)

    root_brent = float(brentq(tracked_f, 0.2, 1.5, tol=1e-13))
    brent_errs = [max(abs(x - root_brent), 1e-16) for x in eval_pts[2:]]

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
    ax_b.axhline(ulp_val, color=PALETTE["orange"], ls=":", lw=1.3, alpha=0.6)
    # Numbered leader on the ULP line; explanation sits in reserved external note strip
    ax_b.annotate(
        "[1]",
        xy=(16.0, ulp_val),
        xytext=(16.0, ulp_val * 0.08),
        ha="center",
        va="top",
        fontsize=7.3,
        fontweight="bold",
        color="#9A3412",
        arrowprops={"arrowstyle": "-|>", "color": "#9A3412", "lw": 1.0},
        url="ignore_data_check",
    )
    _panel_title(ax_b, "B", "Brent-Konvergenz & ULP-Grenze")
    ax_b.set_xlabel("Iteration / Auswertung k [1]")
    ax_b.set_ylabel("Abstand zur Nullstelle [s]")
    ax_b.set_ylim(1e-16, 2.0)
    format_de_axis(ax_b, axis="x")
    _place_external_legend(ax_b, ncol=1, fontsize=6.7, y_anchor=-0.27)
    ax_b.text(
        0.5,
        -0.49,
        f"[1] ULP-Grenze ($t = 10^8$ s): {format_de_number(ulp_val, 3)} s",
        transform=ax_b.transAxes,
        ha="center",
        va="top",
        fontsize=7.2,
        fontweight="bold",
        color="#9A3412",
        bbox={"boxstyle": "round,pad=0.22", "facecolor": "#FCEEE8", "edgecolor": "#9A3412", "lw": 0.9},
    )

    return _save_and_check(
        fig,
        "fig_II_05_event_localization_brent",
        out_dir,
        "Ereignislokalisierung mit Brent und ULP-Grenze",
    )


def fig_06_devs_hypertime(out_dir: Path) -> tuple[float, float, dict[str, Any]]:
    """II.6: Superdense HyperTime (t, micro) cascade and coupled DEVS timeline."""
    fig, (ax_a, ax_b) = _make_band2_figure(1, 2, aspect=0.55)

    # Panel A: Superdense HyperTime causal cascade on cleanly separated horizontal lanes
    t0 = HyperTime.at(1)
    t1 = t0.after_finite(1)
    t2 = t1.after_epsilon()
    t3 = t2.after_epsilon()
    t4 = t3.after_epsilon()
    t5 = t4.after_finite("0.8")
    events = [
        (t0, 0, "Generator: out(job)"),
        (t1, 1, "Puffer: \u03b4_ext \u2192 \u03c3 = 0"),
        (t2, 2, "Puffer: out \u2192 Server"),
        (t3, 3, "Server: \u03b4_ext (Start)"),
        (t4, 4, "Monitor: Z\u00e4hler +1"),
        (t5, 5, "Server: \u03b4_int (Fertig)"),
    ]
    assert all(events[i][0] < events[i + 1][0] for i in range(len(events) - 1))

    xs = [float(ht.macro) + 0.14 * ht.micro for ht, _, _ in events]
    ys = [idx for _, idx, _ in events]

    def _fmt_ht(ht: HyperTime) -> str:
        macro_str = f"{float(ht.macro):g}".replace(".", ",")
        return f"({macro_str}; {ht.micro}\u03b5)"

    ax_a.axvspan(1.92, 2.50, color="#EAF2F8", alpha=0.85, zorder=0)
    ax_a.text(
        2.21,
        5.82,
        "Superdichte Kaskade (t = 2 s)",
        ha="center",
        va="center",
        fontsize=6.8,
        color=PALETTE["blue"],
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.20", "facecolor": "white", "edgecolor": PALETTE["blue"], "lw": 0.8},
    )
    ax_a.step(xs, ys, where="post", color=PALETTE["slate"], lw=1.2, ls=":", zorder=2)
    ax_a.scatter(xs, ys, color=PALETTE["blue"], s=34, zorder=5)

    # Place every event box on its own row y=0..5 to the right of the causal lane
    box_x = 3.05
    for x, y, (ht, _, desc) in zip(xs, ys, events):
        label_txt = f"{_fmt_ht(ht)}: {desc}"
        ax_a.plot([x + 0.04, box_x - 0.05], [y, y], color=PALETTE["slate"], lw=0.75, ls="-", alpha=0.6, url="guide")
        ax_a.text(
            box_x,
            y,
            label_txt,
            ha="left",
            va="center",
            fontsize=6.3,
            color=PALETTE["ink"],
            bbox={"boxstyle": "round,pad=0.18", "facecolor": "#F8FAFC", "edgecolor": PALETTE["grid"], "lw": 0.8},
            url="ignore_data_check",
        )

    ax_a.set_xlim(0.85, 6.45)
    ax_a.set_ylim(-0.6, 6.3)
    ax_a.set_yticks(range(6))
    ax_a.set_yticklabels([f"E{i}" for i in range(6)])
    _panel_title(ax_a, "A", "Superdichte HyperTime (t, \u03b5)")
    ax_a.set_xlabel("Mikroschritte gespreizt (keine Zeitdauer)")
    ax_a.set_ylabel("Kausaler Ereignisschritt [1]")
    ax_a.set_xticks([1.0, 2.0, 2.8])
    format_de_axis(ax_a, axis="x")

    # Panel B: Atomic DEVS sigma & phase timeline across coupled components
    t_axis = [0.0, 1.0, 1.0, 2.0, 2.0, 2.8, 2.8, 3.0, 3.0, 3.8]
    gen_sig = [1.0, 0.0, 1.0, 0.0, 1.0, 0.2, 0.2, 0.0, 1.0, 0.2]
    proc_busy = [0, 1, 1, 1, 1, 0, 0, 1, 1, 0]

    ax_b.plot(
        t_axis,
        gen_sig,
        color=PALETTE["blue"],
        label="Generator Restzeit \u03c3_gen [s]",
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
        "\u03b4_int + out \u2192 \u03b4_ext\nbei HyperTime (2; k\u03b5)",
        xy=(2.0, 1.0),
        xytext=(2.35, 1.28),
        arrowprops={"arrowstyle": "-|>", "color": "#9A3412", "lw": 1.2},
        fontsize=7.2,
        fontweight="bold",
        color="#9A3412",
        va="center",
        url="ignore_data_check",
    )
    _panel_title(ax_b, "B", "Gekoppelte DEVS-Komponenten")
    ax_b.set_xlabel("Simulationszeit t [s]")
    ax_b.set_ylabel("Zustand / Restzeit \u03c3 [s, 1]")
    ax_b.set_ylim(-0.14, 1.56)
    format_de_axis(ax_b)
    _place_external_legend(ax_b, ncol=1, fontsize=6.9, y_anchor=-0.26)

    return _save_and_check(
        fig,
        "fig_II_06_devs_hypertime",
        out_dir,
        "DEVS-Kausalit\u00e4t und HyperTime",
    )


def fig_07_qss_order_hysteresis(
    out_dir: Path,
    telemetry_out: dict[str, Any] | None = None,
) -> tuple[float, float, dict[str, Any]]:
    """II.7: QSS1-QSS4 order trajectories and QSS1 4/a hysteresis vs CQSS1."""
    fig, (ax_a, ax_b) = _make_band2_figure(1, 2, aspect=0.57)

    # Panel A: QSS1-QSS4 accuracy & genuine stats.accepted_steps on dy/dt = -y, y(0)=1, t in [0, 3]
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
    qss_metrics: dict[str, Any] = {}
    for label, fn, col, ls in solvers:
        res = fn(prob, quantum)
        ts = np.asarray(res.times)
        xs = np.asarray([s[0] for s in res.states])
        err = float(np.max(np.abs(xs - np.exp(-ts))))
        n_ev = int(res.stats.accepted_steps)
        qss_metrics[label] = {
            "accepted_events": n_ev,
            "rhs_evaluations": int(res.stats.rhs_evaluations),
            "recorded_points": len(ts),
            "max_error": err,
        }
        ax_a.plot(
            ts,
            xs,
            ls=ls,
            color=col,
            lw=1.55,
            label=f"{label} ({n_ev} E., max {format_de_number(err, 2)})",
        )
        # Mark ONLY actual internal quantization events (excluding t0 and t_bound endpoints)
        if len(ts) > 2:
            ax_a.scatter(ts[1:-1], xs[1:-1], color=col, s=16, zorder=5)
    _panel_title(ax_a, "A", "QSS1\u2013QSS4 (\u0394Q = 0,08)")
    ax_a.set_xlabel("Zeit t [s]")
    ax_a.set_ylabel("Zustand x(t) [1]")
    format_de_axis(ax_a)
    _place_external_legend(ax_a, ncol=1, fontsize=6.6, y_anchor=-0.26)

    # Panel B: QSS1 hysteresis bound vs genuine CQSS1 partial trajectory until zero-time cycle
    a_rate = 4.0
    dq = 0.25
    prob_hys = InitialValueProblem(
        lambda _t, y: (-a_rate * y[0],), 0.0, (0.6,), 4.0, autonomous=True
    )
    res_qss = qss1(prob_hys, dq)
    t_q = np.asarray(res_qss.times)
    x_q = np.asarray([s[0] for s in res_qss.states])

    # Run cqss1 on full horizon to verify IntegrationError (zero-time cycle) explicitly
    cqss_err_msg = ""
    try:
        cqss1(prob_hys, dq, max_events=500)
    except IntegrationError as exc:
        cqss_err_msg = str(exc)
    if not cqss_err_msg:
        raise RuntimeError("Expected cqss1 zero-time cycle IntegrationError on prob_hys")

    # Obtain genuine partial accepted trajectory from cqss1 right before x=0 (t_cycle = 53/75 s)
    t_before_cycle = 0.04 + 1.0 / 6.0 + 0.5 - 1e-4  # 0.706566... < 53/75
    res_cq_partial = cqss1(
        InitialValueProblem(
            lambda _t, y: (-a_rate * y[0],), 0.0, (0.6,), t_before_cycle, autonomous=True
        ),
        dq,
    )
    t_cq = np.asarray(res_cq_partial.times)
    x_cq = np.asarray([s[0] for s in res_cq_partial.states])

    ax_b.axhspan(-dq, dq, color="#EAF2F8", alpha=0.85, label="Hysterese-Band \u00b1\u0394Q")
    t_ex = np.linspace(0.0, 4.0, 200)
    ax_b.plot(
        t_ex, 0.6 * np.exp(-a_rate * t_ex), ":", color=PALETTE["slate"], label="Exakt"
    )
    ax_b.plot(
        t_q,
        x_q,
        "o-",
        ms=3.2,
        color=PALETTE["blue"],
        label=f"QSS1 ({res_qss.stats.accepted_steps} E., T \u2265 4/a = {format_de_number(4.0/a_rate, 2)} s)",
    )
    ax_b.plot(
        t_cq,
        x_cq,
        "^-",
        ms=4.0,
        color=PALETTE["orange"],
        lw=1.7,
        label=f"CQSS1 ({res_cq_partial.stats.accepted_steps} E. vor Zyklus)",
    )
    ax_b.plot(
        t_cq[-1],
        x_cq[-1],
        "X",
        ms=7.0,
        color=PALETTE["orange"],
        zorder=6,
    )
    ax_b.annotate(
        f"CQSS1-Abbruch bei t \u2248 {format_de_number(53.0 / 75.0, 3)} s\n(Nullzeit-Zyklus bei x = 0)",
        xy=(t_cq[-1], x_cq[-1]),
        xytext=(2.35, 0.48),
        fontsize=7.0,
        fontweight="bold",
        color="#9A3412",
        ha="center",
        va="center",
        bbox={"boxstyle": "round,pad=0.24", "fc": "#FCEEE8", "ec": "#9A3412", "lw": 0.95},
        arrowprops={"arrowstyle": "-|>", "color": "#9A3412", "lw": 1.1},
        url="ignore_data_check",
    )
    _panel_title(ax_b, "B", "QSS1-Hysterese vs. CQSS1")
    ax_b.set_xlabel("Zeit t [s]")
    ax_b.set_ylabel("Zustand x(t) [1]")
    ax_b.set_ylim(-0.40, 0.72)
    format_de_axis(ax_b)
    _place_external_legend(ax_b, ncol=1, fontsize=6.6, y_anchor=-0.26)

    if telemetry_out is not None:
        telemetry_out["fig_II_07"] = {
            "panel_a": qss_metrics,
            "panel_b": {
                "qss1_accepted_events": int(res_qss.stats.accepted_steps),
                "cqss1_partial_accepted_events": int(res_cq_partial.stats.accepted_steps),
                "cqss1_cycle_time_s": 53.0 / 75.0,
                "cqss1_error": cqss_err_msg,
            },
        }

    return _save_and_check(
        fig,
        "fig_II_07_qss_order_hysteresis",
        out_dir,
        "QSS-Ordnungen und Hysterese-Schranke",
    )


def fig_08_liqss_stiff_qss(
    out_dir: Path,
    telemetry_out: dict[str, Any] | None = None,
) -> tuple[float, float, dict[str, Any]]:
    """II.8: Stiff QSS comparison (QSS1 vs LIQSS/mLIQSS/LIQSS-BDF)."""
    fig, (ax_a, ax_b) = _make_band2_figure(1, 2, aspect=0.57)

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
    n_bdf_macro = len(r_lbdf.times) - 1
    n_qss_sub = max(0, int(r_lbdf.stats.accepted_steps) - n_bdf_macro)

    t_ex = np.linspace(0.0, 1.5, 300)
    x1_ex = np.exp(-t_ex) + 0.5 * np.exp(-50.0 * t_ex)
    ax_a.plot(t_ex, x1_ex, color=PALETTE["slate"], lw=1.2, label="Exakt x\u2081(t)")
    ax_a.plot(
        r_qss1.times,
        [s[0] for s in r_qss1.states],
        color=PALETTE["orange"],
        alpha=0.85,
        lw=1.1,
        label=f"QSS1 ({r_qss1.stats.accepted_steps} QSS-Ereignisse)",
    )
    step_liq = max(1, len(r_liq1.times) // 16)
    step_mliq = max(1, len(r_mliq1.times) // 16)
    step_lbdf = max(1, len(r_lbdf.times) // 16)
    ax_a.plot(
        r_lbdf.times,
        [s[0] for s in r_lbdf.states],
        "^:",
        markevery=(2, step_lbdf),
        ms=4.0,
        markerfacecolor="none",
        lw=1.1,
        color=PALETTE["purple"],
        zorder=2,
        label=f"LIQSS-BDF ({n_bdf_macro} BDF-Schr. + {n_qss_sub} QSS-E.)",
    )
    ax_a.plot(
        r_mliq1.times,
        [s[0] for s in r_mliq1.states],
        "s--",
        markevery=(max(1, step_mliq // 2), step_mliq),
        ms=3.2,
        lw=1.25,
        color=PALETTE["green"],
        zorder=3,
        label=f"mLIQSS1 ({r_mliq1.stats.accepted_steps} QSS-Ereignisse)",
    )
    ax_a.plot(
        r_liq1.times,
        [s[0] for s in r_liq1.states],
        "o-",
        markevery=(0, step_liq),
        ms=3.2,
        lw=1.35,
        color=PALETTE["blue"],
        zorder=4,
        label=f"LIQSS1 ({r_liq1.stats.accepted_steps} QSS-Ereignisse)",
    )
    _panel_title(ax_a, "A", "Zweiskalen-System (Ereignisse)")
    ax_a.set_xlabel("Zeit t [s]")
    ax_a.set_ylabel("Schnelle Komponente x\u2081(t) [1]")
    format_de_axis(ax_a)
    _place_external_legend(ax_a, ncol=1, fontsize=6.6, y_anchor=-0.26)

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

    ax_b.axhline(1.0, color=PALETTE["slate"], ls="--", lw=0.9, alpha=0.6)
    _panel_title(ax_b, "B", "Messreihe 'rotated' (qss-selection)")
    ax_b.set_xlabel("RHS-Auswertungen [1]")
    ax_b.set_ylabel("Normierter Fehler / Grenzwert [1]")
    ax_b.set_xlim(150, 1.5e5)
    ax_b.set_ylim(1e-6, 3.0)
    _place_external_legend(ax_b, ncol=3, fontsize=6.5, y_anchor=-0.26)

    if telemetry_out is not None:
        telemetry_out["fig_II_08"] = {
            "qss1_events": int(r_qss1.stats.accepted_steps),
            "liqss1_events": int(r_liq1.stats.accepted_steps),
            "mliqss1_events": int(r_mliq1.stats.accepted_steps),
            "liqss_bdf_macro_steps": n_bdf_macro,
            "liqss_bdf_qss_events": n_qss_sub,
            "liqss_bdf_accepted_total": int(r_lbdf.stats.accepted_steps),
        }

    return _save_and_check(
        fig,
        "fig_II_08_liqss_stiff_qss",
        out_dir,
        "Steife QSS-Varianten: LIQSS, mLIQSS und LIQSS-BDF",
    )


def _expand_xlim_for_bar_labels(
    fig: matplotlib.figure.Figure,
    ax: matplotlib.axes.Axes,
    labels: list[Any],
    pad_pt: float = 4.0,
) -> None:
    """Iteratively expand right xlim so bar-end annotations stay cleanly inside axes."""
    px_to_pt = 72.0 / float(fig.dpi)
    for _ in range(6):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        ax_box = ax.get_window_extent(renderer)
        max_right = max(lbl.get_window_extent(renderer).x1 for lbl in labels)
        overflow_pt = (max_right - ax_box.x1) * px_to_pt + pad_pt
        if overflow_pt <= 0.0:
            break
        cur_lo, cur_hi = ax.get_xlim()
        ax_w_pt = max(1.0, (ax_box.x1 - ax_box.x0) * px_to_pt)
        scale = 1.0 + overflow_pt / ax_w_pt + 0.04
        ax.set_xlim(cur_lo, cur_lo + (cur_hi - cur_lo) * scale)


def fig_09_event_calendars(out_dir: Path) -> tuple[float, float, dict[str, Any]]:
    """II.9: 7-way Python + 5-way C++20 event calendar throughput from M3 dataset."""
    payload = json.loads(DATA_M3.read_text(encoding="ascii"))
    ec = payload["benchmarks"]["event_calendar_7way"]
    py_cals = ec["python_calendars"]
    cpp_cals = ec["cpp_calendars"]

    width_in, height_in = apply_book_style(width_frac=1.0, aspect=0.52)
    matplotlib.rcParams["axes.labelpad"] = 5.5
    fig = plt.figure(figsize=(width_in, height_in), constrained_layout=True)
    fig.set_constrained_layout_pads(w_pad=0.06, h_pad=0.06, wspace=0.14)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1.0])
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])

    # Panel A: 7-way Python calendars with FULL untruncated calendar names
    py_sorted = sorted(py_cals, key=lambda r: r["ops_per_s"])
    labels_py = [r["calendar"] for r in py_sorted]
    ops_py = [r["ops_per_s"] / 1e3 for r in py_sorted]
    skips_py = [r["telemetry"]["stale_skips"] for r in py_sorted]
    bars_a = ax_a.barh(
        labels_py,
        ops_py,
        color=[PALETTE["green"] if o > 50 else PALETTE["blue"] for o in ops_py],
        height=0.60,
        zorder=3,
    )
    ax_a.set_axisbelow(True)
    ann_a = []
    for bar, skip in zip(bars_a, skips_py):
        w = bar.get_width()
        ann_a.append(
            ax_a.annotate(
                f"{format_de_number(w, 3)} k/s (skip {skip})",
                xy=(w, bar.get_y() + bar.get_height() / 2.0),
                xytext=(4.0, 0.0),
                textcoords="offset points",
                va="center",
                ha="left",
                fontsize=6.7,
                url="ignore_data_check",
            )
        )
    ax_a.set_xlim(0.0, max(ops_py) * 1.48)
    ax_a.tick_params(axis="y", labelsize=6.9)
    _panel_title(ax_a, "A", "Python: 7 Kalender (N = 3000)")
    ax_a.set_xlabel("Durchsatz [10\u00b3 Ops/s]")
    format_de_axis(ax_a, axis="x")

    # Panel B: 5-way C++20 calendars
    cpp_sorted = sorted(cpp_cals, key=lambda r: r["ops_per_s"])
    labels_cpp = [r["calendar"] for r in cpp_sorted]
    ops_cpp = [r["ops_per_s"] / 1e6 for r in cpp_sorted]
    comps_cpp = [r["comparisons"] / 1e3 for r in cpp_sorted]
    bars_b = ax_b.barh(
        labels_cpp,
        ops_cpp,
        color=[
            PALETTE["orange"] if "Dary" in lbl or "Bucket" in lbl else PALETTE["blue"]
            for lbl in labels_cpp
        ],
        height=0.56,
        zorder=3,
    )
    ax_b.set_axisbelow(True)
    ann_b = []
    for bar, cmp_k in zip(bars_b, comps_cpp):
        w = bar.get_width()
        ann_b.append(
            ax_b.annotate(
                f"{format_de_number(w, 3)} M/s ({format_de_number(cmp_k, 3)}k Vgl.)",
                xy=(w, bar.get_y() + bar.get_height() / 2.0),
                xytext=(4.0, 0.0),
                textcoords="offset points",
                va="center",
                ha="left",
                fontsize=6.7,
                url="ignore_data_check",
            )
        )
    ax_b.set_xlim(0.0, max(ops_cpp) * 1.54)
    ax_b.tick_params(axis="y", labelsize=7.0)
    _panel_title(ax_b, "B", "C++20: 5 Kalender (N = 20000)")
    ax_b.set_xlabel("Durchsatz [10\u2076 Ops/s]")
    format_de_axis(ax_b, axis="x")

    _expand_xlim_for_bar_labels(fig, ax_a, ann_a, pad_pt=5.0)
    _expand_xlim_for_bar_labels(fig, ax_b, ann_b, pad_pt=5.0)

    return _save_and_check(
        fig,
        "fig_II_09_event_calendars",
        out_dir,
        "Ereigniskalender in Python und C++20",
    )


def _run_pdes_imbalance_study(lookahead_val: float, skew: float) -> tuple[int, int, int]:
    """Run Conservative CMB & Time Warp on a 4-LP asymmetric ring to measure real counts."""
    def handler(state: int, t: HyperTime, payload: object, _sender: int | None):
        emissions = []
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


def fig_10_pdes_conservative_timewarp(out_dir: Path) -> tuple[float, float, dict[str, Any]]:
    """II.10: Conservative Lookahead vs Time Warp rollbacks & commit parity."""
    payload = json.loads(DATA_M3.read_text(encoding="ascii"))
    pdes = payload["benchmarks"]["pdes_conservative_vs_timewarp"]
    engines = pdes["engines"]

    fig, (ax_a, ax_b) = _make_band2_figure(1, 2, aspect=0.54)

    labels = [
        "Sequenziell",
        "Konservativ\n(CMB)",
        "Time Warp\n(Aggressiv)",
        "Time Warp\n(Lazy)",
    ]
    keys = ["sequential", "conservative_cmb", "time_warp_aggressive", "time_warp_lazy"]
    walls = [engines[k]["wall_s"] for k in keys]
    colors = [PALETTE["slate"], PALETTE["blue"], PALETTE["orange"], PALETTE["green"]]
    ax_a.set_axisbelow(True)
    bars = ax_a.bar(labels, walls, color=colors, width=0.56, zorder=3)
    for bar, key in zip(bars, keys):
        h = bar.get_height()
        extra = ""
        if "null_messages_sent" in engines[key]:
            extra = f"\n({engines[key]['null_messages_sent']} Nulln.)"
        elif "rollbacks" in engines[key]:
            extra = f"\n({engines[key]['rollbacks']} Rollb.)"
        ax_a.annotate(
            f"{format_de_number(h, 3)} s{extra}",
            xy=(bar.get_x() + bar.get_width() / 2.0, h),
            xytext=(0.0, 4.0),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=6.8,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6, "alpha": 0.9},
            url="ignore_data_check",
        )
    ax_a.set_ylim(0.0, max(walls) * 1.32)
    _panel_title(
        ax_a,
        "A",
        f"PDES ({pdes['committed_events']:,} Ereignisse)".replace(",", "."),
    )
    ax_a.set_ylabel("Laufzeit [s]")
    ax_a.tick_params(axis="x", labelsize=7.2)
    format_de_axis(ax_a, axis="y")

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
    _place_external_legend(ax_b, ncol=1, fontsize=6.9, y_anchor=-0.26)

    return _save_and_check(
        fig,
        "fig_II_10_pdes_conservative_timewarp",
        out_dir,
        "PDES: Konservativ (CMB) vs. Optimistisch (Time Warp)",
    )


def fig_11_lbm_d2q9(out_dir: Path) -> tuple[float, float, dict[str, Any]]:
    """II.11: D2Q9 stencil (cleanly padded labels >=8pt) and mass conservation."""
    fig, (ax_a, ax_b) = _make_band2_figure(1, 2, aspect=0.54)

    # Panel A: D2Q9 discrete velocity vectors & weights (>=8pt beyond arrow tips)
    ax_a.set_xlim(-2.35, 2.35)
    ax_a.set_ylim(-2.15, 2.15)
    ax_a.set_aspect("equal")
    ax_a.set_xticks([-1, 0, 1])
    ax_a.set_yticks([-1, 0, 1])
    for idx, ((cx, cy), _w) in enumerate(zip(CP2_LBM_VELOCITIES, CP2_LBM_WEIGHTS)):
        if idx == 0:
            ax_a.plot(0.0, 0.0, "o", ms=7.0, color=PALETTE["slate"], zorder=5)
            ax_a.annotate(
                "0 (4/9)",
                xy=(0.03, -0.06),
                xytext=(0.45, -0.86),
                textcoords="data",
                fontsize=6.9,
                color=PALETTE["slate"],
                fontweight="bold",
                ha="center",
                va="center",
                arrowprops={"arrowstyle": "-", "color": PALETTE["slate"], "lw": 0.8, "shrinkA": 2, "shrinkB": 2},
                url="ignore_data_check",
            )
        else:
            col = PALETTE["blue"] if idx <= 4 else PALETTE["green"]
            ax_a.annotate(
                "",
                xy=(cx, cy),
                xytext=(0.0, 0.0),
                arrowprops={"arrowstyle": "-|>", "color": col, "lw": 1.6, "shrinkA": 0, "shrinkB": 0},
            )
            w_str = "1/9" if idx <= 4 else "1/36"
            ha = "left" if cx > 0 else ("right" if cx < 0 else "center")
            va = "bottom" if cy > 0 else ("top" if cy < 0 else "center")
            ax_a.annotate(
                f"{idx} ({w_str})",
                xy=(cx, cy),
                xytext=(10.0 * cx, 10.0 * cy),
                textcoords="offset points",
                ha=ha,
                va=va,
                fontsize=6.9,
                color=col,
                fontweight="bold",
                url="ignore_data_check",
            )
    _panel_title(ax_a, "A", "D2Q9-Stern c\u1d62 & Gewichte w\u1d62")
    ax_a.set_xlabel("c\u1d62\u2093 / c [1]")
    ax_a.set_ylabel("c\u1d62\u1d67 / c [1]")
    format_de_axis(ax_a)

    # Panel B: Mass conservation across steps (equilibrium vs bounce-back)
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
    _place_external_legend(ax_b, ncol=1, fontsize=6.9, y_anchor=-0.26)

    return _save_and_check(
        fig,
        "fig_II_11_lbm_d2q9",
        out_dir,
        "D2Q9-Lattice-Boltzmann und Randbedingungen",
    )


def fig_12_hpc_scaling_aos_soa(out_dir: Path) -> tuple[float, float, dict[str, Any]]:
    """II.12: Strong/Weak scaling, separated Karp-Flatt f_e, and AoS vs SoA MLUPS."""
    payload = json.loads(DATA_M3.read_text(encoding="ascii"))
    scaling = payload["benchmarks"]["cp1_cp2_worker_scaling"]
    strong_proc = scaling["cp2_strong_scaling"]["process"]["points"]
    strong_thrd = scaling["cp2_strong_scaling"]["thread"]["points"]
    weak_proc = scaling["cp2_weak_scaling_process"]["points"]
    lbm = payload["benchmarks"]["lbm_d2q9_aos_vs_soa"]

    width_in, height_in = apply_book_style(width_frac=1.0, aspect=0.52)
    matplotlib.rcParams["axes.labelpad"] = 5.5
    fig = plt.figure(figsize=(width_in, height_in), constrained_layout=True)
    fig.set_constrained_layout_pads(w_pad=0.05, h_pad=0.05, wspace=0.08)
    gs = fig.add_gridspec(1, 3, width_ratios=[1.25, 0.95, 0.72])
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[0, 2])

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
    ax_a.set_xticklabels(["1 (ser.)", "2 (phys.)", "4 (SMT)"], fontsize=7.4)
    _panel_title(ax_a, "A", "Skalierung: Kerne vs. SMT")
    ax_a.set_xlabel("Worker-Anzahl [1]")
    ax_a.set_ylabel("Speedup S(p) [1]")
    ax_a.set_ylim(0.0, 4.3)
    format_de_axis(ax_a, axis="y")
    _place_external_legend(ax_a, ncol=1, fontsize=6.5, y_anchor=-0.26)

    # Panel B: Karp-Flatt serial fraction f_e cleanly separated on its own axis
    labels_fe = [
        "Strong\np=2",
        "Strong\np=4",
        "Weak\np=2",
        "Weak\np=4",
    ]
    vals_fe = [
        strong_proc[1]["karp_flatt_fe"],
        strong_proc[2]["karp_flatt_fe"],
        weak_proc[1]["karp_flatt_fe"],
        weak_proc[2]["karp_flatt_fe"],
    ]
    ax_b.set_axisbelow(True)
    ax_b.grid(True, axis="y", zorder=0)
    bars_fe = ax_b.bar(
        range(4),
        vals_fe,
        width=0.55,
        color=[PALETTE["blue"], PALETTE["orange"], PALETTE["green"], PALETTE["purple"]],
        zorder=3,
    )
    for bar, v in zip(bars_fe, vals_fe):
        ax_b.annotate(
            format_de_number(v, 3),
            xy=(bar.get_x() + bar.get_width() / 2.0, v),
            xytext=(0.0, 5.0),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=6.9,
            zorder=6,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8, "alpha": 0.92},
            url="ignore_data_check",
        )
    ax_b.set_xticks(range(4))
    ax_b.set_xticklabels(labels_fe, fontsize=7.0)
    ax_b.set_ylabel("Karp-Flatt-Anteil f_e [1]")
    ax_b.set_ylim(0.0, max(vals_fe) * 1.28)
    format_de_axis(ax_b, axis="y")
    _panel_title(ax_b, "B", "Karp-Flatt-Anteil f_e", title_x=0.15)

    # Panel C: AoS vs SoA LBM throughput [MLUPS] on its own dedicated axis
    labels_ml = ["LBM AoS\n(65\u00b2)", "LBM SoA\n(65\u00b2)"]
    vals_ml = [lbm["aos"]["mlups"], lbm["soa"]["mlups"]]
    ax_c.set_axisbelow(True)
    ax_c.grid(True, axis="y", zorder=0)
    bars_ml = ax_c.bar(
        range(2),
        vals_ml,
        width=0.52,
        color=[PALETTE["sky"], PALETTE["indigo"]],
        zorder=3,
    )
    for bar, v in zip(bars_ml, vals_ml):
        ax_c.annotate(
            format_de_number(v, 4),
            xy=(bar.get_x() + bar.get_width() / 2.0, v),
            xytext=(0.0, 5.0),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=6.9,
            zorder=6,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8, "alpha": 0.92},
            url="ignore_data_check",
        )
    ax_c.set_xticks(range(2))
    ax_c.set_xticklabels(labels_ml, fontsize=7.0)
    ax_c.set_ylabel("LBM-Durchsatz [MLUPS]")
    ax_c.set_ylim(0.0, max(vals_ml) * 1.26)
    format_de_axis(ax_c, axis="y")
    _panel_title(ax_c, "C", "AoS vs. SoA", title_x=0.22)

    return _save_and_check(
        fig,
        "fig_II_12_hpc_scaling_aos_soa",
        out_dir,
        "HPC-Skalierung, Karp-Flatt und AoS vs. SoA",
    )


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


def generate_all(
    out_dir: Path = OUT_DIR,
    *,
    figures_only: bool = False,
    summary_out: Path | None = None,
) -> list[dict[str, Any]]:
    _ = figures_only  # Script only writes figure artifacts unless summary_out is provided.
    out_dir.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, Any]] = []
    telemetry: dict[str, Any] = {}
    for fig_id, chapter, fn in GENERATORS:
        if fig_id in {"fig_II_07_qss_order_hysteresis", "fig_II_08_liqss_stiff_qss"}:
            w_pt, h_pt, info = fn(out_dir, telemetry_out=telemetry)
        else:
            w_pt, h_pt, info = fn(out_dir)
        records.append(
            {
                "figure_id": fig_id,
                "chapter": chapter,
                "print_width_pt": f"{w_pt:.2f}",
                "print_height_pt": f"{h_pt:.2f}",
                **info,
            }
        )
    if summary_out is not None and not figures_only:
        summary_out.parent.mkdir(parents=True, exist_ok=True)
        summary_out.write_text(
            json.dumps({"figures": records, "telemetry": telemetry}, indent=2, ensure_ascii=True) + "\n",
            encoding="ascii",
        )
    elif summary_out is not None:
        summary_out.parent.mkdir(parents=True, exist_ok=True)
        summary_out.write_text(
            json.dumps({"figures": records, "telemetry": telemetry}, indent=2, ensure_ascii=True) + "\n",
            encoding="ascii",
        )
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    parser.add_argument(
        "--figures-only",
        action="store_true",
        help="Regenerate SVG/PDF figures only without modifying CSV/manifest files.",
    )
    parser.add_argument(
        "--summary-out",
        type=Path,
        default=None,
        help="Optional path (e.g. in $TMPDIR) to export validation & solver telemetry JSON.",
    )
    args = parser.parse_args(argv)
    recs = generate_all(
        args.out_dir,
        figures_only=args.figures_only,
        summary_out=args.summary_out,
    )
    print(json.dumps(recs, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
