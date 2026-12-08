#!/usr/bin/env python3
"""Independent exact-rational KIN-27 audit; Python standard library only.

This module does not import the numerical reference implementation.  It derives
the moment transform and positivity polytope directly from lattice coordinates.
It also supplies an all-vertices optimality oracle for a coupled projection.
No CFD, training, network, or repository operations are performed.
"""

from fractions import Fraction as F
from itertools import combinations, product
import math
import random
import unittest

YZ = tuple(product((-1, 0, 1), repeat=2))
INCOMING = tuple((1, y, z) for y, z in YZ)
POWERS = ((0, 0), (1, 0), (0, 1), (2, 0), (0, 2),
          (1, 1), (2, 1), (1, 2), (2, 2))
B1D = ((F(0), F(1), F(0)), (F(-1, 2), F(0), F(1, 2)),
       (F(1, 2), F(-1), F(1, 2)))
ALL_BASIS = tuple(tuple(B1D[p][i] * B1D[q][j]
                        for i, j in product(range(3), repeat=2))
                  for p, q in POWERS)
N_COLUMNS = ALL_BASIS[3:]
M_ROWS = tuple(tuple(F(y**p * z**q) for y, z in YZ)
               for p, q in POWERS)


def dot(a, b):
    return sum((x * y for x, y in zip(a, b)), F(0))


def moments(f):
    return tuple(dot(row, f) for row in M_ROWS)


def correction(a):
    return tuple(sum((N_COLUMNS[j][i] * a[j] for j in range(6)), F(0))
                 for i in range(9))


def apply(f, a):
    return tuple(x + dx for x, dx in zip(f, correction(a)))


def rref(matrix):
    a = [list(map(F, row)) for row in matrix]
    pivots = []
    row = 0
    for column in range(len(a[0])):
        pivot = next((i for i in range(row, len(a)) if a[i][column]), None)
        if pivot is None:
            continue
        a[row], a[pivot] = a[pivot], a[row]
        div = a[row][column]
        a[row] = [x / div for x in a[row]]
        for i in range(len(a)):
            if i != row:
                factor = a[i][column]
                a[i] = [x - factor * y for x, y in zip(a[i], a[row])]
        pivots.append(column)
        row += 1
        if row == len(a):
            break
    return a, pivots


def unique_solution(matrix, rhs):
    """Solve a full-column-rank, possibly overdetermined rational system."""
    n = len(matrix[0])
    a, pivots = rref([list(row) + [b] for row, b in zip(matrix, rhs)])
    if any(not any(row[:n]) and row[n] for row in a):
        return None
    columns = [j for j in pivots if j < n]
    if len(columns) != n:
        return None
    result = [F(0)] * n
    for i, j in enumerate(columns):
        result[j] = a[i][n]
    return tuple(result)


def corner_mixture(s, ty, tz, eps=F(0)):
    """Construct f >= eps from the square realizability cone, exactly."""
    s, ty, tz, eps = map(F, (s, ty, tz, eps))
    if eps < 0:
        raise ValueError("negative population floor")
    residual = s - 9 * eps
    if residual < max(abs(ty), abs(tz)):
        raise ValueError("unrealizable first moments")
    result = [eps] * 9
    if residual == 0:
        return tuple(result)
    for i, (y, z) in enumerate(YZ):
        if abs(y) == abs(z) == 1:
            result[i] += (residual + y * ty) * (residual + z * tz) / (4 * residual)
    return tuple(result)


def vertices(s, ty, tz, eps=F(0)):
    """Enumerate all population-polytope vertices, not an amplitude optimizer.

    Three equality constraints imply every vertex has at most three residual
    populations above the floor. Enumerating all such supports is complete.
    """
    rhs = (F(s) - 9 * eps, F(ty), F(tz))
    if rhs == (0, 0, 0):
        return (tuple([F(eps)] * 9),)
    found = set()
    for size in (1, 2, 3):
        for support in combinations(range(9), size):
            matrix = [[M_ROWS[k][i] for i in support] for k in range(3)]
            values = unique_solution(matrix, rhs)
            if values is None or any(x < 0 for x in values):
                continue
            f = [F(eps)] * 9
            for i, x in zip(support, values):
                f[i] += x
            found.add(tuple(f))
    return tuple(sorted(found))


