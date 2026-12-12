"""Acceptance tests for the M1 Grand Revision quality and governance infrastructure."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
from collections import deque
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from argesim_benchmarks.catalog import BENCHMARKS  # noqa: E402
from scripts import (  # noqa: E402
    build_studienbuch,
    check_ascii,
    merge_revision_state,
    render_pdf_pages,
    run_quality_gates,
    sync_legacy_lab_manifest,
    verify_traceability,
)

REVISION_DIR = ROOT / "docs" / "quality" / "grand_revision"


def _make_valid_manifest_record(
    *,
    artifact_id: str = "fig:test_01",
    artifact_type: str = "figure",
    data_path: str = "data/sample.csv",
    data_sha256: str = "a" * 64,
    figure_id: str | None = "FIG-T.1",
) -> dict[str, object]:
    return {
        "artifact_id": artifact_id,
        "artifact_type": artifact_type,
        "git_commit": "f9b70c0",
        "experiment_id": "exp_smoke_01",
        "config_path": "configs/smoke.json",
        "solver_id": "rk45",
        "solver_version": "0.6.0",
        "seed": 42,
        "command": ["python3", "-m", "argesim_benchmarks.cli", "run", "C01"],
        "data_path": data_path,
        "data_sha256": data_sha256,
        "figure_id": figure_id,
        "book_section": "I.5",
        "verified_utc": "2026-12-03T23:00:00Z",
    }


def _write_coverage_csv(
    path: Path, rows: list[dict[str, str]]
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="ascii", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=merge_revision_state.COVERAGE_COLUMNS,
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_findings_csv(
    path: Path, rows: list[dict[str, str]]
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="ascii", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=merge_revision_state.FINDING_COLUMNS,
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _sample_coverage_row(
    *,
    unit_id: str = "PDF-P001",
    dim_override: dict[str, str] | None = None,
    finding_ids: str = "",
) -> dict[str, str]:
    row = {col: "pass" for col in merge_revision_state.COVERAGE_COLUMNS}
    row["unit_id"] = unit_id
    row["unit_type"] = "baseline_pdf_page"
    row["source_path"] = "docs/ARGESIM_SOLVER_STUDY.pdf"
    row["page_or_section"] = "1"
    row["chapter_or_band"] = "Frontmatter"
    row["reviewer_pass"] = "M0-A"
    row["status"] = "finding" if finding_ids else "pass"
    row["finding_ids"] = finding_ids
    row["evidence_note"] = "synthetic fixture"
    if dim_override:
        row.update(dim_override)
    return row


def _sample_finding_row(finding_id: str = "M0-TEST-001") -> dict[str, str]:
    return {
        "finding_id": finding_id,
        "severity": "P2",
        "source_origin": "page_review",
        "legacy_id": "NONE",
        "location": "p.1",
        "dimension": "dim_13_crossrefs",
        "description": "Synthetic finding for unit test.",
        "root_cause": "Fixture root cause.",
        "fix_plan": "Fixture fix plan.",
        "owner_milestone": "M1",
        "status": "open",
        "fix_commit": "",
        "verification_command": "python3 scripts/merge_revision_state.py --check",
        "verified_by": "",
    }


def _make_minimal_png(width: int, height: int, *, border_dark: bool) -> bytes:
    """Create a valid 8-bit grayscale PNG using only stdlib zlib/struct."""
    rows = bytearray()
    for y in range(height):
        rows.append(0)  # filter type 0
        for x in range(width):
            if border_dark and (x == 0 or y == 0):
                rows.append(0)
            elif not border_dark and x == width // 2 and y == height // 2:
                rows.append(0)
            else:
                rows.append(255)

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    idat = zlib.compress(bytes(rows))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )


class TestAsciiEnforcement(unittest.TestCase):
    def test_repo_passes_ascii_check(self) -> None:
        report = check_ascii.check_ascii()
        self.assertEqual(report["status"], "pass", report["violations"])
        self.assertEqual(report["violation_count"], 0)
        self.assertGreater(report["checked_files"], 50)

    def test_rejects_non_ascii_py_and_tex_outside_allowlist(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-ascii-") as tmp:
            tmp_root = Path(tmp)
            allowlist = tmp_root / "allowlist.txt"
            allowlist.write_text("# empty allowlist\n", encoding="ascii")

            bad_py = tmp_root / "scripts" / "non_ascii_probe.py"
            bad_py.parent.mkdir(parents=True, exist_ok=True)
            bad_py.write_bytes(b'MSG = "Gr\xc3\xbcss Gott"\n')

            bad_tex = tmp_root / "book" / "canonical" / "ch_test.tex"
            bad_tex.parent.mkdir(parents=True, exist_ok=True)
            bad_tex.write_bytes(b"\\section{Einf\xc3\xbchrung}\n")

            good_md = tmp_root / "docs" / "quality" / "grand_revision" / "ok.md"
            good_md.parent.mkdir(parents=True, exist_ok=True)
            good_md.write_text("# Pure ASCII\n", encoding="ascii")

            report = check_ascii.check_ascii(root=tmp_root, allowlist_path=allowlist)
            self.assertEqual(report["status"], "fail")
            self.assertEqual(report["violation_count"], 2)
            bad_paths = {item["path"] for item in report["violations"]}
            self.assertEqual(
                bad_paths,
                {"scripts/non_ascii_probe.py", "book/canonical/ch_test.tex"},
            )

    def test_new_strict_prefix_cannot_be_allowlisted(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-allow-") as tmp:
            tmp_root = Path(tmp)
            allowlist = tmp_root / "allowlist.txt"
            allowlist.write_text("book/canonical/ch01.tex\n", encoding="ascii")

            tex_file = tmp_root / "book" / "canonical" / "ch01.tex"
            tex_file.parent.mkdir(parents=True, exist_ok=True)
            tex_file.write_bytes(b"\\section{St\xc3\xb6rung}\n")

            report = check_ascii.check_ascii(root=tmp_root, allowlist_path=allowlist)
            self.assertEqual(report["status"], "fail")
            self.assertGreaterEqual(report["violation_count"], 2)


class TestMergeRevisionState(unittest.TestCase):
    def test_repo_revision_state_check_passes(self) -> None:
        report = merge_revision_state.run_merge(
            check_only=True, require_synced=True
        )
        self.assertEqual(report["status"], "pass", report["errors"])
        self.assertEqual(report["error_count"], 0)
        self.assertGreaterEqual(report["counts"]["coverage_units"], 607)
        self.assertGreaterEqual(report["counts"]["coverage_units"], 650)
        self.assertGreater(report["counts"]["findings"], 0)

    def test_catches_broken_finding_id_reference(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-merge-ref-") as tmp:
            tmp_path = Path(tmp)
            rev_dir = tmp_path / "rev"
            fig_dir = tmp_path / "figs"
            _write_findings_csv(
                rev_dir / "findings" / "m0_test.csv",
                [_sample_finding_row("M0-TEST-001")],
            )
            _write_coverage_csv(
                rev_dir / "coverage" / "baseline_pdf.csv",
                [
                    _sample_coverage_row(
                        unit_id="PDF-P001",
                        dim_override={"dim_01_math": "finding"},
                        finding_ids="M0-UNKNOWN-999",
                    )
                ],
            )
            report = merge_revision_state.run_merge(
                revision_dir=rev_dir, figures_dir=fig_dir, check_only=True
            )
            self.assertEqual(report["status"], "fail")
            joined = "\n".join(report["errors"])
            self.assertIn("unknown finding_id 'M0-UNKNOWN-999'", joined)

    def test_catches_duplicate_finding_and_unit_ids(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-merge-dup-") as tmp:
            tmp_path = Path(tmp)
            rev_dir = tmp_path / "rev"
            fig_dir = tmp_path / "figs"
            _write_findings_csv(
                rev_dir / "findings" / "m0_part1.csv",
                [_sample_finding_row("M0-DUP-001")],
            )
            _write_findings_csv(
                rev_dir / "findings" / "m0_part2.csv",
                [_sample_finding_row("M0-DUP-001")],
            )
            _write_coverage_csv(
                rev_dir / "coverage" / "baseline_pdf_a.csv",
                [_sample_coverage_row(unit_id="PDF-P001")],
            )
            _write_coverage_csv(
                rev_dir / "coverage" / "baseline_pdf_b.csv",
                [_sample_coverage_row(unit_id="PDF-P001")],
            )
            report = merge_revision_state.run_merge(
                revision_dir=rev_dir, figures_dir=fig_dir, check_only=True
            )
            self.assertEqual(report["status"], "fail")
            joined = "\n".join(report["errors"])
            self.assertIn("duplicate finding_id 'M0-DUP-001'", joined)
            self.assertIn("duplicate unit_id 'PDF-P001'", joined)

    def test_catches_finding_dim_without_finding_ids(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-merge-empty-") as tmp:
            tmp_path = Path(tmp)
            rev_dir = tmp_path / "rev"
            fig_dir = tmp_path / "figs"
            _write_findings_csv(
                rev_dir / "findings" / "m0_test.csv",
                [_sample_finding_row("M0-TEST-001")],
            )
            _write_coverage_csv(
                rev_dir / "coverage" / "baseline_pdf.csv",
                [
                    _sample_coverage_row(
                        unit_id="PDF-P001",
                        dim_override={"dim_01_math": "finding"},
                        finding_ids="",
                    )
                ],
            )
            report = merge_revision_state.run_merge(
                revision_dir=rev_dir, figures_dir=fig_dir, check_only=True
            )
            self.assertEqual(report["status"], "fail")
            self.assertTrue(
                any("finding_ids is empty" in err for err in report["errors"])
            )


class TestVerifyTraceability(unittest.TestCase):
    def test_validates_manifest_against_schema_and_file_sha256(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-trace-ok-") as tmp:
            tmp_root = Path(tmp)
            data_file = tmp_root / "data" / "c01.csv"
            data_file.parent.mkdir(parents=True, exist_ok=True)
            payload_bytes = b"t,y\n0.0,1.0\n"
            data_file.write_bytes(payload_bytes)
            digest = hashlib.sha256(payload_bytes).hexdigest()

            manifest = tmp_root / "manifest.json"
            record = _make_valid_manifest_record(
                data_path="data/c01.csv",
                data_sha256=digest,
            )
            manifest.write_text(
                json.dumps({"schema_version": "1.0", "records": [record]}, indent=2),
                encoding="ascii",
            )
            report = verify_traceability.verify_manifests(
                [manifest],
                root=tmp_root,
                schema_path=REVISION_DIR / "traceability" / "schema.json",
                check_files=True,
            )
            self.assertEqual(report["status"], "pass", report["errors"])
            self.assertEqual(report["records_checked"], 1)

    def test_rejects_missing_fields_and_bad_sha256(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-trace-bad-") as tmp:
            tmp_root = Path(tmp)
            data_file = tmp_root / "data" / "c01.csv"
            data_file.parent.mkdir(parents=True, exist_ok=True)
            data_file.write_bytes(b"actual-data\n")

            missing_rec = _make_valid_manifest_record(artifact_id="fig:missing")
            del missing_rec["solver_version"]
            missing_manifest = tmp_root / "missing.json"
            missing_manifest.write_text(json.dumps(missing_rec), encoding="ascii")

            bad_fmt_rec = _make_valid_manifest_record(
                artifact_id="fig:bad_fmt",
                data_path="data/c01.csv",
                data_sha256="not-a-valid-sha256",
            )
            bad_fmt_manifest = tmp_root / "bad_fmt.json"
            bad_fmt_manifest.write_text(json.dumps(bad_fmt_rec), encoding="ascii")

            mismatch_rec = _make_valid_manifest_record(
                artifact_id="fig:mismatch",
                data_path="data/c01.csv",
                data_sha256="0" * 64,
            )
            mismatch_manifest = tmp_root / "mismatch.json"
            mismatch_manifest.write_text(
                json.dumps(mismatch_rec), encoding="ascii"
            )

            res_missing = verify_traceability.verify_manifests(
                [missing_manifest],
                root=tmp_root,
                schema_path=REVISION_DIR / "traceability" / "schema.json",
            )
            self.assertEqual(res_missing["status"], "fail")
            self.assertTrue(
                any("solver_version" in err for err in res_missing["errors"])
            )

            res_bad_fmt = verify_traceability.verify_manifests(
                [bad_fmt_manifest],
                root=tmp_root,
                schema_path=REVISION_DIR / "traceability" / "schema.json",
            )
            self.assertEqual(res_bad_fmt["status"], "fail")
            self.assertTrue(
                any("invalid data_sha256" in err for err in res_bad_fmt["errors"])
            )

            res_mismatch = verify_traceability.verify_manifests(
                [mismatch_manifest],
                root=tmp_root,
                schema_path=REVISION_DIR / "traceability" / "schema.json",
                check_files=True,
            )
            self.assertEqual(res_mismatch["status"], "fail")
            self.assertTrue(
                any("data_sha256 mismatch" in err for err in res_mismatch["errors"])
            )


class TestDidacticGraph(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        graph_path = REVISION_DIR / "didactic_graph.json"
        cls.graph = json.loads(graph_path.read_text(encoding="ascii"))

    def test_covers_all_34_chapters_and_levels_A_to_H(self) -> None:
        expected_ids = (
            [f"I.{i}" for i in range(1, 11)]
            + [f"II.{i}" for i in range(1, 13)]
            + [f"III.{i}" for i in range(1, 13)]
        )
        chapters = self.graph["chapters"]
        self.assertEqual(self.graph["total_chapters"], 34)
        self.assertEqual(len(chapters), 34)

        by_id = {ch["chapter_id"]: ch for ch in chapters}
        self.assertEqual(set(by_id.keys()), set(expected_ids))

        expected_levels = {"A", "B", "C", "D", "E", "F", "G", "H"}
        self.assertEqual(set(self.graph["levels_definition"].keys()), expected_levels)
        for cid, ch in by_id.items():
            spec = ch["levels_A_to_H_spec"]
            status = ch["levels_A_to_H_status"]
            self.assertEqual(set(spec.keys()), expected_levels, cid)
            self.assertEqual(set(status.keys()), expected_levels, cid)
            for lvl in expected_levels:
                self.assertIsInstance(spec[lvl], str, f"{cid}.{lvl}")
                self.assertTrue(spec[lvl].strip(), f"{cid}.{lvl} empty")

    def test_symmetric_edges_and_acyclic_dag(self) -> None:
        chapters = self.graph["chapters"]
        by_id = {ch["chapter_id"]: ch for ch in chapters}
        all_ids = set(by_id.keys())

        for cid, ch in by_id.items():
            prereqs = ch["prerequisites"]
            unlocks = ch["unlocks"]
            self.assertEqual(len(prereqs), len(set(prereqs)), f"dup prereq in {cid}")
            self.assertEqual(len(unlocks), len(set(unlocks)), f"dup unlock in {cid}")
            for p in prereqs:
                self.assertIn(p, all_ids, f"{cid} unknown prereq {p}")
                self.assertIn(cid, by_id[p]["unlocks"], f"{p} missing unlock {cid}")
            for u in unlocks:
                self.assertIn(u, all_ids, f"{cid} unknown unlock {u}")
                self.assertIn(cid, by_id[u]["prerequisites"], f"{u} missing prereq {cid}")

        # Kahn's topological sort confirms DAG (zero cycles).
        indegree = {cid: len(ch["prerequisites"]) for cid, ch in by_id.items()}
        queue = deque(sorted(cid for cid, deg in indegree.items() if deg == 0))
        visited: list[str] = []
        while queue:
            cur = queue.popleft()
            visited.append(cur)
            for nxt in by_id[cur]["unlocks"]:
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    queue.append(nxt)
        self.assertEqual(len(visited), 34, "Cycle detected in didactic_graph.json")

        topo = self.graph["topological_order"]
        self.assertEqual(len(topo), 34)
        self.assertEqual(set(topo), all_ids)
        pos = {cid: idx for idx, cid in enumerate(topo)}
        for cid, ch in by_id.items():
            for pre in ch["prerequisites"]:
                self.assertLess(
                    pos[pre],
                    pos[cid],
                    f"topological_order violates {pre} -> {cid}",
                )

    def test_didactic_graph_canonical_files_exist_on_disk(self) -> None:
        for ch in self.graph["chapters"]:
            canonical = ch["canonical_file"]
            with self.subTest(chapter=ch["chapter_id"], path=canonical):
                self.assertTrue(
                    (ROOT / canonical).is_file(),
                    f"Missing canonical_file on disk: {canonical}",
                )

    def test_canonical_book_repo_paths_exist_on_disk(self) -> None:
        pattern = re.compile(
            r"(?<![A-Za-z0-9_./-])((?:tests|labs)/[A-Za-z0-9_./*-]+\.py)\b"
        )
        canonical_dir = ROOT / "book" / "canonical"
        checked = 0
        for tex_path in sorted(canonical_dir.rglob("*.tex")):
            text = re.sub(
                r"\\allowbreak\s*",
                "",
                tex_path.read_text(encoding="utf-8"),
            ).replace("\\_", "_")
            for match in pattern.finditer(text):
                rel = match.group(1)
                if "*" in rel:
                    continue
                checked += 1
                with self.subTest(tex=tex_path.name, repo_path=rel):
                    self.assertTrue(
                        (ROOT / rel).is_file(),
                        f"{tex_path.relative_to(ROOT)} cites nonexistent path: {rel}",
                    )
        self.assertGreater(checked, 0)


class TestCoverageAndMigrationMatrices(unittest.TestCase):
    def test_coverage_matrix_covers_543_pdf_pages_and_sources_without_scores(
        self,
    ) -> None:
        cov_path = REVISION_DIR / "coverage_matrix.csv"
        with cov_path.open("r", encoding="ascii", newline="") as handle:
            reader = csv.DictReader(handle)
            self.assertEqual(list(reader.fieldnames or []), merge_revision_state.COVERAGE_COLUMNS)
            rows = list(reader)

        pdf_rows = [r for r in rows if r["unit_type"] == "baseline_pdf_page"]
        src_rows = [r for r in rows if r["unit_type"] == "baseline_source"]
        self.assertEqual(len(pdf_rows), 543)
        self.assertGreaterEqual(len(src_rows), 60)

        expected_pdf_ids = {f"PDF-P{i:03d}" for i in range(1, 544)}
        actual_pdf_ids = {r["unit_id"] for r in pdf_rows}
        self.assertEqual(actual_pdf_ids, expected_pdf_ids)

        expected_pages = {str(i) for i in range(1, 544)}
        actual_pages = {r["page_or_section"] for r in pdf_rows}
        self.assertEqual(actual_pages, expected_pages)

        src_paths = {r["source_path"] for r in src_rows}
        self.assertIn(
            "docs/lehrbuch/gesamtausgabe/lehrbuch_numerische_simulation.md",
            src_paths,
        )

        allowed_dims = merge_revision_state.VALID_DIM_VALUES
        for row in rows:
            for dim in merge_revision_state.DIM_COLUMNS:
                self.assertIn(
                    row[dim],
                    allowed_dims,
                    f"{row['unit_id']} {dim}={row[dim]!r}",
                )

    def test_migration_matrix_covers_chapters_figures_and_benchmarks(self) -> None:
        mig_path = REVISION_DIR / "migration_matrix.csv"
        with mig_path.open("r", encoding="ascii", newline="") as handle:
            reader = csv.DictReader(handle)
            expected_cols = [
                "legacy_id",
                "legacy_kind",
                "legacy_path_or_section",
                "legacy_title",
                "action",
                "target_band",
                "target_path_or_section",
                "target_id",
                "preserved_evidence_ref",
                "status",
            ]
            self.assertEqual(list(reader.fieldnames or []), expected_cols)
            rows = list(reader)

        by_kind: dict[str, list[dict[str, str]]] = {}
        for row in rows:
            by_kind.setdefault(row["legacy_kind"], []).append(row)

        # 23 gesamtausgabe/kapitel/*.md files
        ga_files = sorted(
            p.relative_to(ROOT).as_posix()
            for p in (ROOT / "docs" / "lehrbuch" / "gesamtausgabe" / "kapitel").glob(
                "*.md"
            )
        )
        self.assertEqual(len(ga_files), 23)
        ga_mapped = {
            r["legacy_path_or_section"]
            for r in by_kind.get("gesamtausgabe_chapter", [])
        }
        self.assertTrue(set(ga_files).issubset(ga_mapped))

        # 20 studienbuch/kapitel/*.tex files
        sb_files = sorted(
            p.relative_to(ROOT).as_posix()
            for p in (ROOT / "docs" / "lehrbuch" / "studienbuch" / "kapitel").glob(
                "*.tex"
            )
        )
        self.assertEqual(len(sb_files), 20)
        sb_mapped = {
            r["legacy_path_or_section"]
            for r in by_kind.get("studienbuch_chapter", [])
        }
        self.assertEqual(set(sb_files), sb_mapped)

        # 100 figures from abbildungsverzeichnis.csv
        fig_idx_path = (
            ROOT
            / "docs"
            / "lehrbuch"
            / "gesamtausgabe"
            / "rechenlabor"
            / "bildpruefung"
            / "abbildungsverzeichnis.csv"
        )
        with fig_idx_path.open("r", encoding="utf-8", newline="") as handle:
            expected_figs = {f"FIG-{r['abbildung']}" for r in csv.DictReader(handle)}
        self.assertEqual(len(expected_figs), 100)
        fig_rows = by_kind.get("figure", [])
        self.assertEqual(len(fig_rows), 100)
        self.assertEqual({r["legacy_id"] for r in fig_rows}, expected_figs)

        # 24 ARGESIM benchmarks
        expected_bms = {f"BM-{bm.identifier}" for bm in BENCHMARKS}
        self.assertEqual(len(expected_bms), 24)
        bm_rows = by_kind.get("argesim_benchmark", [])
        self.assertEqual(len(bm_rows), 24)
        self.assertEqual({r["legacy_id"] for r in bm_rows}, expected_bms)


class TestQualityGatesAndPdfHelpers(unittest.TestCase):
    def test_run_quality_gates_help_and_invalid_gate_cli(self) -> None:
        help_proc = subprocess.run(
            [sys.executable, "scripts/run_quality_gates.py", "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(help_proc.returncode, 0, help_proc.stderr)
        for token in (
            "--gate",
            "--output-dir",
            "--strict-idas",
            "--full-pdf",
            "--run-extended",
            "extended_research",
        ):
            self.assertIn(token, help_proc.stdout)

        bad_proc = subprocess.run(
            [sys.executable, "scripts/run_quality_gates.py", "--gate", "nonexistent"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(bad_proc.returncode, 2)

    def test_extended_research_gate_cli_writes_reports_and_exits_3(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-gate-ext-") as tmp:
            out_dir = Path(tmp) / "gates"
            proc = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_quality_gates.py",
                    "--gate",
                    "extended_research",
                    "--output-dir",
                    str(out_dir),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(proc.returncode, run_quality_gates.EXIT_SKIPPED_EXTENDED)
            json_report = out_dir / "extended_research_report.json"
            md_report = out_dir / "extended_research_report.md"
            self.assertTrue(json_report.is_file())
            self.assertTrue(md_report.is_file())
            data = json.loads(json_report.read_text(encoding="ascii"))
            self.assertEqual(data["gate"], "extended_research")
            self.assertEqual(data["status"], "SKIPPED_EXTENDED")
            self.assertEqual(data["exit_code"], 3)

    def test_gate_exit_code_aggregation_precedence(self) -> None:
        self.assertEqual(
            run_quality_gates._aggregate_code([{"exit_code": 0}, {"exit_code": 0}]),
            run_quality_gates.EXIT_PASS,
        )
        self.assertEqual(
            run_quality_gates._aggregate_code([{"exit_code": 0}, {"exit_code": 2}]),
            run_quality_gates.EXIT_ENV_BLOCKER,
        )
        self.assertEqual(
            run_quality_gates._aggregate_code([{"exit_code": 2}, {"exit_code": 1}]),
            run_quality_gates.EXIT_FAIL,
        )

    def test_render_pdf_pages_helpers(self) -> None:
        self.assertEqual(render_pdf_pages._parse_page_spec("all", 12), (1, 12))
        self.assertEqual(render_pdf_pages._parse_page_spec("2-5", 12), (2, 5))
        self.assertEqual(render_pdf_pages._parse_page_spec("7", 12), (7, 7))

        with tempfile.TemporaryDirectory(prefix="argesim-png-") as tmp:
            clean_png = Path(tmp) / "clean.png"
            clipped_png = Path(tmp) / "clipped.png"
            clean_png.write_bytes(_make_minimal_png(12, 12, border_dark=False))
            clipped_png.write_bytes(_make_minimal_png(12, 12, border_dark=True))

            clean_metrics = render_pdf_pages._analyze_png_pixels(clean_png)
            clipped_metrics = render_pdf_pages._analyze_png_pixels(clipped_png)
            self.assertFalse(clean_metrics["edge_clipping_suspected"])
            self.assertFalse(clean_metrics["is_blank"])
            self.assertTrue(clipped_metrics["edge_clipping_suspected"])

    def test_pr99_1_docker_publication_runs_render_inside_container(self) -> None:
        toolchain = {
            "python": sys.executable,
            "xelatex": None,
            "local_pymupdf": False,
            "docker": "/usr/bin/docker",
            "docker_book_image_ready": True,
        }
        recorded_cmds: list[list[str]] = []

        def fake_run_step(name: str, cmd: list[str] | None, **kwargs):
            if cmd:
                recorded_cmds.append(cmd)
            if name == "canonical_book_build" and cmd:
                out_idx = cmd.index("--output-dir") + 1
                out_dir = Path(cmd[out_idx])
                hashes = {}
                for output in build_studienbuch.DISTRIBUTION_OUTPUTS:
                    (out_dir / output).write_bytes(b"finished " + output.encode())
                    hashes[output] = build_studienbuch.sha256(out_dir / output)
                (out_dir / build_studienbuch.RECORD).write_text(json.dumps({
                    "edition": "v12.0", "outputs_sha256": hashes}))
            return {
                "stdout_tail": json.dumps({"source_commit": fixture.head, "outputs_sha256": hashes,
                                           "manifest_sha256": build_studienbuch.sha256(out_dir / build_studienbuch.RECORD)})
                if name == "canonical_book_build" else "",
                "name": name,
                "command": cmd,
                "exit_code": run_quality_gates.EXIT_PASS,
                "status": "PASS",
                "duration_s": 0.0,
            }

        from tests.release_fixture import Fixture
        fixture = Fixture()
        self.addCleanup(fixture.close)
        with patch.object(run_quality_gates, "ROOT", fixture.root), patch.object(
            run_quality_gates, "_run_step", side_effect=fake_run_step
        ):
            res = run_quality_gates.run_publication_gate(toolchain)
        self.assertEqual(set(res["pdf_sha256"]), set(build_studienbuch.ALL_PDFS))
        self.assertEqual(sum("scripts/build_studienbuch.py" in cmd for cmd in recorded_cmds), 1)
        self.assertEqual(res["exit_code"], run_quality_gates.EXIT_PASS)
        docker_render_cmds = [
            c
            for c in recorded_cmds
            if c[0] == "/usr/bin/docker" and "scripts/render_pdf_pages.py" in c
        ]
        self.assertEqual(len(docker_render_cmds), 4)
        for cmd in docker_render_cmds:
            self.assertIn("--pymupdf", cmd)
            self.assertNotIn("--docker-pymupdf", cmd)
            if any(arg.endswith("ARGESIM_SOLVER_STUDY.pdf") for arg in cmd):
                self.assertNotIn("--allow-even-blank-pages", cmd)
            else:
                self.assertIn("--allow-even-blank-pages", cmd)

    def test_pr99_2_run_step_preserves_env_blocker_exit_2(self) -> None:
        blocked = run_quality_gates._run_step(
            "env_probe",
            [sys.executable, "-c", "import sys; sys.exit(2)"],
            preserve_env_blocker=True,
        )
        self.assertEqual(blocked["exit_code"], run_quality_gates.EXIT_ENV_BLOCKER)
        self.assertEqual(blocked["status"], "ENV_BLOCKER")

        normal = run_quality_gates._run_step(
            "fail_probe",
            [sys.executable, "-c", "import sys; sys.exit(2)"],
            preserve_env_blocker=False,
        )
        self.assertEqual(normal["exit_code"], run_quality_gates.EXIT_FAIL)
        self.assertEqual(normal["status"], "FAIL")

    def test_pr99_3_scientific_gate_preflight_requires_all_sciml_packages(self) -> None:
        toolchain = {
            "python": sys.executable,
            "sciml_python": "/opt/sciml/python",
            "sciml_has_torch": True,
            "sciml_missing_packages": ["neuralop"],
        }
        res = run_quality_gates.run_scientific_gate(toolchain)
        self.assertEqual(res["exit_code"], run_quality_gates.EXIT_ENV_BLOCKER)
        self.assertEqual(res["status"], "ENV_BLOCKER")
        self.assertIn("neuralop", res["steps"][0]["note"])

    def test_pr99_4_render_pdf_pages_ignores_stale_pngs_in_reused_out_dir(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-stale-png-") as tmp:
            tmp_path = Path(tmp)
            pdf_path = tmp_path / "sample.pdf"
            pdf_path.write_bytes(b"%PDF-1.4\n")
            out_dir = tmp_path / "rendered"
            out_dir.mkdir()
            stale_png = out_dir / "page-99.png"
            stale_png.write_bytes(_make_minimal_png(12, 12, border_dark=True))

            def fake_which(name: str) -> str | None:
                return f"/usr/bin/{name}" if name in {"pdftoppm", "pdftotext"} else None

            def fake_run(cmd, **kwargs):
                if cmd[0].endswith("pdftotext"):
                    return SimpleNamespace(returncode=0, stdout="Uebersicht \u00e4\u00f6\u00fc\u00df", stderr="")
                if cmd[0].endswith("pdftoppm"):
                    prefix = Path(cmd[-1])
                    Path(f"{prefix}-01.png").write_bytes(
                        _make_minimal_png(12, 12, border_dark=False)
                    )
                    return SimpleNamespace(returncode=0, stdout="", stderr="")
                raise AssertionError(f"Unexpected command: {cmd}")

            with (
                patch.object(render_pdf_pages.shutil, "which", side_effect=fake_which),
                patch.object(render_pdf_pages.subprocess, "run", side_effect=fake_run),
            ):
                code, report = render_pdf_pages.render_and_check(
                    pdf_path, out_dir=out_dir, pages="1"
                )
            self.assertEqual(code, 0, report)
            self.assertEqual(report["pages_rendered"], 1)
            self.assertFalse(stale_png.exists())
            self.assertTrue((out_dir / "page-01.png").is_file())

    def test_pr99_5_numerical_gate_runs_test_dae_with_dae_python(self) -> None:
        toolchain = {
            "python": sys.executable,
            "dae_python": "/opt/dae/bin/python",
            "dae_has_casadi": True,
            "gxx": "g++",
        }
        recorded: dict[str, list[str] | None] = {}

        def fake_run_step(name: str, cmd: list[str] | None, **kwargs):
            recorded[name] = cmd
            return {
                "name": name,
                "command": cmd,
                "exit_code": run_quality_gates.EXIT_PASS,
                "status": "PASS",
                "duration_s": 0.0,
            }

        with patch.object(run_quality_gates, "_run_step", side_effect=fake_run_step):
            res = run_quality_gates.run_numerical_gate(toolchain)
        self.assertEqual(res["exit_code"], run_quality_gates.EXIT_PASS)
        self.assertIn("dae_casadi_unittest", recorded)
        self.assertEqual(
            recorded["dae_casadi_unittest"],
            ["/opt/dae/bin/python", "-m", "unittest", "tests.test_dae"],
        )
        self.assertNotIn("tests.test_dae", recorded["numerical_verification_unittest"] or [])

    def test_pr99_6_sync_legacy_lab_manifest_rejects_unrelated_source_changes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-sync-scope-") as tmp:
            root = Path(tmp)
            docs_dir = root / "docs"
            docs_dir.mkdir(parents=True)
            book_file = root / "book" / "canonical" / "band1" / "ch01.tex"
            book_file.parent.mkdir(parents=True)
            book_file.write_text("% initial\n", encoding="ascii")

            solvers_dir = root / "argesim_benchmarks" / "solvers"
            solvers_dir.mkdir(parents=True)
            for name in sync_legacy_lab_manifest.SOLVER_FILES:
                (solvers_dir / name).write_text("# solver\n", encoding="ascii")

            outputs_sha = {}
            for name in (*build_studienbuch.ALL_PDFS, build_studienbuch.OPERATOR_LAB, build_studienbuch.LAB):
                p = docs_dir / name
                p.write_bytes(b"payload-" + name.encode("ascii"))
                outputs_sha[name] = build_studienbuch.sha256(p)

            record = {
                "edition": "v10.0",
                "sources_sha256": "0" * 64,
                "outputs_sha256": outputs_sha,
            }
            (docs_dir / build_studienbuch.RECORD).write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8"
            )

            subprocess.run(["git", "init", "--quiet"], cwd=root, check=True)
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Test",
                    "-c",
                    "user.email=test@example.invalid",
                    "-c",
                    "commit.gpgsign=false",
                    "commit",
                    "-qm",
                    "baseline",
                ],
                cwd=root,
                check=True,
            )

            sync_legacy_lab_manifest.validate_sync_scope(docs_dir=docs_dir, root=root)

            # Allowed solver-only change passes scope check
            (solvers_dir / "_polynomial.py").write_text("# updated solver\n", encoding="ascii")
            sync_legacy_lab_manifest.validate_sync_scope(docs_dir=docs_dir, root=root)

            # Unrelated textbook change must be rejected
            book_file.write_text("% modified chapter\n", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "unrelated textbook/publication changes"):
                sync_legacy_lab_manifest.validate_sync_scope(docs_dir=docs_dir, root=root)

            # Revert textbook change, corrupt PDF -> rejected
            book_file.write_text("% initial\n", encoding="ascii")
            (docs_dir / build_studienbuch.BAND1_PDF).write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "differs from ARGESIM_Buchstand.json"):
                sync_legacy_lab_manifest.validate_sync_scope(docs_dir=docs_dir, root=root)

    def test_pr104_2_canonical_source_files_includes_rendered_figures(self) -> None:
        rels = {
            p.relative_to(ROOT).as_posix()
            for p in build_studienbuch.canonical_source_files()
        }
        self.assertTrue(any(r.startswith("book/figures/") and r.endswith(".pdf") for r in rels))
        self.assertTrue(any(r.startswith("book/figures/") and r.endswith(".svg") for r in rels))

    def test_canonical_source_files_covers_packaging_and_verification_inputs(self) -> None:
        rels = {
            p.relative_to(ROOT).as_posix()
            for p in build_studienbuch.canonical_source_files()
        }
        for required in (
            "scripts/build_studienbuch.py",
            "scripts/build_studienbuch_kompakt.py",
            "docs/evidence/cp2-operators.json",
            "docs/lehrbuch/studienbuch/material/qss-extension.csv",
            "docs/lehrbuch/gesamtausgabe/pakete/Feldpakete.json",
            "docs/lehrbuch/gesamtausgabe/pakete/CP2_Operatorfelder.zip.001",
            "docs/lehrbuch/gesamtausgabe/daten/qss-extension.csv",
            "docs/lehrbuch/gesamtausgabe/kapitel/16.md",
            "docs/lehrbuch/gesamtausgabe/lehrbuch_numerische_simulation.md",
            "argesim_benchmarks/kernels/Makefile",
            "argesim_benchmarks/models/c10_validation.md",
            "tests/test_qss_calendar_regressions.py",
        ):
            self.assertIn(required, rels)
        self.assertNotIn("docs/lehrbuch/gesamtausgabe/pakete/Laborquellen.zip", rels)

    def test_pr104_1_operator_lab_zip_includes_cp2_field_archives(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-oplab-") as tmp:
            zip_path = Path(tmp) / "op.zip"
            build_studienbuch.operator_lab(zip_path)
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("docs/lehrbuch/gesamtausgabe/pakete/Feldpakete.json", names)
                self.assertIn(
                    "docs/lehrbuch/gesamtausgabe/pakete/CP2_Operatorfelder.zip.001",
                    names,
                )
                index = json.loads(
                    zf.read("docs/lehrbuch/gesamtausgabe/pakete/Feldpakete.json").decode("utf-8")
                )
                self.assertIn("CP2_Operatorfelder.zip", index)

    @unittest.skipUnless(
        importlib.util.find_spec("numpy") is not None
        and importlib.util.find_spec("scipy") is not None,
        "requires numpy and scipy",
    )
    def test_pr101_1_c18_loads_default_traces_from_results_daten(self) -> None:
        import runpy

        from argesim_benchmarks.models.c18_nonlinear_identification import (
            C18_SYNTHETIC_CSV_SHA256,
        )

        mod = runpy.run_path(
            str(ROOT / "labs" / "fno_benchmarks" / "experiments" / "c18.py")
        )
        load_sequences = mod["load_sequences"]
        train, test, prov = load_sequences(None, None)
        self.assertEqual(prov, {
            "kind": "synthetic",
            "generator": "C18-SYNTHETIC-v1",
            "csv_sha256": C18_SYNTHETIC_CSV_SHA256,
        })
        for times, thickening, force in (train, test):
            self.assertEqual((len(times), len(thickening), len(force)), (2000, 2000, 2000))
            self.assertEqual(times[0], 0.0)
            self.assertAlmostEqual(times[1] - times[0], 0.01)
            self.assertAlmostEqual(times[-1], 19.99)
        self.assertFalse((train[1] == test[1]).all())
        self.assertFalse((train[2] == test[2]).all())

        with tempfile.TemporaryDirectory() as tmp:
            train_path = Path(tmp) / "train.csv"
            test_path = Path(tmp) / "test.csv"
            indices = range(mod["WINDOW"])
            for path, offset in ((train_path, 1), (test_path, 3)):
                rows = (f"{i / 100:.2f},{i + offset},{2 * i + offset}\n" for i in indices)
                path.write_bytes(("time_s,thickening,force\n" + "".join(rows)).encode("ascii"))

            train, test, prov = load_sequences(train_path, test_path)
            for (times, thickening, force), offset in ((train, 1), (test, 3)):
                self.assertEqual(tuple(times), tuple(i / 100 for i in indices))
                self.assertEqual(tuple(thickening), tuple(i + offset for i in indices))
                self.assertEqual(tuple(force), tuple(2 * i + offset for i in indices))
            self.assertEqual(prov, {
                "kind": "external_unverified",
                "training_sha256": hashlib.sha256(train_path.read_bytes()).hexdigest(),
                "validation_sha256": hashlib.sha256(test_path.read_bytes()).hexdigest(),
            })
            self.assertNotEqual(prov["training_sha256"], prov["validation_sha256"])

            for pair in ((train_path, None), (None, test_path)):
                with self.assertRaisesRegex(ValueError, "requires both external recordings"):
                    load_sequences(*pair)
            with self.assertRaisesRegex(ValueError, "requires independent training and validation"):
                load_sequences(train_path, train_path)
            # Different file bytes must not conceal a repeated recording.
            test_path.write_bytes(train_path.read_bytes().replace(b"\n", b"\r\n"))
            with self.assertRaisesRegex(ValueError, "requires independent training and validation"):
                load_sequences(train_path, test_path)

    def test_no_straight_double_quote_inside_texttt(self) -> None:
        """Prevent ngerman babel active-quote ligatures inside \\texttt{...}."""
        tex_paths = sorted((ROOT / "book" / "canonical").rglob("*.tex")) + sorted(
            (ROOT / "book" / "masters").rglob("*.tex")
        )
        self.assertGreater(len(tex_paths), 0)
        violations: list[str] = []
        prefix = "\\texttt{"
        for path in tex_paths:
            text = path.read_text(encoding="utf-8")
            idx = 0
            length = len(text)
            while True:
                start = text.find(prefix, idx)
                if start == -1:
                    break
                pos = start + len(prefix)
                depth = 1
                has_unescaped_quote = False
                while pos < length and depth > 0:
                    ch = text[pos]
                    if ch == "\\":
                        pos += 2
                        continue
                    if ch == '"':
                        has_unescaped_quote = True
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                    pos += 1
                if has_unescaped_quote:
                    lineno = text[:start].count("\n") + 1
                    snippet = text[start:pos]
                    violations.append(f"{path.relative_to(ROOT)}:{lineno}: {snippet}")
                idx = pos
        self.assertEqual(violations, [], msg="Unescaped '\"' inside \\texttt{...}: " + "; ".join(violations))

    def test_all_canonical_cross_references_resolve(self) -> None:
        """Verify all book cross-reference macros resolve to defined canonical labels."""
        tex_paths = sorted((ROOT / "book" / "canonical").rglob("*.tex"))
        self.assertGreater(len(tex_paths), 0)

        labels: set[str] = set()
        label_re = re.compile(r"\\label\{([^}]+)\}")
        for path in tex_paths:
            text = path.read_text(encoding="ascii")
            labels.update(label_re.findall(text))
            idx = 0
            marker = "\\bookfigure"
            length = len(text)
            while True:
                pos = text.find(marker, idx)
                if pos == -1:
                    break
                cur = pos + len(marker)
                while cur < length and text[cur].isspace():
                    cur += 1
                if cur < length and text[cur] == "[":
                    end_opt = text.find("]", cur)
                    if end_opt != -1:
                        cur = end_opt + 1
                args: list[str] = []
                for _ in range(3):
                    while cur < length and text[cur].isspace():
                        cur += 1
                    if cur >= length or text[cur] != "{":
                        break
                    depth = 0
                    start = cur + 1
                    while cur < length:
                        ch = text[cur]
                        if ch == "\\":
                            cur += 2
                            continue
                        if ch == "{":
                            depth += 1
                        elif ch == "}":
                            depth -= 1
                            if depth == 0:
                                args.append(text[start:cur])
                                cur += 1
                                break
                        cur += 1
                if len(args) == 3 and args[2].strip():
                    labels.add(args[2].strip())
                idx = cur

        ref_macros = (
            "glref",
            "abbref",
            "tabref",
            "kapref",
            "abschnref",
            "defref",
            "satzref",
            "bspref",
            "algref",
            "aufgref",
        )
        ref_re = re.compile(r"\\(" + "|".join(ref_macros) + r")\{([^}]+)\}")
        unresolved: list[str] = []
        for path in tex_paths:
            rel = path.relative_to(ROOT).as_posix()
            for lineno, line in enumerate(path.read_text(encoding="ascii").splitlines(), 1):
                if line.lstrip().startswith("%"):
                    continue
                for match in ref_re.finditer(line):
                    macro, target = match.group(1), match.group(2).strip()
                    if target.startswith("#"):
                        continue
                    if target not in labels:
                        unresolved.append(f"{rel}:{lineno}: \\{macro}{{{target}}}")
        self.assertEqual(unresolved, [], msg="Unresolved cross-references: " + "; ".join(unresolved))


if __name__ == "__main__":
    unittest.main()
