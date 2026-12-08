"""Small independent checks for ARGESIM Band III editorial corrections."""

import ast
import unittest
import cmath
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _filtered_square(n):
    field = [math.cos(3 * math.tau * j / n) for j in range(n)]
    square = [v * v for v in field]
    return {
        k: sum(v * cmath.exp(-1j * math.tau * k * j / n)
               for j, v in enumerate(square)) / n
        for k in range(-3, 4)
    }


def test_two_mode_heat_reference():
    kappa, time = 0.1, 0.2
    mode1, mode2 = (a * math.exp(-kappa * (k * math.pi) ** 2 * time)
                    for k, a in enumerate((1.0, 0.5), 1))
    assert math.isclose(mode1, 0.8208687174, abs_tol=1e-9)
    assert math.isclose(mode2, 0.2270203694, abs_tol=1e-9)


def test_nonlinear_alias_even_with_exact_input_modes():
    assert math.isclose(2 * _filtered_square(8)[2].real, 0.5, abs_tol=1e-12)
    assert abs(_filtered_square(16)[2]) < 1e-12


def test_odd_input_parity_does_not_survive_complex_multiplier():
    # Real reconstruction uses the conjugate negative frequency.
    n = 4
    field = (0, 1, 0, -1)
    c = sum(x * cmath.exp(-1j * math.tau * j / n)
            for j, x in enumerate(field)) / n
    assert (field[0], field[2]) == (0, 0)
    assert math.isclose(2 * (1j * c).real, 1.0)
    assert math.isclose(2 * (1j * c * cmath.exp(1j * math.pi)).real, -1.0)


def test_peaceman_two_dimensional_refinement():
    assert math.isclose(math.log(4) / math.log(8), 2 / 3)
    assert math.isclose(math.log(8) / math.log(4), 1.5)
    assert math.isclose((4 * 4) / (8 * 8), 0.25)


def test_stabilizing_lqr_with_uncontrollable_stable_mode():
    # A = diag(1/2, 1/2), B = (1, 0)^T, Q = I and R = 1.
    # B and AB are collinear. Check the decoupled Riccati equations.
    a = 0.5
    p1 = (a**2 + math.sqrt(a**4 + 4)) / 2
    p2 = 1 / (1 - a**2)
    gain = a * p1 / (1 + p1)
    assert math.isclose(p1, 1 + a**2 * p1 / (1 + p1), abs_tol=1e-12)
    assert math.isclose(p2, 1 + a**2 * p2, abs_tol=1e-12)
    assert max(abs(a - gain), abs(a)) < 1


def test_fallback_docstring_does_not_claim_error_bound():
    path = ROOT / "argesim_benchmarks/solvers/sciml/operators.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    cls, = [node for node in ast.walk(tree)
            if isinstance(node, ast.ClassDef) and node.name == "HybridCorrectedSolver"
            and ast.get_docstring(node)]
    doc = ast.get_docstring(cls)
    assert "optional heuristic" in doc
    assert "do not bound solution error" in doc
    assert "Without a fallback" in doc

def load_tests(loader, tests, pattern):
    """Include the numerical counterexamples in unittest discovery."""
    for name in sorted(globals()):
        if name.startswith("test_") and callable(globals()[name]):
            tests.addTest(unittest.FunctionTestCase(globals()[name]))
    return tests
