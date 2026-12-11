"""Offline v12 source checks, with no build, training or CFD run."""

import cmath
import csv
import hashlib
import json
import math
import re
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree

from argesim_benchmarks.runner import CONTRACTS
from argesim_benchmarks.solvers.sciml.diagnostics import ComputeBudgetRecord

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "book/canonical"
QUALITY = ROOT / "docs/quality/didactic_excellence"


def test_two_tone_figure_tracks_its_signal_and_one_sided_amplitudes():
    count, sample_rate = 160, 4000
    signal = [
        math.cos(math.tau * 50 * n / sample_rate)
        + 0.5 * math.cos(math.tau * 200 * n / sample_rate)
        for n in range(count)
    ]
    for frequency, k, amplitude in ((50, 2, 1), (200, 8, 0.5)):
        assert frequency == k * sample_rate // count
        coefficient = sum(
            val * cmath.exp(-1j * math.tau * k * n / count)
            for n, val in enumerate(signal)
        ) / count
        assert math.isclose(2 * abs(coefficient), amplitude, abs_tol=1e-12)

    chapter = next((CANONICAL / "band1").glob("ch03_*.tex")).read_text()
    figure = chapter.split(r"\begin{picture}(142,43)", 1)[1].split(r"\end{picture}", 1)[0]
    coordinates = re.findall(r"^\\qbezier\((\d+\.\d+),(\d+\.\d+)\)", figure, re.MULTILINE)
    assert len(coordinates) == count
    for n, (x, y) in enumerate(coordinates):
        assert math.isclose(float(x), 3 + 60 * n / count, abs_tol=0.00051)
        assert math.isclose(float(y), 18 + 8 * signal[n], abs_tol=0.00051)
    for x in (94, 124):
        assert rf"\put({x},4){{\line(0,1){{2}}}}" in figure
        assert rf"\put({x},5){{\color" in figure


def test_euler_stability_ratio_does_not_depend_on_time_units():
    for rate in (1, 10**6):
        step = 1 / (100 * rate)
        assert math.isclose(step / (2 / rate), 1 / 200)
        result = 1.0
        for _ in range(100):
            result += step * (-rate * result)
        assert math.isclose(result, 0.36603234, abs_tol=5e-9)
    chapter = next((CANONICAL / "band2").glob("ch17_*.tex")).read_text()
    assert "0{,}36603234" in chapter
    assert "dimensionsbehaftete Rate" in chapter
    assert r"a \gg 1" not in chapter


def test_pipeline_contract_and_both_amortization_cases():
    chapter = (CANONICAL / "band3/ch30_neural_operators.tex").read_text()
    block = chapter.split(r"\label{alg:III_8_pipeline}", 1)[1].split(r"\end{algorithmus}", 1)[0]
    for token in ("Ausgabe", "Trajektorien-ID", "Fehler", "kein g", "Checkpoint", "300 Abfragen"):
        assert token in block
    for classic, expected in ((0.5, 300.0), (0.1, math.inf), (0.05, math.inf)):
        budget = ComputeBudgetRecord("fixture", 1, 0, 100, 20, 0.1, classic)
        assert budget.breakeven_queries == expected


def test_two_node_dual_witness_is_scoped_and_recomputes_exactly():
    matrix = ((3, -1), (-1, 3))

    def apply(values):
        return tuple(sum(a * b for a, b in zip(row, values, strict=True)) for row in matrix)

    exact = (Fraction(3, 8), Fraction(1, 8))
    proposal = (Fraction(1, 3), 0)
    witness = (Fraction(1, 8), Fraction(1, 3))
    assert apply(exact) == (1, 0)
    residual = tuple(b - a for a, b in zip(apply(proposal), (1, 0), strict=True))
    dual_defect = tuple(b - a for a, b in zip(apply(witness), (0, 1), strict=True))
    estimate = proposal[1] + sum(a * b for a, b in zip(witness, residual, strict=True))
    bound = sum(map(abs, dual_defect)) * max(map(abs, residual))
    assert estimate == Fraction(1, 9)
    assert abs(exact[1] - estimate) == Fraction(1, 72) <= bound == Fraction(1, 18)
    chapter = (CANONICAL / "band3/ch31_fehler_ood_uq_hybrid.tex").read_text()
    assert "Zweiknotenmodell" in chapter
    assert "FNO-Rollout" in chapter
    assert "1/72" in chapter


