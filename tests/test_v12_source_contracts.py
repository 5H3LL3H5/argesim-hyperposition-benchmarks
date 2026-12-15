"""Offline v12 source checks, with no build, training or CFD run."""

import ast
import cmath
import csv
import hashlib
import json
import math
import re
from fractions import Fraction
from pathlib import Path
from statistics import median
from zipfile import ZipFile
from xml.etree import ElementTree

from argesim_benchmarks.runner import CONTRACTS
from argesim_benchmarks.solvers.sciml.diagnostics import ComputeBudgetRecord
from nsa_devs.calendars import LadderQueue
from nsa_devs.hypertime import HyperTime

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "book/canonical"
QUALITY = ROOT / "docs/quality/didactic_excellence"


def test_cp2_string_profile_errors_keep_grid_and_time_distinct():
    from argesim_benchmarks.models.cp2_parallel_and_distributed import (
        CP2SwingingRopeParameters,
        cp2_swinging_rope_implicit,
    )

    source = next((CANONICAL / "band3").glob("ch27_*.tex")).read_text(encoding="ascii")
    section = source.split(r"\label{subsec:III_5_string}", 1)[1].split(r"\bookfigure", 1)[0]
    archive = json.loads((ROOT / "docs/evidence/cp2-operators.json").read_bytes())["rope"]["canonical"]

    def pluck(x):
        # Odd, 2L-periodic extension of the initial triangle (L = 0.5 m).
        y = (x + 0.5) % 1.0 - 0.5
        return math.copysign(0.2 * min(abs(y), 0.5 - abs(y)), y)

    def norm(field):
        return math.sqrt(math.fsum(x * x for x in field))

    def error(field, reference):
        return norm(a - b for a, b in zip(field, reference, strict=True)) / norm(reference)

    rows = []
    for nodes in (65, 501):
        parameters = CP2SwingingRopeParameters(interior_points=nodes - 2)
        assert (parameters.length, parameters.nu, parameters.h) == (0.5, 0.06, 0.05)
        h = 0.01
        result = cp2_swinging_rope_implicit(
            parameters=parameters, time_step=h, t_bound=8, positions=(), snapshot_times=(5, 8)
        )
        x = result.snapshot_positions
        assert len(x) == nodes
        # Central differences with the half acceleration term on the first step.
        previous = current = list(map(pluck, x))
        courant = h * parameters.nu * (nodes - 1) / parameters.length
        for step in range(1, 801):
            scale = courant**2 * (0.5 if step == 1 else 1.0)
            interior = [
                2 * current[j] - previous[j]
                + scale * (current[j - 1] - 2 * current[j] + current[j + 1])
                for j in range(1, nodes - 1)
            ]
            previous, current = current, [0.0, *interior, 0.0]
            if step not in (500, 800):
                continue
            t = step // 100
            i = int(step == 800)
            ref = [(pluck(p - 0.06 * t) + pluck(p + 0.06 * t)) / 2 for p in x]
            newmark, verlet = error(result.snapshots[i], ref), error(current, ref)
            item = archive[str(nodes)][i]
            assert item["time_s"] == t
            assert math.isclose(newmark, item["newmark_relative_l2"], abs_tol=1e-11)
            rows.append(f"{nodes} & {t} & {100 * newmark:.3f} & {100 * verlet:.3f}")
    actual = [line.strip().removesuffix(r"\\").strip().replace("{,}", ".")
              for line in section.splitlines() if re.match(r"\s*(65|501)\s*&", line)]
    assert actual == rows
    assert "Auslenkung" in section and "d'Alembert" in section
    assert "Energie-/Profilfehler" not in section


