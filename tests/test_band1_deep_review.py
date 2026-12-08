"""Numerical counterchecks for the remaining Band I deep-review findings."""

from fractions import Fraction
from itertools import permutations
import math
from pathlib import Path
import unittest

from argesim_benchmarks.hybrid import HybridMode, HybridReset, StateEvent, StateThreshold, simulate_hybrid
from argesim_benchmarks.models.c01_lithium_cluster import C01Parameters, c01_rhs
from labs.core_bachelor.experiments.beispiele.newton import loese


CHAPTERS = Path(__file__).resolve().parents[1] / "book" / "canonical" / "band1"


class BandIContracts(unittest.TestCase):
    def test_defect_balance_with_and_without_irradiation(self):
        for production in (0, 7):
            parameters = C01Parameters(production=production)
            for state in ((0, 0, 0), (1, 2, 3), (3, 0.5, 0.25)):
                dr, dm, df = c01_rhs(parameters)(0, state)
                self.assertAlmostEqual(3 * dr + 2 * dm + df,
                                       production - parameters.loss_f * state[2])

    def test_newton_hand_example_and_frozen_iteration_budget(self):
        def residual(y):
            return y*y + y - 1

        self.assertEqual(residual(Fraction(17, 27)), Fraction(19, 729))
        self.assertEqual(residual(Fraction(13, 21)), Fraction(1, 441))
        chapter = next(CHAPTERS.glob("ch07_*.tex")).read_text(encoding="ascii")
        self.assertIn(r"\frac{19}{729}", chapter)
        with self.assertRaises(ArithmeticError):
            loese(10, 1, 1e-14, True)
        root = 2 / (1 + math.sqrt(41))
        y = 1.0
        for n in range(1, 91):
            new = y - (10*y*y + y - 1) / 21
            self.assertLessEqual(root - 1e-15, new)
            self.assertLessEqual(new, y)
            y = new
            if n == 40:
                self.assertAlmostEqual(10*y*y + y - 1, 6.8868e-7, delta=1e-11)
        self.assertLess(abs(10*y*y + y - 1), 1e-14)

    def test_pendulum_backward_euler_determinant(self):
        for h in (Fraction(1, 100), Fraction(2, 3), Fraction(1)):
            matrix = ((1, 0, -h, 0, 0), (0, 1, 0, -h, 0), (0, 0, 1, 0, h),
                      (0, 0, 0, 1, 0), (1, 0, 0, 0, 0))
            det = 0
            for order in permutations(range(5)):
                inversions = sum(order[i] > order[j] for i in range(5) for j in range(i+1, 5))
                det += (-1)**inversions * math.prod(matrix[i][j] for i, j in enumerate(order))
            self.assertEqual(det, -h*h)

    def test_quadratic_crossings_for_both_guard_representations(self):
        def stop(time, state):
            return HybridReset(state, terminate=True)

        def simulate(guard, span=None):
            event = StateEvent("zero", guard, stop, "flight", direction=-1)
            mode = HybridMode("flight", lambda t, state: (state[1], 2.0), (event,))
            return simulate_hybrid(
                {"flight": mode}, initial_mode="flight", initial_state=(3/16, -1.0),
                t_bound=1.0, method="rk4", solver_options={"step": 1.0}, segment_span=span,
            )
        def callback(time, state):
            return state[0]

        self.assertEqual(len(simulate(callback).events), 0)
        for result in (simulate(StateThreshold(0)), simulate(callback, 0.5)):
            self.assertEqual(len(result.events), 1)
            self.assertAlmostEqual(float(result.events[0].time.macro), 0.25)
            self.assertEqual(result.events[0].time.micro, 1)
