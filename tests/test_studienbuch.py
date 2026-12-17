"""Check the published canonical PDFs, archives, and exercises with stdlib tests."""

import json
import math
import re
import shutil
import subprocess
import tempfile
import unicodedata
import unittest
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from scripts import build_studienbuch as book

CORE_EXP = book.LABS / "core_bachelor" / "experiments"
LAB = run_path(str(CORE_EXP / "methodenlabor.py"))
CHAPTERS = run_path(str(CORE_EXP / "kapitelproben.py"))


class TextbookTests(unittest.TestCase):
    def test_legacy_solver_copies_and_calendar_test_match_before_publication(self):
        self.assertTrue(book.LABORQUELLEN_ZIP.is_file())
        book.verify_legacy_lab()

    def test_published_textbook_and_lab_match_their_inputs(self):
        book.check(book.DOCS, expected_edition="v12.0")

    def test_published_core_lab_contains_required_offline_inputs(self):
        expected_minis = {
            path.relative_to(book.ROOT).as_posix()
            for path in book.MINI_EXPERIMENTS.glob("*/run.py")
        }
        required_fields = {
            archive
            for lab in book.CORE_LABS
            for archive in json.loads(
                (book.LABS / lab / "config/lab_config.json").read_text(encoding="utf-8")
            )["field_archives"]
        }
        with ZipFile(book.DOCS / book.LAB) as package:
            members = set(package.namelist())
            metadata = json.loads(package.read(book.M14_BUILD))
            self.assertEqual(metadata["variant"], "core")
            self.assertIs(metadata["core_all"], False)
            self.assertRegex(metadata["commit"], r"^[0-9a-f]{40}$")
            self.assertEqual(
                {m for m in members if m.startswith("labs/_mini_experiments/") and m.endswith("/run.py")},
                expected_minis,
            )
            field_index = book.FIELD_INDEX.relative_to(book.ROOT)
            fields = json.loads(package.read(field_index.as_posix()))
            self.assertEqual(set(fields), required_fields)
            for record in fields.values():
                for part in record["parts"]:
                    self.assertIn((field_index.parent / part).as_posix(), members)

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

    def test_latex_static_tabular_and_macro_guards(self):
        tex_files = sorted(book.BOOK.rglob("*.tex"))
        self.assertGreater(len(tex_files), 0)
        cleaned = {tf: _strip_tex_comments_and_verbatim(tf.read_text(encoding="ascii")) for tf in tex_files}

        # 1. Macros whose expansion starts with ^ or _ must never follow ^ or _
        sup_sub_macros: set[str] = set()
        macro_def_re = re.compile(
            r"\\(?:providecommand|newcommand|renewcommand)\*?\{\\([a-zA-Z]+)\}"
        )
        for tf in tex_files:
            txt = cleaned[tf]
            for m in macro_def_re.finditer(txt):
                p = m.end()
                while p < len(txt) and txt[p] == "[":
                    eb = txt.find("]", p)
                    if eb == -1:
                        break
                    p = eb + 1
                p = _skip_ws(txt, p)
                body, _ = _read_braced(txt, p)
                if body is not None and body.strip().startswith(("^", "_")):
                    sup_sub_macros.add(m.group(1))
        self.assertIn("transpose", sup_sub_macros)

        macro_clashes: list[str] = []
        sup_sub_use_re = re.compile(r"(?<!\\)([\^_])\s*\\([a-zA-Z]+)")
        double_sup_re = re.compile(r"\\(?:transpose|inv)\s*[\^_']")
        for tf in tex_files:
            txt = cleaned[tf]
            rel = tf.relative_to(book.ROOT).as_posix()
            for m in sup_sub_use_re.finditer(txt):
                if m.group(2) in sup_sub_macros:
                    macro_clashes.append(f"{rel}:{_line_of(txt, m.start())}: {m.group(0)}")
            for m in double_sup_re.finditer(txt):
                macro_clashes.append(f"{rel}:{_line_of(txt, m.start())}: {m.group(0)}")
        self.assertEqual(macro_clashes, [])

        # 1b. Forbid \Omega inside \unit{...}, \mathrm{...}, or \text{...} (emits missing U+1D6FA)
        omega_unit_re = re.compile(r"\\(?:unit|mathrm|text)\{[^}]*\\Omega")
        omega_errors: list[str] = []
        for tf in tex_files:
            txt = cleaned[tf]
            rel = tf.relative_to(book.ROOT).as_posix()
            for m in omega_unit_re.finditer(txt):
                omega_errors.append(f"{rel}:{_line_of(txt, m.start())}: {m.group(0)}")
        self.assertEqual(omega_errors, [])

        # 2. Tabular / tabularx / longtable / array column bounds & row termination
        table_begin_re = re.compile(r"\\begin\{(tabular|tabularx|longtable|array)\}")
        table_errors: list[str] = []
        for tf in tex_files:
            if tf == book.CANONICAL / "preamble.tex":
                continue
            txt = cleaned[tf]
            rel = tf.relative_to(book.ROOT).as_posix()
            for m in table_begin_re.finditer(txt):
                env = m.group(1)
                p = _skip_ws(txt, m.end())
                if p < len(txt) and txt[p] == "[":
                    eb = txt.find("]", p)
                    if eb != -1:
                        p = _skip_ws(txt, eb + 1)
                if env == "tabularx":
                    _, p = _read_braced(txt, p)
                    p = _skip_ws(txt, p)
                    if p < len(txt) and txt[p] == "[":
                        eb = txt.find("]", p)
                        if eb != -1:
                            p = _skip_ws(txt, eb + 1)
                spec, body_start = _read_braced(txt, p)
                if spec is None:
                    table_errors.append(f"{rel}:{_line_of(txt, m.start())}: unparsed {env} spec")
                    continue
                ncols = _parse_colspec(spec)
                body_end = _find_matching_env_end(txt, env, body_start)
                if body_end == -1:
                    table_errors.append(f"{rel}:{_line_of(txt, m.start())}: unclosed {env}")
                    continue
                body = txt[body_start:body_end]
                base_line = _line_of(txt, body_start) - 1
                for row_str, end_off in _split_table_rows(body):
                    r_stripped = row_str.strip()
                    if not r_stripped or _RULE_ONLY_RE.match(r_stripped):
                        continue
                    ln = base_line + body[:end_off].count("\n") + 1
                    stripped_lead = re.sub(
                        r"^(?:\\(?:toprule|midrule|bottomrule|hline|cline\{[^}]*\}|"
                        r"cmidrule(?:\([^)]*\))?\{[^}]*\}|addlinespace(?:\[[^\]]*\])?|"
                        r"endfirsthead|endhead|endfoot|endlastfoot)\s*)+",
                        "",
                        r_stripped,
                    )
                    if re.search(r"\\(?:bottomrule|midrule|hline|cline|cmidrule)\b", stripped_lead):
                        table_errors.append(f"{rel}:{ln}: missing \\\\ before table rule")
                    span, mc_spans = _count_row_cells(r_stripped)
                    if any(s < 1 or s > ncols for s in mc_spans) or span > ncols:
                        table_errors.append(
                            f"{rel}:{ln}: {env} overflow ncols={ncols} span={span} mc={mc_spans}"
                        )
        self.assertEqual(table_errors, [])

        # 3. Balanced \begin/\end environments and { } braces
        env_tag_re = re.compile(r"\\(begin|end)\{([^}]+)\}")
        balance_errors: list[str] = []
        for tf in tex_files:
            txt = cleaned[tf]
            rel = tf.relative_to(book.ROOT).as_posix()
            stack: list[tuple[str, int]] = []
            for m in env_tag_re.finditer(txt):
                kind, env = m.group(1), m.group(2)
                ln = _line_of(txt, m.start())
                if kind == "begin":
                    stack.append((env, ln))
                elif not stack:
                    balance_errors.append(f"{rel}:{ln}: extra \\end{{{env}}}")
                elif stack[-1][0] != env:
                    balance_errors.append(
                        f"{rel}:{ln}: \\end{{{env}}} does not match \\begin{{{stack[-1][0]}}} at {stack[-1][1]}"
                    )
                    break
                else:
                    stack.pop()
            for env, ln in stack:
                balance_errors.append(f"{rel}:{ln}: unclosed \\begin{{{env}}}")

            depth = 0
            i = 0
            n = len(txt)
            while i < n:
                ch = txt[i]
                if ch == "\\" and i + 1 < n:
                    i += 2
                    continue
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth < 0:
                        balance_errors.append(f"{rel}:{_line_of(txt, i)}: extra '}}'")
                        break
                i += 1
            if depth > 0:
                balance_errors.append(f"{rel}: {depth} unclosed '{{'")
        self.assertEqual(balance_errors, [])

    def test_latex_static_assets_citations_and_crossrefs(self):
        tex_files = sorted(book.BOOK.rglob("*.tex"))
        cleaned = {tf: _strip_tex_comments_and_verbatim(tf.read_text(encoding="ascii")) for tf in tex_files}

        # 1. Every \includegraphics and \bookfigure target exists on disk
        fig_dirs = [
            book.ROOT,
            book.BOOK,
            book.CANONICAL / "band1",
            book.CANONICAL / "band2",
            book.CANONICAL / "band3",
            book.FIGURES / "band1",
            book.FIGURES / "band2",
            book.FIGURES / "band3",
            book.FIGURES / "common",
        ]
        inc_re = re.compile(r"\\includegraphics(?:\s*\[[^\]]*\])?\s*\{([^}]+)\}")
        bookfig_re = re.compile(r"\\bookfigure(?:\s*\[[^\]]*\])?\s*\{([^}]+)\}")
        missing_assets: list[str] = []
        for tf in tex_files:
            if tf == book.CANONICAL / "preamble.tex":
                continue
            txt = cleaned[tf]
            rel = tf.relative_to(book.ROOT).as_posix()
            for pat in (inc_re, bookfig_re):
                for m in pat.finditer(txt):
                    target = m.group(1).strip()
                    if not _figure_asset_exists(fig_dirs, target):
                        missing_assets.append(f"{rel}:{_line_of(txt, m.start())}: {target}")
        self.assertEqual(missing_assets, [])

        # 2. BibTeX keys per volume master
        bib_keys: dict[str, set[str]] = {}
        bib_entry_re = re.compile(r"^\s*@[a-zA-Z]+\s*\{\s*([^,\s]+)\s*,", re.MULTILINE)
        for bf in sorted(book.CANONICAL.glob("bib_*.bib")):
            btxt = bf.read_text(encoding="ascii")
            bib_keys[bf.name] = set(bib_entry_re.findall(btxt))

        volumes = _canonical_volume_inputs()
        volume_bibs = {
            "band1": bib_keys["bib_core.bib"],
            "band2": bib_keys["bib_core.bib"] | bib_keys["bib_band2.bib"],
            "band3": bib_keys["bib_core.bib"] | bib_keys["bib_band2.bib"] | bib_keys["bib_band3.bib"],
            "gesamtausgabe": bib_keys["bib_core.bib"] | bib_keys["bib_band2.bib"] | bib_keys["bib_band3.bib"],
        }
        cite_re = re.compile(
            r"\\(?:cite|citep|citet|citealt|citealp|citeauthor|citeyear|nocite)\*?(?:\s*\[[^\]]*\])*\s*\{([^}]+)\}"
        )
        missing_cites: list[str] = []
        for vname, vfiles in volumes.items():
            vbib = volume_bibs[vname]
            for vf in vfiles:
                txt = cleaned[vf]
                rel = vf.relative_to(book.ROOT).as_posix()
                for m in cite_re.finditer(txt):
                    for key in m.group(1).split(","):
                        k = key.strip()
                        if k and k not in vbib:
                            missing_cites.append(f"[{vname}] {rel}:{_line_of(txt, m.start())}: {k}")
        self.assertEqual(missing_cites, [])

        # 3. Cross-references and duplicate labels per volume master
        all_labels: set[str] = set()
        for tf in tex_files:
            if tf == book.CANONICAL / "preamble.tex":
                continue
            for lbl, _ in _extract_tex_labels(cleaned[tf]):
                all_labels.add(lbl)

        ref_re = re.compile(
            r"\\(?:ref|eqref|pageref|glref|abbref|tabref|kapref|abschnref|algref|bspref|defref|satzref|aufgref)\{([^}]+)\}"
        )
        volref_re = re.compile(r"\\volref(?:\s*\[[^\]]*\])?\s*\{([^}]+)\}\s*\{([^}]+)\}")
        volrefrange_re = re.compile(
            r"\\volrefrange(?:\s*\[[^\]]*\])?\s*\{([^}]+)\}\s*\{([^}]+)\}\s*\{([^}]+)\}"
        )
        loes_re = re.compile(r"\\loesungsverweis(?:\s*\[([^\]]*)\])?\s*\{([^}]+)\}")
        band_ids = {"band1": "I", "band2": "II", "band3": "III", "gesamtausgabe": "ALL"}

        ref_errors: list[str] = []
        for vname, vfiles in volumes.items():
            labels: dict[str, str] = {}
            for vf in vfiles:
                if vf == book.CANONICAL / "preamble.tex":
                    continue
                rel = vf.relative_to(book.ROOT).as_posix()
                for lbl, ln in _extract_tex_labels(cleaned[vf]):
                    if lbl in labels:
                        ref_errors.append(f"[{vname}] duplicate \\label{{{lbl}}} at {labels[lbl]} and {rel}:{ln}")
                    else:
                        labels[lbl] = f"{rel}:{ln}"

            bid = band_ids[vname]
            for vf in vfiles:
                if vf == book.CANONICAL / "preamble.tex":
                    continue
                txt = cleaned[vf]
                rel = vf.relative_to(book.ROOT).as_posix()
                for m in ref_re.finditer(txt):
                    tgt = m.group(1).strip()
                    if not tgt.startswith("#") and tgt not in labels:
                        ref_errors.append(f"[{vname}] missing ref {rel}:{_line_of(txt, m.start())}: {m.group(0)}")
                for m in volref_re.finditer(txt):
                    b, tgt = m.group(1).strip(), m.group(2).strip()
                    if vname == "gesamtausgabe" or b == bid or tgt in ("app:A", "app:E"):
                        if tgt not in labels:
                            ref_errors.append(f"[{vname}] missing volref {rel}:{_line_of(txt, m.start())}: {m.group(0)}")
                    elif tgt not in all_labels:
                        ref_errors.append(f"[{vname}] missing external volref {rel}:{_line_of(txt, m.start())}: {m.group(0)}")
                for m in volrefrange_re.finditer(txt):
                    b, start_tgt, end_tgt = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
                    for tgt in (start_tgt, end_tgt):
                        if vname == "gesamtausgabe" or b == bid or tgt in ("app:A", "app:E"):
                            if tgt not in labels:
                                ref_errors.append(f"[{vname}] missing volrefrange {rel}:{_line_of(txt, m.start())}: {m.group(0)}")
                        elif tgt not in all_labels:
                            ref_errors.append(f"[{vname}] missing external volrefrange {rel}:{_line_of(txt, m.start())}: {m.group(0)}")
                for m in loes_re.finditer(txt):
                    opt_b, tgt = m.group(1), m.group(2).strip()
                    if opt_b is not None:
                        tb = opt_b.strip()
                    elif "sol:III_" in tgt:
                        tb = "III"
                    elif "sol:II_" in tgt:
                        tb = "II"
                    elif "sol:I_" in tgt:
                        tb = "I"
                    else:
                        tb = bid
                    if vname == "gesamtausgabe" or tb == bid:
                        if tgt not in labels:
                            ref_errors.append(f"[{vname}] missing loesungsverweis {rel}:{_line_of(txt, m.start())}: {m.group(0)}")
                    elif tgt not in all_labels:
                        ref_errors.append(f"[{vname}] missing external loesungsverweis {rel}:{_line_of(txt, m.start())}: {m.group(0)}")
        self.assertEqual(ref_errors, [])

    def test_figure_pdfs_are_nfc_and_without_replacement_chars(self):
        pdftotext_bin = shutil.which("pdftotext")
        if pdftotext_bin is None:
            self.skipTest("pdftotext not available")
        fig_pdfs = sorted(book.FIGURES.rglob("*.pdf"))
        self.assertGreater(len(fig_pdfs), 0)
        failures: list[str] = []
        for pdf_path in fig_pdfs:
            proc = subprocess.run(
                [pdftotext_bin, str(pdf_path), "-"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            rel = pdf_path.relative_to(book.ROOT).as_posix()
            if proc.returncode != 0:
                failures.append(f"{rel}: pdftotext rc={proc.returncode}")
                continue
            text = proc.stdout
            if "\ufffd" in text:
                failures.append(f"{rel}: contains {text.count(chr(0xFFFD))} U+FFFD chars")
            if text != unicodedata.normalize("NFC", text):
                failures.append(f"{rel}: extracted text is not NFC-normalized")
        self.assertEqual(failures, [])

    def test_visual_audit_tex_and_svg_regression_guards(self):
        # 1. \loesungsverweis in preamble.tex must not have literal spaces inside \ExplSyntaxOn
        preamble_txt = (book.CANONICAL / "preamble.tex").read_text(encoding="ascii")
        m_expl = re.search(
            r"\\ExplSyntaxOn(.*?)\\ExplSyntaxOff", preamble_txt, flags=re.S
        )
        self.assertIsNotNone(m_expl)
        expl_block = m_expl.group(1)
        m_loes = re.search(
            r"\\NewDocumentCommand\{\\loesungsverweis\}.*?\\ExplSyntaxOff",
            preamble_txt,
            flags=re.S,
        )
        self.assertIsNotNone(m_loes)
        self.assertNotIn(
            'Ausf\\"uhrliche Musterl\\"osung',
            expl_block,
            "Literal space in \\loesungsverweis is ignored inside \\ExplSyntaxOn",
        )
        self.assertIn('Ausf\\"uhrliche~Musterl\\"osung:~', expl_block)

        # 2. Zero internal ticket/WP/gate IDs in <text> elements of book/figures/**/*.svg
        internal_id_re = re.compile(r"(M8-|WP-M|DID-00|ex:III_)")
        svg_text_re = re.compile(r"<text\b[^>]*>(.*?)</text>", flags=re.S)
        svg_tag_re = re.compile(r"<[^>]+>")
        svg_hits: list[str] = []
        for svg_path in sorted(book.FIGURES.rglob("*.svg")):
            raw = svg_path.read_text(encoding="utf-8", errors="replace")
            rel = svg_path.relative_to(book.ROOT).as_posix()
            for tm in svg_text_re.finditer(raw):
                plain = svg_tag_re.sub("", tm.group(1))
                if internal_id_re.search(plain):
                    svg_hits.append(f"{rel}: {plain.strip()!r}")
        self.assertEqual(svg_hits, [])

        # 3. Zero T_1 = T_1 macro tautology in ch28_parallelisierungsstudien.tex
        ch28_txt = (
            book.CANONICAL / "band3" / "ch28_parallelisierungsstudien.tex"
        ).read_text(encoding="ascii")
        self.assertNotRegex(
            ch28_txt,
            r"T_1\s*=\s*\\Tser|p\s*=\s*\\Nworkers|T_p\s*=\s*\\Tpar",
        )

        # 4. tab:III_1_messplanung must not use collapsed 12-col unwrapped \multicolumn{12}{@{}l@{}}
        ch23_txt = (
            book.CANONICAL / "band3" / "ch23_methodik_vergleichsstudien.tex"
        ).read_text(encoding="ascii")
        m_tab = re.search(
            r"\\label\{tab:III_1_messplanung\}(.*?)\\end\{table\}",
            ch23_txt,
            flags=re.S,
        )
        self.assertIsNotNone(m_tab)
        tab_body = m_tab.group(1)
        self.assertNotIn("\\multicolumn{12}{@{}l@{}}", tab_body)
        self.assertNotIn("{@{}lXrrrr|lXrrrr@{}}", tab_body)

    def test_w08_tex_regression_guards(self):
        preamble_txt = (book.CANONICAL / "preamble.tex").read_text(encoding="ascii")
        self.assertIn(r"\everymath{\color{white}}", preamble_txt)
        self.assertIn(r"\@tocrmarg", preamble_txt)
        self.assertIn(r"\usepackage{placeins}", preamble_txt)
        self.assertIn(r"\usepackage{needspace}", preamble_txt)

        for tex_path in sorted(book.CANONICAL.rglob("*.tex")):
            raw = tex_path.read_text(encoding="ascii")
            self.assertNotIn("*mehr*", raw, f"Markdown emphasis leaked in {tex_path}")
            self.assertNotIn("*weniger*", raw, f"Markdown emphasis leaked in {tex_path}")
            self.assertNotIn("Hoeffing", raw, f"Typo Hoeffing in {tex_path}")
            if tex_path != book.CANONICAL / "preamble.tex":
                self.assertNotIn(
                    "title after break=",
                    raw,
                    f"Malformed tcolorbox key leaked into box title in {tex_path}",
                )

        ch14_txt = (
            book.CANONICAL / "band2" / "ch14_dae_solver_zwangsbedingungen.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"\partial\tdot{\statevec{x}}", ch14_txt)

        app_a_txt = (
            book.CANONICAL / "appendices" / "appA_notation_glossar.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"{$10^6\,\unit{s}^{-1}$}", app_a_txt)
        self.assertNotIn(r"\scinum{10}{6}", app_a_txt)

        app_c_txt = (
            book.CANONICAL / "appendices" / "appC_beweise_vertraege.tex"
        ).read_text(encoding="ascii")
        intro_c = app_c_txt.split(r"\section{", 1)[0]
        self.assertNotIn(r"(\texttt{B.2}", intro_c)
        self.assertNotIn(r"(\texttt{B.3}", intro_c)
        self.assertNotIn(r"(\texttt{B.4}", intro_c)

        app_e_b2 = (
            book.CANONICAL / "appendices" / "appE_band2_loesungen.tex"
        ).read_text(encoding="ascii")
        self.assertNotIn("noch nicht < 7", app_e_b2)

        app_e_b2_p1 = (
            book.CANONICAL / "appendices" / "appE_band2_p1_loesungen.tex"
        ).read_text(encoding="ascii")
        self.assertNotIn("operator  new", app_e_b2_p1)

        self.assertIn(r"\newtcolorbox{laborstartbox}", preamble_txt)
        ch02_txt = (
            book.CANONICAL / "band1" / "ch02_phaenomene_zu_modellen.tex"
        ).read_text(encoding="ascii")
        self.assertIn("3r+2m+f", ch02_txt)
        ch25_txt = (
            book.CANONICAL / "band3" / "ch25_argesim_hybride_des_systeme.tex"
        ).read_text(encoding="ascii")
        self.assertIn("R = 119", ch25_txt)
        ch27_txt = (
            book.CANONICAL / "band3" / "ch27_stroemung_kavitaet_cp2.tex"
        ).read_text(encoding="ascii")
        # v12 replaced the two continued Python listings (formerly guarded by
        # ``firstnumber=26``) with mathematical algorithm blocks.  Guard the
        # intended structure: all three labelled algorithms exist, appear in
        # teaching order, no stale listing fragment survives, and the LBM
        # block still states the essential D2Q9 bounce-back contract.
        ch27_alg_labels = (
            r"\label{alg:III_5_d2q9_hermite}",
            r"\label{alg:III_5_blend_pseudocode}",
            r"\label{alg:III_5_lbm_pseudocode}",
        )
        ch27_positions = [ch27_txt.find(label) for label in ch27_alg_labels]
        self.assertNotIn(-1, ch27_positions)
        self.assertEqual(ch27_positions, sorted(ch27_positions))
        self.assertNotIn(r"\begin{lstlisting}", ch27_txt)
        self.assertNotIn("firstnumber=", ch27_txt)
        ch27_lbm = ch27_txt[ch27_positions[2]:]
        ch27_lbm = ch27_lbm[: ch27_lbm.find(r"\end{algorithmus}")]
        self.assertIn(r"c_{\bar i}=-c_i", ch27_lbm)
        self.assertIn(r"u_w=(U_0,0)", ch27_lbm)
        self.assertIn("Zielpuffer", ch27_lbm)
        ch30_txt = (
            book.CANONICAL / "band3" / "ch30_neural_operators.tex"
        ).read_text(encoding="ascii")
        self.assertIn("allow\\_insufficient=False", ch30_txt)
        archive = book.ROOT / "docs/quality/grand_revision/traceability/data/m4_sciml_operator_study.json"
        rows = json.loads(archive.read_bytes())["coupled_diffusion_study"]["rows"]
        pod, = (r["budget"] for r in rows if r["model"] == "Classical-POD-Linear")
        saving = pod["classical_wall_s_per_query"] - pod["inference_wall_s_per_query"]
        threshold = (pod["train_wall_s"] + pod["data_gen_wall_s"]) / saving
        self.assertAlmostEqual(threshold, pod["breakeven_queries"])
        self.assertEqual(round(threshold, 2), 333.96)
        self.assertIn(r"$333{,}96$, also ab $334$~Abfragen", ch30_txt)
        ch32_txt = (
            book.CANONICAL / "band3" / "ch32_modellreduktion_zustandsschaetzung.tex"
        ).read_text(encoding="ascii")
        self.assertIn("0{,}626\\,\\%", ch32_txt)
        self.assertIn("5{,}5$-mal", ch32_txt)
        ch33_txt = (
            book.CANONICAL / "band3" / "ch33_mpc_kranregelung_c13.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"\mat{C}_{d,\mathrm{track}}", ch33_txt)
        self.assertIn("eq:III_11_target_calc", ch33_txt)

        # Boost Mathematical/Code Pass & M13 Gates TeX regression guards
        self.assertIn(r"\NewDocumentCommand{\volrefrange}{O{} m m m}", preamble_txt)
        self.assertIn(r"\thispagestyle{empty}", preamble_txt)

        ch05_txt = (
            book.CANONICAL / "band1" / "ch05_ode_explizit.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"E(\statevec{y}_{\mathrm{exakt}}(t))", ch05_txt)

        ch07_txt = (
            book.CANONICAL / "band1" / "ch07_stabilitaet_steifheit_implizit.tex"
        ).read_text(encoding="ascii")
        self.assertIn("1, -2, 4, -8", ch07_txt)

        ch08_txt = (
            book.CANONICAL / "band1" / "ch08_dae_zwangsbedingungen.tex"
        ).read_text(encoding="ascii")
        self.assertIn("RATTLE", ch08_txt)
        self.assertIn("0{,}00646", ch08_txt)

        ch09_txt = (
            book.CANONICAL / "band1" / "ch09_hybride_systeme.tex"
        ).read_text(encoding="ascii")
        self.assertIn("Doppelkreuzung", ch09_txt)
        self.assertIn("fc\\_desired", ch09_txt)

        ch13_txt = (
            book.CANONICAL / "band2" / "ch13_implizit_jacobi_linear.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"$65\times33$ ($d=2145$)", ch13_txt)
        self.assertIn(r"($j n_x+i$) ist die Halbbandbreite durch $\max(n_x,2)$", ch13_txt)
        self.assertIn(r"Abstand $2n_y$", ch13_txt)

        ch18_txt = (
            book.CANONICAL / "band2" / "ch18_liqss_stiff_qss.tex"
        ).read_text(encoding="ascii")
        self.assertNotIn(r"\texttt{LIQSS-BDF} (2\,234)", ch18_txt)

        ch21_txt = (
            book.CANONICAL / "band2" / "ch21_pde_lbm_solver.tex"
        ).read_text(encoding="ascii")
        self.assertIn("Half-Way Bounce-Back mit Ladd-Korrektur", ch21_txt)

        ch23_txt = (
            book.CANONICAL / "band3" / "ch23_methodik_vergleichsstudien.tex"
        ).read_text(encoding="ascii")
        self.assertIn("Aufenth. = Aufenthaltsdauer", ch23_txt)
        self.assertIn("Zul.\\ Pareto-Front", ch23_txt)

        ch26_txt = (
            book.CANONICAL / "band3" / "ch26_waermeleitung_diffusion_c19r.tex"
        ).read_text(encoding="ascii")
        self.assertNotIn("bei der geraden Zellzahl $N_x = 36$ nicht mehr exakt auf Zellmitten", ch26_txt)

        ch28_txt = (
            book.CANONICAL / "band3" / "ch28_parallelisierungsstudien.tex"
        ).read_text(encoding="ascii")
        self.assertNotIn("(keine Verlangsamung im Weak Scaling)", ch28_txt)

        ch29_txt = (
            book.CANONICAL / "band3" / "ch29_sciml_grundlagen_c18.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"Beli\v{c}", ch29_txt)

        ch34_txt = (
            book.CANONICAL / "band3" / "ch34_methodenwahl_forschungsfragen.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r">{\raggedright\arraybackslash}X", ch34_txt)
        self.assertIn("56d65b536115", ch34_txt)

        app_b_txt = (
            book.CANONICAL / "appendices" / "appB_argesim_katalog_migration.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"\volrefrange", app_b_txt)
        self.assertIn("use\\_digitized", app_b_txt)

        app_f_txt = (
            book.CANONICAL / "appendices" / "appF_literatur_und_rechenstand.tex"
        ).read_text(encoding="ascii")
        self.assertIn("kossaifi2024tfno", app_f_txt)
        self.assertIn("cao2024lno", app_f_txt)

    def test_w08_wave2_tex_regression_guards(self) -> None:
        preamble_txt = (book.CANONICAL / "preamble.tex").read_text(encoding="ascii")
        self.assertIn("HyphenChar=None", preamble_txt)
        self.assertIn(r"\raggedbottom", preamble_txt)
        self.assertIn(r"\setlength{\@fptop}{0pt}", preamble_txt)
        self.assertIn(r"\newcommand{\doi}", preamble_txt)
        self.assertIn("argesimlisting", preamble_txt)
        self.assertIn("argesimcodewrap", preamble_txt)

        ch02_txt = (
            book.CANONICAL / "band1" / "ch02_phaenomene_zu_modellen.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"bei $s=10$", ch02_txt)

        ch04_txt = (
            book.CANONICAL / "band1" / "ch04_dynamische_systeme_zustandsraum.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"Zentrum (nicht-hyperbolisch) & stabil (linear)", ch04_txt)

        ch09_txt = (
            book.CANONICAL / "band1" / "ch09_hybride_systeme.tex"
        ).read_text(encoding="ascii")
        self.assertIn("inelastischen Prellball", ch09_txt)

        ch19_txt = (
            book.CANONICAL / "band2" / "ch19_ereigniskalender_scheduler.tex"
        ).read_text(encoding="ascii")
        self.assertIn(
            r"argesim\_\allowbreak benchmarks/\allowbreak qss\_\allowbreak pdes\_\allowbreak calendar.py",
            ch19_txt,
        )

        ch23_txt = (
            book.CANONICAL / "band3" / "ch23_methodik_vergleichsstudien.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"& $\rtol$ & Fenster & $\atol$ \\", ch23_txt)
        self.assertIn(r"auf $A$ erf\"ullt,}", ch23_txt)

        ch30_txt = (
            book.CANONICAL / "band3" / "ch30_neural_operators.tex"
        ).read_text(encoding="ascii")
        self.assertNotIn(r"\begin{laborbox}[Rechenlabor (Fortsetzung):", ch30_txt)

        ch31_txt = (
            book.CANONICAL / "band3" / "ch31_fehler_ood_uq_hybrid.tex"
        ).read_text(encoding="ascii")
        self.assertNotIn("(Forts.)", ch31_txt)

        ch33_txt = (
            book.CANONICAL / "band3" / "ch33_mpc_kranregelung_c13.tex"
        ).read_text(encoding="ascii")
        self.assertNotIn(".; station", ch33_txt)

        gesamt_txt = (book.MASTERS / "gesamtausgabe.tex").read_text(encoding="ascii")
        self.assertNotIn(r"\mbox{Regelung~(Band~III)}", gesamt_txt)

        app_a_txt = (
            book.CANONICAL / "appendices" / "appA_notation_glossar.tex"
        ).read_text(encoding="ascii")
        symplectic = next(line for line in app_a_txt.splitlines()
                          if r"\item[Symplektizit" in line)
        self.assertIn("symplektische Zweiform", symplectic)
        self.assertIn(r"Regularit\"ats-, Gebiets- und Schrittweitenannahmen", symplectic)
        self.assertIn("modifizierte Energie", symplectic)
        self.assertIn("physikalische Energie darf dabei schwanken", symplectic)
        self.assertIn("inelastischen, dissipativ prellenden Ball", app_a_txt)

        bib2_txt = (book.CANONICAL / "bib_band2.bib").read_text(encoding="ascii")
        self.assertIn("'Parallel and Distributed Simulation' with {Open MPI} and {Matlab PCT}", bib2_txt)
        self.assertIn("10.11128/sne.33.bncp2.10646", bib2_txt)

    @unittest.skipUnless(shutil.which("pdftotext"), "requires Poppler")
    def test_jammer_title_keeps_with_intact_in_print(self) -> None:
        pdf = book.DOCS / "ARGESIM_Band_II_Solvertechnik.pdf"
        result = subprocess.run(
            ["pdftotext", "-layout", str(pdf), "-"], capture_output=True,
            text=True, encoding="utf-8", check=True,
        )
        printed = " ".join(result.stdout.lower().split())
        self.assertRegex(printed, r"distributed simulation['\u2019]\s+with open mpi and matlab pct")

    def test_listing_label_extraction_and_verbatim_masking(self) -> None:
        sample = (
            "\\begin{lstlisting}[language=Python,label={lst:demo_one},caption={A [0] B}]\n"
            "x = 1 % comment\n"
            "\\label{lst:ignored_in_body}\n"
            "\\end{lstlisting}\n"
            "\\begin{argesimlisting}[language=Python, label=lst:demo_two]{Title}\n"
            "\\label{lst:also_ignored}\n"
            "\\end{argesimlisting}\n"
        )
        cleaned = _strip_tex_comments_and_verbatim(sample)
        self.assertNotIn("ignored_in_body", cleaned)
        self.assertNotIn("also_ignored", cleaned)
        labels = _extract_tex_labels(cleaned)
        self.assertEqual([lbl for lbl, _ in labels], ["lst:demo_one", "lst:demo_two"])
        self.assertEqual([ln for _, ln in labels], [1, 5])

    def test_gesamtausgabe_uses_openany_without_cleardoublepage(self) -> None:
        master = book.BOOK / "masters" / "gesamtausgabe.tex"
        cleaned = _strip_tex_comments_and_verbatim(master.read_text(encoding="ascii"))
        self.assertRegex(cleaned, r"\\documentclass\[[^\]]*\bopenany\b[^\]]*\]\{book\}")
        self.assertNotRegex(cleaned, r"\\cleardoublepage\b")

    def test_v12_w08_color_stack_and_ch07_overflow_guards(self) -> None:
        preamble = (book.CANONICAL / "preamble.tex").read_text(encoding="ascii")
        self.assertIn(r"\def\tcb@reattach@zerowidth", preamble)
        self.assertIn(r"\def\tcb@vsplit@upper", preamble)
        self.assertIn(r"\def\tcb@vsplit@lower", preamble)
        ch07 = (
            book.CANONICAL / "band1" / "ch07_stabilitaet_steifheit_implizit.tex"
        ).read_text(encoding="ascii")
        self.assertIn(r"Y_{\mathrm{mod}}^{(2)} = \frac{2}{3} - \frac{1/9}{3} = \frac{17}{27} \approx 0{,}629630, \\", ch07)
        render_py = (book.ROOT / "scripts" / "render_pdf_pages.py").read_text(encoding="ascii")
        self.assertIn("white_body_text_count", render_py)
        self.assertIn("margin_overflow_count", render_py)
        ch05 = (book.CANONICAL / "band1" / "ch05_ode_explizit.tex").read_text(encoding="ascii")
        self.assertIn(r"Der Modellvertrag \texttt{InitialValueProblem} (wie zuvor eingef\"uhrt)", ch05)
        self.assertIn(
            r"\texttt{\mbox{argesim\_benchmarks}/\allowbreak\mbox{solvers}/\allowbreak\mbox{embedded23.py}}",
            ch07,
        )
        ch22 = (book.CANONICAL / "band2" / "ch22_speicher_parallel_performance.tex").read_text(encoding="ascii")
        self.assertIn(r"\text{Obergrenze: }\mlups_{\max} &=", ch22)
        ch26 = (book.CANONICAL / "band3" / "ch26_waermeleitung_diffusion_c19r.tex").read_text(encoding="ascii")
        self.assertIn(r"\texttt{fig\_04\_\allowbreak c19r\_\allowbreak groundwater}", ch26)


_BEGIN_VERB_RE = re.compile(r"\\begin\{(lstlisting|argesimlisting|verbatim)\}")
_RULE_ONLY_RE = re.compile(
    r"^(?:\s|\\toprule|\\midrule|\\bottomrule|\\hline|\\cline\{[^}]*\}|"
    r"\\cmidrule(?:\([^)]*\))?\{[^}]*\}|\\addlinespace(?:\[[^\]]*\])?|"
    r"\\endfirsthead|\\endhead|\\endfoot|\\endlastfoot|\\kill|"
    r"\\pagebreak(?:\[\d+\])?|\\newpage)*$"
)
_NESTED_ENV_RE = re.compile(r"\\(begin|end)\{([a-zA-Z*]+)\}")
_MC_RE = re.compile(r"\\multicolumn\s*\{(\d+)\}")
_LEADING_RULES_MC_RE = re.compile(
    r"^(?:\\(?:toprule|midrule|bottomrule|hline|cline\{[^}]*\}|"
    r"cmidrule(?:\([^)]*\))?\{[^}]*\}|endfirsthead|endhead|endfoot|endlastfoot)\s*)*\\multicolumn"
)


def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _skip_ws(text: str, pos: int) -> int:
    n = len(text)
    while pos < n and text[pos] in " \t\r\n":
        pos += 1
    return pos


def _read_braced(text: str, pos: int) -> tuple[str | None, int]:
    if pos >= len(text) or text[pos] != "{":
        return None, pos
    depth = 1
    i = pos + 1
    n = len(text)
    while i < n and depth > 0:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[pos + 1 : i], i + 1
        i += 1
    return None, pos


def _read_bracketed(text: str, pos: int) -> tuple[str | None, int]:
    if pos >= len(text) or text[pos] != "[":
        return None, pos
    bracket_depth = 1
    brace_depth = 0
    i = pos + 1
    n = len(text)
    while i < n and bracket_depth > 0:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == "{":
            brace_depth += 1
        elif ch == "}":
            brace_depth = max(0, brace_depth - 1)
        elif brace_depth == 0:
            if ch == "[":
                bracket_depth += 1
            elif ch == "]":
                bracket_depth -= 1
                if bracket_depth == 0:
                    return text[pos + 1 : i], i + 1
        i += 1
    return None, pos


def _strip_tex_comments_and_verbatim(text: str) -> str:
    out: list[str] = []
    i = 0
    n = len(text)
    in_env: str | None = None
    while i < n:
        if in_env is not None:
            end_tag = f"\\end{{{in_env}}}"
            pos = text.find(end_tag, i)
            if pos == -1:
                out.append("".join("\n" if c == "\n" else " " for c in text[i:]))
                break
            out.append("".join("\n" if c == "\n" else " " for c in text[i:pos]))
            if in_env in ("lstlisting", "argesimlisting"):
                out.append(end_tag)
            else:
                out.append(" " * len(end_tag))
            i = pos + len(end_tag)
            in_env = None
            continue
        ch = text[i]
        if ch == "\\":
            m = _BEGIN_VERB_RE.match(text, i)
            if m:
                env = m.group(1)
                if env in ("lstlisting", "argesimlisting"):
                    out.append(text[i : m.end()])
                    j = m.end()
                    j_ws = _skip_ws(text, j)
                    out.append(text[j:j_ws])
                    j = j_ws
                    if j < n and text[j] == "[":
                        opts, next_j = _read_bracketed(text, j)
                        if opts is not None:
                            out.append(text[j:next_j])
                            j = next_j
                    if env == "argesimlisting":
                        j_ws = _skip_ws(text, j)
                        out.append(text[j:j_ws])
                        j = j_ws
                        if j < n and text[j] == "{":
                            title, next_j = _read_braced(text, j)
                            if title is not None:
                                out.append(text[j:next_j])
                                j = next_j
                    in_env = env
                    i = j
                    continue
                in_env = env
                out.append(" " * (m.end() - i))
                i = m.end()
                continue
            if text.startswith("\\verb", i) and i + 5 < n and not text[i + 5].isalpha():
                j = i + 5
                if j < n and text[j] == "*":
                    j += 1
                if j < n:
                    delim = text[j]
                    j += 1
                    end = text.find(delim, j)
                    nl = text.find("\n", j)
                    if end != -1 and (nl == -1 or end < nl):
                        j = end + 1
                    else:
                        j = nl if nl != -1 else n
                    out.append(" " * (j - i))
                    i = j
                    continue
            if i + 1 < n:
                out.append(text[i : i + 2])
                i += 2
                continue
        if ch == "%":
            nl = text.find("\n", i)
            if nl == -1:
                out.append(" " * (n - i))
                break
            out.append(" " * (nl - i))
            i = nl
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _parse_colspec(spec: str) -> int:
    count = 0
    i = 0
    n = len(spec)
    while i < n:
        ch = spec[i]
        if ch in " \t\r\n|":
            i += 1
        elif ch in "@!><":
            i = _skip_ws(spec, i + 1)
            if i < n and spec[i] == "{":
                _, i = _read_braced(spec, i)
        elif ch == "*":
            i = _skip_ws(spec, i + 1)
            rep_s, i = _read_braced(spec, i)
            i = _skip_ws(spec, i)
            sub_s, i = _read_braced(spec, i)
            if rep_s is not None and sub_s is not None:
                count += int(rep_s.strip()) * _parse_colspec(sub_s)
        elif ch in "pmb":
            i = _skip_ws(spec, i + 1)
            if i < n and spec[i] == "{":
                _, i = _read_braced(spec, i)
            count += 1
        elif ch in "lcrX":
            count += 1
            i += 1
        elif ch == "{":
            _, i = _read_braced(spec, i)
        else:
            i += 1
    return count


def _find_matching_env_end(text: str, env: str, start_pos: int) -> int:
    pat = re.compile(rf"\\(begin|end)\{{{re.escape(env)}\}}")
    depth = 1
    for m in pat.finditer(text, start_pos):
        depth += 1 if m.group(1) == "begin" else -1
        if depth == 0:
            return m.start()
    return -1


def _split_table_rows(body: str) -> list[tuple[str, int]]:
    rows: list[tuple[str, int]] = []
    cur: list[str] = []
    i = 0
    n = len(body)
    brace_depth = 0
    env_depth = 0
    while i < n:
        ch = body[i]
        if ch == "\\" and i + 1 < n:
            if body[i + 1] == "\\":
                if brace_depth == 0 and env_depth == 0:
                    j = i + 2
                    j_ws = _skip_ws(body, j)
                    if j_ws < n and body[j_ws] == "[":
                        eb = body.find("]", j_ws)
                        if eb != -1:
                            j = eb + 1
                    rows.append(("".join(cur), i))
                    cur = []
                    i = j
                    continue
                cur.append("\\\\")
                i += 2
                continue
            m_env = _NESTED_ENV_RE.match(body, i)
            if m_env:
                if m_env.group(1) == "begin":
                    env_depth += 1
                else:
                    env_depth = max(0, env_depth - 1)
                cur.append(m_env.group(0))
                i = m_env.end()
                continue
            cur.append(body[i : i + 2])
            i += 2
            continue
        if ch == "{":
            brace_depth += 1
        elif ch == "}":
            brace_depth = max(0, brace_depth - 1)
        cur.append(ch)
        i += 1
    if "".join(cur).strip():
        rows.append(("".join(cur), n))
    return rows


def _count_row_cells(row_str: str) -> tuple[int, list[int]]:
    cells: list[str] = []
    cur: list[str] = []
    i = 0
    n = len(row_str)
    brace_depth = 0
    env_depth = 0
    while i < n:
        ch = row_str[i]
        if ch == "\\" and i + 1 < n:
            m_env = _NESTED_ENV_RE.match(row_str, i)
            if m_env:
                if m_env.group(1) == "begin":
                    env_depth += 1
                else:
                    env_depth = max(0, env_depth - 1)
                cur.append(m_env.group(0))
                i = m_env.end()
                continue
            cur.append(row_str[i : i + 2])
            i += 2
            continue
        if ch == "{":
            brace_depth += 1
        elif ch == "}":
            brace_depth = max(0, brace_depth - 1)
        elif ch == "&" and brace_depth == 0 and env_depth == 0:
            cells.append("".join(cur))
            cur = []
            i += 1
            continue
        cur.append(ch)
        i += 1
    cells.append("".join(cur))
    total_span = 0
    mc_spans: list[int] = []
    for cell in cells:
        cs = cell.strip()
        m_mc = _MC_RE.search(cs)
        if m_mc and (cs.startswith("\\multicolumn") or _LEADING_RULES_MC_RE.match(cs)):
            span = int(m_mc.group(1))
            mc_spans.append(span)
            total_span += span
        else:
            total_span += 1
    return total_span, mc_spans


def _figure_asset_exists(fig_dirs: list[Path], target: str) -> bool:
    for d in fig_dirs:
        cand = d / target
        if cand.is_file():
            return True
        if not cand.suffix:
            for ext in (".pdf", ".png", ".jpg", ".jpeg", ".eps"):
                if (d / (target + ext)).is_file():
                    return True
    return False


def _extract_tex_labels(txt: str) -> list[tuple[str, int]]:
    labels: list[tuple[str, int]] = []
    for m in re.finditer(r"\\label\{([^}]+)\}", txt):
        labels.append((m.group(1).strip(), _line_of(txt, m.start())))
    for m in re.finditer(r"\\bookfigure\b", txt):
        p = _skip_ws(txt, m.end())
        if p < len(txt) and txt[p] == "[":
            depth = 1
            p += 1
            while p < len(txt) and depth > 0:
                if txt[p] == "[":
                    depth += 1
                elif txt[p] == "]":
                    depth -= 1
                p += 1
        lbl = None
        for _ in range(3):
            p = _skip_ws(txt, p)
            lbl, p = _read_braced(txt, p)
        if lbl is not None:
            labels.append((lbl.strip(), _line_of(txt, m.start())))
    for m in re.finditer(r"\\begin\{(?:lstlisting|argesimlisting)\}", txt):
        p = _skip_ws(txt, m.end())
        if p < len(txt) and txt[p] == "[":
            opts, _ = _read_bracketed(txt, p)
            if opts is not None:
                brace_depth = 0
                seg_start = 0
                k = 0
                opts_len = len(opts)
                while k <= opts_len:
                    is_sep = k == opts_len or (opts[k] == "," and brace_depth == 0)
                    if is_sep:
                        seg = opts[seg_start:k]
                        lm = re.match(r"^\s*label\s*=\s*(.+?)\s*$", seg, re.S)
                        if lm:
                            val = lm.group(1).strip()
                            if val.startswith("{") and val.endswith("}"):
                                val = val[1:-1].strip()
                            if val:
                                labels.append((val, _line_of(txt, p + 1 + seg_start)))
                        seg_start = k + 1
                    elif opts[k] == "\\" and k + 1 < opts_len:
                        k += 1
                    elif opts[k] == "{":
                        brace_depth += 1
                    elif opts[k] == "}":
                        brace_depth = max(0, brace_depth - 1)
                    k += 1
    return labels


def _canonical_volume_inputs() -> dict[str, list[Path]]:
    canon = book.CANONICAL
    masters = book.MASTERS
    app = canon / "appendices"
    common = [canon / "preamble.tex", canon / "notation.tex", canon / "notation_core.tex"]
    band1 = (
        [masters / "band1_grundlagen.tex", *common, canon / "band1" / "00_frontmatter.tex"]
        + sorted((canon / "band1").glob("ch*.tex"))
        + [
            app / "appA_notation_glossar.tex",
            app / "appE_loesungen.tex",
            app / "appE_band1_loesungen.tex",
            app / "appE_band1_p1_loesungen.tex",
        ]
    )
    band2 = (
        [
            masters / "band2_solvertechnik.tex",
            *common,
            canon / "notation_band2.tex",
            canon / "band2" / "00_frontmatter.tex",
        ]
        + sorted((canon / "band2").glob("ch*.tex"))
        + [
            app / "appA_notation_glossar.tex",
            app / "appE_band2_loesungen.tex",
            app / "appE_band2_p1_loesungen.tex",
        ]
    )
    # Include the atlas and the inline decision map only when a chapter
    # actually inputs them. Each also has a relative-path fallback.
    band3_chapters = sorted((canon / "band3").glob("ch*.tex"))
    band3_includes = sorted({
        book.ROOT / path
        for chapter in band3_chapters
        for path in re.findall(
            r"\\input\{(book/canonical/band3/[^{}]+\.tex)\}",
            _strip_tex_comments_and_verbatim(chapter.read_text(encoding="ascii")),
        )
    })
    band3 = (
        [
            masters / "band3_anwendungen.tex",
            *common,
            canon / "notation_band2.tex",
            canon / "notation_band3.tex",
            canon / "band3" / "00_frontmatter.tex",
        ]
        + band3_chapters + band3_includes
        + [
            app / "appA_notation_glossar.tex",
            app / "appB_argesim_katalog_migration.tex",
            app / "appC_beweise_vertraege.tex",
            app / "appD_neural_operators_tabellen.tex",
            app / "appE_band3_loesungen.tex",
            app / "appE_band3_p1_loesungen.tex",
            app / "appF_literatur_und_rechenstand.tex",
        ]
    )
    gesamt = (
        [
            masters / "gesamtausgabe.tex",
            *common,
            canon / "notation_band2.tex",
            canon / "notation_band3.tex",
            canon / "band1" / "00_frontmatter.tex",
            canon / "band2" / "00_frontmatter.tex",
            canon / "band3" / "00_frontmatter.tex",
        ]
        + sorted((canon / "band1").glob("ch*.tex"))
        + sorted((canon / "band2").glob("ch*.tex"))
        + band3_chapters + band3_includes
        + [
            app / "appA_notation_glossar.tex",
            app / "appB_argesim_katalog_migration.tex",
            app / "appC_beweise_vertraege.tex",
            app / "appD_neural_operators_tabellen.tex",
            app / "appE_loesungen.tex",
            app / "appE_band1_loesungen.tex",
            app / "appE_band1_p1_loesungen.tex",
            app / "appE_band2_loesungen.tex",
            app / "appE_band2_p1_loesungen.tex",
            app / "appE_band3_loesungen.tex",
            app / "appE_band3_p1_loesungen.tex",
            app / "appF_literatur_und_rechenstand.tex",
        ]
    )
    return {"band1": band1, "band2": band2, "band3": band3, "gesamtausgabe": gesamt}
