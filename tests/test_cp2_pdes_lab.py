"""Regressions for the published CP2 measurements, restarts and offline lab."""
import csv
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from statistics import median

from scripts import build_studienbuch as book

LAB = book.EDITION / book.PDES
NUMERICS = all(importlib.util.find_spec(name) for name in ('numpy', 'scipy'))


class Cp2PdesLabTests(unittest.TestCase):
    @unittest.skipUnless(NUMERICS and sys.platform.startswith('linux') and shutil.which('g++'),
                         'requires NumPy, SciPy and the Linux C++ lab runtime')
    def test_trajectory_audit_from_packaged_model_weights(self):
        runner = book.EDITION / book.TRAJECTORY / 'reproduce.py'
        subprocess.run([sys.executable, str(runner)], check=True, timeout=90)

    def test_historical_figure_register_matches_print_sources(self):
        # The stored folios describe the old single-volume printing. Check
        # that ledger and its actual source pairs independently of v12.
        root = book.EDITION
        index = root / "rechenlabor/bildpruefung/abbildungsverzeichnis.csv"
        with index.open(encoding="utf-8", newline="") as src:
            rows = list(csv.DictReader(src))
        self.assertEqual(len(rows), 100)
        folios = "".join(f"{r['abbildung']} {r['buchseite']}\n" for r in rows)
        self.assertEqual(
            sha256(folios.encode("ascii")).hexdigest(),
            "4d8ce88ff3319d8768b48eefd30faaa2e857cbd4cf70f2cc1053eb79acb8ca94",
        )
        self.assertEqual(
            re.findall(r"^!\[Abbildung ([A-G0-9]+\.\d+)\. .*?\]\((abbildungen/[\w-]+\.svg)\)",
                       (root / book.MANUSCRIPT).read_text(encoding="utf-8"), re.M),
            [(r["abbildung"], r["grafik"]) for r in rows],
        )
        self.assertEqual(
            re.findall(r"^\\bild\{([^}]+)\}\{Abbildung ([A-G0-9]+\.\d+)\. ",
                       (book.PRINT / "buch.tex").read_text(encoding="utf-8"), re.M),
            [(Path(r["druck"]).name, r["abbildung"]) for r in rows],
        )
        with zipfile.ZipFile(book.PRINT / "Druckabbildungen.zip") as plates:
            for row in rows:
                with self.subTest(figure=row["abbildung"]):
                    svg = (root / row["grafik"]).read_bytes()
                    pdf = plates.read(Path(row["druck"]).relative_to("druck").as_posix())
                    self.assertEqual(sha256(svg).hexdigest(), row["sha256_svg"])
                    self.assertEqual(sha256(pdf).hexdigest(), row["sha256_pdf"])

    def test_figure_register_works_in_a_repository_checkout(self):
        # Combined master order. The first figure precedes chapter 1.
        # The first 20 figures in chapter 30 are nonfloating atlas cards.
        counts = (
            1,
            2, 3, 3, 2, 4, 5, 4, 3, 2, 4,
            2, 2, 3, 3, 2, 2, 6, 3, 3, 3, 3, 2,
            3, 2, 2, 2, 6, 4, 1, 32, 2, 1, 3, 2,
        )
        pdf = book.DOCS / book.PDF
        record = book.read_edition_manifest(book.DOCS, "v12.0")
        expected = record["outputs_sha256"][book.PDF]
        self.assertEqual(book.sha256(pdf), expected)
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"], timeout=120
        ).decode("utf-8")
        destinations = subprocess.check_output(
            ["pdfinfo", "-dests", str(pdf)], timeout=120
        ).decode("utf-8")
        self.assertEqual(book.sha256(pdf), expected)
        self.check_figure_pages(text, destinations, counts, {f"30.{i}" for i in range(1, 21)})

    def check_figure_pages(self, text, destinations, counts, inline):
        # Compare physical page numbers, including roman-numbered front matter.
        pages = text.removesuffix("\f").split("\f")
        anchors = {}
        for page, name in re.findall(
            r'(?m)^[ \t]*(\d+)[ \t]+\[[^\]\n]*\][ \t]+"((?:chapter|appendix|figure)\.[^"]+)"[ \t]*$',
            destinations,
        ):
            self.assertNotIn(name, anchors)
            self.assertTrue(1 <= int(page) <= len(pages), name)
            anchors[name] = int(page)
        for name in ["appendix.A", *(f"chapter.{i}" for i in range(1, len(counts)))]:
            self.assertIn(name, anchors)
        starts = [1] + [anchors[f"chapter.{i}"] for i in range(1, len(counts))]
        ends = starts[1:] + [anchors["appendix.A"]]
        expected = {}
        for chapter, count in enumerate(counts):
            self.assertLess(starts[chapter], ends[chapter])
            for i in range(1, count + 1):
                expected[f"{chapter}.{i}" if chapter else str(i)] = chapter
        captions = {}
        for page, body in enumerate(pages, 1):
            for number in re.findall(r"(?m)^[ \t]*Abbildung[ \t]+([A-Z0-9]+(?:\.\d+)?)[ \t]*:", body):
                self.assertIn(number, expected)
                self.assertNotIn(number, captions)
                chapter = expected[number]
                self.assertTrue(starts[chapter] <= page < ends[chapter], (number, page))
                captions[number] = page
        self.assertEqual(list(captions), list(expected))
        self.assertEqual([captions[k] for k in expected], sorted(captions.values()))
        # Hyperref names inline captions by figure number, but floats use a
        # shared caption counter (with gaps for tables and other objects).
        floats = {}
        direct = {}
        for name, page in anchors.items():
            if name.startswith("figure.caption."):
                serial = int(name.removeprefix("figure.caption."))
                self.assertNotIn(serial, floats)
                floats[serial] = page
            elif name.startswith("figure."):
                direct[name.removeprefix("figure.")] = page
        self.assertEqual(direct, {number: captions[number] for number in inline})
        self.assertEqual(
            [floats[k] for k in sorted(floats)],
            [captions[k] for k in expected if k not in inline],
        )

    def test_figure_pages_reject_inconsistent_numbering_or_destinations(self):
        text = "Abbildung 1: A\fAbbildung 1.1: B\fAbbildung 1.2: C\fAnhang\f"
        targets = (
            '1 [ XYZ ] "figure.caption.2"\n'
            '2 [ XYZ ] "chapter.1"\n'
            '2 [ XYZ ] "figure.caption.5"\n'
            '3 [ XYZ ] "figure.1.2"\n'
            '4 [ XYZ ] "appendix.A"\n'
        )
        self.check_figure_pages(text, targets, (1, 2), {"1.2"})
        for bad_text, bad_targets in (
            (text.replace("1.1:", "G.1."), targets),
            (text.replace("1.2:", "1.1:"), targets),
            (text, targets.replace('3 [ XYZ ] "figure', '2 [ XYZ ] "figure')),
            (text, targets.replace("figure.caption.5", "figure.caption.2")),
            (text, targets.replace('2 [ XYZ ] "chapter', '3 [ XYZ ] "chapter')),
        ):
            with self.subTest(text=bad_text, destinations=bad_targets), self.assertRaises(AssertionError):
                self.check_figure_pages(bad_text, bad_targets, (1, 2), {"1.2"})

    def check_same_page_caption_order(self, inline, destinations):
        page = "Abbildung 1: A\fAbbildung 1.1: B\nAbbildung 1.2: C\fAnhang\f"
        targets = (
            '1 [ XYZ ] "figure.caption.2"\n'
            '2 [ XYZ ] "chapter.1"\n'
            + destinations
            + '3 [ XYZ ] "appendix.A"\n'
        )
        self.check_figure_pages(page, targets, (1, 2), inline)
        swapped = page.replace("1.1: B\nAbbildung 1.2: C", "1.2: B\nAbbildung 1.1: C")
        with self.assertRaises(AssertionError):
            self.check_figure_pages(swapped, targets, (1, 2), inline)

    def test_float_numbers_follow_reading_order_on_one_page(self):
        self.check_same_page_caption_order(
            set(), '2 [ XYZ ] "figure.caption.5"\n2 [ XYZ ] "figure.caption.8"\n'
        )

    def test_inline_numbers_follow_reading_order_on_one_page(self):
        self.check_same_page_caption_order(
            {"1.1", "1.2"}, '2 [ XYZ ] "figure.1.1"\n2 [ XYZ ] "figure.1.2"\n'
        )

    def test_figure_lab_distinguishes_print_editions(self):
        root = book.ROOT / "labs/bildpruefung"
        instructions = (root / "experiments/README.md").read_text(encoding="ascii")
        summary = run_path(str(root / "model.py"))["MODEL_SPEC"].summary
        reference = (root / "reference/reference_summary.json").read_text(encoding="ascii")
        self.assertIn(summary, (root / "README.md").read_text(encoding="ascii"))
        self.assertEqual(summary, json.loads(reference)["notes"])
        self.assertNotRegex(instructions, r"buchatlas\.py[^\n]*ARGESIM_SOLVER_STUDY\.pdf")
        self.assertIn("v9.22", summary)
        self.assertIn("v12.0", summary)
        self.assertIn("v9.22", instructions)
        self.assertIn("v12.0", instructions)
        self.assertIn(
            "python3 -B -m unittest tests.test_cp2_pdes_lab.Cp2PdesLabTests."
            + self.test_figure_register_works_in_a_repository_checkout.__name__,
            instructions,
        )

    def test_figure_lab_links_to_historical_evidence(self):
        lab = book.LABS / "bildpruefung"
        self.assertIn("](experiments/README.md)", (lab / "README.md").read_text(encoding="ascii"))
        guide = lab / "experiments/README.md"
        targets = {
            "PDES-Labors": "pdes_partitionierung",
            "Labor fuer CP-Dynamik": "cp_dynamik",
            "Revisionslabor": "revisionspruefung",
            "Druckfahnenversuch": "revisionspruefung",
            "Skalierungslabor": "pdes_partitionierung/skalierungsanalyse",
        }
        links = re.findall(r"\[([^\]\n]+)\]\(([^)\n]+)\)", guide.read_text(encoding="ascii"))
        local = [(label, path) for label, path in links if not path.startswith("https://")]
        self.assertCountEqual([label for label, _ in local], targets.keys())
        for label, path in local:
            with self.subTest(label=label):
                destination = guide.parent / path
                expected = book.EDITION / "rechenlabor" / targets[label] / "README.md"
                self.assertFalse(Path(path).is_absolute())
                self.assertTrue(destination.is_file(), path)
                self.assertEqual(destination.resolve(strict=True), expected)

    def test_scaling_points_use_their_own_baseline_and_scope(self):
        results = LAB / "skalierungsanalyse/ergebnisse"
        with (results / "einzelzeiten.csv").open(encoding="utf-8", newline="") as src:
            observations = {}
            for row in csv.DictReader(src):
                key = (row["reihe"], row["umfang"], row["uhr"], int(row["p"]))
                observations.setdefault(key, []).append(float(row["t_s"]))
        with (results / "kennzahlen.csv").open(encoding="utf-8", newline="") as src:
            points = list(csv.DictReader(src))
        self.assertEqual(len(points), len(observations))
        for point in points:
            p = int(point["p"])
            series = (point["reihe"], point["umfang"], point["uhr"])
            with self.subTest(series=series, p=p):
                tp = median(observations[(*series, p)])
                t1 = median(observations[(*series, 1)])
                self.assertAlmostEqual(float(point["speedup"]), t1 / tp)
                self.assertAlmostEqual(float(point["effizienz_pct"]), 100*t1/(p*tp))
                self.assertAlmostEqual(float(point["wand_mehr_s"]), tp-t1/p)
                self.assertAlmostEqual(float(point["overhead_arbeiter_s"]), p*tp-t1)
                if p == 1:
                    self.assertEqual(point["karp_flatt_pct"], "")
                else:
                    self.assertAlmostEqual(float(point["karp_flatt_pct"]), 100*(p*tp-t1)/((p-1)*t1))
                if point["reihe"] in {"D2Q9-MPI", "QSS3", "QSS4"}:
                    full = point["reihe"] == "D2Q9-MPI"
                    self.assertEqual(int(point["n"]), 1 if full else 3)
                    self.assertEqual(point["umfang"], "Voll \u00b7 350000 Takte" if full else "Pr\u00e4fix \u00b7 8 Intervalle")

    @unittest.skipUnless(NUMERICS and shutil.which('taskset'), 'requires Linux lab runtime')
    def test_group_launcher_records_only_successful_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            executable = root / 'gq'
            executable.write_text(
                f'#!{sys.executable}\n'
                'import json, os, pathlib, sys\n'
                'out = pathlib.Path(sys.argv[-1])\n'
                'out.mkdir()\n'
                '(out / "affinity").write_text(json.dumps(sorted(os.sched_getaffinity(0))))\n'
            )
            executable.chmod(0o755)
            command = [sys.executable, str(LAB / 'skalierung.py'), 'groups', str(book.ROOT), tmp]
            subprocess.run(command, check=True, capture_output=True)
            for order in (3, 4):
                output = root / f'gqss{order}'
                timing = json.loads((output / 'run.json').read_text())
                self.assertGreater(timing['launcher_wall_s'], 0)
                self.assertEqual(timing['cpu_ids'], [min(os.sched_getaffinity(0))])
                self.assertEqual(timing['cpu_ids'], json.loads((output / 'affinity').read_text()))
            executable.write_text('#!/bin/sh\nexit 1\n')
            self.assertNotEqual(subprocess.run(command, check=False, capture_output=True).returncode, 0)
            self.assertFalse((root / 'gqss3/run.json').exists())

    @unittest.skipUnless(importlib.util.find_spec('numpy'), 'requires NumPy')
    def test_cavity_cli_rejects_invalid_rank_layout_and_mode_before_work(self):
        # Use the published copy with a nonexistent source root: validation must
        # run before loading any solver code or launching processes.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with zipfile.ZipFile(book.DOCS / book.LAB) as archive:
                for name in ('cavity_pdes.py', 'buchquellen.py'):
                    archive.extract((book.PDES / name).as_posix(), root)
            command = [
                sys.executable, str(root / book.PDES / 'cavity_pdes.py'),
                str(root / 'unavailable'), '--order', '3',
            ]
            for args, message in (
                (['--ranks', '3', '--layouts', 'tiles'], '1 or an even number of ranks'),
                (['--modes', 'optimstic'], 'invalid choice'),
            ):
                with self.subTest(args=args):
                    result = subprocess.run(
                        [*command, *args], capture_output=True, text=True, timeout=10
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(message, result.stderr)
                    self.assertEqual(result.stdout, '')

    def test_c19_archives_keep_distinct_repetitions_and_speedup_baselines(self):
        verify = run_path(str(LAB / 'skalierung_pruefen.py'))
        result = verify['summaries']()
        paired = result['c19_paired_conservative']
        scaling = result['c19']['conservative']
        self.assertEqual((paired['archive'], paired['data'], paired['repeats']),
                         ('PDES_Partitionierung_Messpaket.zip', 'c19_paired.jsonl', 3))
        for rows, times in ((paired['rows'], [31.7, 353.9]), (scaling, [37.6, 383.7])):
            one, eight = rows[0], rows[-1]
            self.assertEqual([one['ranks'], eight['ranks']], [1, 8])
            self.assertEqual([round(r['median_s'] * 1000, 1) for r in (one, eight)], times)
            self.assertEqual(eight['speedup'], one['median_s'] / eight['median_s'])

    def test_frozen_restart_sources_and_seed_hashes(self):
        check = run_path(str(LAB / 'fortsetzungsprobe.py'))
        manifest = check['verify_manifest']()
        self.assertNotEqual(manifest['historical_integrator_sha256'],
                            manifest['continuation_integrator_sha256'])
        self.assertFalse(manifest['historical_integrator_bytes_available'])
        self.assertEqual(manifest['runtime'], {'python': '3.12.14', 'numpy': '2.3.5', 'scipy': '1.17.0'})

    def test_mpi_kernel_preparation_works_without_checkout_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            offline, output1, output2 = (root / name for name in ('offline', 'a', 'b'))
            for path in (offline, output1, output2):
                path.mkdir()
            source = 'rechenlabor/kavitaet_vollgitter/src/d2q9.cpp'
            with zipfile.ZipFile(book.PACKAGES / 'Laborquellen.zip') as archive:
                archive.extract(source, offline)
            self.assertFalse((offline / 'docs').exists())
            command = [sys.executable, str(LAB / 'prepare_d2q9.py')]
            subprocess.run([*command, str(book.ROOT)], cwd=output1, check=True, capture_output=True)
            subprocess.run([*command, str(offline)], cwd=output2, check=True, capture_output=True)
            for name in ('d2q9_book.cpp', 'kernel_local.hpp'):
                self.assertEqual((output1 / name).read_bytes(), (output2 / name).read_bytes())

    def test_completion_requires_the_endpoint_and_every_observation(self):
        verifier = run_path(str(LAB / 'skalierung_pruefen.py'))
        check = verifier['check_component_status']
        finish = {
            'target_ticks': 350000, 'equivalent_ticks': 350000, 'complete': True,
            't_star': 136.71875, 'observations': 7,
        }
        start = dict(finish, t_star=0, complete=False, equivalent_ticks=0, observations=0)
        check(start)
        check(finish)
        for bad in (dict(start, complete=True), dict(finish, complete=False),
                    dict(finish, observations=6), dict(finish, t_star=float('nan')),
                    dict(start, t_star=-1), dict(finish, equivalent_ticks=349999)):
            with self.subTest(record=bad), self.assertRaises(ValueError):
                check(bad)

    def test_compact_lab_verifies_both_printed_tables_after_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with zipfile.ZipFile(book.DOCS / book.LAB) as archive:
                archive.extractall(root)
            command = [sys.executable, str(root / book.PDES / 'nachweis.py')]
            subprocess.run(command, cwd=root, check=True, capture_output=True)
            for name in ('kapitel/16.md', book.MANUSCRIPT):
                with self.subTest(name=name):
                    target = root / name
                    original = target.read_bytes()
                    target.write_text('Missing table')
                    proc = subprocess.run(command, cwd=root, check=False, capture_output=True, text=True)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn('Printed full-grid table differs', proc.stderr)
                    target.write_bytes(original)

    @unittest.skipUnless(NUMERICS, 'requires the numerical lab dependencies')
    def test_offline_restart_rejects_changed_dynamics(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            member = Path('rechenlabor/kavitaet_vollgitter/basis/kavitaet.py')
            with zipfile.ZipFile(book.PACKAGES / 'Laborquellen.zip') as archive:
                prefix = member.parent.as_posix() + '/'
                archive.extractall(root, [name for name in archive.namelist() if name.startswith(prefix)])
            package = root / member.parent / 'original/argesim_benchmarks'
            args = [sys.executable, str(LAB / 'qss_langlauf.py'), str(root),
                    str(root / 'output'), '--order', '3', '--stop-after']
            subprocess.run([*args, '1'], check=True, capture_output=True)
            resume = [*args, '2', '--resume']
            for path in (root / member, package / 'solvers/advanced_qss.py',
                         package / 'solvers/_polynomial.py'):
                with self.subTest(file=path.name):
                    original = path.read_bytes()
                    path.write_bytes(original + b'\n# Different model source\n')
                    proc = subprocess.run(resume, check=False, capture_output=True, text=True)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn('different or unverified experiment', proc.stderr)
                    path.write_bytes(original)
            proc = subprocess.run(resume, check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(proc.stdout)['segments'], 2)
