"""Run three published listings with inputs that distinguish the review findings."""
from pathlib import Path
import re
import unittest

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
