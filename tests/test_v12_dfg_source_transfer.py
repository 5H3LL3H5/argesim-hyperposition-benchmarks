"""Offline controls for the v12 source transfer's independent teaching examples."""

import csv
import math
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "docs/quality/didactic_excellence/v12/source-transfer-matrix.csv"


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
    book_lines = {}
    for address in sorted(addresses):
        location, label = address.split("#", 1)
        path, line = location.rsplit(":", 1)
        if path not in book_lines:
            book_lines[path] = (ROOT / path).read_text(encoding="ascii").splitlines()
        assert rf"\label{{{label}}}" in book_lines[path][int(line) - 1], address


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
        assert probes[0] - probes[1] == pytest.approx(-2 * amplitude)
        assert lift == pytest.approx(-sign * np.pi * radius * amplitude)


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
    assert np.linalg.norm(residual) / np.linalg.norm(rhs) == pytest.approx(1e-8)
    assert np.linalg.norm(expected - computed, ord=np.inf) == 1
    assert dual @ residual == pytest.approx(1)



def test_mirror_traction_and_reference_status_are_separate():
    reflect = np.diag([1, -1, 1])
    normal = np.array([0.6, 0.8, 0])
    stress = np.array([[5, 6, 2], [6, 3, 4], [2, 4, 1]])
    mirrored_traction = (reflect @ stress @ reflect) @ (reflect @ normal)
    np.testing.assert_allclose(mirrored_traction, reflect @ (stress @ normal))

    original, mirrored, reference = 0.098826, -0.098826, -0.009407
    assert (original + mirrored) / 2 == 0
    assert (original - mirrored) / 2 == pytest.approx(0.098826)
    assert 1.3e-13 < 5e-8
    assert abs(original - reference) == pytest.approx(0.108233)
    assert original * reference < 0



def test_original_schematics_are_drawn_and_referenced_in_their_chapters():
    figures = {
        "fig:I_7_cn_steigungen": ("ch07", ("Steigungstrapez", r"\qbezier")),
        "fig:I_10_feldoperationen": ("ch10", ("Gradient", "Divergenz", "Rotation", "Laplace")),
        "fig:III_5_dfg_sonden": ("ch27", ("vorn", "hinten", "+x", "+y")),
        "fig:III_5_dfg_druckzellen": ("ch27", ("Zelle 1", "Zelle 2", "Zelle 3", "Druckspuren")),
        "fig:III_5_dfg_spiegel": ("ch27", ("y_o", "H/2", "y_m")),
    }
    for label, (chapter, drawing_roles) in figures.items():
        path = next((ROOT / "book/canonical").glob(f"band*/{chapter}_*.tex"))
        source = path.read_text(encoding="ascii")
        assert rf"\abbref{{{label}}}" in source
        [figure] = [
            body for body in re.findall(r"\\begin\{figure\}(.*?)\\end\{figure\}", source, re.S)
            if rf"\label{{{label}}}" in body
        ]
        [drawing] = re.findall(r"\\begin\{picture\}(.*?)\\end\{picture\}", figure, re.S)
        assert r"\caption{" in figure
        assert all(role in drawing for role in drawing_roles)
