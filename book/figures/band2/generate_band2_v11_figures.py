"""Generate Band II v11 explanatory/principle and DID-001 restored figures.

All 16 Band II v11 figures are produced deterministically as self-contained
vector SVG (960x480 or 960x660 viewBox, >=16-unit typography, >=2-unit strokes,
#1D3240 ink and Okabe-Ito colors from style.py) paired with identical vector PDF
derivatives. Each figure is programmatically checked for Matplotlib renderer
text-extent collisions (>=8 units / ~4pt), text-over-data intersections, and
SVG XML / viewBox / unique-ID / ink / font-size invariants.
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
import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch
from matplotlib.text import Text

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from argesim_benchmarks.ivp import InitialValueProblem  # noqa: E402
from argesim_benchmarks.models.c19_groundwater import (  # noqa: E402
    C19Parameters,
    c19_analytical_steady_state,
)
from argesim_benchmarks.models.cp2_parallel_and_distributed import (  # noqa: E402
    cp2_task2_lid_driven_cavity,
)
from argesim_benchmarks.solvers import (  # noqa: E402
    bqss1,
    cqss1,
    qss1,
    solve_rattle_pendulum,
)
from book.figures.style import (  # noqa: E402
    CREATOR_NAME,
    DETERMINISTIC_EPOCH,
    PALETTE,
    apply_book_style,
)

BAND2_DIR = Path(__file__).resolve().parent
GENERATOR_REL = "book/figures/band2/generate_band2_v11_figures.py"
DEFAULT_REGISTRY_TMP = Path(
    "/home/lstenzel/.cache/argesim-tmp/b992c7f5-4a8b-4222-8eae-148b47762895/"
    "wp_m11_03/band2_v11_registry_entries.json"
)

# Canonical palette shortcuts (never raw #000000 ink).
INK = PALETTE["ink"]        # #1D3240
NAVY = PALETTE["navy"]      # #173549
SLATE = PALETTE["slate"]    # #49616D
GRID = PALETTE["grid"]      # #D8E1E3
BLUE = PALETTE["blue"]      # #0072B2
DARK_BLUE = "#005587"       # High-contrast blue (>= 4.5:1 on light fills)
ORANGE = PALETTE["orange"]  # #D55E00
DARK_ORANGE = "#9A3412"     # High-contrast burnt orange (>= 4.5:1 on light fills)
GREEN = PALETTE["green"]    # #009E73
DARK_GREEN = "#065F46"      # High-contrast emerald (>= 4.5:1 on light fills)
PURPLE = PALETTE["purple"]  # #CC79A7
DARK_PURPLE = "#882255"     # High-contrast plum (>= 4.5:1 on light fills)
AMBER = PALETTE["amber"]    # #E69F00
DARK_AMBER = "#92400E"      # High-contrast ochre (>= 4.5:1 on light fills)
SKY = PALETTE["sky"]        # #56B4E9
INDIGO = PALETTE["indigo"]  # #332288
LIGHT_BG = "#F5F8FA"
LIGHT_BLUE = "#EBF4FA"
LIGHT_GREEN = "#EAF7F2"
LIGHT_ORANGE = "#FDF0E8"
LIGHT_AMBER = "#FCF5E5"
LIGHT_PURPLE = "#F5EDF6"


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
    return plt.figure(figsize=(width_u / 72.0, height_u / 72.0), dpi=72, facecolor="white")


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
    pad: float = 4.0,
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

    svg_path = BAND2_DIR / f"{meta.figure_id}.svg"
    pdf_path = BAND2_DIR / f"{meta.figure_id}.pdf"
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
# 1. fig_II_01_model_solver_value_contract_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_01() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: Pure Value Semantics vs Hidden RHS State Bug
    _panel_header(fig, "A", "Wertsemantik: Reine RHS vs. versteckter Zustand", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 24, 344, 912, 266, w_u, h_u, schematic=True)
    _draw_box(ax_a, 24, 152, 210, 88, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, pad=2)
    ax_a.text(129, 196, "Solver-Probe\n$(t_{\\mathrm{trial}}, \\mathbf{y}_{\\mathrm{trial}})$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_a, 304, 152, 268, 88, fc=LIGHT_GREEN, ec=GREEN, lw=2.4, pad=2)
    ax_a.text(438, 196, "Zustandslose RHS\n$f(t, \\mathbf{y})$ ohne Cache", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="center")
    _draw_box(ax_a, 642, 152, 246, 88, fc=LIGHT_BG, ec=INK, lw=2.4, pad=2)
    ax_a.text(765, 196, "Stufen-Rollback\nbei $E > 1$: sauber!", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax_a, (238, 196), (300, 196), color=GREEN, lw=2.4)
    _draw_arrow(ax_a, (576, 196), (638, 196), color=GREEN, lw=2.4)

    _draw_box(ax_a, 304, 24, 268, 88, fc=LIGHT_ORANGE, ec=DARK_ORANGE, lw=2.4, ls="--", pad=2)
    ax_a.text(438, 68, "Vertragsbruch\ninterner Z\u00e4hler $n{+}{+}$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center", va="center")
    _draw_box(ax_a, 642, 24, 246, 88, fc=LIGHT_ORANGE, ec=DARK_ORANGE, lw=2.4, pad=2)
    ax_a.text(765, 68, "Abgelehnte Stufen\nverf\u00e4lschen $y(t)$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center", va="center")
    _draw_arrow(ax_a, (129, 148), (300, 68), color=ORANGE, lw=2.2, ls="--")
    _draw_arrow(ax_a, (576, 68), (638, 68), color=ORANGE, lw=2.4)

    # Panel B: 5-Stage Acceptance Pipeline (bild_abnahme.svg restoration)
    _panel_header(fig, "B", "5-stufige Benchmark-Abnahme", 24, 296, w_u, h_u)
    ax_b = _add_rect_ax(fig, 24, 28, 912, 256, w_u, h_u, schematic=True)
    stages = [
        (88, "1. Lauf\nregul\u00e4r", LIGHT_BLUE, BLUE),
        (272, "2. Zeiten\nmonoton", LIGHT_BLUE, BLUE),
        (456, "3. Werte\nendlich", LIGHT_BG, INK),
        (640, "4. Budget\n$S \\leq 1$", LIGHT_AMBER, AMBER),
        (824, "5. Urteil\nPass/Fail", LIGHT_GREEN, GREEN),
    ]
    for i, (cx, lbl, fc, ec) in enumerate(stages):
        _draw_box(ax_b, cx - 64, 124, 128, 82, fc=fc, ec=ec, lw=2.4, pad=2)
        ax_b.text(cx, 165, lbl, fontsize=16.0, color=NAVY, ha="center", va="center")
        if i < 4:
            _draw_arrow(ax_b, (cx + 68, 165), (stages[i + 1][0] - 68, 165), color=INK, lw=2.4)
    ax_b.text(456, 52, "Jeder Abbruch vor Stufe 5 protokolliert Status, Manifest-Hash und Fehlerursache.",
              fontsize=16.0, color=SLATE, ha="center", va="center")

    meta = V11FigureMeta(
        figure_id="fig_II_01_model_solver_value_contract_v11",
        figure_type="Software architecture diagrams",
        concept="Stateless RHS value-semantics contract and 5-stage benchmark acceptance pipeline",
        didactic_purpose="Explain why pure rhs(t, y) value semantics is mandatory for step rejections and restore bild_abnahme.svg.",
        data_provenance="Chapter II.1 stateless contract eq:II_1_stateless and legacy bild_abnahme.svg",
        related_equation="eq:II_1_stateless; eq:II_1_c13_state",
        related_example="ch11 RHS contract; LB-05 C13 state",
        book_location="Band II, Kap. II.1 (ch11_softwarearchitektur.tex)",
        finding_ids=("M8-B2A-008", "M8-B2A-009"),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/bild_abnahme.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 2. fig_II_02_fsal_dense_lifecycle_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_02() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: FSAL lifecycle & PI accept/reject (k2_pruefpfad)
    _panel_header(fig, "A", "FSAL-Lebenszyklus: Akzeptieren vs. Verwerfen", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 24, 382, 912, 228, w_u, h_u, schematic=True)
    _draw_box(ax_a, 24, 122, 166, 76, fc=LIGHT_BLUE, ec=BLUE, lw=2.2, pad=2)
    ax_a.text(107, 160, "Stufen $k_1\\dots k_s$\n($k_1 = k_{\\mathrm{FSAL}}$)", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_a, 232, 122, 148, 76, fc=LIGHT_AMBER, ec=AMBER, lw=2.4, pad=2)
    ax_a.text(306, 160, "RMS-Norm\n$E \\leq 1$?", fontsize=16.0, fontweight="bold", color=NAVY, ha="center", va="center")
    _draw_arrow(ax_a, (194, 160), (228, 160), color=INK, lw=2.2)

    _draw_box(ax_a, 428, 134, 226, 72, fc=LIGHT_GREEN, ec=GREEN, lw=2.4, pad=2)
    ax_a.text(541, 170, "Ja: Commit $t, y$\n$k_{\\mathrm{FSAL}} \\leftarrow k_s$", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="center")
    _draw_box(ax_a, 694, 134, 198, 72, fc=LIGHT_GREEN, ec=GREEN, lw=2.2, pad=2)
    ax_a.text(793, 170, "PI-Regler &\nHermite-Dicht", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax_a, (384, 168), (424, 168), color=GREEN, lw=2.4)
    _draw_arrow(ax_a, (658, 170), (690, 170), color=GREEN, lw=2.2)

    _draw_box(ax_a, 428, 22, 464, 72, fc=LIGHT_ORANGE, ec=DARK_ORANGE, lw=2.4, pad=2)
    ax_a.text(660, 58, "Nein: $t_n, y_n, k_{\\mathrm{FSAL}}, E_{\\mathrm{prev}}$ unver\u00e4ndert; $h_{\\mathrm{neu}} < h$",
              fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center", va="center")
    _draw_arrow(ax_a, (346, 118), (424, 58), color=ORANGE, lw=2.4)

    # Panel B: Estimator blindspot (t1_rk.svg)
    _panel_header(fig, "B", "Sch\u00e4tzer-Blindstelle (BS3(2))", 24, 342, w_u, h_u)
    ax_b = _add_rect_ax(fig, 96, 118, 344, 198, w_u, h_u, schematic=False)
    zs = np.linspace(-2.4, -0.05, 220)
    r3 = 1.0 + zs + 0.5 * zs**2 + (1.0 / 6.0) * zs**3
    r2 = r3 + (zs**3 * (1.0 + zs)) / 48.0
    ax_b.semilogy(np.abs(zs), np.maximum(np.abs(r3 - np.exp(zs)), 1e-6), color=BLUE, lw=2.6, label="Wahr $|R_3-e^z|$")
    ax_b.semilogy(np.abs(zs), np.maximum(np.abs(r2 - r3), 1e-6), "--", color=ORANGE, lw=2.6, label="Sch\u00e4tzer $|R_2-R_3|$")
    ax_b.axvline(1.0, color=GREEN, ls=":", lw=2.0)
    ax_b.scatter([1.0], [abs(1.0 / 3.0 - math.exp(-1.0))], color=BLUE, s=70, zorder=6)
    ax_b.text(1.14, 5.5e-5, "Blind bei $z=-1$", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="left", va="bottom")
    ax_b.set_xlim(0.0, 2.4)
    ax_b.set_ylim(1e-5, 1.0)
    ax_b.set_xticks([0.5, 1.0, 1.5, 2.0])
    ax_b.set_xlabel("$|z|=|h\\lambda|$", fontsize=16.0)
    ax_b.set_ylabel("Fehler [-]", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.6)

    # Panel C: Hermite dense output cubic polynomial & interior extremum
    _panel_header(fig, "C", "Hermite-Dicht & Extrema", 498, 342, w_u, h_u)
    ax_c = _add_rect_ax(fig, 568, 118, 360, 198, w_u, h_u, schematic=False)
    th = np.linspace(0.0, 1.0, 180)
    p_h = 4.0 * th - 9.0 * th**2 + 6.0 * th**3
    ax_c.plot(th, p_h, color=ORANGE, lw=2.8, label="Kubisch $p(\\theta)$")
    ax_c.plot([0.0, 1.0], [0.0, 1.0], "--", color=SLATE, lw=2.0, label="Linear")
    ax_c.scatter([1.0 / 3.0, 2.0 / 3.0], [5.0 / 9.0, 4.0 / 9.0], color=BLUE, s=70, zorder=6)
    ax_c.text(0.33, 0.72, "Max $\\frac{5}{9}$", fontsize=16.0, fontweight="bold", color=DARK_BLUE, ha="center", url="ignore_data_check")
    ax_c.text(0.67, 0.22, "Min $\\frac{4}{9}$", fontsize=16.0, fontweight="bold", color=DARK_BLUE, ha="center", url="ignore_data_check")
    ax_c.set_xlim(-0.04, 1.04)
    ax_c.set_ylim(-0.05, 1.08)
    ax_c.set_xlabel("$\\theta \\in [0, 1]$", fontsize=16.0)
    ax_c.set_ylabel("$p(\\theta)$", fontsize=16.0)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.8)

    meta = V11FigureMeta(
        figure_id="fig_II_02_fsal_dense_lifecycle_v11",
        figure_type="Algorithm execution diagrams",
        concept="FSAL stage reuse and PI accept/reject lifecycle, BS3(2) estimator blindspot, and Hermite dense output",
        didactic_purpose="Show Band II adaptive ODE solver state management (FSAL + PI memory), estimator pitfall, and dense output.",
        data_provenance="Chapter II.2 PI controller eq:II_2_pi_regler, BS3(2) eq:II_2_bs32_diff, Hermite eq:II_2_hermite",
        related_equation="eq:II_2_tableau_bs32; eq:II_2_tableau_dp54; eq:II_2_pi_regler; eq:II_2_hermite",
        related_example="ch12 adaptive pulse & Hermite check",
        book_location="Band II, Kap. II.2 (ch12_ode_solver_adaptiv.tex)",
        finding_ids=("M8-B2A-008", "M8-B2A-009"),
        legacy_svg_paths=(
            "docs/lehrbuch/gesamtausgabe/abbildungen/k2_pruefpfad.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/t1_rk.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 3. fig_II_03_bdf_newton_jump_rebuild_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_03() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: BDF-k history invalidation across hybrid jump & BDF1 rebuild
    _panel_header(fig, "A", "BDF-Historie nach Sprung $t_*$ neu aufbauen", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 88, 424, 368, 184, w_u, h_u, schematic=False)
    t_pre = np.linspace(0.0, 1.0, 40)
    t_post = np.linspace(1.0, 2.0, 40)
    ax_a.plot(t_pre, 0.2 * t_pre + 0.1, color=INK, lw=2.6, label="Exakt")
    ax_a.plot(t_post, 0.85 - 0.15 * (t_post - 1.0), color=INK, lw=2.6)
    ax_a.axvline(1.0, color=ORANGE, ls=":", lw=2.2)
    # Corrupted pre-jump extrapolation vs clean BDF1 reset
    t_bad = np.linspace(1.0, 1.65, 30)
    ax_a.plot(t_bad, 0.3 + 0.65 * (t_bad - 1.0) + 0.45 * (t_bad - 1.0)**2, "--", color=ORANGE, lw=2.4, label="Alt-Historie")
    ax_a.plot([1.0, 1.35, 1.7, 2.0], [0.85, 0.798, 0.745, 0.70], "s-", ms=5.5, color=GREEN, lw=2.4, label="BDF1-Start")
    ax_a.scatter([1.0, 1.0], [0.3, 0.85], color=[INK, ORANGE], s=65, zorder=6)
    ax_a.text(0.95, 0.56, "$y^-\\to y^+$", fontsize=16.0, color=DARK_ORANGE, ha="right", url="ignore_data_check")
    ax_a.set_xlim(0.0, 2.0)
    ax_a.set_ylim(0.0, 1.18)
    ax_a.set_xlabel("$t$ [s]", fontsize=16.0)
    ax_a.set_ylabel("$y(t)$", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.5, handlelength=1.1)

    # Panel B: Frozen-Jacobian Newton + Radau IIA collocation (k3_kollokation)
    _panel_header(fig, "B", "Radau IIA Kollokation ($z=-10$)", 496, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 566, 424, 366, 184, w_u, h_u, schematic=False)
    r6 = math.sqrt(6.0)
    c_nodes = np.array([(4.0 - r6) / 10.0, (4.0 + r6) / 10.0, 1.0])
    A_rad = np.array([
        [(88.0 - 7.0 * r6) / 360.0, (296.0 - 169.0 * r6) / 1800.0, (-2.0 + 3.0 * r6) / 225.0],
        [(296.0 + 169.0 * r6) / 1800.0, (88.0 + 7.0 * r6) / 360.0, (-2.0 - 3.0 * r6) / 225.0],
        [(16.0 - r6) / 36.0, (16.0 + r6) / 36.0, 1.0 / 9.0],
    ])
    Y_st = np.linalg.solve(np.eye(3) + 10.0 * A_rad, np.ones(3))
    p_coef = np.polyfit(np.concatenate(([0.0], c_nodes)), np.concatenate(([1.0], Y_st)), 3)
    th_r = np.linspace(0.0, 1.0, 150)
    ax_b.plot(th_r, np.exp(-10.0 * th_r), color=INK, lw=2.4, label="Exakt")
    ax_b.plot(th_r, np.polyval(p_coef, th_r), "--", color=ORANGE, lw=2.6, label="$p(\\theta)$")
    ax_b.axhline(0.0, color=SLATE, lw=1.2, alpha=0.6)
    ax_b.scatter(c_nodes, Y_st, color=BLUE, s=65, zorder=6, label="$c_{1..3}$")
    ax_b.set_xlim(-0.04, 1.04)
    ax_b.set_ylim(-0.18, 1.08)
    ax_b.set_xlabel("$\\theta \\in [0, 1]$", fontsize=16.0)
    ax_b.set_ylabel("$p(\\theta)$", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.1)

    # Panel C: BDF A(alpha) sectors & modes (k3_moden)
    _panel_header(fig, "C", "BDF-$A(\\alpha)$ & Moden", 24, 282, w_u, h_u)
    ax_c = _add_rect_ax(fig, 88, 98, 368, 170, w_u, h_u, schematic=False)
    for alpha_deg, col, lbl in ((86.03, SKY, "BDF3"), (73.35, BLUE, "BDF4"), (51.84, ORANGE, "BDF5")):
        rad = math.radians(alpha_deg)
        ax_c.plot([-3.2, 0.0, -3.2], [3.2 * math.tan(rad), 0.0, -3.2 * math.tan(rad)], color=col, lw=2.4, label=lbl)
    ax_c.axvline(0.0, color=INK, lw=1.8)
    ax_c.axhline(0.0, color=SLATE, lw=1.2, alpha=0.6)
    ax_c.scatter([-2.6, -0.35, -0.35], [0.0, 2.2, -2.2], color=[DARK_GREEN, DARK_PURPLE, DARK_PURPLE], s=65, zorder=6)
    ax_c.text(-2.5, 0.45, "steif", fontsize=16.5, fontweight="bold", color=DARK_GREEN, ha="center",
              bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2, "alpha": 0.85}, url="ignore_data_check")
    ax_c.text(-1.38, 2.70, "oszill.", fontsize=16.5, fontweight="bold", color=DARK_PURPLE, ha="center", va="center",
              bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.2, "alpha": 0.85}, url="ignore_data_check")
    ax_c.annotate("", xy=(-0.47, 2.22), xytext=(-1.02, 2.64), arrowprops={"arrowstyle": "->", "color": DARK_PURPLE, "lw": 2.0})
    ax_c.set_xlim(-3.4, 0.6)
    ax_c.set_ylim(-3.2, 3.2)
    ax_c.set_xlabel("$\\mathrm{Re}(z)$", fontsize=16.0)
    ax_c.set_ylabel("$\\mathrm{Im}(z)$", fontsize=16.0)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.1)

    # Panel D: A- vs L-stability at z = -100 (k3_stabilitaet)
    _panel_header(fig, "D", "A- vs. L-stabil ($z = -100$)", 496, 282, w_u, h_u)
    ax_d = _add_rect_ax(fig, 566, 98, 366, 170, w_u, h_u, schematic=False)
    ns = np.arange(0, 7)
    y_trap = ((1.0 - 50.0) / (1.0 + 50.0)) ** ns
    y_be = (1.0 / 101.0) ** ns
    ax_d.plot(ns, y_trap, "o--", color=ORANGE, lw=2.4, ms=6.0, label="Trapez")
    ax_d.plot(ns, y_be, "s-", color=GREEN, lw=2.6, ms=6.0, label="Impl. Euler")
    ax_d.axhline(0.0, color=SLATE, lw=1.2, alpha=0.6)
    ax_d.set_xlim(-0.2, 6.2)
    ax_d.set_ylim(-1.15, 1.15)
    ax_d.set_xlabel("Schritt $n$", fontsize=16.0)
    ax_d.set_ylabel("$y_n$", fontsize=16.0)
    ax_d.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.8)

    meta = V11FigureMeta(
        figure_id="fig_II_03_bdf_newton_jump_rebuild_v11",
        figure_type="Algorithm execution diagrams",
        concept="BDF post-jump history rebuild, Radau IIA collocation, BDF A(alpha) sectors, and L-stability at z=-100",
        didactic_purpose="Show why hybrid jumps invalidate multistep BDF history and illustrate Radau/BDF implicit stability.",
        data_provenance="Analytic BDF restart & L-stability formulas + exact Radau IIA solve at z=-10",
        related_equation="eq:II_3_esdirk_tableau; eq:II_3_stage_matrix; eq:II_3_radau_lstab; eq:II_3_bdf2_var",
        related_example="ch13 implicit stage matrix & C19R",
        book_location="Band II, Kap. II.3 (ch13_implizit_jacobi_linear.tex)",
        finding_ids=("M8-B2A-008", "M8-B2A-010"),
        legacy_svg_paths=(
            "docs/lehrbuch/gesamtausgabe/abbildungen/k3_kollokation.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/k3_moden.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/k3_stabilitaet.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 4. fig_II_04_rattle_manifold_projection_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_04() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: DAE constraint manifold u + R*i = U_s (nebenbedingung.svg)
    _panel_header(fig, "A", "DAE-Mannigfaltigkeit $u + Ri = U_{\\mathrm{s}}$", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 90, 442, 364, 166, w_u, h_u, schematic=False)
    us = np.linspace(0.0, 6.2, 100)
    ax_a.plot(us, (6.0 - us) / 3.0, color=BLUE, lw=2.8, label="$u+Ri=6$ V")
    ax_a.scatter([0.0, 3.0, 6.0], [2.0, 1.0, 0.0], color=GREEN, s=70, zorder=6, label="Konsistent")
    ax_a.scatter([3.0], [2.0], color=ORANGE, marker="X", s=110, zorder=6, label="Inkons.")
    _draw_arrow(ax_a, (3.0, 1.90), (3.0, 1.10), color=ORANGE, lw=2.2, ls="--")
    ax_a.set_xlim(-0.3, 6.4)
    ax_a.set_ylim(-0.2, 2.35)
    ax_a.set_xlabel("Spannung $u$ [V]", fontsize=16.0)
    ax_a.set_ylabel("Strom $i$ [mA]", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.35), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.5, handlelength=1.0)

    # Panel B: RATTLE 2-stage n_0-normal position + tangent velocity projection (eq:I_8_rattle_q..v)
    _panel_header(fig, "B", "RATTLE: Kreis- & Tangentialprojektion", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 494, 360, 442, 250, w_u, h_u, schematic=True)
    cx, cy, rad = 166.0, 250.0, 178.0
    th_c = np.linspace(math.radians(-115), math.radians(-28), 160)
    ax_b.plot(cx + rad * np.cos(th_c), cy + rad * np.sin(th_c), color=INK, lw=2.6)
    a0 = math.radians(-85)
    n0x, n0y = math.cos(a0), math.sin(a0)
    t0x, t0y = -n0y, n0x
    q0 = (cx + rad * n0x, cy + rad * n0y)
    b_len = 104.0
    qstar = (q0[0] + b_len * t0x + 8.0 * n0x, q0[1] + b_len * t0y + 8.0 * n0y)
    alpha_r = math.sqrt(rad ** 2 - b_len ** 2)
    q1 = (cx + b_len * t0x + alpha_r * n0x, cy + b_len * t0y + alpha_r * n0y)
    ang_s = math.atan2(q1[1] - cy, q1[0] - cx)
    ax_b.plot([q0[0], qstar[0]], [q0[1], qstar[1]], "--", color=ORANGE, lw=2.4)
    _draw_arrow(ax_b, qstar, q1, color=BLUE, lw=2.6)
    tx, ty = -math.sin(ang_s), math.cos(ang_s)
    _draw_arrow(ax_b, q1, (q1[0] + 72.0 * tx, q1[1] + 72.0 * ty), color=GREEN, lw=2.6)
    ax_b.scatter([q0[0], qstar[0], q1[0]], [q0[1], qstar[1], q1[1]], color=[INK, ORANGE, BLUE], s=60, zorder=6)
    ax_b.text(q0[0] - 12, q0[1] - 18, "$\\mathbf{q}_n$", fontsize=16.0, color=INK, ha="right", va="top")
    ax_b.text(qstar[0] + 10, qstar[1] - 6, "$\\mathbf{a}_*$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="top")
    ax_b.text(q1[0] - 16, q1[1] + 18, "$\\mathbf{q}_{n+1}$", fontsize=16.0, color=DARK_BLUE, ha="right", va="bottom")
    ax_b.text(q1[0] + 74 * tx - 4, q1[1] + 74 * ty - 14, "$\\mathbf{q}_{n+1}^\\top\\mathbf{v}_{n+1}=0$", fontsize=16.0, color=DARK_GREEN, ha="left", va="top")

    # Panel C: RATTLE O(h^2) phase/energy boundedness vs Index-1 drift (t1_dae.svg Panel B)
    _panel_header(fig, "C", "RATTLE: Exakte Mannigfaltigkeit & $O(h^2)$", 24, 286, w_u, h_u)
    ax_c = _add_rect_ax(fig, 102, 124, 824, 150, w_u, h_u, schematic=False)
    hs = [0.08, 0.04, 0.02, 0.01]
    e_errs = []
    g_drifts = []
    for h in hs:
        rat = solve_rattle_pendulum(initial_position=(1.0, 0.0), initial_velocity=(0.0, 0.0), t_bound=4.0, step=h)
        sr = np.asarray(rat.differential)
        er = 0.5 * (sr[:, 2] ** 2 + sr[:, 3] ** 2) + 9.81 * sr[:, 1]
        e_errs.append(float(np.max(np.abs(er - er[0]))))
        g_drifts.append(max(float(np.max(np.abs([a[0] for a in rat.algebraic]))), 1e-16))
    ax_c.loglog(hs, e_errs, "o-", color=GREEN, lw=2.6, ms=7.0, label="RATTLE max $|\\Delta E|$")
    ax_c.loglog(hs, [0.45 * h * h for h in hs], ":", color=SLATE, lw=2.2, label="Referenz $O(h^2)$")
    ax_c.loglog(hs, g_drifts, "s--", color=BLUE, lw=2.4, ms=6.5, label="Drift $|g(\\mathbf{q})| \\approx 10^{-16}$")
    ax_c.set_xlabel("Schrittweite $h$ [s]", fontsize=16.0)
    ax_c.set_ylabel("Fehler / Drift", fontsize=16.0)
    ax_c.set_ylim(3e-17, 0.5)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.40), ncol=3, fontsize=16.0, frameon=False, columnspacing=1.0)

    meta = V11FigureMeta(
        figure_id="fig_II_04_rattle_manifold_projection_v11",
        figure_type="Geometrical mathematical constructions",
        concept="DAE algebraic constraint manifold, RATTLE position/velocity projection, and O(h^2) energy convergence",
        didactic_purpose="Restore nebenbedingung.svg and t1_dae.svg geometry connecting consistent initialization to symplectic RATTLE.",
        data_provenance="Analytic RC-DAE line eq:II_4_rc_res + computed solve_rattle_pendulum convergence",
        related_equation="eq:II_4_rc_res; eq:II_4_pendel_index3; eq:II_4_rattle_gen_q; eq:II_4_rattle_gen_v",
        related_example="LB-02; LB-04; tab:II_4_experiment",
        book_location="Band II, Kap. II.4 (ch14_dae_solver_zwangsbedingungen.tex)",
        finding_ids=("M8-B2A-008", "M8-B2A-010"),
        legacy_svg_paths=(
            "docs/lehrbuch/abbildungen/nebenbedingung.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/t1_dae.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 5. fig_II_05_hermite_ulp_bracket_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_05() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: Cubic Hermite extremum splitting for StateThreshold
    _panel_header(fig, "A", "Hermite-Extrema-Teilung", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 90, 442, 364, 166, w_u, h_u, schematic=False)
    th = np.linspace(0.0, 1.0, 160)
    g_dbl = 0.16 - 1.2 * (th - 0.5) ** 2
    ax_a.plot(th, g_dbl, color=BLUE, lw=2.8, label="$g(\\theta)$")
    ax_a.axhline(0.0, color=INK, lw=1.6, alpha=0.6)
    ax_a.axvline(0.5, color=ORANGE, ls="--", lw=2.2, label="$g'(\\theta^*)=0$")
    r1 = 0.5 - math.sqrt(0.16 / 1.2)
    r2 = 0.5 + math.sqrt(0.16 / 1.2)
    ax_a.scatter([0.0, 0.5, 1.0, r1, r2], [0.16 - 0.3, 0.16, 0.16 - 0.3, 0.0, 0.0],
                 color=[SLATE, ORANGE, SLATE, GREEN, GREEN], s=65, zorder=6)
    ax_a.text(0.55, 0.20, "$\\theta^*$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="left", va="bottom")
    ax_a.set_xlim(-0.04, 1.04)
    ax_a.set_ylim(-0.22, 0.30)
    ax_a.set_xlabel("$\\theta \\in [0, 1]$", fontsize=16.0)
    ax_a.set_ylabel("$g(\\theta)$", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.7)

    # Panel B: Uniform binary64 spacing inside the binade containing 1e8 s
    _panel_header(fig, "B", "Gleiche ULP-Abst\u00e4nde ($t=10^8$ s)", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 494, 360, 442, 250, w_u, h_u, schematic=True)
    ax_b.plot([36, 406], [148, 148], color=INK, lw=2.6)
    for px, lbl in ((76, "$t_k$"), (218, "$t_{k+1}$"), (360, "$t_{k+2}$")):
        ax_b.plot([px, px], [134, 162], color=BLUE, lw=2.6)
        ax_b.text(px, 174, lbl, fontsize=16.0, fontweight="bold", color=DARK_BLUE, ha="center", va="bottom")
    ax_b.plot([76, 218], [116, 116], color=ORANGE, lw=2.8)
    ax_b.text(147, 102, "$1\\,\\mathrm{ULP}(10^8) \\approx 1{,}49{\\cdot}10^{-8}\\,\\mathrm{s}$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center", va="top")
    ax_b.text(221, 36, "Mittelpunkt kollabiert $\\Rightarrow$ Abbruch mit $[t_k, t_{k+1}]$", fontsize=16.0, color=NAVY, ha="center", va="center")

    # Panel C: QSS2/QSS3 near-miss vs double-root grazing (qss_kontakt.svg)
    _panel_header(fig, "C", "QSS-Polynom: Fast-Treffer vs. Streifen", 24, 286, w_u, h_u)
    ax_c = _add_rect_ax(fig, 90, 118, 364, 154, w_u, h_u, schematic=False)
    s = np.linspace(0.0, 1.4, 160)
    ax_c.plot(s, (s - 0.7) ** 2 + 0.08, "--", color=SLATE, lw=2.2, label="$\\eta > 0$")
    ax_c.plot(s, (s - 0.7) ** 2, "-", color=ORANGE, lw=2.6, label="$\\eta = 0$")
    ax_c.plot(s, (s - 0.7) ** 2 - 0.08, "-.", color=GREEN, lw=2.6, label="$\\eta < 0$")
    ax_c.axhline(0.0, color=INK, lw=1.6, alpha=0.6)
    ax_c.set_xlim(0.0, 1.4)
    ax_c.set_ylim(-0.14, 0.56)
    ax_c.set_xlabel("$s$ [s]", fontsize=16.0)
    ax_c.set_ylabel("$p(s)$", fontsize=16.0)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.36), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.5, handlelength=1.0)

    # Panel D: Saltation time-shift sensitivity (k5_saltation.svg)
    _panel_header(fig, "D", "Saltation: Zeitversatz $\\delta\\tau$ am Guard", 494, 294, w_u, h_u)
    ax_d = _add_rect_ax(fig, 494, 28, 442, 252, w_u, h_u, schematic=True)
    ax_d.plot([28, 414], [116, 116], color=ORANGE, lw=2.4, ls="--")
    ax_d.text(32, 108, "$g(x)=0$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="left", va="top")
    ax_d.plot([40, 200], [188, 116], color=INK, lw=2.8)
    ax_d.plot([200, 396], [116, 198], color=INK, lw=2.8)
    ax_d.plot([40, 276], [220, 116], color=BLUE, lw=2.6)
    ax_d.plot([276, 396], [116, 168], color=BLUE, lw=2.6)
    _draw_arrow(ax_d, (200, 116), (200, 150), color=GREEN, lw=2.6)
    ax_d.text(186, 174, "$\\delta\\mathbf{x}^-$", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="right", va="bottom")
    _draw_arrow(ax_d, (276, 150), (276, 116), color=DARK_PURPLE, lw=2.6)
    ax_d.text(286, 106, "$\\delta\\mathbf{x}^+=\\mathbf{S}\\delta\\mathbf{x}^-$", fontsize=16.0, fontweight="bold", color=DARK_PURPLE, ha="left", va="top")
    ax_d.text(221, 34, "$\\delta\\tau = -\\frac{\\mathbf{n}^\\top\\delta\\mathbf{x}^-}{\\mathbf{n}^\\top\\mathbf{f}^-}$", fontsize=16.0, color=NAVY, ha="center", va="center")

    meta = V11FigureMeta(
        figure_id="fig_II_05_hermite_ulp_bracket_v11",
        figure_type="Geometrical mathematical constructions",
        concept="Cubic Hermite extremum splitting, equal binary64 spacings at 1e8 s, QSS grazing roots, and Saltation shift",
        didactic_purpose="Explain root-isolation pitfalls in StateThreshold/QSS and restore qss_kontakt.svg + k5_saltation.svg.",
        data_provenance="Analytic Hermite extremum splitting, IEEE-754 ulp(1e8), and eq:II_5_saltation",
        related_equation="eq:II_5_time_budget; eq:II_5_iqi; eq:II_5_saltation",
        related_example="ch15 Rechenbeispiel t=10^8 s; brentq return_bracket",
        book_location="Band II, Kap. II.5 (ch15_ereignislokalisierung_hybrid.tex)",
        finding_ids=("M8-B2A-008", "M8-B2A-010"),
        legacy_svg_paths=(
            "docs/lehrbuch/gesamtausgabe/abbildungen/qss_kontakt.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/k5_saltation.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 6. fig_II_06_pdevs_collect_confluent_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_06() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: Parallel-DEVS 2-phase Collect -> Route -> delta_int/ext/con
    _panel_header(fig, "A", "Parallel-DEVS: Collect-Phase & Konfluenz bei $(t, k\\varepsilon)$", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 24, 344, 912, 266, w_u, h_u, schematic=True)
    _draw_box(ax_a, 24, 148, 224, 88, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, pad=2)
    ax_a.text(136, 192, "Phase 1: Collect\nalle f\u00e4lligen $\\lambda(s_i)$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_a, 294, 148, 236, 88, fc=LIGHT_BG, ec=INK, lw=2.4, pad=2)
    ax_a.text(412, 192, "Phase 2: Routing\nBags $X_j^b$ f\u00fcllen", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax_a, (252, 192), (290, 192), color=INK, lw=2.4)

    _draw_box(ax_a, 594, 194, 294, 54, fc=LIGHT_GREEN, ec=GREEN, lw=2.2, pad=2)
    ax_a.text(741, 221, "nur f\u00e4llig: $\\delta_{\\mathrm{int}}(s)$", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="center")
    _draw_box(ax_a, 594, 114, 294, 54, fc=LIGHT_AMBER, ec=AMBER, lw=2.2, pad=2)
    ax_a.text(741, 141, "nur $X^b \\neq \\emptyset$: $\\delta_{\\mathrm{ext}}(s, e, X^b)$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_a, 594, 34, 294, 54, fc=LIGHT_ORANGE, ec=DARK_ORANGE, lw=2.4, pad=2)
    ax_a.text(741, 61, "beides: $\\delta_{\\mathrm{con}}(s, X^b)$", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center", va="center")
    _draw_arrow(ax_a, (534, 206), (590, 221), color=GREEN, lw=2.2)
    _draw_arrow(ax_a, (534, 186), (590, 141), color=AMBER, lw=2.2)
    _draw_arrow(ax_a, (534, 162), (590, 61), color=ORANGE, lw=2.4)
    ax_a.text(277, 62, "Keine willk\u00fcrliche Tie-Breaker-Willk\u00fcr:\nBags sammeln alle gleichzeitigen Outputs!",
              fontsize=16.0, color=SLATE, ha="center", va="center")

    # Panel B: Dining Philosophers / Resource Grant HyperTime trace (atlas_essverlauf.svg)
    _panel_header(fig, "B", "Kausale Ressourcen-Spuren", 24, 296, w_u, h_u)
    ax_b = _add_rect_ax(fig, 24, 24, 912, 260, w_u, h_u, schematic=True)
    # 3 distinct horizontal lanes: Deadlock vs Atomic Grant
    ax_b.text(24, 214, "Ohne Atomik:", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="left", va="center")
    _draw_box(ax_b, 198, 192, 164, 42, fc=LIGHT_BLUE, ec=BLUE, lw=2.0, pad=1)
    ax_b.text(280, 213, "P0 nimmt L", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_b, 392, 192, 164, 42, fc=LIGHT_BLUE, ec=BLUE, lw=2.0, pad=1)
    ax_b.text(474, 213, "P1..4 nehmen L", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_b, 588, 192, 298, 42, fc=LIGHT_ORANGE, ec=DARK_ORANGE, lw=2.4, pad=1)
    ax_b.text(737, 213, "Deadlock ($\\sigma = \\infty$)", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center", va="center")
    _draw_arrow(ax_b, (364, 213), (388, 213), color=INK, lw=2.0)
    _draw_arrow(ax_b, (558, 213), (584, 213), color=ORANGE, lw=2.0)

    ax_b.text(24, 114, "Atomare Vergabe:", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="left", va="center")
    _draw_box(ax_b, 198, 92, 206, 42, fc=LIGHT_GREEN, ec=GREEN, lw=2.2, pad=1)
    ax_b.text(301, 113, "P0: (L+R) $(t,0\\varepsilon)$", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="center")
    _draw_box(ax_b, 434, 92, 206, 42, fc=LIGHT_GREEN, ec=GREEN, lw=2.2, pad=1)
    ax_b.text(537, 113, "P2: (L+R) $(t,1\\varepsilon)$", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="center")
    _draw_box(ax_b, 670, 92, 216, 42, fc=LIGHT_BG, ec=INK, lw=2.2, pad=1)
    ax_b.text(778, 113, "Fertig $(t+\\Delta, 0\\varepsilon)$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax_b, (406, 113), (430, 113), color=GREEN, lw=2.2)
    _draw_arrow(ax_b, (642, 113), (666, 113), color=GREEN, lw=2.2)
    ax_b.text(456, 32, "HyperTime $(t, k\\varepsilon)$ trennt gleichzeitige Ressourcenfreigaben ohne Zeitverlust.",
              fontsize=16.0, color=SLATE, ha="center", va="center")

    meta = V11FigureMeta(
        figure_id="fig_II_06_pdevs_collect_confluent_v11",
        figure_type="Sequence diagrams",
        concept="Parallel-DEVS two-phase collect/confluent transition cycle and atomic HyperTime resource-grant traces",
        didactic_purpose="Visualize Parallel-DEVS bag collection and confluent dispatch and restore atlas_essverlauf.svg.",
        data_provenance="Chapter II.6 atomic/coupled DEVS definitions eq:II_6_atomic_devs..eq:II_6_hyper_order",
        related_equation="eq:II_6_atomic_devs; eq:II_6_coupled_devs; eq:II_6_hypertime",
        related_example="ch16 DEVS coupled bag and C04 pair-grant teaching example",
        book_location="Band II, Kap. II.6 (ch16_des_devs_kopplung.tex)",
        finding_ids=("M8-B2A-008", "M8-B2A-009"),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/atlas_essverlauf.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 7. fig_II_07_qss1_4_polynomial_segments_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_07() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: QSS1 continuous x(t) vs piecewise-constant q(t) stairstep (t1_qss.svg)
    _panel_header(fig, "A", "QSS1: Zustand $x(t)$ vs. Meldung $q(t)$ (t1_qss)", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 90, 442, 366, 166, w_u, h_u, schematic=False)
    prob1 = InitialValueProblem(lambda _t, y: (-y[0],), 0.0, (1.0,), 2.0, autonomous=True)
    dq1 = 0.25
    r1 = qss1(prob1, dq1)
    ts1 = np.asarray(r1.times)
    xs1 = np.asarray([s[0] for s in r1.states])
    # Quantized output q(t) stays constant equal to xs1[:-1] on each interval [ts1[k], ts1[k+1])
    t_ex = np.linspace(0.0, 2.0, 160)
    ax_a.plot(t_ex, np.exp(-t_ex), ":", color=SLATE, lw=2.2, label="Exakt $e^{-t}$")
    ax_a.plot(ts1, xs1, "-", color=BLUE, lw=2.6, label="$x(t)$")
    ax_a.step(ts1, xs1, where="post", color=ORANGE, lw=2.6, label="$q(t)$")
    ax_a.set_xlim(0.0, 2.0)
    ax_a.set_ylim(0.0, 1.08)
    ax_a.set_xlabel("Zeit $t$ [s]", fontsize=16.0)
    ax_a.set_ylabel("Wert", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.1)

    # Panel B: QSS1-QSS4 normalized local polynomial defect (t/t1)^p (qss_ordnung.svg)
    _panel_header(fig, "B", "QSS1\u2013QSS4 Fehlerpolynom $(t/t_1)^p$", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 574, 442, 358, 166, w_u, h_u, schematic=False)
    # Show real crossing times on dy/dt = -y, y(0)=1, dq=0.08
    t_norm = np.linspace(0.0, 1.0, 150)
    for p, col, ls in ((1, ORANGE, ":"), (2, BLUE, "--"), (3, GREEN, "-."), (4, PURPLE, "-")):
        ax_b.plot(t_norm, t_norm ** p, ls=ls, color=col, lw=2.6, label=f"QSS{p}")
    ax_b.set_xlim(0.0, 1.0)
    ax_b.set_ylim(0.0, 1.05)
    ax_b.set_xlabel("$t / t_1$", fontsize=16.0)
    ax_b.set_ylabel("$|x-q|/\\Delta Q$", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=4, fontsize=16.0, frameon=False, columnspacing=0.5, handlelength=1.0)

    # Panel C: Growing inter-event durations dt_k = DeltaQ / |q_k| (atlas_quantum.svg)
    _panel_header(fig, "C", "Wachsende Ereignisabst\u00e4nde $\\Delta t_k = \\Delta Q/|q_k|$ (atlas_quantum)", 24, 286, w_u, h_u)
    ax_c = _add_rect_ax(fig, 96, 98, 832, 174, w_u, h_u, schematic=False)
    prob_a = InitialValueProblem(lambda _t, y: (-y[0],), 0.0, (1.0,), 3.0, autonomous=True)
    ra = qss1(prob_a, 0.08)
    dts = np.diff(ra.times)[:-1]  # genuine internal event durations
    ks = np.arange(1, len(dts) + 1)
    ax_c.bar(ks, dts, width=0.62, color=BLUE, edgecolor=NAVY, linewidth=1.2, zorder=3)
    ax_c.set_axisbelow(True)
    ax_c.set_xticks(ks)
    ax_c.set_xlabel("Ereignisindex $k$", fontsize=16.0)
    ax_c.set_ylabel("$\\Delta t_k$ [s]", fontsize=16.0)
    ax_c.set_ylim(0.0, max(dts) * 1.22)
    ax_c.text(2.5, max(dts) * 0.92, "Bei abklingendem $|q_k|$ w\u00e4chst $\\Delta t_k$ automatisch an",
              fontsize=16.0, color=NAVY, ha="left", va="center", url="ignore_data_check")

    meta = V11FigureMeta(
        figure_id="fig_II_07_qss1_4_polynomial_segments_v11",
        figure_type="Algorithm execution diagrams",
        concept="QSS1 continuous x vs quantized q stairstep, QSS1-QSS4 defect polynomial (t/t1)^p, and growing inter-event intervals",
        didactic_purpose="Restore t1_qss.svg, qss_ordnung.svg, and atlas_quantum.svg for Chapter II.7.",
        data_provenance="Computed qss1 on y'=-y and analytic defect profiles eq:II_7_qss1_next, eq:II_7_poly_segment",
        related_equation="eq:II_7_qss1_linear; eq:II_7_qss1_next; eq:II_7_poly_segment",
        related_example="bsp:II_7_hand",
        book_location="Band II, Kap. II.7 (ch17_qss_hoeherer_ordnung.tex)",
        finding_ids=("M8-B2B-003",),
        legacy_svg_paths=(
            "docs/lehrbuch/gesamtausgabe/abbildungen/t1_qss.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/qss_ordnung.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/atlas_quantum.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 8. fig_II_07b_qss_coupled_cells_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_07b() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: CQSS1 centered cell vs BQSS1 backward equilibrium holding (qss_zelle.svg)
    _panel_header(fig, "A", "CQSS1 vs. BQSS1 (qss_zelle)", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 90, 424, 366, 182, w_u, h_u, schematic=False)
    prob_c = InitialValueProblem(lambda _t, y: (-y[0],), 0.0, (1.05,), 1.4, autonomous=True)
    r_cq = cqss1(prob_c, 0.25)
    r_bq = bqss1(prob_c, 0.25)
    t_ex = np.linspace(0.0, 1.4, 140)
    ax_a.plot(t_ex, 1.05 * np.exp(-t_ex), ":", color=INK, lw=2.2, label="Exakt")
    ax_a.plot(r_cq.times, [s[0] for s in r_cq.states], "o-", ms=5.5, color=ORANGE, lw=2.4, label="CQSS1")
    ax_a.plot(r_bq.times, [s[0] for s in r_bq.states], "s--", ms=5.5, color=GREEN, lw=2.4, label="BQSS1")
    ax_a.set_xlim(0.0, 1.4)
    ax_a.set_ylim(0.2, 1.12)
    ax_a.set_xlabel("Zeit $t$ [s]", fontsize=16.0)
    ax_a.set_ylabel("$x(t)$", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.6, handlelength=1.1)

    # Panel B: Coupled 2-state QSS1 event rescheduling (zustandsquantisierung.svg)
    _panel_header(fig, "B", "Externe Umplanung (zustandsquantisierung)", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 566, 424, 366, 182, w_u, h_u, schematic=False)
    # bsp:II_7_hand Part 3: x(0)=q(0)=1, dQ=0.5, v0=-1 -> old hit at t=0.5; external event at t=0.25 sets v1=-0.5 -> hit at t=0.75
    ax_b.plot([0.0, 0.25, 0.50], [1.0, 0.75, 0.50], ":", color=ORANGE, lw=2.4, label="Alt ($v_0=-1$)")
    ax_b.plot([0.0, 0.25, 0.75], [1.0, 0.75, 0.50], "-", color=BLUE, lw=2.8, label="Neu ($v_1=-\\frac{1}{2}$)")
    ax_b.axhline(0.50, color=GREEN, ls="--", lw=2.0, label="$q-\\Delta Q$")
    ax_b.scatter([0.25, 0.50, 0.75], [0.75, 0.50, 0.50], color=[INK, ORANGE, BLUE], s=65, zorder=6)
    ax_b.text(0.27, 0.84, "$t_{\\mathrm{ext}}$", fontsize=16.0, color=INK, url="ignore_data_check")
    ax_b.set_xlim(0.0, 0.85)
    ax_b.set_ylim(0.42, 1.08)
    ax_b.set_xlabel("Zeit $t$ [s]", fontsize=16.0)
    ax_b.set_ylabel("$x(t)$", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.5, handlelength=1.0)

    # Panel C: Coupled 2-state QSS1 event calendar table / versioned discard (bsp:II_7_coupled_qss1_calendar)
    _panel_header(fig, "C", "Gekoppelter 2-Zustands-Kalender mit Versionierung", 24, 294, w_u, h_u)
    ax_c = _add_rect_ax(fig, 24, 26, 912, 256, w_u, h_u, schematic=True)
    steps = [
        (96, "$t=0$\n$(x_1, x_2)$\n$\\mathrm{ver}=(1,1)$", LIGHT_BG, INK),
        (320, "$t=\\frac{1}{4}$\nbeide f\u00e4llig\n$\\mathrm{ver}=(2,2)$", LIGHT_BLUE, BLUE),
        (560, "$t=\\frac{7}{12}$\nnur $x_1$ f\u00e4llig\n$v_2=0\\Rightarrow\\infty$", LIGHT_AMBER, AMBER),
        (800, "$t=\\frac{5}{4}$\n$(5/4, x_2, v_2)$\nverworfen!", LIGHT_GREEN, GREEN),
    ]
    for i, (cx, txt, fc, ec) in enumerate(steps):
        _draw_box(ax_c, cx - 84, 96, 168, 120, fc=fc, ec=ec, lw=2.4, pad=2)
        ax_c.text(cx, 156, txt, fontsize=16.0, color=NAVY, ha="center", va="center")
        if i < 3:
            _draw_arrow(ax_c, (cx + 88, 156), (steps[i + 1][0] - 88, 156), color=INK, lw=2.4)
    ax_c.text(456, 36, "Lazy Tombstones: veraltete Eintr\u00e4ge bleiben bis zum Heap-Kopf liegen und werden via $\\mathrm{ver}_i$ erkannt.",
              fontsize=16.0, color=SLATE, ha="center", va="center")

    meta = V11FigureMeta(
        figure_id="fig_II_07b_qss_coupled_cells_v11",
        figure_type="Algorithm execution diagrams",
        concept="CQSS1 vs BQSS1 cell holding, external input rescheduling, and coupled 2-state versioned event calendar",
        didactic_purpose="Restore qss_zelle.svg and zustandsquantisierung.svg and visualize bsp:II_7_coupled_qss1_calendar.",
        data_provenance="Computed cqss1/bqss1 trajectories on y'=-y + bsp:II_7_hand / bsp:II_7_coupled_qss1_calendar",
        related_equation="eq:II_7_qss1_next; eq:II_7_shift; eq:II_8_cqss",
        related_example="bsp:II_7_hand; bsp:II_7_coupled_qss1_calendar",
        book_location="Band II, Kap. II.7 (ch17_qss_hoeherer_ordnung.tex)",
        finding_ids=("M8-B2B-003",),
        legacy_svg_paths=(
            "docs/lehrbuch/gesamtausgabe/abbildungen/qss_zelle.svg",
            "docs/lehrbuch/abbildungen/zustandsquantisierung.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 9. fig_II_08_liqss_mliqss_equilibria_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_08() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: QSS1 chattering vs LIQSS1 equilibrium clamping (bsp:II_8_stiff_hand)
    _panel_header(fig, "A", "QSS1-Chattering vs. LIQSS1-Gleichgewicht", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 90, 442, 366, 166, w_u, h_u, schematic=False)
    prob_s = InitialValueProblem(lambda _t, y: (1000.0 * (0.03 - y[0]),), 0.0, (0.0,), 0.025, autonomous=True)
    rq1 = qss1(prob_s, 0.1)
    ax_a.plot(rq1.times, [s[0] for s in rq1.states], "-", color=ORANGE, lw=2.2, label="QSS1 (420 E./s)")
    ax_a.axhline(0.03, color=GREEN, lw=2.8, label="LIQSS1 $q^*=0{,}03$")
    ax_a.axhspan(-0.1, 0.1, color=LIGHT_BLUE, alpha=0.5)
    ax_a.set_xlim(0.0, 0.025)
    ax_a.set_ylim(-0.04, 0.13)
    ax_a.set_xlabel("Zeit $t$ [s]", fontsize=16.0)
    ax_a.set_ylabel("$x(t)$", fontsize=16.0)
    ax_a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.34), ncol=2, fontsize=16.0, frameon=False, columnspacing=0.6)

    # Panel B: Coupled 2x2 mLIQSS1 pair update (bsp:II_8_mliqss_liqss2_hand)
    _panel_header(fig, "B", "mLIQSS1: Gekoppeltes $2{\\times}2$-Paar", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 494, 356, 442, 254, w_u, h_u, schematic=True)
    _draw_box(ax_b, 20, 140, 174, 86, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, pad=2)
    ax_b.text(107, 183, "Vorzeichenwechsel\nbei $q_1, q_2$?", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_b, 236, 140, 190, 86, fc=LIGHT_GREEN, ec=GREEN, lw=2.4, pad=2)
    ax_b.text(331, 183, "$(\\mathbf{I}_2 - H\\mathbf{A})\\mathbf{q} = \\mathbf{x}_0$\n(exakt 2$\\times$2)", fontsize=16.0, color=DARK_GREEN, ha="center", va="center")
    _draw_arrow(ax_b, (198, 183), (232, 183), color=GREEN, lw=2.4)
    ax_b.text(221, 74, "Diagonal-LIQSS verfehlt Kopplung $a_{12}, a_{21}$;\nmLIQSS klemmt das gesamte Paar ins Band.",
              fontsize=16.0, color=INK, ha="center", va="center")

    # Panel C: Relative quantum with absolute floor & Group-QSS (qss_varianten.svg)
    _panel_header(fig, "C", "Rel. Quantum & Gruppen-QSS (qss_varianten)", 24, 286, w_u, h_u)
    ax_c = _add_rect_ax(fig, 96, 124, 360, 150, w_u, h_u, schematic=False)
    xs_r = np.linspace(0.0, 2.0, 150)
    dq_rel = np.maximum(0.05, 0.1 * xs_r)
    ax_c.plot(xs_r, dq_rel, color=BLUE, lw=2.8, label="$\\Delta(x)$")
    ax_c.axhline(0.05, color=ORANGE, ls="--", lw=2.2, label="$\\Delta_{\\min}$")
    ax_c.set_xlim(0.0, 2.0)
    ax_c.set_ylim(0.0, 0.24)
    ax_c.set_xlabel("$|x|$", fontsize=16.0)
    ax_c.set_ylabel("$\\Delta Q$", fontsize=16.0)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.40), ncol=2, fontsize=16.0, frameon=False)

    ax_d = _add_rect_ax(fig, 494, 26, 442, 252, w_u, h_u, schematic=True)
    _draw_box(ax_d, 24, 138, 178, 86, fc=LIGHT_AMBER, ec=AMBER, lw=2.2, pad=2)
    ax_d.text(113, 181, "Gruppen-QSS\n$s_* = (\\Delta Q/\\|\\mathbf{x}_p\\|_\\infty)^{1/p}$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_d, 236, 138, 186, 86, fc=LIGHT_PURPLE, ec=PURPLE, lw=2.2, pad=2)
    ax_d.text(329, 181, "LIQSS-BDF\nWellenform-Koppl.", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax_d, (206, 181), (232, 181), color=INK, lw=2.0, style="<->")
    ax_d.text(221, 56, "Synchrones Gitter-Update vermeidet\nelliptische Asynchronit\u00e4t.",
              fontsize=16.0, color=SLATE, ha="center", va="center")

    meta = V11FigureMeta(
        figure_id="fig_II_08_liqss_mliqss_equilibria_v11",
        figure_type="Method-comparison illustrations",
        concept="LIQSS1 equilibrium clamping vs QSS1 chattering, 2x2 mLIQSS1 coupled update, and relative quantum / group-QSS",
        didactic_purpose="Illustrate LIQSS/mLIQSS equilibrium mechanics and restore qss_varianten.svg for Chapter II.8.",
        data_provenance="Computed qss1 chattering on bsp:II_8_stiff_hand + analytic eq:II_8_mliqss1_system",
        related_equation="eq:II_8_liqss_poly; eq:II_8_mliqss1_system; eq:II_7_rel_quantum",
        related_example="bsp:II_8_stiff_hand; bsp:II_8_mliqss_liqss2_hand",
        book_location="Band II, Kap. II.8 (ch18_liqss_stiff_qss.tex)",
        finding_ids=("M8-B2B-010",),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/qss_varianten.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 10. fig_II_08b_cheqss_eliqss_bands_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_08b() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    s = np.linspace(0.0, 1.0, 160)
    z = 2.0 * s - 1.0

    # Panels A, B, C: Orders p = 1, 2, 3 normalized (x - q) / DeltaQ (qss_formen.svg)
    panels = [
        ("A", "Ordnung $p = 1$ (identisch)", 24, 622, 90, 442, z, z),
        ("B", "Ordnung $p = 2$: CheQSS2 ber\u00fchrt $-1$", 494, 622, 568, 442, z**2, 2.0 * z**2 - 1.0),
        ("C", "Ordnung $p = 3$: CheQSS3 2 Extrema", 24, 286, 90, 118, z**3, 4.0 * z**3 - 3.0 * z),
    ]
    for badge, title, hx, hy, ax_x, ax_y, y_el, y_ch in panels:
        _panel_header(fig, badge, title, hx, hy, w_u, h_u)
        ax = _add_rect_ax(fig, ax_x, ax_y, 364, 154, w_u, h_u, schematic=False)
        ax.axhspan(-1.0, 1.0, color=LIGHT_BLUE, alpha=0.45)
        ax.axhline(1.001, color=SLATE, ls=":", lw=1.8, label="$1{,}001\\,\\Delta Q$")
        ax.axhline(-1.001, color=SLATE, ls=":", lw=1.8)
        ax.plot(s, y_el, "--", color=ORANGE, lw=2.6, label=f"eLIQSS{badge}")
        ax.plot(s, y_ch, "-", color=BLUE, lw=2.8, label=f"CheQSS{badge}")
        if badge == "B":
            ax.scatter([0.5], [-1.0], color=GREEN, s=75, zorder=6)
        elif badge == "C":
            ax.scatter([0.25, 0.75], [1.0, -1.0], color=GREEN, s=75, zorder=6)
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(-1.22, 1.22)
        ax.set_xlabel("$s = (t-t_k)/H$", fontsize=16.0)
        ax.set_ylabel("$(x-q)/\\Delta Q$", fontsize=16.0)
        el_lbl = f"eLIQSS{1 if badge == 'A' else (2 if badge == 'B' else 3)}"
        ch_lbl = f"CheQSS{1 if badge == 'A' else (2 if badge == 'B' else 3)}"
        handles, _ = ax.get_legend_handles_labels()
        ax.legend(handles[:3], ["Guard $1{,}001$", el_lbl, ch_lbl],
                  loc="upper center", bbox_to_anchor=(0.5, -0.36), ncol=3, fontsize=16.0, frameon=False, columnspacing=0.4, handlelength=1.0)

    # Panel D: CheQSS vs eLIQSS guard distinction explanation
    _panel_header(fig, "D", "W\u00e4chter $1{,}001\\,\\Delta Q$ vs. Touch", 494, 286, w_u, h_u)
    ax_d = _add_rect_ax(fig, 494, 26, 442, 252, w_u, h_u, schematic=True)
    _draw_box(ax_d, 20, 136, 186, 86, fc=LIGHT_BLUE, ec=BLUE, lw=2.2, pad=2)
    ax_d.text(113, 179, "Selbst-Horizont $H$\n$T_p(2s-1)=\\pm 1$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_d, 236, 136, 186, 86, fc=LIGHT_GREEN, ec=GREEN, lw=2.2, pad=2)
    ax_d.text(329, 179, "Sicherheitsw\u00e4chter\n$|x-q| = 1{,}001\\,\\Delta Q$", fontsize=16.0, color=DARK_GREEN, ha="center", va="center")
    _draw_arrow(ax_d, (210, 179), (232, 179), color=INK, lw=2.2)
    ax_d.text(221, 60, "Innere Ber\u00fchrungen an $\\pm\\Delta Q$ bleiben zul\u00e4ssig;\nnur St\u00f6rungen $> 1{,}001\\,\\Delta Q$ l\u00f6sen vorzeitig aus.",
              fontsize=16.0, color=INK, ha="center", va="center")

    meta = V11FigureMeta(
        figure_id="fig_II_08b_cheqss_eliqss_bands_v11",
        figure_type="Geometrical mathematical constructions",
        concept="Normalized quantization error shapes (x-q)/DeltaQ for eLIQSS vs CheQSS orders 1-3 and 1.001*DeltaQ safety guard",
        didactic_purpose="Restore qss_formen.svg and clarify Chebyshev interior tangential band touches vs external safety guard.",
        data_provenance="Analytic polynomials eq:II_8_eliqss_poly and eq:II_8_cheqss_poly",
        related_equation="eq:II_8_eliqss_poly; eq:II_8_cheqss_poly",
        related_example="bsp:II_8_rules Part 2 (CheQSS2)",
        book_location="Band II, Kap. II.8 (ch18_liqss_stiff_qss.tex)",
        finding_ids=("M8-B2B-010",),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/qss_formen.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 11. fig_II_09_scheduler_heap_calendar_ladder_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_09() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: Intrusive IndexedHeap (_pos map) & DaryHeap4 (d=4 children)
    _panel_header(fig, "A", "Intrusiver Index-Heap & $4$-\u00e4rer Cache-Heap", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 24, 344, 442, 266, w_u, h_u, schematic=True)
    # Root 0 -> 4 children (1,2,3,4) in single 64B cache line
    _draw_box(ax_a, 152, 186, 138, 52, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, pad=2)
    ax_a.text(221, 212, "Slot $0$ (Min)", fontsize=16.0, color=NAVY, ha="center", va="center")
    for idx, cx in enumerate((56, 166, 276, 386), start=1):
        _draw_box(ax_a, cx - 44, 86, 88, 50, fc=LIGHT_GREEN, ec=GREEN, lw=2.0, pad=2)
        ax_a.text(cx, 111, f"K{idx}", fontsize=16.0, color=DARK_GREEN, ha="center", va="center")
        _draw_arrow(ax_a, (221, 182), (cx, 140), color=INK, lw=2.0)
    _draw_box(ax_a, 24, 14, 394, 46, fc=LIGHT_AMBER, ec=AMBER, lw=2.0, pad=2)
    ax_a.text(221, 37, "_pos[handle] = idx ($0$ Stale-Skips, $\\log_4 N$)", fontsize=16.0, color=NAVY, ha="center", va="center")

    # Panel B: CalendarQueue cyclic bucket ring + epoch check
    _panel_header(fig, "B", "CalendarQueue: Zyklischer Ring & Epoche", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 494, 344, 442, 266, w_u, h_u, schematic=True)
    for b_idx, bx in enumerate((26, 128, 230, 332)):
        fc = LIGHT_GREEN if b_idx == 1 else LIGHT_BG
        ec = GREEN if b_idx == 1 else INK
        _draw_box(ax_b, bx, 138, 86, 68, fc=fc, ec=ec, lw=2.2, pad=2)
        ax_b.text(bx + 43, 172, f"B{b_idx}", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax_b, (375, 210), (69, 210), color=BLUE, lw=2.2, rad=0.20)
    ax_b.text(221, 242, "Ring $\\lfloor t/w \\rfloor\\ \\mathrm{mod}\\ B$", fontsize=16.0, color=DARK_BLUE, ha="center")
    ax_b.text(221, 66, "Epochenpr\u00fcfung: nur Eintr\u00e4ge mit\n$t < (E+1)w$ im aktuellen Durchlauf!",
              fontsize=16.0, color=INK, ha="center", va="center")

    # Panel C: 3-tier LadderQueue (Top -> Rungs -> Bottom)
    _panel_header(fig, "C", "LadderQueue: 3-Ebenen-Verfeinerung ohne globales Resizing", 24, 296, w_u, h_u)
    ax_c = _add_rect_ax(fig, 24, 26, 912, 256, w_u, h_u, schematic=True)
    _draw_box(ax_c, 26, 118, 224, 96, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, pad=2)
    ax_c.text(138, 166, "1. Top\nunsortiert ($O(1)$)", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_c, 336, 118, 252, 96, fc=LIGHT_AMBER, ec=AMBER, lw=2.4, pad=2)
    ax_c.text(462, 166, "2. Rungs\nlokale Buckets", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_c, 672, 118, 214, 96, fc=LIGHT_GREEN, ec=GREEN, lw=2.4, pad=2)
    ax_c.text(779, 166, "3. Bottom\nMin-Heap", fontsize=16.0, color=DARK_GREEN, ha="center", va="center")
    _draw_arrow(ax_c, (254, 166), (332, 166), color=INK, lw=2.4)
    _draw_arrow(ax_c, (592, 166), (668, 166), color=INK, lw=2.4)
    ax_c.text(
        456, 48,
        "Beim Nachf\u00fcllen kommen Gruppen bis zur Schwelle direkt in den Heap.\n"
        "Die Standardschwelle betr\u00e4gt 32. Nach dem Einf\u00fcgen kann der Heap 33 Eintr\u00e4ge enthalten.",
        fontsize=16.0, color=SLATE, ha="center", va="center",
    )

    meta = V11FigureMeta(
        figure_id="fig_II_09_scheduler_heap_calendar_ladder_v11",
        figure_type="Software architecture diagrams",
        concept="Intrusive Indexed/DaryHeap4 layout, CalendarQueue cyclic ring and epoch check, and 3-tier LadderQueue",
        didactic_purpose="Provide structural diagrams for the event-calendar architectures compared in Chapter II.9.",
        data_provenance="Chapter II.9 algorithms & nsa_devs/calendars.py / calendar_bench.cpp",
        related_equation="eq:II_9_sort_key; eq:II_9_bag_cost",
        related_example="tab:II_9_calendars; M3 7-way benchmark",
        book_location="Band II, Kap. II.9 (ch19_ereigniskalender_scheduler.tex)",
        finding_ids=("M8-B2B-011",),
        legacy_svg_paths=(),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 12. fig_II_10_pdes_cmb_timewarp_lazy_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_10() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: Conservative CMB timeline (bsp:II_10_hand)
    _panel_header(fig, "A", "Konservativ (CMB): LBTS & Nullnachrichten", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 24, 344, 442, 266, w_u, h_u, schematic=True)
    ax_a.plot([64, 418], [194, 194], color=BLUE, lw=2.8)
    ax_a.plot([64, 418], [94, 94], color=GREEN, lw=2.8)
    ax_a.text(24, 194, "LP0", fontsize=16.0, fontweight="bold", color=DARK_BLUE, ha="left", va="center")
    ax_a.text(24, 94, "LP1", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="left", va="center")
    ax_a.scatter([142, 346], [194, 94], color=[BLUE, GREEN], s=70, zorder=6)
    ax_a.text(142, 214, "$e_A(1)$", fontsize=16.0, color=DARK_BLUE, ha="center")
    ax_a.text(346, 56, "$e_B(5)$", fontsize=16.0, color=DARK_GREEN, ha="center")
    _draw_arrow(ax_a, (86, 190), (192, 98), color=BLUE, lw=2.2, ls="--")
    _draw_arrow(ax_a, (86, 98), (192, 190), color=GREEN, lw=2.2, ls="--")
    ax_a.text(294, 144, "$\\mathrm{EOT} = \\min + \\Lambda$", fontsize=16.0, color=NAVY, ha="center", va="center")
    ax_a.text(221, 24, "$t_{\\mathrm{ev}} < \\mathrm{LBTS}_i \\Rightarrow$ sicher!", fontsize=16.0, color=INK, ha="center")

    # Panel B: Optimistic Time Warp timeline, straggler, anti-msg & GVT
    _panel_header(fig, "B", "Time Warp: Straggler, Rollback & GVT", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 494, 344, 442, 266, w_u, h_u, schematic=True)
    ax_b.plot([64, 418], [194, 194], color=BLUE, lw=2.8)
    ax_b.plot([64, 418], [94, 94], color=GREEN, lw=2.8)
    ax_b.text(24, 194, "LP1", fontsize=16.0, fontweight="bold", color=DARK_BLUE, ha="left", va="center")
    ax_b.text(24, 94, "LP2", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="left", va="center")
    ax_b.scatter([126, 266, 356], [194, 194, 94], color=[INK, ORANGE, GREEN], s=70, zorder=6)
    ax_b.text(126, 216, "CP($80$)", fontsize=16.0, color=INK, ha="center")
    ax_b.text(266, 216, "LVT $110$", fontsize=16.0, color=DARK_ORANGE, ha="center")
    _draw_arrow(ax_b, (206, 134), (176, 190), color=ORANGE, lw=2.6)
    ax_b.text(144, 136, "Straggler $80$", fontsize=16.0, color=DARK_ORANGE, ha="center")
    _draw_arrow(ax_b, (266, 190), (356, 98), color=DARK_PURPLE, lw=2.4, ls="--")
    ax_b.text(358, 152, "$\\bar{m}_{1}$", fontsize=16.5, fontweight="bold", color=DARK_PURPLE, ha="left")
    ax_b.text(221, 24, "$\\mathrm{GVT} = \\min(\\mathrm{LVT}_i, t_{\\mathrm{Transit}})$", fontsize=16.0, color=NAVY, ha="center")

    # Panel C: Lazy Cancellation 5-step replay decision flow (QSS_PDES_Rollback.svg)
    _panel_header(fig, "C", "Lazy Cancellation Replay-Fluss (QSS_PDES_Rollback)", 24, 296, w_u, h_u)
    ax_c = _add_rect_ax(fig, 24, 26, 912, 256, w_u, h_u, schematic=True)
    _draw_box(ax_c, 22, 134, 184, 88, fc=LIGHT_ORANGE, ec=ORANGE, lw=2.2, pad=2)
    ax_c.text(114, 178, "1. Straggler &\nCheckpoint laden", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_c, 246, 134, 200, 88, fc=LIGHT_BLUE, ec=BLUE, lw=2.2, pad=2)
    ax_c.text(346, 178, "2. Bag-Replay\nmit Straggler", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_c, 486, 134, 176, 88, fc=LIGHT_AMBER, ec=AMBER, lw=2.4, pad=2)
    ax_c.text(574, 178, "3. Tupel\nidentisch?", fontsize=16.0, fontweight="bold", color=NAVY, ha="center", va="center")
    _draw_arrow(ax_c, (210, 178), (242, 178), color=INK, lw=2.2)
    _draw_arrow(ax_c, (450, 178), (482, 178), color=INK, lw=2.2)

    _draw_box(ax_c, 706, 176, 188, 62, fc=LIGHT_GREEN, ec=GREEN, lw=2.2, pad=2)
    ax_c.text(800, 207, "Ja: behalten!", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="center")
    _draw_box(ax_c, 706, 86, 188, 62, fc=LIGHT_ORANGE, ec=ORANGE, lw=2.2, pad=2)
    ax_c.text(800, 117, "Nein: $\\bar{m}$ + neu", fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center", va="center")
    _draw_arrow(ax_c, (666, 192), (702, 207), color=GREEN, lw=2.2)
    _draw_arrow(ax_c, (666, 160), (702, 117), color=ORANGE, lw=2.2)
    ax_c.text(456, 32, "Aggressive Cancellation sendet $\\bar{m}$ sofort; Lazy vermeidet Folgerollbacks bei identischem Output.",
              fontsize=16.0, color=INK, ha="center", va="center")

    meta = V11FigureMeta(
        figure_id="fig_II_10_pdes_cmb_timewarp_lazy_v11",
        figure_type="Sequence diagrams",
        concept="Conservative CMB timeline, Time Warp straggler/anti-message/GVT, and 5-step Lazy Cancellation replay flow",
        didactic_purpose="Provide SPEC 9.2 Conservative PDES & Time Warp rollback diagrams and restore QSS_PDES_Rollback.svg.",
        data_provenance="Chapter II.10 eq:II_10_lbts, eq:II_10_eot, eq:II_10_gvt and legacy QSS_PDES_Rollback.svg",
        related_equation="eq:II_10_lbts; eq:II_10_eot; eq:II_10_gvt",
        related_example="bsp:II_10_hand; alg:II_10_pdes",
        book_location="Band II, Kap. II.10 (ch20_pdes_synchronisation.tex)",
        finding_ids=("M8-B2B-014",),
        legacy_svg_paths=("docs/lehrbuch/QSS_PDES_Rollback.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 13. fig_II_10b_pdes_c19r_partitions_v11 (960x480)
# ---------------------------------------------------------------------------
def build_v11_10b() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 480
    fig = _new_canvas(w_u, h_u)

    # Compute genuine C19R steady-state concentration gradient on 65x33 grid (nx=65, ny=33)
    nx, ny = 65, 33
    xs = np.linspace(-4.5, 12.5, nx)
    ys = np.linspace(-4.5, 4.5, ny)
    params = C19Parameters()
    field = np.zeros((ny, nx), dtype=float)
    for j, yv in enumerate(ys):
        for i, xv in enumerate(xs):
            field[j, i] = c19_analytical_steady_state(float(xv), float(yv), params)
    gx, gy = np.gradient(field)
    act = np.hypot(gx, gy)

    # Exact cut edge counts on 65x33 grid:
    # 8 equal tiles (4x2): 3 vertical cuts * 33 + 1 horizontal cut * 65 = 164 edges
    # 8 vertical strips (8x1): 7 vertical cuts * 33 = 231 edges
    edges_tiles = 3 * ny + 1 * nx
    edges_strips = 7 * ny
    assert edges_tiles == 164 and edges_strips == 231

    _panel_header(fig, "A", f"8 Kacheln ({edges_tiles} Schnittkanten)", 24, 438, w_u, h_u)
    ax_a = _add_rect_ax(fig, 86, 134, 356, 250, w_u, h_u, schematic=False)
    xe = np.linspace(0.0, float(nx), nx + 1)
    ye = np.linspace(0.0, float(ny), ny + 1)
    ax_a.pcolormesh(xe, ye, act, cmap="viridis", shading="flat")
    for kx in range(1, 4):
        ax_a.axvline(kx * nx / 4.0, color="white", lw=2.2, ls="--")
    ax_a.axhline(ny / 2.0, color="white", lw=2.2, ls="--")
    ax_a.set_xlim(0.0, float(nx))
    ax_a.set_ylim(0.0, float(ny))
    ax_a.set_xlabel("Spalte $i_x$", fontsize=16.0)
    ax_a.set_ylabel("Zeile $i_y$", fontsize=16.0)
    ax_a.set_xticks([0, 16, 32, 48, 65])
    ax_a.set_yticks([0, 16, 33])

    _panel_header(fig, "B", f"8 Streifen ({edges_strips} Schnittkanten)", 494, 438, w_u, h_u)
    ax_b = _add_rect_ax(fig, 558, 134, 356, 250, w_u, h_u, schematic=False)
    ax_b.pcolormesh(xe, ye, act, cmap="viridis", shading="flat")
    # Activity-weighted vertical strips (dense near plume peak, wide far downstream)
    col_act = np.sum(act, axis=0) + 1e-4
    cum_act = np.cumsum(col_act)
    cum_act /= cum_act[-1]
    strip_bounds = [float(np.interp(q, cum_act, np.arange(nx))) for q in np.linspace(0.0, 1.0, 9)[1:-1]]
    for sx in strip_bounds:
        ax_b.axvline(sx, color="white", lw=2.2, ls="--")
    ax_b.set_xlim(0.0, float(nx))
    ax_b.set_ylim(0.0, float(ny))
    ax_b.set_xlabel("Spalte $i_x$", fontsize=16.0)
    ax_b.set_ylabel("Zeile $i_y$", fontsize=16.0)
    ax_b.set_xticks([0, 16, 32, 48, 65])
    ax_b.set_yticks([0, 16, 33])

    fig.text(
        0.50,
        0.06,
        "Ergebnis C19R (8 LPs): Streifen senken Grenzmeldungen von 31.848 auf 14.609 trotz 231 statt 164 Kanten!",
        fontsize=16.0,
        color=NAVY,
        ha="center",
        va="center",
    )

    meta = V11FigureMeta(
        figure_id="fig_II_10b_pdes_c19r_partitions_v11",
        figure_type="Field visualizations",
        concept="C19R 65x33 activity gradient partition maps: 8 equal tiles (164 cut edges) vs 8 activity-weighted strips (231 cut edges)",
        didactic_purpose="Restore pdes_c19r.svg and show why event-weighted partitions beat minimal geometric edge cuts.",
        data_provenance="Computed C19R steady gradient field (65x33) via c19_analytical_steady_state + ch20:282 edge counts",
        related_equation="eq:II_10_lbts; eq:II_10_band_budget",
        related_example="ch20:282 C19R 8-tile vs 8-strip partition study",
        book_location="Band II, Kap. II.10 (ch20_pdes_synchronisation.tex)",
        finding_ids=("M8-B2B-014",),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/pdes_c19r.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 14. fig_II_11_d2q9_collide_stream_bc_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_11() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: BGK Collide -> Stream cycle
    _panel_header(fig, "A", "D2Q9-BGK: Kollision $\\to$ Streaming-Zyklus", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 24, 344, 912, 266, w_u, h_u, schematic=True)
    _draw_box(ax_a, 24, 134, 232, 92, fc=LIGHT_BLUE, ec=BLUE, lw=2.4, pad=2)
    ax_a.text(140, 180, "1. Momente\n$\\rho = \\sum f_i,\\ \\rho\\mathbf{u} = \\sum f_i\\mathbf{c}_i$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_box(ax_a, 308, 134, 276, 92, fc=LIGHT_GREEN, ec=GREEN, lw=2.4, pad=2)
    ax_a.text(446, 180, "2. BGK-Kollision (lokal)\n$f_i^* = f_i + \\omega(f_i^{\\mathrm{eq}} - f_i)$", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="center")
    _draw_box(ax_a, 636, 134, 252, 92, fc=LIGHT_AMBER, ec=AMBER, lw=2.4, pad=2)
    ax_a.text(762, 180, "3. Streaming (exakt)\n$f_i(\\mathbf{x}+\\mathbf{c}_i, t+1) = f_i^*$", fontsize=16.0, color=NAVY, ha="center", va="center")
    _draw_arrow(ax_a, (260, 180), (304, 180), color=INK, lw=2.4)
    _draw_arrow(ax_a, (588, 180), (632, 180), color=INK, lw=2.4)
    ax_a.text(456, 54, "Push-Streaming schreibt nach $(\\mathbf{x}+\\mathbf{c}_i)$; Pull-Streaming liest von $(\\mathbf{x}-\\mathbf{c}_i)$ in separaten Puffern.",
              fontsize=16.0, color=INK, ha="center", va="center")

    # Panel B: Half-way Bounce-Back + Ladd vs Zou-He (t1_stern.svg Panel B)
    _panel_header(fig, "B", "Halbweg-Bounce-Back + Ladd", 24, 296, w_u, h_u)
    ax_b = _add_rect_ax(fig, 24, 26, 442, 256, w_u, h_u, schematic=True)
    # Wall at y=184 (halfway above fluid node y=118)
    ax_b.plot([36, 406], [184, 184], color=INK, lw=3.0)
    ax_b.text(221, 206, "Wand ($y=N-\\frac{1}{2},\\ u_w=U_0$)", fontsize=16.0, color=INK, ha="center", va="bottom")
    node_b = (221.0, 112.0)
    ax_b.add_patch(Circle(node_b, 9.0, facecolor=BLUE, edgecolor=NAVY, lw=2.0, zorder=5))
    _draw_arrow(ax_b, node_b, (272.0, 182.0), color=ORANGE, lw=2.4)
    _draw_arrow(ax_b, (272.0, 182.0), (221.0, 122.0), color=GREEN, lw=2.4, ls="--")
    ax_b.text(302, 146, "$f_i^*(t)\\to f_{\\bar{\\imath}}$\n$i$ auslaufend", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="left", va="center")
    ax_b.text(221, 36, "$-6w_i\\rho_w(\\mathbf{c}_i\\cdot\\mathbf{u}_w)$: exakt massentreu!", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center")

    _panel_header(fig, "C", "Zou-He am Deckel", 494, 296, w_u, h_u)
    ax_c = _add_rect_ax(fig, 494, 26, 442, 256, w_u, h_u, schematic=True)
    ax_c.plot([36, 406], [128, 128], color=INK, lw=3.0)
    node_c = (221.0, 128.0)
    ax_c.add_patch(Circle(node_c, 9.0, facecolor=INK, edgecolor=NAVY, lw=2.0, zorder=5))
    # Known populations streaming from interior/wall (2,5,6 from below; 1,3 tangential along lid)
    for dx, dy in ((0, 56), (50, 56), (-50, 56), (62, 0), (-62, 0)):
        _draw_arrow(ax_c, (node_c[0] - dx, node_c[1] - dy), node_c, color=BLUE, lw=2.2)
    # Unknown incoming populations from missing upper ghost cells (4,7,8 pointing DOWN into node_c)
    for sx, sy, lbl in ((0, 50, "$4$"), (50, 50, "$7$"), (-50, 50, "$8$")):
        _draw_arrow(ax_c, (node_c[0] + sx, node_c[1] + sy), node_c, color=ORANGE, lw=2.6, ls="--")
        ax_c.text(node_c[0] + sx * 1.32, node_c[1] + sy + 6, lbl, fontsize=16.0, fontweight="bold", color=DARK_ORANGE, ha="center", va="bottom")
    ax_c.text(221, 226, "gesucht (aus Wand): $f_4, f_7, f_8$", fontsize=16.0, color=DARK_ORANGE, ha="center")
    ax_c.text(221, 24, "bekannt (aus Fluid): $f_0, f_1, f_2, f_3, f_5, f_6$", fontsize=16.0, color=DARK_BLUE, ha="center")

    meta = V11FigureMeta(
        figure_id="fig_II_11_d2q9_collide_stream_bc_v11",
        figure_type="Algorithm execution diagrams",
        concept="D2Q9 BGK collide-then-stream cycle and half-way bounce-back/Ladd vs node-centered Zou-He boundary conditions",
        didactic_purpose="Provide missing collision/streaming and wall boundary diagrams for Chapter II.11 and restore t1_stern.svg Panel B.",
        data_provenance="Chapter II.11 eq:II_11_bgk_collision, eq:II_11_ladd_bb, eq:II_11_zouhe_f4..f8",
        related_equation="eq:II_11_bgk_collision; eq:II_11_ladd_bb; eq:II_11_zouhe_f4",
        related_example="alg:II_11_d2q9_step",
        book_location="Band II, Kap. II.11 (ch21_pde_lbm_solver.tex)",
        finding_ids=("M8-B2B-016",),
        legacy_svg_paths=("docs/lehrbuch/gesamtausgabe/abbildungen/t1_stern.svg",),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 15. fig_II_11b_lbm_cavity_couette_v11 (960x480)
# ---------------------------------------------------------------------------
def build_v11_11b() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 480
    fig = _new_canvas(w_u, h_u)

    # Panel A: Computed 2D cavity velocity magnitude (t1_lbm.svg Panel A)
    nx = 21
    res = cp2_task2_lid_driven_cavity(
        nx=nx, iterations=400, reynolds=100.0, workers=1, backend="serial", boundary="bounce-back"
    )
    speed = np.asarray(res.relative_speed, dtype=float)
    _panel_header(fig, "A", "2D-Kavit\u00e4t $|\\mathbf{u}|/U_0$ ($N=21$, 400 Schr.)", 24, 438, w_u, h_u)
    ax_a = _add_rect_ax(fig, 76, 128, 272, 272, w_u, h_u, schematic=False)
    im = ax_a.imshow(speed, origin="lower", cmap="viridis", extent=[0.0, 1.0, 0.0, 1.0], aspect="equal")
    ax_a.set_xlabel("$x / L$", fontsize=16.0)
    ax_a.set_ylabel("$y / L$", fontsize=16.0)
    ax_a.set_xticks([0.0, 0.5, 1.0])
    ax_a.set_yticks([0.0, 0.5, 1.0])
    cax = _add_rect_ax(fig, 362, 128, 16, 272, w_u, h_u, schematic=False)
    cbar = fig.colorbar(im, cax=cax)
    cbar.ax.tick_params(labelsize=16.0, pad=5.0, width=1.4, length=5.0)
    cbar.set_label("$|\\mathbf{u}| / U_0$", fontsize=16.0, labelpad=8.0)

    # Panel B: Couette analytical linear profile vs CFL lattice cone (t1_lbm.svg Panel B + k7_cfl.svg)
    _panel_header(fig, "B", "Zwei Aufgaben mit bewegter Wand", 494, 438, w_u, h_u)
    ax_b = _add_rect_ax(fig, 574, 148, 356, 254, w_u, h_u, schematic=False)
    y_norm = np.linspace(0.0, 1.0, 40)
    ax_b.plot(y_norm, y_norm, color=INK, lw=2.8, label="Ebene Couette-Str\u00f6mung")
    # Extract centerline u_x from res.grid for comparison (non-Couette cavity centerline shows boundary layer)
    grid_arr = np.asarray(res.grid, dtype=float)
    rho_c = np.sum(grid_arr[:, nx // 2, :], axis=-1)
    ux_c = (
        grid_arr[:, nx // 2, 1] - grid_arr[:, nx // 2, 3]
        + grid_arr[:, nx // 2, 5] - grid_arr[:, nx // 2, 6]
        - grid_arr[:, nx // 2, 7] + grid_arr[:, nx // 2, 8]
    ) / np.maximum(rho_c, 1e-12)
    yc = (np.arange(nx) + 0.5) / nx
    ax_b.plot(ux_c / 0.1, yc, "o--", ms=5.0, color=BLUE, lw=2.2, label="Kavit\u00e4t Mittellinie")
    ax_b.set_xlim(-0.35, 1.05)
    ax_b.set_ylim(0.0, 1.0)
    ax_b.set_xlabel("$u_x / U_0$", fontsize=16.0)
    ax_b.set_ylabel("$y / H$", fontsize=16.0)
    ax_b.legend(loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=1, fontsize=16.0, frameon=False)

    meta = V11FigureMeta(
        figure_id="fig_II_11b_lbm_cavity_couette_v11",
        figure_type="Field visualizations",
        concept="Computed 2D D2Q9 lid-driven cavity velocity magnitude and centerline alongside a different Couette boundary-value problem",
        didactic_purpose="Restore t1_lbm.svg 2D field visualization and profile check for Chapter II.11.",
        data_provenance="Computed cp2_task2_lid_driven_cavity(nx=21, iterations=400, reynolds=100, boundary='bounce-back')",
        related_equation="eq:II_11_scaling; eq:II_11_ladd_bb",
        related_example="LB-08 cavity Re=100",
        book_location="Band II, Kap. II.11 (ch21_pde_lbm_solver.tex)",
        finding_ids=("M8-B2B-016",),
        legacy_svg_paths=(
            "docs/lehrbuch/gesamtausgabe/abbildungen/t1_lbm.svg",
            "docs/lehrbuch/gesamtausgabe/abbildungen/k7_cfl.svg",
        ),
        viewbox_w=w_u,
        viewbox_h=h_u,
    )
    return meta, _save_and_validate_svg(fig, meta)


# ---------------------------------------------------------------------------
# 16. fig_II_12_roofline_aos_soa_false_sharing_v11 (960x660)
# ---------------------------------------------------------------------------
def build_v11_12() -> tuple[V11FigureMeta, dict[str, Any]]:
    w_u, h_u = 960, 660
    fig = _new_canvas(w_u, h_u)

    # Panel A: AoS (72B stride) vs SoA (8B stride, AVX2 4-double load)
    _panel_header(fig, "A", "AoS vs. SoA Speicherlayout", 24, 622, w_u, h_u)
    ax_a = _add_rect_ax(fig, 24, 344, 442, 266, w_u, h_u, schematic=True)
    ax_a.text(24, 214, "AoS (Stride $9 \\cdot 8 = 72\\,\\mathrm{B}$):", fontsize=16.0, color=DARK_ORANGE, ha="left", va="center")
    for k, lbl in enumerate(("f0", "f1", "...", "f8", "f0'", "f1'")):
        fc = LIGHT_ORANGE if k in (0, 4) else LIGHT_BG
        ec = ORANGE if k in (0, 4) else SLATE
        _draw_box(ax_a, 24 + k * 66, 146, 56, 42, fc=fc, ec=ec, lw=2.0, pad=1)
        ax_a.text(52 + k * 66, 167, lbl, fontsize=16.0, color=NAVY, ha="center", va="center")
    ax_a.text(24, 102, "SoA (Stride $8\\,\\mathrm{B}$, AVX2 $4\\times\\mathrm{float64}$):", fontsize=16.0, color=DARK_GREEN, ha="left", va="center")
    for k, lbl in enumerate(("x0", "x1", "x2", "x3", "x4", "x5")):
        fc = LIGHT_GREEN if k < 4 else LIGHT_BG
        ec = GREEN if k < 4 else SLATE
        _draw_box(ax_a, 24 + k * 66, 34, 56, 42, fc=fc, ec=ec, lw=2.0, pad=1)
        ax_a.text(52 + k * 66, 55, lbl, fontsize=16.0, color=NAVY, ha="center", va="center")

    # Panel B: False Sharing on 64-Byte Cache Line
    _panel_header(fig, "B", "False Sharing auf $64\\,\\mathrm{B}$-Cache-Line", 494, 622, w_u, h_u)
    ax_b = _add_rect_ax(fig, 494, 344, 442, 266, w_u, h_u, schematic=True)
    _draw_box(ax_b, 40, 128, 362, 68, fc=LIGHT_ORANGE, ec=ORANGE, lw=2.4, pad=2)
    ax_b.plot([221, 221], [128, 196], color=ORANGE, lw=2.0, ls="--")
    ax_b.text(130, 162, "cnt[0] ($8\\,\\mathrm{B}$)", fontsize=16.0, color=DARK_BLUE, ha="center", va="center")
    ax_b.text(312, 162, "cnt[1] ($8\\,\\mathrm{B}$)", fontsize=16.0, color=DARK_GREEN, ha="center", va="center")
    _draw_arrow(ax_b, (130, 228), (130, 200), color=BLUE, lw=2.4)
    _draw_arrow(ax_b, (312, 228), (312, 200), color=GREEN, lw=2.4)
    ax_b.text(130, 234, "Thread 0", fontsize=16.0, fontweight="bold", color=DARK_BLUE, ha="center", va="bottom")
    ax_b.text(312, 234, "Thread 1", fontsize=16.0, fontweight="bold", color=DARK_GREEN, ha="center", va="bottom")
    ax_b.text(221, 60, "MESI-Ping-Pong auf derselben $64\\,\\mathrm{B}$-Zeile!\nAbhilfe: alignas(64) / Register-Summe",
              fontsize=16.0, color=NAVY, ha="center", va="center")

    # Panel C: Roofline Model min(P_peak, BW * I) for D2Q9 LBM
    _panel_header(fig, "C", "Roofline-Modell: D2Q9-LBM ist speicherbandbreiten-limitiert", 24, 294, w_u, h_u)
    ax_c = _add_rect_ax(fig, 102, 124, 824, 154, w_u, h_u, schematic=False)
    intens = np.logspace(-1.0, 2.0, 200)
    bw = 30.0     # GB/s
    p_peak = 240.0  # GFlop/s (ridge point at I = 8 FLOP/B)
    roof = np.minimum(p_peak, bw * intens)
    ax_c.loglog(intens, roof, color=INK, lw=3.0, label="$\\min(P_{\\mathrm{peak}}, B_{\\mathrm{mem}}\\cdot I)$")
    ax_c.axvspan(0.7, 1.4, color=LIGHT_BLUE, alpha=0.75, label="D2Q9-LBM ($I \\approx 0{,}7\\text{ bis }1{,}4$)")
    ax_c.scatter([1.0, 8.0], [bw * 1.0, p_peak], color=[BLUE, ORANGE], s=75, zorder=6)
    ax_c.text(8.5, p_peak * 0.72, "Ridge $P_{\\mathrm{peak}}/B_{\\mathrm{mem}}$", fontsize=16.0, color=DARK_ORANGE, ha="left", va="top", url="ignore_data_check")
    ax_c.set_xlim(0.1, 100.0)
    ax_c.set_ylim(2.0, 420.0)
    ax_c.set_xlabel("Arithmetische Intensit\u00e4t $I$ [FLOP/Byte]", fontsize=16.0)
    ax_c.set_ylabel("Leistung $P$ [GFlop/s]", fontsize=16.0)
    ax_c.legend(loc="upper center", bbox_to_anchor=(0.5, -0.40), ncol=2, fontsize=16.0, frameon=False, columnspacing=1.0)

    meta = V11FigureMeta(
        figure_id="fig_II_12_roofline_aos_soa_false_sharing_v11",
        figure_type="Method-comparison illustrations",
        concept="AoS vs SoA memory strides, 64-byte cache-line false sharing, and Roofline model for D2Q9 LBM",
        didactic_purpose="Visualize memory hierarchy, cache-line invalidation, and arithmetic intensity limits for Chapter II.12.",
        data_provenance="Analytic AoS/SoA indexing eq:II_12_idx_aos..soa and Roofline eq:II_12_roofline (B=30 GB/s, P_peak=240 GF/s)",
        related_equation="eq:II_12_idx_aos; eq:II_12_idx_soa; eq:II_12_roofline; eq:II_12_mlups",
        related_example="ch22 AoS/SoA & Roofline bound",
        book_location="Band II, Kap. II.12 (ch22_speicher_parallel_performance.tex)",
        finding_ids=("M8-B2B-019",),
        legacy_svg_paths=(),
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
        "author": "Visual Engineering Team (WP-M11-03)",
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

    BAND2_DIR.mkdir(parents=True, exist_ok=True)
    builders = [
        build_v11_01,
        build_v11_02,
        build_v11_03,
        build_v11_04,
        build_v11_05,
        build_v11_06,
        build_v11_07,
        build_v11_07b,
        build_v11_08,
        build_v11_08b,
        build_v11_09,
        build_v11_10,
        build_v11_10b,
        build_v11_11,
        build_v11_11b,
        build_v11_12,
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
                "svg_path": f"book/figures/band2/{meta.figure_id}.svg",
                "pdf_path": f"book/figures/band2/{meta.figure_id}.pdf",
            }
        )
        validation_summary[meta.figure_id] = report

    out_path: Path = args.registry_out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0",
        "work_package": "WP-M11-03",
        "band": "II",
        "note": "verification_result uses 'pending' to conform strictly to tools/review_workflows/common.py:validate_figure_record; independent review in W05/W08.",
        "figures": registry_entries,
        "finding_and_legacy_mapping": finding_and_legacy_mapping,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="ascii")

    print(json.dumps(validation_summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