def test_atlas_traceability_has_twenty_unique_embedded_drawings():
    intake_path = QUALITY / "figure_audit/atlas_v12_intake.json"
    intake = json.loads(intake_path.read_text())
    records = intake["figures"]
    paths = json.loads((ROOT / intake["signal_paths"]).read_text())
    explicit_ids = {f"fig_III_08_atlas_{key}" for key in paths if key != "source_locators"}
    ids = {item["figure_id"] for item in records}
    assert len(records) == len(ids) == 20
    bib = "\n".join(path.read_text() for path in CANONICAL.glob("*.bib"))
    bibliography_keys = set(re.findall(r"^@\w+\{([^,]+),", bib, re.MULTILINE))
    chapter = (ROOT / records[0]["chapter"]).read_text()
    atlas_dimensions = {}
    for item in records:
        assert chapter.count(r"\label{" + item["anchor"] + "}") == 1
        diagram = ElementTree.parse(ROOT / item["svg"]).getroot()
        height = 180 if item["figure_id"] in explicit_ids else 150
        assert diagram.attrib["viewBox"] == f"0 0 700 {height}"
        atlas_dimensions[item["figure_id"]] = ("700", str(height))
        assert diagram.find("{*}desc") is not None
        source = item["architecture_source"]
        assert source in bibliography_keys or source == "HybridCorrectedSolver in operators.py"
    for filename in ("figure_registry.csv", "figure_registry_band3_v11.csv"):
        with (ROOT / "book/figures" / filename).open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        registered = {row["figure_id"]: row for row in rows}
        assert len(registered) == len(rows)
        assert ids <= registered.keys()
        for fig, dimensions in atlas_dimensions.items():
            row = registered[fig]
            assert (row["print_width_pt"], row["print_height_pt"]) == dimensions
            if fig in explicit_ids:
                assert "book/figures/band3/atlas/signal_paths.json" in row["input_data_paths"].split(";")
    audit = json.loads((QUALITY / "figure_audit/figure_registry_v11.json").read_text())
    registered = [row["figure_id"] for row in audit["figures"]]
    assert len(set(registered)) == len(registered) == audit["counts"]["total_figures"]
    assert ids <= set(registered)


def test_atlas_current_intake_matches_the_traceability_records():
    intake_path = QUALITY / "figure_audit/atlas_v12_intake.json"
    intake = intake_path.read_bytes()
    figures = {row["figure_id"]: row for row in json.loads(intake)["figures"]}
    traceability = ROOT / "docs/quality/grand_revision/traceability"
    fragment = json.loads((traceability / "manifests/v12_fig_atlas.json").read_text())
    index = json.loads((traceability / "manifest_index.json").read_text())
    indexed = {row["artifact_id"]: row for row in index["records"]}
    rows = {row["figure_id"]: row for row in fragment["records"]}
    current_intake = {
        "path": intake_path.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(intake).hexdigest(),
    }
    for key in ("uno", "localno", "fnogno", "rno", "fmno"):
        figure_id = f"fig_III_08_atlas_{key}"
        row = rows[figure_id]
        assert row["current_intake"] == current_intake
        assert row["data_path"] == figures[figure_id]["svg"]
        assert row["data_sha256"] == figures[figure_id]["svg_sha256"]
        assert indexed[row["artifact_id"]] == row