def test_simplified_newton_uses_unrounded_vectors_for_residuals():
    source = next((CANONICAL / "band2").glob("ch13_*.tex")).read_text(encoding="ascii")
    example = source.split(r"\label{bsp:II_3_newton_fd}", 1)[1].split(r"\end{rechenbeispiel}", 1)[0]

    def residual(x, y):
        return (11 * x - y) / 10 - 1, 11 * y - x**2 / 10 - Fraction(1, 2)

    x, y = Fraction(138, 151), Fraction(8, 151)
    first, second = residual(x, y)
    assert first == 0 and second == Fraction(-169, 228010)
    # First row enforces dy = 11 dx. The second row is frozen at x = 1.
    dx = -second / (121 - Fraction(1, 5))
    assert dx == Fraction(169, 27543608)
    u, v = residual(x + dx, y + 11 * dx)
    assert u == 0 and math.isclose(float(v), 1.05644477698e-7, rel_tol=1e-10)
    rounded = residual(Fraction("0.913913"), Fraction("0.053048"))
    assert math.hypot(*rounded) > 40 * float(v)
    for term in (r"\frac{1}{151}", r"-\frac{169}{228010}", r"\frac{169}{27543608}",
                 r"1{,}056\cdot 10^{-7}"):
        assert term in example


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


def test_listing_crosswalk_uses_exact_inventory_spans():
    inventory = QUALITY / "v12/listing-inventory.csv"
    with inventory.open(newline="", encoding="ascii") as handle:
        rows = list(csv.DictReader(handle))
    evidence = (QUALITY / "v12/listings-provenance-evidence.md").read_text(encoding="ascii")
    spans = re.findall(r"^\| (\d+) \| ([^:|]+):(\d+)-(\d+) \|", evidence, re.MULTILINE)
    assert len(spans) == len(rows) == 82
    for ordinal, (span, row) in enumerate(zip(spans, rows, strict=True), 1):
        number, chapter, first, last = span
        source = ROOT / row["path"]
        if source.parent.name == "appendices":
            expected = source.name[3]
        else:
            band = int(source.parent.name[-1])
            expected = "I" * band + "." + str(int(source.name[2:4]) - (0, 10, 22)[band - 1])
        assert (int(number), chapter) == (ordinal, expected)
        assert (first, last) == (row["candidate_line"], row["candidate_end_line"])
        lines = source.read_bytes().splitlines(keepends=True)
        body = b"".join(lines[int(first) - 1:int(last)]).strip()
        # Some environments share their final line with a following \endgroup.
        end = ("\\end{" + row["form"] + "}").encode("ascii")
        assert body.startswith(("\\begin{" + row["form"] + "}").encode("ascii"))
        assert body.index(end) >= len(body) - len(lines[int(last) - 1])
        block = body[:body.index(end) + len(end)]
        assert hashlib.sha256(block).hexdigest() == row["candidate_sha256"]


def test_d2q9_neighbors_and_measured_layout_ratio():
    performance = next((CANONICAL / "band2").glob("ch22_*.tex")).read_text()
    studies = next((CANONICAL / "band3").glob("ch28_*.tex")).read_text()
    # Each internal crossing adds two diagonal neighbors. Each pair sends both ways.
    for rows, cols, expected in ((1, 8, 10766), (2, 4, 6140)):
        cuts = rows + cols - 2
        crossings = (rows - 1) * (cols - 1)
        pairs = (rows - 1) * cols + (cols - 1) * rows + 2 * crossings
        assert 2 * cuts * (3 * 257 - 2) - 4 * crossings == expected
        assert f"${2 * pairs}$ gerichtete Rangbeziehungen" in studies
    assert r"$7$ Rangpaaren" in performance
    archive = ROOT / "docs/quality/grand_revision/traceability/data/m3_perf_scaling_study.json"
    layout = json.loads(archive.read_bytes())["benchmarks"]["lbm_d2q9_aos_vs_soa"]
    ratio = layout["aos"]["wall_s"] / layout["soa"]["wall_s"]
    row, = (line for line in studies.splitlines() if "Lokal: LBM C++20" in line)
    assert f"{ratio:.3f}".replace(".", "{,}") in row
    assert "L2/L3-resident" not in row


