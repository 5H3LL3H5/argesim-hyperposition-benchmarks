"""Resolve the label-typed destinations of the historical textbook index."""
import csv
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABEL = re.compile(r"(?:ch|sec|subsec|app|fig|tab|eq|bm|ex|bsp):[^ ;]+")
BOOK_FIGURE = re.compile(r"\\bookfigure(?:\[[^\]]+\])?\{[^\n]*?\}\{(fig:[^{}]+)\}")


class MigrationTargets(unittest.TestCase):
    def test_historical_destinations_resolve(self):
        labels = set()
        for source in (ROOT / "book/canonical").rglob("*.tex"):
            tex = re.sub(r"(?<!\\)%[^\n]*", "", source.read_text(encoding="ascii"))
            labels.update(re.findall(r"\\label\{([^}]+)\}", tex))
            labels.update(BOOK_FIGURE.findall(tex))
        matrix = ROOT / "docs/quality/grand_revision/migration_matrix.csv"
        with matrix.open(encoding="ascii", newline="") as stream:
            rows = list(csv.DictReader(stream))
        destinations = [(row["legacy_id"], item.strip()) for row in rows
                        for item in row["target_id"].split(";") if LABEL.fullmatch(item.strip())]
        self.assertGreaterEqual(len(destinations), 683)
        self.assertEqual([(origin, label) for origin, label in destinations if label not in labels], [])