def physical_flux(velocities, populations, normal, c):
    result = [F(0)] * 4
    for v, f in zip(velocities, populations):
        speed_n = c * dot(v, normal)
        result[0] += speed_n * f
        for j in range(3):
            result[j + 1] += speed_n * c * v[j] * f
    return tuple(result)


class Kin27ExactAudit(unittest.TestCase):
    def test_KIN_27_01_one_dimensional_duality(self):
        for degree in range(3):
            for j, b in enumerate(B1D):
                self.assertEqual(dot(tuple(F(y**degree) for y in (-1, 0, 1)), b),
                                 F(degree == j))

    def test_KIN_27_01_rank_and_complete_dual_transform(self):
        self.assertEqual(len(rref(M_ROWS[:3])[1]), 3)
        self.assertEqual(len(rref(N_COLUMNS)[1]), 6)
        for i, row in enumerate(M_ROWS):
            for j, column in enumerate(ALL_BASIS):
                self.assertEqual(dot(row, column), F(i == j))

    def test_KIN_27_01_six_moment_response_identity(self):
        for j, column in enumerate(N_COLUMNS):
            self.assertEqual(moments(column)[:3], (0, 0, 0))
            self.assertEqual(moments(column)[3:], tuple(F(i == j) for i in range(6)))

    def test_KIN_27_01_full_normal_flux_with_frozen_populations(self):
        full = tuple(product((-1, 0, 1), repeat=3))
        baseline = tuple(F(i + 30, 7) for i in range(27))
        for column in N_COLUMNS:
            changed = list(baseline)
            for v, dx in zip(INCOMING, column):
                changed[full.index(v)] += dx
            for normal in ((1, 0, 0), (-1, 0, 0)):
                for c in (F(1, 3), F(1), F(17, 2)):
                    self.assertEqual(physical_flux(full, baseline, normal, c),
                                     physical_flux(full, changed, normal, c))

    def test_KIN_27_01_oblique_normal_is_outside_contract(self):
        # A yy correction changes y momentum flux at an oblique face.
        self.assertNotEqual(physical_flux(INCOMING, N_COLUMNS[0], (1, 1, 0), F(1)),
                            (0, 0, 0, 0))

    def test_KIN_27_02_cone_sufficiency_including_positive_floor(self):
        for eps in (F(0), F(1, 10), F(2)):
            for residual in map(F, range(5)):
                for ty, tz in product(map(F, range(-5, 6)), repeat=2):
                    s = residual + 9 * eps
                    if max(abs(ty), abs(tz)) <= residual:
                        f = corner_mixture(s, ty, tz, eps)
                        self.assertGreaterEqual(min(f), eps)
                        self.assertEqual(moments(f)[:3], (s, ty, tz))
                    else:
                        with self.assertRaises(ValueError):
                            corner_mixture(s, ty, tz, eps)

    def test_KIN_27_02_cone_necessity_from_nonnegative_populations(self):
        rng = random.Random(2702)
        for _ in range(500):
            eps = F(rng.randrange(10), 100)
            f = tuple(eps + F(rng.randrange(50), 37) for _ in range(9))
            s, ty, tz = moments(f)[:3]
            self.assertGreaterEqual(s - 9 * eps, max(abs(ty), abs(tz)))

    def test_KIN_27_02_corner_and_edge_degeneracy(self):
        eps = F(1, 8)
        self.assertEqual(vertices(9 * eps, 0, 0, eps), (tuple([eps] * 9),))
        corner = vertices(9 * eps + 1, 1, -1, eps)
        self.assertEqual(len(corner), 1)
        self.assertEqual(corner[0], corner_mixture(9 * eps + 1, 1, -1, eps))
        edge = vertices(9 * eps + 1, 1, 0, eps)
        # On y=1, fixed mass and z momentum leave a one-dimensional segment.
        self.assertEqual(len(edge), 2)
        for f in edge:
            self.assertTrue(all(x == eps for (y, z), x in zip(YZ, f) if y != 1))

    def test_KIN_27_02_independent_clipping_counterexample(self):
        f = tuple([F(1)] * 9)
        a = (F(1), F(0), F(0), F(0), F(0), F(0))
        b = (F(0), F(1), F(0), F(0), F(0), F(0))
        self.assertGreaterEqual(min(apply(f, a)), 0)
        self.assertGreaterEqual(min(apply(f, b)), 0)
        self.assertEqual(min(apply(f, tuple(x + y for x, y in zip(a, b)))), -1)

    def test_KIN_27_02_extra_target_incompatibility(self):
        f = tuple([F(1)] * 9)
        target_shift = (F(1), F(1), F(0), F(0), F(0), F(0))
        reconstructed = apply(f, target_shift)
        self.assertEqual(moments(reconstructed)[:3], (9, 0, 0))
        self.assertLess(min(reconstructed), 0)
        # Complete 9x9 duality makes this the unique population vector for
        # these first and six higher moments; no different feasible f exists.
        full_target = moments(reconstructed)
        unique_f = tuple(sum((full_target[j] * ALL_BASIS[j][i] for j in range(9)), F(0))
                         for i in range(9))
        self.assertEqual(unique_f, reconstructed)

    def test_KIN_27_02_joint_projection_exact_KKT_and_all_vertices(self):
        f = tuple([F(1)] * 9)
        raw = (F(1), F(1), F(0), F(0), F(0), F(0))
        optimum = (F(2, 3), F(2, 3), F(0), F(0), F(0), F(1, 3))
        g = apply(f, optimum)
        self.assertEqual(min(g), 0)
        active = YZ.index((0, 0))
        gradient = tuple(2 * (x - y) for x, y in zip(optimum, raw))
        dual = F(2, 3)
        self.assertEqual(gradient, tuple(dual * col[active] for col in N_COLUMNS))
        self.assertEqual(dual * g[active], 0)
        # Variational inequality against ALL vertices proves global minimum
        # over the convex polytope, rather than comparison to a sample grid.
        all_vertices = vertices(9, 0, 0)
        self.assertGreater(len(all_vertices), 4)
        for v in all_vertices:
            a = tuple(x - y for x, y in zip(moments(v)[3:], moments(f)[3:]))
            displacement = tuple(x - y for x, y in zip(a, optimum))
            self.assertGreaterEqual(dot(gradient, displacement), 0)
        self.assertEqual(dot(tuple(x - y for x, y in zip(optimum, raw)),
                             tuple(x - y for x, y in zip(optimum, raw))), F(1, 3))

    def test_OPT_02_entropy_budget_constraint_qualification_exception(self):
        # For h(a)=sum f log(f/w), w=(4,1,1), f=w and N=(-2,1,1),
        # h'(0)=0 and h is strictly convex. Budget h(a)<=h(0) implies a=0.
        # Objective (2a-1)^2 has derivative -4 at zero. Thus stationarity
        # -4 + nu*0 = 0 has no finite nu: ordinary KKT is inapplicable here.
        weights = (4.0, 1.0, 1.0)
        n = (-2, 1, 1)
        entropy_gradient = math.fsum(di * (math.log(fi / wi) + 1)
                                     for di, fi, wi in zip(n, weights, weights))
        self.assertEqual(entropy_gradient, 0.0)
        entropy_hessian = math.fsum(di * di / fi for di, fi in zip(n, weights))
        self.assertGreater(entropy_hessian, 0.0)
        for multiplier in (0.0, 1.0, 1e100):
            self.assertEqual(-4.0 + multiplier * entropy_gradient, -4.0)

    def test_OPT_04_smooth_equilibrium_preserving_expansion(self):
        # A smooth local correction can preserve every specified linear
        # invariant and the exact fixed point, yet amplify perturbations.
        equilibrium = tuple([F(1)] * 9)
        delta = F(1, 1000000)
        direction = N_COLUMNS[0]
        nearby = tuple(x + delta * dx for x, dx in zip(equilibrium, direction))
        a = (3 * delta, F(0), F(0), F(0), F(0), F(0))
        corrected = apply(nearby, a)
        self.assertGreater(min(corrected), 0)
        self.assertEqual(moments(corrected)[:3], moments(nearby)[:3])
        self.assertEqual(physical_flux(INCOMING, corrected, (1, 0, 0), F(1)),
                         physical_flux(INCOMING, nearby, (1, 0, 0), F(1)))
        initial_distance = sum(abs(x - y) for x, y in zip(nearby, equilibrium))
        final_distance = sum(abs(x - y) for x, y in zip(corrected, equilibrium))
        self.assertEqual(final_distance, 4 * initial_distance)
        self.assertEqual(apply(equilibrium, (F(0),) * 6), equilibrium)


if __name__ == "__main__":
    unittest.main(verbosity=2)