def test_mpi_halo_layouts_use_their_own_measurements():
    data = ROOT / "docs/lehrbuch/gesamtausgabe/rechenlabor/pdes_partitionierung"
    with ZipFile(data / "PDES_Partitionierung_Messpaket.zip") as archive:
        runs = [json.loads(line) for line in archive.read("d2q9_paired.jsonl").splitlines()]
        kernel = archive.read("d2q9_halos.cpp")
    assert b"st=(n+15)/16*16" in kernel and b"sb[i]=b[si[i]]" in kernel
    assert all(r["steps"] == 1024 and r["equal_published_solver"] for r in runs)

    def runtime(px, py):
        times = [r["kernel_s"] for r in runs if (r["px"], r["py"]) == (px, py)]
        assert len(times) == 3
        return median(times)

    studies = next((CANONICAL / "band3").glob("ch28_*.tex")).read_text()
    solution = (CANONICAL / "appendices/appE_band3_p1_loesungen.tex").read_text()
    performance = next((CANONICAL / "band2").glob("ch22_*.tex")).read_text()
    assert "geschlossener Speicherblock" not in performance and "Strided Packen im Cache" not in performance
    assert r"$272$" in performance and r"\texttt{MPI\_Alltoallv}" in performance
    assert "C/NumPy-Row-Major" not in solution and "Langlaufsieger" not in studies
    assert r'Nicht-zusammenh\"angendes Kopieren' not in studies
    svg = ROOT / "book/figures/band3/fig_III_06b_mpi_row_vs_tile_halo_v11.svg"
    labels = [node.text for node in ElementTree.parse(svg).iter("{http://www.w3.org/2000/svg}text")]
    assert not any("Cache" in label or "Sieger" in label for label in labels)
    for px, py in ((1, 8), (2, 4), (4, 2), (8, 1)):
        ratio = f"{runtime(1, 1) / runtime(px, py):.3f}"
        value = ratio.replace(".", "{,}")
        pair = rf"${px}\times {py}$ (${value}$)"
        assert pair in studies and pair in solution
        if py >= 4:
            assert "S\u2088 = " + ratio.replace(".", ",") in labels
    with ZipFile(data / "Skalierung_Messdaten.zip") as archive:
        base, full = (json.loads(archive.read(f"mpi/log-{p}.json")) for p in (1, 8))
    assert base["steps"] == full["steps"] == 350000
    assert (full["px"], full["py"]) == (2, 4)
    assert round(base["kernel_s"] / full["kernel_s"], 3) == 2.553


def test_c19r_graph_cuts_and_committed_exports_stay_paired():
    data = ROOT / "docs/lehrbuch/gesamtausgabe/rechenlabor/pdes_partitionierung"
    with ZipFile(data / "PDES_Partitionierung_Messpaket.zip") as archive:
        cuts = json.loads(archive.read("c19_nom/maps.json"))
        runs = [json.loads(line) for line in archive.read("c19_nom/cons.jsonl").splitlines()]
    svg = ROOT / "book/figures/band3/fig_III_06b_mpi_row_vs_tile_halo_v11.svg"
    labels = [node.text for node in ElementTree.parse(svg).iter("{http://www.w3.org/2000/svg}text")]
    for layout, title in (("weighted", "Gewichtete Streifen"), ("tiles", "Kacheln")):
        grid, = (r for r in cuts if r["ranks"] == 8 and r["layout"] == layout)
        run, = (r for r in runs if r["ranks"] == 8 and r["layout"] == layout)
        assert run["verified"] and run["mode"] == "conservative"
        edges = 33 * len(grid["cx"]) + 65 * len(grid["cy"])
        assert edges == grid["physical_edges"]
        exports = f"{run['committed_exports']:,}".replace(",", ".")
        first = labels.index(title)
        assert labels[first + 1:first + 3] == [f"{edges} Schnittkanten", f"{exports} Grenzmeldungen"]


def test_c21_residual_bound_matches_the_archived_run():
    archive = ROOT / "docs/evidence/c21-idas.json"
    run = json.loads(archive.read_bytes(), parse_float=Fraction)
    assert run["samples"] == 75960 and run["duration_s"] == Fraction(500, 10**6)
    assert run["idas_events"] == 149
    assert 0 <= Fraction("2.193e-10") - run["max_residual"] < Fraction("1e-13")
    chapter = next((CANONICAL / "band3").glob("ch24_*.tex")).read_text()
    reference, = (line for line in chapter.splitlines() if archive.name in line)
    assert r"75\,960" in reference and r"\le 2{,}193 \cdot 10^{-10}" in reference
    guide = json.loads((QUALITY / "leitbeispiele/LB-02.json").read_bytes())
    for entry in (
        next(s for s in guide["analytical_references"] if "IDAS" in s),
        guide["learning_progression_14_stages"]["10_numerical_verification"],
    ):
        assert archive.name in entry and "<= 2.193e-10" in entry


