"""Generate the v12 source diagrams without a PDF engine or simulation."""

from __future__ import annotations

import argparse
import csv
import hashlib
from html import unescape
import json
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[4]
ATLAS = Path(__file__).resolve().parent
TEX = ROOT / "book/canonical/band3/atlas_diagrams_v12.tex"
INTAKE = ROOT / "docs/quality/didactic_excellence/figure_audit/atlas_v12_intake.json"
CHAPTER = "book/canonical/band3/ch30_neural_operators.tex"
WIDTH = 700
HEIGHT = 150
BOX_WIDTH = 145
BOX_HEIGHT = 34


def layout(card):
    nodes = {
        (row, col): label
        for row, key in enumerate(("main", "comparison"))
        for col, label in enumerate(card[key].split(";"))
        if label
    }
    edges = [((row, col), (row, col + 1)) for row, col in nodes if (row, col + 1) in nodes]
    for merge in card["between"].split():
        col, row = (int(value) for value in merge.split(":"))
        edges.append(((row, col), (1 - row, col)))
    return nodes, edges


def xy(row, col):
    return 17 + 174 * col, 39 + 59 * row


def endpoints(start, end):
    x, y = xy(*start)
    end_x, end_y = xy(*end)
    if start[0] == end[0]:
        return x + BOX_WIDTH, y + BOX_HEIGHT // 2, end_x, end_y + BOX_HEIGHT // 2
    middle = x + BOX_WIDTH // 2
    if start[0] < end[0]:
        return middle, y + BOX_HEIGHT, middle, end_y
    return middle, y, middle, end_y + BOX_HEIGHT


def explicit_layout(graph):
    """Place named nodes and route the explicitly specified orthogonal edges."""
    box_width, box_height = 116, 25
    boxes = {}
    for name, node in graph["nodes"].items():
        row, col = node["cell"]
        boxes[name] = (12 + 138 * col, 37 + 36 * row, node["label"])
    if len({(x, y) for x, y, _ in boxes.values()}) != len(boxes):
        raise ValueError("two atlas nodes occupy the same cell")

    arrows = []
    for source, target, *routing in graph["edges"]:
        x, y, _ = boxes[source]
        ex, ey, _ = boxes[target]
        cx, cy = x + box_width // 2, y + box_height // 2
        tx, ty = ex + box_width // 2, ey + box_height // 2
        rightward = x < ex
        downward = y < ey
        side = x + box_width if rightward else x
        entry_side = ex if rightward else ex + box_width
        bottom = y + box_height if downward else y
        entry_bottom = ey if downward else ey + box_height
        if y == ey and x != ex:
            points = [(side, cy), (entry_side, ty)]
        elif x == ex and y != ey:
            points = [(cx, bottom), (tx, entry_bottom)]
        elif routing == ["hv"]:
            points = [(side, cy), (tx, cy), (tx, entry_bottom)]
        elif routing == ["vh"]:
            points = [(cx, bottom), (cx, ty), (entry_side, ty)]
        else:
            raise ValueError(f"{source} -> {target} needs orthogonal routing")
        arrows.append(points)
    return list(boxes.values()), arrows, box_width, box_height, 180


def diagram_layout(card, graph):
    if graph is not None:
        return explicit_layout(graph)
    nodes, edges = layout(card)
    boxes = [(*xy(*node), label) for node, label in nodes.items()]
    arrows = []
    for start, end in edges:
        x, y, ex, ey = endpoints(start, end)
        arrows.append([(x, y), (ex, ey)])
    return boxes, arrows, BOX_WIDTH, BOX_HEIGHT, HEIGHT


def svg(card, boxes, arrows, box_width, box_height, height):
    title = escape(card["title"])
    items = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        'role="img" aria-labelledby="title description">',
        f'<title id="title">{title}</title>',
        '<desc id="description">Lehrschema. ' + escape(card["description"]) + '</desc>',
        '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" '
        'orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#192a38"/></marker></defs>',
        f'<rect width="{WIDTH}" height="{height}" fill="white"/>',
        '<text x="17" y="24" font-size="16" font-family="sans-serif" fill="#192a38">'
        f'{title} | Signalpfad</text>',
    ]
    for points in arrows:
        segments = " L".join(f"{x} {y}" for x, y in points)
        items.append(
            f'<path d="M{segments}" fill="none" stroke="#192a38" '
            'stroke-width="1.7" marker-end="url(#arrow)"/>'
        )
    legacy = box_height == BOX_HEIGHT
    accent_y = xy(0, 0)[1] if legacy else boxes[0][1]
    text_offset, text_size = (22, 11.5) if legacy else (17, 10.5)
    for x, y, label in boxes:
        fill = "#e7f0f3" if y == accent_y else "#f7f4eb"
        # Keep the last letter clear of the frame with DejaVu Sans.
        wide = card["id"] == "codano" and label == "Punktprod. + Softmax"
        label_size = 10 if wide else text_size
        items.extend([
            f'<rect x="{x}" y="{y}" width="{box_width}" height="{box_height}" rx="4" '
            f'fill="{fill}" stroke="#192a38"/>',
            f'<text x="{x + box_width / 2}" y="{y + text_offset}" '
            f'font-size="{label_size}" '
            f'font-family="sans-serif" text-anchor="middle" fill="#192a38">{escape(label)}</text>',
        ])
    document = "\n".join([*items, "</svg>", ""])
    return document.encode("ascii", "xmlcharrefreplace").decode("ascii")


