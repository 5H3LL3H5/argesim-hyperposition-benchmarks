"""Regression for the two handoff series in both panels of figure 16.20."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import figures
from matplotlib.colors import to_hex


class HandoffFigureTests(unittest.TestCase):
    def test_styles_by_series_in_both_handoff_panels(self):
        results = Path(__file__).resolve().parents[1] / "results"
        rendered = {}

        def capture(figure, folder, stem):
            rendered[stem] = figure
            self.addCleanup(figures.plt.close, figure)

        with (
            tempfile.TemporaryDirectory() as output,
            figures.plt.rc_context(),
            patch.object(figures, "save", side_effect=capture),
        ):
            figures.figures(results, Path(output))

        axes = rendered["uebergabe"].axes
        self.assertEqual(len(axes), 2)
        expected = {
            "Abrupter Wechsel": ("#b44d22", "--"),
            "Gleitender Wechsel": ("#136a77", "-"),
        }
        for panel, ax in zip(("entry", "exit"), axes):
            lines = [line for line in ax.lines if line.get_label() in expected]
            with self.subTest(panel=panel):
                self.assertCountEqual(
                    [line.get_label() for line in lines], expected.keys()
                )
            for line in lines:
                label = line.get_label()
                with self.subTest(panel=panel, series=label):
                    self.assertGreater(len(line.get_xdata()), 1)
                    self.assertEqual(
                        (to_hex(line.get_color()), line.get_linestyle()),
                        expected[label],
                    )


if __name__ == "__main__":
    unittest.main()