def test_dortmund_report_is_identified_before_page_references():
    for chapter in ("ch27", "ch31"):
        text = next((CANONICAL / "band3").glob(f"{chapter}_*.tex")).read_text()
        assert text.index("Dortmund-Solverbausteine") < text.index("SB, S.~")


def test_c10_documented_seed_42_matches_the_pooled_statistics():
    from argesim_benchmarks.models.c10_dining_philosophers import c10_task_a

    report = (ROOT / "argesim_benchmarks/models/c10_validation.md").read_text()
    result = c10_task_a()
    row, = (line for line in report.splitlines() if "Our Model Output" in line)
    assert "`seed=42`" in row
    assert f"| {result.overall_avg_waiting_time:.6f} time units |" in row
    assert f"| {result.overall_chopstick_utilisation:.6%} |" in row
    assert f"deadlock time {result.termination_time}." in report


def test_des_examples_distinguish_reference_errors_and_generated_order_books():
    chapter = next((CANONICAL / "band3").glob("ch25_*.tex")).read_text()
    solution = (CANONICAL / "appendices/appE_band3_p1_loesungen.tex").read_text()
    solution = solution.split(r"\label{sol:III_3_5}", 1)[1].split(r"\end{enumerate}", 1)[0]
    catalog = (CANONICAL / "appendices/appB_argesim_katalog_migration.tex").read_text()
    runs = json.loads((ROOT / "docs/C02_PALLET_STUDY_20261120.json").read_bytes())["runs"]
    by_load = {r["num_pallets"]: r for r in runs}
    assert all(not by_load[n]["deadlock"] for n in (13, 14, 25, 49))
    assert by_load[50]["deadlock"]
    for field, target in (("throughput", 1439), ("average_throughput_time", 396)):
        deviation = 100 * (by_load[25][field] / target - 1)
        assert f"{deviation:+.2f}".replace(".", "{,}") in solution
    archive = json.loads((ROOT / "docs/C20_EXPERIMENT_20261120.json").read_bytes())
    books = {r["order_book_sha256"] for r in archive["runs"]}
    assert len(books) == 9 and len(archive["runs"]) == 360
    assert r"$3\cdot3\cdot4\cdot10=360$" in catalog
    assert r"$360$~Archivl\"aufe, $36$~Transportpr\"ufungen" in chapter
    assert sum(r["flow_audit"] is not None for r in archive["runs"]) == 36
    assert "11~Abw." not in chapter
    assert r"Nacharbeits-Bilanz in \texttt{HyperTime}" not in chapter


def test_ladder_direct_refill_discards_the_old_horizon():
    queue = LadderQueue(threshold=2)
    for t in (1, 2, 3, 4):
        queue.push(HyperTime.at(t), str(t), lambda: None)
    assert queue.pop().time == HyperTime.at(1)
    assert queue._top_start == 5
    for t in (7, 9):
        queue.push(HyperTime.at(t), str(t), lambda: None)
    assert [queue.pop().time.macro for _ in range(4)] == [2, 3, 4, 7]
    assert queue._top_start is None
    queue.push(HyperTime.at(8), "8", lambda: None)
    assert [queue.pop().time.macro for _ in range(2)] == [8, 9]

    algorithm = _ladder_algorithm()
    assert r"l\"osche $h$" in algorithm and r"h=\max(" in algorithm


def _ladder_algorithm():
    chapter = (CANONICAL / "band2/ch19_ereigniskalender_scheduler.tex").read_text(encoding="ascii")
    return chapter.split(r"\label{alg:II_9_ladder_rung}", 1)[1].split(r"\end{algorithmus}", 1)[0]


