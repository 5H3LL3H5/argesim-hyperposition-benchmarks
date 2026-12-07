"""Render the Chapter II.7 ME08 plots from the corrected and archived runners.

Run from a Git checkout containing the pinned ME08 revisions and a committed
copy of this generator. The reference environment is CPython 3.11.2 on Linux
with matplotlib==3.10.8, numpy==2.2.6, and fonttools==4.69.1:

    OMP_NUM_THREADS=1 SOURCE_DATE_EPOCH=1795651200 \
        python book/figures/band2/generate_me08_v11_figures.py

Use --output-dir to generate and compare bytes without replacing book assets.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Keep numerical and rendering settings fixed before loading dependencies.
os.environ["SOURCE_DATE_EPOCH"] = "1795651200"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from fontTools import __version__ as fonttools_version
from matplotlib import __version__ as matplotlib_version
from matplotlib import ft2font, rcParams
from matplotlib.ticker import NullFormatter
from numpy import __version__ as numpy_version

from book.figures.band2.generate_band2_v11_figures import (
    _add_rect_ax,
    _new_canvas,
    _validate_v11_figure,
)
from book.figures.style import PALETTE, save_figure
from labs._mini_experiments.me08_quantization_accuracy import run

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GENERATOR = Path(__file__).resolve().relative_to(ROOT).as_posix()
RUNNER = "labs/_mini_experiments/me08_quantization_accuracy/run.py"
CURRENT = "9f3dae6e1441847c107ea9f0b29ff226fd088a00"
HISTORICAL = "3420472729e9c6ee1ce5c89c04d05d0147a617e2"
IDS = (
    "fig_II_07c_me08_event_scaling_v11",
    "fig_II_07d_me08_endpoint_errors_v11",
    "fig_II_07e_me08_qss2_residual_v11",
)
WIDTH, HEIGHT = 960, 480
DQS = (0.01, 0.0025, 0.000625, 0.00015625)
T_END = 3.0
STYLES = {
    1: {"color": PALETTE["blue"], "marker": "o", "linestyle": "-"},
    2: {"color": PALETTE["orange"], "marker": "s", "linestyle": "-"},
    3: {"color": "#065F46", "marker": "^", "linestyle": "-"},
}
INVALID = "Historisch (ungueltig)"


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def number_de(value: float, precision: int = 4) -> str:
    return f"{value:.{precision}f}".replace(".", ",")


def pinned_inputs() -> tuple[dict, bytes]:
    source_commit = (
        git("log", "-1", "--format=%H", "HEAD", "--", GENERATOR).decode().strip()
    )
    if not source_commit:
        raise RuntimeError("Commit the generator before recording source provenance")

    sources = {}
    for name, commit, path in (
        ("generator", source_commit, GENERATOR),
        ("current_runner", CURRENT, RUNNER),
        ("historical_runner", HISTORICAL, RUNNER),
        (
            "layout_validator",
            source_commit,
            "book/figures/band2/generate_band2_v11_figures.py",
        ),
        ("style", source_commit, "book/figures/style.py"),
    ):
        data = git("show", f"{commit}:{path}")
        if name == "historical_runner":
            historical = data
        elif data != (ROOT / path).read_bytes():
            raise RuntimeError(f"Working-tree source differs from {commit}:{path}")
        sources[name] = {"commit": commit, "path": path, "sha256": sha256(data)}
    return sources, historical


def measurements(archived_source: bytes) -> tuple[dict, dict, list]:
    # Execute the exact historical source in a separate interpreter. Its legacy
    # PASS flag is not a validity result: it did not check the reset or the band
    # for all orders. Ignore timing and all legacy PASS/FAIL criteria here.
    archived = json.loads(
        subprocess.check_output(
            [sys.executable, "-I", "-", "--seed", "0"],
            input=archived_source,
            cwd=ROOT,
        )
    )["sweep_t3"]
    corrected = {}
    for order in STYLES:
        key = f"qss{order}"
        current_rows = [run.verify_decay_segments(order, dq, T_END) for dq in DQS]
        if not all(
            row["continuity_ok"]
            and row["rhs_and_reset_ok"]
            and row["band_ok"]
            and row["global_bound_ok"]
            for row in current_rows
        ):
            raise RuntimeError(f"Current {key} failed its scalar invariants")
        if tuple(row["dq"] for row in archived[key]) != DQS:
            raise RuntimeError(f"Unexpected historical {key} sweep")
        corrected[key] = current_rows
    return corrected, archived, residual_comparison()


def residual_comparison() -> list:
    """Extract QSS2 segment 2 and reconstruct it from the archived reset rule."""
    dq = DQS[0]
    trace = list(run.iter_qss_decay_segments(2, dq, t_end=1.0))
    first, second = trace[:2]
    if not (first.is_event and second.is_event):
        raise RuntimeError("The QSS2 residual probe requires two internal events")

    # Both runners have q(tau)=1-tau on the first segment. The archived rule
    # uses the derivative of the *old* x polynomial at the first event for b1
    # on the second segment, then integrates the new RHS x'=-q. Its scheduled
    # event still uses the monomial-only formula, ignoring the linear defect.
    h1 = math.sqrt(2.0 * dq)
    x1 = 1.0 - h1 + 0.5 * h1**2
    b1_old = -1.0 + h1
    x_old = (x1, -x1, -0.5 * b1_old)
    q_old = (x1, b1_old)
    h_old = math.sqrt(2.0 * dq / abs(b1_old))
    return [
        sample_residual(
            "consistent_restart", second.duration, second.x_coeffs, second.q_coeffs
        ),
        sample_residual("historical_invalid", h_old, x_old, q_old),
    ]


def sample_residual(method: str, duration: float, x: tuple, q: tuple) -> dict:
    tau = [duration * k / 100 for k in range(101)]
    ratios = [abs(run.eval_poly(x, u) - run.eval_poly(q, u)) / DQS[0] for u in tau]
    return {
        "method": method,
        "x_coeffs": x,
        "q_coeffs": q,
        "scheduled_duration_s": duration,
        "tau_s": tau,
        "abs_x_minus_q_over_delta_q": ratios,
        "event_ratio": ratios[-1],
    }


def canvas(title: str, xlabel: str, ylabel: str):
    fig = _new_canvas(WIDTH, HEIGHT)
    # Embed glyph paths in SVG for identical typography without installed fonts.
    rcParams.update({"svg.fonttype": "path", "axes.unicode_minus": False})
    fig.text(0.5, 0.945, title, fontsize=23, fontweight="bold", ha="center")
    ax = _add_rect_ax(fig, 116, 148, 806, 276, WIDTH, HEIGHT, schematic=False)
    ax.set(xlabel=xlabel, ylabel=ylabel)
    return fig, ax


def sweep_canvas(title: str, ylabel: str):
    fig, ax = canvas(title, r"Quantenbreite $\Delta Q$ (log.)", ylabel)
    ax.set(xscale="log", yscale="log", xlim=(0.014, 0.0001116))
    ax.set_xticks(DQS, [number_de(dq, 8).rstrip("0") for dq in DQS])
    ax.xaxis.set_minor_formatter(NullFormatter())
    return fig, ax


def legend(ax, ncol: int = 3) -> None:
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=ncol, frameon=False)


def note(fig, text: str) -> None:
    fig.text(0.5, 0.045, text, ha="center", color=PALETTE["slate"])


def event_plot(corrected: dict, archived: dict):
    fig, ax = sweep_canvas(
        "ME08: Skalierung der Ereigniszahl", r"Interne Ereignisse $N$ (log.)"
    )
    same_counts = True
    for order, style in STYLES.items():
        key = f"qss{order}"
        counts = [point["events"] for point in corrected[key]]
        same_counts &= counts == [point["events"] for point in archived[key]]
        ratio = counts[-1] / counts[0]
        exponent = math.log(ratio) / math.log(DQS[0] / DQS[-1])
        ax.plot(
            DQS,
            counts,
            ms=8,
            label=rf"QSS{order}: $\alpha$ = {number_de(exponent, 3)}",
            **style,
        )
    ax.set_ylim(3, 10_000)
    legend(ax)
    if not same_counts:
        raise RuntimeError(
            "The archived and corrected sweep no longer have identical counts"
        )
    note(
        fig,
        r"Historisch (ungueltig): identische Anzahlen. Theoretisch: $\alpha = 1/p$.",
    )
    return fig


def error_plot(corrected: dict, archived: dict):
    fig, ax = sweep_canvas(
        "ME08: Absoluter Endfehler bei T = 3 s", r"$|x(T)-\mathrm{e}^{-T}|$ (log.)"
    )
    ax.plot(
        DQS,
        [dq * (-math.expm1(-T_END)) for dq in DQS],
        ":",
        color=PALETTE["ink"],
        label=r"Schranke $\Delta Q(1-\mathrm{e}^{-T})$",
    )
    for order, style in STYLES.items():
        ax.plot(
            DQS,
            [point["abs_err"] for point in corrected[f"qss{order}"]],
            ms=8,
            label=f"QSS{order} konsistent",
            **style,
        )
    ax.plot(
        DQS,
        [point["abs_err"] for point in archived["qss3"]],
        "^--",
        ms=8,
        markerfacecolor="white",
        color="#882255",
        label=f"QSS3: {INVALID.lower()}",
    )
    ax.set_ylim(9e-6, 1.7e-2)
    legend(ax)
    return fig


def residual_plot(residual: list):
    fig, ax = canvas(
        "ME08: QSS2 im zweiten Segment",
        r"Lokale Zeit $\tau$ [s]",
        r"Normierter Abstand $|x-q|/\Delta Q$",
    )
    ax.axhline(1, linestyle=":", color=PALETTE["ink"], linewidth=2, label="Schwelle")
    for data, label, marker, linestyle, color in (
        (residual[0], "Konsistent", "s", "-", PALETTE["blue"]),
        (residual[1], INVALID, "o", "--", "#882255"),
    ):
        ax.plot(
            data["tau_s"],
            data["abs_x_minus_q_over_delta_q"],
            marker=marker,
            markevery=[-1],
            linestyle=linestyle,
            color=color,
            ms=8,
            label=f"{label}: {number_de(data['event_ratio'])}",
        )
    ax.set(xlim=(-0.004, 0.165), ylim=(-0.032, 1.13))
    ax.set_xticks([0, 0.04, 0.08, 0.12, 0.16], ["0", "0,04", "0,08", "0,12", "0,16"])
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1], ["0", "0,25", "0,5", "0,75", "1"])
    legend(ax)
    note(fig, r"Markierungen: geplante Ereignisse bei $\Delta Q = 0{,}01$.")
    return fig


def save(fig, figure_id: str, output: Path, title: str) -> dict:
    validation = _validate_v11_figure(fig, figure_id, WIDTH, HEIGHT)
    assets = save_figure(fig, figure_id, output, title=title)
    svg = assets["svg"].read_bytes().decode("ascii")
    root = ET.fromstring(svg)
    ids = [el.attrib["id"] for el in root.iter() if "id" in el.attrib]
    if (
        root.attrib["viewBox"] != f"0 0 {WIDTH} {HEIGHT}"
        or len(ids) != len(set(ids))
        or "#000000" in svg.lower()
        or root.findall(".//{http://www.w3.org/2000/svg}image")
    ):
        raise RuntimeError(f"Invalid v11 SVG for {figure_id}")
    return {
        "validation": validation,
        "view_box": root.attrib["viewBox"],
        "assets": {path.name: sha256(path.read_bytes()) for path in assets.values()},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    output = parser.parse_args().output_dir
    sources, archived_source = pinned_inputs()
    corrected, archived, residual = measurements(archived_source)
    plots = (
        (event_plot(corrected, archived), "ME08: Internal event scaling"),
        (
            error_plot(corrected, archived),
            "ME08: Endpoint errors and invalid historical control",
        ),
        (
            residual_plot(residual),
            "ME08: QSS2 second-segment residual and invalid historical control",
        ),
    )
    figures = {
        figure_id: save(fig, figure_id, output, title)
        for figure_id, (fig, title) in zip(IDS, plots)
    }
    payload = {
        "schema_version": "1.0",
        "sources": sources,
        "environment": {
            "source_date_epoch": int(os.environ["SOURCE_DATE_EPOCH"]),
            "omp_num_threads": int(os.environ["OMP_NUM_THREADS"]),
            "python": platform.python_version(),
            "matplotlib": matplotlib_version,
            "numpy": numpy_version,
            "fonttools": fonttools_version,
            "freetype": ft2font.__freetype_version__,
        },
        "scope": "Scalar decay, x(0)=1, a=1, not general coupled QSS or runtime evidence.",
        "historical_status": "INVALID comparator: stale segment derivatives; not a valid QSS baseline.",
        "sweep": {
            "t_end_s": T_END,
            "corrected": corrected,
            "historical_invalid": archived,
            "analytical_error_bound": [dq * (-math.expm1(-T_END)) for dq in DQS],
        },
        "qss2_second_segment": {
            "dq": DQS[0],
            "probe_horizon_s": 1.0,
            "series": residual,
        },
        "figures": figures,
    }
    manifest = output / "me08_v11_plot_manifest.json"
    manifest.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="ascii"
    )
    print(
        json.dumps(
            {key: record["validation"] for key, record in figures.items()}, indent=2
        )
    )


if __name__ == "__main__":
    main()