def test_appendix_covers_every_registered_family_and_cli_task():
    appendix = (CANONICAL / "appendices/appB_argesim_katalog_migration.tex").read_text()
    appendix = re.sub(r"(?<!\\)((?:\\\\)*)%[^\n]*", r"\1", appendix)
    labels = re.findall(r"\\label\{bm:([^}]+)\}", appendix)
    assert sorted(labels) == sorted(CONTRACTS)
    assert len(CONTRACTS) == 24
    assert sum(len(family.tasks) for family in CONTRACTS.values()) == 75
    assert "lokale Kennungen, keine offizielle numerische Abnahme" in appendix
    expected_pilots = {
        "C10": ("C10", "Diese lokale Konvention ist kein Nachweis"),
        "C13": ("C13R", "Die drei linearen Endpunkte belegen weder das nichtlineare A"),
        "C19R": ("C19R", r"Die lokale Nahfeldrechnung belegt keine Parit\"at der offiziellen A/B-Profile"),
        "CP2": ("CP2", "Ein gemeinsamer C2-Feld- und Zeitnachweis zum Originalaufbau ist damit nicht belegt"),
    }
    sections = re.split(r"(?m)^\\subsection\{", appendix)
    for identifier, (pilot, limitation) in expected_pilots.items():
        section, = (s for s in sections if rf"\label{{bm:{identifier}}}" in s)
        heading = rf"\textbf{{Lehrpilot {pilot} (SNE~"
        assert section.count(heading) == 1, identifier
        assert limitation in " ".join(section.split(heading)[1].split()), identifier


def _resolve_drawn_edges(boxes, arrows):
    def endpoint(point):
        x, y = point
        matches = [
            name for (left, top, right, bottom), name in boxes
            if (x in (left, right) and top <= y <= bottom)
            or (y in (top, bottom) and left <= x <= right)
        ]
        assert len(matches) == 1, (point, matches)
        return matches[0]

    for points in arrows:
        for (x, y), (ex, ey) in zip(points, points[1:]):
            assert (x == ex) != (y == ey)
            for (left, top, right, bottom), name in boxes:
                if x == ex:
                    crosses = left < x < right and max(min(y, ey), top) < min(max(y, ey), bottom)
                else:
                    crosses = top < y < bottom and max(min(x, ex), left) < min(max(x, ex), right)
                assert not crosses, (points, name)
    edges = [(endpoint(points[0]), endpoint(points[-1])) for points in arrows]
    assert len(edges) == len(set(edges))
    return set(edges)


def _svg_atlas_graph(path):
    svg = ElementTree.parse(path).getroot()
    boxes = []
    for rect, label in zip(
        (rect for rect in svg.findall("{*}rect") if "rx" in rect.attrib),
        (label for label in svg.findall("{*}text") if label.get("text-anchor") == "middle"),
        strict=True,
    ):
        x, y, width, height = (int(rect.attrib[attr]) for attr in ("x", "y", "width", "height"))
        assert x <= float(label.attrib["x"]) <= x + width
        assert y <= int(label.attrib["y"]) <= y + height
        boxes.append(((x, y, x + width, y + height), label.text))
    arrows = [
        [(int(x), int(y)) for x, y in re.findall(r"[ML](\d+) (\d+)", edge.attrib["d"])]
        for edge in svg.findall("{*}path")
        if edge.get("marker-end") == "url(#arrow)"
    ]
    return boxes, _resolve_drawn_edges(boxes, arrows)


def _tex_atlas_graph(tex, key):
    body = tex.split(rf"\csname argeatlas{key}\endcsname", 1)[1].split(r"\end{picture}", 1)[0]
    height = int(re.search(r"\\begin\{picture\}\(\d+,(\d+)\)", body)[1])
    boxes = []
    for x, y, w, h, label in re.findall(
        r"\\put\((\d+),(\d+)\)\{\\framebox\((\d+),(\d+)\)\{([^}]+)\}", body,
    ):
        x, y, w, h = map(int, (x, y, w, h))
        boxes.append(((x, height - y - h, x + w, height - y), label))
    arrows, points = [], []
    for x, y, kind, dx, dy, length in re.findall(
        r"\\put\((\d+),(\d+)\)\{\\(line|vector)\((-?\d),(-?\d)\)\{(\d+)\}\}", body,
    ):
        x, y, dx, dy, length = map(int, (x, y, dx, dy, length))
        start = (x, height - y)
        if points:
            assert points[-1] == start
        else:
            points = [start]
        points.append((x + dx * length, height - y - dy * length))
        if kind == "vector":
            arrows.append(points)
            points = []
    assert not points
    return boxes, _resolve_drawn_edges(boxes, arrows)