def test_ladder_group_size_and_bucket_count_are_distinct():
    queue = LadderQueue(threshold=2)
    for t in (1, 2, 3):
        queue.push(HyperTime.at(t), str(t), lambda: None)
    assert queue.peek().time == HyperTime.at(1)
    assert queue._rungs[0].nbuckets == 4
    algorithm = _ladder_algorithm()
    assert r"\abs{G}" in algorithm and r"\in G" in algorithm and r"\abs{B}" not in algorithm


def test_ladder_diagram_distinguishes_refill_threshold_from_capacity():
    queue = LadderQueue()
    for t in range(1, 33):
        queue.push(HyperTime.at(t), str(t), lambda: None)
    assert queue.peek().time == HyperTime.at(1)
    queue.push(HyperTime.at(33), "33", lambda: None)
    assert len(queue._bottom) == 33
    assert [queue.pop().time.macro for _ in range(33)] == list(range(1, 34))

    drawing = ROOT / "book/figures/band2/fig_II_09_scheduler_heap_calendar_ladder_v11.svg"
    labels = ElementTree.parse(drawing).iterfind(".//{*}text")
    text = " ".join("".join(node.itertext()).strip() for node in labels)
    assert "Standardschwelle" in text and "32" in text and "33" in text
    assert not re.search(r"\u2264\s*32", text)


def test_picard_uniqueness_metadata_agrees_with_the_generator():
    figure = "fig_I_04_picard_contraction_v11"
    folder = ROOT / "book/figures/band1"
    registry = json.loads((QUALITY / "figure_audit/figure_registry_v11.json").read_bytes())
    (record,) = (r for r in registry["figures"] if r["figure_id"] == figure)
    purpose = record["didactic_purpose"]
    assert "can permit non-uniqueness" in purpose
    source = (ROOT / record["source_code"]).read_text(encoding="ascii")
    assert purpose in source
    svg = ElementTree.parse(folder / (figure + ".svg"))
    assert svg.findtext(".//{http://purl.org/dc/elements/1.1/}description") == purpose
    pdf = (folder / (figure + ".pdf")).read_bytes()
    assert b"/Subject (" + purpose.encode("ascii") + b")" in pdf


def test_generated_figures_and_inline_replacements_are_disjoint():
    directory = ROOT / "book/figures"
    registry = json.loads((QUALITY / "figure_audit/figure_registry_v11.json").read_bytes())
    drawings = {r["figure_id"]: r for r in registry["figures"]}
    assert len(drawings) == len(registry["figures"])
    for path in (QUALITY / "leitbeispiele").glob("LB-*.json"):
        diagram = json.loads(path.read_bytes())["system_diagram"]
        assert diagram["primary_figure"] in drawings, path
        assert set(diagram.get("supporting_figures", [])) <= drawings.keys(), path
    inline = {k for k, r in drawings.items() if r.get("source_kind") == "inline_tex"}
    with (directory / "figure_registry.csv").open(newline="", encoding="ascii") as handle:
        rows = list(csv.DictReader(handle))
    generated = {r["figure_id"]: r for r in rows}
    assert len(rows) == len(generated)
    assert drawings.keys() - inline == generated.keys()
    index = ROOT / "docs/quality/grand_revision/traceability/manifest_index.json"
    records = {r["figure_id"]: r for r in json.loads(index.read_bytes())["records"] if r["figure_id"]}
    assert records.keys() == generated.keys()
    for key, row in generated.items():
        assert row["traceability_id"] == records[key]["artifact_id"]
        if drawings[key]["verification_result"] == "pending":
            assert row["visual_check_status"] in {"pending", "pending_w05_w08"}
    for key in inline:
        row = drawings[key]
        source = (ROOT / row["source_code"]).read_bytes()
        label = ("\\label{" + row["book_location"] + "}").encode("ascii")
        block, = (b for b in re.findall(rb"\\begin\{figure\}.*?\\end\{figure\}", source, re.S)
                  if label in b)
        assert hashlib.sha256(block).hexdigest() == row["source_sha256"]
    assert {"fig_I_3_zwei_toene", "fig_III_07_c18_memory_v12", "fig_III_12_decision_map_v12"} <= inline
    retired = {"fig_III_07_sciml_c18_ident", "fig_III_12_method_selection_map"}
    assert retired.isdisjoint(drawings)
    for key in retired:
        for suffix in (".svg", ".pdf"):
            assert not (directory / "band3" / f"{key}{suffix}").exists()
    script = "book/figures/band3/generate_band3_figures.py"
    tree = ast.parse((ROOT / script).read_bytes())
    generators, = (node.value for node in tree.body if isinstance(node, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "GENERATORS" for t in node.targets))
    assert {row.elts[0].value for row in generators.elts} == {
        key for key, row in generated.items() if row["generator_script"] == script
    }
    groups = {
        "band0_learning_maps": {k for k in generated if k.startswith("fig_LB_")},
        "v11_new": {k for k in generated if k.endswith("_v11")},
        "v12_atlas": {k for k in generated if "_atlas_" in k},
        "v12_inline_tex": inline,
    }
    groups["v10_regenerated"] = drawings.keys() - set.union(*groups.values())
    assert registry["counts"] == {"total_figures": len(drawings), **{k: len(v) for k, v in groups.items()}}


