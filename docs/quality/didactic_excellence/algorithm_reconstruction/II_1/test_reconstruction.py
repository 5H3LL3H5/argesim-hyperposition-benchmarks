"""Standalone unit tests for II_1 blind algorithm reconstruction."""

from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import reconstructed_impl as impl  # noqa: E402


class TestII1RHSGuard(unittest.TestCase):
    """Verify stateless RHS contract pass/fail diagnostics and invariance."""

    def test_valid_stateless_rhs_passes_bit_exact(self) -> None:
        # Undamped oscillator y'' = -4y -> (v, -4q)
        raw = lambda _t, y: (y[1], -4.0 * y[0])  # noqa: E731
        guarded = impl.make_guarded_rhs(raw, dim=2)
        res = impl.verify_rhs_contract(
            guarded,
            dim=2,
            test_points=[(0.0, [0.25, -0.5]), (1.5, [1.0, 0.0])],
            eps_rep=0.0,
        )
        self.assertTrue(res.passed, msg=str(res.diagnostics))
        self.assertEqual(res.max_reproducibility_diff, 0.0)

    def test_stateful_buggy_rhs_is_caught(self) -> None:
        # bsp:II_1_vertrag stateful counter bug
        counter = {"c": 0}

        def buggy_rhs(_t: float, y: list[float]) -> list[float]:
            counter["c"] += 1
            return [-(1.0 + 0.1 * counter["c"]) * y[0]]

        guarded = impl.make_guarded_rhs(buggy_rhs, dim=1)
        res = impl.verify_rhs_contract(guarded, dim=1, test_points=[(0.0, [1.0])])
        self.assertFalse(res.passed)
        self.assertGreater(res.max_reproducibility_diff, 0.1)

    def test_input_mutation_and_bad_return_dim_caught(self) -> None:
        def mutating_rhs(_t: float, y: list[float]) -> list[float]:
            y[0] += 1.0
            return [-y[0]]

        res_mut = impl.verify_rhs_contract(mutating_rhs, dim=1, test_points=[(0.0, [1.0])])
        self.assertFalse(res_mut.passed)

        guarded_bad = impl.make_guarded_rhs(lambda _t, y: [y[0], 0.0], dim=1)
        with self.assertRaises(ValueError):
            guarded_bad(0.0, [1.0])

        guarded_nan = impl.make_guarded_rhs(lambda _t, _y: [math.nan], dim=1)
        with self.assertRaises(ValueError):
            guarded_nan(0.0, [1.0])


if __name__ == "__main__":
    unittest.main()