def test_astra_atlas_delta_draws_the_required_node_roles_and_edges():
    # Chains encode the expected architecture independently of the generator's graph inputs.
    expected = {
        "uno": (
            "Encodermerkmale|Verkleinerung|Grober Operator|Hochskalierung|Fusion (Concat)|Feiner Decoder",
            "Encodermerkmale|Feiner Encoder-Skip|Fusion (Concat)",
        ),
        "localno": (
            "Rastermerkmale|FFT|Modenmischung|iFFT|Addition|GELU",
            "Rastermerkmale|Lokalfilter 3x3|Addition",
            "Rastermerkmale|Skip 1x1|Addition",
        ),
        "fno": (
            "Geliftetes Feld v|FFT|Modenmischung R|iFFT|Addition|Aktivierung",
            "Geliftetes Feld v|Punktweise Wv|Addition",
        ),
        "codano": (
            "Publ.: Feldtokens|Q, K als Felder|L2 + Softmax|V-Summe mit A|Publ.: Ausgabefeld",
            "Publ.: Feldtokens|V als Felder|V-Summe mit A",
            "Lokal: Feldtokens|Q, K je Punkt|Punktprod. + Softmax|V-Summe mit A(x)|Lokal: Ausgabefeld",
            "Lokal: Feldtokens|V je Punkt|V-Summe mit A(x)",
        ),
        "uqno": (
            "Publ.: Eingabefeld|Loesungsop. G|Risikoband",
            "Publ.: Eingabefeld|Residualop. E|Risikoband",
            "Lokal: Eingabefeld|FNO-Rumpf|Mittel und Skala|Konformes Band",
        ),
        "deeponet": (
            "Eingabesensoren|Branch b|Skalarprodukt|Punktwert",
            "Abfragekoordinate|Trunk t|Skalarprodukt",
        ),
        "hno": (
            "Geliftetes Feld v|Toeplitz-Faltung|Addition|Aktivierung",
            "Geliftetes Feld v|Hankel-Randterm|Addition",
            "Geliftetes Feld v|Lokal Wv + b|Addition",
        ),
        "wlno": (
            "Geliftetes Feld v|IN + Laplace|Gewichtete Fusion|Addition|Ausgabefeld",
            "Geliftetes Feld v|IN + Wavelet|Gewichtete Fusion",
            "Geliftetes Feld v|Lokal Wloc v|Addition",
        ),
        "hybrid": (
            "Eingabe x|Physik P (aktiv)|Addition P + sR|Auswahl / Mischung|Ausgabefeld",
            "Eingabe x|Korrektur sR (aktiv)|Addition P + sR",
            "Eingabe x|Fallback bei Bedarf|Auswahl / Mischung",
            "Eingabe x|OOD / Gewicht|Auswahl / Mischung",
        ),
        "pinn": (
            "Ort und Zeit|Instanznetz|Loesungsfunktion u|Auswertung",
            "Loesungsfunktion u|u + Ableitungen (AD)|PDE-Residuum|Physikverlust",
            "PDE-Vorgabe|PDE-Residuum",
        ),
        "pino": (
            "PDE-Eingabefeld|Gelernter Operator|Vorhersagefeld|Abfragefeld",
            "Vorhersagefeld|Feld + Ableitungen|PDE-Residuum|Physikverlust",
            "PDE und Parameter|PDE-Residuum",
        ),
    }
    tex = (CANONICAL / "band3/atlas_diagrams_v12.tex").read_text()
    for key, chains in expected.items():
        labels = [chain.split("|") for chain in chains]
        required_nodes = {node for chain in labels for node in chain}
        required_edges = {edge for chain in labels for edge in zip(chain, chain[1:])}
        svg = ROOT / f"book/figures/band3/atlas/fig_III_08_atlas_{key}.svg"
        for boxes, edges in (_svg_atlas_graph(svg), _tex_atlas_graph(tex, key)):
            assert len(boxes) == len(required_nodes), key
            assert {label for _, label in boxes} == required_nodes, key
            missing = required_edges - edges
            unexpected = edges - required_edges
            assert not (missing or unexpected), (key, missing, unexpected)
