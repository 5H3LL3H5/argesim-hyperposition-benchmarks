"""Check the published canonical PDFs, archives, and exercises with stdlib tests."""

import json
import math
import shutil
import tempfile
import unittest
from pathlib import Path
from runpy import run_path

from scripts import build_studienbuch as book

CORE_EXP = book.LABS / "core_bachelor" / "experiments"
LAB = run_path(str(CORE_EXP / "methodenlabor.py"))
CHAPTERS = run_path(str(CORE_EXP / "kapitelproben.py"))


class TextbookTests(unittest.TestCase):
    def test_published_textbook_and_lab_match_their_inputs(self):
        book.check(book.DOCS)

    def test_detects_changed_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            for name in (*book.ALL_PDFS, book.LAB, book.OPERATOR_LAB):
                src = book.DOCS / name
                if src.is_file():
                    shutil.copyfile(src, out / name)
                else:
                    (out / name).write_bytes(b"placeholder")
            (out / book.RECORD).write_text(
                json.dumps(book.distribution_record(out), indent=2) + "\n",
                encoding="utf-8",
            )

            for name in (book.BAND1_PDF, book.PDF, book.OPERATOR_LAB):
                with self.subTest(output=name):
                    with (out / name).open("ab") as output:
                        output.write(b"changed")
                    with self.assertRaisesRegex(ValueError, "changed"):
                        book.check(out)
                    src = book.DOCS / name
                    if src.is_file():
                        shutil.copyfile(src, out / name)
                    else:
                        (out / name).write_bytes(b"placeholder")

    def test_volume_resolution_supports_1_2_3_and_all(self):
        self.assertEqual(book.resolve_volumes("1"), ["band1"])
        self.assertEqual(book.resolve_volumes("2"), ["band2"])
        self.assertEqual(book.resolve_volumes("3"), ["band3"])
        self.assertEqual(
            book.resolve_volumes("all"),
            ["band1", "band2", "band3", "gesamtausgabe"],
        )

    def test_compact_edition_worked_examples_cover_all_17_chapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            exp = work / "experiments"
            res = work / "results"
            cp2 = exp / "cp2_genauigkeit"
            exp.mkdir()
            res.mkdir()
            cp2.mkdir()
            shutil.copyfile(CORE_EXP / "kapitelvergleich.py", exp / "kapitelvergleich.py")
            shutil.copyfile(
                book.LABS / "core_bachelor" / "reference" / "c21-idas.json",
                exp / "c21-idas.json",
            )
            shutil.copyfile(
                book.LABS / "qss_pruefung" / "results" / "messung" / "extension.csv",
                res / "qss-extension.csv",
            )
            for fname in ("transport_feste_raender.json", "saite.json"):
                shutil.copyfile(
                    book.LABS / "cp2_genauigkeit" / "experiments" / fname,
                    cp2 / fname,
                )
            checks = run_path(str(exp / "kapitelvergleich.py"))
            results = [*checks["theorie"](), *checks["benchmark"]()]
            self.assertEqual([number for number, _ in results], list(range(1, 18)))

    def test_published_qss_replays_preserve_results_and_work_counts(self):
        measurements = book.EDITION / book.AUDIT / "messung"
        self.assertEqual(
            (measurements / "vertragsproben.csv").read_bytes(),
            (measurements / "vertragsproben_skalenfix.csv").read_bytes(),
        )
        runs = []
        for name in ("gegenlauf_v918.jsonl", "gegenlauf_skalenfix.jsonl"):
            records = {}
            for line in (measurements / name).read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                case = (row["case"], row["method"], row["quantum_factor"])
                self.assertNotIn(case, records)
                records[case] = tuple(
                    row[key]
                    for key in (
                        "status",
                        "error_over_limit",
                        "accepted",
                        "rejected",
                        "rhs",
                    )
                )
            runs.append(records)
        self.assertEqual(len(runs[0]), 12)
        self.assertEqual(runs[0], runs[1])

    def test_transport_and_collision_invariants(self):
        upwind, lax_wendroff = LAB["transport"]()
        self.assertEqual(upwind, [0, 0.5, 1, 0.5])
        self.assertEqual(lax_wendroff, [-0.125, 0.625, 1.125, 0.375])
        self.assertEqual(sum(upwind), sum(lax_wendroff))
        before, after = LAB["kollidieren"]()
        for field in (before, after):
            self.assertAlmostEqual(math.fsum(field), 1)
            self.assertEqual(field[1], field[3])
        self.assertAlmostEqual(after[1] - 1 / 9, (before[1] - 1 / 9) / 2)

    def test_contact_tolerance_rejects_correct_count_with_late_event(self):
        check = CHAPTERS["pruefe_kontaktzeiten"]
        self.assertEqual(check((0.4, 1.1), (0.4, 1.1), 0.001), 0)
        with self.assertRaisesRegex(ValueError, "Score 2"):
            check((0.402, 1.1), (0.4, 1.1), 0.001)
        with self.assertRaisesRegex(ValueError, "Ereigniszahl"):
            check((0.4,), (0.4, 1.1), 0.001)

    def test_learning_step(self):
        for actual, expected in zip(LAB["lernschritt"](), (0.8, 1.6, 0.18)):
            self.assertAlmostEqual(actual, expected)

    def test_verlet_against_reflected_wave(self):
        fine = LAB["saite"](501)
        coarse = LAB["saite"](65)
        for actual, expected in zip(
            coarse + fine, (2.4840, 0.9306, 0.2313, 0.0946)
        ):
            self.assertAlmostEqual(100 * actual, expected, delta=0.000051)
        with self.assertRaisesRegex(ValueError, "dt/dx"):
            LAB["saite"](1001)
        with self.assertRaisesRegex(ValueError, "Messzeiten"):
            LAB["saite"](65, 0.03)

    def test_write_entries_zip_sets_world_readable_mode(self):
        import stat

        with tempfile.TemporaryDirectory() as tmp:
            out_zip = Path(tmp) / "sample.zip"
            book._write_entries_zip(out_zip, {"hello.txt": (b"world\n", 8)})
            self.assertEqual(stat.S_IMODE(out_zip.stat().st_mode), 0o644)
