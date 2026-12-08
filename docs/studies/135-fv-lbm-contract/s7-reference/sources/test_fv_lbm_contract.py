#!/usr/bin/env python3
"""ARGESIM #135: isolated algebraic tests. Python 3 standard library only.
No solver, network, training or repository operations. Exact rational oracle;
FP64 reference for D2Q9; D3Q19 is a mathematical extension only.
"""

from fractions import Fraction as F
import math
import random
import unittest

D2 = ((1, 0), (1, 1), (1, -1))
D3 = ((1, 0, 0), (1, 1, 0), (1, -1, 0), (1, 0, 1), (1, 0, -1))
N2 = (-2, 1, 1)
NY = (-2, 1, 1, 0, 0)
NZ = (-2, 0, 0, 1, 1)


def moments(c, f):
    d = len(c[0])
    return (
        sum(f),
        tuple(sum(v[j] * x for v, x in zip(c, f)) for j in range(d)),
        tuple(
            tuple(sum(v[j] * v[k] * x for v, x in zip(c, f)) for k in range(d))
            for j in range(d)
        ),
    )


def flux(c, f, n):
    cn = [sum(x * y for x, y in zip(v, n)) for v in c]
    return (
        sum(s * x for s, x in zip(cn, f)),
        tuple(sum(s * v[j] * x for s, v, x in zip(cn, c, f)) for j in range(len(n))),
    )