def tex(card, boxes, arrows, box_width, box_height, height):
    font = r"\fontsize{13}{14}" if box_height == BOX_HEIGHT else r"\fontsize{11}{12}"
    body = [
        rf'\expandafter\def\csname argeatlas{card["id"]}\endcsname{{%',
        rf'\begingroup\sffamily{font}\selectfont\setlength{{\unitlength}}{{1pt}}%',
        rf'\begin{{picture}}({WIDTH},{height})',
    ]
    for points in arrows:
        for i, ((x, y), (ex, ey)) in enumerate(zip(points, points[1:]), start=1):
            direction = ((1 if ex > x else -1), 0) if x != ex else (0, 1 if y > ey else -1)
            size = abs(ex - x) + abs(ey - y)
            command = "vector" if i == len(points) - 1 else "line"
            body.append(rf'\put({x},{height - y}){{\{command}({direction[0]},{direction[1]}){{{size}}}}}')
    accents = str.maketrans({"\u00e4": r'\"a', "\u00f6": r'\"o', "\u00fc": r'\"u', "\u00df": r"{\ss}"})
    for x, y, label in boxes:
        label = label.translate(accents)
        body.append(
            rf'\put({x},{height - y - box_height})'
            rf'{{\framebox({box_width},{box_height}){{{label}}}}}'
        )
    return "\n".join([*body, r"\end{picture}\endgroup%", "}"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare regenerated source bytes")
    args = parser.parse_args()
    with (ATLAS / "cards.csv").open(newline="", encoding="ascii") as handle:
        # Numeric character references keep the CSV ASCII, like the JSON escapes.
        cards = [{key: unescape(value) for key, value in row.items()} for row in csv.DictReader(handle)]
    paths_file = ATLAS / "signal_paths.json"
    explicit = json.loads(paths_file.read_text(encoding="ascii"))
    source_locators = explicit.pop("source_locators")
    outputs = {}
    diagrams = [r"% Generated by book/figures/band3/atlas/generate_atlas.py."]
    records = []
    for card in cards:
        graph = explicit.get(card["id"])
        drawing = diagram_layout(card, graph)
        figure_id = f'fig_III_08_atlas_{card["id"]}'
        svg_path = ATLAS / f"{figure_id}.svg"
        content = svg(card, *drawing)
        outputs[svg_path] = content
        diagram = tex(card, *drawing)
        diagrams.append(diagram)
        records.append({
            "figure_id": figure_id,
            "chapter": CHAPTER,
            "anchor": f'fig:III_08_atlas_{card["id"]}',
            "architecture_source": card["source"] or "HybridCorrectedSolver in operators.py",
            "artwork": "Original diagram drawn for this contribution from cited principles.",
            "rights": "No third-party artwork or private source bytes used.",
            "measurement_status": "Teaching schematic. No numerical experiment data.",
            "svg": svg_path.relative_to(ROOT).as_posix(),
            "svg_sha256": hashlib.sha256(content.encode("ascii")).hexdigest(),
            "tex": TEX.relative_to(ROOT).as_posix(),
            "tex_macro_sha256": hashlib.sha256(diagram.encode("ascii")).hexdigest(),
            "standalone_pdf": "NOT VERIFIED (source review gate)",
        })
        source = explicit.get(card["id"], source_locators.get(card["id"]))
        if source is not None:
            records[-1]["primary_source"] = source["paper"]
            records[-1]["primary_source_locator"] = source["locator"]
    outputs[TEX] = "\n".join([*diagrams, ""])
    outputs[INTAKE] = json.dumps({
        "generator": Path(__file__).resolve().relative_to(ROOT).as_posix(),
        "input": (ATLAS / "cards.csv").relative_to(ROOT).as_posix(),
        "input_sha256": hashlib.sha256((ATLAS / "cards.csv").read_bytes()).hexdigest(),
        "signal_paths": paths_file.relative_to(ROOT).as_posix(),
        "signal_paths_sha256": hashlib.sha256(paths_file.read_bytes()).hexdigest(),
        "tex_sha256": hashlib.sha256(outputs[TEX].encode("ascii")).hexdigest(),
        "figures": records,
    }, indent=2) + "\n"
    if args.check:
        expected_svgs = {path for path in outputs if path.suffix == ".svg"}
        actual_svgs = set(ATLAS.glob("*.svg"))
        if expected_svgs != actual_svgs:
            parser.exit(1, "Atlas SVG set differs from generator inputs\n")
        for path, content in outputs.items():
            if not path.is_file() or path.read_bytes() != content.encode("ascii"):
                parser.exit(1, f"Atlas output differs: {path.relative_to(ROOT)}\n")
    else:
        for path, content in outputs.items():
            path.write_bytes(content.encode("ascii"))
    print(f"{len(records)} SVGs, {len(diagrams) - 1} TeX diagrams and one intake manifest")


if __name__ == "__main__":
    main()
