"""Central reproducible, colorblind-safe figure styling for ARGESIM books."""

from __future__ import annotations

import os
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import matplotlib
from cycler import cycler
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

# Match A4 geometry with 21 mm left/right margins in book/canonical/preamble.tex:
# 210 mm - 42 mm = 168 mm = 6.61417 in = 476.22 pt.
TEXTWIDTH_MM = 168.0
TEXTWIDTH_IN = TEXTWIDTH_MM / 25.4
TEXTWIDTH_PT = TEXTWIDTH_IN * 72.0

DETERMINISTIC_EPOCH = "1795651200"
CREATOR_NAME = "ARGESIM-Book-Figure-Pipeline"

# Okabe-Ito-derived colorblind-safe palette aligned with book/canonical/preamble.tex.
PALETTE: dict[str, str] = {
    "blue": "#0072B2",
    "orange": "#D55E00",
    "green": "#009E73",
    "purple": "#CC79A7",
    "amber": "#E69F00",
    "sky": "#56B4E9",
    "indigo": "#332288",
    "slate": "#49616D",
    "ink": "#1D3240",
    "navy": "#173549",
    "grid": "#D8E1E3",
}

COLOR_CYCLE: list[str] = [
    PALETTE["blue"],
    PALETTE["orange"],
    PALETTE["green"],
    PALETTE["purple"],
    PALETTE["amber"],
    PALETTE["sky"],
    PALETTE["indigo"],
    PALETTE["slate"],
]


def apply_book_style(
    width_frac: float = 1.0,
    aspect: float = 0.62,
) -> tuple[float, float]:
    """Configure deterministic Matplotlib rcParams and return (width_in, height_in)."""
    if width_frac <= 0.0 or aspect <= 0.0:
        raise ValueError("width_frac and aspect must be positive.")

    os.environ.setdefault("SOURCE_DATE_EPOCH", DETERMINISTIC_EPOCH)
    width_in = TEXTWIDTH_IN * float(width_frac)
    height_in = width_in * float(aspect)

    matplotlib.rcParams.update(
        {
            "figure.figsize": (width_in, height_in),
            "figure.dpi": 150,
            "figure.facecolor": "white",
            "savefig.facecolor": "white",
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.04,
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Noto Sans Display", "Arial"],
            "mathtext.fontset": "dejavusans",
            "font.size": 9.0,
            "text.color": PALETTE["ink"],
            "axes.titlesize": 10.0,
            "axes.titleweight": "bold",
            "axes.titlecolor": PALETTE["navy"],
            "axes.labelsize": 9.0,
            "axes.labelcolor": PALETTE["ink"],
            "axes.edgecolor": PALETTE["slate"],
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "axes.prop_cycle": cycler(color=COLOR_CYCLE),
            "grid.color": PALETTE["grid"],
            "grid.linewidth": 0.6,
            "grid.alpha": 0.85,
            "xtick.labelsize": 8.2,
            "ytick.labelsize": 8.2,
            "xtick.color": PALETTE["ink"],
            "ytick.color": PALETTE["ink"],
            "legend.fontsize": 8.0,
            "legend.frameon": False,
            "lines.linewidth": 1.65,
            "lines.markersize": 4.5,
            "svg.fonttype": "none",
            "svg.hashsalt": "argesim-v10",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    return width_in, height_in


def make_figure(
    nrows: int = 1,
    ncols: int = 1,
    width_frac: float = 1.0,
    aspect: float = 0.62,
    **subplots_kw: Any,
) -> tuple[Figure, Any]:
    """Apply canonical book style and create a constrained-layout Matplotlib figure."""
    import matplotlib.pyplot as plt

    figsize = apply_book_style(width_frac=width_frac, aspect=aspect)
    kwargs = {"constrained_layout": True, **subplots_kw}
    return plt.subplots(nrows, ncols, figsize=figsize, **kwargs)


def format_de_number(value: float, precision: int = 4) -> str:
    """Format a number with German decimal comma and typographic minus sign."""
    if value == 0.0:
        value = 0.0
    text = f"{value:.{precision}g}"
    if "e" in text or "E" in text:
        mantissa, exp = text.lower().split("e", 1)
        exp_int = int(exp)
        mantissa_de = mantissa.replace(".", "{,}")
        if mantissa_de == "1":
            return f"$10^{{{exp_int}}}$"
        if mantissa_de == "-1":
            return f"$-10^{{{exp_int}}}$"
        return f"${mantissa_de}\\cdot 10^{{{exp_int}}}$"
    return text.replace(".", ",").replace("-", "\u2212")


def format_de_axis(
    ax: Axes,
    axis: str = "both",
    precision: int = 4,
) -> None:
    """Apply German decimal comma formatting to linear coordinate axes."""
    formatter = FuncFormatter(lambda val, _pos: format_de_number(val, precision=precision))
    if axis in ("x", "both") and ax.get_xscale() == "linear":
        ax.xaxis.set_major_formatter(formatter)
    if axis in ("y", "both") and ax.get_yscale() == "linear":
        ax.yaxis.set_major_formatter(formatter)


def _flatten_axes(axes: Axes | Iterable[Any]) -> list[Axes]:
    if isinstance(axes, Axes):
        return [axes]
    flat: list[Axes] = []
    for item in axes:
        if isinstance(item, Axes):
            flat.append(item)
        else:
            flat.extend(_flatten_axes(item))
    return flat


def label_panels(
    axes: Axes | Iterable[Any],
    labels: str | Iterable[str] = "ABCDEF",
    x: float = -0.02,
    y: float = 1.04,
    fontsize: float = 10.5,
    **text_kw: Any,
) -> list[Any]:
    """Place consistent bold panel identifiers (A, B, C, ...) on subplot axes."""
    ax_list = _flatten_axes(axes)
    label_list = list(labels)
    if len(label_list) < len(ax_list):
        raise ValueError(
            f"Not enough panel labels ({len(label_list)}) for {len(ax_list)} axes."
        )
    artists = []
    defaults = {
        "fontweight": "bold",
        "fontsize": fontsize,
        "color": PALETTE["navy"],
        "ha": "right",
        "va": "bottom",
    }
    defaults.update(text_kw)
    for ax, label in zip(ax_list, label_list):
        artists.append(ax.text(x, y, label, transform=ax.transAxes, **defaults))
    return artists


def save_figure(
    fig: Figure,
    stem: str,
    output_dir: str | Path,
    formats: Iterable[str] = ("pdf", "svg"),
    title: str | None = None,
    description: str | None = None,
    close: bool = True,
) -> dict[str, Path]:
    """Save figure deterministically to vector PDF and SVG with stripped timestamps."""
    import matplotlib.pyplot as plt

    os.environ.setdefault("SOURCE_DATE_EPOCH", DETERMINISTIC_EPOCH)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    saved: dict[str, Path] = {}
    for fmt in formats:
        ext = fmt.lower().lstrip(".")
        target = out_path / f"{stem}.{ext}"
        if ext == "svg":
            meta: dict[str, Any] = {"Date": None, "Creator": CREATOR_NAME}
            if title:
                meta["Title"] = title
            if description:
                meta["Description"] = description
        elif ext == "pdf":
            meta = {
                "Creator": CREATOR_NAME,
                "CreationDate": None,
                "ModDate": None,
            }
            if title:
                meta["Title"] = title
            if description:
                meta["Subject"] = description
        else:
            meta = {}
        fig.savefig(target, format=ext, metadata=meta)
        saved[ext] = target

    if close:
        plt.close(fig)
    return saved


save_book_figure = save_figure
