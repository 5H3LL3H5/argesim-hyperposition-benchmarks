"""Offline controls for the v12 source transfer's independent teaching examples."""

import csv
import hashlib
import json
import math
import re
import tempfile
import unittest
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.sparse.linalg import minres

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "docs/quality/didactic_excellence/v12/source-transfer-matrix.csv"


def _active_label_lines(source):
    # A percent starts a comment after an even number of backslashes, including zero.
    uncommented = re.sub(r"(?<!\\)((?:\\\\)*)%[^\n]*", r"\1", source)
    lines = defaultdict(list)
    for number, line in enumerate(uncommented.splitlines(), 1):
        for label in re.findall(r"\\label\{([^}]+)\}", line):
            lines[label].append(number)
    return lines


def _check_current_addresses(addresses, root):
    labels = {}
    for address in sorted(addresses):
        location, label = address.split("#", 1)
        path, line = location.rsplit(":", 1)
        if path not in labels:
            labels[path] = _active_label_lines((root / path).read_text(encoding="ascii"))
        assert labels[path][label] == [int(line)], address


def test_source_matrix_keeps_physical_addresses_and_resolves_current_book_targets():
    with MATRIX.open(encoding="utf-8", newline="") as ledger:
        rows = {row["item_id"]: row for row in csv.DictReader(ledger)}

    assert len(rows) == 169
    assert Counter(row["source_id"] for row in rows.values()) == {
        "RP": 4, "SB": 65, "ST": 84, "ZIP": 16,
    }
    duplicates = {key: row["duplicate_of"] for key, row in rows.items() if row["duplicate_of"]}
    assert duplicates == {f"ST-P{page:03}": f"SB-P{page:03}" for page in range(1, 66)}
    assert {key for key, row in rows.items() if row["implementation_status"] == "NO_TRANSFER"} == {
        f"SB-P{page:03}" for page in range(22, 32)
    }
    assert {key for key, row in rows.items() if row["implementation_status"] == "DUPLICATE"} == set(
        duplicates
    )
    zip_rows = [row for row in rows.values() if row["source_id"] == "ZIP"]
    assert sum(bool(row["zip_entry_sha256"]) for row in zip_rows) == 15
    assert sum(" + innerer BELEGE.sha256-Eintrag" in row["integrity_scope"] for row in zip_rows) == 11

    addresses = {address for row in rows.values() for address in row["binding_at_integration"].split(" | ")}
    _check_current_addresses(addresses, ROOT)


def test_followup_book_links_match_the_current_matrix():
    evidence = MATRIX.with_name("listings-provenance-evidence.md").read_text("ascii")
    with MATRIX.open(encoding="ascii", newline="") as ledger:
        rows = [r for r in csv.DictReader(ledger) if r["followup_teaching_transfer"]]
    assert len(rows) == 12
    for row in rows:
        key = row["item_id"]
        line, = [s for s in evidence.splitlines() if s.startswith(f"| {key} |")]
        links = re.findall(r"\(\.\./\.\./\.\./\.\./(book/canonical/[^)]+\.tex)#L(\d+)\)", line)
        targets = [
            address.split("#")[0].rsplit(":", 1)
            for address in row["binding_at_integration"].split(" | ")
        ]
        if key == "ZIP-Z15":
            # The evidence links directly to the script paragraph inside the
            # measurement section. The matrix anchors its enclosing heading.
            (chapter, anchor), = targets
            source = (ROOT / chapter).read_text("ascii").splitlines()
            paragraph, = [
                str(i) for i, text in enumerate(source, 1)
                if text.startswith(r"\paragraph{") and r"measure\_run.py" in text
            ]
            assert int(anchor) < int(paragraph)
            assert not any(
                re.match(r"\\(?:section|subsection)\{", text)
                for text in source[int(anchor):int(paragraph) - 1]
            )
            targets = [[chapter, paragraph]]
        assert sorted(links) == sorted(map(tuple, targets)), key


