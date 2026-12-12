"""Small independent checks for the examples in the Band II engineering text."""
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path
from runpy import run_path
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

    def test_d2q9_halfway_top_corner_lid_and_side_links(self):
        root = Path(__file__).resolve().parents[1]
        appendix = root / "book/canonical/appendices/appE_band2_loesungen.tex"
        _, _, solution = appendix.read_text(encoding="ascii").partition(r"\label{sol:II_11_4}")
        solution, _, _ = solution.partition(r"\end{enumerate}")
        solution = " ".join(solution.split())
        self.assertIn(r"$k\in\{3,7\}$ kreuzen allein die linke Seitenwand", solution)
        self.assertIn(r"kreuzen $k\in\{2,5,6\}$ den Deckel", solution)

        example = run_path(str(root / "labs/core_bachelor/experiments/beispiele/lbm_d2q9.py"))
        size, lid_speed = 4, 0.06
        box = example["D2Q9"](size, size, 0.8, lid=lid_speed, boundary="halbweg")
        for x, side_only in ((0, {3, 7}), (size - 1, {1, 8})):
            with self.subTest(x=x):
                y = size - 1
                source = y * size + x
                lid_links = {
                    k for k, dy in enumerate(example["CY"]) if y + dy == size
                }
                self.assertEqual(lid_links, {2, 5, 6})
                self.assertEqual(
                    {
                        k for k, (cell, target, _) in enumerate(box.links[source])
                        if k != 0 and cell == source and target == example["OPP"][k]
                    },
                    lid_links | side_only,
                )
                corrections = [value for _, _, value in box.links[source]]
                self.assertEqual(
                    {k for k, value in enumerate(corrections) if value != 0}, {5, 6}
                )
                self.assertAlmostEqual(corrections[5], -lid_speed / 6)
                self.assertAlmostEqual(corrections[6], lid_speed / 6)
                self.assertEqual(sum(corrections), 0)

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
