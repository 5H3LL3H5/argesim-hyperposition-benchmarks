"""Small independent checks for the examples in the Band II engineering text."""
from collections import Counter
from fractions import Fraction
from itertools import product
import unittest

from argesim_benchmarks.models.c19_groundwater import C19Parameters, c19_rhs


class BandIINumerics(unittest.TestCase):
    def test_interior_hermite_error_and_one_step_gmres(self):
        for h in (Fraction(1), Fraction(1, 2)):
            # At the midpoint the two value weights are 1/2,
            # and the derivative weights are h/8 and -h/8.
            hermite = h**4 / 2 - h * 4 * h**3 / 8
            self.assertEqual((h / 2)**4 - hermite, h**4 / 16)
        a = Fraction(3, 5)
        self.assertEqual(((1 - a)**2 + (1 - 2*a)**2) / 2, Fraction(1, 10))

    def test_actual_c19r_reconstruction_adds_upstream_diagonal(self):
        rhs = c19_rhs(C19Parameters(), nx=7, ny=5, dx=5.0, dy=5.0)
        state = [0.2 + 0.8*i/34 for i in range(35)]
        baseline = rhs(0.0, state)
        counts = Counter()
        for column in range(len(state)):
            perturbed = state.copy()
            perturbed[column] += 1e-6
            for row, (left, right) in enumerate(zip(baseline, rhs(0.0, perturbed))):
                if abs(right - left) / 1e-6 > 1e-14:
                    counts[column - row] += 1
        self.assertEqual(dict(counts), {-7: 28, -2: 25, -1: 30, 0: 35, 1: 30, 7: 28})

    def test_halo_counts_from_population_destinations(self):
        def count(n, px, py):
            transfers = 0
            pairs = set()
            for x, y in product(range(n), repeat=2):
                src = (x*px//n, y*py//n)
                for dx, dy in product((-1, 0, 1), repeat=2):
                    xx, yy = x+dx, y+dy
                    if 0 <= xx < n and 0 <= yy < n:
                        dst = (xx*px//n, yy*py//n)
                        if dst != src:
                            transfers += 1
                            pairs.add(tuple(sorted((src, dst))))
            return transfers, len(pairs)
        for n, m in ((12, 2), (36, 3)):
            self.assertEqual(count(n, 1, m*m), (2*(m*m-1)*(3*n-2), m*m-1))
            self.assertEqual(count(n, m, m), (4*(m-1)*(3*n-m-1), 2*m*(m-1)+2*(m-1)**2))
        self.assertEqual(count(257, 1, 8), (10766, 7))
        self.assertEqual(count(257, 2, 4), (6140, 16))