def test_source_transfer_overview_fragment_tracks_its_heading():
    transfer = (QUALITY / "v12/source-transfer.md").read_text(encoding="ascii")
    overview = (QUALITY / "v12/v12-completion-overview.md").read_text(encoding="ascii")
    fragments = re.findall(r"\]\(v12-completion-overview\.md#([^)]+)\)", transfer)
    headings = re.findall(r"^## (Anchor evidence .+)$", overview, re.MULTILINE)
    assert len(headings) == 1
    assert headings[0].lower().replace(" ", "-") in fragments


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
    assert rows.keys() == figures.keys()
    for figure_id, row in rows.items():
        assert row["config_sha256"] == hashlib.sha256((ROOT / row["config_path"]).read_bytes()).hexdigest()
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
    with (QUALITY / "v12/catalog-cli.csv").open(newline="", encoding="ascii") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 75
    assert {(r["family"], r["local_cli_task"], r["local_entrypoint"], r["appendix_anchor"])
            for r in rows} == {
        (family, name, task.entrypoint, f"bm:{family}")
        for family, contract in CONTRACTS.items() for name, task in contract.tasks.items()
    }
    for family, contract in CONTRACTS.items():
        section, = (s for s in sections if rf"\label{{bm:{family}}}" in s)
        item, = (line for line in section.splitlines() if r"\item" in line and "CLI" in line)
        names = set(re.findall(r"\\texttt\{([^}]+)\}", item.replace(r"\allowbreak ", "")))
        assert contract.tasks.keys() <= names, (family, contract.tasks.keys() - names)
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
        label = label.replace(r'\"a', "\u00e4").replace(r'\"o', "\u00f6").replace(r'\"u', "\u00fc")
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


def test_atlas_accents_match_in_svg_and_tex():
    tex = (CANONICAL / "band3/atlas_diagrams_v12.tex").read_text()
    for key, label in {
        "fnogno": "Regul\u00e4res Raster",
        "lno": "Kausalit\u00e4tstest",
        "pinn": "L\u00f6sungsfunktion u",
        "uqno": "L\u00f6sungsop. G",
    }.items():
        svg = ROOT / f"book/figures/band3/atlas/fig_III_08_atlas_{key}.svg"
        assert label in {node.text for node in ElementTree.parse(svg).findall("{*}text")}
        macro = tex.split(rf"\csname argeatlas{key}\endcsname", 1)[1].split(r"\end{picture}", 1)[0]
        escaped = label.replace("\u00e4", r'\"a').replace("\u00f6", r'\"o')
        assert "{" + escaped + "}" in macro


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
            "Publ.: Eingabefeld|L\u00f6sungsop. G|Risikoband",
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
            "Ort und Zeit|Instanznetz|L\u00f6sungsfunktion u|Auswertung",
            "L\u00f6sungsfunktion u|u + Ableitungen (AD)|PDE-Residuum|Physikverlust",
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