def test_one_line_move_invalidates_recorded_matrix_address():
    label = "subsec:II_3_frozen_system"
    with MATRIX.open(encoding="ascii", newline="") as ledger:
        address, = {ref for row in csv.DictReader(ledger) for ref in row["binding_at_integration"].split(" | ")
                    if ref.endswith("#" + label)}
    location, _ = address.split("#")
    path, line = location.rsplit(":", 1)
    source = (ROOT / path).read_text(encoding="ascii").splitlines(keepends=True)
    source.insert(int(line) - 1, "\n")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / path).parent.mkdir(parents=True)
        (root / path).write_text("".join(source), encoding="ascii")
        with unittest.TestCase().assertRaisesRegex(AssertionError, re.escape(address)):
            _check_current_addresses([address], root)


def test_commented_out_moved_label_is_no_longer_a_target():
    label = "subsec:III_5_dfg_wandnetz"
    declaration = rf"\label{{{label}}}"
    for prefix in ("%", r"50\% Text %", r"Zeilenende\\%"):
        source = "\\subsection{Wandnetz}\n\n" + prefix + declaration
        assert _active_label_lines(source)[label] == []


def test_moved_active_label_still_resolves_after_an_escaped_percent():
    label = "subsec:III_5_dfg_wandnetz"
    declaration = rf"\label{{{label}}}"
    source = "% " + declaration + "\n" + r"Anteil: 50\% " + declaration
    assert _active_label_lines(source)[label] == [2]


def test_open_source_rows_separate_teaching_reproduction_and_rights():
    with MATRIX.open(encoding="ascii", newline="") as ledger:
        rows = list(csv.DictReader(ledger))
    expected_labels = {
        "SB-P013": "subsec:III_5_dfg_3d_vertrag",
        "SB-P017": "subsubsec:III_9_lehrpuls_ablation",
        "SB-P018": "subsubsec:III_9_lehrpuls_feingitter",
        "SB-P036": "subsec:III_5_dfg_wandnetz",
        "SB-P055": "subsec:III_5_dfg_3d_vertrag",
        "SB-P056": "subsec:III_5_dfg_wandnetz",
        "ST-P075": "subsec:III_5_dfg_diskretisierung",
        "ST-P076": "subsec:III_5_dfg_diskretisierung",
        "ST-P077": "subsec:III_5_dfg_diskretisierung",
        "ST-P080": "subsec:III_5_dfg_kraftvergleich",
        "ZIP-Z05": "subsec:III_5_dfg_zyklen",
        "ZIP-Z15": "subsec:II_12_messvertrag",
    }
    open_rows = {row["item_id"]: row for row in rows if row["implementation_status"] == "OPEN"}
    assert open_rows.keys() == expected_labels.keys()
    for item_id, label in expected_labels.items():
        row = open_rows[item_id]
        assert row["followup_teaching_transfer"].startswith("FIXED:")
        assert row["followup_empirical_reproduction"].startswith("OPEN:")
        assert row["followup_object_rights"].startswith("NOT VERIFIED:")
        bindings = {binding.split("#", 1)[1] for binding in row["binding_at_integration"].split(" | ")}
        assert label in bindings
    assert "abgetasteten Extrema" in open_rows["ZIP-Z05"]["group_dispositions"]
    assert "Kontinuierliche Extrema" in open_rows["ZIP-Z05"]["group_dispositions"]


def test_reported_z05_period_and_st80_force_partition_arithmetic():
    period = Fraction("25.5025") - Fraction("25.1625")
    assert period == Fraction("0.34")
    assert Fraction("0.10") / period == Fraction(5, 17)

    surface_force = Fraction("0.26570") + Fraction("0.00081")
    assert surface_force == Fraction("0.26651")
    assert Fraction("0.27263") - surface_force == Fraction("0.00612")


def test_cn_trapezoid_uses_both_endpoint_slopes():
    h = Fraction(1, 2)
    euler = 1 - h
    backward_euler = 1 / (1 + h)
    cn = (1 - h / 2) / (1 + h / 2)
    exact = math.exp(-float(h))
    assert (euler, backward_euler, cn) == (Fraction(1, 2), Fraction(2, 3), Fraction(3, 5))
    assert cn - 1 == h * (-1 - cn) / 2
    assert abs(cn - exact) < min(abs(euler - exact), abs(backward_euler - exact))