def rank(A):
    a = [list(map(F, row)) for row in A]
    r = 0
    for j in range(len(a[0])):
        p = next((i for i in range(r, len(a)) if a[i][j]), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        v = a[r][j]
        a[r] = [x / v for x in a[r]]
        for i in range(len(a)):
            if i != r:
                v = a[i][j]
                a[i] = [x - v * y for x, y in zip(a[i], a[r])]
        r += 1
    return r


def bounds2(f, eps=F(0)):
    if len(f) != 3 or eps < 0 or min(f) < eps:
        raise ValueError("invalid classical state")
    return eps - min(f[1:]), (f[0] - eps) / 2


def apply2(f, a):
    return tuple(x + a * n for x, n in zip(f, N2))


def limit2(f, raw, eps=F(0)):
    lower, h = bounds2(f, eps)
    a = max(lower, min(h, raw))
    return apply2(f, a), a


def fp64_reference(f, raw, eps=0.0):
    """Illustrative fail-closed limiter, not production solver integration.
    Invalid baseline raises; bad proposal falls back; verify finite/nonnegative
    and scale-aware moment residuals before returning a corrected state.
    """
    if (
        len(f) != 3
        or not math.isfinite(eps)
        or eps < 0
        or any(not math.isfinite(x) or x < eps for x in f)
    ):
        raise ValueError("invalid baseline")
    f = tuple(f)
    if not math.isfinite(raw):
        return f, 0.0, "fallback"
    try:
        s = math.fsum(f)
    except OverflowError as e:
        raise ValueError("baseline sum overflow") from e
    if not math.isfinite(s):
        raise ValueError("baseline sum overflow")
    lower, h = bounds2(f, eps)
    a = max(lower, min(h, raw))
    g = apply2(f, a)
    # Account for rounding at a positivity endpoint without component clipping.
    if any(not math.isfinite(x) or x < eps for x in g):
        return f, 0.0, "fallback"
    tol = 32 * math.ulp(s)
    if abs(math.fsum(g) - s) > tol or abs((g[1] - g[2]) - (f[1] - f[2])) > tol:
        return f, 0.0, "fallback"
    return g, a, "limited" if a != raw else "accepted"


def apply3(f, a, b):
    return tuple(x + a * y + b * z for x, y, z in zip(f, NY, NZ))


def feasible3(f, a, b, eps=F(0)):
    if len(f) != 5 or eps < 0 or min(f) < eps:
        raise ValueError("invalid classical state")
    return (
        a >= eps - min(f[1:3]) and b >= eps - min(f[3:5]) and a + b <= (f[0] - eps) / 2
    )


def project3(f, a, b, eps=F(0)):
    """Exact Euclidean projection onto the triangle in amplitude space."""
    if len(f) != 5 or eps < 0 or min(f) < eps:
        raise ValueError("invalid classical state")
    lower = eps - min(f[1:3])
    m = eps - min(f[3:5])
    h = (f[0] - eps) / 2 - lower - m
    x, y = a - lower, b - m
    u, v = max(F(0), x), max(F(0), y)
    if u + v > h:
        u = max(F(0), min(h, (x - y + h) / 2))
        v = h - u
    return u + lower, v + m


def entropy(f, w):
    return sum(x * math.log(x / y) for x, y in zip(f, w) if x > 0)


class Contract(unittest.TestCase):
    def test_01_rank_d2(self):
        self.assertEqual(rank([(1,) * 3, *zip(*D2)]), 2)
        self.assertEqual(moments(D2, N2)[:2], (0, (0, 0)))

    def test_02_rank_d3(self):
        self.assertEqual(rank([(1,) * 5, *zip(*D3)]), 3)
        for v in (NY, NZ):
            self.assertEqual(moments(D3, v)[:2], (0, (0, 0, 0)))
        self.assertEqual(rank([NY, NZ]), 2)

    def test_03_exact_second_moments(self):
        self.assertEqual(moments(D2, N2)[2], ((0, 0), (0, 2)))
        self.assertEqual(moments(D3, NY)[2], ((0, 0, 0), (0, 2, 0), (0, 0, 0)))
        self.assertEqual(moments(D3, NZ)[2], ((0, 0, 0), (0, 0, 0), (0, 0, 2)))

    def test_04_exact_random_d2(self):
        r = random.Random(135)
        for _ in range(1000):
            f = tuple(F(r.randrange(101), 100) for _ in D2)
            g, a = limit2(f, F(r.randrange(-200, 201), 100))
            self.assertGreaterEqual(min(g), 0)
            self.assertEqual(moments(D2, g)[:2], moments(D2, f)[:2])
            self.assertEqual(moments(D2, g)[2][1][1] - moments(D2, f)[2][1][1], 2 * a)
            self.assertEqual(flux(D2, g, (1, 0)), flux(D2, f, (1, 0)))

    def test_05_endpoints_and_outside(self):
        f = (F(12, 100), F(3, 100), F(2, 100))
        lower, h = bounds2(f)
        self.assertEqual((lower, h), (F(-2, 100), F(6, 100)))
        for a in (lower, h):
            self.assertEqual(min(apply2(f, a)), 0)
        for a in (lower - F(1, 1000), h + F(1, 1000)):
            self.assertLess(min(apply2(f, a)), 0)

    def test_06_degenerate_and_floor(self):
        self.assertEqual(bounds2((F(0), F(0), F(1))), (0, 0))
        f = (F(3), F(2), F(4))
        eps = F(1)
        for a in (-100, 100):
            self.assertGreaterEqual(min(limit2(f, a, eps)[0]), eps)
        with self.assertRaises(ValueError):
            bounds2(f, F(3))

    def test_07_moment_realizability(self):
        for s in map(F, range(5)):
            for d in map(F, range(-5, 6)):
                for q in map(F, range(-1, 7)):
                    f = (s - q, (q + d) / 2, (q - d) / 2)
                    self.assertEqual(min(f) >= 0, abs(d) <= q <= s)

    def test_08_full_flux_with_outgoing(self):
        c = D2 + ((-1, 0), (-1, 1), (-1, -1), (0, 0), (0, 1), (0, -1))
        f = tuple(F(i, 100) for i in range(1, 10))
        g = apply2(f[:3], F(1, 100)) + f[3:]
        for n in ((1, 0), (-1, 0)):
            self.assertEqual(flux(c, f, n), flux(c, g, n))
        self.assertNotEqual(flux(c, f, (0, 1)), flux(c, g, (0, 1)))

    def test_09_rotation(self):
        c = tuple((-y, x) for x, y in D2)
        self.assertEqual(flux(c, N2, (0, 1)), (0, (0, 0)))
        self.assertEqual(moments(c, N2)[2], ((2, 0), (0, 0)))

    def test_10_oblique_counterexample(self):
        self.assertNotEqual(flux(D2, N2, (1, 1)), (0, (0, 0)))

    def test_11_flux_register_substeps(self):
        # Two mortar patches, three unequal substeps: arbitrary algebraic fluxes.
        widths = (F(1, 3), F(2, 3))
        times = (F(1, 8), F(1, 8), F(1, 4))
        g = [
            sum(
                w * h * F((i + 1) * (k + 2) * (j - 1), 7)
                for i, w in enumerate(widths)
                for k, h in enumerate(times)
            )
            for j in range(3)
        ]
        fv = (F(3), F(4), F(5))
        lb = (F(6), F(7), F(8))
        left = tuple(x - z for x, z in zip(fv, g))
        right = tuple(x + z for x, z in zip(lb, g))
        self.assertEqual(
            tuple(x + y for x, y in zip(left, right)),
            tuple(x + y for x, y in zip(fv, lb)),
        )

    def test_12_d3_projection_random(self):
        r = random.Random(319)
        for _ in range(1000):
            f = tuple(F(r.randrange(21), 10) for _ in D3)
            raw = tuple(F(r.randrange(-40, 41), 10) for _ in range(2))
            a, b = project3(f, *raw)
            self.assertTrue(feasible3(f, a, b))
            g = apply3(f, a, b)
            self.assertGreaterEqual(min(g), 0)
            self.assertEqual(moments(D3, g)[:2], moments(D3, f)[:2])
            self.assertEqual(flux(D3, g, (1, 0, 0)), flux(D3, f, (1, 0, 0)))
            self.assertEqual(project3(f, a, b), (a, b))
            lower = -min(f[1:3])
            m = -min(f[3:])
            h = f[0] / 2
            # Projection variational inequality at all vertices suffices by convexity.
            for x, y in ((lower, m), (lower, h - lower), (h - m, m)):
                self.assertLessEqual((raw[0] - a) * (x - a) + (raw[1] - b) * (y - b), 0)

    def test_13_d3_independent_clipping_is_wrong(self):
        f = (F(2), F(1), F(1), F(1), F(1))
        a = b = F(1)
        self.assertFalse(feasible3(f, a, b))
        self.assertLess(min(apply3(f, a, b)), 0)
        self.assertEqual(project3(f, a, b), (F(1, 2), F(1, 2)))

    def test_14_d3_floor_and_degenerate(self):
        f = (F(1),) * 5
        self.assertEqual(project3(f, F(10), F(-10), F(1)), (0, 0))

    def test_15_entropy_counterexample(self):
        f = (1 / 9, 1 / 36, 1 / 36)
        g = apply2(f, 0.01)
        self.assertGreater(entropy(g, f), entropy(f, f))

    def test_16_positivity_not_contractivity(self):
        # A discontinuous learned proposal can expand perturbations arbitrarily.
        f = (F(1), F(1), F(1))
        delta = F(1, 1000000)
        g = (1 + delta, 1 - delta, F(1))
        x, _ = limit2(f, F(-1, 4))
        y, _ = limit2(g, F(1, 4))
        self.assertGreater(
            sum(abs(a - b) for a, b in zip(x, y)),
            1000 * sum(abs(a - b) for a, b in zip(f, g)),
        )

    def test_17_fp64_random(self):
        r = random.Random(64)
        for _ in range(2000):
            scale = 10.0 ** r.randint(-250, 250)
            f = tuple(r.random() * scale for _ in D2)
            g, a, _ = fp64_reference(f, (r.random() * 4 - 2) * scale)
            self.assertTrue(all(math.isfinite(x) and x >= 0 for x in g))
            tol = 32 * math.ulp(math.fsum(f))
            self.assertLessEqual(abs(math.fsum(g) - math.fsum(f)), tol)
            self.assertLessEqual(abs((g[1] - g[2]) - (f[1] - f[2])), tol)

    def test_18_nonfinite_and_invalid(self):
        for x in (math.nan, math.inf, -math.inf):
            self.assertEqual(
                fp64_reference((1.0, 1.0, 1.0), x), ((1.0, 1.0, 1.0), 0.0, "fallback")
            )
            with self.assertRaises(ValueError):
                fp64_reference((1.0, x, 1.0), 0.0)
        with self.assertRaises(ValueError):
            fp64_reference((1.0, -1.0, 1.0), 0.0)
        with self.assertRaises(ValueError):
            fp64_reference((1e308, 1e308, 1e308), 0.0)

    def test_19_zero_fallback(self):
        f = (0.12, 0.03, 0.02)
        self.assertEqual(fp64_reference(f, 0.0), (f, 0.0, "accepted"))

    def test_20_fp64_subnormal(self):
        f = (math.ulp(0.0),) * 3
        g, _, _ = fp64_reference(f, 1.0)
        self.assertGreaterEqual(min(g), 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
