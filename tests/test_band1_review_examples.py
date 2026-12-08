"""Run the printed Band I examples and compare their claims with independent references."""

from fractions import Fraction
import math
from pathlib import Path
import re
import unittest

from argesim_benchmarks.ivp import IntegrationError
from argesim_benchmarks.solvers.roots import EventBracket


BAND = Path(__file__).resolve().parents[1] / "book" / "canonical" / "band1"


def chapter(number):
    return next(BAND.glob(f"ch{number:02d}_*.tex"))


def printed_listing(number):
    path = chapter(number)
    source = path.read_text(encoding="ascii")
    (listing,) = re.findall(
        r"\\begin\{argesimlisting\}\[language=Python\][^\n]*\n(.*?)\\end\{argesimlisting\}",
        source, re.DOTALL,
    )
    namespace = {"__name__": "book_example"}
    exec(compile(listing, str(path), "exec"), namespace)
    return namespace


class BandIReviewExamples(unittest.TestCase):
    def test_cancellation_curves_against_rational_series(self):
        from book.figures.band1.cancellation import cancellation_errors

        for x in (1e-9, 1e-4, 0.1):
            with self.subTest(x=x):
                q = Fraction.from_float(x)
                reference = sum((-1)**(n+1) * q**(2*n) / math.factorial(2*n)
                                for n in range(1, 13))
                errors = cancellation_errors(x)
                naive, stable = 1 - math.cos(x), 2 * math.sin(x/2)**2
                for actual, y in zip(errors, (naive, stable)):
                    expected = float(abs(Fraction(y) - reference) / reference)
                    self.assertTrue(math.isclose(actual, expected, rel_tol=1e-12))
        self.assertEqual(cancellation_errors(1e-9)[0], 1.0)
        self.assertLess(cancellation_errors(0.1)[1], 5e-16)

    def test_printed_root_returns_adjacent_bracket(self):
        root, bracket = printed_listing(3)["probe_roots"]()
        self.assertAlmostEqual(root, math.sqrt(3), delta=1e-12)
        self.assertIsInstance(bracket, EventBracket)
        self.assertEqual((bracket.left, bracket.right), (1.0, math.nextafter(1.0, math.inf)))
        self.assertLess(bracket.left_value, 0)
        self.assertGreater(bracket.right_value, 0)
        self.assertEqual(bracket.diagnosis, "time_resolution")

    def test_phase_type_is_invariant_under_time_unit(self):
        classify = printed_listing(4)["classify_2x2"]
        for scale in (1e-200, 1e-7, 1.0, 1e200):
            with self.subTest(scale=scale):
                self.assertEqual(classify([[scale, 0], [0, -scale]]), "Sattelpunkt (instabil)")
                self.assertEqual(classify([[-scale, 0], [0, -2*scale]]), "Stabiler Knoten")
                self.assertEqual(classify([[scale, -scale], [scale, scale]]), "Instabiler Strudel")
        self.assertIn("unsicher", classify([[1.0, 1.0], [1.0, math.nextafter(1.0, 2.0)]]))
        self.assertIn("unsicher", classify([[1e-18, -1.0], [1.0, 0.0]]))
        with self.assertRaises(ValueError):
            classify([[math.inf, 0], [0, 1]])

    def test_heun_convergence_and_clipped_vector_step(self):
        heun = printed_listing(5)["integrate_heun"]
        errors = []
        for n in (16, 32, 64):
            y, calls = heun(lambda t, y: (-2*y[0],), 0, (1,), 1, 1/n, max_steps=n)
            self.assertEqual(calls, 2*n)
            errors.append(abs(y[0] - math.exp(-2)))
        self.assertGreater(math.log2(errors[1] / errors[2]), 1.95)
        self.assertLess(math.log2(errors[1] / errors[2]), 2.1)
        y, calls = heun(lambda t, y: (2*t, -1), 0, (1, 2), 1, 0.375, max_steps=3)
        self.assertEqual((y, calls), ((2.0, 1.0), 6))

    def test_heun_rejects_stalled_time_before_rhs_and_exhausted_budget(self):
        heun = printed_listing(5)["integrate_heun"]
        with self.assertRaisesRegex(RuntimeError, "advances time"):
            heun(lambda t, y: self.fail("RHS called on stalled clock"),
                 1e16, (1,), 1e16 + 2, 1)
        with self.assertRaisesRegex(RuntimeError, "max_steps"):
            heun(lambda t, y: (1,), 0, (1,), 1, 0.25, max_steps=3)
        for step in (0, -1, math.inf, math.nan):
            with self.subTest(step=step), self.assertRaises(ValueError):
                heun(lambda t, y: (1,), 0, (1,), 1, step)

    def test_heun_rejects_invalid_vectors_on_both_stages_and_output(self):
        heun = printed_listing(5)["integrate_heun"]
        for bad in ((1.0,), (1.0, 2.0, 3.0), (1.0, math.inf)):
            for stage in (0.0, 1.0):
                with self.subTest(bad=bad, stage=stage), self.assertRaises((ValueError, IntegrationError)):
                    heun(lambda t, y: bad if t == stage else (0, 0), 0, (1, 2), 1, 1)
        with self.assertRaises(ValueError):
            heun(lambda t, y: (1e308,), 0, (1e308,), 1, 1)  # predictor
        with self.assertRaisesRegex(RuntimeError, "non-finite Heun update"):
            heun(lambda t, y: (0.0 if t == 0 else 1.7e308,), 0, (1.7e308,), 1, 1)

    def test_pump_quadrature_against_erf(self):
        n = 32
        volume = 1000 * math.sqrt(math.pi) * math.erf(1) / 2
        trapezoids = 1000/n * ((1 + math.exp(-1))/2 +
                               math.fsum(math.exp(-(k/n)**2) for k in range(1, n)))
        text = chapter(3).read_text(encoding="ascii").replace("{,}", ".")
        shown = re.search(r"T_\{32\}\\approx ([0-9.]+)", text)
        self.assertIsNotNone(shown)
        self.assertAlmostEqual(float(shown[1]), trapezoids, places=6)
        self.assertAlmostEqual(abs(trapezoids - volume), 0.0598781601, places=9)
        self.assertLess(abs(trapezoids - volume), 0.1)
        self.assertGreater(1000/(6*n*n), 0.1)
        self.assertLess(1000/(6*41**2), 0.1)

    def test_airy_decimal_interval_contains_rational_bounds(self):
        text = chapter(5).read_text(encoding="ascii").replace("{,}", ".")
        printed = re.search(r"v\(1\) \\in \[([\d.]+);\\; ([\d.]+)\]", text)
        self.assertIsNotNone(printed)
        lo, hi = map(Fraction, printed.groups())
        a = [Fraction(1)]
        for k in range(1, 8):
            a.append(a[-1] / (3*k*(3*k-1)))
        w = sum(a[:7])
        d = sum(3*k*a[k] for k in range(1, 7))
        unit = Fraction(1, 10**12)
        self.assertLessEqual(lo, d / (w + 2*a[7]))
        self.assertLess(d / (w + 2*a[7]), lo + unit)
        self.assertGreaterEqual(hi, (d + 42*a[7]) / w)
        self.assertGreater((d + 42*a[7]) / w, hi - unit)
        self.assertLess(hi, Fraction(48, 100))


if __name__ == "__main__":
    unittest.main()