def test_picard_and_newton_use_different_linearizations_of_same_be_step():
    h, old_value, initial = Fraction(1, 4), Fraction(5, 4), Fraction(1, 2)

    def residual(value):
        return value + h * value**2 - old_value

    picard = [initial]
    newton = [initial]
    for _ in range(2):
        picard.append(old_value / (1 + h * picard[-1]))
        value = newton[-1]
        newton.append(value - residual(value) / (1 + 2 * h * value))
    assert residual(1) == 0
    assert picard[1:] == [Fraction(10, 9), Fraction(45, 46)]
    assert newton[1:] == [Fraction(21, 20), Fraction(2441, 2440)]
    assert 0 < abs(residual(newton[-1])) < abs(residual(picard[-1]))


def test_same_probe_difference_opposite_pressure_lift():
    radius, amplitude = 0.05, 2.5
    width = 2 * np.pi / 128
    angles = width * (np.arange(128) + 0.5)
    for sign in (-1, 1):
        probes = amplitude * (np.cos([np.pi, 0]) + sign * np.sin([np.pi, 0]))
        pressure = amplitude * (np.cos(angles) + sign * np.sin(angles))
        lift = -radius * width * np.dot(pressure, np.sin(angles))
        np.testing.assert_allclose(probes[0] - probes[1], -2 * amplitude)
        np.testing.assert_allclose(lift, -sign * np.pi * radius * amplitude)


def test_spatially_varying_field_mixture_changes_flux_and_divergence():
    # Constant constituent velocities are individually divergence-free.
    first, second = np.array([1.0, 0.0]), np.array([0.0, 0.0])
    grad_gamma = np.array([1.0, 0.0])
    # gamma=x. The two vertical faces have opposite outward normals.
    flux = first[0] - second[0]
    assert grad_gamma @ (first - second) == flux == 1
    # u=(x^2-x,0) vanishes at both vertical boundaries, but its local divergence changes sign.
    left, right = 0, 1
    assert (right**2 - right) - (left**2 - left) == 0
    assert (2 * Fraction(1, 4) - 1, 2 * Fraction(3, 4) - 1) == (Fraction(-1, 2), Fraction(1, 2))


def test_causal_prefix_positive_and_future_using_negative_control():
    first, changed_suffix = (1, 2, 3), (1, 2, 9)

    def causal_prefix(sequence):
        padded = (0, *sequence)
        return tuple(Fraction(padded[i] + padded[i + 1], 2) for i in range(2))

    assert causal_prefix(first) == causal_prefix(changed_suffix) == (Fraction(1, 2), Fraction(3, 2))
    future_using = [Fraction(seq[1] + seq[2], 2) for seq in (first, changed_suffix)]
    assert future_using == [Fraction(5, 2), Fraction(11, 2)]


def test_small_residual_can_leave_an_order_one_coefficient_error():
    matrix = np.diag([1, 1e-8])
    expected, computed = np.ones(2), np.array([1, 0])
    rhs = matrix @ expected
    residual = rhs - matrix @ computed
    dual = np.linalg.solve(matrix.T, [0, 1])
    np.testing.assert_allclose(np.linalg.norm(residual) / np.linalg.norm(rhs), 1e-8)
    assert np.linalg.norm(expected - computed, ord=np.inf) == 1
    np.testing.assert_allclose(dual @ residual, 1)



def test_minres_sign_change_includes_nonzero_continuity_rhs():
    momentum = np.array([[4.0, 1.0], [1.0, 3.0]])
    divergence = np.array([[1.0, -2.0]])
    original = np.block([[momentum, -divergence.T], [divergence, np.zeros((1, 1))]])
    rhs = np.array([3.0, 1.0, 2.0])
    row_signs = np.diag([1, 1, -1])
    symmetric = row_signs @ original
    preconditioner = np.diag([4.0, 3.0, 2.0])
    np.testing.assert_array_equal(symmetric, symmetric.T)
    assert np.linalg.eigvalsh(symmetric)[0] < 0

    solution, info = minres(symmetric, row_signs @ rhs, M=np.linalg.inv(preconditioner), rtol=1e-12)
    assert info == 0
    np.testing.assert_allclose(original @ solution, rhs, atol=1e-12)

    unchecked, info = minres(symmetric, rhs, M=np.linalg.inv(preconditioner), rtol=1e-12)
    assert info == 0
    np.testing.assert_allclose((original @ unchecked)[-1], -rhs[-1])


