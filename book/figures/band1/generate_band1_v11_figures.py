"""Generate Band I v11 explanatory/principle and DID-001 restored figures.

All 15 Band I v11 figures are produced deterministically as self-contained
vector SVG (960x480 or 960x660 viewBox, >=16-unit typography, >=2-unit strokes,
>=24-unit outer margins, #1D3240 ink and Okabe-Ito colors from style.py) paired
with identical vector PDF derivatives. Each figure is programmatically checked
for Matplotlib renderer text-extent collisions, text-over-data intersections,
and SVG XML / viewBox / ink / font-size invariants.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Deterministic single-threaded execution before importing numpy/matplotlib.
os.environ.setdefault("SOURCE_DATE_EPOCH", "1795651200")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PathCollection
from matplotlib.patches import Arc, Circle, FancyArrowPatch, FancyBboxPatch, Polygon
from matplotlib.text import Text
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from argesim_benchmarks.ivp import InitialValueProblem  # noqa: E402
from argesim_benchmarks.solvers.explicit import rk4  # noqa: E402
from book.figures.style import (  # noqa: E402
    CREATOR_NAME,
    DETERMINISTIC_EPOCH,
    PALETTE,
    apply_book_style,
)

BAND1_DIR = Path(__file__).resolve().parent
GENERATOR_REL = "book/figures/band1/generate_band1_v11_figures.py"
DEFAULT_REGISTRY_TMP = Path(
    "/home/lstenzel/.cache/argesim-tmp/b992c7f5-4a8b-4222-8eae-148b47762895/"
    "wp_m11_02/band1_v11_registry_entries.json"
)

# Canonical palette shortcuts (never raw #000000 ink).
INK = PALETTE["ink"]        # #1D3240
NAVY = PALETTE["navy"]      # #173549
SLATE = PALETTE["slate"]    # #49616D
GRID = PALETTE["grid"]      # #D8E1E3
BLUE = PALETTE["blue"]      # #0072B2
ORANGE = PALETTE["orange"]  # #D55E00
DARK_ORANGE = "#9A3412"     # High-contrast burnt orange (>= 4.5:1 on light fills)
GREEN = PALETTE["green"]    # #009E73
DARK_GREEN = "#065F46"      # High-contrast emerald (>= 4.5:1 on light fills)
DARK_BLUE = "#005587"       # High-contrast blue (>= 4.5:1 on light fills)
PURPLE = PALETTE["purple"]  # #CC79A7
DARK_PURPLE = "#882255"     # High-contrast purple for small labels on light/blue backgrounds
AMBER = PALETTE["amber"]    # #E69F00
DARK_AMBER = "#92400E"      # High-contrast ochre (>= 4.5:1 on light fills)
SKY = PALETTE["sky"]        # #56B4E9
INDIGO = PALETTE["indigo"]  # #332288
LIGHT_BG = "#F5F8FA"
LIGHT_BLUE = "#EBF4FA"
LIGHT_GREEN = "#EAF7F2"
LIGHT_ORANGE = "#FDF0E8"
LIGHT_AMBER = "#FCF5E5"


@dataclass(frozen=True)
class V11FigureMeta:
    figure_id: str
    figure_type: str
    concept: str
    didactic_purpose: str
    data_provenance: str
    related_equation: str
    related_example: str
    book_location: str
    finding_ids: tuple[str, ...]
    legacy_svg_paths: tuple[str, ...]
    viewbox_w: int
    viewbox_h: int


def _new_canvas(
    width_u: int = 960,
    height_u: int = 660,
) -> matplotlib.figure.Figure:
    """Create deterministic fixed-viewBox figure (72 SVG units = 1 inch)."""
    apply_book_style(width_frac=1.0, aspect=height_u / float(width_u))
    matplotlib.rcParams.update(
        {
            "figure.figsize": (width_u / 72.0, height_u / 72.0),
            "figure.dpi": 72,
            "savefig.bbox": None,
            "savefig.pad_inches": 0.0,
            "font.size": 16.0,
            "axes.titlesize": 18.0,
            "axes.labelsize": 16.0,
            "xtick.labelsize": 16.0,
            "ytick.labelsize": 16.0,
            "legend.fontsize": 16.0,
            "lines.linewidth": 2.4,
            "axes.linewidth": 1.6,
            "grid.linewidth": 1.0,
            "svg.hashsalt": "argesim-v11",
        }
    )
    fig = plt.figure(figsize=(width_u / 72.0, height_u / 72.0), dpi=72, facecolor="white")
    return fig


def _add_rect_ax(
    fig: matplotlib.figure.Figure,
    x0: float,
    y0: float,
    w: float,
    h: float,
    width_u: int,
    height_u: int,
    *,
    schematic: bool = True,
) -> matplotlib.axes.Axes:
    """Add axes specified directly in SVG user units (origin bottom-left)."""
    ax = fig.add_axes([x0 / width_u, y0 / height_u, w / width_u, h / height_u])
    if schematic:
        ax.set_xlim(0.0, w)
        ax.set_ylim(0.0, h)
        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")
    else:
        ax.tick_params(labelsize=16.0, pad=6.0, width=1.4, length=5.0)
        ax.xaxis.labelpad = 10.0
        ax.yaxis.labelpad = 10.0
    return ax


def _panel_header(
    fig: matplotlib.figure.Figure,
    badge: str,
    title: str,
    x_u: float,
    y_u: float,
    width_u: int,
    height_u: int,
    *,
    fontsize: float = 17.0,
) -> None:
    """Place crisp panel badge and title in figure fractional coordinates."""
    fig.text(
        x_u / width_u,
        y_u / height_u,
        badge,
        fontsize=19.0,
        fontweight="bold",
        color=NAVY,
        ha="left",
        va="bottom",
    )
    fig.text(
        (x_u + 24.0) / width_u,
        y_u / height_u,
        title,
        fontsize=fontsize,
        fontweight="bold",
        color=NAVY,
        ha="left",
        va="bottom",
    )


def _draw_box(
    ax: matplotlib.axes.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fc: str = LIGHT_BG,
    ec: str = INK,
    lw: float = 2.0,
    ls: str = "-",
    pad: float = 6.0,
    zorder: int = 2,
) -> FancyBboxPatch:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad={pad}",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
    )
    ax.add_patch(patch)
    return patch


def _draw_arrow(
    ax: matplotlib.axes.Axes,
    p0: tuple[float, float],
    p1: tuple[float, float],
    *,
    color: str = INK,
    lw: float = 2.2,
    ls: str = "-",
    style: str = "-|>",
    ms: float = 16.0,
    rad: float = 0.0,
    zorder: int = 4,
) -> FancyArrowPatch:
    arr = FancyArrowPatch(
        p0,
        p1,
        arrowstyle=style,
        mutation_scale=ms,
        color=color,
        linewidth=lw,
        linestyle=ls,
        connectionstyle=f"arc3,rad={rad}" if rad != 0.0 else "arc3,rad=0.0",
        shrinkA=0.0,
        shrinkB=0.0,
        zorder=zorder,
    )
    ax.add_patch(arr)
    return arr


def _draw_spring(
    ax: matplotlib.axes.Axes,
    x0: float,
    x1: float,
    y: float,
    coils: int = 5,
    amp: float = 10.0,
    color: str = BLUE,
    lw: float = 2.2,
) -> None:
    lead = 0.14 * (x1 - x0)
    xs = [x0, x0 + lead]
    ys = [y, y]
    span = (x1 - x0) - 2.0 * lead
    for k in range(coils * 2):
        frac = (k + 0.5) / (coils * 2)
        xs.append(x0 + lead + frac * span)
        ys.append(y + (amp if k % 2 == 0 else -amp))
    xs.extend([x1 - lead, x1])
    ys.extend([y, y])
    ax.plot(xs, ys, color=color, lw=lw, zorder=3)


def _draw_damper(
    ax: matplotlib.axes.Axes,
    x0: float,
    x1: float,
    y: float,
    h: float = 18.0,
    color: str = GREEN,
    lw: float = 2.2,
) -> None:
    mid = 0.5 * (x0 + x1)
    cyl_w = 0.36 * (x1 - x0)
    ax.plot([x0, mid - cyl_w * 0.4], [y, y], color=color, lw=lw)
    ax.plot(
        [mid - cyl_w * 0.4, mid + cyl_w * 0.5, mid + cyl_w * 0.5, mid - cyl_w * 0.4],
        [y + h * 0.5, y + h * 0.5, y - h * 0.5, y - h * 0.5],
        color=color,
        lw=lw,
    )
    ax.plot([mid, mid], [y - h * 0.35, y + h * 0.35], color=color, lw=lw + 0.5)
    ax.plot([mid, x1], [y, y], color=color, lw=lw)


def _segments_intersect_box(pts: np.ndarray, box: tuple[float, float, float, float]) -> bool:
    if len(pts) == 0:
        return False
    x0, y0, x1, y1 = box
    in_box = (pts[:, 0] >= x0) & (pts[:, 0] <= x1) & (pts[:, 1] >= y0) & (pts[:, 1] <= y1)
    if np.any(in_box):
        return True
    if len(pts) < 2:
        return False
    for i in range(len(pts) - 1):
        ax0, ay0 = float(pts[i, 0]), float(pts[i, 1])
        ax1, ay1 = float(pts[i + 1, 0]), float(pts[i + 1, 1])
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


def _validate_v11_figure(
    fig: matplotlib.figure.Figure,
    fig_id: str,
    width_u: int,
    height_u: int,
    *,
    pad_u: float = 8.0,
) -> dict[str, Any]:
    """Validate rendered text bounds, 8-unit (~4pt) clearance, and data non-collision."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    # Since dpi=72, 1 display pixel == 1 SVG user unit (pt).
    items: list[tuple[str, tuple[float, float, float, float], str, matplotlib.axes.Axes | None]] = []

    def box_of(artist: Any) -> tuple[float, float, float, float]:
        b = artist.get_window_extent(renderer)
        return (float(b.x0), float(b.y0), float(b.x1), float(b.y1))

    for fidx, ftxt in enumerate(fig.texts):
        if ftxt.get_visible() and ftxt.get_text().strip():
            items.append((f"fig:text{fidx}:{ftxt.get_text()[:22]}", box_of(ftxt), f"fig_{fidx}", None))

    for aidx, ax in enumerate(fig.axes):
        is_plot = ax.axison
        for kind, art in (("title", ax.title), ("xlabel", ax.xaxis.label), ("ylabel", ax.yaxis.label)):
            if art.get_visible() and art.get_text().strip():
                items.append((f"ax{aidx}:{kind}:{art.get_text()[:20]}", box_of(art), f"ax{aidx}_{kind}", None))

        if is_plot:
            xlim = ax.get_xlim()
            ylim = ax.get_ylim()
            x_lo, x_hi = min(xlim), max(xlim)
            y_lo, y_hi = min(ylim), max(ylim)
            for axis_name, tvals, tlist, lo, hi in (
                ("xtick", ax.get_xticks(), ax.xaxis.get_ticklabels(), x_lo, x_hi),
                ("ytick", ax.get_yticks(), ax.yaxis.get_ticklabels(), y_lo, y_hi),
            ):
                for tidx, (tval, tlbl) in enumerate(zip(tvals, tlist)):
                    tv = float(tval)
                    in_lim = (
                        (lo * (1.0 - 1e-9) <= tv <= hi * (1.0 + 1e-9))
                        if lo > 0.0
                        else (lo - 1e-9 * (hi - lo) <= tv <= hi + 1e-9 * (hi - lo))
                    )
                    if not in_lim:
                        continue
                    if tlbl.get_visible() and tlbl.get_text().strip():
                        b = box_of(tlbl)
                        if b[2] > b[0] and b[3] > b[1]:
                            items.append((f"ax{aidx}:{axis_name}{tidx}:{tlbl.get_text()}", b, f"ax{aidx}_{axis_name}", None))

        for cidx, child in enumerate(ax.get_children()):
            if isinstance(child, Text) and child not in (ax.title, ax.xaxis.label, ax.yaxis.label):
                if child.get_visible() and child.get_text().strip():
                    b = box_of(child)
                    check_ax = ax if (is_plot and child.get_url() != "ignore_data_check") else None
                    items.append((f"ax{aidx}:t{cidx}:{child.get_text()[:22]}", b, f"ax{aidx}_t{cidx}", check_ax))

        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            lb = box_of(leg)
            ab = box_of(ax)
            inside = lb[0] >= ab[0] - 2.0 and lb[2] <= ab[2] + 2.0 and lb[1] >= ab[1] - 2.0 and lb[3] <= ab[3] + 2.0
            items.append((f"ax{aidx}:legend", lb, f"ax{aidx}_legend", ax if inside else None))

    bounds_errors: list[str] = []
    for lbl, b, _grp, _ in items:
        if b[0] < 4.0 or b[1] < 4.0 or b[2] > width_u - 4.0 or b[3] > height_u - 4.0:
            bounds_errors.append(f"{lbl} out of bounds {b}")

    text_collisions: list[str] = []
    for i in range(len(items)):
        la, ba, ga, _ = items[i]
        for j in range(i + 1, len(items)):
            lb, bb, gb, _ = items[j]
            if ga == gb and "tick" in ga:
                if _boxes_overlap(ba, bb, 2.0):
                    text_collisions.append(f"{la} vs {lb}")
                continue
            same_ax_ticks = ga.split("_")[0] == gb.split("_")[0] and "tick" in ga and "tick" in gb
            req = 1.0 if same_ax_ticks else pad_u
            if _boxes_overlap(ba, bb, req):
                text_collisions.append(f"{la} {ba} vs {lb} {bb} (pad={req})")

    data_collisions: list[str] = []
    for lbl, b, _grp, check_ax in items:
        if check_ax is None:
            continue
        pb = (b[0] - 3.0, b[1] - 3.0, b[2] + 3.0, b[3] + 3.0)
        for line in check_ax.get_lines():
            if not line.get_visible() or line.get_gid() == "guide":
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
            pts = check_ax.transData.transform(np.column_stack([xdata[mask], ydata[mask]]))
            if _segments_intersect_box(pts, pb):
                data_collisions.append(f"{lbl} intersects line {line.get_label()!r}")
        for coll in check_ax.collections:
            if not coll.get_visible() or not isinstance(coll, PathCollection):
                continue
            offsets = coll.get_offsets()
            if len(offsets) == 0:
                continue
            pts = np.asarray(coll.get_offset_transform().transform(offsets))
            if _segments_intersect_box(pts[:, :2], pb):
                data_collisions.append(f"{lbl} intersects scatter {coll.get_label()!r}")

    if bounds_errors or text_collisions or data_collisions:
        raise RuntimeError(
            f"v11 layout check failed for {fig_id}: "
            f"bounds={bounds_errors}, text={text_collisions}, data={data_collisions}"
        )
    return {
        "checked_boxes": len(items),
        "bounds_errors": 0,
        "text_collisions": 0,
        "data_collisions": 0,
    }


def _save_and_validate_svg(
    fig: matplotlib.figure.Figure,
    meta: V11FigureMeta,
) -> dict[str, Any]:
    os.environ.setdefault("SOURCE_DATE_EPOCH", DETERMINISTIC_EPOCH)
    layout_res = _validate_v11_figure(fig, meta.figure_id, meta.viewbox_w, meta.viewbox_h, pad_u=8.0)

    svg_path = BAND1_DIR / f"{meta.figure_id}.svg"
    pdf_path = BAND1_DIR / f"{meta.figure_id}.pdf"
    fig.savefig(
        svg_path,
        format="svg",
        bbox_inches=None,
        metadata={"Date": None, "Creator": CREATOR_NAME, "Title": meta.concept, "Description": meta.didactic_purpose},
    )
    fig.savefig(
        pdf_path,
        format="pdf",
        bbox_inches=None,
        metadata={"Creator": CREATOR_NAME, "CreationDate": None, "ModDate": None, "Title": meta.concept, "Subject": meta.didactic_purpose},
    )
    plt.close(fig)

    # XML & canonical SVG contract verification
    raw_svg = svg_path.read_text(encoding="utf-8")
    root = ET.fromstring(raw_svg)
    vb = root.attrib.get("viewBox", "")
    expected_vb = f"0 0 {meta.viewbox_w} {meta.viewbox_h}"
    if vb != expected_vb:
        raise RuntimeError(f"{svg_path.name}: viewBox={vb!r} != {expected_vb!r}")

    ids = [el.attrib["id"] for el in root.iter() if "id" in el.attrib]
    if len(ids) != len(set(ids)):
        raise RuntimeError(f"{svg_path.name}: duplicate XML id attributes found")

    if "#000000" in raw_svg.lower():
        raise RuntimeError(f"{svg_path.name}: forbidden raw #000000 ink detected")

    # Verify all <text> font-sizes >= 16 units
    fs_re = re.compile(r"font-size:\s*([0-9.]+)\s*(?:px|pt)?")
    min_fs = 999.0
    for el in root.iter():
        if el.tag.endswith("text"):
            style_str = el.attrib.get("style", "") + " " + el.attrib.get("font-size", "")
            m = fs_re.search(style_str)
            if m:
                fs = float(m.group(1))
                min_fs = min(min_fs, fs)
                if fs < 15.99:
                    raise RuntimeError(f"{svg_path.name}: text font-size {fs} < 16")

    return {
        **layout_res,
        "viewBox": vb,
        "unique_ids": len(ids),
        "min_font_size": min_fs if min_fs < 999.0 else 16.0,
        "svg_bytes": svg_path.stat().st_size,
        "pdf_bytes": pdf_path.stat().st_size,
    }


