"""Exercise the published listings and check their companion hand calculations."""
import math
from pathlib import Path
import re
import unittest

from argesim_benchmarks.ivp import InitialValueProblem
from argesim_benchmarks.solvers.explicit import rk4

CHAPTERS = Path(__file__).resolve().parents[1] / "book" / "canonical" / "band3"


def textbook_function(chapter, name):
    path, = CHAPTERS.glob(f"ch{chapter}_*.tex")
    listings = re.findall(
        r"\\begin\{(?:argesimlisting|lstlisting)\}.*?\n(.*?)\\end\{(?:argesimlisting|lstlisting)\}",
        path.read_text(encoding="ascii"), flags=re.DOTALL,
    )
    source, = [code for code in listings if f"def {name}(" in code]
    namespace = {"__name__": "book_example"}
    exec(compile(source, str(path), "exec"), namespace)
    return namespace[name]


class BandIIIExamples(unittest.TestCase):
    def test_selected_solver_domain(self):
        profile = textbook_function(23, "dolan_more_profile")
        records = [("P", "A", 2, "pass"), ("P", "excluded", 1, "pass")]
        self.assertEqual(profile(records, ["P"], ["A"], [1]), {"A": [1.0]})
        self.assertEqual(profile(records, ["P", "unsolved"], ["A"], [1]), {"A": [0.5]})

    def test_slow_and_simultaneous_collisions(self):
        cradle = textbook_function(24, "simulate_c12_cradle")
        t, positions, _, count = cradle([0, 2], [1e-12, 0], 0.5, 1, 2e12)
        self.assertEqual((t, positions, count), (2e12, [1.0, 3.0], 1))
        _, _, velocities, count = cradle([0, 1, 2, 3], [1, 0, 0, 0], 0.5, 0.5, 1, 3)
        self.assertEqual((velocities, count), ([0.203125, 0.234375, 0.5625, 0.0], 3))

    def test_c12_contacts_at_inclusive_horizon(self):
        cradle = textbook_function(24, "simulate_c12_cradle")
        x, v = [0, 2, 10, 12], [1, 0, 1, 0]
        self.assertEqual(cradle(x, v, 0.5, 1, 1), (1, [1, 2, 11, 12], [0, 1, 0, 1], 2))
        self.assertEqual(cradle(x, v, 0.5, 1, 1, max_events=1),
                         (1, [1, 2, 11, 12], [0, 1, 1, 0], 1))

    def test_c12_preserves_independent_appointments_at_horizon(self):
        cradle = textbook_function(24, "simulate_c12_cradle")
        d = 5 * 2.0**-51
        x, v = [0, 2, 14, 16], [1, 0, 1 + d, d]
        t, positions, velocities, count = cradle(x, v, 0.5, 1, 1)
        self.assertEqual(positions[3] - positions[2] - 1, 2.0**-49)
        self.assertEqual((t, velocities, count), (1, [0, 1, d, 1 + d], 2))
        _, _, limited_v, limited_count = cradle(x, v, 0.5, 1, 1, max_events=1)
        self.assertEqual((limited_v, limited_count), ([0, 1, 1 + d, d], 1))

        # Both computed waits round down to the same Binary64 endpoint.
        t, _, velocities, count = cradle(x, [3, 0, 5, 2], 0.5, 1, 1 / 3)
        self.assertEqual((t, velocities, count), (1 / 3, [0, 3, 2, 5], 2))

    def test_c12_keeps_only_admitted_waits_when_clock_rounds_to_horizon(self):
        cradle = textbook_function(24, "simulate_c12_cradle")
        end = 1 + 1 / 6
        # Review witness, then distinct waits that round to the same clock.
        # The last right pair rounds onto the clock but is strictly later.
        cases = (
            ("equal waits", 4, 1, [1, 7, 1, 7], 3),
            ("distinct admitted waits", math.nextafter(4.0, -math.inf), 1 + 3 * 2.0**-52,
             [1, 7, 1 + 3 * 2.0**-52, 7], 3),
            ("right wait past endpoint", 4 - 14 * 2.0**-52, 1 + 14 * 2.0**-52,
             [1, 7, 7, 1 + 14 * 2.0**-52], 2),
        )
        for name, right, right_v, expected_v, expected_count in cases:
            with self.subTest(case=name):
                x, v = [-7, -5, 2, right], [7, 7, 1, right_v]
                t, y, w, count = cradle(x, v, 0.5, 1, end, max_events=1)
                self.assertEqual((t, count), (1, 1))
                left_dt = (y[1] - y[0] - 1) / (w[0] - w[1])
                right_dt = (y[3] - y[2] - 1) / (w[2] - w[3])
                self.assertEqual(t + left_dt, t + right_dt)
                self.assertEqual(t + left_dt, end)
                if name == "equal waits":
                    self.assertEqual(left_dt, right_dt)
                else:
                    self.assertGreater(right_dt, left_dt)
                self.assertEqual(math.fsum((t, -end, right_dt)) > 0.0, expected_count == 2)
                final_t, _, final_v, count = cradle(x, v, 0.5, 1, end)
                self.assertEqual((final_t, final_v, count), (end, expected_v, expected_count))

    def test_c12_drift_does_not_readmit_excluded_disjoint_pair(self):
        cradle = textbook_function(24, "simulate_c12_cradle")
        end = 1 + 1 / 6
        right_v = 1 + 14 * 2.0**-52
        x, v = [9, 11, 18, math.nextafter(20.0, -math.inf)], [7, 7, 1, right_v]
        t, y, w, count = cradle(x, v, 0.5, 1, end, max_events=1)
        self.assertEqual((t, count), (1, 1))
        right_dt = (y[3] - y[2] - 1) / (w[2] - w[3])
        self.assertEqual(t + right_dt, end)
        self.assertEqual(math.fsum((t, -end, right_dt)), 2.0**-55)
        final_t, positions, final_v, count = cradle(x, v, 0.5, 1, end)
        self.assertEqual(positions[3] - positions[2] - 1, 0)
        self.assertEqual((final_t, final_v, count), (end, [1, 7, 7, right_v], 2))

        d = 2.0**-52
        _, positions, velocities, count = cradle([0, 2, 14, 16], [1, 0, 1 - d, 0], 0.5, 1, 1)
        self.assertEqual(positions[3] - positions[2] - 1, 0)
        self.assertEqual((velocities, count), ([0, 1, 1 - d, 0], 1))

    def test_c12_rechecks_affected_pairs_at_horizon(self):
        cradle = textbook_function(24, "simulate_c12_cradle")
        d = 5 * 2.0**-51
        # These two appointments share a sphere. After the reset a
        # positive computed gap makes the affected second pair ineligible.
        t, positions, velocities, count = cradle([12, 14, 16], [2 + d, 1 + d, d], 0.5, 1, 1)
        self.assertEqual(positions[2] - positions[1] - 1, 2.0**-49)
        self.assertEqual((t, velocities, count), (1, [1 + d, 2 + d, d], 1))
        # A newly closing pair with zero gap still counts at the endpoint.
        self.assertEqual(cradle([0, 2, 3], [1, 0, 0], 0.5, 1, 1),
                         (1, [1, 2, 3], [0, 0, 1], 2))
        # The right pair was past the horizon before the left reset.
        # It shares a sphere with that reset, so the new zero gap counts.
        d = 2.0**-52
        _, positions, velocities, count = cradle([0, 2, 4], [2 - d, 1 - d, 0], 0.5, 1, 1)
        self.assertEqual(positions[2] - positions[1] - 1, 0)
        self.assertEqual((velocities, count), ([1 - d, 0, 2 - d], 2))

    def test_c12_future_contact_does_not_round_onto_horizon(self):
        cradle = textbook_function(24, "simulate_c12_cradle")
        # At T=1 the first impact sets the middle sphere moving. Its next
        # wait is positive, although adding it to 1.0 rounds back to 1.0.
        right = math.nextafter(0.25, math.inf)
        self.assertEqual(cradle([-1.25, 0, right], [1, 0, 0], 0.125, 1, 1),
                         (1, [-0.25, 0, right], [0, 1, 0], 1))
        # Subtracting the first contact time from T can round the remaining
        # interval up to the next wait, even though that contact is past T.
        ulp = math.ulp(1.0)
        first = 1.5 * ulp
        end = 1.0 + 3 * ulp
        t, _, v, count = cradle([-0.25 - first, 0, 1.25 + 2 * ulp], [1, 0, 0], 0.125, 1, end)
        self.assertEqual((t, v, count), (end, [0, 1, 0], 1))
        # At T=0 this positive gap divided by the closing speed underflows.
        self.assertEqual(cradle([0, 3e-300], [1e100, 0], 1e-300, 1, 0),
                         (0, [0, 3e-300], [1e100, 0], 0))

    def test_minmod_concentration_unit_scaling(self):
        rhs = textbook_function(26, "tvd_advection_1d_rhs")
        initial = [1.11, 1.11, 1.10, 0.0, 0.0]
        def step(scale):
            values = [scale * value for value in initial]
            return [(y + 0.5*d)/scale for y, d in zip(values, rhs(values, 1, 1, 0))]
        base = step(1)
        for actual, expected in zip(step(1e-15), base):
            self.assertAlmostEqual(actual, expected)
        self.assertLessEqual(max(base), max(initial))

    def test_upwind_ring_against_classical_rk4(self):
        def rhs(time, state):
            return [state[i - 1] - value for i, value in enumerate(state)]

        initial = [1.0, 0.0, 0.0, 0.0, 0.0]
        for courant in (0.5, 1.0, 2.0):
            with self.subTest(courant=courant):
                problem = InitialValueProblem(rhs, 0.0, initial, courant)
                final = rk4(problem, step=courant).final_state
                self.assertAlmostEqual(final[3], courant**3 * (1 - courant) / 6)
                self.assertAlmostEqual(sum(final), 1.0)

    def test_heat_sensor_pair_recovers_two_modes(self):
        def temperature(x, t, a, b):
            return (a * math.sin(math.pi * x) * math.exp(-0.1 * math.pi**2 * t)
                    + b * math.sin(2 * math.pi * x) * math.exp(-0.4 * math.pi**2 * t))

        for a, b in ((1.0, 0.5), (1.0, -0.5)):
            left = temperature(0.25, 0, a, b)
            right = temperature(0.75, 0, a, b)
            self.assertAlmostEqual((left + right) / math.sqrt(2), a)
            self.assertAlmostEqual((left - right) / 2, b)
            self.assertAlmostEqual(temperature(0.5, 0.2, a, b), 0.8208687174, places=9)

    def test_incoming_d2q9_population_moments(self):
        directions = ((1, 0), (1, 1), (1, -1))
        initial = (0.4, 0.1, 0.1)
        a = 0.025
        updated = tuple(value + delta for value, delta in zip(initial, (-2*a, a, a)))

        def moments(f):
            px = sum(value * x for value, (x, y) in zip(f, directions))
            py = sum(value * y for value, (x, y) in zip(f, directions))
            pyy = sum(value * y**2 for value, (x, y) in zip(f, directions))
            return sum(f), px, py, pyy

        before, after = moments(initial), moments(updated)
        for old, new in zip(before[:3], after[:3]):
            self.assertAlmostEqual(old, new)
        self.assertAlmostEqual(after[3] - before[3], 2*a)
        self.assertGreater(min(updated), 0)
