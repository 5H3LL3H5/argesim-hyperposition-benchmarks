"""Generate all Band III v11.0 didactic, architectural, and DID-001 SVG/PDF figures.

Includes:
- 10 canonical Neural Operator architecture diagrams (DID-004):
  FNO, TFNO, SFNO, UNO, UQNO, FNOGNO, GINO, LocalNO, CoDA-NO, ModalPhysicsOperator
- 2 supplemental literature diagrams (explicitly marked external literature):
  DPOT (Hao et al., ICML 2024), PCM-NO (arXiv:2611.19753 Preprint 2026)
- 8 Band III visual-engineering & DID-001 restoration diagrams:
  fig_III_00_band3_lesewege_v11, fig_III_01_evidence_gates_error_budget_v11,
  fig_III_01_dp_policy_tree_v11, fig_III_02_c12_gap_variants_v11,
  fig_III_03_des_microsteps_waitfor_v11, fig_III_04_c19r_grid_peaceman_v11,
  fig_III_05_cp2_stream_vorticity_v11, fig_III_11_mpc_receding_horizon_sampling_v11

All source files enforce strict 7-bit ASCII (umlauts via \\uXXXX escapes).
All SVGs use canonical book/figures/style.py tokens (#1D3240 ink + Okabe-Ito),
960x480 or 960x660 viewBox, >=16 unit text, non-color cues, and undergo
both XML/bbox validation and Matplotlib Agg renderer extent collision checks.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("SOURCE_DATE_EPOCH", "1795651200")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
from matplotlib.transforms import Bbox
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from argesim_benchmarks.models.c09_fuzzy_tanks import C09Controller, simulate_c09  # noqa: E402
from argesim_benchmarks.models.c12_collision import c12_task_a  # noqa: E402
from book.figures.style import (  # noqa: E402
    CREATOR_NAME,
    PALETTE,
    TEXTWIDTH_IN,
    apply_book_style,
    format_de_number,
)

OUT_DIR = Path(__file__).resolve().parent
LAB_CP2_DIR = REPO_ROOT / "labs" / "cp2_genauigkeit" / "results"

# Canonical role styles derived strictly from book/figures/style.py
ROLE_COLORS: dict[str, tuple[str, str]] = {
    "blue": ("#005587", "#EAF2F8"),
    "orange": ("#9A3412", "#FCEEE8"),
    "green": ("#065F46", "#EBF5F3"),
    "purple": ("#9F1239", "#F9EEF2"),
    "dark_purple": ("#882255", "#F5E6F0"),
    "amber": ("#92400E", "#FDF6E7"),
    "sky": ("#1E40AF", "#EDF7FD"),
    "indigo": (PALETTE["indigo"], "#EEEAF8"),
    "slate": ("#334155", "#F3F6F7"),
    "ink": (PALETTE["ink"], "#F5F7F8"),
    "navy": (PALETTE["navy"], "#EBF0F3"),
    "white": ("#334155", "#FFFFFF"),
}


def _color_hex(token: str) -> str:
    if token.startswith("#"):
        if token.lower() == "#000000":
            raise ValueError("Raw #000000 ink is forbidden; use PALETTE['ink'] (#1D3240)")
        return token
    if token in ROLE_COLORS:
        return ROLE_COLORS[token][0]
    if token in PALETTE:
        return PALETTE[token]
    raise ValueError(f"Unknown color token: {token}")


def _xml_escape_ascii(text: str) -> str:
    out: list[str] = []
    for ch in text:
        code = ord(ch)
        if ch == "&":
            out.append("&amp;")
        elif ch == "<":
            out.append("&lt;")
        elif ch == ">":
            out.append("&gt;")
        elif ch == '"':
            out.append("&quot;")
        elif ch == "'":
            out.append("&#39;")
        elif code > 0x7E:
            out.append(f"&#x{code:04X};")
        else:
            out.append(ch)
    return "".join(out)


@dataclass
class RectItem:
    x: float
    y: float
    w: float
    h: float
    fill: str
    stroke: str | None = None
    lw: float = 1.5
    rx: float = 8.0
    dashed: bool = False
    alpha: float = 1.0
    z: int = 1


@dataclass
class LineItem:
    pts: list[tuple[float, float]]
    color: str
    lw: float = 2.0
    dashed: bool = False
    dotted: bool = False
    arrow_end: bool = False
    arrow_start: bool = False
    z: int = 3


@dataclass
class CircleItem:
    cx: float
    cy: float
    r: float
    fill: str
    stroke: str
    lw: float = 1.8
    dashed: bool = False
    z: int = 3


@dataclass
class PolyItem:
    pts: list[tuple[float, float]]
    fill: str
    stroke: str
    lw: float = 1.2
    alpha: float = 0.85
    z: int = 2


@dataclass
class TextItem:
    x: float
    y: float
    text: str
    size: float = 16.0
    bold: bool = False
    color: str = "#1D3240"
    ha: str = "center"
    va: str = "middle"
    bg: str | None = None
    bg_stroke: str | None = None
    check_overlap: bool = True
    box_bounds: tuple[float, float, float, float] | None = None
    group: str = "body"
    z: int = 5


class DiagramCanvas:
    """Dual SVG (960x480 or 960x660) + Matplotlib vector PDF diagram builder."""

    def __init__(self, fig_id: str, width: int = 960, height: int = 480) -> None:
        if (width, height) not in ((960, 480), (960, 660)):
            raise ValueError(f"Unsupported viewBox {(width, height)}; expected 960x480 or 960x660")
        self.fig_id = fig_id
        self.width = width
        self.height = height
        self.rects: list[RectItem] = []
        self.lines: list[LineItem] = []
        self.circles: list[CircleItem] = []
        self.polys: list[PolyItem] = []
        self.texts: list[TextItem] = []
        # Subtle white background card inside full viewBox
        self.rects.append(
            RectItem(0, 0, width, height, fill="#FFFFFF", stroke=None, lw=0.0, rx=0.0, z=0)
        )

    def add_header(
        self,
        title: str,
        subtitle: str,
        badge: str | None = None,
        badge_role: str = "slate",
    ) -> None:
        if badge:
            stroke, fill = ROLE_COLORS[badge_role]
            bw = max(150.0, len(badge) * 11.6 + 26.0)
            bx = self.width - 24 - bw
            title_bounds: tuple[float, float, float, float] | None = (18.0, 12.0, bx - 26.0, 36.0)
            self.rects.append(RectItem(bx, 14, bw, 32, fill=fill, stroke=stroke, lw=1.6, rx=6.0, z=2))
            self.add_text(
                bx + bw / 2.0,
                30,
                badge,
                size=16,
                bold=True,
                color=stroke,
                ha="center",
                va="middle",
                box_bounds=(bx, 14, bw, 32),
                group="header",
            )
        else:
            title_bounds = None
        title_size = 18.5 if (badge and len(title) > 48) else 20.0
        self.add_text(
            24,
            30,
            title,
            size=title_size,
            bold=True,
            color=PALETTE["navy"],
            ha="left",
            va="middle",
            box_bounds=title_bounds,
            group="header",
        )
        self.add_text(24, 54, subtitle, size=16, bold=False, color=PALETTE["ink"], ha="left", va="middle", group="header")
        self.lines.append(LineItem([(24, 70), (self.width - 24, 70)], color=PALETTE["grid"], lw=1.5, z=1))

    def add_lane(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        role: str = "slate",
        dashed: bool = False,
        fill_override: str | None = None,
    ) -> None:
        stroke, fill = ROLE_COLORS[role]
        bg = fill_override if fill_override is not None else fill
        self.rects.append(RectItem(x, y, w, h, fill=bg, stroke=stroke, lw=1.6, rx=10.0, dashed=dashed, alpha=0.65, z=1))
        self.add_text(x + 12, y + 18, title, size=16, bold=True, color=stroke, ha="left", va="middle", group="lane")

    def add_box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        lines: tuple[str, ...] = (),
        role: str = "blue",
        dashed: bool = False,
        badge: str | None = None,
        title_size: float = 16.5,
        body_size: float = 16.0,
        badge_dx: float = 0.0,
        badge_dy: float = 0.0,
    ) -> tuple[float, float, float, float]:
        stroke, fill = ROLE_COLORS[role]
        self.rects.append(RectItem(x, y, w, h, fill=fill, stroke=stroke, lw=2.0, rx=9.0, dashed=dashed, z=2))
        if badge:
            stroke, fill = ROLE_COLORS[role]
            bw = max(62.0, len(badge) * 12.2 + 24.0)
            px = x + w - bw - 6 + badge_dx
            py = y - 12 + badge_dy
            ph_b = 24.0
            self.rects.append(RectItem(px, py, bw, ph_b, fill="#FFFFFF", stroke=stroke, lw=1.4, rx=5.5, z=4))
            self.add_text(
                px + bw / 2.0,
                y + badge_dy,
                badge,
                size=16.0,
                bold=True,
                color=stroke,
                ha="center",
                va="middle",
                box_bounds=(px, py, bw, ph_b),
                z=6,
            )

        all_lines = [(tln, True, title_size, PALETTE["navy"]) for tln in title.split("\n")] + [
            (ln, False, body_size, PALETTE["ink"]) for ln in lines
        ]
        n = len(all_lines)
        step = 22.0 if n <= 3 else 20.0
        total_h = (n - 1) * step
        start_y = y + h / 2.0 - total_h / 2.0 + (4.0 if badge and n >= 3 else 0.0)
        cx = x + w / 2.0
        for idx, (txt, is_b, sz, col) in enumerate(all_lines):
            self.add_text(
                cx,
                start_y + idx * step,
                txt,
                size=sz,
                bold=is_b,
                color=col,
                ha="center",
                va="middle",
                box_bounds=(x, y, w, h),
                z=5,
            )
        return (x, y, w, h)

    def add_arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        label: str | None = None,
        role: str = "ink",
        dashed: bool = False,
        label_dx: float = 0.0,
        label_dy: float = -14.0,
        ha: str = "center",
        lw: float = 2.2,
        label_bg: bool = True,
    ) -> None:
        col = _color_hex(role)
        self.lines.append(LineItem([(x1, y1), (x2, y2)], color=col, lw=lw, dashed=dashed, arrow_end=True, z=3))
        if label:
            mx = (x1 + x2) / 2.0 + label_dx
            my = (y1 + y2) / 2.0 + label_dy
            self.add_text(
                mx,
                my,
                label,
                size=16.0,
                bold=False,
                color=col,
                ha=ha,
                va="middle",
                bg="#FFFFFF" if label_bg else None,
                z=6,
            )

    def add_polyline(
        self,
        pts: list[tuple[float, float]],
        role: str = "ink",
        dashed: bool = False,
        dotted: bool = False,
        lw: float = 2.0,
        arrow_end: bool = False,
        label: str | None = None,
        label_pos: tuple[float, float] | None = None,
        label_ha: str = "center",
        label_bg: bool = True,
    ) -> None:
        col = _color_hex(role)
        self.lines.append(LineItem(pts, color=col, lw=lw, dashed=dashed, dotted=dotted, arrow_end=arrow_end, z=3))
        if label and label_pos:
            self.add_text(
                label_pos[0],
                label_pos[1],
                label,
                size=16.0,
                bold=False,
                color=col,
                ha=label_ha,
                va="middle",
                bg="#FFFFFF" if label_bg else None,
                z=6,
            )

    def add_circle(
        self,
        cx: float,
        cy: float,
        r: float,
        label: str | None = None,
        role: str = "blue",
        filled: bool = True,
        text_color: str | None = None,
        font_size: float = 16.0,
        dashed: bool = False,
    ) -> None:
        stroke, fill = ROLE_COLORS[role]
        self.circles.append(CircleItem(cx, cy, r, fill=fill if filled else "#FFFFFF", stroke=stroke, lw=2.0, dashed=dashed, z=3))
        if label:
            self.add_text(cx, cy, label, size=font_size, bold=True, color=text_color or stroke, ha="center", va="middle", z=6)

    def add_rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: str,
        stroke: str | None = None,
        lw: float = 1.2,
        rx: float = 4.0,
        dashed: bool = False,
        alpha: float = 1.0,
        z: int = 2,
    ) -> None:
        sc = _color_hex(stroke) if stroke else None
        if fill == "none":
            fc = "none"
        elif fill.startswith("#"):
            fc = fill
        else:
            fc = ROLE_COLORS[fill][1]
        self.rects.append(RectItem(x, y, w, h, fill=fc, stroke=sc, lw=lw, rx=rx, dashed=dashed, alpha=alpha, z=z))

    def add_poly(
        self,
        pts: list[tuple[float, float]],
        fill: str,
        stroke: str,
        lw: float = 1.2,
        alpha: float = 0.85,
        z: int = 2,
    ) -> None:
        fc = fill if fill.startswith("#") else ROLE_COLORS[fill][1]
        sc = _color_hex(stroke)
        self.polys.append(PolyItem(pts, fill=fc, stroke=sc, lw=lw, alpha=alpha, z=z))

    def add_text(
        self,
        x: float,
        y: float,
        text: str,
        size: float = 16.0,
        bold: bool = False,
        color: str = "#1D3240",
        ha: str = "center",
        va: str = "middle",
        bg: str | None = None,
        bg_stroke: str | None = None,
        check_overlap: bool = True,
        box_bounds: tuple[float, float, float, float] | None = None,
        group: str = "body",
        z: int = 5,
    ) -> None:
        if size < 16.0:
            raise ValueError(f"{self.fig_id}: text size {size} < 16.0 minimum for {text!r}")
        col = _color_hex(color)
        bgs = _color_hex(bg_stroke) if bg_stroke else None
        self.texts.append(
            TextItem(
                x=x,
                y=y,
                text=text,
                size=size,
                bold=bold,
                color=col,
                ha=ha,
                va=va,
                bg=bg,
                bg_stroke=bgs,
                check_overlap=check_overlap,
                box_bounds=box_bounds,
                group=group,
                z=z,
            )
        )

    def add_grammar_legend(self, y: float | None = None) -> None:
        ly = (self.height - 26.0) if y is None else y
        items = [
            ("blue", "Eingabe / Feld", False),
            ("orange", "Lernbar (Train)", False),
            ("green", "Fixe Physik / Norm", False),
            ("purple", "Ausgabe / UQ", False),
            ("slate", "Optional / Lit. (gestr.)", True),
        ]
        xs = [36, 210, 396, 588, 766]
        for x, (role, lbl, dashed) in zip(xs, items):
            stroke, fill = ROLE_COLORS[role]
            self.rects.append(RectItem(x, ly - 9, 20, 18, fill=fill, stroke=stroke, lw=1.6, rx=3.0, dashed=dashed, z=3))
            self.add_text(x + 28, ly, lbl, size=16.0, bold=False, color=PALETTE["ink"], ha="left", va="middle", group="legend")

    def to_svg_string(self) -> str:
        # Collect unique colors needing arrow markers
        arrow_colors: dict[str, str] = {}
        for ln in self.lines:
            if ln.arrow_end or ln.arrow_start:
                cid = ln.color.lstrip("#").lower()
                arrow_colors[ln.color] = f"{self.fig_id}_arr_{cid}"

        parts: list[str] = [
            '<?xml version="1.0" encoding="US-ASCII"?>',
            (
                f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'id="{self.fig_id}_svg" '
                f'viewBox="0 0 {self.width} {self.height}" '
                f'width="{self.width}" height="{self.height}" '
                f'font-family="DejaVu Sans, Noto Sans Display, Arial, sans-serif">'
            ),
            f'  <title id="{self.fig_id}_title">{_xml_escape_ascii(self.fig_id)}</title>',
            f'  <defs id="{self.fig_id}_defs">',
        ]
        for col, mid in sorted(arrow_colors.items()):
            parts.append(
                f'    <marker id="{mid}" viewBox="0 0 10 10" refX="8.5" refY="5" '
                f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            )
            parts.append(f'      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="{col}"/>')
            parts.append("    </marker>")
        parts.append("  </defs>")

        # Emit elements sorted by z-order
        uid = 0

        def next_id(prefix: str) -> str:
            nonlocal uid
            uid += 1
            return f"{self.fig_id}_{prefix}_{uid}"

        for r in sorted(self.rects, key=lambda item: item.z):
            dash = ' stroke-dasharray="6,4"' if r.dashed else ""
            stroke = f' stroke="{r.stroke}" stroke-width="{r.lw:.2f}"' if r.stroke else ' stroke="none"'
            alpha = f' fill-opacity="{r.alpha:.2f}"' if r.alpha < 1.0 else ""
            rx_attr = f' rx="{r.rx:.1f}" ry="{r.rx:.1f}"' if r.rx > 0.0 else ""
            parts.append(
                f'  <rect id="{next_id("rect")}" x="{r.x:.2f}" y="{r.y:.2f}" '
                f'width="{r.w:.2f}" height="{r.h:.2f}"{rx_attr} '
                f'fill="{r.fill}"{alpha}{stroke}{dash}/>'
            )

        for p in sorted(self.polys, key=lambda item: item.z):
            pts_str = " ".join(f"{px:.2f},{py:.2f}" for px, py in p.pts)
            parts.append(
                f'  <polygon id="{next_id("poly")}" points="{pts_str}" '
                f'fill="{p.fill}" fill-opacity="{p.alpha:.2f}" '
                f'stroke="{p.stroke}" stroke-width="{p.lw:.2f}"/>'
            )

        for c in sorted(self.circles, key=lambda item: item.z):
            dash = ' stroke-dasharray="6,4"' if c.dashed else ""
            parts.append(
                f'  <circle id="{next_id("circ")}" cx="{c.cx:.2f}" cy="{c.cy:.2f}" r="{c.r:.2f}" '
                f'fill="{c.fill}" stroke="{c.stroke}" stroke-width="{c.lw:.2f}"{dash}/>'
            )

        for ln in sorted(self.lines, key=lambda item: item.z):
            pts_str = " ".join(f"{px:.2f},{py:.2f}" for px, py in ln.pts)
            dash = ' stroke-dasharray="6,4"' if ln.dashed else (' stroke-dasharray="2,3"' if ln.dotted else "")
            mid = arrow_colors.get(ln.color, "")
            m_end = f' marker-end="url(#{mid})"' if ln.arrow_end else ""
            m_start = f' marker-start="url(#{mid})"' if ln.arrow_start else ""
            parts.append(
                f'  <polyline id="{next_id("line")}" points="{pts_str}" fill="none" '
                f'stroke="{ln.color}" stroke-width="{ln.lw:.2f}" stroke-linecap="round" '
                f'stroke-linejoin="round"{dash}{m_start}{m_end}/>'
            )

        anchor_map = {"left": "start", "center": "middle", "right": "end"}
        base_map = {"top": "hanging", "middle": "central", "bottom": "auto"}
        for t in sorted(self.texts, key=lambda item: item.z):
            if t.bg:
                # Approximate pill background so label over arrow stays crisp
                est_w = max(24.0, len(t.text) * t.size * 0.54 + 8.0)
                est_h = t.size + 4.0
                if t.ha == "center":
                    bx = t.x - est_w / 2.0
                elif t.ha == "left":
                    bx = t.x - 4.0
                else:
                    bx = t.x - est_w + 4.0
                by = t.y - est_h / 2.0
                bs = f' stroke="{t.bg_stroke}" stroke-width="1.0"' if t.bg_stroke else ' stroke="none"'
                parts.append(
                    f'  <rect id="{next_id("tbg")}" x="{bx:.2f}" y="{by:.2f}" '
                    f'width="{est_w:.2f}" height="{est_h:.2f}" rx="3.0" fill="{t.bg}"{bs}/>'
                )
            weight = ' font-weight="bold"' if t.bold else ""
            parts.append(
                f'  <text id="{next_id("txt")}" x="{t.x:.2f}" y="{t.y:.2f}" '
                f'font-size="{t.size:.1f}"{weight} fill="{t.color}" '
                f'text-anchor="{anchor_map[t.ha]}" dominant-baseline="{base_map[t.va]}">'
                f'{_xml_escape_ascii(t.text)}</text>'
            )

        parts.append("</svg>")
        return "\n".join(parts) + "\n"

    def render_pdf_and_validate(self, pdf_path: Path) -> dict[str, Any]:
        """Render exact primitives via Matplotlib, check Agg text bboxes, and write vector PDF."""
        apply_book_style(width_frac=1.0, aspect=self.height / self.width)
        width_in = TEXTWIDTH_IN
        height_in = width_in * (self.height / float(self.width))
        pt_per_svg = (width_in * 72.0) / float(self.width)

        fig = plt.figure(figsize=(width_in, height_in))
        ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
        ax.set_xlim(0.0, float(self.width))
        ax.set_ylim(float(self.height), 0.0)
        ax.set_axis_off()

        for r in sorted(self.rects, key=lambda item: item.z):
            if r.w == self.width and r.h == self.height and r.stroke is None:
                continue
            ls = "--" if r.dashed else "-"
            ec = r.stroke if r.stroke else "none"
            lw_pt = r.lw * pt_per_svg if r.stroke else 0.0
            if r.rx > 0.0:
                patch = FancyBboxPatch(
                    (r.x, r.y),
                    r.w,
                    r.h,
                    boxstyle=f"round,pad=0.0,rounding_size={r.rx:.2f}",
                    facecolor=r.fill,
                    edgecolor=ec,
                    linewidth=lw_pt,
                    linestyle=ls,
                    alpha=r.alpha,
                    zorder=r.z,
                )
            else:
                patch = Rectangle(
                    (r.x, r.y),
                    r.w,
                    r.h,
                    facecolor=r.fill,
                    edgecolor=ec,
                    linewidth=lw_pt,
                    linestyle=ls,
                    alpha=r.alpha,
                    zorder=r.z,
                )
            ax.add_patch(patch)

        for p in sorted(self.polys, key=lambda item: item.z):
            ax.add_patch(
                Polygon(
                    p.pts,
                    closed=True,
                    facecolor=p.fill,
                    edgecolor=p.stroke,
                    linewidth=p.lw * pt_per_svg,
                    alpha=p.alpha,
                    zorder=p.z,
                )
            )

        for c in sorted(self.circles, key=lambda item: item.z):
            ax.add_patch(
                Circle(
                    (c.cx, c.cy),
                    c.r,
                    facecolor=c.fill,
                    edgecolor=c.stroke,
                    linewidth=c.lw * pt_per_svg,
                    linestyle="--" if c.dashed else "-",
                    zorder=c.z,
                )
            )

        for ln in sorted(self.lines, key=lambda item: item.z):
            ls = "--" if ln.dashed else (":" if ln.dotted else "-")
            lw_pt = ln.lw * pt_per_svg
            if len(ln.pts) >= 2 and (ln.arrow_end or ln.arrow_start):
                if len(ln.pts) > 2:
                    xs = [pt[0] for pt in ln.pts[:-1]]
                    ys = [pt[1] for pt in ln.pts[:-1]]
                    ax.plot(xs, ys, color=ln.color, lw=lw_pt, ls=ls, solid_capstyle="round", zorder=ln.z)
                p_from = ln.pts[-2]
                p_to = ln.pts[-1]
                astyle = "<|-|>" if (ln.arrow_start and ln.arrow_end) else "-|>"
                arr = FancyArrowPatch(
                    p_from,
                    p_to,
                    arrowstyle=astyle,
                    mutation_scale=8.5 * pt_per_svg * 2.0,
                    color=ln.color,
                    linewidth=lw_pt,
                    linestyle=ls,
                    shrinkA=0.0,
                    shrinkB=0.0,
                    zorder=ln.z,
                )
                ax.add_patch(arr)
            else:
                xs = [pt[0] for pt in ln.pts]
                ys = [pt[1] for pt in ln.pts]
                ax.plot(xs, ys, color=ln.color, lw=lw_pt, ls=ls, solid_capstyle="round", zorder=ln.z)

        mpl_va_map = {"top": "top", "middle": "center", "bottom": "bottom"}
        text_artists: list[tuple[TextItem, Any]] = []
        for t in sorted(self.texts, key=lambda item: item.z):
            # Scale slightly (0.94) so DejaVu Sans PDF glyph widths match SVG cleanly
            fs_pt = t.size * pt_per_svg * 0.94
            bbox_kw = None
            if t.bg:
                bbox_kw = {
                    "boxstyle": "round,pad=0.14",
                    "facecolor": t.bg,
                    "edgecolor": t.bg_stroke if t.bg_stroke else "none",
                    "linewidth": 0.6 if t.bg_stroke else 0.0,
                }
            art = ax.text(
                t.x,
                t.y,
                t.text,
                fontsize=fs_pt,
                fontweight="bold" if t.bold else "normal",
                color=t.color,
                ha=t.ha,
                va=mpl_va_map[t.va],
                bbox=bbox_kw,
                zorder=t.z,
            )
            text_artists.append((t, art))

        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        fig_box = fig.bbox
        px_per_pt = fig.dpi / 72.0

        rendered_boxes: list[tuple[TextItem, Bbox]] = []
        inv_data = ax.transData.inverted()
        for t, art in text_artists:
            tb = art.get_window_extent(renderer)
            if (
                tb.x0 < fig_box.x0 - 1.0
                or tb.x1 > fig_box.x1 + 1.0
                or tb.y0 < fig_box.y0 - 1.0
                or tb.y1 > fig_box.y1 + 1.0
            ):
                raise RuntimeError(f"{self.fig_id}: text out of bounds: {t.text!r}")
            if t.box_bounds is not None:
                bx, by, bw, bh = t.box_bounds
                dx0, _ = inv_data.transform((tb.x0, tb.y0))
                dx1, _ = inv_data.transform((tb.x1, tb.y1))
                min_pad = 5.0 if t.z >= 6 else 3.0
                if dx0 < bx + min_pad or dx1 > bx + bw - min_pad:
                    raise RuntimeError(
                        f"{self.fig_id}: box text overflow ({dx1 - dx0:.1f} > {bw - 2 * min_pad:.1f}): {t.text!r}"
                    )
            rendered_boxes.append((t, tb))

        collisions = 0
        for i in range(len(rendered_boxes)):
            ti, bi = rendered_boxes[i]
            if not ti.check_overlap:
                continue
            for j in range(i + 1, len(rendered_boxes)):
                tj, bj = rendered_boxes[j]
                if not tj.check_overlap:
                    continue
                pad_px = 1.0 * px_per_pt
                if not (
                    bi.x1 + pad_px <= bj.x0
                    or bj.x1 + pad_px <= bi.x0
                    or bi.y1 + pad_px <= bj.y0
                    or bj.y1 + pad_px <= bi.y0
                ):
                    collisions += 1
                    raise RuntimeError(
                        f"{self.fig_id}: text overlap between {ti.text!r} and {tj.text!r}"
                    )

        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(
            pdf_path,
            format="pdf",
            metadata={
                "Creator": CREATOR_NAME,
                "CreationDate": None,
                "ModDate": None,
                "Title": self.fig_id,
            },
        )
        plt.close(fig)
        return {
            "width_pt": round(width_in * 72.0, 2),
            "height_pt": round(height_in * 72.0, 2),
            "text_count": len(rendered_boxes),
            "text_collisions": collisions,
        }


class PlotHelper:
    """Map real data coordinates into a DiagramCanvas sub-panel cleanly."""

    def __init__(
        self,
        dc: DiagramCanvas,
        x: float,
        y: float,
        w: float,
        h: float,
        xlim: tuple[float, float],
        ylim: tuple[float, float],
        title: str,
        xlabel: str,
        ylabel: str,
        xticks: list[tuple[float, str]] = (),
        yticks: list[tuple[float, str]] = (),
    ) -> None:
        self.dc = dc
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.x0, self.x1 = xlim
        self.y0, self.y1 = ylim

        dc.add_rect(x, y, w, h, fill="#FFFFFF", stroke=PALETTE["slate"], lw=1.5, rx=0.0, z=2)
        if title:
            dc.add_text(x + w / 2.0, y - 16.0, title, size=16.5, bold=True, color=PALETTE["navy"], ha="center", va="middle")
        dc.add_text(x + w / 2.0, y + h + 40.0, xlabel, size=16.0, bold=False, color=PALETTE["ink"], ha="center", va="middle")
        dc.add_text(x - 10.0, y - 20.0, ylabel, size=16.0, bold=False, color=PALETTE["ink"], ha="right", va="middle")

        for xv, lbl in xticks:
            px = self.tx(xv)
            dc.lines.append(LineItem([(px, y), (px, y + h)], color=PALETTE["grid"], lw=1.0, z=1))
            dc.lines.append(LineItem([(px, y + h), (px, y + h + 5)], color=PALETTE["slate"], lw=1.4, z=3))
            dc.add_text(px, y + h + 17.0, lbl, size=16.0, color=PALETTE["ink"], ha="center", va="middle")
        for yv, lbl in yticks:
            py = self.ty(yv)
            dc.lines.append(LineItem([(x, py), (x + w, py)], color=PALETTE["grid"], lw=1.0, z=1))
            dc.lines.append(LineItem([(x - 5, py), (x, py)], color=PALETTE["slate"], lw=1.4, z=3))
            dc.add_text(x - 9.0, py, lbl, size=16.0, color=PALETTE["ink"], ha="right", va="middle")

    def tx(self, xv: float) -> float:
        return self.x + (xv - self.x0) / (self.x1 - self.x0) * self.w

    def ty(self, yv: float) -> float:
        return self.y + self.h - (yv - self.y0) / (self.y1 - self.y0) * self.h

    def plot(
        self,
        xs: list[float] | np.ndarray,
        ys: list[float] | np.ndarray,
        role: str = "blue",
        lw: float = 2.2,
        dashed: bool = False,
        dotted: bool = False,
    ) -> None:
        pts = [(self.tx(float(xv)), self.ty(float(yv))) for xv, yv in zip(xs, ys)]
        self.dc.add_polyline(pts, role=role, lw=lw, dashed=dashed, dotted=dotted)


def validate_svg_file(svg_path: Path, expected_id: str) -> dict[str, Any]:
    raw = svg_path.read_text(encoding="ascii")
    if "#000000" in raw.lower():
        raise ValueError(f"{svg_path.name}: contains forbidden #000000 color")
    root = ET.fromstring(raw)
    vb = root.attrib.get("viewBox", "")
    if vb not in ("0 0 960 480", "0 0 960 660"):
        raise ValueError(f"{svg_path.name}: invalid viewBox {vb!r}")
    seen_ids: set[str] = set()
    min_fs = 999.0
    txt_cnt = 0
    for el in root.iter():
        eid = el.attrib.get("id")
        if eid:
            if eid in seen_ids:
                raise ValueError(f"{svg_path.name}: duplicate XML id {eid!r}")
            seen_ids.add(eid)
        if el.tag.endswith("text"):
            txt_cnt += 1
            fs = float(el.attrib.get("font-size", "0"))
            min_fs = min(min_fs, fs)
            if fs < 16.0:
                raise ValueError(f"{svg_path.name}: font-size {fs} < 16 on {''.join(el.itertext())!r}")
    if f"{expected_id}_svg" not in seen_ids:
        raise ValueError(f"{svg_path.name}: missing root id {expected_id}_svg")
    return {"viewBox": vb, "unique_ids": len(seen_ids), "svg_texts": txt_cnt, "min_font_size": min_fs}


# =============================================================================
# 10 Canonical Neural Operator Architecture Diagrams (DID-004)
# =============================================================================


def build_fno_arch() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_08_fno_architecture_v11", 960, 660)
    dc.add_header(
        "1. Fourier Neural Operator (FNO2d & FNO1d)",
        "Spektrale Faltung mit Zwei-Ecken-Indizierung, lokalem Skip & Residual-MLP",
        badge="ARCHITEKTUR | Familie 1",
        badge_role="blue",
    )
    # Main 2D lane
    dc.add_lane(24, 82, 912, 348, "FNO2d-Schichtpipeline (FNO-Spektralschicht: B=2, c_h=10, H=W=13, m1=m2=6)", role="blue")
    dc.add_box(40, 184, 140, 86, "Eingabe a(x)", ("(B, c_in, H, W)", "z.B. (2, 2, 13, 13)"), role="blue", badge="IN")
    dc.add_box(212, 184, 136, 86, "Lifting P", ("1x1 Conv2d", "(B, c_h, H, W)"), role="orange", badge="TRAIN")
    dc.add_arrow(180, 227, 212, 227, role="ink")

    # Spectral branch (top) + 1x1 Skip branch (middle-right, clear of row 2)
    dc.add_box(384, 134, 132, 78, "2D rfft2", ("(B, c_h, H, W_f)", "W_f = 7"), role="green", badge="FIX", badge_dx=2.0, badge_dy=-8.0)
    dc.add_box(544, 134, 174, 78, "Zwei-Ecken R1, R2", ("[:6,:6] & [-6:,:6]", "k1=6, k2=6: Null"), role="orange", badge="TRAIN", badge_dx=2.0, badge_dy=-8.0)
    dc.add_box(746, 134, 126, 78, "irfft2", ("(B, c_h, H, W)", "reell"), role="green", badge="FIX", badge_dx=2.0, badge_dy=-8.0)
    dc.add_box(494, 222, 196, 76, "Lokaler Skip W_l", ("1x1 Conv2d", "Gleichanteil / Rand"), role="orange", dashed=True, badge="SKIP")

    dc.add_polyline([(348, 212), (366, 212), (366, 173), (384, 173)], role="ink", arrow_end=True)
    dc.add_arrow(516, 173, 544, 173, role="ink")
    dc.add_arrow(718, 173, 746, 173, role="ink")
    dc.add_polyline([(348, 244), (366, 244), (366, 260), (494, 260)], role="orange", dashed=True, arrow_end=True)

    # Sum + MLP + Residual + GELU + Projection
    dc.add_circle(896, 228, 22, label="+", role="green")
    dc.add_polyline([(872, 173), (896, 173), (896, 206)], role="ink", arrow_end=True)
    dc.add_polyline([(690, 260), (896, 260), (896, 250)], role="orange", dashed=True, arrow_end=True)

    # Second row inside main lane: MLP+Residual GELU -> Proj Q & Spectral corner inset
    dc.add_box(40, 340, 248, 80, "2D-Halbraum W_f = 7", ("m1=6, m2=6 (14.400 Param.)", "Konjugiert-Symmetrie"), role="amber", badge="INSET")
    dc.add_box(314, 340, 166, 80, "1x1 MLP + Res.", ("GELU(MLP(y)+y)", "nur FNO2d"), role="orange", badge="TRAIN")
    dc.add_box(714, 340, 206, 80, "Projektion Q", ("c_h -> 2c_h -> c_out", "(2, 2, 13, 13)"), role="purple", badge="OUT")
    dc.add_polyline([(896, 250), (896, 320), (397, 320), (397, 340)], role="ink", arrow_end=True, label="y", label_pos=(736, 320))
    dc.add_polyline([(480, 380), (714, 380)], role="purple", arrow_end=True)

    # Lower lane: FNO1d variant
    dc.add_lane(24, 444, 912, 160, "FNO1d-Variante in operators.py (ohne Block-MLP)", role="indigo", dashed=True)
    dc.add_box(42, 488, 174, 86, "Eingabe (B, c_in, L)", ("1D Gitter N_x = 32", "Lift 1D -> c_h"), role="blue")
    dc.add_box(248, 488, 248, 86, "rfft + einsum(bim,iom)", ("erste m = min(k_max, L_f)", "ortho-Normierung"), role="orange")
    dc.add_box(528, 488, 184, 86, "irfft + 1D-Skip", ("direkt GELU(K + W)", "kein MLP-Block"), role="green")
    dc.add_box(744, 488, 176, 86, "Proj. Q -> c_out", ("19.857 Param. Std.", "Rollout: 19,67x"), role="purple")
    dc.add_arrow(216, 531, 248, 531, role="ink")
    dc.add_arrow(496, 531, 528, 531, role="ink")
    dc.add_arrow(712, 531, 744, 531, role="ink")

    dc.add_grammar_legend(632)
    return dc


def build_tfno_arch() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_08_tfno_architecture_v11", 960, 480)
    dc.add_header(
        "2. Tensorized FNO (TFNO2d): Tucker-Faktorisierung",
        "Geteilte reelle Faktoren U + komplexe Kerne C^(1/2) -> rekonstruiertes R^(s)",
        badge="ARCHITEKTUR | Familie 2",
        badge_role="orange",
    )
    dc.add_box(28, 130, 178, 114, "4 geteilte Faktoren", ("U_in (c_h x r_in)", "U_out (c_h x r_out)", "U_m1, U_m2 (reell)"), role="orange", badge="TRAIN")
    dc.add_box(28, 266, 178, 94, "2 komplexe Kerne", ("C^(1), C^(2)", "(r_in,r_out,r1,r2,2)"), role="orange", badge="TRAIN")

    dc.add_box(236, 190, 204, 110, "Tucker-Kontraktion", ("einsum('abcd,ia,ob,", "xc,yd->ioxy')", "baut R^(1), R^(2)"), role="amber", badge="REKONSTR.")
    dc.add_polyline([(206, 187), (220, 187), (220, 228), (236, 228)], role="orange", arrow_end=True)
    dc.add_polyline([(206, 313), (220, 313), (220, 264), (236, 264)], role="orange", arrow_end=True)

    dc.add_box(518, 148, 202, 108, "FNO2d-Spektralpfad", ("rfft2 -> R^(s) * x_ft", "-> irfft2 + Skip/MLP"), role="green", badge="PIPELINE")
    dc.add_arrow(440, 245, 518, 202, label="R^(s)", role="ink", label_dx=-4, label_dy=-24)

    dc.add_box(752, 148, 184, 108, "Ausgabe u_theta", ("(B, c_out, H, W)", "Transfer: 0,224"), role="purple", badge="OUT")
    dc.add_arrow(720, 202, 752, 202, role="purple")

    # Parameter savings + Peak memory warning boxes
    dc.add_box(
        506,
        290,
        430,
        118,
        "Parameter vs. Spitzen-Speicher (Laufzeit)",
        (
            "Rang (8,8,4,4), c_h=16: 4.416 vs. 65.536 (6,74 %)",
            "WARNUNG: R^(s) wird vor Faltung aufgebaut",
            "(keine fusionierte Kontraktion; 6,37 s vs. 4,36 s)",
        ),
        role="amber",
        dashed=True,
        badge="WARN",
    )
    dc.add_grammar_legend(448)
    return dc


def build_sfno_arch() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_08_sfno_architecture_v11", 960, 660)
    dc.add_header(
        "3. Spherical FNO (SFNO2d): Literatur-SHT vs. lokaler Prototyp",
        "Zugeordnete P_l^m (oben) gegen separierte P_l(cos theta) mit Trapezregel",
        badge="ARCHITEKTUR | Familie 3",
        badge_role="green",
    )
    # Upper literature lane
    dc.add_lane(24, 84, 912, 164, "Publizierte SHT-Referenz (Bonev et al. 2023) -- nicht im lokalen Prototyp", role="slate", dashed=True)
    dc.add_box(44, 130, 196, 94, "Kugelfeld S^2", ("Gauss-Legendre /", "Clenshaw-Curtis"), role="blue", dashed=True)
    dc.add_box(282, 130, 218, 94, "Volle SHT (P_l^m)", ("zugeordnete P_l^m(cos t)", "mit Kopplung |m| <= l"), role="green", dashed=True)
    dc.add_box(542, 130, 184, 94, "SO(3)-Kern R_l", ("m-unabh\u00e4ngige", "Modengewichte"), role="orange", dashed=True)
    dc.add_box(768, 130, 148, 94, "ISHT -> S^2", ("exakt rotations-", "\u00e4quivariant"), role="purple", dashed=True)
    dc.add_arrow(240, 177, 282, 177, role="slate", dashed=True)
    dc.add_arrow(500, 177, 542, 177, role="slate", dashed=True)
    dc.add_arrow(726, 177, 768, 177, role="slate", dashed=True)

    # Lower local prototype lane
    dc.add_lane(24, 268, 912, 336, "Lokaler PyTorch-Prototyp (SphericalHarmonicConv2d in operators.py)", role="blue")
    dc.add_box(40, 318, 152, 92, "L\u00e4ngen-rfft", ("(B, c_h, H, W)", "-> (B,c_h,H,W_f)"), role="green", badge="FIX")
    dc.add_box(220, 318, 224, 92, "Gew\u00f6hnliche P_l", ("theta_j = j*pi/(H+1)", "Trapez w_j=sin(t)*dt"), role="green", badge="QUAD")
    dc.add_box(472, 318, 224, 92, "Moden-Kern R_(l,m)", ("einsum(bilm,iolm->bolm)", "15.352 Param. (Studie)"), role="orange", badge="TRAIN")
    dc.add_box(724, 318, 194, 92, "Inv. P_l + irfft", ("+ 1x1 Skip + GELU", "-> (B, c_out, H, W)"), role="purple", badge="OUT")
    dc.add_arrow(192, 364, 220, 364, role="ink")
    dc.add_arrow(444, 364, 472, 364, role="ink")
    dc.add_arrow(696, 364, 724, 364, role="ink")

    dc.add_box(
        40,
        444,
        430,
        136,
        "Quadratur-Nachweis H = 4 (Trapezregel)",
        (
            "Randgewichte sin(0)=sin(pi)=0 (kein Clenshaw-C.)",
            "Fl\u00e4che: 2*pi*sum(w_j) = 12,1502 != 4*pi (12,5664)",
            "Gram-Produkt <P_0, P_2>_w = -0,08917 != 0",
        ),
        role="amber",
        badge="INSET",
    )
    dc.add_box(
        496,
        444,
        422,
        136,
        "Eigenschaften und Grenzen (Prototyp)",
        (
            "Nicht rotations\u00e4quivariant (fehlendes P_l^m)",
            "Punktweise GELU erzeugt neue Moden",
            "(Anti-Aliasing nicht garantiert)",
        ),
        role="orange",
        dashed=True,
        badge="LIMIT",
    )
    dc.add_grammar_legend(632)
    return dc


def build_uno_arch() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_08_uno_architecture_v11", 960, 480)
    dc.add_header(
        "4. U-shaped Neural Operator (UNO2d)",
        "Eine Grobstufe H_c = max(4, floor(H/2)), Encoder-Skip & GELU(2y)",
        badge="ARCHITEKTUR | Familie 4",
        badge_role="purple",
    )
    # U-shaped node layout: (44..220, y=96), (252..448, y=282), (512..708, y=282), (740..916, y=96)
    dc.add_box(36, 98, 198, 92, "Encoder enc1 (H, W)", ("Lift c_in -> c1", "FNO (use_mlp=False)"), role="blue", badge="ENC")
    dc.add_box(252, 276, 198, 96, "Down + Proj c2", ("bilinear -> H_c, W_c", "H_c=max(4,floor(H/2))"), role="green", badge="SCALE")
    dc.add_box(510, 276, 202, 96, "Bottleneck (c2=2c1)", ("halbe Moden (m/2)", "FNO + MLP (use_mlp)"), role="orange", badge="TRAIN")
    dc.add_box(734, 98, 198, 92, "Decoder dec1 + Proj", ("cat 3c1 -> c1 -> c_out", "GELU(2y) in enc/dec"), role="purple", badge="OUT")

    # Encoder skip across top
    dc.add_arrow(234, 144, 734, 144, label="Encoder-Skip h_enc (B, c1, H, W)", role="sky", dashed=True, label_dy=-14)
    # Downward path
    dc.add_polyline([(135, 190), (135, 324), (252, 324)], role="ink", arrow_end=True, label="c1", label_pos=(156, 256))
    # Bottleneck path
    dc.add_arrow(450, 324, 510, 324, label="c2=2c1", role="ink", label_dy=-14)
    # Upward path
    dc.add_polyline([(712, 324), (833, 324), (833, 190)], role="ink", arrow_end=True, label="bilinear + cat 3c1", label_pos=(800, 256))

    # Note box in bottom middle/left
    dc.add_box(252, 182, 460, 74, "Hinweis Prototyp vs. neuralop", ("Bilineare Skalierung ohne expliziten Anti-Aliasing-Filter", "enc1/dec1 setzen use_mlp=False (Identity) -> GELU(y+y)"), role="amber", dashed=True)
    dc.add_grammar_legend(448)
    return dc


def build_uqno_arch() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_08_uqno_architecture_v11", 960, 480)
    dc.add_header(
        "5. Uncertainty-Quantifying NO (UQNO2d)",
        "Zweikopf-FNO (mu, sigma) mit Gau\u00df-NLL & ConformalUQCalibrator",
        badge="ARCHITEKTUR | Familie 5",
        badge_role="purple",
    )
    dc.add_box(28, 166, 200, 96, "FNO2d-Rumpf", ("Eingang (B,c_in,H,W)", "-> (B, c_h, H, W)"), role="blue", badge="TRUNK")
    dc.add_box(264, 98, 196, 86, "Mittelwertkopf", ("1x1 Conv2d -> mu(x)", "forward() liefert nur mu"), role="orange", badge="MEAN")
    dc.add_box(264, 240, 196, 86, "Skalenkopf", ("softplus(h) + 1e-4", "sigma_eff >= 1e-6"), role="orange", badge="SCALE")

    dc.add_polyline([(228, 196), (244, 196), (244, 141), (264, 141)], role="ink", arrow_end=True)
    dc.add_polyline([(228, 232), (244, 232), (244, 283), (264, 283)], role="ink", arrow_end=True)

    dc.add_box(498, 98, 200, 86, "Training: Gau\u00df-NLL", ("0,5((y-mu)/sigma)^2", "+ log(sigma)"), role="amber", dashed=True, badge="TRAIN")
    dc.add_box(498, 240, 200, 86, "Kalibriersplit (N_cal)", ("s_i = |y-mu|/sigma_eff", "k = ceil((n+1)(1-a))"), role="green", badge="CAL")

    dc.add_arrow(460, 128, 498, 128, role="orange", dashed=True)
    dc.add_polyline([(460, 260), (484, 260), (484, 156), (498, 156)], role="orange", dashed=True, arrow_end=True)
    dc.add_polyline([(460, 152), (472, 152), (472, 266), (498, 266)], role="green", arrow_end=True)
    dc.add_arrow(460, 286, 498, 286, role="green")

    dc.add_box(734, 166, 202, 114, "Konformes Intervall", ("mu +/- q_hat * sigma", "sample_max / pixel_wise", "Austauschbarkeit n\u00f6tig"), role="purple", badge="OUT")
    dc.add_polyline([(698, 283), (716, 283), (716, 242), (734, 242)], role="green", arrow_end=True, label="q_hat", label_pos=(716, 304))
    dc.add_polyline([(460, 170), (480, 170), (480, 204), (734, 204)], role="ink", arrow_end=True, label="mu", label_pos=(598, 204))
    dc.add_polyline([(460, 310), (478, 310), (478, 338), (835, 338), (835, 280)], role="orange", arrow_end=True, label="sigma", label_pos=(640, 338))

    dc.add_box(28, 360, 908, 62, "Statistische Abgrenzung (Kap. III.9)", ("forward_with_uncertainty() -> (mu, sigma); In-Dist: 99,51 % pktw. / 69,57 % sim.; OOD: 85,44 %",), role="slate", dashed=True)
    dc.add_grammar_legend(448)
    return dc


def build_fnogno_arch() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_08_fnogno_architecture_v11", 960, 480)
    dc.add_header(
        "6. Fourier-Graph Neural Operator (FNOGNO)",
        "Punktwolke -> dichter cdist-Radiusgraph -> latentes FNO2d -> Abfragepunkte",
        badge="ARCHITEKTUR | Familie 6",
        badge_role="sky",
    )
    dc.add_box(28, 146, 174, 108, "Punktwolke", ("src_coords (B,N_s,2)", "src_feat (B,N_s,c_in)"), role="blue", badge="IN")
    dc.add_box(242, 134, 212, 132, "RadiusGraph Encoder", ("cdist (B,N^2,N_s) + MLP", "w ~ max(0, 1 - d/r)", "Leer: N.-Nachbar-R\u00fcckf."), role="orange", badge="GNO")
    dc.add_box(494, 146, 186, 108, "Latentes FNO2d", ("Gitter (B, c_h, N, N)", "2 Spektralbl\u00f6cke"), role="orange", badge="FNO")
    dc.add_box(720, 146, 212, 108, "RadiusGraph Decoder", ("-> Abfrage (B,N_q,c_out)", "beliebige x_q in [0,1]^2"), role="purple", badge="OUT")

    dc.add_arrow(202, 200, 242, 200, role="ink")
    dc.add_arrow(454, 200, 494, 200, role="ink")
    dc.add_arrow(680, 200, 720, 200, role="purple")

    dc.add_box(
        28,
        296,
        904,
        110,
        "Speicher- und Quadratur-Abgrenzung des lokalen Prototyps",
        (
            "Dichte Paar-Matrix O(B * N_t * N_s) statt sp\u00e4rlicher Graph-Nachbarschaft O(E)",
            "Zeilennormierte Gewichte sum_s w_(t,s) = 1 ersetzen keine Dichte-Quadraturgewichtung bei Punktclustern",
        ),
        role="amber",
        dashed=True,
        badge="HINWEIS",
    )
    dc.add_grammar_legend(448)
    return dc


def build_gino_arch() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_08_gino_architecture_v11", 960, 660)
    dc.add_header(
        "7. Geometry-Informed Neural Operator (GINO)",
        "Quellkoordinaten + Mindestabstand d_min zu Proben vs. echte SDF",
        badge="ARCHITEKTUR | Familie 7",
        badge_role="green",
    )
    dc.add_lane(24, 84, 912, 128, "Publizierte GINO-Referenz (Li et al. 2023) -- nicht im lokalen Prototyp", role="slate", dashed=True)
    dc.add_box(44, 124, 294, 72, "Expliziter Gebietsrand dOmega", ("vorzeichenbehaftete", "Signed Distance Function (SDF)"), role="green", dashed=True)
    dc.add_box(392, 124, 294, 72, "SDF-Kanal auf latentem Netz", ("< 0 innen, = 0 Rand, > 0 au\u00dfen", "echte Rand-Extrapolation"), role="blue", dashed=True)
    dc.add_arrow(338, 160, 392, 160, role="slate", dashed=True)

    dc.add_lane(24, 232, 912, 368, "Lokaler GINO-Prototyp (operators.py: Quell-Abstandskanal d_min)", role="blue")
    dc.add_box(40, 286, 180, 96, "Punkte + Koord.", ("cat(feat, x_s)", "(B, N_s, c_in + 2)"), role="blue", badge="IN")
    dc.add_box(258, 286, 186, 96, "GNO Encoder", ("Radius-Graph ->", "latent (B, c_h, N, N)"), role="orange", badge="GNO")
    dc.add_box(486, 286, 206, 96, "Latentes FNO2d", ("cat(latent, d_min)", "(B, c_h + 1, N, N)"), role="orange", badge="FNO")
    dc.add_box(734, 286, 184, 96, "GNO Decoder", ("-> Abfragepunkte x_q", "(B, N_q, c_out)"), role="purple", badge="OUT")

    dc.add_arrow(220, 334, 258, 334, role="ink")
    dc.add_arrow(444, 334, 486, 334, role="ink")
    dc.add_arrow(692, 334, 734, 334, role="purple")

    # d_min calculation box + inset
    dc.add_box(
        40,
        422,
        420,
        148,
        "Berechneter Abstandskanal d_min(g_t)",
        (
            "d_min = min_s \u2016g_t \u2212 x_s\u2016\u2082 (vorzeichenlos)",
            "F\u00fcr Gitterpunkt am Quellsensor (0,5; 0,5):",
            "d_min = 0,0 (wahrer Randabstand w\u00e4re 0,5!)",
        ),
        role="amber",
        badge="INSET",
    )
    dc.add_box(
        486,
        422,
        432,
        148,
        "Geometrie-Vertrag des Prototyps",
        (
            "Keine echte SDF gegen unbekannten Rand \u2202\u03a9",
            "Randgeometrie erfordert explizite Randpunkte",
            "oder externes SDF-Merkmal (Testfehler: 0,649)",
        ),
        role="green",
        dashed=True,
        badge="LIMIT",
    )
    dc.add_polyline([(250, 422), (250, 400), (589, 400), (589, 382)], role="amber", arrow_end=True, label="+ d_min", label_pos=(420, 396))
    dc.add_grammar_legend(632)
    return dc


def build_localno_arch() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_08_localno_architecture_v11", 960, 660)
    dc.add_header(
        "8. Local Neural Operator (LocalNO2d)",
        "Spektralpfad + unskalierter 3x3-Replikationsstencil + 1x1-Skip",
        badge="ARCHITEKTUR | Familie 8",
        badge_role="orange",
    )
    dc.add_box(36, 200, 152, 92, "Eingabe h_l", ("(B, c_h, H, W)", "nach Lift P"), role="blue", badge="IN")

    # 3 parallel branches
    dc.add_box(252, 94, 240, 82, "Globaler Spektralpfad", ("SpectralConv2d", "niedrige Moden (m1, m2)"), role="orange", badge="SPEC")
    dc.add_box(252, 206, 240, 82, "Lokaler 3x3-Stencil", ("Conv2d(3x3, replicate)", "OHNE h^-2-Skalierung!"), role="amber", badge="LOCAL")
    dc.add_box(252, 318, 240, 82, "Punktweiser Skip W_l", ("Conv2d(1x1) (lernbar)", "Kanalmischung"), role="orange", dashed=True, badge="SKIP")

    dc.add_polyline([(188, 232), (218, 232), (218, 135), (252, 135)], role="ink", arrow_end=True)
    dc.add_arrow(188, 247, 252, 247, role="ink")
    dc.add_polyline([(188, 262), (218, 262), (218, 359), (252, 359)], role="orange", dashed=True, arrow_end=True)

    dc.add_circle(556, 247, 22, label="+", role="green")
    dc.add_polyline([(492, 135), (556, 135), (556, 225)], role="ink", arrow_end=True)
    dc.add_arrow(492, 247, 534, 247, role="ink")
    dc.add_polyline([(492, 359), (556, 359), (556, 269)], role="orange", dashed=True, arrow_end=True)

    dc.add_box(614, 201, 136, 92, "Aktivierung", ("GELU(...)", "-> h_(l+1)"), role="orange")
    dc.add_box(784, 201, 148, 92, "Projektion Q", ("-> (B,c_out,H,W)", "scharf lokal"), role="purple", badge="OUT")
    dc.add_arrow(578, 247, 614, 247, role="ink")
    dc.add_arrow(750, 247, 784, 247, role="purple")

    # Scaling inset demonstrating 4*h^2 vs 4
    dc.add_box(
        36,
        432,
        438,
        166,
        "Diskretisierungsfalle: u(x,y) = x\u00b2 + y\u00b2",
        (
            "Exakter Laplace: \u0394u = 4 (gitterunabh\u00e4ngig)",
            "Unskalierter 3\u00d73-Stencil [1, -4, 1] liefert 4\u00b7h\u00b2!",
            "Bei h \u2192 h/2: ein Viertel des alten Stencil-Werts",
        ),
        role="amber",
        badge="INSET",
    )
    dc.add_box(
        496,
        432,
        436,
        166,
        "Empirischer Effekt im Transfer 13\u00b2 \u2192 25\u00b2",
        (
            "In-Distribution (13\u00d713): 0,1887 (scharfe Gradienten)",
            "Transfer (25\u00d725): 0,2339 (+24 % Fehleranstieg)",
            "Getrennte Testfelder; Anteil des Stencils offen",
        ),
        role="orange",
        dashed=True,
        badge="BEFUND",
    )
    dc.add_grammar_legend(632)
    return dc


def build_codano_arch() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_08_codano_architecture_v11", 960, 660)
    dc.add_header(
        "9. Codomain Attention Neural Operator (CoDANO2d)",
        "Variablen-Token V x V Aufmerksamkeit je Gitterpunkt vs. Raum-Attention",
        badge="ARCHITEKTUR | Familie 9",
        badge_role="indigo",
    )
    dc.add_box(36, 114, 188, 96, "Mehrfeld-Eingabe", ("(B, V, H, W) ->", "reshape (B*V, 1, H, W)"), role="blue", badge="IN")
    dc.add_box(264, 114, 214, 96, "Lifting + var_embed", ("Conv(1->d_c)+var_emb", "(B, V, d_c, H, W)"), role="orange", badge="CODOM")
    dc.add_box(504, 114, 218, 96, "MHA (V\u00d7V) + Res. + LN", ("(BHW, V, d_c): Attn+LN", "\u2192 (BV, d_c, H, W)"), role="indigo", badge="ATTN")
    dc.add_box(750, 114, 184, 96, "FNO + Proj. Q", ("SpectralConv je Feld", "\u2192 (B, V, H, W)"), role="purple", badge="OUT")

    dc.add_arrow(224, 162, 264, 162, role="ink")
    dc.add_arrow(478, 162, 504, 162, role="ink")
    dc.add_arrow(722, 162, 750, 162, role="purple")

    # Comparison inset: V x V vs HW x HW & CoDA-NO vs DPOT
    dc.add_box(
        36,
        256,
        438,
        166,
        "Achse der Attention: V x V statt (HW)^2",
        (
            "An jedem Punkt (h,w) interagieren die V Felder",
            "(z.B. u,v in LB-07: 2x2 statt 169x169 Matrix!)",
            "V im Prototyp fest (var_embed); punktweise MHA",
        ),
        role="green",
        badge="KEY",
    )
    dc.add_box(
        498,
        256,
        434,
        166,
        "CoDA-NO vs. DPOT (nicht \u00e4quivalent)",
        (
            "CoDA-NO (Rahman 2024): Codomain-Variablen-Attn.",
            "DPOT (Hao 2024): erst zeitliche Aggregation,",
            "dann r\u00e4umlicher Fourier-Mixer (Literaturschema).",
        ),
        role="slate",
        dashed=True,
        badge="LIT",
    )
    dc.add_box(
        36,
        452,
        896,
        142,
        "Publiziertes Original vs. Prototyp & Messbefund (m4_sciml_operator_study.json)",
        (
            "Original: Funktionenraum-Attention f\u00fcr beliebige Feldanzahl V zur Laufzeit",
            "Prototyp: In-Dist 0,1696 & OOD 1,7125 (bester Black-Box), aber 10,98 s Training / 0,911 ms Abfrage",
        ),
        role="amber",
        dashed=True,
    )
    dc.add_grammar_legend(632)
    return dc


def build_modal_arch() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_08_modal_physics_architecture_v11", 960, 480)
    dc.add_header(
        "10. Modaler Operator (ModalPhysicsOperator)",
        "Dirichlet-Sinusbasis (DST-I), 3 Parameter (d_u, d_v, \u03ba) & exp(T A_\u03bb)",
        badge="ARCHITEKTUR | Familie 10",
        badge_role="green",
    )
    dc.add_box(28, 126, 200, 108, "Dirichlet-Projektion", ("(B, C, H, H) -> (B, C, K)", "sin(m\u03c0x) sin(n\u03c0y)", "Skala 4/(H-1)\u00b2 (DST-I)"), role="green", badge="FIX")
    dc.add_box(256, 126, 216, 108, "Generator A_\u03bb", ("3 Parameter: (d_u, d_v, \u03ba)", "Diagonal: -\u03bbd_u,v - \u03ba", "Nebendiagonalen: +\u03ba"), role="orange", badge="3 PAR")
    dc.add_box(500, 126, 200, 108, "Matrixexponential", ("torch.linalg.matrix_exp", "E_k = exp(T * A_lambda)", "bei passender DST-Basis"), role="green", badge="EXAKT")
    dc.add_box(732, 126, 204, 108, "Rekonstruktion", ("(B, C, K) -> (B,C,H,H)", "In-Dist: 3,20% (0,029 ms)"), role="purple", badge="OUT")

    dc.add_arrow(228, 180, 256, 180, role="ink")
    dc.add_arrow(472, 180, 500, 180, role="ink")
    dc.add_arrow(700, 180, 732, 180, role="purple")

    dc.add_box(
        28,
        270,
        444,
        138,
        "Erhaltene vs. ausgeschlossene Moden (y_perp)",
        (
            "Behalten: K = 6 Basis-Moden ((1,1)..(1,3))",
            "Ausgeschlossen (OOD y_parallel = 0): 100 % Fehler!",
            "Zweifeld-Kopplung im Code nur f\u00fcr C=2 aufgebaut",
        ),
        role="amber",
        badge="SUBSPACE",
    )
    dc.add_box(
        496,
        270,
        440,
        138,
        "Implementierungshinweis & Anhang D",
        (
            "Positivit\u00e4tszweig p < 0 -> softplus(p) springt bei 0",
            "Vorstudien (LNO, WNO, HNO, RNO, WLNO, FMNO)",
            "sind alternative Kerne, keine extra Hauptklassen",
        ),
        role="slate",
        dashed=True,
        badge="CODE",
    )
    dc.add_grammar_legend(448)
    return dc


# =============================================================================
# 2 Supplemental Literature Diagrams (External Literature Only)
# =============================================================================


def build_dpot_lit() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_NO_DPOT_lit_v11", 960, 480)
    dc.add_header(
        "Externe Literatur: DPOT (Hao et al., ICML 2024)",
        "Eigenes Schema nach Abb. 2 und Abschn. 3 der Prim\u00e4rquelle",
        badge="EXTERNE LITERATUR",
        badge_role="slate",
    )
    dc.add_lane(24, 84, 912, 232, "Vorhersage eines Zeitschritts aus mehreren Eingabefeldern", role="slate", dashed=True)
    dc.add_box(40, 140, 206, 102, "Einbettung", ("Patches je Zeitstand", "mit Positionscode"), role="blue", dashed=True)
    dc.add_box(278, 140, 212, 102, "Zeitliche Aggregation", ("Zeitmerkmale je Ort", "zusammenfassen"), role="orange", dashed=True)
    dc.add_box(522, 140, 188, 102, "Fourier-Bl\u00f6cke", ("r\u00e4umlicher Mixer", "FFN f\u00fcr die Kan\u00e4le"), role="green", dashed=True)
    dc.add_box(742, 140, 178, 102, "Ausgabeprojektion", ("Feld zum n\u00e4chsten", "Zeitschritt"), role="purple", dashed=True)
    dc.add_arrow(246, 191, 278, 191, role="slate", dashed=True)
    dc.add_arrow(490, 191, 522, 191, role="slate", dashed=True)
    dc.add_arrow(710, 191, 742, 191, role="slate", dashed=True)

    dc.add_box(
        24,
        332,
        912,
        82,
        "Training der Gewichte",
        (
            "Denoising-Vortraining: verrauschte Eingabefelder, unverrauschtes Folgefeld als Ziel.",
            "Fine-Tuning: Gewichte mit Daten der Zielaufgabe anpassen.",
        ),
        role="amber",
        dashed=True,
    )
    dc.add_grammar_legend(448)
    return dc


def build_pcm_lit() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_NO_PCM_lit_v11", 960, 480)
    dc.add_header(
        "Externe Literatur: PCM-NO (arXiv:2611.19753 Preprint 2026)",
        "Projektion auf Tangentialraum & metrische Retraktion (Gl. III.9.9) -- KEIN lokaler Benchmark",
        badge="PREPRINT 2026 | LIT.",
        badge_role="amber",
    )
    dc.add_lane(24, 84, 912, 224, "Affiner Nebenbedingungsraum C_h u = b_h (nicht in operators.py implementiert)", role="slate", dashed=True)
    dc.add_box(36, 140, 146, 98, "Zul\u00e4ssig u_k", ("C_h u_k = b_h", "(Ausgangspunkt)"), role="blue", dashed=True, title_size=16.5, body_size=16.5)
    dc.add_box(202, 140, 156, 98, "Lern-Residuum", ("K_theta(u_k)", "freier Schritt"), role="orange", dashed=True, title_size=16.5, body_size=16.5)
    dc.add_box(378, 132, 228, 114, "Tangential-\nprojektion P_h", ("u_k + dt\u00b7P_h K_theta", "C_h P_h = 0"), role="green", dashed=True, badge="FIX", title_size=16.5, body_size=16.5)
    dc.add_box(628, 140, 152, 98, "Retraktion R_h", ("metrische KKT-", "R\u00fcckf\u00fchrung"), role="green", dashed=True, badge="M-NORM", title_size=16.5, body_size=16.5)
    dc.add_box(802, 140, 116, 98, "u_(k+1)", ("auf b_h", "projiz."), role="purple", dashed=True, title_size=16.5, body_size=16.5)

    dc.add_arrow(182, 189, 202, 189, role="slate", dashed=True)
    dc.add_arrow(358, 189, 378, 189, role="slate", dashed=True)
    dc.add_arrow(606, 189, 628, 189, role="slate", dashed=True)
    dc.add_arrow(780, 189, 802, 189, role="slate", dashed=True)

    dc.add_box(
        24,
        324,
        912,
        92,
        "Methodische Einordnung & Preprint-Vorbehalt",
        (
            "Exakte Zul\u00e4ssigkeit gilt nur bei nichtleerem kompatiblen L\u00f6sungsraum & exaktem Gleichungsl\u00f6ser;",
            "Constraint-Residuum ||C_h u - b_h|| und Rollout-Fehler sind getrennte Metriken (Preprint bis Peer-Review).",
        ),
        role="amber",
        dashed=True,
    )
    dc.add_grammar_legend(448)
    return dc


# =============================================================================
# 8 Band III Visual Findings & DID-001 Restoration Diagrams
# =============================================================================


def build_band3_lesewege() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_00_band3_lesewege_v11", 960, 660)
    dc.add_header(
        "Band III Lernlandkarte: 12 Kapitel & drei Lesewege",
        "Strukturierte Orientierung \u00fcber Teil 1 (III.1-III.6) und Teil 2 (III.7-III.12)",
        badge="LESEWEGE | BAND III",
        badge_role="blue",
    )

    # 3 rows x 4 chapters: x=36+232*j, y=82+142*i, w=192, h=82
    chapters = [
        # Row 0: Path 1 Benchmark & Referenzstudien (blue)
        ("III.1 Methodik", ("Evidenz, S <= 1", "Pareto, Dolan-More", "Voraus.: I.3, II.1"), "blue"),
        ("III.2 Klassik C01-21", ("Steifheit, C07-DAE", "C12 Sto\u00df, C21-Falte", "Voraus.: I.7-I.9"), "blue"),
        ("III.3 DES & Hybrid", ("C02-Fluss, C10-Vorrang", "C09 ZOH < 21,97 s", "Voraus.: II.5, II.6"), "blue"),
        ("III.4 C19R Aquifer", ("Green, Peclet, TVD", "Peaceman, Centers", "Voraus.: I.10, II.11"), "blue"),
        # Row 1: Simulation, HPC & Identifikation (green / orange)
        ("III.5 CP2 Kavit\u00e4t", ("D2Q9 vs Vorticity", "Hankel-Blending 5x", "Voraus.: II.7, II.11"), "green"),
        ("III.6 HPC & PDES", ("Threads vs MPI", "Time Warp, QSS-N20", "Voraus.: II.9, II.10"), "green"),
        ("III.7 SciML & C18", ("Identifikation 5 Hz", "ARX vs ANN-L\u00fccke", "Voraus.: I.3, III.1"), "orange"),
        ("III.8 10 NO-Klassen", ("FNO..Modal (10 Kl.)", "In-Dist vs Transfer", "Voraus.: III.4, III.5"), "orange"),
        # Row 2: Sicherheit, Reduktion & Regelung (purple)
        ("III.9 OOD, UQ, Hybrid", ("Rollout 19,67x", "Conformal & alpha", "Voraus.: III.8"), "purple"),
        ("III.10 POD & Kalman", ("Galerkin-ROM", "PBH, Joseph-KF", "Voraus.: I.4, III.5"), "purple"),
        ("III.11 Kran-MPC (C13)", ("FISTA/QP, Offset-Free", "Surrogat-W\u00e4chter", "Voraus.: III.10"), "purple"),
        ("III.12 Methodenwahl", ("Gesamt-Landkarte", "Offene Forschung", "Voraus.: I-III gesamt"), "navy"),
    ]

    for idx, (title, lines, role) in enumerate(chapters):
        i = idx // 4
        j = idx % 4
        x = 34 + 230 * j
        y = 92 + 146 * i
        dc.add_box(x, y, 200, 92, title, lines, role=role)
        # Recommended reading path solid arrows along rows and transitions
        if j < 3:
            dc.add_arrow(x + 200, y + 46, x + 230, y + 46, role=role, lw=2.2)

    # Path transition arrows (dashed prerequisite/cross-path vs solid path flow)
    dc.add_polyline([(924, 184), (924, 214), (134, 214), (134, 238)], role="green", arrow_end=True, label="Pfad A -> B (HPC)", label_pos=(528, 214))
    dc.add_polyline([(924, 330), (924, 360), (134, 360), (134, 384)], role="purple", arrow_end=True, label="Pfad C: SciML -> Regelung", label_pos=(528, 360))
    # Cross-volume prerequisite link III.4/III.5 -> III.8 (dashed)
    dc.add_polyline([(824, 184), (824, 238)], role="slate", dashed=True, arrow_end=True)

    # Reading paths legend box at bottom
    dc.add_box(
        34,
        516,
        900,
        122,
        "Drei empfohlene Lesewege & Band-I/II-Verankerung",
        (
            "Pfad 1 (Benchmark): III.1->III.5 (Labore: messplanung, qss_pruefung, cp2_genauigkeit)",
            "Pfad 2 (HPC): III.4 + III.5 -> III.6 (Labore: pdes_partitionierung, cp_dynamik)",
            "Pfad 3 (SciML & Regelung): III.7->III.12 (solide: Lesepfad | gestr.: Voraussetzung)",
        ),
        role="slate",
        dashed=True,
    )
    return dc


def build_evidence_gates_error_budget() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_01_evidence_gates_error_budget_v11", 960, 660)
    dc.add_header(
        "Evidenzstufen (Evidence Gates) & Zweistufiges Fehlerbudget S",
        "Reifegradkette und normiertes Toleranzquadrat [-1, 1]^2 (pruefung_score)",
        badge="EVIDENZ & BUDGET",
        badge_role="green",
    )
    # Top lane: 5-stage Evidence Gate chain
    dc.add_lane(24, 84, 912, 198, "Streng geordnete Reifegradkette (kein automatischer Aufstieg ohne Pr\u00fcfung)", role="blue")
    gates = [
        ("1. CATALOGED", ("Gleichung, Quelle", "registriert")),
        ("2. SPECIFIED", ("Anfangswerte,", "Ziele Q_j* fix")),
        ("3. IMPLEMENTED", ("Kerntrennung", "Modell vs. Solver")),
        ("4. VALIDATED", ("Referenzlauf", "besteht S <= 1")),
        ("5. READY", ("Hardware/Timeout", "reproduzierbar")),
    ]
    for j, (gt, glines) in enumerate(gates):
        gx = 32 + 184 * j
        role = "green" if j >= 3 else "blue"
        dc.add_box(gx, 118, 158, 86, gt, glines, role=role)
        if j < 4:
            dc.add_arrow(gx + 158, 161, gx + 184, 161, role="ink")
        # Failure / rejection edge below
        dc.add_arrow(gx + 79, 204, gx + 79, 248, role="orange", dashed=True)
    dc.add_text(480, 262, "Abbruch / R\u00fcckweisung bei fehlendem Vertrag, event_mismatch, timeout oder S > 1", size=16.0, bold=True, color="orange")

    # Bottom-left: Two-stage validation flowchart (bild_abnahme restoration)
    dc.add_lane(24, 298, 428, 306, "Zweistufiges Abnahmeprotokoll", role="slate")
    dc.add_text(36, 334, "(Ereignistor & S <= 1)", size=16.0, bold=True, color="slate", ha="left", va="middle", group="lane")
    dc.add_box(40, 352, 184, 74, "1. Ereignistor", ("Anzahl, Typ, Ordnung", "E_cand == E_ref ?"), role="blue")
    dc.add_box(260, 352, 174, 74, "event_mismatch", ("sofort verworfen", "r_(p,s) = inf"), role="orange", dashed=True)
    dc.add_arrow(224, 389, 260, 389, label="Nein", role="orange", dashed=True, label_dy=-14)

    dc.add_box(36, 474, 204, 88, "2. Budget S <= 1", ("S = max_j (|Q_j-Q_j*|/b_j)", "b_j = atol_j + rtol_j |Q_j*|"), role="green")
    dc.add_arrow(132, 426, 132, 474, label="Ja", role="green", label_dx=18, label_dy=0)

    dc.add_box(264, 452, 174, 62, "pass (S <= 1)", ("in Pareto/Dolan-Mor\u00e9",), role="green")
    dc.add_box(264, 530, 174, 62, "accuracy_miss", ("S > 1 -> verworfen",), role="orange", dashed=True)
    dc.add_polyline([(240, 502), (252, 502), (252, 483), (264, 483)], role="green", arrow_end=True)
    dc.add_polyline([(240, 528), (252, 528), (252, 561), (264, 561)], role="orange", dashed=True, arrow_end=True)

    # Bottom-right: Normalized error square [-1, 1]^2
    dc.add_lane(468, 298, 468, 306, "Fehlerquadrat z_j = (Q_j - Q_j*) / b_j", role="green")
    ph = PlotHelper(
        dc,
        x=558,
        y=364,
        w=206,
        h=178,
        xlim=(-1.6, 1.6),
        ylim=(-1.6, 1.6),
        title="",
        xlabel="z_1 = (Q_1 - Q_1*) / b_1",
        ylabel="z_2",
        xticks=[(-1.0, "-1"), (0.0, "0"), (1.0, "+1")],
        yticks=[(-1.0, "-1"), (0.0, "0"), (1.0, "+1")],
    )
    # Acceptance box [-1, 1]^2
    x0_s, y0_s = ph.tx(-1.0), ph.ty(1.0)
    x1_s, y1_s = ph.tx(1.0), ph.ty(-1.0)
    dc.add_rect(x0_s, y0_s, x1_s - x0_s, y1_s - y0_s, fill="#EBF5F3", stroke=PALETTE["green"], lw=2.0, rx=0.0, alpha=0.85, z=2)
    # Example points: Bsp III.1.1 (0.800, 0.784) PASS; vs miss (-0.35, 1.28)
    dc.add_circle(ph.tx(0.80), ph.ty(0.784), 6.0, role="blue")
    dc.add_text(ph.tx(0.0), ph.ty(-0.18), "Bsp: S=0,80", size=16.0, bold=True, color="blue", ha="center", bg="#EBF5F3")
    dc.add_arrow(ph.tx(0.18), ph.ty(0.02), ph.tx(0.74), ph.ty(0.70), role="blue", lw=1.6)
    dc.add_circle(ph.tx(-0.35), ph.ty(1.28), 6.0, role="orange", dashed=True)
    dc.add_text(858, 392, "S <= 1", size=16.0, bold=True, color="green")
    dc.add_text(858, 418, "(pass)", size=16.0, color="green")
    dc.add_text(858, 472, "S = 1,28 > 1", size=16.0, bold=True, color="orange")
    dc.add_text(858, 498, "(miss)", size=16.0, color="orange")
    legend_items = [
        (56, "blue", "Gate 1-3 / Ereignistor", False),
        (332, "green", "Validiert / S <= 1 (pass)", False),
        (646, "orange", "Verworfen / S > 1 (miss)", True),
    ]
    for lx, role, lbl, dashed in legend_items:
        stroke, fill = ROLE_COLORS[role]
        dc.rects.append(RectItem(lx, 632 - 9, 20, 18, fill=fill, stroke=stroke, lw=1.6, rx=3.0, dashed=dashed, z=3))
        dc.add_text(lx + 28, 632, lbl, size=16.0, bold=False, color=PALETTE["ink"], ha="left", va="middle", group="legend")
    return dc


def build_dp_policy_tree() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_01_dp_policy_tree_v11", 960, 480)
    dc.add_header(
        "DP-Messplanungsbaum C(A, k): 4-Szenarien-Beispiel (Kap. III.1)",
        "A = {t1..t4}, Q = (1,0; 1,4; 3,4; 3,5), b = 0,15 (Stoppgrenze U - L <= 2b = 0,30)",
        badge="DP-MESSBAUM",
        badge_role="blue",
    )
    # Root state (A, k=1)
    dc.add_box(318, 92, 324, 80, "Wurzel (A, k=1): {t1,t2,t3,t4}", ("U - L = 2,50 > 0,30", "W\u00e4hle Kanal 1 -> C(A,1) = 2"), role="blue", badge="ROOT")

    # Chosen channel 1 split: A_{1,0} and A_{1,1}
    dc.add_box(84, 238, 280, 86, "A_(1,0) = {t1, t2} (H_1 = 0)", ("Q = (1,0; 1,4), U - L = 0,40", "> 0,30 -> C(A_(1,0), 2) = 1"), role="amber", badge="WEITER")
    dc.add_box(540, 238, 290, 86, "A_(1,1) = {t3, t4} (H_1 = 1)", ("Q = (3,4; 3,5), U - L = 0,10", "<= 0,30 -> Stopp Q_MM=3,45, C=0"), role="green", badge="STOPP")

    dc.add_arrow(412, 172, 240, 238, label="H_1 = 0", role="ink", label_dx=-28, label_dy=-8)
    dc.add_arrow(548, 172, 680, 238, label="H_1 = 1", role="green", label_dx=28, label_dy=-8)

    # Channel 2 leaves under A_{1,0}
    dc.add_box(36, 366, 178, 72, "{t1}: Q=1,0", ("U-L=0 -> C=0",), role="green")
    dc.add_box(238, 366, 178, 72, "{t2}: Q=1,4", ("U-L=0 -> C=0",), role="green")
    dc.add_arrow(196, 324, 125, 366, label="H_2=0", role="ink", label_dx=-20, label_dy=-6)
    dc.add_arrow(252, 324, 327, 366, label="H_2=1", role="ink", label_dx=20, label_dy=-6)

    # Suboptimal / infeasible alternative action (dashed)
    dc.add_box(534, 344, 396, 78, "Verworfene Politik (Kanal 2, gestr.)", ("Kosten = unendlich: t1 und t3", "bleiben nach Kanal 2 ununterscheidbar"), role="orange", dashed=True, badge="ABGELEHNT")
    dc.add_polyline([(642, 132), (880, 132), (880, 344)], role="orange", dashed=True, arrow_end=True, label="nicht erf\u00fcllbar", label_pos=(800, 118))
    dc.add_text(732, 444, "Kausalit\u00e4tsregel allgemein: nur i >= k zul\u00e4ssig", size=16.0, color="slate")
    return dc


def build_c12_gap_variants() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_02_c12_gap_variants_v11", 960, 480)
    dc.add_header(
        "C12 Kugelwiege: Task A vs. anliegende Variante (Kap. III.2)",
        "Einheitlicher Spalt g_i = y_i = x_(i+1) - x_i - d (d = 2r) & Mittelpunktsbahnen",
        badge="ARGESIM C12",
        badge_role="blue",
    )
    # Left panel: Geometric comparison of the two configurations
    dc.add_lane(24, 84, 444, 364, "Konfigurationen: Durchmesser d = 2r & Spalt g_i", role="slate")
    # Task A: d = 1.0 m, initial gap g_i(0) = 1.0 m
    dc.add_text(40, 128, "Task A (Katalog): d = 1,0 m, Spalt g_i(0) = 1,0 m", size=16.0, bold=True, color="blue", ha="left")
    for k in range(4):
        cx = 76 + k * 102
        dc.add_circle(cx, 178, 25, label=f"K{k+1}", role="blue")
        if k < 3:
            dc.add_arrow(cx + 25, 178, cx + 77, 178, label="g=1m", role="orange", label_dy=-18)
    dc.add_arrow(40, 178, 52, 178, role="green")
    dc.add_text(64, 218, "v_1(0) = 1,0 m/s", size=16.0, color="green", ha="left")
    dc.add_text(278, 218, "d = 1,0 m", size=16.0, color="blue", ha="center")

    # Exercise III.2.3: r = 0.05 m (d = 0.10 m), touching g_i(0) = 0
    dc.add_text(40, 272, "Aufg. 2.3: r = 0,05 m (d = 0,10 m)", size=16.0, bold=True, color="purple", ha="left")
    dc.add_text(40, 294, "Spalt g_i(0) = 0 (anliegend)", size=16.0, color="purple", ha="left")
    for k in range(4):
        cx = 136 + k * 44
        dc.add_circle(cx, 336, 22, label=f"{k+1}", role="purple")
    dc.add_arrow(66, 336, 112, 336, label="v_1", role="green", label_dy=-18)
    dc.add_text(40, 386, "Anliegende Kugeln -> sofortige Impulskaskade", size=16.0, color="ink", ha="left")
    dc.add_text(40, 412, "Sto\u00dfgesetz: v_i+ = ((1-e)v_i^- + (1+e)v_(i+1)^-)/2", size=16.0, color="slate", ha="left")

    # Right panel: Real Task A absolute center trajectories x_i(t) from c12_task_a()
    r12 = c12_task_a()
    hist = r12["a1_trajectory"]
    ts = [float(h[0]) for h in hist]
    # Reconstruct sphere centers assuming x1(0) = 0, d = 1.0, y_i = x_{i+1} - x_i - d
    # Integrate x1 from piecewise constant v1(t)
    x1_vals = [0.0]
    for idx in range(1, len(hist)):
        dt = hist[idx][0] - hist[idx - 1][0]
        v1_prev = hist[idx - 1][2][0]
        x1_vals.append(x1_vals[-1] + v1_prev * dt)
    x2_vals = [x1 + hist[i][1][0] + 1.0 for i, x1 in enumerate(x1_vals)]
    x3_vals = [x2 + hist[i][1][1] + 1.0 for i, x2 in enumerate(x2_vals)]
    x4_vals = [x3 + hist[i][1][2] + 1.0 for i, x3 in enumerate(x3_vals)]

    ph = PlotHelper(
        dc,
        x=544,
        y=116,
        w=386,
        h=274,
        xlim=(0.0, 15.0),
        ylim=(-0.4, 9.6),
        title="Task A (e = 0,2): Kugel-Mittelpunkte x_i(t)",
        xlabel="Zeit t [s]",
        ylabel="x [m]",
        xticks=[(0.0, "0"), (5.0, "5"), (10.0, "10"), (15.0, "15")],
        yticks=[(0.0, "0"), (3.0, "3"), (6.0, "6"), (9.0, "9")],
    )
    ph.plot(ts, x1_vals, role="blue", lw=2.2)
    ph.plot(ts, x2_vals, role="orange", lw=2.2, dashed=True)
    ph.plot(ts, x3_vals, role="green", lw=2.2)
    ph.plot(ts, x4_vals, role="purple", lw=2.2, dotted=True)
    dc.add_text(590, ph.ty(6.55), "K4", size=16.0, bold=True, color="purple", bg="#FFFFFF")
    dc.add_text(590, ph.ty(4.55), "K3", size=16.0, bold=True, color="green", bg="#FFFFFF")
    dc.add_text(572, ph.ty(2.50), "K2", size=16.0, bold=True, color="orange", bg="#FFFFFF")
    dc.add_text(606, ph.ty(1.05), "K1", size=16.0, bold=True, color="blue", bg="#FFFFFF")
    return dc


def build_des_microsteps_waitfor() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_03_des_microsteps_waitfor_v11", 960, 660)
    dc.add_header(
        "DES Superdense-Zeit (t, m), Wartegraph & C09-Abtastung",
        "Superdense-Takte (t, m), Ressourcen-Zyklus & ZOH-Abtastung (C09)",
        badge="DES & HYBRID",
        badge_role="orange",
    )
    # Top-left: Superdense microsteps (t, m) at t = 7 (Bsp. III.3.2)
    dc.add_lane(24, 84, 468, 256, "C10-Lehrmodell bei t=7 (m ohne Dauer)", role="blue")
    for pname, py in (("S2", 148), ("P1", 206), ("P2", 264)):
        dc.add_text(44, py, pname, size=16.0, bold=True, color="navy", ha="left")
        dc.lines.append(LineItem([(76, py), (474, py)], color=PALETTE["grid"], lw=1.4, z=1))

    # Microstep columns (7,0), (7,1), (7,2)
    for col_j, (kx, klbl) in enumerate(((128, "(7, 0)"), (262, "(7, 1)"), (402, "(7, 2)"))):
        dc.lines.append(LineItem([(kx, 118), (kx, 294)], color=PALETTE["slate"], lw=1.2, dotted=True, z=1))
        dc.add_text(kx, 314, klbl, size=16.0, bold=True, color="slate")

    dc.add_box(82, 128, 94, 40, "frei", (), role="green", title_size=16.0)
    dc.add_box(82, 186, 94, 40, "h\u00e4lt S1", (), role="amber", title_size=16.0)
    dc.add_box(202, 128, 124, 40, "an P2", (), role="green", title_size=16.0)
    dc.add_box(202, 186, 124, 40, "S2 rechts?", (), role="amber", title_size=16.0)
    dc.add_box(202, 244, 124, 40, "S2 links?", (), role="blue", title_size=16.0)
    dc.add_box(340, 186, 134, 40, "P1 wartet", (), role="orange", dashed=True, title_size=16.0)
    dc.add_box(340, 244, 134, 40, "S3 rechts?", (), role="blue", title_size=16.0)

    # Top-right: Resource wait-for graph (C04 / C10)
    dc.add_lane(508, 84, 428, 256, "Wartegraph (P_i \u2192 S_j): Zyklus = Deadlock", role="orange")
    cx_g, cy_g, rad = 722.0, 212.0, 84.0
    r_p, r_s = 18.0, 15.0
    p_pts: list[tuple[float, float]] = []
    s_pts: list[tuple[float, float]] = []
    for k in range(5):
        ang_p = -math.pi / 2.0 + 2.0 * math.pi * k / 5.0
        ang_s = ang_p + math.pi / 5.0
        p_pts.append((cx_g + rad * math.cos(ang_p), cy_g + rad * math.sin(ang_p)))
        s_pts.append((cx_g + (rad - 30.0) * math.cos(ang_s), cy_g + (rad - 30.0) * math.sin(ang_s)))
    # Draw edges trimmed to node boundaries: S_k -> P_k (held, green), P_k -> S_{(k+1)%5} (waits, dashed orange)
    for k in range(5):
        px, py = p_pts[k]
        sx_own, sy_own = s_pts[k]
        dx1, dy1 = px - sx_own, py - sy_own
        d1 = max(math.hypot(dx1, dy1), 1e-6)
        dc.add_arrow(
            sx_own + (r_s + 1.0) * dx1 / d1,
            sy_own + (r_s + 1.0) * dy1 / d1,
            px - (r_p + 1.0) * dx1 / d1,
            py - (r_p + 1.0) * dy1 / d1,
            role="green",
            lw=2.0,
        )
        sx_nxt, sy_nxt = s_pts[(k + 1) % 5]
        dx2, dy2 = sx_nxt - px, sy_nxt - py
        d2 = max(math.hypot(dx2, dy2), 1e-6)
        dc.add_arrow(
            px + (r_p + 1.0) * dx2 / d2,
            py + (r_p + 1.0) * dy2 / d2,
            sx_nxt - (r_s + 1.0) * dx2 / d2,
            sy_nxt - (r_s + 1.0) * dy2 / d2,
            role="orange",
            dashed=True,
            lw=2.0,
        )
    for k in range(5):
        dc.add_circle(p_pts[k][0], p_pts[k][1], r_p, label=f"P{k}", role="blue", font_size=16.5)
        dc.add_circle(s_pts[k][0], s_pts[k][1], r_s, label=f"S{k}", role="amber", font_size=16.0)
    dc.add_text(520, 322, "S\u2192P h\u00e4lt (gr\u00fcn) | P\u2192S wartet (orange gestr.)", size=16.0, color="ink", ha="left")

    # C09: the lower panels show only the first 1800 s of the I-FC1 transient.
    trace = simulate_c09(C09Controller.IFC1, t_bound=1800.0)
    ts_sub = np.asarray(trace.times) / 1000.0
    h1_sub = np.asarray(trace.h1)
    h2_sub = np.asarray(trace.h2)
    u_sub = np.asarray(trace.control)

    ph_h = PlotHelper(
        dc,
        x=92,
        y=396,
        w=370,
        h=190,
        xlim=(0.0, 1.8),
        ylim=(0.0, 0.72),
        title="C09 Pegel h\u2081, h\u2082 zwischen Takten",
        xlabel="Zeit t [10\u00b3 s]",
        ylabel="h [m]",
        xticks=[(0.0, "0"), (0.6, "0,6"), (1.2, "1,2"), (1.8, "1,8")],
        yticks=[(0.0, "0"), (0.3, "0,3"), (0.6, "0,6")],
    )
    ph_h.plot(ts_sub, h1_sub, role="blue", lw=2.2)
    ph_h.plot(ts_sub, h2_sub, role="green", lw=2.2, dashed=True)
    dc.add_text(340, ph_h.ty(0.58), "h\u2081(t)", size=16.0, bold=True, color="blue", bg="#FFFFFF")
    dc.add_text(340, ph_h.ty(0.14), "h\u2082(t)", size=16.0, bold=True, color="green", bg="#FFFFFF")

    ph_u = PlotHelper(
        dc,
        x=564,
        y=396,
        w=368,
        h=190,
        xlim=(0.0, 1.8),
        ylim=(0.0, max(0.35, float(np.max(u_sub)) * 1.15)),
        title="C09 ZOH-Stellspannung u(t) (Treppenform)",
        xlabel="Zeit t [10\u00b3 s]",
        ylabel="u [V]",
        xticks=[(0.0, "0"), (0.6, "0,6"), (1.2, "1,2"), (1.8, "1,8")],
        yticks=[(0.0, "0"), (0.15, "0,15"), (0.30, "0,30")],
    )
    # Subsample step visualization cleanly
    step_idx = np.linspace(0, len(ts_sub) - 1, 90, dtype=int)
    xs_st, ys_st = [], []
    for k in range(len(step_idx) - 1):
        i0, i1 = step_idx[k], step_idx[k + 1]
        xs_st.extend([float(ts_sub[i0]), float(ts_sub[i1])])
        ys_st.extend([float(u_sub[i0]), float(u_sub[i0])])
    ph_u.plot(xs_st, ys_st, role="orange", lw=2.2)
    dc.add_text(748, 434, "st\u00fcckweise konstant (ZOH)", size=16.0, bold=True, color="orange", bg="#FFFFFF")
    return dc


def build_c19r_grid_peaceman() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_04_c19r_grid_peaceman_v11", 960, 660)
    dc.add_header(
        "C19R: 2D-Aquifer, Fixed Centers vs. Faces & Peaceman (Kap. III.4)",
        "Zellverankerung & Satz III.4.1 (Dauerquelle vs. Momentanpuls)",
        badge="C19R | PEACEMAN",
        badge_role="blue",
    )
    # Top-left: 2D domain [-4.5, 12.5] x [-4.5, 4.5]
    ph_d = PlotHelper(
        dc,
        x=82,
        y=116,
        w=404,
        h=204,
        xlim=(-4.5, 12.5),
        ylim=(-4.5, 4.5),
        title="2D C19R-Gebiet [-4,5; 12,5] x [-4,5; 4,5] m",
        xlabel="x [m]",
        ylabel="y [m]",
        xticks=[(-4.5, "-4,5"), (0.0, "0"), (5.0, "5"), (12.5, "12,5")],
        yticks=[(-4.5, "-4,5"), (0.0, "0"), (4.5, "4,5")],
    )
    # Plume ellipse + source (0,0) + well (5,0) + flow arrow
    dc.add_circle(ph_d.tx(0.0), ph_d.ty(0.0), 7.0, role="orange")
    dc.add_text(ph_d.tx(0.0), ph_d.ty(-1.6), "Quelle (0;0)", size=16.0, bold=True, color="orange", bg="#FFFFFF")
    dc.add_circle(ph_d.tx(5.0), ph_d.ty(0.0), 7.0, role="green")
    dc.add_text(ph_d.tx(5.0), ph_d.ty(-1.6), "Brunnen (5;0)", size=16.0, bold=True, color="green", bg="#FFFFFF")
    dc.add_arrow(ph_d.tx(0.8), ph_d.ty(2.4), ph_d.tx(8.5), ph_d.ty(2.4), label="v_x = 0,864 m/d", role="blue", label_dy=-14)
    # Center-of-mass continuous E[X]=4.32m vs instantaneous pulse v_x*t=8.64m at t=10d
    dc.add_circle(ph_d.tx(4.32), ph_d.ty(0.0), 5.0, role="blue")
    dc.add_text(ph_d.tx(4.1), ph_d.ty(1.1), "E[X]=4,32m", size=16.0, color="blue", bg="#FFFFFF")

    # Top-right: Fixed Centers (1x1) vs Fixed Faces (4 x 1/4)
    dc.add_lane(514, 96, 422, 260, "Verankerung: Fixed Centers vs. Fixed Faces", role="slate")
    # Centers: odd grid, point inside cell center (1x1)
    dc.add_text(618, 134, "Feste Zentren", size=16.0, bold=True, color="blue")
    dc.add_text(618, 152, "(ungerade)", size=16.0, color="blue")
    dc.add_rect(562, 170, 112, 108, fill="#EAF2F8", stroke=PALETTE["blue"], lw=1.8, rx=0.0)
    dc.add_circle(618, 224, 6.0, role="orange")
    dc.add_text(618, 298, "1\u00d71 Quellzelle", size=16.0, color="blue")
    # Faces: even grid, point at cell corner (4 x 1/4 bilinear)
    dc.add_text(826, 134, "Feste Kanten", size=16.0, bold=True, color="orange")
    dc.add_text(826, 152, "(gerade)", size=16.0, color="orange")
    for dx in (0, 56):
        for dy in (0, 54):
            dc.add_rect(770 + dx, 170 + dy, 56, 54, fill="#FCEEE8", stroke=PALETTE["orange"], lw=1.5, rx=0.0)
    dc.add_circle(826, 224, 6.0, role="orange")
    dc.add_text(826, 298, "4\u00d71/4 (Oszillation)", size=16.0, color="orange")
    dc.add_text(725, 336, "N_x=36 gerade (x); 4\u00d71/4 bei 2 geraden Achsen", size=16.0, color="ink")

    # Bottom-left: Peaceman well radius r_e ~ 0.2 dx vs r_w
    dc.add_lane(24, 384, 462, 220, "Eigenes Druckmodell: Peaceman", role="green")
    dc.add_rect(64, 426, 144, 144, fill="#EBF5F3", stroke=PALETTE["green"], lw=2.0, rx=0.0)
    dc.add_circle(136, 498, 42.0, role="blue", filled=False, dashed=True)
    dc.add_circle(136, 498, 9.0, role="orange")
    dc.add_text(136, 444, "\u0394x", size=16.0, bold=True, color="green")
    dc.add_text(150, 478, "r_e", size=16.0, bold=True, color="blue")
    dc.add_text(136, 586, "r_e \u2248 0,2 \u0394x", size=16.0, color="blue")
    dc.add_box(224, 426, 246, 144, "Zell- und Bohrlochdruck", ("\u0394p_Well ~ ln(r_e / r_w)", "\u0394x=2 m, r_w=0,05 m:", "r_e=0,40 m \u2192 ln(8)=2,0794"), role="white")

    # Bottom-right: Continuous injection vs instantaneous pulse (Satz III.4.1)
    dc.add_lane(508, 384, 428, 220, "Dauerquelle vs. Momentanpuls (t = 10 d)", role="purple")
    dc.add_box(526, 426, 190, 144, "Dauerquelle (C19R)", ("Paket-Alter a ~ U[0,t]", "E[X]=0,5v_x t = 4,32m", "\u03c3_y \u221d \u221a(D_y t)", "= 0,657 m"), role="blue")
    dc.add_box(734, 426, 184, 144, "Einzelpuls (t = 0)", ("einzelnes Paket a = t", "E[X]=v_x t = 8,64m", "\u03c3_y = \u221a(2D_y t)", "= 0,930 m"), role="orange", dashed=True)

    for x, role, lbl, dashed, shape in (
        (16, "blue", "Feste Zentren / Dauerquelle", False, "rect"),
        (264, "orange", "Feste Kanten / Quelle", False, "rect"),
        (470, "green", "Zelle \u0394x / Brunnen", False, "rect"),
        (648, "blue", "Peaceman r_e", True, "circle"),
        (786, "orange", "Einzelpuls (t = 0)", True, "rect"),
    ):
        stroke, fill = ROLE_COLORS[role]
        if shape == "circle":
            dc.circles.append(CircleItem(x + 10, 632, 9.0, fill="#FFFFFF", stroke=stroke, lw=2.0, dashed=dashed, z=3))
        else:
            dc.rects.append(RectItem(x, 623, 20, 18, fill=fill, stroke=stroke, lw=1.6, rx=3.0, dashed=dashed, z=3))
        dc.add_text(x + 26, 632, lbl, size=16.0, bold=False, color=PALETTE["ink"], ha="left", va="middle", group="legend")
    return dc


def build_cp2_stream_vorticity() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_05_cp2_stream_vorticity_v11", 960, 660)
    dc.add_header(
        "CP2 Kavit\u00e4t: 2D-Feld, Fehler & Wirbelanatomie",
        "Verifizierte 17x17 D2Q9-Referenz vs. Operatorfehler (kavitaet_beispiel.npz) & Re=1000 Wirbel",
        badge="CP2 | FELDVERGLEICH",
        badge_role="blue",
    )
    z = np.load(LAB_CP2_DIR / "kavitaet_beispiel.npz")
    ref_uv = z["ref"]  # (2, 17, 17)
    new_uv = z["new"]  # (2, 17, 17)
    speed_ref = np.hypot(ref_uv[0], ref_uv[1])
    err_field = np.hypot(new_uv[0] - ref_uv[0], new_uv[1] - ref_uv[1])

    # Okabe-Ito-compatible continuous blue ramp for speed [0..1]
    def ramp_blue(val: float) -> str:
        v = max(0.0, min(1.0, val))
        r = int(round(244 - 220 * v))
        g = int(round(248 - 134 * v))
        b = int(round(252 - 74 * v))
        return f"#{r:02X}{g:02X}{b:02X}"

    def ramp_orange(val: float) -> str:
        v = max(0.0, min(1.0, val))
        r = int(round(255 - 42 * v))
        g = int(round(246 - 152 * v))
        b = int(round(238 - 238 * v))
        return f"#{r:02X}{g:02X}{b:02X}"

    # Left: 17x17 speed field |u| + velocity arrows
    gx0, gy0, gw = 56.0, 134.0, 260.0
    n = 17
    cell = gw / n
    smax = max(float(np.max(speed_ref)), 1e-6)
    dc.add_text(gx0 + gw / 2.0, 88.0, "A: D2Q9-Referenz |u|/U\u2080 (17\u00d717)", size=16.5, bold=True, color="navy")
    for iy in range(n):
        for ix in range(n):
            cx_r = gx0 + ix * cell
            cy_r = gy0 + (n - 1 - iy) * cell
            dc.add_rect(cx_r, cy_r, cell + 0.3, cell + 0.3, fill=ramp_blue(float(speed_ref[iy, ix]) / smax), stroke=None, lw=0.0, rx=0.0, z=1)
    dc.add_rect(gx0, gy0, gw, gw, fill="none", stroke=PALETTE["ink"], lw=1.6, rx=0.0, z=2)
    # Moving lid arrow at top
    dc.add_arrow(gx0 + 28, gy0 - 8, gx0 + gw - 28, gy0 - 8, label="Deckel U\u2080", role="orange", label_dy=-14, label_bg=False)
    # Subsampled velocity arrows (step 3)
    for iy in (2, 6, 10, 14):
        for ix in (2, 6, 10, 14):
            ux = float(ref_uv[0, iy, ix])
            uy = float(ref_uv[1, iy, ix])
            mag = math.hypot(ux, uy)
            if mag > 0.03:
                cx_a = gx0 + (ix + 0.5) * cell
                cy_a = gy0 + (n - 1 - iy + 0.5) * cell
                scale_a = min(18.0, 22.0 * mag) / mag
                dc.add_arrow(cx_a, cy_a, cx_a + ux * scale_a, cy_a - uy * scale_a, role="ink", lw=1.4)
    dc.add_text(gx0 + gw / 2.0, gy0 + gw + 22, "0 \u2264 |u|/U\u2080 \u2264 1,00", size=16.0, color="blue")

    # Middle: 17x17 Euclidean vector error |u_FNO - u_ref|
    ex0 = 368.0
    emax = float(np.max(err_field))
    color_scale = emax if emax > 0.0 else 1.0
    dc.add_text(ex0 + gw / 2.0, 88.0, "B: Lokaler Fehler |u_FNO \u2212 u_ref|", size=16.5, bold=True, color="navy")
    for iy in range(n):
        for ix in range(n):
            cx_r = ex0 + ix * cell
            cy_r = gy0 + (n - 1 - iy) * cell
            dc.add_rect(
                cx_r,
                cy_r,
                cell + 0.3,
                cell + 0.3,
                fill=ramp_orange(float(err_field[iy, ix]) / color_scale),
                stroke=None,
                lw=0.0,
                rx=0.0,
                z=1,
            )
    dc.add_rect(ex0, gy0, gw, gw, fill="none", stroke=PALETTE["ink"], lw=1.6, rx=0.0, z=2)
    # Explicit color ramp key from 0 to actual emax (no unverified U_0 unit suffix)
    if emax > 0.0:
        bar_x, bar_y, bar_w, bar_h = ex0 + 44.0, gy0 + gw + 10.0, gw - 88.0, 12.0
        n_swatches = 16
        sw_w = bar_w / n_swatches
        for k_sw in range(n_swatches):
            dc.add_rect(
                bar_x + k_sw * sw_w,
                bar_y,
                sw_w + 0.4,
                bar_h,
                fill=ramp_orange((k_sw + 0.5) / n_swatches),
                stroke=None,
                lw=0.0,
                rx=0.0,
                z=2,
            )
        dc.add_rect(bar_x, bar_y, bar_w, bar_h, fill="none", stroke=PALETTE["ink"], lw=1.0, rx=0.0, z=3)
        dc.add_text(bar_x - 6.0, bar_y + bar_h / 2.0, "0", size=16.0, color="ink", ha="right")
        dc.add_text(bar_x + bar_w + 6.0, bar_y + bar_h / 2.0, format_de_number(emax, 3), size=16.0, color="orange", ha="left")
    else:
        dc.add_rect(ex0 + gw / 2.0 - 16.0, gy0 + gw + 10.0, 32.0, 12.0, fill=ramp_orange(0.0), stroke=PALETTE["ink"], lw=1.0, rx=0.0, z=2)
        dc.add_text(ex0 + gw / 2.0, gy0 + gw + 32.0, "Max. = 0", size=16.0, color="ink")

    # Right: Vortex anatomy & lid corner singularity schematic (Re = 1000)
    sx0 = 674.0
    sw = 256.0
    dc.add_text(sx0 + sw / 2.0, 88.0, "C: Wirbelanatomie (Re = 1000)", size=16.5, bold=True, color="navy")
    dc.add_rect(sx0, gy0, sw, gw, fill="#F5F7F8", stroke=PALETTE["ink"], lw=1.8, rx=0.0, z=1)
    dc.add_arrow(sx0 + 24, gy0 - 8, sx0 + sw - 24, gy0 - 8, label="u_x = U\u2080", role="orange", label_dy=-14, label_bg=False)
    dc.add_circle(sx0 + sw * 0.50, gy0 + gw * 0.44, 62, label="Prim\u00e4rwirbel", role="blue", filled=False)
    dc.add_circle(sx0 + 36, gy0 + gw - 32, 20, label="S_L", role="green")
    dc.add_circle(sx0 + sw - 36, gy0 + gw - 32, 22, label="S_R", role="green")
    dc.add_circle(sx0 + sw - 10, gy0 + 10, 10, role="orange")
    dc.add_text(sx0 + sw - 18, gy0 + 34, "Ecke!", size=16.0, bold=True, color="orange", ha="right")
    dc.add_text(sx0 + sw / 2.0, gy0 + gw + 22, "Scherschicht + Eckensing.", size=16.0, color="ink")

    # Bottom comparison summary box (15.77% model gap vs 0.000391% time error + Hermite 89x suppression)
    dc.add_box(
        24,
        444,
        912,
        162,
        "Mehrparadigmen-Einordnung & Zeit-\u00dcberblendung (Kap. III.5)",
        (
            "Modellabstand D2Q9-LBM vs. 255\u00b2 Vorticity-MoL: 15,77 % (Ursache nicht isoliert),",
            "w\u00e4hrend Gruppen-QSS4 vs. DOP853 nur 0,000391 % Zeitfehler zeigt (Faktor 40.332!).",
            "Hankel-Blend w(s) = s\u00b2(3\u22122s) dr\u00fcckt 4-Tick-Sprung von 0,00740 U\u2080 auf 3,31\u00b710\u207b\u00b9\u2070 U\u2080 (5,05\u00d7 Speedup).",
        ),
        role="green",
        badge="CP2-FAZIT",
    )
    for x, role, lbl, kind in (
        (18, "blue", "Referenz |u| / Prim\u00e4rwirbel", "rect"),
        (256, "orange", "FNO-Fehler / Deckel U\u2080 / Ecke", "rect"),
        (522, "green", "Sekund\u00e4rwirbel S_L, S_R / Fazit", "rect"),
        (816, "ink", "Vektorpfeil", "arrow"),
    ):
        if kind == "arrow":
            dc.lines.append(LineItem([(x, 632), (x + 22, 632)], color=PALETTE["ink"], lw=2.0, arrow_end=True, z=3))
        else:
            stroke, fill = ROLE_COLORS[role]
            dc.rects.append(RectItem(x, 623, 20, 18, fill=fill, stroke=stroke, lw=1.6, rx=3.0, dashed=False, z=3))
        dc.add_text(x + 28, 632, lbl, size=16.0, bold=False, color=PALETTE["ink"], ha="left", va="middle", group="legend")
    return dc


def build_mpc_receding_horizon_sampling() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_11_mpc_receding_horizon_sampling_v11", 960, 660)
    dc.add_header(
        "C13 Kran: Abtast-Verzug & Offset-Free MPC-Kreis (Kap. III.11)",
        "Links-Endpunkt-Abtastung (3 s -> 2 s Verzug) & st\u00f6rungskompensierender Regelkreis",
        badge="C13 | MPC-SCHLEIFE",
        badge_role="purple",
    )
    # Top: pruefung_puls restoration (stepped wind load pulse [-800 N] on [4, 7] s vs naive 3s left-endpoint ZOH)
    dc.add_lane(24, 82, 912, 246, "A: Abtast-Falle (pruefung_puls): identisches Integral (-2400 N*s), aber 2 s Verzug!", role="orange")
    ph_p = PlotHelper(
        dc,
        x=114,
        y=142,
        w=548,
        h=128,
        xlim=(0.0, 10.0),
        ylim=(-950.0, 120.0),
        title="",
        xlabel="Zeit t [s]",
        ylabel="f_d [N]",
        xticks=[(0.0, "0"), (3.0, "3"), (4.0, "4"), (6.0, "6"), (7.0, "7"), (9.0, "9")],
        yticks=[(-800.0, "-800"), (-400.0, "-400"), (0.0, "0")],
    )
    # Exact pulse: 0 on [0,4), -800 on [4,7), 0 on [7,10]
    t_exact = [0.0, 4.0, 4.0, 7.0, 7.0, 10.0]
    f_exact = [0.0, 0.0, -800.0, -800.0, 0.0, 0.0]
    ph_p.plot(t_exact, f_exact, role="blue", lw=2.4)
    # Naive 3s left-endpoint sampling at t=0, 3, 6, 9: f(0)=0, f(3)=0, f(6)=-800 -> holds -800 on [6, 9)!
    t_zoh = [0.0, 6.0, 6.0, 9.0, 9.0, 10.0]
    f_zoh = [0.0, 0.0, -800.0, -800.0, 0.0, 0.0]
    ph_p.plot(t_zoh, f_zoh, role="orange", lw=2.4, dashed=True)

    dc.add_box(686, 126, 236, 140, "Phasenverzug 2 s!", ("Blau: Puls [4, 7] s", "Orange: 3s-ZOH [6, 9] s", "Links-Abtastung verfehlt", "Anstiegsflanke bei t=4 s!"), role="amber", badge="WARN")

    # Bottom: Offset-free MPC + augmented disturbance observer + surrogate guard architecture
    dc.add_lane(24, 342, 912, 266, "B: Geschlossener Regelkreis mit St\u00f6rsch\u00e4tzer d_hat & Surrogat-Residuenw\u00e4chter", role="blue")

    dc.add_box(40, 390, 184, 86, "Ziel x_ref, y_ref", ("Zielsystem", "-> (x_ss, u_ss)"), role="blue", badge="REF")
    dc.add_box(254, 390, 206, 86, "QP / FISTA + Dykstra", ("N = 25, |u| <= 160 N", "|du| <= 40 N -> u_0*"), role="green", badge="MPC")
    dc.add_box(504, 390, 200, 86, "Surrogat-W\u00e4chter", ("e_surr > tau_MPC ?", "Schatten-observe_only"), role="orange", dashed=True, badge="GUARD")
    dc.add_box(748, 390, 170, 86, "Anlage C13 (5D)", ("nichtlin. RK4 + Wind", "y_k = (x_c, alpha)"), role="purple", badge="PLANT")

    dc.add_arrow(224, 433, 254, 433, role="ink")
    dc.add_arrow(460, 433, 504, 433, label="u_k", role="ink", label_dy=-14)
    dc.add_arrow(704, 433, 748, 433, label="u_app", role="purple", label_dy=-14)

    # Bottom observer feedback row
    dc.add_box(340, 508, 364, 82, "Erweiterter Kalman-Beobachter (6D)", ("(x_hat_k, d_hat_k) mit A_aug, d_(k+1)=d_k", "Beseitigt Offset (0,495 m -> 0,002 m)"), role="green", badge="OBS")
    dc.add_circle(726, 433, 3.0, role="purple")
    dc.add_polyline([(726, 433), (726, 492), (612, 492), (612, 508)], role="purple", arrow_end=True, label="u_app", label_pos=(756, 492))
    dc.add_polyline([(833, 476), (833, 566), (704, 566)], role="purple", arrow_end=True, label="y_k", label_pos=(772, 552))
    dc.add_polyline([(340, 549), (125, 549), (125, 476)], role="green", arrow_end=True, label="d_hat", label_pos=(220, 535))
    dc.add_polyline([(353, 508), (353, 476)], role="green", arrow_end=True, label="x_hat", label_pos=(384, 492))

    for x, role, lbl, dashed in (
        (18, "blue", "Exakter Puls / Ziel x_ref", False),
        (238, "orange", "3s-ZOH / W\u00e4chter (gestr.)", True),
        (480, "green", "MPC (N=25) / 6D-Beobachter", False),
        (748, "purple", "Anlage C13 / u_app, y_k", False),
    ):
        stroke, fill = ROLE_COLORS[role]
        dc.rects.append(RectItem(x, 623, 20, 18, fill=fill, stroke=stroke, lw=1.6, rx=3.0, dashed=dashed, z=3))
        dc.add_text(x + 26, 632, lbl, size=16.0, bold=False, color=PALETTE["ink"], ha="left", va="middle", group="legend")
    return dc


def build_hpc_gil_smt_mp() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_06a_gil_vs_smt_multiprocessing_v11", 960, 660)
    dc.add_header(
        "Parallelisierung: GIL vs. Prozess-Pool & SMT (Kap. III.6)",
        "Python-Threads, separate Interpreter und gemeinsam genutzte Ressourcen",
        badge="III.6 | KONKURRENZ",
        badge_role="blue",
    )

    # Lane A: ThreadPool (GIL) vs ProcessPool (multiprocessing)
    dc.add_lane(24, 82, 912, 168, "A: Python-Threads und Prozesse (Schema und archivierte Laufzeitvergleiche)", role="orange")

    # Left sub-block: GIL serialization
    dc.add_box(
        36,
        126,
        104,
        108,
        "GIL",
        ("1 Mutex", "im Prozess", "blockiert"),
        role="orange",
        badge="SCHEMA",
        title_size=16.5,
        body_size=16.0,
    )
    # Staggered serial thread bars
    dc.add_rect(152, 126, 306, 108, fill="#FFF8F4", stroke=PALETTE["orange"], lw=1.3, rx=6.0, z=2)
    dc.add_text(305, 141, "Threads T1..T4 (nacheinander)", size=16.0, bold=True, color="orange")
    thread_slots = [
        (168, 158, 60, "#005587", "#FFFFFF", "T1"),
        (238, 158, 60, "#065F46", "#FFFFFF", "T2"),
        (308, 158, 60, "#9F1239", "#FFFFFF", "T3"),
        (378, 158, 60, PALETTE["amber"], PALETTE["ink"], "T4"),
    ]
    for sx, sy, sw, scol, tcol, slbl in thread_slots:
        dc.add_rect(sx, sy, sw, 26, fill=scol, stroke=PALETTE["ink"], lw=1.0, rx=4.0, alpha=0.94, z=3)
        dc.add_text(sx + sw / 2.0, sy + 13, slbl, size=16.0, bold=True, color=tcol, check_overlap=False)
    dc.add_text(305, 204, "CP1-B p=2: S2 = 0,0603 (3,01 %)", size=16.0, bold=True, color="orange", box_bounds=(152, 126, 306, 108))
    dc.add_text(305, 223, "f_e = 32,18: langsamer als seriell", size=16.0, color="ink", box_bounds=(152, 126, 306, 108))

    # Right sub-block: ProcessPool
    dc.add_box(
        474,
        126,
        214,
        108,
        "Python-Prozesspool",
        ("CP2/C1: 64 IVPs", "unabh. Oszillatoren"),
        role="green",
        badge="MP-POOL",
        title_size=16.0,
    )
    dc.add_box(
        706,
        126,
        214,
        108,
        "Strong Scaling",
        ("2 Prozesse: S2 = 1,188", "4 Prozesse: S4 = 1,246"),
        role="green",
        badge="MP-POOL",
        title_size=16.0,
    )

    # Lane B: Physical cores vs SMT siblings vs Shared L3/RAM saturation
    dc.add_lane(24, 264, 912, 186, "B: Physische Kerne vs. SMT-Threads & Shared L3/RAM-Bus (C++ OpenMP)", role="blue")

    dc.add_rect(40, 306, 260, 128, fill="#EEF6FB", stroke=PALETTE["blue"], lw=1.6, rx=8.0, z=2)
    dc.add_text(170, 323, "Phys. Kern 0 (L1/L2 geteilt)", size=16.0, bold=True, color="navy")
    dc.add_box(54, 344, 108, 74, "CPU 0", ("Thread 0", "Pipeline A"), role="blue", title_size=16.0)
    dc.add_box(178, 344, 108, 74, "CPU 2", ("SMT-Sib.", "teilt ALU"), role="sky", dashed=True, title_size=16.0)

    dc.add_rect(320, 306, 260, 128, fill="#EEF6FB", stroke=PALETTE["blue"], lw=1.6, rx=8.0, z=2)
    dc.add_text(450, 323, "Phys. Kern 1 (L1/L2 geteilt)", size=16.0, bold=True, color="navy")
    dc.add_box(334, 344, 108, 74, "CPU 1", ("Thread 1", "Pipeline B"), role="blue", title_size=16.0)
    dc.add_box(458, 344, 108, 74, "CPU 3", ("SMT-Sib.", "Fremdlast!"), role="orange", dashed=True, title_size=16.0)

    dc.add_arrow(580, 370, 616, 370, role="purple", lw=2.4)
    dc.add_box(
        616,
        306,
        304,
        128,
        "Shared L3 & RAM-Bus",
        ("2 phys. / 4 log. CPUs im Schema", "EPYC: 2,542 -> 0,633 bei Last!"),
        role="purple",
        dashed=True,
        badge="BANDWIDTH",
        title_size=16.0,
    )

    # Bottom summary box: Karp-Flatt + design rules
    dc.add_box(
        24,
        464,
        912,
        144,
        "Diagnose-Metriken & Parallelisierungs-Regel (Gl. III.6.1, Bsp. III.6.1)",
        (
            "S(p) = T_1 / T_p,  E(p) = S(p) / p,  Karp-Flatt: f_e(p) = (1/S(p) - 1/p) / (1 - 1/p)",
            "f_e > 1 bedeutet hier Verlangsamung. GIL, Kommunikation und Speicherzugriffe separat messen.",
            "Praxisregel: Threads nur bei C/NumPy-GIL-Freigabe; Rechenkerne \u00fcber Prozesse/OpenMP auf freien phys. Kernen.",
        ),
        role="green",
        badge="DIAGNOSE",
    )

    for x, role, lbl, dashed in (
        (36, "orange", "GIL / SMT (Schema)", False),
        (274, "green", "Skalierte Prozesse / Regel", False),
        (542, "blue", "Physische Kerne", False),
        (730, "purple", "Shared L3 / RAM-Bus", True),
    ):
        stroke, fill = ROLE_COLORS[role]
        dc.rects.append(RectItem(x, 623, 20, 18, fill=fill, stroke=stroke, lw=1.6, rx=3.0, dashed=dashed, z=3))
        dc.add_text(x + 28, 632, lbl, size=16.0, bold=False, color=PALETTE["ink"], ha="left", va="middle", group="legend")
    return dc


def build_mpi_row_vs_tile_halo() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_06b_mpi_row_vs_tile_halo_v11", 960, 660)
    dc.add_header(
        "MPI-Gebietszerlegung: 1D-Streifen vs. 2D-Kacheln",
        "Halo-Umfang 2N vs. 4N/sqrt(P), Cache-Kontiguit\u00e4t (D2Q9) & C19R-Schnitt (Kap. III.6)",
        badge="III.6 | HALO & CACHE",
        badge_role="blue",
    )

    # Left panel: 1D row strips (1x8)
    dc.add_lane(24, 82, 444, 346, "A: 1D-Streifen (1 x 8 Zeilen, 257 x 257 D2Q9)", role="orange")
    gx1, gy1, gw, gh = 48.0, 134.0, 192.0, 192.0
    strip_h = gh / 8.0
    for idx in range(8):
        fill_c = "#FCEEE6" if idx == 3 else ("#EEF4F8" if idx % 2 == 0 else "#F7FAFC")
        dc.add_rect(gx1, gy1 + idx * strip_h, gw, strip_h, fill=fill_c, stroke=PALETTE["slate"], lw=0.8, rx=0.0, z=2)
    # Highlight active strip 3 and its top/bottom halo exchanges
    dc.add_rect(gx1, gy1 + 3 * strip_h, gw, strip_h, fill="#FDE0D0", stroke=PALETTE["orange"], lw=2.0, rx=0.0, z=3)
    dc.add_rect(gx1, gy1 + 3 * strip_h - 6.0, gw, 6.0, fill="none", stroke=PALETTE["purple"], lw=1.4, dashed=True, rx=0.0, z=4)
    dc.add_rect(gx1, gy1 + 4 * strip_h, gw, 6.0, fill="none", stroke=PALETTE["purple"], lw=1.4, dashed=True, rx=0.0, z=4)
    dc.add_rect(gx1, gy1, gw, gh, fill="none", stroke=PALETTE["ink"], lw=1.8, rx=0.0, z=4)
    dc.add_text(gx1 + gw / 2.0, gy1 + gh + 20, "7 horizontale Schnitte", size=16.0, color="orange")

    dc.add_box(
        258,
        134,
        194,
        192,
        "1D-Bilanz (1x8)",
        (
            "Halo: 2 N / Streifen",
            "10.766 Pop./Takt",
            "30,145 GB / 350k",
            "Cache: Row-Major",
            "1024T: S8 = 1,343",
        ),
        role="orange",
        badge="ZEILEN",
        title_size=16.5,
        body_size=16.5,
    )
    dc.add_text(246, 404, "Row-Major schnell (Kurzlauf), aber +75 % Halo!", size=16.0, bold=True, color="ink", box_bounds=(24, 82, 444, 346))

    # Right panel: 2D tiles (2x4)
    dc.add_lane(492, 82, 444, 346, "B: 2D-Kacheln (2 x 4 Kacheln, 257 x 257 D2Q9)", role="blue")
    gx2, gy2 = 516.0, 134.0
    tile_w = gw / 2.0
    tile_h = gh / 4.0
    for ry in range(4):
        for cx in range(2):
            is_focus = (ry == 1 and cx == 0)
            fill_c = "#D6EAF8" if is_focus else ("#EEF4F8" if (ry + cx) % 2 == 0 else "#F7FAFC")
            dc.add_rect(gx2 + cx * tile_w, gy2 + ry * tile_h, tile_w, tile_h, fill=fill_c, stroke=PALETTE["slate"], lw=0.8, rx=0.0, z=2)
    # 4-sided halo around tile (row=1, col=0)
    dc.add_rect(gx2 - 5.0, gy2 + tile_h - 5.0, tile_w + 10.0, tile_h + 10.0, fill="none", stroke=PALETTE["green"], lw=1.6, dashed=True, rx=0.0, z=4)
    dc.add_rect(gx2, gy2 + tile_h, tile_w, tile_h, fill="none", stroke=PALETTE["blue"], lw=2.0, rx=0.0, z=4)
    dc.add_rect(gx2, gy2, gw, gh, fill="none", stroke=PALETTE["ink"], lw=1.8, rx=0.0, z=4)
    dc.add_text(gx2 + gw / 2.0, gy2 + gh + 20, "1 vert. + 3 hor. Schnitte", size=16.0, color="blue")

    dc.add_box(
        726,
        134,
        194,
        192,
        "2D-Bilanz (2x4)",
        (
            "Halo: 4 N / sqrt(P)",
            "6.140 Pop./Takt",
            "17,192 GB / 350k",
            "Langlauf (350k):",
            "S8 = 2,553 (Sieger)",
        ),
        role="blue",
        badge="KACHELN",
        title_size=16.5,
        body_size=16.5,
    )
    dc.add_text(714, 404, "-43 % MPI-Volumen; Spalten-Stride bei Kurzlauf.", size=16.0, bold=True, color="ink", box_bounds=(492, 82, 444, 346))

    # Bottom lane: C19R graph partition cut edges (231 vs 164) + design decision rule
    dc.add_lane(24, 444, 912, 164, "C: PDES-Partitionierung (C19R 8 LP): Gleichm\u00e4\u00dfige Streifen vs. Last-/Topologie-Schnitt", role="green")

    dc.add_box(
        42,
        490,
        262,
        102,
        "Naive 1D-Zerlegung",
        ("231 Schnittkanten", "hohe LP-Fernkoppelung"),
        role="orange",
        badge="231 KANTEN",
        title_size=16.0,
    )
    dc.add_arrow(304, 541, 352, 541, role="green", lw=2.4)
    dc.add_box(
        352,
        490,
        262,
        102,
        "Ereignis-Schnitt",
        ("164 Schnittkanten (-29 %)", "reduziert Sync-Nachrichten"),
        role="green",
        badge="164 KANTEN",
        title_size=16.0,
    )
    dc.add_box(
        642,
        490,
        276,
        102,
        "Entwurfsregel (Bsp. III.6.2)",
        ("Langlauf: min. Halo-Fl\u00e4che", "Kurzlauf: Cache-Kontiguit\u00e4t"),
        role="blue",
        badge="REGEL",
        title_size=16.0,
    )

    for x, role, lbl, dashed in (
        (36, "orange", "1D-Streifen / hoher Schnitt", False),
        (288, "blue", "2D-Kacheln / Regel", False),
        (492, "green", "Optimierter Schnitt / Halo", False),
        (742, "purple", "1D-Halo-Austausch", True),
    ):
        stroke, fill = ROLE_COLORS[role]
        dc.rects.append(RectItem(x, 623, 20, 18, fill=fill, stroke=stroke, lw=1.6, rx=3.0, dashed=dashed, z=3))
        dc.add_text(x + 28, 632, lbl, size=16.0, bold=False, color=PALETTE["ink"], ha="left", va="middle", group="legend")
    return dc


def build_cmb_timewarp_parallel() -> DiagramCanvas:
    dc = DiagramCanvas("fig_III_06c_cmb_timewarp_parallel_v11", 960, 660)
    dc.add_header(
        "PDES-Synchronisation: CMB vs. Time Warp (Kap. III.6)",
        "Konservativ (Lookahead & Null-Msgs) vs. Optimistisch (LVT, Rollback & GVT)",
        badge="III.6 | PDES-SYNC",
        badge_role="purple",
    )

    # Lane A: Conservative CMB (Chandy-Misra-Bryant)
    dc.add_lane(24, 82, 912, 244, "A: Chandy-Misra-Bryant (CMB, konservativ): Sicherer Kanal-Horizont + Null-Nachrichten", role="blue")

    # Timeline axes for LP1 and LP2 (positioned cleanly beneath event boxes)
    dc.add_text(80, 152, "LP 1", size=16.5, bold=True, color="navy")
    dc.add_text(80, 244, "LP 2", size=16.5, bold=True, color="navy")
    dc.add_arrow(120, 170, 616, 170, role="ink", lw=1.8)
    dc.add_arrow(120, 262, 616, 262, role="ink", lw=1.8)
    dc.add_text(602, 279, "Zeit t", size=16.0, color="slate")

    # LP1 event + Lookahead L + Null-Message arrow
    dc.add_rect(144, 132, 114, 34, fill="#D6EAF8", stroke=PALETTE["blue"], lw=1.8, rx=6.0, z=3)
    dc.add_text(201, 149, "Ereignis e1", size=16.0, bold=True, color="navy", box_bounds=(144, 132, 114, 34))
    dc.add_polyline([(258, 150), (362, 150)], role="green", dashed=True, lw=2.0, arrow_end=True, label="Lookahead L", label_pos=(310, 131))
    dc.add_polyline([(362, 170), (414, 224)], role="blue", lw=2.2, arrow_end=True, label="Null-Msg", label_pos=(438, 196))

    # LP2 blocked wait interval -> release after null message
    dc.add_rect(144, 224, 250, 34, fill="#FCEEE6", stroke=PALETTE["orange"], lw=1.6, dashed=True, rx=6.0, z=3)
    dc.add_text(269, 241, "blockiert (warte t_link)", size=16.0, color="orange", box_bounds=(144, 224, 250, 34))
    dc.add_rect(416, 224, 174, 34, fill="#D5EFE6", stroke=PALETTE["green"], lw=1.8, rx=6.0, z=3)
    dc.add_text(503, 241, "Freigabe (sicher)", size=16.0, bold=True, color="green", box_bounds=(416, 224, 174, 34))
    dc.add_text(358, 302, "Regel: verarbeite e erst wenn min_j t_link(j->i) >= t(e)", size=16.0, bold=True, color="navy")

    dc.add_box(
        640,
        124,
        280,
        186,
        "CMB-Bilanz (Bsp. III.6.3)",
        (
            "Kein Rollback, aber",
            "Lookahead L > 0 n\u00f6tig.",
            "Lokal (8 LP): 640 Null-Msgs,",
            "S = 0,841 (8,987 s vs 7,562 s)",
            "C19R: 297.710 Probes, S8=0,098",
        ),
        role="blue",
        badge="KONSERVATIV",
        title_size=16.0,
    )

    # Lane B: Optimistic Time Warp
    dc.add_lane(24, 340, 912, 268, "B: Time Warp (optimistisch): Spekulativer LVT-Vorlauf, Straggler-Rollback & Anti-Nachrichten", role="orange")

    dc.add_text(80, 414, "LP A", size=16.5, bold=True, color="navy")
    dc.add_text(80, 522, "LP B", size=16.5, bold=True, color="navy")
    dc.add_arrow(120, 432, 616, 432, role="ink", lw=1.8)
    dc.add_arrow(120, 540, 616, 540, role="ink", lw=1.8)
    dc.add_text(602, 557, "Zeit t", size=16.0, color="slate")

    # GVT vertical horizon line
    dc.add_polyline([(232, 382), (232, 560)], role="green", dashed=True, lw=2.0, label="GVT (Fossil-Grenze)", label_pos=(232, 580))

    # LP A speculative execution + Checkpoint + Rollback + Anti-Msg
    dc.add_rect(144, 396, 86, 32, fill="#D5EFE6", stroke=PALETTE["green"], lw=1.8, rx=6.0, z=3)
    dc.add_text(187, 412, "Sicher", size=16.0, bold=True, color="green")
    dc.add_rect(236, 396, 174, 32, fill="#D6EAF8", stroke=PALETTE["blue"], lw=1.8, rx=6.0, z=3)
    dc.add_text(323, 412, "Spekulation LVT", size=16.0, bold=True, color="blue")
    dc.add_rect(424, 396, 152, 32, fill="#FCEEE6", stroke=PALETTE["orange"], lw=1.6, dashed=True, rx=6.0, z=3)
    dc.add_text(500, 412, "verworfen!", size=16.0, bold=True, color="orange")

    # Straggler from LP B (late event with t_s < LVT) arriving at x=336 on LP A
    dc.add_rect(240, 504, 134, 32, fill="#E8EEF2", stroke=PALETTE["slate"], lw=1.5, rx=6.0, z=3)
    dc.add_text(307, 520, "Sender-Delay", size=16.0, color="ink", box_bounds=(240, 504, 134, 32))
    dc.add_polyline([(304, 504), (336, 434)], role="orange", lw=2.2, arrow_end=True, label="Straggler t_s<LVT", label_pos=(318, 468))

    # Anti-message canceling previously emitted forward message on LP B
    dc.add_polyline([(392, 434), (470, 504)], role="dark_purple", dashed=True, lw=2.2, arrow_end=True, label="Anti-Msg (-)", label_pos=(498, 468))
    dc.add_rect(448, 504, 146, 32, fill="#F5E6F0", stroke="#882255", lw=1.6, dashed=True, rx=6.0, z=3)
    dc.add_text(521, 520, "storniert", size=16.0, bold=True, color="#882255")

    # C19R, 8 LPs, optimistic: diagnose_pdes.csv (weighted, repeats 1-5).
    discarded, processed = 726_381, 791_673
    q_eff_percent = 100 * (processed - discarded) / processed
    dc.add_box(
        640,
        388,
        280,
        198,
        "Time-Warp-Bilanz (Bsp. III.6.3)",
        (
            "State-Restore + Anti-Msg(-)",
            "bei Straggler t_s < LVT.",
            "Lokal: 12 Rollbacks, S=0,732.",
            f"C19R: {discarded:,} / {processed:,} verw.".replace(",", "."),
            f"2.284 Rollb., q_eff = {format_de_number(q_eff_percent, 3)} %",
            "Speedup S8 = 0,052!",
        ),
        role="orange",
        badge="OPTIMISTISCH",
        title_size=16.0,
    )

    for x, role, lbl, dashed in (
        (36, "green", "Sicher / GVT-Horizont", False),
        (256, "blue", "Spekulation / Null-Msg", False),
        (490, "orange", "Blockiert / Straggler", False),
        (726, "dark_purple", "Anti-Msg / storniert", True),
    ):
        stroke, fill = ROLE_COLORS[role]
        dc.rects.append(RectItem(x, 623, 20, 18, fill=fill, stroke=stroke, lw=1.6, rx=3.0, dashed=dashed, z=3))
        dc.add_text(x + 28, 632, lbl, size=16.0, bold=False, color=PALETTE["ink"], ha="left", va="middle", group="legend")
    return dc


V11_BUILDERS = [
    ("fig_III_08_fno_architecture_v11", "III.8", build_fno_arch),
    ("fig_III_08_tfno_architecture_v11", "III.8", build_tfno_arch),
    ("fig_III_08_sfno_architecture_v11", "III.8", build_sfno_arch),
    ("fig_III_08_uno_architecture_v11", "III.8", build_uno_arch),
    ("fig_III_08_uqno_architecture_v11", "III.8", build_uqno_arch),
    ("fig_III_08_fnogno_architecture_v11", "III.8", build_fnogno_arch),
    ("fig_III_08_gino_architecture_v11", "III.8", build_gino_arch),
    ("fig_III_08_localno_architecture_v11", "III.8", build_localno_arch),
    ("fig_III_08_codano_architecture_v11", "III.8", build_codano_arch),
    ("fig_III_08_modal_physics_architecture_v11", "III.8", build_modal_arch),
    ("fig_III_NO_DPOT_lit_v11", "III.8", build_dpot_lit),
    ("fig_III_NO_PCM_lit_v11", "III.9", build_pcm_lit),
    ("fig_III_00_band3_lesewege_v11", "III.FM", build_band3_lesewege),
    ("fig_III_01_evidence_gates_error_budget_v11", "III.1", build_evidence_gates_error_budget),
    ("fig_III_01_dp_policy_tree_v11", "III.1", build_dp_policy_tree),
    ("fig_III_02_c12_gap_variants_v11", "III.2", build_c12_gap_variants),
    ("fig_III_03_des_microsteps_waitfor_v11", "III.3", build_des_microsteps_waitfor),
    ("fig_III_04_c19r_grid_peaceman_v11", "III.4", build_c19r_grid_peaceman),
    ("fig_III_05_cp2_stream_vorticity_v11", "III.5", build_cp2_stream_vorticity),
    ("fig_III_06a_gil_vs_smt_multiprocessing_v11", "III.6", build_hpc_gil_smt_mp),
    ("fig_III_06b_mpi_row_vs_tile_halo_v11", "III.6", build_mpi_row_vs_tile_halo),
    ("fig_III_06c_cmb_timewarp_parallel_v11", "III.6", build_cmb_timewarp_parallel),
    ("fig_III_11_mpc_receding_horizon_sampling_v11", "III.11", build_mpc_receding_horizon_sampling),
]


def generate_all(
    out_dir: Path = OUT_DIR,
    only: set[str] | None = None,
) -> list[dict[str, Any]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    for fig_id, chapter, builder in V11_BUILDERS:
        if only is not None and fig_id not in only and chapter not in only:
            continue
        dc = builder()
        svg_path = out_dir / f"{fig_id}.svg"
        pdf_path = out_dir / f"{fig_id}.pdf"
        svg_path.write_text(dc.to_svg_string(), encoding="ascii")
        svg_stats = validate_svg_file(svg_path, fig_id)
        pdf_stats = dc.render_pdf_and_validate(pdf_path)
        results.append(
            {
                "figure_id": fig_id,
                "chapter": chapter,
                **svg_stats,
                **pdf_stats,
            }
        )
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    parser.add_argument("--only", nargs="*", default=None)
    parser.add_argument("--report-json", type=Path, default=None)
    args = parser.parse_args(argv)
    only_set = set(args.only) if args.only else None
    res = generate_all(args.out_dir, only=only_set)
    if args.report_json:
        args.report_json.parent.mkdir(parents=True, exist_ok=True)
        args.report_json.write_text(json.dumps(res, indent=2), encoding="ascii")
    print(f"Generated and validated {len(res)} Band III v11 figures in {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
