"""Offline v12 source checks, with no build, training or CFD run."""

import cmath
import csv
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
    for token in ("Ausgabe", "Trajektorien-IDs", "Fehler", "kein g", "Checkpoint", "300 Abfragen"):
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
    records = json.loads(intake_path.read_text())["figures"]
    ids = {item["figure_id"] for item in records}
    assert len(records) == len(ids) == 20
    bib = "\n".join(path.read_text() for path in CANONICAL.glob("*.bib"))
    bibliography_keys = set(re.findall(r"^@\w+\{([^,]+),", bib, re.MULTILINE))
    chapter = (ROOT / records[0]["chapter"]).read_text()
    for item in records:
        assert chapter.count(r"\label{" + item["anchor"] + "}") == 1
        diagram = ElementTree.parse(ROOT / item["svg"]).getroot()
        assert diagram.attrib["viewBox"] == "0 0 700 150"
        assert diagram.find("{*}desc") is not None
        source = item["architecture_source"]
        assert source in bibliography_keys or source == "HybridCorrectedSolver in operators.py"
    for filename in ("figure_registry.csv", "figure_registry_band3_v11.csv"):
        with (ROOT / "book/figures" / filename).open(newline="") as handle:
            registered = [row["figure_id"] for row in csv.DictReader(handle)]
        assert len(set(registered)) == len(registered)
        assert ids <= set(registered)
    audit = json.loads((QUALITY / "figure_audit/figure_registry_v11.json").read_text())
    registered = [row["figure_id"] for row in audit["figures"]]
    assert len(set(registered)) == len(registered) == audit["counts"]["total_figures"]
    assert ids <= set(registered)


def test_appendix_covers_every_registered_family_and_cli_task():
    appendix = (CANONICAL / "appendices/appB_argesim_katalog_migration.tex").read_text()
    assert set(re.findall(r"\\label\{bm:([^}]+)\}", appendix)) == set(CONTRACTS)
    assert len(CONTRACTS) == 24
    assert sum(len(family.tasks) for family in CONTRACTS.values()) == 75
    for identifier in ("C10", "C13", "C19R", "CP2"):
        assert re.search(r"\\label\{bm:" + identifier + r"\}.*?Quellpilot", appendix, re.DOTALL)