# ---------------------------------------------------------------------------
# 1. fig_I_01_pendulum_cv_principles_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_01() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: Pendulum physical sketch & FBD (top-left)
    _panel_header(fig, "A", "Pendel: Freischnitt & Winkel", 26, 616, w_u, h_u)
    ax_a = _add_rect_ax(fig, 26, 336, 434, 272, w_u, h_u, schematic=True)
    piv = (155.0, 238.0)
    phi = math.radians(30.0)
    rod_l = 156.0
    bob = (piv[0] + rod_l * math.sin(phi), piv[1] - rod_l * math.cos(phi))
    # Ceiling & vertical reference
    ax_a.plot([95, 215], [242, 242], color=INK, lw=3.0)
    for hx in range(105, 215, 18):
        ax_a.plot([hx, hx - 10], [242, 254], color=SLATE, lw=1.6)
    ax_a.plot([piv[0], piv[0]], [piv[1], 100.0], color=SLATE, lw=1.8, ls="--")
    # Rod and bob
    ax_a.plot([piv[0], bob[0]], [piv[1], bob[1]], color=INK, lw=3.0, zorder=4)
    ax_a.add_patch(Circle(piv, 5.5, facecolor=NAVY, edgecolor=INK, lw=1.8, zorder=5))
    ax_a.add_patch(Circle(bob, 16.0, facecolor=LIGHT_BLUE, edgecolor=BLUE, lw=2.6, zorder=5))
    ax_a.text(bob[0], bob[1], "$m$", fontsize=16.0, fontweight="bold", color=NAVY, ha="center", va="center", zorder=6)
    # Angle arc
    ax_a.add_patch(Arc(piv, 108, 108, angle=0, theta1=270, theta2=270 + 30, color=BLUE, lw=2.2))
    ax_a.text(piv[0] + 10, piv[1] - 108, "$\\varphi > 0$", fontsize=16.0, color=BLUE, ha="left", va="center")
    ax_a.text(piv[0] + 54, piv[1] - 58, "$\\ell$", fontsize=16.5, color=INK, ha="left", va="center")
    # Forces on bob: mg down, S along rod toward pivot, tangential -mg sin(phi)
    _draw_arrow(ax_a, bob, (bob[0], bob[1] - 68.0), color=ORANGE, lw=2.6)
    ax_a.text(bob[0] + 10, bob[1] - 42.0, "$mg$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="bottom")
    ux, uy = -math.sin(phi), math.cos(phi)
    _draw_arrow(ax_a, bob, (bob[0] + 62.0 * ux, bob[1] + 62.0 * uy), color=GREEN, lw=2.6)
    ax_a.text(bob[0] + 62.0 * ux - 14, bob[1] + 62.0 * uy + 14, "$S$", fontsize=16.0, color=DARK_GREEN, ha="right", va="bottom")
    tx, ty = -math.cos(phi), -math.sin(phi)
    _draw_arrow(ax_a, bob, (bob[0] + 58.0 * tx, bob[1] + 58.0 * ty), color=PURPLE, lw=2.6)
    ax_a.text(bob[0] - 12.0, 46.0, "$-mg\\sin\\varphi$", fontsize=16.0, color=DARK_PURPLE, ha="right", va="top")
    ax_a.text(350, 175, "$m\\ell\\ddot{\\varphi} = -mg\\sin\\varphi$\n$\\ddot{\\varphi} + \\frac{g}{\\ell}\\sin\\varphi = 0$", fontsize=16.0, color=NAVY, ha="center", va="center",
              bbox={"boxstyle": "round,pad=0.3", "facecolor": LIGHT_BG, "edgecolor": GRID, "lw": 1.6})

    # Panel B: Cooling Sensor CV & Dual-Scale Clocks (g_fuehleruhr) (top-right)
    _panel_header(fig, "B", "Abk\u00fchlsensor: KV & Skalenuhren", 492, 616, w_u, h_u)
    ax_b = _add_rect_ax(fig, 492, 336, 442, 272, w_u, h_u, schematic=True)
    _draw_box(ax_b, 14, 146, 152, 96, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, ls="--", pad=4)
    ax_b.text(90, 212, "Sensor-KV ($C_{\\mathrm{th}}$)", fontsize=16.0, fontweight="bold", color=NAVY, ha="center", va="center")
    ax_b.text(90, 174, "$T(t) > T_{\\mathrm{Umg}}$", fontsize=16.0, color=INK, ha="center", va="center")
    _draw_arrow(ax_b, (170, 194), (218, 194), color=ORANGE, lw=2.8)
    ax_b.text(224, 212, "$\\dot{Q}_{\\mathrm{aus}} = h A (T - T_{\\mathrm{Umg}})$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="center")
    ax_b.text(224, 172, "$C_{\\mathrm{th}}\\,\\mathrm{d}T/\\mathrm{d}t = -\\dot{Q}_{\\mathrm{aus}}$", fontsize=16.0, color=INK, ha="left", va="center")
    # g_fuehleruhr dual-scale aligned bars (physical t, T vs dimensionless s, y)
    ax_b.text(18, 114, "Physik:", fontsize=16.0, fontweight="bold", color=INK, ha="left", va="center")
    ax_b.plot([102, 404], [114, 114], color=BLUE, lw=2.6)
    for px, lbl in ((102, "$t=0$ s\n$60\\,^\\circ$C"), (253, "$t=\\tau=2$ s\n$34{,}7\\,^\\circ$C"), (404, "$t=4$ s\n$25{,}4\\,^\\circ$C")):
        ax_b.plot([px, px], [105, 123], color=BLUE, lw=2.4)
        ax_b.text(px, 95, lbl, fontsize=16.0, color=DARK_BLUE, ha="center", va="top")
    ax_b.text(18, 38, "Skaliert:", fontsize=16.0, fontweight="bold", color=INK, ha="left", va="center")
    ax_b.plot([102, 404], [38, 38], color=GREEN, lw=2.6)
    for px, lbl in ((102, "$s=0, y=1$"), (253, "$s=1, e^{-1}$"), (404, "$s=2, e^{-2}$")):
        ax_b.plot([px, px], [29, 47], color=GREEN, lw=2.4)
        ax_b.text(px, 19, lbl, fontsize=16.0, color=DARK_GREEN, ha="center", va="top")

    # Panel C: Euler tangent step geometry (bottom full width)
    _panel_header(fig, "C", "Geometrie des expliziten Euler-Tangentenschritts", 26, 294, w_u, h_u)
    ax_c = _add_rect_ax(fig, 96, 68, 820, 214, w_u, h_u, schematic=False)
    t_grid = np.linspace(0.0, 1.35, 160)
    y_curve = 40.0 * np.exp(-0.5 * t_grid) + 20.0
    h_step = 1.0
    y0_v = 60.0
    f0 = -0.5 * (y0_v - 20.0)
    y_eu1 = y0_v + h_step * f0
    y_ex1 = 40.0 * np.exp(-0.5 * h_step) + 20.0
    ax_c.plot(t_grid, y_curve, color=INK, lw=2.8, label="Exakte L\u00f6sung $T(t)$")
    ax_c.plot([0.0, h_step], [y0_v, y_eu1], "--", color=ORANGE, lw=2.8, label="Tangente: Steigung $\\dot{T}(t_n)$")
    ax_c.plot([h_step, h_step], [y_eu1, y_ex1], color=BLUE, lw=3.0)
    ax_c.scatter([0.0, h_step, h_step], [y0_v, y_eu1, y_ex1], s=70, color=[INK, ORANGE, GREEN], zorder=6)
    ax_c.text(0.02, 60.8, "$(t_n, T_n)$", fontsize=16.0, color=INK, ha="left", va="bottom")
    ax_c.text(1.03, y_eu1 - 0.6, "$(t_{n+1}, T_{n+1})$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="top")
    ax_c.text(1.03, y_ex1 + 0.6, "$(t_{n+1}, T(t_{n+1}))$", fontsize=16.0, color=DARK_GREEN, ha="left", va="bottom")
    ax_c.text(0.84, 36.5, "$e_{\\mathrm{lok}} = T(t_{n+1}) - T_{n+1}$", fontsize=16.0, color=DARK_BLUE, ha="center", va="top", url="ignore_data_check")
    ax_c.set_xlim(-0.08, 1.50)
    ax_c.set_ylim(31.0, 64.0)
    ax_c.set_xlabel("Zeit $t$ [s]", fontsize=16.0)
    ax_c.set_ylabel("Temperatur $T$ [$^\\circ$C]", fontsize=16.0)
    ax_c.legend(loc="upper right", fontsize=16.0, frameon=False)

    meta = V11FigureMeta(
        figure_id="fig_I_01_pendulum_cv_principles_v11",
        figure_type="Physical system sketches",
        concept="Pendulum free-body diagram, cooling control volume with dual scale clocks, and Euler tangent geometry",
        didactic_purpose="Provide physical sketches, sign conventions, nondimensionalization bridge, and tangent error geometry for Chapter I.1.",
        data_provenance="Analytic geometry + exact cooling reference eq:I_1_temp_exakt",
        related_equation="eq:I_1_newton_cooling; eq:I_1_elliptisch; eq:I_1_skalierung",
        related_example="LB-04; LB-07",
        book_location="Band I, Kap. I.1 (ch01_motivation_modellierung.tex)",
        finding_ids=("M8-B1A-005", "M8-B1A-006"),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/g_fuehleruhr.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 2. fig_I_02_fbd_circuits_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_02() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: Universal Control Volume (eq:I_2_allg_bilanz)
    _panel_header(fig, "A", "Kontrollvolumen $\\Omega$ & Bilanz", 26, 616, w_u, h_u)
    ax_a = _add_rect_ax(fig, 26, 360, 436, 248, w_u, h_u, schematic=True)
    _draw_box(ax_a, 118, 56, 200, 140, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, ls="--", pad=4)
    ax_a.text(218, 144, "Speicher $B(t)$", fontsize=17.0, fontweight="bold", color=NAVY, ha="center", va="center")
    ax_a.text(218, 102, "Quelle $\\Sigma_B$", fontsize=16.5, color=DARK_PURPLE, ha="center", va="center")
    _draw_arrow(ax_a, (24, 126), (110, 126), color=GREEN, lw=2.8)
    ax_a.text(64, 150, "$\\dot{B}_{\\mathrm{ein}}$", fontsize=17.5, color=DARK_GREEN, ha="center", va="bottom")
    _draw_arrow(ax_a, (326, 126), (414, 126), color=ORANGE, lw=2.8)
    ax_a.text(372, 150, "$\\dot{B}_{\\mathrm{aus}}$", fontsize=17.0, color=DARK_ORANGE, ha="center", va="bottom")
    ax_a.text(218, 22, "$\\mathrm{d}B/\\mathrm{d}t = \\dot{B}_{\\mathrm{ein}} - \\dot{B}_{\\mathrm{aus}} + \\Sigma_B$", fontsize=16.5, color=NAVY, ha="center", va="center")

    # Panel B: LB-01 FBD (+q right, -kq, -cv signed)
    _panel_header(fig, "B", "LB-01: Freischnitt (Wagen)", 492, 616, w_u, h_u)
    ax_b = _add_rect_ax(fig, 492, 360, 442, 248, w_u, h_u, schematic=True)
    # Wall
    ax_b.plot([24, 24], [74, 212], color=INK, lw=3.2)
    for wy in range(84, 212, 20):
        ax_b.plot([24, 12], [wy, wy - 12], color=SLATE, lw=1.6)
    _draw_spring(ax_b, 24, 146, 174, coils=4, amp=11, color=BLUE, lw=2.2)
    ax_b.text(85, 198, "$k$", fontsize=16.0, color=DARK_BLUE, ha="center", va="bottom")
    _draw_damper(ax_b, 24, 146, 114, h=20, color=GREEN, lw=2.2)
    ax_b.text(85, 82, "$c$", fontsize=17.0, color=DARK_GREEN, ha="center", va="top")
    _draw_box(ax_b, 150, 96, 84, 96, fc=LIGHT_BG, ec=INK, lw=2.6, pad=2)
    ax_b.text(192, 144, "$m$", fontsize=17.5, fontweight="bold", color=NAVY, ha="center", va="center")
    # Coordinate +q right
    _draw_arrow(ax_b, (192, 218), (288, 218), color=INK, lw=2.4)
    ax_b.text(294, 218, "$+q, +v$", fontsize=16.0, color=INK, ha="left", va="center")
    # Signed forces acting on mass
    _draw_arrow(ax_b, (236, 166), (298, 166), color=BLUE, lw=2.4)
    ax_b.text(302, 166, "$F_{\\mathrm{F}} = -kq$", fontsize=16.0, color=DARK_BLUE, ha="left", va="center")
    _draw_arrow(ax_b, (236, 126), (298, 126), color=GREEN, lw=2.4)
    ax_b.text(302, 126, "$F_{\\mathrm{D}} = -cv$", fontsize=16.0, color=DARK_GREEN, ha="left", va="center")
    _draw_arrow(ax_b, (236, 86), (298, 86), color=ORANGE, lw=2.4)
    ax_b.text(302, 86, "$F_{\\mathrm{ext}}(t)$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="center")
    ax_b.text(215, 26, "$m\\ddot{q} = -kq - cv + F_{\\mathrm{ext}}(t)$", fontsize=16.0, color=NAVY, ha="center", va="center")

    # Panel C: LB-02 RC Circuit passive sign convention (Verbraucherzaehlpfeilsystem)
    _panel_header(fig, "C", "LB-02: RC-Kreis (Verbraucherpfeile)", 26, 306, w_u, h_u)
    ax_c = _add_rect_ax(fig, 26, 34, 436, 264, w_u, h_u, schematic=True)
    # Loop wires: bottom y=50, top y=214, left x=54, right x=306
    ax_c.plot([54, 54], [50, 106], color=INK, lw=2.4)
    ax_c.plot([54, 54], [158, 214], color=INK, lw=2.4)
    ax_c.plot([54, 130], [214, 214], color=INK, lw=2.4)
    ax_c.plot([218, 306], [214, 214], color=INK, lw=2.4)
    ax_c.plot([306, 306], [214, 148], color=INK, lw=2.4)
    ax_c.plot([306, 306], [116, 50], color=INK, lw=2.4)
    ax_c.plot([54, 306], [50, 50], color=INK, lw=2.4)
    # Voltage source U_s
    ax_c.add_patch(Circle((54, 132), 26, facecolor="white", edgecolor=INK, lw=2.4))
    ax_c.text(54, 145, "$+$", fontsize=16.0, color=DARK_ORANGE, ha="center", va="center")
    ax_c.text(54, 117, "$-$", fontsize=16.0, color=INK, ha="center", va="center")
    ax_c.text(22, 132, "$U_{\\mathrm{s}}$", fontsize=16.0, color=INK, ha="right", va="center")
    # Resistor R
    _draw_box(ax_c, 134, 200, 80, 28, fc=LIGHT_ORANGE, ec=ORANGE, lw=2.2, pad=0)
    ax_c.text(174, 214, "$R$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center", va="center")
    # Capacitor C
    ax_c.plot([282, 330], [148, 148], color=BLUE, lw=3.2)
    ax_c.plot([282, 330], [116, 116], color=BLUE, lw=3.2)
    ax_c.text(338, 132, "$C$", fontsize=16.0, fontweight="bold", color=DARK_BLUE, ha="left", va="center")
    # Current arrow i into + plate
    _draw_arrow(ax_c, (232, 232), (284, 232), color=GREEN, lw=2.4)
    ax_c.text(258, 240, "$i$", fontsize=16.0, color=DARK_GREEN, ha="center", va="bottom")
    # Voltage arrows u_R and u (Verbraucherzaehlpfeil + to -)
    _draw_arrow(ax_c, (134, 182), (214, 182), color=ORANGE, lw=2.0)
    ax_c.text(174, 166, "$u_R = Ri$", fontsize=16.0, color=DARK_ORANGE, ha="center", va="top")
    ax_c.text(292, 162, "$+$", fontsize=16.0, color=DARK_BLUE, ha="right", va="center")
    ax_c.text(292, 98, "$-$", fontsize=16.0, color=DARK_BLUE, ha="right", va="center")
    _draw_arrow(ax_c, (268, 164), (268, 96), color=BLUE, lw=2.0)
    ax_c.text(256, 130, "$u$", fontsize=16.0, color=DARK_BLUE, ha="right", va="center")
    ax_c.text(180, 22, "$u + Ri = U_{\\mathrm{s}}, \\quad C\\,\\mathrm{d}u/\\mathrm{d}t = i$", fontsize=16.0, color=NAVY, ha="center", va="center")

    # Panel D: LB-05 Crane physical sketch & FBD
    _panel_header(fig, "D", "LB-05: Br\u00fcckenkran C13", 492, 306, w_u, h_u)
    ax_d = _add_rect_ax(fig, 492, 34, 442, 264, w_u, h_u, schematic=True)
    # Rail
    ax_d.plot([24, 418], [218, 218], color=SLATE, lw=3.0)
    _draw_box(ax_d, 108, 198, 76, 36, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, pad=0)
    ax_d.text(146, 216, "$m_c$", fontsize=16.5, fontweight="bold", color=NAVY, ha="center", va="center")
    _draw_arrow(ax_d, (146, 248), (222, 248), color=INK, lw=2.2)
    ax_d.text(228, 248, "$+x_c$", fontsize=16.0, color=INK, ha="left", va="center")
    _draw_arrow(ax_d, (186, 204), (248, 204), color=ORANGE, lw=2.4)
    ax_d.text(254, 202, "$f_c$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="left", va="center")
    # Cable, tension F_S, & load
    cx, cy = 146.0, 198.0
    alpha = math.radians(26.0)
    rl = 132.0
    lx, ly = cx + rl * math.sin(alpha), cy - rl * math.cos(alpha)
    ax_d.plot([cx, cx], [cy, 58], color=SLATE, lw=1.6, ls="--")
    ax_d.plot([cx, lx], [cy, ly], color=INK, lw=2.8)
    _draw_arrow(
        ax_d,
        (lx - 17.0 * math.sin(alpha), ly + 17.0 * math.cos(alpha)),
        (lx - 72.0 * math.sin(alpha), ly + 72.0 * math.cos(alpha)),
        color=GREEN,
        lw=2.6,
    )
    ax_d.text(lx - 38.0 * math.sin(alpha) + 6.0, ly + 38.0 * math.cos(alpha) + 5.0, "Seilkraft $F_S$", fontsize=16.5, fontweight="bold", color=DARK_GREEN, ha="left", va="center")
    ax_d.add_patch(Arc((cx, cy), 120, 120, angle=0, theta1=270, theta2=270 + 26, color=DARK_BLUE, lw=2.0))
    ax_d.text(cx + 21.0, cy - 82.0, "$\\alpha$", fontsize=16.5, fontweight="bold", color=DARK_BLUE, ha="center", va="center")
    ax_d.text(cx + 38, cy - 34, "$r$", fontsize=16.5, color=INK, ha="left", va="center")
    ax_d.add_patch(Circle((lx, ly), 16, facecolor=LIGHT_GREEN, edgecolor=GREEN, lw=2.4, zorder=5))
    ax_d.text(lx, ly, "$m_l$", fontsize=16.0, fontweight="bold", color=NAVY, ha="center", va="center", zorder=6)
    _draw_arrow(ax_d, (lx, ly - 16), (lx, ly - 64), color=ORANGE, lw=2.4)
    ax_d.text(lx + 10, ly - 52, "$m_l g$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="center")
    _draw_arrow(ax_d, (lx + 16, ly), (lx + 74, ly), color=DARK_PURPLE, lw=2.4)
    ax_d.text(lx + 78, ly, "$f_d$", fontsize=16.0, color=DARK_PURPLE, ha="left", va="center")
    ax_d.text(360, 158, "Zustand:\n$(x_c, \\mathrm{d}x_c/\\mathrm{d}t, \\alpha,$\n$\\mathrm{d}\\alpha/\\mathrm{d}t, f_c)$", fontsize=16.0, color=NAVY, ha="center", va="center",
              bbox={"boxstyle": "round,pad=0.3", "facecolor": LIGHT_BG, "edgecolor": GRID, "lw": 1.6})

    meta = V11FigureMeta(
        figure_id="fig_I_02_fbd_circuits_v11",
        figure_type="Free-body diagrams",
        concept="Control volume balance, LB-01 FBD, LB-02 RC passive sign convention, and LB-05 crane schematic",
        didactic_purpose="Illustrate every balance, sign convention, and coordinate definition derived in Chapter I.2.",
        data_provenance="Analytic schematic construction from ch02 balance equations",
        related_equation="eq:I_2_allg_bilanz; eq:I_2_impulsbilanz; eq:I_2_rc_masche; eq:I_2_c13_ode",
        related_example="LB-01; LB-02; LB-05",
        book_location="Band I, Kap. I.2 (ch02_phaenomene_zu_modellen.tex)",
        finding_ids=("M8-B1A-006",),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/rc_schaltung.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 3. fig_I_03_normballs_svd_fubini_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_03() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Top row (3 panels): A Norm balls, B SVD ellipse, C Fubini triangle
    # Panel A: Norm balls l1, l2, linf + witness (0.8, 0.8) (g_normen.svg)
    _panel_header(fig, "A", "Einheitskugeln $\\ell_1, \\ell_2, \\ell_\\infty$", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 76, 412, 212, 194, w_u, h_u, schematic=False)
    th = np.linspace(0, 2 * np.pi, 240)
    ax_a.plot([-1, 1, 1, -1, -1], [-1, -1, 1, 1, -1], color=BLUE, lw=2.4, label="$\\ell_\\infty$")
    ax_a.plot(np.cos(th), np.sin(th), color=GREEN, lw=2.4, ls="--", label="$\\ell_2$")
    ax_a.plot([1, 0, -1, 0, 1], [0, 1, 0, -1, 0], color=ORANGE, lw=2.4, ls=":", label="$\\ell_1$")
    ax_a.scatter([0.8], [0.8], color=DARK_PURPLE, s=75, zorder=6)
    ax_a.text(1.18, 0.88, "$(0{,}8;0{,}8)$", fontsize=16.0, color=DARK_PURPLE, ha="left", va="center")
    _draw_arrow(ax_a, (1.15, 0.86), (0.85, 0.81), color=DARK_PURPLE, lw=1.8, ms=12.0)
    ax_a.set_xlim(-1.25, 2.25)
    ax_a.set_ylim(-1.25, 1.25)
    ax_a.set_aspect("equal", adjustable="box")
    ax_a.set_xticks([-1, 0, 1])
    ax_a.set_yticks([-1, 0, 1])
    ax_a.set_xlabel("$x_1$", fontsize=16.0)
    ax_a.set_ylabel("$x_2$", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.35), ncol=3, fontsize=16.0, frameon=False, handlelength=1.4, columnspacing=0.7)

    # Panel B: SVD ellipse U Sigma V^T
    _panel_header(fig, "B", "SVD: $\\mathbf{A}=\\mathbf{U}\\mathbf{\\Sigma}\\mathbf{V}^\\top$", 340, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 392, 412, 218, 194, w_u, h_u, schematic=False)
    rot = math.radians(28.0)
    s1, s2 = 1.65, 0.65
    ex = s1 * np.cos(th) * math.cos(rot) - s2 * np.sin(th) * math.sin(rot)
    ey = s1 * np.cos(th) * math.sin(rot) + s2 * np.sin(th) * math.cos(rot)
    ax_b.plot(np.cos(th), np.sin(th), color=SLATE, lw=2.0, ls="--", label="Kreis")
    ax_b.plot(ex, ey, color=BLUE, lw=2.6, label="$\\mathbf{A}\\mathcal{S}^1$")
    _draw_arrow(ax_b, (0.0, 0.0), (s1 * math.cos(rot), s1 * math.sin(rot)), color=ORANGE, lw=2.4)
    _draw_arrow(ax_b, (0.0, 0.0), (-s2 * math.sin(rot), s2 * math.cos(rot)), color=GREEN, lw=2.4)
    ax_b.text(1.56, 0.84, "$\\sigma_1\\mathbf{u}_1$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="bottom")
    ax_b.text(-0.56, 1.02, "$\\sigma_2\\mathbf{u}_2$", fontsize=16.0, color=DARK_GREEN, ha="right", va="bottom")
    ax_b.set_xlim(-1.85, 2.25)
    ax_b.set_ylim(-1.35, 1.45)
    ax_b.set_aspect("equal", adjustable="box")
    ax_b.set_xticks([-1, 0, 1])
    ax_b.set_yticks([-1, 0, 1])
    ax_b.set_xlabel("$y_1$", fontsize=16.0)
    ax_b.set_ylabel("$y_2$", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.35), ncol=2, fontsize=16.0, frameon=False, handlelength=1.4, columnspacing=0.8)

    # Panel C: Fubini triangle (0,0), (h,0), (h,h)
    _panel_header(fig, "C", "Fubini-Dreieck $\\Delta$", 668, 622, w_u, h_u)
    ax_c = _add_rect_ax(fig, 718, 412, 200, 194, w_u, h_u, schematic=False)
    tri = Polygon([(0, 0), (1, 0), (1, 1)], closed=True, facecolor=LIGHT_BLUE, edgecolor=BLUE, lw=2.4)
    ax_c.add_patch(tri)
    ax_c.plot([0.55, 0.55], [0.0, 0.55], color=ORANGE, lw=2.8)
    ax_c.plot([0.35, 1.0], [0.35, 0.35], color=GREEN, lw=2.8, ls="--")
    ax_c.text(-0.02, 0.92, "$0\\leq r\\leq s\\leq h$", fontsize=16.0, color=NAVY, ha="left", va="bottom")
    ax_c.set_xlim(-0.1, 1.15)
    ax_c.set_ylim(-0.1, 1.22)
    ax_c.set_xticks([0, 1])
    ax_c.set_xticklabels(["$0$", "$h$"], fontsize=16.0)
    ax_c.set_yticks([0, 1])
    ax_c.set_yticklabels(["$0$", "$h$"], fontsize=16.0)
    ax_c.set_xlabel("$s$", fontsize=16.0)
    ax_c.set_ylabel("$r$", fontsize=16.0)

    # Bottom row (2 panels): D Taylor T1/T2 vs e^-s (g_taylor), E Newton tangent vs bracket (g_nullstelle)
    _panel_header(fig, "D", "Taylor $T_1, T_2$ & Rest ($e^{-s}$)", 24, 270, w_u, h_u)
    ax_d = _add_rect_ax(fig, 102, 102, 354, 158, w_u, h_u, schematic=False)
    sv = np.linspace(0.0, 1.25, 150)
    ax_d.plot(sv, np.exp(-sv), color=INK, lw=2.8, label="$e^{-s}$")
    ax_d.plot(sv, 1.0 - sv, "--", color=ORANGE, lw=2.4, label="$T_1$")
    ax_d.plot(sv, 1.0 - sv + 0.5 * sv**2, "-.", color=BLUE, lw=2.4, label="$T_2$")
    ax_d.plot([1.0, 1.0], [math.exp(-1.0), 0.5], color=DARK_PURPLE, lw=3.0)
    ax_d.text(1.09, 0.415, "$R_2$", fontsize=16.0, fontweight="bold", color=DARK_PURPLE, ha="left", va="center", url="ignore_data_check")
    ax_d.set_xlim(0.0, 1.25)
    ax_d.set_ylim(-0.25, 1.1)
    ax_d.set_xlabel("$s$", fontsize=16.0)
    ax_d.set_ylabel("Wert", fontsize=16.0)
    ax_d.legend(loc="upper center", bbox_to_anchor=(0.5, -0.36), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.8)

    _panel_header(fig, "E", "Newton-Tangente vs. $[1,2]$", 510, 270, w_u, h_u)
    ax_e = _add_rect_ax(fig, 582, 102, 348, 158, w_u, h_u, schematic=False)
    xs = np.linspace(0.85, 2.2, 160)
    ax_e.plot(xs, xs**2 - 2.0, color=INK, lw=2.8, label="$s^2-2$")
    ax_e.axhline(0.0, color=SLATE, lw=1.4, alpha=0.6)
    ax_e.plot([1.4, 2.0], [-0.2, 2.0], "--", color=ORANGE, lw=2.4, label="Tangente $s_0=2$")
    ax_e.scatter([1.0, 2.0, 1.5, math.sqrt(2.0)], [-1.0, 2.0, 0.0, 0.0], s=65, color=[BLUE, BLUE, ORANGE, GREEN], zorder=6)
    ax_e.text(1.52, -0.65, "$s_1=1{,}5$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="top", url="ignore_data_check")
    ax_e.text(1.02, -1.25, "$[1,2]$", fontsize=16.0, color=DARK_BLUE, ha="left", va="center", url="ignore_data_check")
    ax_e.set_xlim(0.85, 2.18)
    ax_e.set_ylim(-1.6, 2.6)
    ax_e.set_xlabel("$s$", fontsize=16.0)
    ax_e.set_ylabel("$f(s)$", fontsize=16.0)
    ax_e.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.8)

    meta = V11FigureMeta(
        figure_id="fig_I_03_normballs_svd_fubini_v11",
        figure_type="Geometrical mathematical constructions",
        concept="Unit norm balls (l1, l2, linf), SVD circle-to-ellipse, Fubini triangle, Taylor remainder, Newton vs bracket",
        didactic_purpose="Provide the five promised geometric constructions for linear algebra, Taylor remainders, and root-finding in Chapter I.3.",
        data_provenance="Analytic formulas eq:I_3_vektornormen, eq:I_3_taylor2, eq:I_3_fubini_1, eq:I_3_newton",
        related_equation="eq:I_3_vektornormen; eq:I_3_fubini_1; eq:I_3_taylor2; eq:I_3_newton",
        related_example="Kap. I.3 Rechenbeispiele",
        book_location="Band I, Kap. I.3 (ch03_mathematische_grundlagen.tex)",
        finding_ids=("M8-B1A-010",),
        legacy_svg_paths=(
            "docs/lehrbuch/gesamtausgabe/abbildungen/g_normen.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/g_taylor.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/g_nullstelle.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 4. fig_I_04_picard_contraction_v11 (960x480)
# ---------------------------------------------------------------------------
def build_v11_04() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 480
    fig = _new_canvas(w_u, h_u)

    # Panel A: Picard contraction u_0..u_3 -> exp(-2t) on [0, 0.4]
    _panel_header(fig, "A", "Picard-Kontraktion ($\\rho = hL < 1$)", 26, 438, w_u, h_u)
    ax_a = _add_rect_ax(fig, 96, 152, 356, 270, w_u, h_u, schematic=False)
    ts = np.linspace(0.0, 0.4, 120)
    lam = 2.0
    u0 = np.ones_like(ts)
    u1 = 1.0 - lam * ts
    u2 = 1.0 - lam * ts + 0.5 * (lam * ts) ** 2
    uex = np.exp(-lam * ts)
    ax_a.plot(ts, u0, ":", color=SLATE, lw=2.2, label="$u_0$")
    ax_a.plot(ts, u1, "--", color=ORANGE, lw=2.4, label="$u_1$")
    ax_a.plot(ts, u2, "-.", color=BLUE, lw=2.4, label="$u_2$")
    ax_a.plot(ts, uex, "-", color=GREEN, lw=2.8, label="$u=e^{-2t}$")
    ax_a.set_xlim(0.0, 0.4)
    ax_a.set_ylim(0.15, 1.08)
    ax_a.set_xlabel("Zeit $t$ [s]", fontsize=16.0)
    ax_a.set_ylabel("Iterierte $u_m(t)$", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.26), ncol=4, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.2)

    # Panel B: Non-Lipschitz Peano branching vs finite-time blowup
    _panel_header(fig, "B", "Ohne globale Lipschitz-Konstante", 502, 438, w_u, h_u)
    ax_b = _add_rect_ax(fig, 574, 152, 356, 270, w_u, h_u, schematic=False)
    t_b = np.linspace(0.0, 1.0, 150)
    ax_b.plot(t_b, np.zeros_like(t_b), color=INK, lw=2.8, label="$y\\equiv 0$")
    for tau, ls, col, lbl in (
        (0.0, "--", ORANGE, "$y_0$ ($\\tau=0$)"),
        (0.3, "-.", BLUE, "$y_{0{,}3}$ ($\\tau=0{,}3$)"),
        (0.6, ":", GREEN, "$y_{0{,}6}$ ($\\tau=0{,}6$)"),
    ):
        yb = np.where(t_b > tau, (t_b - tau) ** 2, 0.0)
        ax_b.plot(t_b, yb, ls=ls, color=col, lw=2.4, label=lbl)
    ax_b.text(0.45, 0.72, "$\\dot{y}=2\\sqrt{|y|},\\ y(0)=0$\n(nicht eindeutig!)", fontsize=16.0, color=NAVY, ha="center", va="center",
              bbox={"boxstyle": "round,pad=0.3", "facecolor": LIGHT_BG, "edgecolor": GRID, "lw": 1.4})
    ax_b.set_xlim(0.0, 1.0)
    ax_b.set_ylim(-0.08, 1.08)
    ax_b.set_xlabel("Zeit $t$ [s]", fontsize=16.0)
    ax_b.set_ylabel("L\u00f6sungszweige $y_\\tau(t)$", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.26), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.8)

    meta = V11FigureMeta(
        figure_id="fig_I_04_picard_contraction_v11",
        figure_type="Geometrical mathematical constructions",
        concept="Picard-Lindeloef contraction iterates and non-Lipschitz Peano branching counterexample",
        didactic_purpose="Visualize Banach contraction in function space and why loss of local Lipschitz continuity can permit non-uniqueness.",
        data_provenance="Analytic Picard iterates eq:I_4_lipschitz and counterexample ch04:100",
        related_equation="eq:I_4_lipschitz; eq:I_4_groenwall; eq:I_4_global_bound",
        related_example="ch04 Picard counterexample & scaled sensor",
        book_location="Band I, Kap. I.4 (ch04_dynamische_systeme_zustandsraum.tex)",
        finding_ids=("M8-B1A-013",),
        legacy_svg_paths=(),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 5. fig_I_05_erk_stages_butcher_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_05() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Exact ODE from ch05: y' = -2y, y(0) = 1, step h = 0.4 s
    h_s = 0.4
    t_ex = np.linspace(0.0, 0.48, 100)
    y_ex = np.exp(-2.0 * t_ex)
    tg, yg = np.meshgrid(np.linspace(0.02, 0.45, 7), np.linspace(0.20, 1.05, 6))
    dtg = np.ones_like(tg)
    dyg = -2.0 * yg
    nrm = np.hypot(dtg, dyg)

    def setup_slope_panel(ax: matplotlib.axes.Axes) -> None:
        ax.quiver(tg, yg, dtg / nrm, dyg / nrm, color=SLATE, alpha=0.62, angles="xy", scale=14, width=0.0085)
        ax.plot(t_ex, y_ex, color=INK, lw=2.2)
        ax.set_xlim(-0.04, 0.48)
        ax.set_ylim(0.12, 1.12)
        ax.set_xticks([0.0, 0.2, 0.4])
        ax.set_yticks([0.2, 0.6, 1.0])

    # Panel A: Euler
    _panel_header(fig, "A", "Euler ($1$ Stufe)", 24, 624, w_u, h_u, fontsize=16.0)
    ax_a = _add_rect_ax(fig, 68, 428, 180, 184, w_u, h_u, schematic=False)
    setup_slope_panel(ax_a)
    k1 = -2.0 * 1.0
    ax_a.plot([0.0, h_s], [1.0, 1.0 + h_s * k1], "--", color=ORANGE, lw=2.6)
    ax_a.scatter([0.0, h_s], [1.0, 1.0 + h_s * k1], color=DARK_ORANGE, edgecolors=INK, linewidths=0.8, s=64, zorder=6)
    ax_a.text(0.18, 0.86, "$k_1$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, url="ignore_data_check")
    ax_a.set_xlabel("Zeit $t$ [s]", fontsize=16.0)
    ax_a.set_ylabel("$y$", fontsize=16.0)

    # Panel B: Midpoint
    _panel_header(fig, "B", "Mittelpunkt ($2$)", 260, 624, w_u, h_u, fontsize=16.0)
    ax_b = _add_rect_ax(fig, 294, 428, 180, 184, w_u, h_u, schematic=False)
    setup_slope_panel(ax_b)
    ym = 1.0 + 0.5 * h_s * k1
    k2m = -2.0 * ym
    ax_b.plot([0.0, 0.5 * h_s], [1.0, ym], ":", color=SLATE, lw=2.2)
    ax_b.plot([0.0, h_s], [1.0, 1.0 + h_s * k2m], "--", color=BLUE, lw=2.6)
    ax_b.scatter([0.5 * h_s, h_s], [ym, 1.0 + h_s * k2m], color=[SLATE, DARK_BLUE], edgecolors=INK, linewidths=0.8, s=64, zorder=6)
    ax_b.text(0.24, 0.84, "$k_2$", fontsize=16.0, fontweight="bold", color=DARK_BLUE, ha="center", va="bottom", url="ignore_data_check")
    ax_b.set_xlabel("Zeit $t$ [s]", fontsize=16.0)

    # Panel C: Heun
    _panel_header(fig, "C", "Heun ($2$ Stufen)", 496, 624, w_u, h_u, fontsize=16.0)
    ax_c = _add_rect_ax(fig, 526, 428, 180, 184, w_u, h_u, schematic=False)
    setup_slope_panel(ax_c)
    yp = 1.0 + h_s * k1
    k2h = -2.0 * yp
    y1h = 1.0 + 0.5 * h_s * (k1 + k2h)
    ax_c.plot([0.0, h_s], [1.0, yp], ":", color=SLATE, lw=2.0)
    ax_c.plot([0.0, h_s], [1.0, y1h], "--", color=GREEN, lw=2.6)
    ax_c.scatter([h_s, h_s], [yp, y1h], color=[SLATE, DARK_GREEN], edgecolors=INK, linewidths=0.8, s=64, zorder=6)
    ax_c.text(
        0.18,
        0.86,
        "$\\frac{k_1+k_2}{2}$",
        fontsize=16.0,
        fontweight="bold",
        color=DARK_GREEN,
        bbox={"boxstyle": "round,pad=0.14", "facecolor": "white", "edgecolor": "none", "alpha": 0.96},
        zorder=7,
        url="ignore_data_check",
    )
    ax_c.set_xlabel("Zeit $t$ [s]", fontsize=16.0)

    # Panel D: RK4 (rk-stufen.svg restoration)
    _panel_header(fig, "D", "RK4 ($k_2,k_3$ Mitte)", 724, 624, w_u, h_u, fontsize=16.0)
    ax_d = _add_rect_ax(fig, 756, 428, 180, 184, w_u, h_u, schematic=False)
    setup_slope_panel(ax_d)
    y2_rk = 1.0 + 0.5 * h_s * k1
    k2_rk = -2.0 * y2_rk
    y3_rk = 1.0 + 0.5 * h_s * k2_rk
    k3_rk = -2.0 * y3_rk
    y4_rk = 1.0 + h_s * k3_rk
    k4_rk = -2.0 * y4_rk
    y1_rk = 1.0 + (h_s / 6.0) * (k1 + 2.0 * k2_rk + 2.0 * k3_rk + k4_rk)
    ax_d.scatter([0.0, 0.5 * h_s, 0.5 * h_s, h_s, h_s], [1.0, y2_rk, y3_rk, y4_rk, y1_rk],
                 color=[INK, DARK_BLUE, DARK_ORANGE, DARK_PURPLE, DARK_GREEN], edgecolors=INK, linewidths=0.8, s=60, zorder=6)
    ax_d.text(0.24, 0.86, "$k_2,k_3$", fontsize=16.0, fontweight="bold", color=DARK_BLUE, url="ignore_data_check")
    ax_d.text(0.30, 0.24, "$k_4$", fontsize=16.0, fontweight="bold", color=DARK_PURPLE, url="ignore_data_check")
    ax_d.set_xlabel("Zeit $t$ [s]", fontsize=16.0)

    # Panel E: Butcher dependency DAG (bottom full width, nonzero a_ij edges only)
    _panel_header(fig, "E", "Butcher-Abh\u00e4ngigkeitsgraph (RK4, nur $a_{ij} \\neq 0$)", 24, 336, w_u, h_u)
    ax_e = _add_rect_ax(fig, 24, 28, 912, 296, w_u, h_u, schematic=True)
    nodes = [
        (88.0, 134.0, "$k_1$\n$c_1=0$", INK, LIGHT_BG),
        (268.0, 224.0, "$k_2$\n$c_2=\\frac{1}{2}$", BLUE, LIGHT_BLUE),
        (450.0, 224.0, "$k_3$\n$c_3=\\frac{1}{2}$", ORANGE, LIGHT_ORANGE),
        (632.0, 224.0, "$k_4$\n$c_4=1$", DARK_PURPLE, LIGHT_BG),
        (830.0, 134.0, "$y_{n+1}$", GREEN, LIGHT_GREEN),
    ]
    for nx, ny, lbl, ec, fc in nodes:
        _draw_box(ax_e, nx - 46, ny - 34, 92, 68, fc=fc, ec=ec, lw=2.4, pad=2)
        ax_e.text(nx, ny, lbl, fontsize=16.0, color=NAVY, ha="center", va="center")
    # Nonzero a_ij edges only: a21=1/2, a32=1/2, a43=1, plus b_i = (1/6, 1/3, 1/3, 1/6)
    _draw_arrow(ax_e, (136, 156), (220, 206), color=BLUE, lw=2.4)
    ax_e.text(158, 198, "$a_{21}=\\frac{1}{2}$", fontsize=16.0, fontweight="bold", color=DARK_BLUE, ha="center")
    _draw_arrow(ax_e, (316, 224), (402, 224), color=ORANGE, lw=2.4)
    ax_e.text(359, 244, "$a_{32}=\\frac{1}{2}$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center")
    _draw_arrow(ax_e, (498, 224), (584, 224), color=DARK_PURPLE, lw=2.4)
    ax_e.text(541, 244, "$a_{43}=1$", fontsize=16.0, fontweight="bold", color=DARK_PURPLE, ha="center")
    # Weights b_i -> y_{n+1}: routed cleanly in open space below top row (no edge behind any box)
    _draw_arrow(ax_e, (136, 122), (782, 122), color=GREEN, lw=2.2, rad=0.10)
    _draw_arrow(ax_e, (282, 188), (782, 136), color=GREEN, lw=2.2, rad=0.04)
    _draw_arrow(ax_e, (466, 188), (782, 148), color=GREEN, lw=2.2, rad=0.02)
    _draw_arrow(ax_e, (678, 202), (782, 158), color=GREEN, lw=2.4)
    ax_e.text(460, 48, "$y_{n+1} = y_n + h\\left(\\frac{1}{6}k_1 + \\frac{1}{3}k_2 + \\frac{1}{3}k_3 + \\frac{1}{6}k_4\\right)$",
              fontsize=16.5, fontweight="bold", color=DARK_GREEN, ha="center", va="center")

    meta = V11FigureMeta(
        figure_id="fig_I_05_erk_stages_butcher_v11",
        figure_type="Step-by-step derivation illustrations",
        concept="Slope-field stage geometry for Euler, Midpoint, Heun, RK4 and RK4 Butcher dependency DAG",
        didactic_purpose="Show intermediate stage evaluations on the slope field and nonzero Butcher dependencies before presenting formal tableaus.",
        data_provenance="Exact stage coordinates on y' = -2y, y(0) = 1, h = 0.4 s (eq:I_5_euler..eq:I_5_rk4_tableau)",
        related_equation="eq:I_5_euler; eq:I_5_mittelpunkt; eq:I_5_heun; eq:I_5_rk4_tableau",
        related_example="ch05 hand calculation",
        book_location="Band I, Kap. I.5 (ch05_ode_explizit.tex)",
        finding_ids=("M8-B1A-015",),
        legacy_svg_paths=("docs/lehrbuch/abbildungen/rk-stufen.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 6. fig_I_05b_oszillator_phase_v11 (960x480)
# ---------------------------------------------------------------------------
def build_v11_05b() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 480
    fig = _new_canvas(w_u, h_u)

    # Panel A: Phase plane (Explicit Euler vs RK4 vs Implicit Midpoint)
    _panel_header(fig, "A", "Phasenkreis: Euler, RK4 & Mittelpunkt", 26, 438, w_u, h_u)
    ax_a = _add_rect_ax(fig, 102, 146, 276, 276, w_u, h_u, schematic=False)
    th = np.linspace(0, 2 * np.pi, 300)
    ax_a.plot(np.cos(th), np.sin(th), color=INK, lw=2.4, label="Exakt")
    h_osc = 0.35
    n_osc = 36
    # Explicit Euler
    qe, ve = [1.0], [0.0]
    # Implicit Midpoint: z_{n+1} = (1 + i h/2)/(1 - i h/2) z_n
    qm, vm = [1.0], [0.0]
    # RK4
    osc_ivp = InitialValueProblem(lambda _t, s: (s[1], -s[0]), 0.0, (1.0, 0.0), n_osc * h_osc, autonomous=True)
    res_rk4 = rk4(osc_ivp, h_osc)
    for _ in range(14):
        qe.append(qe[-1] + h_osc * ve[-1])
        ve.append(ve[-1] - h_osc * qe[-2])
    for _ in range(n_osc):
        denom = 1.0 + 0.25 * h_osc * h_osc
        q_next = ((1.0 - 0.25 * h_osc * h_osc) * qm[-1] + h_osc * vm[-1]) / denom
        v_next = (-h_osc * qm[-1] + (1.0 - 0.25 * h_osc * h_osc) * vm[-1]) / denom
        qm.append(q_next)
        vm.append(v_next)
    ax_a.plot(qe, ve, "o--", ms=4.0, color=ORANGE, lw=2.2, label="Expl. Euler")
    ax_a.plot([s[0] for s in res_rk4.states], [s[1] for s in res_rk4.states], "-.", color=BLUE, lw=2.2, label="RK4")
    ax_a.plot(qm, vm, "s", ms=4.2, color=GREEN, label="Impl. Mittelp.")
    ax_a.set_xlim(-2.35, 2.35)
    ax_a.set_ylim(-2.35, 2.35)
    ax_a.set_aspect("equal", adjustable="box")
    ax_a.set_xlabel("$\\xi$", fontsize=16.0)
    ax_a.set_ylabel("$\\eta$", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.8)

    # Panel B: Phase lag & radius conservation comparison over 5 periods
    _panel_header(fig, "B", "Phasenfehler $\\Delta\\theta(t)$ vs. Radiusfehler", 492, 438, w_u, h_u)
    ax_b = _add_rect_ax(fig, 558, 178, 286, 244, w_u, h_u, schematic=False)
    t_steps = np.arange(n_osc + 1) * h_osc
    ang_ex = -t_steps
    ang_mp = np.unwrap(np.arctan2(vm, qm))
    t_rk = np.array(res_rk4.times)
    ang_rk = np.unwrap(np.arctan2([s[1] for s in res_rk4.states], [s[0] for s in res_rk4.states]))
    r_rk = np.hypot([s[0] for s in res_rk4.states], [s[1] for s in res_rk4.states])
    l1, = ax_b.plot(t_steps, np.abs(ang_mp - ang_ex) * 1e3, color=GREEN, lw=2.6, label="Impl. Mittelp.: $|\\Delta\\theta|$ ($|r-1|=0$)")
    l2, = ax_b.plot(t_rk, np.abs(ang_rk + t_rk) * 1e3, "--", color=BLUE, lw=2.6, label="RK4: Phasenfehler $|\\Delta\\theta|$")
    ax_b.set_xlim(0.0, t_steps[-1])
    ax_b.set_xlabel("Zeit $t$ [s]", fontsize=16.0)
    ax_b.set_ylabel("Phasenfehler [$10^{-3}$ rad]", fontsize=16.0, color=NAVY)
    ax_b2 = ax_b.twinx()
    ax_b2.tick_params(axis="x", bottom=False, top=False, labelbottom=False, labeltop=False)
    for lbl in ax_b2.xaxis.get_ticklabels():
        lbl.set_visible(False)
    l3, = ax_b2.plot(t_rk, np.abs(r_rk - 1.0) * 1e3, ":", color=ORANGE, lw=2.6, label="RK4: Radiusfehler $|r-1|$ (rechts)")
    ax_b2.set_ylabel("Radiusfehler $|r-1|$ [$10^{-3}$]", fontsize=16.0, color=ORANGE, labelpad=10.0)
    ax_b2.tick_params(axis="y", labelsize=16.0, colors=ORANGE, pad=6.0, width=1.4, length=5.0)
    ax_b2.set_ylim(0.0, 0.55)
    ax_b.legend(
        handles=[l1, l2, l3],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.29),
        ncol=1,
        fontsize=16.0,
        frameon=False,
    )

    meta = V11FigureMeta(
        figure_id="fig_I_05b_oszillator_phase_v11",
        figure_type="Method-comparison illustrations",
        concept="Harmonic oscillator phase preservation vs phase lag (Implicit Midpoint vs RK4 vs Explicit Euler)",
        didactic_purpose="Restore legacy oszillator.svg comparison separating amplitude preservation from phase lag.",
        data_provenance="Harmonic oscillator integration (h = 0.35) with explicit Euler, RK4, and implicit midpoint rule",
        related_equation="eq:I_5_norm_phase; eq:I_5_euler_energie",
        related_example="LB-01 undamped harmonic oscillator",
        book_location="Band I, Kap. I.5 (ch05_ode_explizit.tex)",
        finding_ids=("M8-B1A-015",),
        legacy_svg_paths=("docs/lehrbuch/abbildungen/oszillator.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 7. fig_I_06_fsal_pi_hermite_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_06() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: DP5(4) FSAL stage DAG
    _panel_header(fig, "A", "DP5(4): FSAL-Stufen & Wiederverwendung ($k_7 \\to k_1^{\\mathrm{neu}}$)", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 24, 424, 912, 190, w_u, h_u, schematic=True)
    xs = [64, 178, 292, 406, 520, 634, 766, 868]
    lbls = ["$k_1$", "$k_2$", "$k_3$", "$k_4$", "$k_5$", "$k_6$", "$k_7$\\nFSAL", "$k_1^{\\mathrm{neu}}$"]
    cols = [INK, BLUE, BLUE, BLUE, BLUE, BLUE, GREEN, ORANGE]
    for i, (x, lbl, col) in enumerate(zip(xs, lbls, cols)):
        fc = LIGHT_GREEN if i == 6 else (LIGHT_ORANGE if i == 7 else LIGHT_BLUE)
        _draw_box(ax_a, x - 34, 84, 68, 56, fc=fc, ec=col, lw=2.2, pad=2)
        ax_a.text(x, 112, lbl.replace("\\n", "\n"), fontsize=16.0, color=NAVY, ha="center", va="center")
    for i in range(6):
        _draw_arrow(ax_a, (xs[i] + 36, 112), (xs[i + 1] - 36, 112), color=BLUE, lw=2.2)
    _draw_arrow(ax_a, (xs[6] + 36, 112), (xs[7] - 36, 112), color=GREEN, lw=2.6, ls="--")
    ax_a.text(817, 146, "gratis", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center")
    ax_a.text(440, 34, "Sch\u00e4tzer $\\delta = y_{n+1}^{[5]} - y_{n+1}^{[4]} = h\\sum_{i=1}^7 (b_i^{[5]}-b_i^{[4]})k_i$ ($b_7^{[5]}=0, b_7^{[4]}=\\frac{1}{40}$)",
              fontsize=16.0, color=NAVY, ha="center", va="center")

    # Panel B: Accept/Reject PI loop (left-bottom)
    _panel_header(fig, "B", "PI-Regler: Akzeptieren vs. Verwerfen", 24, 346, w_u, h_u)
    ax_b = _add_rect_ax(fig, 24, 30, 444, 304, w_u, h_u, schematic=True)
    _draw_box(ax_b, 26, 226, 146, 52, fc=LIGHT_BLUE, ec=BLUE, lw=2.2, pad=2)
    ax_b.text(99, 252, "Probe $h$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_b, 224, 226, 146, 52, fc=LIGHT_AMBER, ec=AMBER, lw=2.2, pad=2)
    ax_b.text(297, 252, "$E \\leq 1$?", fontsize=16.0, fontweight="bold", color=NAVY, ha="center", va="center")
    _draw_arrow(ax_b, (176, 252), (220, 252), color=INK, lw=2.2)
    _draw_box(ax_b, 24, 96, 184, 72, fc=LIGHT_GREEN, ec=GREEN, lw=2.2, pad=2)
    ax_b.text(116, 132, "Ja: Commit $t,y,k_7$\nPI-Update $h_{\\mathrm{neu}}$", fontsize=16.0, color=DARK_GREEN, ha="center", va="center")
    _draw_box(ax_b, 236, 96, 192, 72, fc=LIGHT_ORANGE, ec=ORANGE, lw=2.2, pad=2)
    ax_b.text(332, 132, "Nein: Rollback\n$h_{\\mathrm{neu}} < h$, PI fest", fontsize=16.0, color=DARK_ORANGE, ha="center", va="center")
    _draw_arrow(ax_b, (268, 222), (146, 172), color=GREEN, lw=2.4)
    _draw_arrow(ax_b, (324, 222), (332, 172), color=ORANGE, lw=2.4)
    ax_b.text(224, 34, "$h_{\\mathrm{neu}} = h\\cdot\\mathrm{clip}(\\eta\\,E^{-\\alpha/q} E_{\\mathrm{prev}}^{\\beta/q})$", fontsize=16.0, color=NAVY, ha="center", va="center")

    # Panel C: Hermite overshoot (right-bottom)
    _panel_header(fig, "C", "Kubischer Hermite-\u00dcberschwinger", 500, 346, w_u, h_u)
    ax_c = _add_rect_ax(fig, 566, 118, 366, 210, w_u, h_u, schematic=False)
    th_h = np.linspace(0.0, 1.0, 160)
    p_h = 4.0 * th_h - 9.0 * th_h**2 + 6.0 * th_h**3
    ax_c.plot(th_h, p_h, color=ORANGE, lw=2.8, label="$p(\\theta)$")
    ax_c.plot([0.0, 1.0], [0.0, 1.0], "--", color=SLATE, lw=2.0, label="Sehne")
    ax_c.scatter([0.0, 1.0 / 3.0, 2.0 / 3.0, 1.0], [0.0, 5.0 / 9.0, 4.0 / 9.0, 1.0], color=[INK, BLUE, BLUE, INK], s=65, zorder=6)
    ax_c.text(0.50, 0.22, "$p'(1/2)=-\\frac{1}{2}$", fontsize=16.0, color=DARK_ORANGE, ha="center", url="ignore_data_check")
    ax_c.set_xlim(-0.04, 1.04)
    ax_c.set_ylim(-0.05, 1.08)
    ax_c.set_xlabel("$\\theta = (t-t_n)/h$", fontsize=16.0)
    ax_c.set_ylabel("$p(\\theta)$", fontsize=16.0)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=2, fontsize=16.0, frameon=False)

    meta = V11FigureMeta(
        figure_id="fig_I_06_fsal_pi_hermite_v11",
        figure_type="Algorithm execution diagrams",
        concept="DP5(4) FSAL reuse, adaptive PI accept/reject loop, and cubic Hermite non-monotonicity",
        didactic_purpose="Summarize adaptive Runge-Kutta stage coupling, step acceptance/rejection logic, and dense-output overshoot.",
        data_provenance="DP5(4) tableau eq:I_6_dp54_tableau, PI controller eq:I_6_pi_controller, Hermite polynomial eq:I_6_hermite",
        related_equation="eq:I_6_dp54_tableau; eq:I_6_pi_controller; eq:I_6_hermite",
        related_example="bsp:I_6_bs32_hand; ch06:285",
        book_location="Band I, Kap. I.6 (ch06_rk_adaptiv.tex)",
        finding_ids=("M8-B1B-003",),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/k2_pruefpfad.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 8. fig_I_06a_stage_dag_blindspot_v11 (960x480)
# ---------------------------------------------------------------------------
def build_v11_06a() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 480
    fig = _new_canvas(w_u, h_u)

    # Panel A: BS3(2) & DP5(4) Butcher DAGs highlighting FSAL k_s -> k_1^next
    _panel_header(fig, "A", "BS3(2) FSAL-Abh\u00e4ngigkeitsgraph", 26, 438, w_u, h_u)
    ax_a = _add_rect_ax(fig, 26, 56, 434, 370, w_u, h_u, schematic=True)
    # 4 stages of BS3(2): c = (0, 1/2, 3/4, 1)
    pos = [(66, 286), (176, 286), (286, 286), (366, 152)]
    lbls = ["$k_1$\n$c_1=0$", "$k_2$\n$c_2=\\frac{1}{2}$", "$k_3$\n$c_3=\\frac{3}{4}$", "$k_4=k_1^{\\mathrm{neu}}$\n$c_4=1$"]
    fcs = [LIGHT_BG, LIGHT_BLUE, LIGHT_BLUE, LIGHT_GREEN]
    ecs = [INK, BLUE, BLUE, GREEN]
    for (x, y), lbl, fc, ec in zip(pos, lbls, fcs, ecs):
        bw = 94 if x == 366 else 84
        _draw_box(ax_a, x - bw / 2, y - 34, bw, 68, fc=fc, ec=ec, lw=2.2, pad=2)
        ax_a.text(x, y, lbl, fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax_a, (110, 286), (132, 286), color=BLUE, lw=2.2)
    _draw_arrow(ax_a, (220, 286), (242, 286), color=BLUE, lw=2.2)
    # All three k1, k2, k3 feed y_{n+1} and k4 (FSAL)
    _draw_arrow(ax_a, (66, 250), (316, 168), color=GREEN, lw=2.0, rad=0.14)
    _draw_arrow(ax_a, (176, 250), (316, 160), color=GREEN, lw=2.0, rad=0.06)
    _draw_arrow(ax_a, (286, 250), (344, 188), color=GREEN, lw=2.2)
    _draw_box(ax_a, 34, 42, 210, 68, fc=LIGHT_AMBER, ec=AMBER, lw=2.2, pad=2)
    ax_a.text(139, 76, "Fehler $\\delta = y^{[3]}-y^{[2]}$\nnutzt $k_4$ ($b_4^{[2]}=\\frac{1}{8}$)", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax_a, (316, 134), (248, 86), color=ORANGE, lw=2.2)

    # Panel B: Estimator blindspot (t1_rk.svg & eq:I_6_bs32_blindspot)
    _panel_header(fig, "B", "Sch\u00e4tzer-Blindstelle ($z=-1$)", 492, 438, w_u, h_u)
    ax_b = _add_rect_ax(fig, 586, 158, 344, 264, w_u, h_u, schematic=False)
    zs = np.linspace(-2.4, -0.05, 240)
    r3 = 1.0 + zs + 0.5 * zs**2 + (1.0 / 6.0) * zs**3
    true_err = np.abs(r3 - np.exp(zs))
    z_left = np.linspace(-2.4, -1.0005, 140)
    z_right = np.linspace(-0.9995, -0.05, 140)
    zs_est = np.concatenate([z_left, [np.nan], z_right])
    est_err = np.abs((zs_est**3 * (1.0 + zs_est)) / 48.0)
    ax_b.semilogy(np.abs(zs), np.maximum(true_err, 1e-6), color=BLUE, lw=2.8, label="Wahrer Fehler $|R_3-e^z|$")
    ax_b.semilogy(np.abs(zs_est), est_err, "--", color=ORANGE, lw=2.8, label="Sch\u00e4tzer $|R_2-R_3|$")
    ax_b.axvline(1.0, color=GREEN, ls=":", lw=2.2)
    ax_b.scatter([1.0], [abs(1.0 / 3.0 - math.exp(-1.0))], color=BLUE, s=75, zorder=6)
    ax_b.annotate(
        "$= 0$",
        xy=(1.0, 1.05e-5),
        xytext=(0.74, 4.2e-5),
        fontsize=16.0,
        color=ORANGE,
        ha="center",
        va="bottom",
        arrowprops={"arrowstyle": "-|>", "color": ORANGE, "lw": 2.2, "mutation_scale": 14.0},
        url="ignore_data_check",
    )
    ax_b.annotate(
        "$z=-1$ (blind):\nSch\u00e4tzer $=0$,\nwahrer Fehler\n$0{,}035$",
        xy=(0.98, 0.036),
        xytext=(0.06, 0.78),
        fontsize=16.0,
        color=NAVY,
        ha="left",
        va="top",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": GRID, "lw": 1.4},
        arrowprops={"arrowstyle": "-|>", "color": BLUE, "lw": 2.0, "mutation_scale": 14.0, "shrinkB": 4.0},
        url="ignore_data_check",
    )
    ax_b.set_xlim(0.0, 2.4)
    ax_b.set_ylim(1e-5, 1.0)
    ax_b.set_xticks([0.5, 1.0, 1.5, 2.0])
    ax_b.set_xlabel("$|z| = |h\\lambda|$ [-]", fontsize=16.0)
    ax_b.set_ylabel("Lokaler Fehler [-]", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=1, fontsize=16.0, frameon=False)

    meta = V11FigureMeta(
        figure_id="fig_I_06a_stage_dag_blindspot_v11",
        figure_type="Typical misconception illustrations",
        concept="BS3(2) FSAL stage dependency DAG and embedded error estimator blindspot at z=-1",
        didactic_purpose="Warn students that zero embedded pair difference does not guarantee zero true local discretization error.",
        data_provenance="Exact BS3(2) stability polynomials eq:I_6_bs32_blindspot",
        related_equation="eq:I_6_bs32_tableau; eq:I_6_bs32_blindspot",
        related_example="ex:I_6_3",
        book_location="Band I, Kap. I.6 (ch06_rk_adaptiv.tex)",
        finding_ids=("M8-B1B-003",),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/t1_rk.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 9. fig_I_06b_pi_accept_reject_v11 (960x480)
# ---------------------------------------------------------------------------
def build_v11_06b() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 480
    fig = _new_canvas(w_u, h_u)

    _panel_header(fig, "A", "Adaptiver Runge-Kutta-Pr\u00fcfpfad mit PI-Schrittweitenregler", 24, 438, w_u, h_u)
    ax = _add_rect_ax(fig, 24, 24, 912, 404, w_u, h_u, schematic=True)

    # Row 1: Stage eval -> RMS error -> Decision E <= 1?
    _draw_box(ax, 24, 292, 180, 74, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, pad=2)
    ax.text(114, 329, "Stufen $k_1\\dots k_s$\nmit Schritt $h$", fontsize=16.0, color=NAVY, ha="center", va="center")

    _draw_box(ax, 248, 292, 210, 74, fc=LIGHT_BG, ec=INK, lw=2.4, pad=2)
    ax.text(353, 329, "Skalierte RMS-Norm\n$E = \\|\\delta / \\mathrm{sc}\\|_{\\mathrm{RMS}}$", fontsize=16.0, color=NAVY, ha="center", va="center")

    _draw_box(ax, 502, 292, 160, 74, fc=LIGHT_AMBER, ec=AMBER, lw=2.6, pad=2)
    ax.text(582, 329, "Pr\u00fcfung:\n$E \\leq 1$?", fontsize=16.5, fontweight="bold", color=NAVY, ha="center", va="center")

    _draw_arrow(ax, (206, 329), (244, 329), color=INK, lw=2.4)
    _draw_arrow(ax, (460, 329), (498, 329), color=INK, lw=2.4)

    # Accept branch (right & lower-left)
    _draw_box(ax, 706, 276, 192, 102, fc=LIGHT_GREEN, ec=GREEN, lw=2.6, pad=2)
    ax.text(802, 327, "AKZEPTIERT\n$t_{n+1} = t_n + h$\n$y_{n+1},\\ k_{\\mathrm{FSAL}} = k_s$", fontsize=16.0, color=DARK_GREEN, ha="center", va="center")
    _draw_arrow(ax, (664, 329), (702, 329), color=GREEN, lw=2.6)
    ax.text(683, 344, "Ja", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="bottom")

    _draw_box(ax, 560, 120, 336, 92, fc=LIGHT_GREEN, ec=GREEN, lw=2.2, pad=2)
    ax.text(728, 166, "Dichte Ausgabe & PI-Update:\n$h_{\\mathrm{neu}} = h\\cdot\\mathrm{clip}(\\eta\\,E^{-\\alpha/q} E_{\\mathrm{prev}}^{\\beta/q})$,\n$E_{\\mathrm{prev}} \\leftarrow \\max(E, 10^{-14})$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax, (802, 272), (802, 216), color=GREEN, lw=2.4)

    # Reject branch (down-left)
    _draw_box(ax, 198, 120, 304, 92, fc=LIGHT_ORANGE, ec=ORANGE, lw=2.6, pad=2)
    ax.text(350, 166, "ABGELEHNT (kein Commit!)\n$t_n, y_n, E_{\\mathrm{prev}}$ unver\u00e4ndert,\n$h_{\\mathrm{neu}} = h\\cdot\\max(f_{\\min}, \\eta\\,E^{-1/q})$", fontsize=16.0, color=DARK_ORANGE, ha="center", va="center")
    _draw_arrow(ax, (544, 288), (420, 216), color=ORANGE, lw=2.6)
    ax.text(460, 256, "Nein", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="right", va="bottom")

    # Loop back arrow to Stage eval
    _draw_arrow(ax, (194, 178), (146, 288), color=ORANGE, lw=2.4, rad=-0.12)
    ax.text(70, 224, "Wiederholen\nmit $h_{\\mathrm{neu}}$", fontsize=16.0, color=DARK_ORANGE, ha="center", va="center")

    # Bottom invariant strip
    ax.text(456, 38, "Wichtig: Nach Ablehnung startet der I-R\u00fcckzug ohne FSAL-Weiterschaltung und ohne \u00dcberschreiben von $E_{\\mathrm{prev}}$.",
            fontsize=16.0, color=INK, ha="center", va="center")

    meta = V11FigureMeta(
        figure_id="fig_I_06b_pi_accept_reject_v11",
        figure_type="Algorithm execution diagrams",
        concept="Adaptive RK step acceptance/rejection decision path, FSAL commit, and PI step-size controller",
        didactic_purpose="Restore k2_pruefpfad.svg showing exact state/PI-memory separation between accepted and rejected trial steps.",
        data_provenance="Algorithm alg:I_6_adaptive_rk and eq:I_6_pi_controller",
        related_equation="eq:I_6_scale; eq:I_6_rms; eq:I_6_i_controller; eq:I_6_pi_controller",
        related_example="bsp:I_6_bs32_hand; alg:I_6_adaptive_rk",
        book_location="Band I, Kap. I.6 (ch06_rk_adaptiv.tex)",
        finding_ids=("M8-B1B-003",),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/k2_pruefpfad.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 10. fig_I_06c_hermite_overshoot_v11 (960x480)
# ---------------------------------------------------------------------------
def build_v11_06c() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 480
    fig = _new_canvas(w_u, h_u)

    th = np.linspace(0.0, 1.0, 200)
    h00 = (1.0 + 2.0 * th) * (1.0 - th) ** 2
    h10 = th * (1.0 - th) ** 2
    h01 = th**2 * (3.0 - 2.0 * th)
    h11 = th**2 * (th - 1.0)

    # Panel A: Cubic Hermite basis functions
    _panel_header(fig, "A", "Kubische Hermite-Basisfunktionen", 26, 438, w_u, h_u)
    ax_a = _add_rect_ax(fig, 96, 152, 350, 268, w_u, h_u, schematic=False)
    ax_a.plot(th, h00, color=BLUE, lw=2.6, label="$H_{00}$")
    ax_a.plot(th, h10, "--", color=GREEN, lw=2.6, label="$H_{10}$")
    ax_a.plot(th, h01, "-.", color=ORANGE, lw=2.6, label="$H_{01}$")
    ax_a.plot(th, h11, ":", color=PURPLE, lw=2.8, label="$H_{11}$")
    ax_a.axhline(0.0, color=SLATE, lw=1.2, alpha=0.6)
    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(-0.22, 1.08)
    ax_a.set_xlabel("$\\theta = (t-t_n)/h$", fontsize=16.0)
    ax_a.set_ylabel("$H_{ij}(\\theta)$", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=4, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.2)

    # Panel B: Non-monotonic overshoot computed from polynomial p(theta)
    _panel_header(fig, "B", "Nichtmonotonie trotz steigender R\u00e4nder", 500, 438, w_u, h_u)
    ax_b = _add_rect_ax(fig, 574, 152, 356, 268, w_u, h_u, schematic=False)
    # p(theta) = 4 theta - 9 theta^2 + 6 theta^3 (ch06:285), extrema at theta = 1/3, 2/3
    p_val = 4.0 * th - 9.0 * th**2 + 6.0 * th**3
    # Extrema from derivative 18 theta^2 - 18 theta + 4 = 0
    th_ext = np.roots([18.0, -18.0, 4.0])
    th_ext.sort()
    p_ext = 4.0 * th_ext - 9.0 * th_ext**2 + 6.0 * th_ext**3
    ax_b.plot(th, p_val, color=ORANGE, lw=2.8, label="$p(\\theta)$")
    ax_b.plot([0.0, 1.0], [0.0, 1.0], "--", color=SLATE, lw=2.0, label="Sehne")
    ax_b.scatter([0.0, th_ext[0], th_ext[1], 1.0], [0.0, p_ext[0], p_ext[1], 1.0], color=[INK, BLUE, GREEN, INK], s=75, zorder=6)
    ax_b.text(th_ext[0], p_ext[0] + 0.08, "Max ($\\frac{1}{3},\\frac{5}{9}$)", fontsize=16.0, color=DARK_BLUE, ha="center", va="bottom", url="ignore_data_check")
    ax_b.text(th_ext[1] + 0.04, p_ext[1] - 0.14, "Min ($\\frac{2}{3},\\frac{4}{9}$)", fontsize=16.0, color=DARK_GREEN, ha="center", va="top", url="ignore_data_check")
    ax_b.set_xlim(-0.04, 1.04)
    ax_b.set_ylim(-0.08, 1.08)
    ax_b.set_xlabel("$\\theta$", fontsize=16.0)
    ax_b.set_ylabel("$p(\\theta)$", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=2, fontsize=16.0, frameon=False)

    meta = V11FigureMeta(
        figure_id="fig_I_06c_hermite_overshoot_v11",
        figure_type="Typical misconception illustrations",
        concept="Cubic Hermite basis polynomials and non-monotonic interior overshoot",
        didactic_purpose="Demonstrate why dense output cubic Hermite interpolation can dip or overshoot between monotone step endpoints.",
        data_provenance="Analytic Hermite basis & computed polynomial roots eq:I_6_hermite (ch06:285)",
        related_equation="eq:I_6_hermite",
        related_example="ch06:285; ex:I_6_4",
        book_location="Band I, Kap. I.6 (ch06_rk_adaptiv.tex)",
        finding_ids=("M8-B1B-003",),
        legacy_svg_paths=(),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 11. fig_I_07_newton_radau_bdf_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_07() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: Full Newton tangent vs Frozen-Jacobian chord on G(Y) = 0
    _panel_header(fig, "A", "Newton vs. vereinfachtes Newton", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 90, 444, 362, 162, w_u, h_u, schematic=False)
    yv = np.linspace(0.2, 2.2, 160)
    gv = yv**2 - 1.0
    ax_a.plot(yv, gv, color=INK, lw=2.6, label="$G(Y)$")
    ax_a.axhline(0.0, color=SLATE, lw=1.2, alpha=0.6)
    # Start Y0 = 2.0, G(2)=3, G'(2)=4 -> full Newton Y1 = 1.25; chord with fixed slope M0=4 at Y1:
    ax_a.plot([1.25, 2.0], [0.0, 3.0], "--", color=BLUE, lw=2.4, label="Tangente")
    ax_a.plot([1.25, 1.25], [0.0, 0.5625], ":", color=SLATE, lw=1.8)
    # Next full Newton at 1.25: slope 2.5 -> Y2 = 1.025 vs frozen slope 4 -> 1.109
    ax_a.plot([1.025, 1.25], [0.0, 0.5625], "-", color=GREEN, lw=2.4, label="$M_1$")
    ax_a.plot([1.109, 1.25], [0.0, 0.5625], "-.", color=ORANGE, lw=2.4, label="Fest $M_0$")
    ax_a.scatter([2.0, 1.25, 1.0], [3.0, 0.5625, 0.0], color=[INK, BLUE, GREEN], s=55, zorder=6)
    ax_a.set_xlim(0.75, 2.15)
    ax_a.set_ylim(-0.4, 3.4)
    ax_a.set_xlabel("$Y$", fontsize=16.0)
    ax_a.set_ylabel("$G(Y)$", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.35), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.2)

    # Panel B: Radau IIA 3-stage collocation polynomial on y'=-10y (z=-10, ch07:230) (k3_kollokation.svg)
    _panel_header(fig, "B", "Radau IIA: Kollokation ($z=-10$)", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 566, 444, 366, 162, w_u, h_u, schematic=False)
    r6 = math.sqrt(6.0)
    c_nodes = np.array([(4.0 - r6) / 10.0, (4.0 + r6) / 10.0, 1.0])
    A_rad = np.array([
        [(88.0 - 7.0 * r6) / 360.0, (296.0 - 169.0 * r6) / 1800.0, (-2.0 + 3.0 * r6) / 225.0],
        [(296.0 + 169.0 * r6) / 1800.0, (88.0 + 7.0 * r6) / 360.0, (-2.0 - 3.0 * r6) / 225.0],
        [(16.0 - r6) / 36.0, (16.0 + r6) / 36.0, 1.0 / 9.0],
    ])
    z_rad = -10.0
    Y_stages = np.linalg.solve(np.eye(3) - z_rad * A_rad, np.ones(3))
    poly_coef = np.polyfit(np.concatenate(([0.0], c_nodes)), np.concatenate(([1.0], Y_stages)), 3)
    th_r = np.linspace(0.0, 1.0, 150)
    ax_b.plot(th_r, np.exp(z_rad * th_r), color=INK, lw=2.4, label="Exakt")
    ax_b.plot(th_r, np.polyval(poly_coef, th_r), "--", color=ORANGE, lw=2.6, label="$p(\\theta)$")
    ax_b.axhline(0.0, color=SLATE, lw=1.2, alpha=0.6)
    ax_b.scatter(c_nodes, Y_stages, color=BLUE, s=65, zorder=6, label="$c_{1,2,3}$")
    ax_b.set_xlim(-0.04, 1.04)
    ax_b.set_ylim(-0.18, 1.08)
    ax_b.set_xlabel("$\\theta \\in [0, 1]$", fontsize=16.0)
    ax_b.set_ylabel("$p(\\theta)$", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.35), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.1)

    # Panel C: BDF A(alpha) sectors & stiff real vs oscillatory modes (k3_moden.svg)
    _panel_header(fig, "C", "BDF-$A(\\alpha)$-Sektoren & Moden", 24, 278, w_u, h_u)
    ax_c = _add_rect_ax(fig, 90, 98, 362, 168, w_u, h_u, schematic=False)
    for alpha_deg, col, lbl in ((86.03, SKY, "BDF3"), (73.35, BLUE, "BDF4"), (51.84, ORANGE, "BDF5")):
        rad = math.radians(alpha_deg)
        xs_w = [-3.2, 0.0, -3.2]
        ys_w = [3.2 * math.tan(rad), 0.0, -3.2 * math.tan(rad)]
        ax_c.plot(xs_w, ys_w, color=col, lw=2.4, label=lbl)
    ax_c.axvline(0.0, color=INK, lw=1.8)
    ax_c.axhline(0.0, color=SLATE, lw=1.2, alpha=0.6)
    ax_c.scatter([-2.6, -0.35, -0.35], [0.0, 2.2, -2.2], color=[DARK_GREEN, DARK_PURPLE, DARK_PURPLE], s=70, zorder=6)
    ax_c.text(-2.6, 0.50, "steif\nreell", fontsize=16.5, fontweight="bold", color=DARK_GREEN, ha="center", va="bottom",
              bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2, "alpha": 0.85}, url="ignore_data_check")
    ax_c.text(-1.38, 2.70, "oszill.", fontsize=16.5, fontweight="bold", color=DARK_PURPLE, ha="center", va="center",
              bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2, "alpha": 0.85}, url="ignore_data_check")
    ax_c.annotate("", xy=(-0.47, 2.22), xytext=(-1.02, 2.64), arrowprops={"arrowstyle": "->", "color": DARK_PURPLE, "lw": 2.0})
    ax_c.set_xlim(-3.4, 0.6)
    ax_c.set_ylim(-3.2, 3.2)
    ax_c.set_xlabel("$\\mathrm{Re}(z)$", fontsize=16.0)
    ax_c.set_ylabel("$\\mathrm{Im}(z)$", fontsize=16.0)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.1)

    # Panel D: z = -100 Trapezoidal (A-stable oscillation) vs Backward Euler (L-stable decay) (k3_stabilitaet.svg)
    _panel_header(fig, "D", "A- vs. L-stabil bei $z = -100$", 494, 278, w_u, h_u)
    ax_d = _add_rect_ax(fig, 566, 98, 366, 168, w_u, h_u, schematic=False)
    ns = np.arange(0, 7)
    z_stiff = -100.0
    y_trap = ((1.0 + 0.5 * z_stiff) / (1.0 - 0.5 * z_stiff)) ** ns
    y_be = (1.0 / (1.0 - z_stiff)) ** ns
    ax_d.plot(ns, y_trap, "o--", color=ORANGE, lw=2.4, ms=6.0, label="Trapez")
    ax_d.plot(ns, y_be, "s-", color=GREEN, lw=2.6, ms=6.0, label="Impl. Euler")
    ax_d.axhline(0.0, color=SLATE, lw=1.2, alpha=0.6)
    ax_d.set_xlim(-0.2, 6.2)
    ax_d.set_ylim(-1.15, 1.15)
    ax_d.set_xlabel("Schritt $n$", fontsize=16.0)
    ax_d.set_ylabel("$y_n$", fontsize=16.0)
    ax_d.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.8, handlelength=1.4)

    meta = V11FigureMeta(
        figure_id="fig_I_07_newton_radau_bdf_v11",
        figure_type="Method-comparison illustrations",
        concept="Full vs frozen Newton, Radau IIA collocation polynomial, BDF A(alpha) sectors, and A- vs L-stability at z=-100",
        didactic_purpose="Explain implicit solver mechanics and why L-stability prevents sign oscillations on stiff eigenvalues.",
        data_provenance="Analytic Newton/BDF formulas and exact Radau IIA collocation solve on z=-10 (ch07:230)",
        related_equation="eq:I_7_newton; eq:I_7_radau_nodes; eq:I_7_radau_R; eq:I_7_bdf",
        related_example="ch07:230 sensor d'=-1000d; tab:I_7_bdf",
        book_location="Band I, Kap. I.7 (ch07_stabilitaet_steifheit_implizit.tex)",
        finding_ids=("M8-B1B-004",),
        legacy_svg_paths=(
            "docs/lehrbuch/abbildungen/stabilitaet.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/k3_stabilitaet.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/k3_kollokation.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/k3_moden.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 12. fig_I_07b_c05_boundary_layer_v11 (960x480)
# ---------------------------------------------------------------------------
def build_v11_07b() -> tuple[V11FigureMeta, dict[str, Any]]:
    from argesim_benchmarks.models.c05_two_state import (
        C05_C1,
        C05_INITIAL_STATE,
        C05_MODE_1,
        c05_exact_step,
    )

    w_u, h_u = 960, 480
    fig = _new_canvas(w_u, h_u)

    # Panel A: C05 sub-microsecond initial boundary layer (k3_c05 / schaltmodell / studie_c05)
    _panel_header(fig, "A", "C05: $\\mu\\mathrm{s}$-Grenzschicht ($\\tau=0{,}37\\,\\mu\\mathrm{s}$)", 26, 438, w_u, h_u)
    ax_a = _add_rect_ax(fig, 96, 158, 350, 262, w_u, h_u, schematic=False)
    t_us = np.linspace(0.0, 2.5, 220)
    y1_fast = [
        c05_exact_step(C05_INITIAL_STATE, float(tu) * 1e-6, C05_MODE_1)[0]
        for tu in t_us
    ]
    tau_us = 1e6 / C05_C1
    ax_a.plot(t_us, y1_fast, color=BLUE, lw=2.8, label="$y_1(t)$")
    ax_a.axvline(tau_us, color=GREEN, ls="--", lw=2.2, label=f"$\\tau={tau_us:.2f}\\,\\mu\\mathrm{{s}}$".replace(".", "{,}"))
    ax_a.axvline(2.0 * tau_us, color=ORANGE, ls=":", lw=2.4, label=f"$2\\tau={2*tau_us:.2f}\\,\\mu\\mathrm{{s}}$".replace(".", "{,}"))
    ax_a.set_xlim(0.0, 2.5)
    ax_a.set_ylim(0.4, 4.5)
    ax_a.yaxis.get_major_formatter().set_useOffset(False)
    ax_a.set_xlabel("Zeit $t$ [$\\mu\\mathrm{s}$]", fontsize=16.0)
    ax_a.set_ylabel("$y_1(t)$ [-]", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.2)

    # Panel B: Two-mode chemical reaction sum/difference decoupling (steifigkeit.svg, eq:I_2_reaktion_summe)
    _panel_header(fig, "B", "Moden $s, d$ ($h=3$ ms)", 502, 438, w_u, h_u)
    ax_b = _add_rect_ax(fig, 578, 158, 352, 262, w_u, h_u, schematic=False)
    # gamma = 1 s^-1, k = 499.5 s^-1 -> lam_slow = -1, lam_fast = -1000
    t_ms = np.linspace(0.0, 18.0, 180)
    s_ex = np.exp(-1.0 * (t_ms * 1e-3))
    d_ex = np.exp(-1000.0 * (t_ms * 1e-3))
    # Explicit Euler h = 3 ms -> 1 + h*(-1000) = -2 (unstable!) vs Implicit Euler -> 1/4
    n_s = np.arange(0, 7)
    t_steps_ms = n_s * 3.0
    d_eu = (-2.0) ** n_s
    d_ie = (0.25) ** n_s
    ax_b.plot(t_ms, s_ex, color=BLUE, lw=2.6, label="$s(t)/s_0$")
    ax_b.plot(t_ms, d_ex, color=INK, lw=2.2, ls="--", label="$d(t)/d_0$")
    ax_b.plot(t_steps_ms[:4], d_eu[:4], "^:", color=ORANGE, lw=2.2, ms=6.0, label="Expl. Euler")
    ax_b.plot(t_steps_ms, d_ie, "s-", color=GREEN, lw=2.2, ms=5.5, label="Impl. Euler")
    ax_b.set_xlim(0.0, 18.0)
    ax_b.set_ylim(-8.8, 4.8)
    ax_b.set_yticks([-8.0, -4.0, 0.0, 4.0])
    ax_b.set_xlabel("Zeit $t$ [ms]", fontsize=16.0)
    ax_b.set_ylabel("Normierte Mode [-]", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.2)

    meta = V11FigureMeta(
        figure_id="fig_I_07b_c05_boundary_layer_v11",
        figure_type="Scientific result plots",
        concept="ARGESIM C05 sub-microsecond relaxation layer and fast/slow reaction mode stiffness",
        didactic_purpose="Restore k3_c05/schaltmodell/studie_c05 microsecond zoom and steifigkeit.svg two-mode decoupling.",
        data_provenance="Exact C05 mode-1 solution c05_exact_step + analytic 2-mode system eq:I_2_reaktion_summe",
        related_equation="eq:I_2_reaktion_summe; eq:I_2_reaktion_diff",
        related_example="ARGESIM C05; LB-03",
        book_location="Band I, Kap. I.7 (ch07_stabilitaet_steifheit_implizit.tex)",
        finding_ids=("M8-B1B-004",),
        legacy_svg_paths=(
            "docs/lehrbuch/gesamtausgabe/abbildungen/k3_c05.svg",
            "docs/lehrbuch/abbildungen/schaltmodell.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/studie_c05.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/steifigkeit.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 13. fig_I_08_rattle_projection_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_08() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: RC-DAE algebraic constraint manifold u + Ri = U_s (ladekreis + nebenbedingung)
    _panel_header(fig, "A", "RC-DAE: Mannigfaltigkeit $u + Ri = U_{\\mathrm{s}}$", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 86, 424, 366, 182, w_u, h_u, schematic=False)
    us = np.linspace(0.0, 6.2, 100)
    # U_s = 6 V, R = 3 kOhm -> i [mA] = (6 - u) / 3
    ax_a.plot(us, (6.0 - us) / 3.0, color=BLUE, lw=2.8, label="$u+Ri=6$ V")
    ax_a.scatter([0.0, 3.0, 6.0], [2.0, 1.0, 0.0], color=GREEN, s=65, zorder=6, label="Konsistent")
    ax_a.scatter([3.0], [2.0], color=ORANGE, marker="X", s=110, zorder=6, label="Inkons.")
    _draw_arrow(ax_a, (3.0, 1.92), (3.0, 1.08), color=ORANGE, lw=2.2, ls="--")
    ax_a.set_xlim(-0.3, 6.4)
    ax_a.set_ylim(-0.2, 2.35)
    ax_a.set_xlabel("Spannung $u$ [V]", fontsize=16.0)
    ax_a.set_ylabel("Strom $i$ [mA]", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.5, handlelength=1.0)

    # Panel B: Cartesian pendulum FBD (eq:I_8_pendulum)
    _panel_header(fig, "B", "Kartesisches Pendel ($\\mathbf{q}=(x,y)^\\top$)", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 494, 366, 442, 242, w_u, h_u, schematic=True)
    piv = (156.0, 206.0)
    ang = math.radians(32.0)
    rl = 148.0
    bob = (piv[0] + rl * math.sin(ang), piv[1] - rl * math.cos(ang))
    ax_b.plot([96, 216], [210, 210], color=INK, lw=2.8)
    ax_b.plot([piv[0], bob[0]], [piv[1], bob[1]], color=INK, lw=2.8)
    ax_b.add_patch(Arc(piv, 296, 296, angle=0, theta1=220, theta2=320, color=GRID, lw=2.0, ls="--"))
    ax_b.add_patch(Circle(bob, 16, facecolor=LIGHT_BLUE, edgecolor=BLUE, lw=2.4, zorder=5))
    ax_b.text(bob[0], bob[1], "$m$", fontsize=16.0, fontweight="bold", color=NAVY, ha="center", va="center", zorder=6)
    _draw_arrow(ax_b, bob, (bob[0], bob[1] - 60), color=ORANGE, lw=2.4)
    ax_b.text(bob[0] + 10, bob[1] - 50, "$(0,-mg)^\\top$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="center")
    ux, uy = -math.sin(ang), math.cos(ang)
    _draw_arrow(ax_b, bob, (bob[0] + 64 * ux, bob[1] + 64 * uy), color=GREEN, lw=2.6)
    ax_b.text(bob[0] + 66 * ux - 10, bob[1] + 66 * uy, "$-\\lambda\\mathbf{q}$", fontsize=16.0, color=DARK_GREEN, ha="right", va="bottom")
    ax_b.text(348, 174, "$g(\\mathbf{q})=\\frac{1}{2}(\\|\\mathbf{q}\\|^2-\\ell^2)=0$\n$m\\ddot{\\mathbf{q}}=m\\mathbf{g}-\\lambda\\mathbf{q}$",
              fontsize=16.0, color=NAVY, ha="center", va="center",
              bbox={"boxstyle": "round,pad=0.3", "facecolor": LIGHT_BG, "edgecolor": GRID, "lw": 1.4})

    # Panel C: LB-05 Crane DAE (bottom-left)
    _panel_header(fig, "C", "LB-05 Seil-DAE (Index $3$)", 24, 298, w_u, h_u)
    ax_c = _add_rect_ax(fig, 24, 26, 442, 262, w_u, h_u, schematic=True)
    ax_c.plot([28, 412], [218, 218], color=SLATE, lw=2.8)
    _draw_box(ax_c, 92, 198, 70, 34, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, pad=0)
    ax_c.text(127, 215, "$x_c$", fontsize=16.0, fontweight="bold", color=NAVY, ha="center", va="center")
    _draw_arrow(ax_c, (164, 203), (222, 203), color=ORANGE, lw=2.2)
    ax_c.text(228, 202, "$f_c$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="center")
    lx, ly = 216.0, 96.0
    ax_c.plot([127, lx], [198, ly], color=INK, lw=2.8)
    ax_c.add_patch(Circle((lx, ly), 15, facecolor=LIGHT_GREEN, edgecolor=GREEN, lw=2.4, zorder=5))
    ax_c.text(lx, ly, "$m_l$", fontsize=16.0, color=NAVY, ha="center", va="center", zorder=6)
    _draw_arrow(ax_c, (lx, ly), (127 + 0.42 * (lx - 127), 198 + 0.42 * (ly - 198)), color=GREEN, lw=2.4)
    ax_c.text(204, 152, "$-\\lambda\\,(x_l-x_c, y_l)^\\top$", fontsize=16.5, color=DARK_GREEN, ha="left", va="center")
    ax_c.text(221, 34, "$\\frac{1}{2}((x_l-x_c)^2+y_l^2-r^2)=0$", fontsize=16.0, color=NAVY, ha="center", va="center")

    # Panel D: RATTLE two-step circle & tangent velocity projection q^T v = 0 (t1_dae.svg)
    _panel_header(fig, "D", "RATTLE: Kreis- & Tangentialprojektion", 494, 298, w_u, h_u)
    ax_d = _add_rect_ax(fig, 494, 26, 442, 262, w_u, h_u, schematic=True)
    # Circle arc centered at (170, 260) radius 190
    cx, cy, rad = 170.0, 264.0, 186.0
    th_c = np.linspace(math.radians(-115), math.radians(-38), 160)
    ax_d.plot(cx + rad * np.cos(th_c), cy + rad * np.sin(th_c), color=INK, lw=2.6)
    # Point q_n and unconstrained q_* outside circle, projected radially to q_{n+1}
    a0 = math.radians(-85)
    n0x, n0y = math.cos(a0), math.sin(a0)
    t0x, t0y = -n0y, n0x
    q0 = (cx + rad * n0x, cy + rad * n0y)
    b_len = 104.0
    qstar = (q0[0] + b_len * t0x + 8.0 * n0x, q0[1] + b_len * t0y + 8.0 * n0y)
    alpha_r = math.sqrt(rad ** 2 - b_len ** 2)
    q1 = (cx + b_len * t0x + alpha_r * n0x, cy + b_len * t0y + alpha_r * n0y)
    ang_star = math.atan2(q1[1] - cy, q1[0] - cx)
    ax_d.plot([q0[0], qstar[0]], [q0[1], qstar[1]], "--", color=ORANGE, lw=2.4)
    _draw_arrow(ax_d, qstar, q1, color=BLUE, lw=2.6)
    # Tangent velocity vector at q1 perpendicular to radial vector
    tx, ty = -math.sin(ang_star), math.cos(ang_star)
    _draw_arrow(ax_d, q1, (q1[0] + 68 * tx, q1[1] + 68 * ty), color=GREEN, lw=2.6)
    ax_d.scatter([q0[0], qstar[0], q1[0]], [q0[1], qstar[1], q1[1]], color=[INK, ORANGE, BLUE], s=60, zorder=6)
    ax_d.text(q0[0] - 12, q0[1] - 18, "$\\mathbf{q}_n$", fontsize=16.0, color=INK, ha="right", va="top")
    ax_d.text(qstar[0] + 10, qstar[1] - 6, "$\\mathbf{a}_*$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="top")
    ax_d.text(q1[0] - 20, q1[1] + 20, "$\\mathbf{q}_{n+1}$", fontsize=16.0, color=DARK_BLUE, ha="right", va="bottom")
    ax_d.text(q1[0] + 72 * tx - 2, q1[1] + 72 * ty - 14, "$\\mathbf{q}_{n+1}^\\top\\mathbf{v}_{n+1}=0$", fontsize=16.5, color=DARK_GREEN, ha="left", va="top")

    meta = V11FigureMeta(
        figure_id="fig_I_08_rattle_projection_v11",
        figure_type="Geometrical mathematical constructions",
        concept="RC-DAE constraint manifold, Cartesian pendulum and LB-05 crane FBDs, and RATTLE manifold/tangent projection",
        didactic_purpose="Restore ladekreis/nebenbedingung/t1_dae intuition and connect physical FBDs to symplectic RATTLE projection.",
        data_provenance="Analytic DAE geometry eq:I_8_rc_dae, eq:I_8_pendulum, eq:I_8_c13_dae, eq:I_8_rattle_q..v",
        related_equation="eq:I_8_rc_dae; eq:I_8_pendulum; eq:I_8_c13_dae; eq:I_8_rattle_q; eq:I_8_rattle_v",
        related_example="LB-02; LB-04; LB-05",
        book_location="Band I, Kap. I.8 (ch08_dae_zwangsbedingungen.tex)",
        finding_ids=("M8-B1B-005",),
        legacy_svg_paths=(
            "docs/lehrbuch/abbildungen/ladekreis.svg",
            "docs/lehrbuch/abbildungen/nebenbedingung.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/t1_dae.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 14. fig_I_09_hybrid_saltation_filippov_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_09() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: Hybrid automaton state graph (top-left)
    _panel_header(fig, "A", "Hybrider Automat: Modus, Guard & Reset", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 24, 366, 438, 244, w_u, h_u, schematic=True)
    _draw_box(ax_a, 14, 96, 170, 86, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, pad=2)
    ax_a.text(99, 139, "Modus $\\sigma$\n$\\mathrm{d}\\mathbf{x}/\\mathrm{d}t = \\mathbf{f}_\\sigma(\\mathbf{x})$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_a, 254, 96, 170, 86, fc=LIGHT_GREEN, ec=GREEN, lw=2.4, pad=2)
    ax_a.text(339, 139, "Modus $\\sigma'$\n$\\mathrm{d}\\mathbf{x}/\\mathrm{d}t = \\mathbf{f}_{\\sigma'}(\\mathbf{x})$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax_a, (188, 156), (250, 156), color=ORANGE, lw=2.4, rad=-0.25)
    ax_a.text(219, 212, "Guard $g=0$\n$\\mathbf{x}^+=\\mathbf{R}(\\mathbf{x}^-)$", fontsize=16.0, color=DARK_ORANGE, ha="center", va="center")
    _draw_arrow(ax_a, (250, 118), (188, 118), color=SLATE, lw=2.0, ls="--", rad=-0.25)
    ax_a.text(219, 44, "R\u00fcck\u00fcbergang $g'=0$", fontsize=16.0, color=INK, ha="center", va="center")

    # Panel B: Double-crossing, grazing & lift-off pitfalls (top-right) (rueckkehr / studie_ball)
    _panel_header(fig, "B", "Wurzel-Fallen: Kreuzung/Streifen", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 566, 424, 364, 182, w_u, h_u, schematic=False)
    ts = np.linspace(0.0, 1.0, 160)
    g_dbl = 0.35 - 1.8 * (ts - 0.5) ** 2
    g_grz = 0.45 * (ts - 0.5) ** 2
    g_rst = np.where(ts < 0.72, 2.2 * ts * (0.72 - ts), -0.8 * (ts - 0.72))
    r_dbl = math.sqrt(0.35 / 1.8)
    ax_b.plot(ts, g_dbl, color=ORANGE, lw=2.4, label="Doppelkreuzung")
    ax_b.plot(ts, g_grz, "--", color=BLUE, lw=2.4, label="Doppelwurzel")
    ax_b.plot(ts, g_rst, "-.", color=GREEN, lw=2.4, label="Lift-off")
    ax_b.scatter([0.5 - r_dbl, 0.5 + r_dbl], [0.0, 0.0], color=ORANGE, s=55, zorder=6)
    ax_b.scatter([0.5], [0.0], facecolor="white", edgecolor=BLUE, lw=2.2, s=65, zorder=7)
    ax_b.axhline(0.0, color=INK, lw=1.6)
    ax_b.set_xlim(0.0, 1.0)
    ax_b.set_ylim(-0.32, 0.50)
    ax_b.set_xlabel("$\\theta \\in [0, 1]$", fontsize=16.0)
    ax_b.set_ylabel("$g(\\theta)$", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.48, -0.32), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.4, handlelength=1.0)

    # Panel C: Saltation matrix trajectory shift geometry (bottom-left) (k5_saltation.svg)
    _panel_header(fig, "C", "Saltationsmatrix $\\mathbf{S}$: Zeitversatz $\\delta\\tau$", 24, 290, w_u, h_u)
    ax_c = _add_rect_ax(fig, 24, 24, 438, 256, w_u, h_u, schematic=True)
    # Horizontal guard surface g(x)=0 at y=126 and vertical time slice t_* at x=210
    ax_c.plot([28, 412], [126, 126], color=ORANGE, lw=2.4, ls="--")
    ax_c.text(32, 116, "$g(x)=0$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="top")
    ax_c.plot([210, 210], [34, 232], color=SLATE, lw=1.6, ls=":")
    ax_c.text(210, 20, "$t_*$", fontsize=16.0, color=INK, ha="center", va="bottom")
    # Nominal trajectory: descends to (210, 126) with slope f^-, resets/kinks upward with slope f^+
    ax_c.plot([36, 210], [186, 126], color=INK, lw=2.8)
    ax_c.plot([210, 396], [126, 206], color=INK, lw=2.8)
    # Perturbed trajectory: hits g=0 later at t_* + delta_tau (x=274, y=126)
    ax_c.plot([36, 274], [218, 126], color=BLUE, lw=2.6)
    ax_c.plot([274, 396], [126, 178], color=BLUE, lw=2.6)
    _draw_arrow(ax_c, (210, 126), (210, 151), color=GREEN, lw=2.6)
    ax_c.text(196, 178, "$\\delta\\mathbf{x}^-$", fontsize=16.5, fontweight="bold", color=DARK_GREEN, ha="right", va="bottom")
    _draw_arrow(ax_c, (274, 154), (274, 126), color="#9F1239", lw=2.6)
    ax_c.text(286, 110, "$\\delta\\mathbf{x}^+=\\mathbf{S}\\delta\\mathbf{x}^-$", fontsize=16.5, fontweight="bold", color="#9F1239", ha="left", va="top")
    ax_c.text(324, 52, "$\\delta\\tau = -\\frac{\\mathbf{n}^\\top \\delta\\mathbf{x}^-}{\\mathbf{n}^\\top \\mathbf{f}^-}$", fontsize=16.0, color=NAVY, ha="center", va="center")

    # Panel D: Attracting Filippov sliding mode (bottom-right) (k5_gleiten.svg)
    _panel_header(fig, "D", "Filippov-Gleiten ($\\mathbf{n}^\\top\\mathbf{f}^- > 0,\\ \\mathbf{n}^\\top\\mathbf{f}^+ < 0$)", 494, 290, w_u, h_u, fontsize=16.0)
    ax_d = _add_rect_ax(fig, 494, 24, 442, 256, w_u, h_u, schematic=True)
    # Switching surface y = 128
    ax_d.plot([34, 408], [128, 128], color=INK, lw=3.0)
    ax_d.text(398, 106, "$\\Sigma: g=0$", fontsize=16.0, color=INK, ha="right", va="top")
    pt = (164.0, 128.0)
    # f^+ pointing down-right from upper side toward surface
    _draw_arrow(ax_d, pt, (254.0, 62.0), color=ORANGE, lw=2.6)
    ax_d.text(258.0, 56.0, "$\\mathbf{f}^+$", fontsize=16.5, color=DARK_ORANGE, ha="left", va="top")
    # f^- pointing up-right from lower side toward surface
    _draw_arrow(ax_d, pt, (292.0, 208.0), color=BLUE, lw=2.6)
    ax_d.text(296.0, 212.0, "$\\mathbf{f}^-$", fontsize=16.5, color=DARK_BLUE, ha="left", va="bottom")
    # Convex hull dashed segment & resultant sliding vector f_F along Sigma
    ax_d.plot([254.0, 292.0], [62.0, 208.0], ":", color=SLATE, lw=2.0)
    _draw_arrow(ax_d, pt, (271.0, 128.0), color=GREEN, lw=3.2)
    ax_d.text(278.0, 146.0, "$\\mathbf{f}_{\\mathrm{F}}$", fontsize=17.0, fontweight="bold", color=DARK_GREEN, ha="left", va="bottom")
    ax_d.text(102, 204, "anziehendes\nGleiten", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="center")

    meta = V11FigureMeta(
        figure_id="fig_I_09_hybrid_saltation_filippov_v11",
        figure_type="Geometrical mathematical constructions",
        concept="Hybrid automaton, root-isolation edge cases, Saltation trajectory shift, and attracting Filippov sliding",
        didactic_purpose="Restore k5_saltation, k5_gleiten, rueckkehr/studie_ball and provide hybrid automaton geometry for Chapter I.9.",
        data_provenance="Analytic guard functions, eq:I_9_saltation, and Filippov convex combination eq:I_9_filippov",
        related_equation="eq:I_9_c07_jump; eq:I_9_saltation; eq:I_9_filippov",
        related_example="ARGESIM C05; ARGESIM C07; bouncing ball",
        book_location="Band I, Kap. I.9 (ch09_hybride_systeme.tex)",
        finding_ids=("M8-B1B-006",),
        legacy_svg_paths=(
            "docs/lehrbuch/gesamtausgabe/abbildungen/k5_saltation.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/k5_gleiten.svg",
            "docs/lehrbuch/abbildungen/rueckkehr.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/studie_ball.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 15. fig_I_10_mol_fvm_fem_cfl_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_10() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: MOL 3-point stencil & CFL characteristic cone (waerme + k7_cfl)
    _panel_header(fig, "A", "MOL-Stern & CFL-Abh\u00e4ngigkeitskegel", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 24, 366, 440, 244, w_u, h_u, schematic=True)
    # Upwind dependence triangle (j-1,n) -- (j,n) -> (j,n+1)
    tri_ok = Polygon([(130, 74), (270, 74), (270, 178)], closed=True, facecolor=LIGHT_BLUE, edgecolor=BLUE, lw=2.2)
    ax_a.add_patch(tri_ok)
    # Grid nodes
    for gx in (130, 270, 390):
        for gy in (74, 178):
            ax_a.add_patch(Circle((gx, gy), 6, facecolor=INK, edgecolor=INK, zorder=5))
    ax_a.plot([90, 415], [74, 74], color=INK, lw=2.0)
    ax_a.plot([90, 415], [178, 178], color=INK, lw=2.0)
    # Characteristic inside stencil (sigma = 0.75) vs outside (sigma = 1.25)
    _draw_arrow(ax_a, (165, 74), (270, 178), color=GREEN, lw=2.8)
    ax_a.text(278, 124, "$\\sigma\\leq 1$", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="left", va="center")
    _draw_arrow(ax_a, (95, 74), (270, 178), color=ORANGE, lw=2.6, ls="--")
    ax_a.text(142, 152, "$\\sigma>1$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="right", va="bottom")
    ax_a.text(130, 44, "$j-1$", fontsize=16.0, color=INK, ha="center")
    ax_a.text(270, 44, "$j$", fontsize=16.0, color=INK, ha="center")
    ax_a.text(390, 44, "$j+1$", fontsize=16.0, color=INK, ha="center")
    ax_a.text(56, 74, "$t_n$", fontsize=16.0, color=INK, ha="right", va="center")
    ax_a.text(56, 178, "$t_{n+1}$", fontsize=16.0, color=INK, ha="right", va="center")
    ax_a.text(338, 212, "3-Punkt-Stern", fontsize=16.0, color=NAVY, ha="center")

    # Panel B: FV adjacent cells, telescopic fluxes & Minmod square wave (t1_mol.svg)
    _panel_header(fig, "B", "FVM: Teleskopfl\u00fcsse & Minmod-TVD", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 584, 434, 346, 172, w_u, h_u, schematic=False)
    # Periodic square-wave advection (40 cells, CFL=0.5, 80 steps = 1 period, ch10:338)
    n_cells = 40
    cfl = 0.5
    u_init = np.zeros(n_cells)
    u_init[6:18] = 1.0
    u_upw = u_init.copy()
    u_tvd = u_init.copy()

    def _minmod(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return np.where(a * b > 0.0, np.where(np.abs(a) < np.abs(b), a, b), 0.0)

    for _ in range(80):
        u_upw = u_upw - cfl * (u_upw - np.roll(u_upw, 1))
        du_r = np.roll(u_tvd, -1) - u_tvd
        du_l = u_tvd - np.roll(u_tvd, 1)
        slope = _minmod(du_l, du_r)
        f_right = u_tvd + 0.5 * (1.0 - cfl) * slope
        f_left = np.roll(f_right, 1)
        u_tvd = u_tvd - cfl * (f_right - f_left)

    xc = np.arange(n_cells)
    ax_b.step(xc, u_init, where="mid", color=INK, lw=2.2, ls=":", label="Exakt")
    ax_b.step(xc, u_upw, where="mid", color=ORANGE, lw=2.4, ls="--", label="Upwind")
    ax_b.step(xc, u_tvd, where="mid", color=GREEN, lw=2.6, label="Minmod")
    ax_b.set_xlim(0, n_cells - 1)
    ax_b.set_ylim(-0.08, 1.15)
    ax_b.tick_params(labelsize=18.5)
    ax_b.set_xlabel("Zelle $j$", fontsize=19.0)
    ax_b.set_ylabel("$U_j$", fontsize=19.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.48, -0.37), ncol=3, fontsize=19.0, frameon=False, columnspacing=0.6, handlelength=1.1)

    # Panel C: 1D FEM hat basis functions on reference element s in [0, 1] (eq:I_10_fem)
    _panel_header(fig, "C", "FEM: Lineare Hutfunktionen $\\phi_1, \\phi_2$", 24, 290, w_u, h_u)
    ax_c = _add_rect_ax(fig, 104, 110, 348, 166, w_u, h_u, schematic=False)
    xs_f = np.linspace(0.0, 1.0, 200)
    phi1 = 1.0 - xs_f
    phi2 = xs_f
    ax_c.plot(xs_f, phi1, color=BLUE, lw=2.8, label="$\\phi_1(s) = 1 - s$")
    ax_c.plot(xs_f, phi2, "-.", color=ORANGE, lw=2.6, label="$\\phi_2(s) = s$")
    ax_c.fill_between(xs_f, 0.0, np.minimum(phi1, phi2), color=LIGHT_GREEN, alpha=0.8)
    ax_c.set_xlim(0.0, 1.0)
    ax_c.set_ylim(-0.05, 1.12)
    ax_c.tick_params(labelsize=18.5)
    ax_c.set_xticks([0.0, 0.5, 1.0])
    ax_c.set_xticklabels(["$0\\,(x_1)$", "$0{,}5$", "$1\\,(x_2)$"], fontsize=18.5)
    ax_c.set_ylabel("$\\phi_j(s)$", fontsize=19.0)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.27), ncol=2, fontsize=19.0, frameon=False, columnspacing=0.8)

    # Panel D: Systematic method selection flowchart (bottom-right) (alg:I_10_selection)
    _panel_header(fig, "D", "Methodenwahl-Entscheidungsfluss", 494, 290, w_u, h_u)
    ax_d = _add_rect_ax(fig, 494, 24, 442, 256, w_u, h_u, schematic=True)
    _draw_box(ax_d, 18, 206, 146, 38, fc=LIGHT_BLUE, ec=BLUE, lw=2.2, pad=2)
    ax_d.text(91, 225, "PDE / Ort?", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_d, 200, 206, 224, 38, fc=LIGHT_GREEN, ec=GREEN, lw=2.2, pad=2)
    ax_d.text(312, 225, "MOL (FD/FV/FEM)", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="center")
    _draw_arrow(ax_d, (166, 225), (196, 225), color=DARK_GREEN, lw=2.2)

    _draw_box(ax_d, 18, 144, 146, 38, fc=LIGHT_AMBER, ec=AMBER, lw=2.2, pad=2)
    ax_d.text(91, 163, "DAE $\\nu \\geq 1$?", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_d, 200, 144, 224, 38, fc=LIGHT_BG, ec=INK, lw=2.2, pad=2)
    ax_d.text(312, 163, "DAE / Bindung", fontsize=16.0, fontweight="bold", color=NAVY, ha="center", va="center")
    _draw_arrow(ax_d, (91, 204), (91, 184), color=INK, lw=2.0)
    _draw_arrow(ax_d, (166, 163), (196, 163), color=INK, lw=2.2)

    _draw_box(ax_d, 18, 82, 146, 38, fc=LIGHT_ORANGE, ec=ORANGE, lw=2.2, pad=2)
    ax_d.text(91, 101, "Steifheit?", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_d, 200, 82, 224, 38, fc=LIGHT_ORANGE, ec=ORANGE, lw=2.2, pad=2)
    ax_d.text(312, 101, "ESDIRK / BDF", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center", va="center")
    _draw_arrow(ax_d, (91, 142), (91, 122), color=INK, lw=2.0)
    _draw_arrow(ax_d, (166, 101), (196, 101), color=DARK_ORANGE, lw=2.2)

    _draw_box(ax_d, 18, 12, 146, 48, fc=LIGHT_BG, ec=DARK_PURPLE, lw=2.2, pad=2)
    ax_d.text(91, 36, "Events $g=0$?", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_d, 200, 12, 224, 48, fc=LIGHT_BG, ec=DARK_PURPLE, lw=2.2, pad=2)
    ax_d.text(312, 36, "Hermite + brentq\n(Bracket $\\to$ Restart)", fontsize=16.0, fontweight="bold", color=DARK_PURPLE, ha="center", va="center")
    _draw_arrow(ax_d, (91, 80), (91, 62), color=INK, lw=2.0)
    _draw_arrow(ax_d, (166, 36), (196, 36), color=DARK_PURPLE, lw=2.2)

    meta = V11FigureMeta(
        figure_id="fig_I_10_mol_fvm_fem_cfl_v11",
        figure_type="Method-comparison illustrations",
        concept="MOL stencil and CFL dependence cone, FV fluxes and Minmod TVD, FEM hat basis overlap, and solver selection flow",
        didactic_purpose="Restore waerme/k7_cfl/t1_mol geometric intuition and provide visual taxonomy for Chapter I.10.",
        data_provenance="Analytic MOL/FEM basis + computed 40-cell periodic Minmod-TVD vs Upwind square-wave advection (ch10:338)",
        related_equation="eq:I_10_heat_mol; eq:I_10_fvm; eq:I_10_cfl_def; eq:I_10_fem",
        related_example="ch10:338 Minmod-TVD; alg:I_10_selection",
        book_location="Band I, Kap. I.10 (ch10_pde_mol_auswahl.tex)",
        finding_ids=("M8-B1B-007",),
        legacy_svg_paths=(
            "docs/lehrbuch/abbildungen/waerme.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/k7_cfl.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/t1_mol.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


def _registry_record(meta: V11FigureMeta) -> dict[str, Any]:
    return {
        "figure_id": meta.figure_id,
        "figure_type": meta.figure_type,
        "concept": meta.concept,
        "didactic_purpose": meta.didactic_purpose,
        "source_code": GENERATOR_REL,
        "data_provenance": meta.data_provenance,
        "related_equation": meta.related_equation,
        "related_example": meta.related_example,
        "book_location": meta.book_location,
        "author": "Visual Engineering Team (WP-M11-02)",
        "independent_reviewer": "pending_w05_w08",
        "verification_result": "pending",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--registry-out",
        type=Path,
        default=DEFAULT_REGISTRY_TMP,
        help="Path to write temporary 12-field registry metadata handoff JSON for WP-M11-05.",
    )
    args = parser.parse_args(argv)

    BAND1_DIR.mkdir(parents=True, exist_ok=True)
    builders = [
        build_v11_01,
        build_v11_02,
        build_v11_03,
        build_v11_04,
        build_v11_05,
        build_v11_05b,
        build_v11_06,
        build_v11_06a,
        build_v11_06b,
        build_v11_06c,
        build_v11_07,
        build_v11_07b,
        build_v11_08,
        build_v11_09,
        build_v11_10,
    ]

    registry_entries: list[dict[str, Any]] = []
    finding_and_legacy_mapping: list[dict[str, Any]] = []
    validation_summary: dict[str, Any] = {}

    for builder in builders:
        meta, report = builder()
        registry_entries.append(_registry_record(meta))
        finding_and_legacy_mapping.append(
            {
                "figure_id": meta.figure_id,
                "finding_ids": list(meta.finding_ids),
                "legacy_svg_paths": list(meta.legacy_svg_paths),
                "svg_path": f"book/figures/band1/{meta.figure_id}.svg",
                "pdf_path": f"book/figures/band1/{meta.figure_id}.pdf",
            }
        )
        validation_summary[meta.figure_id] = report

    # Write handoff JSON outside repo (in tmp dir) unless overridden.
    out_path: Path = args.registry_out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0",
        "work_package": "WP-M11-02",
        "band": "I",
        "note": "verification_result uses 'pending' to conform strictly to tools/review_workflows/common.py:validate_figure_record; independent review in W05/W08.",
        "figures": registry_entries,
        "finding_and_legacy_mapping": finding_and_legacy_mapping,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="ascii")

    print(json.dumps(validation_summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