def test_constant_pressure_shift_preserves_probes_but_breaks_zero_outlet_traction():
    density, viscosity = 2.0, 0.125
    normal = np.array([1.0, 0.0])
    pressure = 4.0
    velocity_normal_derivative = np.array([16.0, 0.0])
    viscous_term = viscosity * velocity_normal_derivative
    shift = 3.0

    np.testing.assert_allclose(viscous_term - pressure / density * normal, [0.0, 0.0])
    shifted_traction = viscous_term - (pressure + shift) / density * normal
    np.testing.assert_allclose(shifted_traction, [-1.5, 0.0])
    front, rear = 5.0, 2.0
    assert (front + shift) - (rear + shift) == front - rear


def test_same_edge_states_can_yield_different_shear_quadrature():
    def forces(order):
        nodes, weights = np.polynomial.legendre.leggauss(order)
        constant_pressure = np.full_like(nodes, 2.0)
        quadratic_shear = nodes**2
        return weights @ constant_pressure, weights @ quadratic_shear

    g1_pressure, g1_shear = forces(1)
    g4_pressure, g4_shear = forces(4)
    np.testing.assert_allclose(g1_pressure, g4_pressure)
    assert g1_shear == 0
    np.testing.assert_allclose(g4_shear, 2 / 3)


def test_mirror_traction_and_reference_status_are_separate():
    reflect = np.diag([1, -1, 1])
    normal = np.array([0.6, 0.8, 0])
    stress = np.array([[5, 6, 2], [6, 3, 4], [2, 4, 1]])
    mirrored_traction = (reflect @ stress @ reflect) @ (reflect @ normal)
    np.testing.assert_allclose(mirrored_traction, reflect @ (stress @ normal))

    original, mirrored, reference = 0.098826, -0.098826, -0.009407
    assert (original + mirrored) / 2 == 0
    np.testing.assert_allclose((original - mirrored) / 2, 0.098826)
    assert 1.3e-13 < 5e-8
    np.testing.assert_allclose(abs(original - reference), 0.108233)
    assert original * reference < 0



def test_original_schematics_are_drawn_and_referenced_in_their_chapters():
    figures = {
        "fig:I_3_zwei_toene": ("ch03", ("DFT", "Einseitige Amplitude", r"\qbezier")),
        "fig:I_7_cn_steigungen": ("ch07", ("Steigungstrapez", r"\qbezier")),
        "fig:I_10_feldoperationen": ("ch10", ("Gradient", "Divergenz", "Rotation", "Laplace")),
        "fig:III_5_dfg_sonden": ("ch27", ("vorn", "hinten", "+x", "+y")),
        "fig:III_5_dfg_druckzellen": ("ch27", ("Zelle 1", "Zelle 2", "Zelle 3", "Druckspuren")),
        "fig:III_5_dfg_spiegel": ("ch27", ("y_o", "H/2", "y_m")),
    }
    registry = ROOT / "docs/quality/didactic_excellence/figure_audit/figure_registry_v11.json"
    inline = {row["book_location"]: row for row in json.loads(registry.read_bytes())["figures"]
              if row.get("source_kind") == "inline_tex"}
    for label, (chapter, drawing_roles) in figures.items():
        path = next((ROOT / "book/canonical").glob(f"band*/{chapter}_*.tex"))
        row = inline[label]
        assert ROOT / row["source_code"] == path
        register, anchor = row["data_provenance"].split("#")
        assert anchor == "new-drawings" and label in (ROOT / register).read_text(encoding="ascii")
        source = path.read_bytes().decode("ascii")
        assert rf"\abbref{{{label}}}" in source
        [figure] = [
            body for body in re.findall(r"\\begin\{figure\}.*?\\end\{figure\}", source, re.S)
            if rf"\label{{{label}}}" in body
        ]
        assert hashlib.sha256(figure.encode("ascii")).hexdigest() == row["source_sha256"]
        [drawing] = re.findall(r"\\begin\{picture\}(.*?)\\end\{picture\}", figure, re.S)
        assert r"\caption{" in figure
        assert all(role in drawing for role in drawing_roles)


def load_tests(loader, tests, pattern):
    """Include the source-transfer controls in the reference-suite unittest runner."""
    for name, function in sorted(globals().items()):
        if name.startswith("test_") and callable(function):
            tests.addTest(unittest.FunctionTestCase(function))
    return tests
