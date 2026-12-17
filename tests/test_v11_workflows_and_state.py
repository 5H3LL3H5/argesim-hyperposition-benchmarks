"""Tests for ARGESIM v11.0 review workflows W01-W10, schemas, and didactic gates."""

from __future__ import annotations

import contextlib
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests.test_resource_controller import _make_sample  # noqa: E402
from tools.review_workflows import (  # noqa: E402
    common,
    resource_controller,
    run_didactic_gates,
    w01_full_chapter_audit,
    w02_leitbeispiel_continuity,
    w03_mathematical_reconstruction,
    w04_algorithm_reconstruction,
    w05_figure_audit,
    w06_laboratory_audit,
    w07_review_fix_reverify,
    w08_pdf_page_audit,
    w09_incremental_main_review,
    w09_main_delta_review,
    w10_final_release_acceptance,
)


@contextlib.contextmanager
def _w04_fixture_admission(mem_available_gib: float = 4.0) -> Iterator[None]:
    # Keep parser fixtures independent of the host and its persisted admission state.
    controller = resource_controller.AdmissionController(
        sampler=lambda: _make_sample(
            mem_available_gib=mem_available_gib, mem_free_gib=mem_available_gib / 2
        )
    )
    with mock.patch.object(common, "get_admission_controller", return_value=controller):
        yield


def _sample_finding(
    *,
    finding_id: str = "F-V11-001",
    reviewer_id: str = "Reviewer A",
    severity: str = "P1",
    status: str = "discovered",
    fixing_commit: str | None = "",
    verification_commit: str | None = "",
    evidence: str = "ch05_ode_explizit.tex:511 claims exact energy conservation.",
) -> dict[str, Any]:
    return {
        "finding_id": finding_id,
        "reviewer_id": reviewer_id,
        "reviewer_role": "Mathematical Rigor",
        "reviewer_model": "claude-opus-5-5-high",
        "reviewed_commit": "97a2016",
        "volume": "band1",
        "chapter_id": "I.5",
        "section_id": "sec:I_5_symplektisch",
        "pdf_page": 72,
        "source_path": "book/canonical/band1/ch05_ode_explizit.tex",
        "source_line_start": 511,
        "source_line_end": 515,
        "category": "mathematical_rigor",
        "severity": severity,
        "problem": "Symplectic integrator described as conserving exact Hamiltonian.",
        "evidence": evidence,
        "impact_on_learning": "Students conflate exact energy conservation with modified Hamiltonian.",
        "proposed_correction": "State bounded oscillatory error via modified Hamiltonian.",
        "acceptance_criteria": "Text distinguishes exact energy vs bounded oscillation.",
        "verification_method": "Reviewer A re-reads ch05:511 and checks numerical table.",
        "status": status,
        "fixing_commit": fixing_commit,
        "verification_commit": verification_commit,
    }


def _sample_coverage(
    *,
    section_id: str = "sec:I_5_1",
    dimension: str = "1. Is the underlying problem understandable?",
    review_status: str = "pass",
    finding_ids: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "section_id": section_id,
        "source_path": "book/canonical/band1/ch05_ode_explizit.tex",
        "source_revision": "97a2016",
        "pdf_edition": "band1",
        "pdf_page": 64,
        "reviewer_id": "Reviewer B",
        "dimension": dimension,
        "concrete_evidence": "Verified derivation and hand calculation in lines 10-80.",
        "finding_ids": finding_ids if finding_ids is not None else [],
        "review_status": review_status,
    }


def _sample_figure(figure_id: str = "fig_I_05b_euler_phase_energy") -> dict[str, Any]:
    return {
        "figure_id": figure_id,
        "figure_type": "Geometrical mathematical constructions",
        "concept": "Euler phase-space energy growth vs symplectic oscillation",
        "didactic_purpose": "Visualize phase-space spiral vs bounded symplectic orbit.",
        "source_code": "book/figures/band1/generate_band1_figures.py",
        "data_provenance": "docs/quality/grand_revision/traceability/manifests/m5_fig_band1.json",
        "related_equation": "eq:I_5_euler_energie",
        "related_example": "LB-01",
        "book_location": "Band I, Ch. I.5, sec:I_5_grundidee",
        "author": "Visual Engineering Team",
        "independent_reviewer": "Reviewer G",
        "verification_result": "pass",
    }


def _sample_leitbeispiel(example_id: str = "LB-05") -> dict[str, Any]:
    return {
        "example_id": example_id,
        "physical_description": "Overhead gantry crane with suspended payload (C13).",
        "system_diagram": "fig_I_08_crane_freebody",
        "parameters": {"m_c": 1000.0, "m_l": 100.0, "r": 5.0, "g": 9.81},
        "units": {"x_c": "m", "alpha": "rad", "F_c": "N", "t": "s"},
        "coordinate_conventions": "x_c horizontal trolley rightwards, alpha counter-clockwise.",
        "state_variables": ["x_c", "v_c", "alpha", "omega"],
        "mathematical_equations": ["eq:I_2_crane_lagrange", "eq:III_11_c13_cont"],
        "initial_conditions": {"x_c": 0.0, "v_c": 0.0, "alpha": 0.0, "omega": 0.0},
        "boundary_conditions": "None (lumped ODE / index-3 DAE formulation).",
        "analytical_references": ["Linearized eigenfrequency sqrt(g/r * (1 + m_l/m_c))"],
        "solver_interfaces": ["argesim_benchmarks/models/c13_crane.py"],
        "verification_criteria": ["Force pulse integral conservation", "Pendulum energy check"],
        "relevant_experiments": ["C13 sampled control", "Offset-free MPC disturbance study"],
        "book_section_references": ["I.2", "I.4", "I.8", "I.9", "II.1", "III.11"],
    }


W10_OUTPUT_NAMES = (
    "ARGESIM_Band_I_Grundlagen.pdf",
    "ARGESIM_Band_II_Solvertechnik.pdf",
    "ARGESIM_Band_III_Anwendungen.pdf",
    "ARGESIM_SOLVER_STUDY.pdf",
    "ARGESIM_Bachelor_Rechenlabor.zip",
    "ARGESIM_Operatoren_Vergleichsstudie.zip",
)


def _write_w10_buchstand_fixture(root: Path, *extra_names: str) -> dict[str, str]:
    docs = root / "docs"
    docs.mkdir(parents=True)
    outputs = {}
    for name in (*W10_OUTPUT_NAMES, *extra_names):
        content = f"Fixture artifact: {name}\n".encode("ascii")
        (docs / name).write_bytes(content)
        outputs[name] = hashlib.sha256(content).hexdigest()
    common.write_json_ascii(docs / "ARGESIM_Buchstand.json", {"outputs_sha256": outputs})
    return outputs


def _write_minimal_pdf(
    path: Path, page_count: int = 2, *, tag: str = "", changed_page: int | None = None
) -> None:
    """Write a minimal valid multi-page PDF readable by pdfinfo and pymupdf."""
    objects: list[bytes] = []
    kids = " ".join(f"{3 + i} 0 R" for i in range(page_count))
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(
        f"<< /Type /Pages /Kids [{kids}] /Count {page_count} >>".encode("ascii")
    )
    for idx in range(page_count):
        note = f" % {tag}-p{idx + 1}" if tag else ""
        width = 250 if changed_page == idx + 1 else 200
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} 200] >>{note}".encode(
                "ascii"
            )
        )
    buf = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj_id, body in enumerate(objects, start=1):
        offsets.append(len(buf))
        buf.extend(f"{obj_id} 0 obj\n".encode("ascii"))
        buf.extend(body)
        buf.extend(b"\nendobj\n")
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(buf))


def _render_w08_fixture(pdf_path: Path, directory: Path, dpi: int = 96) -> None:
    renderer = shutil.which("pdftoppm")
    assert renderer is not None, "W08 acceptance tests require pdftoppm"
    directory.mkdir(parents=True, exist_ok=True)
    for path in directory.glob("page-*.png"):
        path.unlink()
    subprocess.run(
        [renderer, "-png", "-r", str(dpi), str(pdf_path), str(directory / "page")],
        capture_output=True, check=True, timeout=30,
    )


def _run_w08_fixture_command(cmd: list[str], **kwargs: Any) -> dict[str, Any]:
    # Real pdftoppm on tiny fixtures; isolate scheduler/host admission state.
    proc = subprocess.run(
        cmd, cwd=kwargs["cwd"], timeout=kwargs["timeout_s"],
        capture_output=True, text=True, check=False,
    )
    return {"returncode": proc.returncode, "stderr": proc.stderr}


def _build_complete_w08_matrix(
    pdf_dir: Path,
    *,
    render_dir: Path | None = None,
) -> dict[str, Any]:
    editions: dict[str, Any] = {}
    for edition, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
        pdf_path = pdf_dir / Path(rel_pdf).name
        pdf_sha = common.sha256_file(pdf_path)
        page_count = w08_pdf_page_audit._count_pdf_pages_fast(pdf_path)
        assert page_count is not None and page_count >= 1
        pngs = w08_pdf_page_audit._scan_edition_pngs(render_dir, edition)
        pages = []
        for pnum in range(1, page_count + 1):
            if pnum in pngs:
                rsha = common.sha256_file(pngs[pnum])
            else:
                rsha = hashlib.sha256(f"{edition}:{pnum}:{pdf_sha}".encode("ascii")).hexdigest()
            pages.append(
                {
                    "edition": edition,
                    "page_number": pnum,
                    "pdf_sha256": pdf_sha,
                    "rendered_page_sha256": rsha,
                    "inspection_mode": "direct_page_image",
                    "reviewer_id": "reviewer_g_visual",
                    "reviewer_model": "claude-opus-5-5-high",
                    "review_status": "verified",
                    "findings": [],
                    "verification_evidence": f"Inspected {edition} page {pnum} PNG directly.",
                }
            )
        editions[edition] = {
            "edition": edition,
            "pdf_filename": pdf_path.name,
            "pdf_path": rel_pdf,
            "pdf_sha256": pdf_sha,
            "page_count": page_count,
            "pages": pages,
        }
    return {"schema_version": "1.0", "workflow": "W08", "editions": editions}


class TestSchemasAndLifecycle(unittest.TestCase):
    def test_23_field_finding_validation_and_negative_cases(self) -> None:
        valid = _sample_finding()
        self.assertEqual(len(common.FINDING_REQUIRED_FIELDS), 23)
        self.assertEqual(common.validate_finding(valid), [])

        # Missing field rejected
        missing = dict(valid)
        del missing["acceptance_criteria"]
        errs = common.validate_finding(missing)
        self.assertTrue(any("acceptance_criteria" in e for e in errs))

        # Invalid status rejected
        bad_status = _sample_finding(status="closed_silently")
        self.assertTrue(common.validate_finding(bad_status))

        # Verified without fixing_commit / verification_commit rejected
        bad_verified = _sample_finding(status="verified", fixing_commit="", verification_commit="")
        ver_errs = common.validate_finding(bad_verified)
        self.assertGreaterEqual(len(ver_errs), 2)

        # Direct fixed -> verified transition forbidden (fixed != verified)
        fixed_finding = _sample_finding(status="fixed", fixing_commit="abcdef1")
        trans_errs = common.validate_finding_transition(
            fixed_finding,
            "verified",
            fixing_commit="abcdef1",
            verification_commit="1234567",
            verifier_id="Reviewer A",
            fixer_id="Author I",
        )
        self.assertTrue(any("fixed != verified" in e for e in trans_errs))

        # Valid awaiting_verification -> verified requires distinct verifier + commits
        awaiting = _sample_finding(
            status="awaiting_verification", fixing_commit="abcdef1"
        )
        self_ver_errs = common.validate_finding_transition(
            awaiting,
            "verified",
            fixing_commit="abcdef1",
            verification_commit="1234567",
            verifier_id="Author I",
            fixer_id="Author I",
        )
        self.assertTrue(any("must differ" in e for e in self_ver_errs))

        ok_errs = common.validate_finding_transition(
            awaiting,
            "verified",
            fixing_commit="abcdef1",
            verification_commit="1234567",
            verifier_id="Reviewer A",
            fixer_id="Author I",
        )
        self.assertEqual(ok_errs, [])

    def test_deduplicate_findings_preserves_all_evidence(self) -> None:
        f1 = _sample_finding(
            finding_id="F-A-01",
            reviewer_id="Reviewer A",
            severity="P2",
            evidence="Proof step misses modified Hamiltonian term.",
        )
        f2 = _sample_finding(
            finding_id="F-B-02",
            reviewer_id="Reviewer B",
            severity="P1",
            evidence="Students misread line 511 as exact energy conservation.",
        )
        deduped, stats = common.deduplicate_findings([f1, f2])
        self.assertEqual(stats["input_count"], 2)
        self.assertEqual(stats["output_count"], 1)
        self.assertEqual(stats["duplicates_collapsed"], 1)
        merged = deduped[0]
        self.assertEqual(merged["severity"], "P1")
        self.assertIn("Proof step misses", merged["evidence"])
        self.assertIn("Students misread", merged["evidence"])
        self.assertEqual(merged["merged_finding_ids"], ["F-B-02", "F-A-01"])

    def test_coverage_figure_and_leitbeispiel_schemas(self) -> None:
        # 10-field coverage + 15-criterion sufficiency
        self.assertEqual(len(common.COVERAGE_REQUIRED_FIELDS), 10)
        self.assertEqual(len(common.DIDACTIC_SUFFICIENCY_CRITERIA), 15)
        records = [
            _sample_coverage(section_id=f"sec:I_5_{i}", dimension=crit)
            for i, crit in enumerate(common.DIDACTIC_SUFFICIENCY_CRITERIA, start=1)
        ]
        self.assertEqual(common.validate_coverage_sufficiency(records), [])

        bad_cov = _sample_coverage(review_status="finding", finding_ids=[])
        self.assertTrue(common.validate_coverage_record(bad_cov))

        # 12-field figure registry
        self.assertEqual(len(common.FIGURE_REQUIRED_FIELDS), 12)
        fig = _sample_figure()
        self.assertEqual(common.validate_figure_record(fig), [])
        bad_fig = dict(fig)
        bad_fig["figure_type"] = "Pretty chart"
        self.assertTrue(common.validate_figure_record(bad_fig))

        # 15-field Leitbeispiel spec
        self.assertEqual(len(common.LEITBEISPIEL_REQUIRED_FIELDS), 15)
        lb = _sample_leitbeispiel("LB-05")
        self.assertEqual(common.validate_leitbeispiel_spec(lb), [])
        bad_lb = dict(lb)
        bad_lb["example_id"] = "LB-99"
        self.assertTrue(common.validate_leitbeispiel_spec(bad_lb))


class TestWorkflowsW01ToW10(unittest.TestCase):
    def test_w01_discovers_34_chapters_and_appe_alignment(self) -> None:
        report = w01_full_chapter_audit.run_w01(root=ROOT, dry_run=True)
        self.assertEqual(report["status"], "pass", report)
        self.assertEqual(report["discovery"]["chapter_count"], 34)
        self.assertEqual(report["discovery"]["frontmatter_count"], 3)
        self.assertEqual(report["discovery"]["appendix_count"], 12)
        self.assertTrue(report["exercise_alignment"]["aligned"])
        self.assertEqual(report["exercise_alignment"]["total_chapter_exercises"], 143)
        self.assertEqual(report["exercise_alignment"]["covered_in_appE"], 143)
        self.assertTrue(report["citation_integrity"]["integrity_ok"])

        with tempfile.TemporaryDirectory(prefix="argesim-w01-") as tmp:
            bad_json = Path(tmp) / "empty_findings.json"
            bad_json.write_text(json.dumps({"findings": []}), encoding="ascii")
            bad_report = w01_full_chapter_audit.run_w01(
                root=ROOT, finding_files=[bad_json], dry_run=True
            )
            self.assertEqual(bad_report["status"], "fail")
            self.assertGreater(bad_report["findings_validation"]["error_count"], 0)

    def test_w02_detects_lb05_continuity_gaps_in_main(self) -> None:
        # 1) Synthetic fixture tree in TMPDIR verifies W02 flags missing/weak chapters
        with tempfile.TemporaryDirectory(prefix="argesim-w02-gap-") as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(ROOT / "book" / "canonical", tmp_root / "book" / "canonical")
            ch02 = tmp_root / "book" / "canonical" / "band1" / "ch02_phaenomene_zu_modellen.tex"
            ch02.write_text("\\chapter{Dummy}\n\\label{ch:I_2}\nNo crane content.\n", encoding="ascii")
            ch08 = tmp_root / "book" / "canonical" / "band1" / "ch08_dae_zwangsbedingungen.tex"
            ch08.write_text(
                "\\chapter{DAE}\n\\label{ch:I_8}\nBrief mention of Portalkran.\n",
                encoding="ascii",
            )
            for git_cmd in (
                ["git", "init"],
                ["git", "config", "user.email", "test@example.com"],
                ["git", "config", "user.name", "Test"],
                ["git", "add", "book"],
                ["git", "commit", "-m", "fixture"],
            ):
                subprocess.run(git_cmd, cwd=tmp_root, check=True, capture_output=True)
            syn_report = w02_leitbeispiel_continuity.run_w02(
                root=tmp_root,
                specs_dir=ROOT / "docs" / "quality" / "didactic_excellence" / "leitbeispiele",
                dry_run=True,
            )
            self.assertEqual(syn_report["status"], "gap_detected")
            syn_lb05 = syn_report["continuity_matrix"]["LB-05"]
            self.assertIn("I.2", syn_lb05["missing_or_weak_chapters"])
            self.assertIn("I.8", syn_lb05["missing_or_weak_chapters"])
            self.assertFalse(
                syn_lb05["prose_continuity_by_band"]["band1"]["I.8"]["substantive_prose"]
            )

        # 2) Live ROOT verifies LB-05 and all LB-01..LB-09 pass W02 continuity
        report = w02_leitbeispiel_continuity.run_w02(root=ROOT, dry_run=True)
        self.assertEqual(report["total_threads"], 9)
        self.assertEqual(report["complete_threads"], 9)
        self.assertEqual(report["status"], "pass")
        lb05 = report["continuity_matrix"]["LB-05"]
        self.assertEqual(lb05["missing_or_weak_chapters"], [])
        self.assertTrue(lb05["continuity_complete"])
        for band_key, expected_ids in (
            ("band1", ("I.2", "I.4", "I.8", "I.9")),
            ("band2", ("II.1", "II.4", "II.5", "II.7")),
            ("band3", ("III.10", "III.11", "III.12")),
        ):
            for cid in expected_ids:
                self.assertTrue(
                    lb05["prose_continuity_by_band"][band_key][cid]["substantive_prose"],
                    f"Expected substantive LB-05 coverage in {band_key} {cid}",
                )

    def test_m9_learning_maps_embedded_and_findings_tracked(self) -> None:
        canonical_tex = "\n".join(
            p.read_text(encoding="ascii")
            for p in sorted((ROOT / "book" / "canonical").rglob("*.tex"))
        )
        for idx in range(1, 10):
            fig_id = f"fig_LB_0{idx}_map"
            pdf_path = ROOT / "book" / "figures" / "common" / f"{fig_id}.pdf"
            self.assertTrue(pdf_path.is_file(), f"Missing map PDF: {pdf_path}")
            pattern = re.compile(
                rf"\\(?:bookfigure(?:\[[^\]]*\])?|includegraphics(?:\[[^\]]*\])?)\{{[^}}]*{fig_id}(?:\.pdf)?\}}"
            )
            self.assertRegex(
                canonical_tex,
                pattern,
                f"Learning map {fig_id} is not embedded in book/canonical/*.tex",
            )

        reg = json.loads(
            (
                ROOT
                / "docs"
                / "quality"
                / "didactic_excellence"
                / "figure_audit"
                / "learning_maps_registry.json"
            ).read_text(encoding="ascii")
        )
        self.assertEqual(len(reg["figures"]), 9)
        for item in reg["figures"]:
            self.assertIn(".tex", item["book_location"])

        db = json.loads(
            (
                ROOT
                / "docs"
                / "quality"
                / "didactic_excellence"
                / "findings"
                / "findings_db_v11.json"
            ).read_text(encoding="ascii")
        )
        by_id = {f["finding_id"]: f for f in db["findings"]}
        for num in range(8, 20):
            fid = f"M8-GESA-{num:03d}"
            self.assertIn(fid, by_id, f"Missing finding {fid}")
            entry = by_id[fid]
            self.assertIn(
                entry["status"],
                {"confirmed", "awaiting_verification", "verified"},
            )
            if entry["status"] in {"awaiting_verification", "verified"}:
                self.assertTrue(
                    entry.get("fixing_commit"),
                    f"{fid} transitioned without fixing_commit",
                )
        self.assertIn(by_id["M8-GESA-008"]["status"], {"awaiting_verification", "verified"})

        listing_re = re.compile(r"\\begin\{lstlisting\}.*?\\end\{lstlisting\}", re.DOTALL)
        md_bold_re = re.compile(r"(^|[\s(])\*\*[^\s*][^*]*?\*\*")
        md_hits: list[tuple[str, str]] = []
        for tex_path in sorted((ROOT / "book" / "canonical").rglob("*.tex")):
            stripped = listing_re.sub("", tex_path.read_text(encoding="ascii"))
            for line in stripped.splitlines():
                if line.lstrip().startswith("%"):
                    continue
                if md_bold_re.search(line):
                    md_hits.append((str(tex_path.relative_to(ROOT)), line.strip()[:80]))
        self.assertEqual(md_hits, [], f"Markdown bold artifacts in canonical TeX: {md_hits}")

    def test_w03_reconstruction_and_boost_ledger(self) -> None:
        head_sha = common.git_rev_parse(ROOT, "HEAD")
        ch05_scan = next(
            c for c in w03_mathematical_reconstruction.scan_theorems_and_proofs(ROOT)
            if c["chapter_id"] == "I.5"
        )
        with tempfile.TemporaryDirectory(prefix="argesim-w03-") as tmp:
            rdir = Path(tmp)
            rec = {
                "proof_id": "PROOF-01",
                "chapter_id": "I.5",
                "reviewer_id": "Reviewer A",
                "reviewer_model": "claude-opus-5-5-high",
                "premises_used": ["Taylor theorem with integral remainder"],
                "derived_steps": ["Local truncation error O(h^{p+1}) -> global O(h^p)"],
                "status": "disputed",
                "boost_escalated": True,
                "dispute_note": "Clarify Lipschitz constant uniformity.",
                "reviewed_commit": head_sha,
                "source_sha256": {ch05_scan["source_path"]: ch05_scan["source_sha256"]},
            }
            (rdir / "proof_01.json").write_text(json.dumps(rec), encoding="ascii")
            report = w03_mathematical_reconstruction.run_w03(
                root=ROOT, reconstructions_dir=rdir, dry_run=True
            )
            self.assertEqual(len(report["boost_escalation_ledger"]), 1)
            self.assertEqual(report["boost_escalation_ledger"][0]["proof_id"], "PROOF-01")
            self.assertEqual(report["validation_errors"], [])

            rec["source_sha256"][ch05_scan["source_path"]] = "0" * 64
            (rdir / "proof_01.json").write_text(json.dumps(rec), encoding="ascii")
            bad_report = w03_mathematical_reconstruction.run_w03(
                root=ROOT, reconstructions_dir=rdir, dry_run=True
            )
            self.assertEqual(bad_report["status"], "fail")
            self.assertEqual(bad_report["boost_escalation_ledger"], [])

    @_w04_fixture_admission(mem_available_gib=0.4)
    def test_w04_denied_admission_defers_before_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "out"
            with mock.patch.object(common, "discover_canonical_chapters") as discover:
                report = w04_algorithm_reconstruction.run_w04(root=root, bundle_out_dir=out)
            discover.assert_not_called()
            self.assertEqual(report["status"], "resource_deferred")
            self.assertFalse(report["admission"]["admitted"])
            self.assertEqual(report["generated_bundles"], [])
            self.assertFalse(out.exists())

    def test_w04_includes_referenced_local_math_without_copying_listings(self) -> None:
        w04 = w04_algorithm_reconstruction
        with tempfile.TemporaryDirectory(prefix="argesim-w04-equations-") as tmp:
            root = Path(tmp)
            ch = root / "chapter.tex"
            ch.write_text(
                r"""
\begin{algorithmus}
Use \glref{eq:delta}, \eqref{eq:weights}, \glref{eq:delta} and \eqref{eq:known}.
See also \glref{eq:comment}, \glref{eq:code} and \glref{eq:external}.
\end{algorithmus}
\begin{equation} a=0 \label{eq:unused}\end{equation}
\begin{definitionbox}
\begin{equation} b=1 \label{eq:known}\end{equation}
\end{definitionbox}
\begin{equation}
\begin{aligned} d &= b-a \end{aligned}
\label{eq:delta}
\end{equation}
\begin{align} w &= 1/2 \label{eq:weights}\end{align}
% \begin{equation} HIDDEN \label{eq:comment}\end{equation}
\begin{lstlisting}
\begin{equation} HIDDEN \label{eq:code}\end{equation}
from argesim_benchmarks.solvers import brentq
\end{lstlisting}
\input{other}
""",
                encoding="ascii",
            )
            (root / "other.tex").write_text(
                r"\begin{equation} HIDDEN \label{eq:external}\end{equation}", encoding="ascii"
            )
            result = w04.extract_blind_algorithm_bundle(ch, output_dir=root, root=root)
            directory = Path(result["bundle_dir"])
            text = (directory / "prerequisites.md").read_text(encoding="ascii")
            self.assertIn(r"\begin{aligned} d &= b-a \end{aligned}", text)
            for label in ("delta", "weights", "known"):
                self.assertEqual(text.count(r"\label{eq:" + label + "}"), 1)
            self.assertEqual(result["manifest"]["prerequisite_blocks_count"], 3)
            self.assertNotIn("unused", text)
            self.assertNotIn("HIDDEN", text)
            self.assertNotIn("brentq", text)
            self.assertEqual(w04.verify_blind_bundle_isolation(directory), [])

    def test_w04_ignores_literal_examples_and_commented_references(self) -> None:
        display = r"\begin{equation}HIDDEN\label{eq:only}\end{equation}"
        references = r"\begin{algorithmus}\eqref{eq:only}\end{algorithmus}"
        real = r"\begin{equation}1\%=0.01\label{eq:real}\end{equation}"
        for sample in (
            r"\begin{verbatim*}" + "\n" + display + "\n" + r"\end{verbatim*}",
            r"\verb|" + display + "|",
            r"\lstinline|" + display + "|",
            "x" + r"\\% " + display,
            "\\begin{verbatim}\nsample: \\end{verbatim}\n" + display + "\n\\end{verbatim}",
        ):
            with self.subTest(sample=sample):
                blocks = w04_algorithm_reconstruction._referenced_equations(
                    sample + "\n" + real, [references, r"\glref{eq:real}"], []
                )
                self.assertEqual(blocks, [real])
        for unused in (r"% \eqref{eq:only}", r"\verb|\glref{eq:only}|"):
            with self.subTest(unused=unused):
                blocks = w04_algorithm_reconstruction._referenced_equations(
                    display, [unused], []
                )
                self.assertEqual(blocks, [])

        for prefix in (r"\verb|x|", r"\lstinline!x!", r"\verb|%|"):
            with self.subTest(prefix=prefix):
                blocks = w04_algorithm_reconstruction._referenced_equations(
                    real, [prefix + r" \glref{eq:real}"], []
                )
                self.assertEqual(blocks, [real])

    def test_w04_selects_live_blocks_in_chapter_context(self) -> None:
        w04 = w04_algorithm_reconstruction
        fake = r"\begin{algorithmus}\eqref{eq:fake}\end{algorithmus}"
        real = r"\begin {algorithmus}READ\% \eqref {eq:real}\end {algorithmus}"
        displays = (
            r"\begin{equation}\label{eq:fake}HIDDEN\end{equation}" "\n"
            r"\begin {equation}\label {eq:real}a=1\%\end {equation}"
        )
        for first in (
            "% " + fake,
            r"\\" + "% " + fake,
            r"\verb|" + fake + "|",
            "\\begin {lstlisting}\n" + fake + "\n\\end{lstlisting}",
            "\\begin% example\n{verbatim}\n" + fake + "\n\\end{verbatim}",
            "% " + r"\begin{definitionbox}HIDDEN\end{definitionbox}",
            r"\lstinline|\begin{satzbox}HIDDEN\end{satzbox}|",
        ):
            with self.subTest(first=first), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                path = root / "chapter.tex"
                path.write_text("\n".join((first, real, displays)), encoding="ascii")
                row = w04.extract_blind_algorithm_bundle(path, output_dir=root, root=root)
                self.assertEqual(row["manifest"]["algorithm_blocks_count"], 1)
                folder = Path(row["bundle_dir"])
                spec = (folder / "algorithm_spec.md").read_text(encoding="ascii")
                prereq = (folder / "prerequisites.md").read_text(encoding="ascii")
                self.assertIn(real, spec)
                self.assertNotIn("HIDDEN", prereq)
                self.assertIn(r"a=1\%", prereq)
                self.assertEqual(row["manifest"]["prerequisite_blocks_count"], 1)

    def test_w04_masks_spaced_listing_and_checks_ambiguous_closure(self) -> None:
        w04 = w04_algorithm_reconstruction
        for end in (r"\end{lstlisting}", r"\end{lstlisting} is a token"):
            with self.subTest(end=end), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                path = root / "chapter.tex"
                tex = (
                    r"\begin{algorithmus}\eqref{eq:x}\end{algorithmus}" "\n"
                    r"\begin {lstlisting}" "\n"
                    r"\begin{equation}\label{eq:x}HIDDEN\end{equation}" "\n"
                )
                path.write_text(tex + end, encoding="ascii")
                if end.endswith("token"):
                    with self.assertRaises(ValueError):
                        w04.extract_blind_algorithm_bundle(path, output_dir=root, root=root)
                else:
                    record = w04.extract_blind_algorithm_bundle(path, output_dir=root, root=root)
                    self.assertEqual(record["manifest"]["prerequisite_blocks_count"], 0)

    def test_w04_forbids_typeset_paths_at_extraction_and_readback(self) -> None:
        w04 = w04_algorithm_reconstruction
        for token in (
            r"\texttt{argesim\_benchmarks/solvers/example.py}",
            r"argesim\textunderscore{}benchmarks.\allowbreak solvers",
            r"labs/\allowbreak sample/impl.py",
            r"labs/{sample}/\texttt{impl}.{c}pp",
            r"argesim\_benchmarks\slash{}sol\discretionary{}{}{}vers",
            r"labs/\hspace{0pt}sample/imp\-l.py",
        ):
            with self.subTest(token=token), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                tex = (
                    r"\begin{algorithmus}\eqref{eq:x}\end{algorithmus}"
                    r"\begin{equation}\label{eq:x}\text{" + token + r"}\end{equation}"
                )
                path = root / "chapter.tex"
                path.write_text(tex, encoding="ascii")
                with self.assertRaises(ValueError):
                    w04.extract_blind_algorithm_bundle(path, output_dir=root, root=root)
                self.assertFalse((root / "chapter" / "prerequisites.md").exists())
                bundle = root / "bundle"
                bundle.mkdir()
                (bundle / "prerequisites.md").write_text(token, encoding="ascii")
                self.assertTrue(w04.verify_blind_bundle_isolation(bundle))

    @_w04_fixture_admission()
    def test_w04_discovery_and_extraction_use_the_same_active_blocks(self) -> None:
        w04 = w04_algorithm_reconstruction
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chapters = root / "book" / "canonical" / "band1"
            chapters.mkdir(parents=True)
            inert = (
                r"% \begin{algorithmus}FAKE\end{algorithmus}" "\n"
                r"\begin {verbatim}" "\n"
                r"\begin{algorithmus}FAKE\end{algorithmus}" "\n"
                r"\end{verbatim}" "\n"
            )
            (chapters / "ch01_inert.tex").write_text(inert, encoding="ascii")
            active = r"\begin {algorithmus}ACTIVE\end {algorithmus}"
            (chapters / "ch02_live.tex").write_text(inert + active, encoding="ascii")
            for dry in (True, False):
                with self.subTest(dry=dry):
                    result = w04.run_w04(root=root, dry_run=dry, bundle_out_dir=root / "out")
                    self.assertEqual(result["chapters_with_algorithms"], 1)
                    self.assertEqual(result["total_algorithm_blocks"], 1)
                    self.assertEqual(result["discovered"][0]["chapter_id"], "I.2")
                    expected = [] if dry else ["I_2"]
                    self.assertEqual([b["bundle_id"] for b in result["generated_bundles"]], expected)
            self.assertFalse((root / "out" / "I_1").exists())
            spec = (root / "out" / "I_2" / "algorithm_spec.md").read_text(encoding="ascii")
            self.assertIn(active, spec)
            self.assertNotIn("FAKE", spec)

    def test_w04_handles_nested_lab_paths_and_discretionary_breaks(self) -> None:
        w04 = w04_algorithm_reconstruction
        for token in (
            r"labs/\allowbreak first/second/impl.py",
            r"argesim\_benchmarks/\penalty0 solvers",
            r"labs/name/impl.\linebreak[0]hpp",
        ):
            with self.subTest(token=token), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                (folder / "test.md").write_text(token, encoding="ascii")
                self.assertTrue(w04.verify_blind_bundle_isolation(folder))

    @_w04_fixture_admission()
    def test_w04_masks_digit_and_underscore_delimited_examples(self) -> None:
        w04 = w04_algorithm_reconstruction
        fake = r"\begin{algorithmus}\eqref{eq:x}\end{algorithmus}"
        real = r"\begin{algorithmus}REAL\end{algorithmus}"
        display = r"\begin{equation}\label{eq:x}HIDDEN\end{equation}"
        for cmd in (r"\verb_", r"\verb0", r"\verb9", r"\verb*1", r"\lstinline2"):
            literal = cmd + fake + cmd[-1]
            for count, lines in (
                (0, (literal, display)),
                (1, (real, literal, display)),
                (1, (fake, cmd + display + cmd[-1])),
            ):
                with self.subTest(cmd=cmd, lines=lines), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    path = root / "book" / "canonical" / "band1" / "ch01_live.tex"
                    path.parent.mkdir(parents=True)
                    path.write_text("\n".join(lines), encoding="ascii")
                    out = root / "out"
                    for dry in (True, False):
                        state = w04.run_w04(root=root, dry_run=dry, bundle_out_dir=out)
                        self.assertEqual(state["total_algorithm_blocks"], count)
                        if dry or not count:
                            self.assertFalse((out / "I_1").exists())
                    if count:
                        spec = (out / "I_1" / "algorithm_spec.md").read_text(encoding="ascii")
                        prereq = (out / "I_1" / "prerequisites.md").read_text(encoding="ascii")
                        self.assertIn(lines[0], spec)
                        self.assertNotIn("HIDDEN", prereq)
                        self.assertNotIn(literal, spec)

    def test_w04_rejects_incomplete_inline_examples_and_file_commands(self) -> None:
        w04 = w04_algorithm_reconstruction
        for token in (r"\verb_", r"\verb0", r"\verb*|*", r"\lstinline9", r"\mintinline_"):
            with self.subTest(token=token), self.assertRaises(ValueError):
                w04._math_prose(token)
        for token in (r"\input0", r"\read9", r"\include_"):
            with self.subTest(token=token), self.assertRaises(ValueError):
                w04._block_text(token)

    @_w04_fixture_admission()
    def test_w04_recognizes_controls_adjacent_to_escaped_path_separators(self) -> None:
        w04 = w04_algorithm_reconstruction
        for token in (
            r"argesim\allowbreak\_benchmarks/solvers/roots.py",
            r"argesim\nobreak\_benchmarks/solvers/roots.py",
            r"argesim\nobreak\textunderscore{}benchmarks\allowbreak\slash{}solvers",
        ):
            with self.subTest(token=token), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                path = root / "book" / "canonical" / "band1" / "ch01_live.tex"
                path.parent.mkdir(parents=True)
                tex = (
                    r"\begin{algorithmus}\eqref{eq:x}\end{algorithmus}"
                    r"\begin{equation}\label{eq:x}\text{\texttt{" + token + r"}}\end{equation}"
                )
                path.write_text(tex, encoding="ascii")
                out = root / "out"
                with self.assertRaises(ValueError):
                    w04.run_w04(root=root, bundle_out_dir=out)
                with self.assertRaises(ValueError):
                    w04.extract_blind_algorithm_bundle(path, output_dir=out, root=root)
                self.assertFalse(list(out.rglob("*.md")))
                out.mkdir(exist_ok=True)
                (out / "prerequisites.md").write_text(token, encoding="ascii")
                self.assertTrue(w04.verify_blind_bundle_isolation(out))

    @_w04_fixture_admission()
    def test_w04_checks_spaced_break_options_in_all_emitted_blocks(self) -> None:
        w04 = w04_algorithm_reconstruction
        for insert in (r"\linebreak[0]", r"\linebreak [2]", "\\linebreak\n[4]"):
            for name in ("algorithmus", "definitionbox", "equation"):
                with self.subTest(insert=insert, name=name), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    path = root / "book" / "canonical" / "band1" / "ch01_live.tex"
                    path.parent.mkdir(parents=True)
                    token = r"argesim" + insert + r"\_benchmarks/solvers/roots.py"
                    block = r"\begin{" + name + r"}\label{eq:x}\text{\texttt{"
                    block += token + r"}}\end{" + name + "}"
                    if name != "algorithmus":
                        block = r"\begin{algorithmus}\eqref{eq:x}\end{algorithmus}" + block
                    path.write_text(block, encoding="ascii")
                    out = root / "out"
                    with self.assertRaises(ValueError):
                        w04.run_w04(root=root, bundle_out_dir=out)
                    with self.assertRaises(ValueError):
                        w04.extract_blind_algorithm_bundle(path, output_dir=out, root=root)
                    self.assertFalse(list(out.rglob("*.md")))
                    out.mkdir(exist_ok=True)
                    data = out / "prerequisites.md"
                    data.write_text(token, encoding="ascii")
                    self.assertTrue(w04.verify_blind_bundle_isolation(out))
                    data.write_text(token.replace("solvers", "models"), encoding="ascii")
                    self.assertFalse(w04.verify_blind_bundle_isolation(out))

    def test_w04_preserves_text_immediately_after_a_dimension(self) -> None:
        w04 = w04_algorithm_reconstruction
        for gap in (r"\kern0pt", r"\kern .0em ", r"\hskip0pt", r"\hskip 0pt plus 0fil minus 0pt"):
            for token in (
                r"argesim\_" + gap + r"benchmarks/solvers/roots.py",
                "labs/operator" + r"\_vergleich/impl." + gap + "py",
            ):
                with self.subTest(token=token), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    path = root / "case.tex"
                    path.write_text(
                        r"\begin{algorithmus}\texttt{" + token + r"}\end{algorithmus}",
                        encoding="ascii",
                    )
                    with self.assertRaises(ValueError):
                        w04.extract_blind_algorithm_bundle(path, output_dir=root / "out", root=root)
                    self.assertFalse(list(root.rglob("*.md")))
                    self.assertTrue(w04.verify_blind_bundle_isolation(root))
                    safe = token.replace("solvers", "models").replace("impl.", "readme.")
                    path.write_text(safe, encoding="ascii")
                    self.assertFalse(w04.verify_blind_bundle_isolation(root))

    @_w04_fixture_admission()
    def test_w04_treats_grouped_line_break_strength_as_layout(self) -> None:
        w04 = w04_algorithm_reconstruction
        for insert in (r"\linebreak [{0}]", r"\nolinebreak[{2}]", "\\linebreak\n[{ 4 }]"):
            for name in ("algorithmus", "definitionbox", "satzbox", "equation"):
                with self.subTest(insert=insert, name=name), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    chapter = root / "book" / "canonical" / "band1" / "ch01_group.tex"
                    chapter.parent.mkdir(parents=True)
                    token = r"argesim" + insert + r"\_benchmarks/solvers/roots.py"
                    block = r"\begin{" + name + r"}\label{eq:x}\text{\texttt{"
                    block += token + r"}}\end{" + name + "}"
                    if name != "algorithmus":
                        block = r"\begin{algorithmus}\eqref{eq:x}\end{algorithmus}" + block
                    chapter.write_text(block, encoding="ascii")
                    out = root / "bundles"
                    with self.assertRaisesRegex(ValueError, "Unsafe W04"):
                        w04.run_w04(root=root, bundle_out_dir=out)
                    with self.assertRaisesRegex(ValueError, "Unsafe W04"):
                        w04.extract_blind_algorithm_bundle(chapter, output_dir=out, root=root)
                    self.assertFalse(list(out.rglob("*.md")))
                    out.mkdir(exist_ok=True)
                    saved = out / "prerequisites.md"
                    saved.write_text(token, encoding="ascii")
                    self.assertTrue(w04.verify_blind_bundle_isolation(out))
                    saved.write_text(token.replace("solvers", "models"), encoding="ascii")
                    self.assertFalse(w04.verify_blind_bundle_isolation(out))

    def test_w04_keeps_literal_brackets_after_controls_without_strength(self) -> None:
        w04 = w04_algorithm_reconstruction
        for control in (r"\allowbreak", r"\nobreak", r"\relax", r"\ttfamily"):
            with self.subTest(control=control), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                path = root / "book" / "canonical" / "band1" / "ch01_visible.tex"
                path.parent.mkdir(parents=True)
                name = r"argesim\_benchmarks/" + control + " [0]solvers/roots.py"
                block = r"\begin{algorithmus}\texttt{" + name + r"}\end{algorithmus}"
                path.write_text(block, encoding="ascii")
                out = root / "bundles"
                item = w04.extract_blind_algorithm_bundle(path, output_dir=out, root=root)
                directory = Path(item["bundle_dir"])
                self.assertIn(name, (directory / "algorithm_spec.md").read_text(encoding="utf-8"))
                self.assertFalse(w04.verify_blind_bundle_isolation(directory))

    def test_w04_refuses_ambiguous_literal_boundaries(self) -> None:
        display = r"\begin{equation}HIDDEN\label{eq:test}\end{equation}"
        for sample in (
            r"\lstinline{" + display + "}",
            r"\mintinline{text}|" + display + "|",
            "\\begin{lstlisting}\n" + display,
            r"\begin{verbatim}" + display + r"\end{verbatim}",
        ):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                w04_algorithm_reconstruction._referenced_equations(
                    sample, [r"\glref{eq:test}"], []
                )

    def test_w04_reconstructs_rk_inputs_from_the_textbook_equations(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-w04-rk-") as tmp:
            for chapter, labels in (
                (6, ["eq:I_6_delta", "eq:I_6_pi_controller"]),
                (7, ["eq:I_7_esdirk32_tableau"]),
            ):
                with self.subTest(chapter=chapter):
                    path, = (ROOT / "book/canonical/band1").glob(f"ch{chapter:02}_*.tex")
                    record = w04_algorithm_reconstruction.extract_blind_algorithm_bundle(
                        path, output_dir=Path(tmp), root=ROOT
                    )
                    folder = Path(record["bundle_dir"])
                    prereqs = (folder / "prerequisites.md").read_text(encoding="ascii")
                    for label in labels:
                        self.assertEqual(prereqs.count(r"\label{" + label + "}"), 1)
                    self.assertTrue(record["isolation_clean"])

    def test_w04_rejects_unsafe_or_ambiguous_equations_before_writing(self) -> None:
        for body in (
            r"\input{labs/a/impl.py}",
            r"\text{argesim_benchmarks/solvers/roots.py}",
            r"\begin{lstlisting} HIDDEN \end{lstlisting}",
            r"\lstinline|HIDDEN|",
            r"\verb*|HIDDEN|",
            r"\label{eq:test}",
        ):
            with self.subTest(body=body), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                path = root / "example.tex"
                path.write_text(
                    r"\begin{algorithmus}\eqref{eq:test}\end{algorithmus}"
                    r"\begin{equation}\label{eq:test}" + body + r"\end{equation}",
                    encoding="ascii",
                )
                with self.assertRaises(ValueError):
                    w04_algorithm_reconstruction.extract_blind_algorithm_bundle(
                        path, output_dir=root, root=root
                    )
                self.assertFalse((root / "example" / "prerequisites.md").exists())

    def test_w04_blind_bundle_strictly_excludes_solvers_and_impl(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-w04-") as tmp:
            tmp_path = Path(tmp)
            ch05 = ROOT / "book" / "canonical" / "band1" / "ch05_ode_explizit.tex"
            bundle = w04_algorithm_reconstruction.extract_blind_algorithm_bundle(
                ch05, output_dir=tmp_path, algo_id="I_5", root=ROOT
            )
            self.assertTrue(bundle["isolation_clean"])
            bundle_dir = Path(bundle["bundle_dir"])
            spec_text = (bundle_dir / "algorithm_spec.md").read_text(encoding="ascii")
            prereq_text = (bundle_dir / "prerequisites.md").read_text(encoding="ascii")
            for text in (spec_text, prereq_text):
                self.assertNotIn("argesim_benchmarks/solvers", text)
                self.assertNotIn("impl.py", text)
                self.assertNotIn("impl.cpp", text)
            self.assertEqual(
                w04_algorithm_reconstruction.verify_blind_bundle_isolation(bundle_dir),
                [],
            )

            # Negative check: leaking solver path triggers isolation violation
            (bundle_dir / "leak.py").write_text(
                "from argesim_benchmarks.solvers.explicit import rk4\n",
                encoding="ascii",
            )
            leaks = w04_algorithm_reconstruction.verify_blind_bundle_isolation(bundle_dir)
            self.assertTrue(leaks)
            (bundle_dir / "leak.py").unlink()

            # Execute isolated reconstructed candidate test in clean bundle
            cand_test = bundle_dir / "test_candidate.py"
            cand_test.write_text(
                "y = 1.0 + 0.1 * (-1.0)\nassert abs(y - 0.9) < 1e-12\nprint('ok')\n",
                encoding="ascii",
            )
            with mock.patch.object(
                common, "admission_guard", side_effect=lambda *a, **k: contextlib.nullcontext()
            ):
                exec_res = w04_algorithm_reconstruction.run_reconstructed_algorithm_tests(
                    bundle_dir, cand_test
                )
            self.assertEqual(exec_res["status"], "pass", exec_res)
            self.assertEqual(exec_res["exit_code"], 0)

    def test_w05_discovers_all_114_legacy_svgs(self) -> None:
        report = w05_figure_audit.run_w05(
            root=ROOT, require_v11_registry=True, dry_run=True
        )
        with (ROOT / "book" / "figures" / "figure_registry.csv").open(
            "r", encoding="ascii", newline=""
        ) as handle:
            registry_rows = list(csv.DictReader(handle))
        self.assertEqual(report["status"], "pass", report)
        self.assertEqual(report["legacy_svgs_count"], 114)
        self.assertGreaterEqual(report["v10_registry_count"], 95)
        self.assertEqual(report["v10_registry_count"], len(registry_rows))
        self.assertIn(
            "fig_I_05b_euler_phase_energy",
            {row["figure_id"] for row in registry_rows},
        )
        self.assertGreaterEqual(report["v11_registry"]["valid_count"], 98)
        self.assertEqual(report["v11_registry"]["error_count"], 0)
        self.assertEqual(report["did001_audit"]["missing_traceability"], [])
        self.assertEqual(report["did001_audit"]["unmapped_legacy_svgs_count"], 0)

        canonical_labels = w05_figure_audit.collect_canonical_labels(ROOT)
        reg_payload = common.read_json_ascii(
            ROOT
            / "docs"
            / "quality"
            / "didactic_excellence"
            / "figure_audit"
            / "figure_registry_v11.json"
        )
        self.assertEqual(
            report["v11_registry"]["valid_count"], len(reg_payload["figures"])
        )
        self.assertEqual(
            w05_figure_audit.validate_registry_label_targets(
                reg_payload["figures"], canonical_labels
            ),
            [],
        )

        with tempfile.TemporaryDirectory(prefix="argesim-w05-bad-lbl-") as tmp:
            bad_fig_eq = _sample_figure(figure_id="fig_bad_eq")
            bad_fig_eq["related_equation"] = "eq:NONEXISTENT_999"
            bad_fig_loc = _sample_figure(figure_id="fig_bad_loc")
            bad_fig_loc["book_location"] = "Band I, Kap. I.5, sec:NONEXISTENT_999"
            bad_reg = Path(tmp) / "figure_registry_v11.json"
            bad_reg.write_text(
                json.dumps({"figures": [bad_fig_eq, bad_fig_loc]}), encoding="ascii"
            )
            bad_report = w05_figure_audit.run_w05(
                root=ROOT,
                v11_registry_path=bad_reg,
                require_v11_registry=True,
                dry_run=True,
            )
            self.assertEqual(bad_report["status"], "fail")
            self.assertEqual(bad_report["v11_registry"]["error_count"], 2)
            joined_errors = "\n".join(bad_report["v11_registry"]["errors"])
            self.assertIn("eq:NONEXISTENT_999", joined_errors)
            self.assertIn("sec:NONEXISTENT_999", joined_errors)

    def test_w06_mini_experiments_contract_and_sha256sums_fixture(self) -> None:
        # Real repo dry-run confirms 20 standard labs (structural_only without execution)
        dry_report = w06_laboratory_audit.run_w06(root=ROOT, dry_run=True)
        self.assertEqual(dry_report["status"], "structural_only", dry_report)
        self.assertEqual(dry_report["standard_labs_total"], 20)
        self.assertEqual(dry_report["standard_labs_audited"], 20)

        # Fixture test for labs/_mini_experiments/<topic_id>/ 10-element + SHA256SUMS
        with tempfile.TemporaryDirectory(prefix="argesim-w06-mini-") as tmp:
            fake_root = Path(tmp)
            mini = fake_root / "labs" / "_mini_experiments" / "euler_energy_growth"
            mini.mkdir(parents=True)
            script = mini / "run.py"
            script.write_text("print('euler energy ok')\n", encoding="ascii")
            contract = {elem: f"Valid {elem} content" for elem in common.MINI_EXPERIMENT_REQUIRED_ELEMENTS}
            (mini / "contract.json").write_text(json.dumps(contract), encoding="ascii")
            digest = hashlib.sha256(script.read_bytes()).hexdigest()
            (mini / "SHA256SUMS").write_text(f"{digest}  run.py\n", encoding="ascii")

            with (
                mock.patch.object(common, "check_admission", return_value={"admitted": True}),
                mock.patch.object(
                    common, "admission_guard", side_effect=lambda *a, **k: contextlib.nullcontext()
                ),
            ):
                res_ok = w06_laboratory_audit.audit_mini_experiment(mini, dry_run=False)
            self.assertEqual(res_ok["status"], "pass", res_ok)
            self.assertEqual(res_ok["execution"]["exit_code"], 0)
            self.assertIn("euler energy ok", res_ok["execution"]["stdout"])

            # Tamper script -> SHA256SUMS mismatch must fail
            script.write_text("print('tampered')\n", encoding="ascii")
            res_bad = w06_laboratory_audit.audit_mini_experiment(mini, dry_run=True)
            self.assertEqual(res_bad["status"], "fail")
            self.assertTrue(any("mismatch" in e for e in res_bad["errors"]))

    def test_w07_disjoint_ownership_and_reverification(self) -> None:
        f1 = _sample_finding(finding_id="F-1", status="confirmed")
        f2 = _sample_finding(finding_id="F-2", status="confirmed")
        f2["source_path"] = "book/canonical/band1/ch01_motivation_modellierung.tex"
        wps = w07_review_fix_reverify.build_fix_work_packages([f1, f2])
        ok, conflicts = w07_review_fix_reverify.check_disjoint_file_ownership(wps)
        self.assertTrue(ok)
        self.assertEqual(conflicts, [])

        # Overlap must fail
        wps[1]["file_ownership"].append(wps[0]["file_ownership"][0])
        ok2, conflicts2 = w07_review_fix_reverify.check_disjoint_file_ownership(wps)
        self.assertFalse(ok2)
        self.assertTrue(conflicts2)

    def test_w08_manifest_generation(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-w08-manifest-") as tmp:
            root = Path(tmp)
            for edition, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
                _write_minimal_pdf(root / rel_pdf, page_count=1, tag=edition)
            report = w08_pdf_page_audit.run_w08(root=root, dry_run=True)
            self.assertEqual(report["status"], "pass", report)
            self.assertEqual(len(report["volumes"]), 4)
            self.assertTrue(report["serialized_lock_enforced"])

            _, missing_pdf = w08_pdf_page_audit.VOLUME_PDFS[-1]
            (root / missing_pdf).unlink()
            report = w08_pdf_page_audit.run_w08(root=root, dry_run=True)
            self.assertEqual(report["status"], "fail", report)
            self.assertEqual(report["missing_pdfs"], [missing_pdf])

    def test_w08_render_command_table_at_96_dpi(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-w08-command-") as tmp:
            root = Path(tmp)
            for _, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
                path = root / rel_pdf
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b"inert command fixture")
            with (
                mock.patch.object(common, "check_admission", return_value={"admitted": True}),
                mock.patch.object(w08_pdf_page_audit, "_count_pdf_pages_fast", return_value=2),
                mock.patch.object(common, "run_serialized_command") as render,
            ):
                report = w08_pdf_page_audit.run_w08(root=root, dry_run=True)
            render.assert_not_called()
        self.assertEqual(report["status"], "pass")
        self.assertEqual(
            [(volume["edition"], volume["render_command"][2:]) for volume in report["volumes"]],
            [
                (edition, [path, "--pages", "all", "--dpi", "96", "--require-german-umlauts", *flags])
                for edition, path, flags in (
                    ("band1", "docs/ARGESIM_Band_I_Grundlagen.pdf", ["--allow-even-blank-pages"]),
                    ("band2", "docs/ARGESIM_Band_II_Solvertechnik.pdf", ["--allow-even-blank-pages"]),
                    ("band3", "docs/ARGESIM_Band_III_Anwendungen.pdf", ["--allow-even-blank-pages"]),
                    ("gesamtausgabe", "docs/ARGESIM_SOLVER_STUDY.pdf", []),
                )
            ],
        )

    def test_w08_coverage_matrix_and_gdid08_enforcement(self) -> None:
        with (
            tempfile.TemporaryDirectory(prefix="argesim-w08-matrix-") as tmp,
            mock.patch.object(
                common, "run_serialized_command", side_effect=_run_w08_fixture_command
            ),
            mock.patch.object(
                common, "check_admission", return_value={"admitted": True}
            ),
        ):
            tpath = Path(tmp)
            pdf_dir = tpath / "pdfs"
            render_dir = tpath / "rendered"
            sdir = tpath / "state"
            (sdir / "coverage").mkdir(parents=True)
            (sdir / "reviews").mkdir(parents=True)
            (sdir / "reviews" / "pdf_visual_pass.json").write_text(
                json.dumps({"status": "pass"}), encoding="ascii"
            )
            matrix_path = sdir / "coverage" / "w08_page_coverage_matrix.json"

            for edition, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
                _write_minimal_pdf(pdf_dir / Path(rel_pdf).name, page_count=2, tag=edition)
                _render_w08_fixture(pdf_dir / Path(rel_pdf).name, render_dir / edition)

            def eval_g8(
                root_dir: Path | None = render_dir, *, dry_run: bool = False
            ) -> dict[str, Any]:
                return run_didactic_gates.evaluate_gate(
                    "G-DID-08",
                    root=ROOT,
                    state_dir=sdir,
                    pdf_dir=pdf_dir,
                    w08_matrix_path=matrix_path,
                    render_root=root_dir,
                    dry_run=dry_run,
                )

            # (a) Missing coverage matrix -> FAIL
            res_missing = eval_g8()
            self.assertEqual(res_missing["status"], "FAIL")
            self.assertTrue(any("Missing" in e for e in res_missing["errors"]))

            # (f) Complete 100% direct_page_image matrix -> PASS
            valid_matrix = _build_complete_w08_matrix(pdf_dir, render_dir=render_dir)
            common.write_json_ascii(matrix_path, valid_matrix)
            res_pass = eval_g8()
            self.assertEqual(res_pass["status"], "PASS", res_pass)
            self.assertEqual(res_pass["checks"]["w08_coverage_matrix"]["coverage_pct"], 100.0)
            self.assertEqual(
                res_pass["checks"]["w08_coverage_matrix"]["render_provenance"], "verified"
            )

            # Missing/empty root and non-authorizing draft.
            empty_root = tpath / "empty-renders"
            empty_root.mkdir()
            for bad_root in (None, empty_root, tpath / "does-not-exist"):
                with self.subTest(render_root=bad_root):
                    self.assertEqual(eval_g8(bad_root)["status"], "FAIL")
            self.assertEqual(eval_g8(dry_run=True)["status"], "FAIL")

            ed_dir = render_dir / "band1"
            moved_dir = render_dir / "band1-moved"
            ed_dir.rename(moved_dir)
            self.assertEqual(eval_g8()["status"], "FAIL")
            moved_dir.rename(ed_dir)
            page = w08_pdf_page_audit._scan_edition_pngs(render_dir, "band1")[1]
            original_png = page.read_bytes()
            page.unlink()
            self.assertEqual(eval_g8()["status"], "FAIL")
            page.write_bytes(original_png)

            alias = ed_dir / ("page-0001.png" if page.name != "page-0001.png" else "page-1.png")
            alias.write_bytes(original_png)
            duplicate = eval_g8()
            self.assertEqual(duplicate["status"], "FAIL")
            self.assertTrue(any("duplicate rendered page number" in e for e in duplicate["errors"]))
            alias.unlink()

            # An arbitrary PNG digest can match the matrix but not the PDF.
            page.write_bytes(b"synthetic fake PNG")
            fake = json.loads(json.dumps(valid_matrix))
            fake["editions"]["band1"]["pages"][0]["rendered_page_sha256"] = common.sha256_file(page)
            common.write_json_ascii(matrix_path, fake)
            fake_result = eval_g8()
            self.assertEqual(fake_result["status"], "FAIL")
            self.assertTrue(any("independent PDF render" in e for e in fake_result["errors"]))
            page.write_bytes(original_png)

            # Wrong DPI with matching recorded hashes must also fail.
            band1_pdf = pdf_dir / "ARGESIM_Band_I_Grundlagen.pdf"
            _render_w08_fixture(band1_pdf, ed_dir, dpi=72)
            common.write_json_ascii(matrix_path, _build_complete_w08_matrix(pdf_dir, render_dir=render_dir))
            self.assertEqual(eval_g8()["status"], "FAIL")
            _render_w08_fixture(band1_pdf, ed_dir)

            # Wrong PDF with updated PDF hashes and stale matching PNG hashes.
            original_pdf = band1_pdf.read_bytes()
            _write_minimal_pdf(band1_pdf, page_count=2, changed_page=1)
            common.write_json_ascii(matrix_path, _build_complete_w08_matrix(pdf_dir, render_dir=render_dir))
            wrong_pdf = eval_g8()
            self.assertEqual(wrong_pdf["status"], "FAIL")
            self.assertTrue(any("independent PDF render" in e for e in wrong_pdf["errors"]))
            band1_pdf.write_bytes(original_pdf)
            common.write_json_ascii(matrix_path, valid_matrix)

            # Renderer failure/resource refusal must not be a release PASS.
            with mock.patch.object(
                common, "run_serialized_command",
                return_value={"returncode": 75, "stderr": "resource deferred"},
            ):
                self.assertEqual(eval_g8()["status"], "FAIL")

            # (b) Partial coverage (e.g. 1/2 pages) -> FAIL
            partial = json.loads(json.dumps(valid_matrix))
            partial["editions"]["band1"]["pages"] = partial["editions"]["band1"]["pages"][:1]
            common.write_json_ascii(matrix_path, partial)
            res_partial = eval_g8()
            self.assertEqual(res_partial["status"], "FAIL")
            self.assertTrue(any("incomplete page coverage" in e for e in res_partial["errors"]))

            # Missing edition -> FAIL
            missing_ed = json.loads(json.dumps(valid_matrix))
            del missing_ed["editions"]["gesamtausgabe"]
            common.write_json_ascii(matrix_path, missing_ed)
            res_missing_ed = eval_g8()
            self.assertEqual(res_missing_ed["status"], "FAIL")
            self.assertTrue(any("missing edition" in e for e in res_missing_ed["errors"]))

            # (c) Non-direct inspection modes rejected -> FAIL
            for bad_mode in ("contact_sheet", "sampled", "automated_only", "pending"):
                bad_mode_mat = json.loads(json.dumps(valid_matrix))
                bad_mode_mat["editions"]["band2"]["pages"][0]["inspection_mode"] = bad_mode
                common.write_json_ascii(matrix_path, bad_mode_mat)
                res_mode = eval_g8()
                self.assertEqual(res_mode["status"], "FAIL", bad_mode)
                self.assertTrue(any(bad_mode in e for e in res_mode["errors"]))

            # (d) Stale pdf_sha256 -> FAIL
            stale_pdf_mat = json.loads(json.dumps(valid_matrix))
            stale_pdf_mat["editions"]["band3"]["pages"][1]["pdf_sha256"] = "0" * 64
            common.write_json_ascii(matrix_path, stale_pdf_mat)
            res_stale_pdf = eval_g8()
            self.assertEqual(res_stale_pdf["status"], "FAIL")
            self.assertTrue(any("stale pdf_sha256" in e for e in res_stale_pdf["errors"]))

            # (d2) Changed rendered_page_sha256 vs render_root PNG bytes -> FAIL
            stale_png_mat = json.loads(json.dumps(valid_matrix))
            stale_png_mat["editions"]["band1"]["pages"][0]["rendered_page_sha256"] = "f" * 64
            common.write_json_ascii(matrix_path, stale_png_mat)
            res_stale_png = eval_g8()
            self.assertEqual(res_stale_png["status"], "FAIL")
            self.assertTrue(any("rendered_page_sha256 mismatch" in e for e in res_stale_png["errors"]))

            # (e) Open P2 or P3 finding -> FAIL
            for sev in ("P2", "P3"):
                open_f_mat = json.loads(json.dumps(valid_matrix))
                open_f_mat["editions"]["gesamtausgabe"]["pages"][0]["findings"] = [
                    {
                        "finding_id": f"VIS-{sev}-001",
                        "severity": sev,
                        "status": "open",
                        "description": "Clipped margin",
                    }
                ]
                common.write_json_ascii(matrix_path, open_f_mat)
                res_finding = eval_g8()
                self.assertEqual(res_finding["status"], "FAIL", sev)
                self.assertTrue(any("unresolved visual finding" in e for e in res_finding["errors"]))

            # Sync reuse test: rebuild band1 PDF with 3 pages; p.1 PNG unchanged, p.2 PNG changed
            common.write_json_ascii(matrix_path, valid_matrix)
            band1_pdf = pdf_dir / "ARGESIM_Band_I_Grundlagen.pdf"
            old_band1_sha = common.sha256_file(band1_pdf)
            _write_minimal_pdf(
                band1_pdf, page_count=3, tag="band1-rebuilt", changed_page=2
            )
            new_band1_sha = common.sha256_file(band1_pdf)
            self.assertNotEqual(old_band1_sha, new_band1_sha)
            _render_w08_fixture(band1_pdf, render_dir / "band1")

            sync_res = w08_pdf_page_audit.sync_w08_coverage_matrix(
                matrix_path, pdf_dir=pdf_dir, render_dir=render_dir, batch_size=25
            )
            self.assertEqual(sync_res["status"], "ok")
            # band2(2) + band3(2) + gesamtausgabe(2) + band1 p.1(1) = 7 reused; band1 p.2 & p.3 = 2 pending
            self.assertEqual(sync_res["reused_pages"], 7)
            self.assertEqual(sync_res["pending_pages"], 2)
            synced_mat = common.read_json_ascii(matrix_path)
            b1_pages = synced_mat["editions"]["band1"]["pages"]
            self.assertEqual(b1_pages[0]["review_status"], "verified")
            self.assertEqual(b1_pages[0]["pdf_sha256"], new_band1_sha)
            self.assertEqual(b1_pages[0]["prior_verified_from_pdf_sha256"], old_band1_sha)
            self.assertEqual(b1_pages[1]["review_status"], "pending")
            self.assertEqual(b1_pages[2]["review_status"], "pending")
            self.assertEqual(len(synced_mat["pending_batches"]), 1)
            self.assertEqual(synced_mat["pending_batches"][0]["page_numbers"], [2, 3])
            self.assertEqual(eval_g8()["status"], "FAIL")

            # A missing render root cannot authorize any release, even with a
            # syntactically complete matrix.
            self.assertEqual(eval_g8(None)["status"], "FAIL")

            # Relative render_root works across Python versions and records renderer_version.
            import os

            valid_matrix = _build_complete_w08_matrix(pdf_dir, render_dir=render_dir)
            common.write_json_ascii(matrix_path, valid_matrix)
            old_cwd = Path.cwd()
            try:
                os.chdir(tpath)
                rel_res = w08_pdf_page_audit.validate_w08_coverage_matrix(
                    matrix_path,
                    pdf_dir=pdf_dir,
                    render_root=Path("rendered"),
                    require_100_percent=True,
                )
            finally:
                os.chdir(old_cwd)
            self.assertEqual(rel_res["status"], "pass", rel_res)
            self.assertEqual(rel_res["render_provenance"], "verified")
            self.assertEqual(rel_res["renderer"], "pdftoppm")
            self.assertTrue(rel_res["renderer_version"])
            self.assertEqual(rel_res["render_dpi"], 96)

            # Symlinked render_root must be rejected before .resolve() (API and CLI).
            symlink_root = tpath / "rendered-link"
            symlink_root.symlink_to(render_dir)
            sym_res = w08_pdf_page_audit.validate_w08_coverage_matrix(
                matrix_path,
                pdf_dir=pdf_dir,
                render_root=symlink_root,
                require_100_percent=True,
            )
            self.assertEqual(sym_res["status"], "fail")
            self.assertEqual(sym_res["render_provenance"], "not_verified")
            self.assertTrue(any("render_root" in e for e in sym_res["errors"]))

            sym_cli = subprocess.run(
                [
                    sys.executable,
                    "tools/review_workflows/w08_pdf_page_audit.py",
                    "--pdf-dir", str(pdf_dir),
                    "--render-out-dir", str(symlink_root),
                    "--matrix-path", str(matrix_path),
                    "--validate-matrix",
                    "--json",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertNotEqual(sym_cli.returncode, 0)
            sym_cli_json = json.loads(sym_cli.stdout)
            self.assertEqual(sym_cli_json["status"], "fail")
            self.assertEqual(sym_cli_json["render_provenance"], "not_verified")

            # Unhashable/malformed review_status and finding status produce structured errors, not TypeError.
            bad_types = json.loads(json.dumps(valid_matrix))
            bad_types["editions"]["band1"]["pages"][0]["review_status"] = ["verified"]
            bad_types["editions"]["band1"]["pages"][1]["findings"] = [
                {"finding_id": "VIS-BAD-TYPE", "severity": "P2", "status": {"nested": "open"}}
            ]
            common.write_json_ascii(matrix_path, bad_types)
            type_res = w08_pdf_page_audit.validate_w08_coverage_matrix(
                matrix_path,
                pdf_dir=pdf_dir,
                render_root=render_dir,
                require_100_percent=True,
            )
            self.assertEqual(type_res["status"], "fail")
            self.assertEqual(type_res["render_provenance"], "not_verified")
            self.assertTrue(any("review_status" in e for e in type_res["errors"]))
            self.assertTrue(any("VIS-BAD-TYPE" in e for e in type_res["errors"]))

            # Preflight OSError/ValueError during PDF hashing / pdfinfo returns structured fail.
            common.write_json_ascii(matrix_path, valid_matrix)
            with mock.patch.object(common, "sha256_file", side_effect=OSError("io error")):
                preflight_res = w08_pdf_page_audit.validate_w08_coverage_matrix(
                    matrix_path,
                    pdf_dir=pdf_dir,
                    render_root=render_dir,
                    require_100_percent=True,
                )
            self.assertEqual(preflight_res["status"], "fail")
            self.assertEqual(preflight_res["render_provenance"], "not_verified")
            self.assertTrue(any("preflight failed" in e for e in preflight_res["errors"]))

    def test_w09_incremental_diff_in_local_git_fixture(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-w09-history-") as tmp:
            root = Path(tmp)

            def git(*args: str) -> str:
                result = subprocess.run(
                    ["git", "-c", "user.name=ARGESIM Fixture", "-c", "user.email=fixture@example.invalid",
                     "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                    cwd=root, capture_output=True, text=True, check=True, timeout=10,
                )
                return result.stdout.strip()

            git("init", "--quiet", "--template=")
            chapters = {
                "I.1": "book/canonical/band1/ch01_fixture.tex",
                "I.2": "book/canonical/band1/ch02_fixture.tex",
                "I.5": "book/canonical/band1/ch05_fixture.tex",
            }
            appendix = "book/canonical/appendices/appE_band1_fixture.tex"
            changed = [*chapters.values(), appendix]
            common.write_json_ascii(
                root / common.GRAND_REVISION_REL / "didactic_graph.json",
                {"chapters": [
                    {"chapter_id": chapter, "canonical_file": path, "band": "I"}
                    for chapter, path in chapters.items()
                ]},
            )
            for name in changed:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("% Synthetic baseline\n", encoding="ascii")
            git("add", ".")
            git("commit", "--quiet", "-m", "Fixture base")
            base = git("rev-parse", "HEAD")
            for name in changed:
                (root / name).write_text("% Synthetic revision\n", encoding="ascii")
            git("commit", "--quiet", "-am", "Fixture head")
            head = git("rev-parse", "HEAD")

            with mock.patch.object(common, "check_admission", return_value={"admitted": True}):
                report = w09_incremental_main_review.run_w09(
                    root=root, base_ref=base, head_ref=head, dry_run=True,
                )
        self.assertEqual(report["status"], "pass", report)
        self.assertEqual(report["review_status"], "impact_analyzed_review_pending")
        self.assertEqual((report["base_commit"], report["head_commit"]), (base, head))
        self.assertEqual(report["changed_files_count"], len(changed))
        self.assertEqual({item["path"] for item in report["changed_files"]}, set(changed))
        impact = report["impact"]
        self.assertEqual(impact["directly_impacted_chapters"], sorted(chapters))
        self.assertEqual(impact["impacted_appendices"], [appendix])

    def test_w09_routes_inline_tex_parents_to_their_w05_figure_ids(self) -> None:
        cases = {
            "book/canonical/band1/ch03_mathematische_grundlagen.tex": {"fig_I_3_zwei_toene"},
            "book/canonical/band1/ch07_stabilitaet_steifheit_implizit.tex": {"fig_I_7_cn_steigungen"},
            "book/canonical/band3/ch29_sciml_grundlagen_c18.tex": {"fig_III_07_c18_memory_v12"},
            "book/canonical/band3/method_selection_map_v12.tex": {"fig_III_12_decision_map_v12"},
            "book/canonical/band1/ch10_pde_mol_auswahl.tex": {"fig_I_10_feldoperationen"},
            "book/canonical/band3/ch27_stroemung_kavitaet_cp2.tex": {
                "fig_III_5_dfg_sonden", "fig_III_5_dfg_druckzellen", "fig_III_5_dfg_spiegel",
            },
        }
        inline_ids = set.union(*cases.values())
        csv_ids = {row["figure_id"] for row in w09_main_delta_review._load_figure_registry(ROOT)}
        self.assertTrue(csv_ids.isdisjoint(inline_ids))
        for path, expected in {**cases, "book/figures/style.py": csv_ids}.items():
            with self.subTest(path=path):
                delta = [{"status": "M", "path": path}]
                with mock.patch.object(common, "git_diff_name_status", return_value=delta):
                    report = w09_main_delta_review.analyze_delta_impact(
                        root=ROOT, base_sha="a" * 40, head_sha="b" * 40,
                    )
                impacted = set(report["impact"]["impacted_figures"])
                self.assertEqual(impacted & inline_ids, expected & inline_ids)
                self.assertLessEqual(expected, impacted)
                self.assertIn("W05", report["applicable_workflows"])

    def test_w09_routes_mini_changes_without_standard_lab_alias(self) -> None:
        mini = "labs/_mini_experiments/ME01/run.py"
        std = "labs/lab_fixture/README.md"
        cases = (
            ([mini], None, True, ["labs/_mini_experiments/ME01"]),
            (["labs/_mini_experiments/README.md"], None, True, []),
            ([std], ["lab_fixture"], False, []),
            ([mini, std], ["lab_fixture"], True, ["labs/_mini_experiments/ME01"]),
            (["labs/_shared/loader.py", std], None, False, []),
            (["labs/README.md", std, mini], None, True, ["labs/_mini_experiments/ME01"]),
        )
        with tempfile.TemporaryDirectory(prefix="argesim-w09-lab-route-") as tmp:
            root = Path(tmp)
            for paths, lab_names, mini_changed, mini_ids in cases:
                with self.subTest(paths=paths):
                    delta = [{"status": "M", "path": path} for path in paths]
                    with mock.patch.object(common, "git_diff_name_status", return_value=delta):
                        report = w09_main_delta_review.analyze_delta_impact(
                            root=root, base_sha="a" * 40, head_sha="b" * 40,
                        )
                    self.assertIn("W06", report["applicable_workflows"])
                    self.assertIn("G-DID-06", report["applicable_gates"])
                    impact = report["impact"]
                    self.assertEqual(impact["impacted_mini_experiments"], mini_ids)
                    self.assertEqual(impact["impacted_labs"], ["labs/lab_fixture"] if std in paths else [])
                    with mock.patch.object(w06_laboratory_audit, "run_w06") as audit:
                        w09_main_delta_review._run_w06_for_impact(root, impact)
                    audit.assert_called_once_with(
                        root=root, labs_filter=lab_names,
                        require_mini_experiments=mini_changed, dry_run=True,
                    )

    def test_w10_buchstand_requires_all_canonical_outputs(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-w10-") as tmp:
            root = Path(tmp)
            outputs = _write_w10_buchstand_fixture(root)
            manifest = root / "docs" / "ARGESIM_Buchstand.json"
            report = w10_final_release_acceptance._check_buchstand(root)
            self.assertTrue(report["ok"], report)
            self.assertEqual(report["artifact_sha256"], outputs)
            self.assertEqual(report["checked_artifacts"], 6)

            for missing in W10_OUTPUT_NAMES:
                with self.subTest(missing=missing):
                    partial = dict(outputs)
                    del partial[missing]
                    common.write_json_ascii(manifest, {"outputs_sha256": partial})
                    report = w10_final_release_acceptance._check_buchstand(root)
                    self.assertFalse(report["ok"], report)
                    self.assertIn(
                        f"Missing required artifact in outputs_sha256: docs/{missing}",
                        report["errors"],
                    )
                    self.assertEqual(report["artifact_sha256"], partial)

    def test_w10_buchstand_validates_required_and_extra_outputs(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-w10-") as tmp:
            root = Path(tmp)
            extra = "extra.txt"
            outputs = _write_w10_buchstand_fixture(root, extra)
            docs = root / "docs"
            manifest = docs / "ARGESIM_Buchstand.json"
            report = w10_final_release_acceptance._check_buchstand(root)
            self.assertTrue(report["ok"], report)
            self.assertEqual(report["artifact_sha256"], outputs)
            self.assertEqual(report["checked_artifacts"], 7)

            for name in ("ARGESIM_Band_I_Grundlagen.pdf", "ARGESIM_Bachelor_Rechenlabor.zip", extra):
                for invalid_sha in (None, "g" * 64):
                    with self.subTest(name=name, invalid_sha=invalid_sha):
                        common.write_json_ascii(
                            manifest, {"outputs_sha256": {**outputs, name: invalid_sha}}
                        )
                        report = w10_final_release_acceptance._check_buchstand(root)
                        self.assertFalse(report["ok"], report)
                        self.assertIn(f"Invalid SHA-256 for docs/{name}", report["errors"])

                with self.subTest(name=name):
                    common.write_json_ascii(manifest, {"outputs_sha256": outputs})
                    path = docs / name
                    original = path.read_bytes()
                    path.write_bytes(original.replace(b"Fixture", b"Changed", 1))
                    report = w10_final_release_acceptance._check_buchstand(root)
                    self.assertFalse(report["ok"], report)
                    self.assertTrue(
                        any(
                            error.startswith(f"SHA-256 mismatch for docs/{name}:")
                            for error in report["errors"]
                        ),
                        report,
                    )

                    path.unlink()
                    report = w10_final_release_acceptance._check_buchstand(root)
                    self.assertFalse(report["ok"], report)
                    self.assertNotIn(name, report["artifact_sha256"])
                    path.write_bytes(original)

            unsafe = "subdir/extra.txt"
            (docs / unsafe).parent.mkdir()
            (docs / unsafe).write_bytes((docs / extra).read_bytes())
            common.write_json_ascii(manifest, {"outputs_sha256": {**outputs, unsafe: outputs[extra]}})
            report = w10_final_release_acceptance._check_buchstand(root)
            self.assertFalse(report["ok"], report)
            self.assertIn(f"Invalid artifact name: {unsafe!r}", report["errors"])

    def test_w10_and_run_didactic_gates_cli_and_fixtures(self) -> None:
        help_proc = subprocess.run(
            [sys.executable, "tools/review_workflows/run_didactic_gates.py", "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(help_proc.returncode, 0, help_proc.stderr)
        for token in ("--gate", "--output-dir", "--write-reports", "--dry-run", "G-DID-01"):
            self.assertIn(token, help_proc.stdout)

        # Fixture evaluation of G-DID-01..G-DID-08 on synthetic complete state
        with tempfile.TemporaryDirectory(prefix="argesim-gates-fix-") as tmp:
            fixture_root = Path(tmp) / "w10_dry_run"
            fixture_docs = fixture_root / "docs"
            fixture_outputs = _write_w10_buchstand_fixture(fixture_root)
            for edition, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
                path = fixture_root / rel_pdf
                _write_minimal_pdf(path, page_count=1, tag=edition)
                fixture_outputs[path.name] = common.sha256_file(path)
            common.write_json_ascii(fixture_docs / "ARGESIM_Buchstand.json", {
                "outputs_sha256": fixture_outputs,
            })
            sdir = Path(tmp) / "state"
            (sdir / "coverage").mkdir(parents=True)
            cov_records = [
                _sample_coverage(section_id=f"sec:{i}", dimension=crit)
                for i, crit in enumerate(common.DIDACTIC_SUFFICIENCY_CRITERIA, start=1)
            ]
            (sdir / "coverage" / "cov.json").write_text(
                json.dumps(cov_records), encoding="ascii"
            )
            (sdir / "coverage" / "w08_page_coverage_matrix.json").write_text(
                json.dumps(_build_complete_w08_matrix(fixture_docs)), encoding="ascii"
            )
            (sdir / "figure_audit").mkdir(parents=True)
            (sdir / "figure_audit" / "figure_registry_v11.json").write_text(
                json.dumps({"figures": [_sample_figure()]}), encoding="ascii"
            )
            (sdir / "figure_audit" / "legacy_svg_audit.json").write_text(
                json.dumps(
                    {"candidate_sha": common.git_rev_parse(ROOT, "HEAD"), "entries": []}
                ),
                encoding="ascii",
            )
            (sdir / "reviews").mkdir(parents=True)
            for name in ("reviewer_k_pass.json", "pdf_visual_pass.json"):
                (sdir / "reviews" / name).write_text(
                    json.dumps({"status": "pass"}), encoding="ascii"
                )
            (sdir / "findings").mkdir(parents=True)
            (sdir / "findings" / "findings_db_v11.json").write_text(
                json.dumps({"findings": []}), encoding="ascii"
            )
            (sdir / "algorithm_reconstruction" / "I_1").mkdir(parents=True)
            (sdir / "algorithm_reconstruction" / "I_1" / "reconstruction_result.json").write_text(
                json.dumps({"status": "pass"}), encoding="ascii"
            )

            with mock.patch.object(common, "check_admission", return_value={"admitted": True}):
                g1 = run_didactic_gates.evaluate_gate("G-DID-01", root=ROOT, state_dir=sdir)
                g3 = run_didactic_gates.evaluate_gate("G-DID-03", root=ROOT, state_dir=sdir)
                g5 = run_didactic_gates.evaluate_gate("G-DID-05", root=ROOT, state_dir=sdir)
                g7 = run_didactic_gates.evaluate_gate("G-DID-07", root=ROOT, state_dir=sdir)
                g8 = run_didactic_gates.evaluate_gate("G-DID-08", root=fixture_root, state_dir=sdir)
            self.assertEqual(g1["status"], "PASS", g1)
            # Only I_1 has reconstruction_result.json; missing W04 chapters must fail G-DID-03
            self.assertEqual(g3["status"], "FAIL", g3)
            self.assertEqual(g3["checks"]["reconstruction_reports_count"], 1)
            self.assertGreater(len(g3["checks"]["expected_chapter_ids"]), 1)
            self.assertTrue(g3["checks"]["missing_reconstruction_chapters"])
            self.assertTrue(
                any("Missing reconstruction_result.json for W04 chapter(s):" in err for err in g3["errors"]),
                g3["errors"],
            )
            self.assertEqual(g5["status"], "PASS", g5)
            self.assertEqual(g7["status"], "PASS", g7)
            # This fixture deliberately provides no actual rendered-page inventory.
            self.assertEqual(g8["status"], "FAIL", g8)
            self.assertEqual(g8["checks"]["w08"]["missing_pdfs"], [])
            self.assertIn("missing or unsafe render_root; release requires actual PNGs", g8["errors"])

            # Write reports explicitly to temp output_dir
            out_dir = Path(tmp) / "out_gates"
            if common.check_admission("light", dry_run=False)["admitted"]:
                cli_proc = subprocess.run(
                    [
                        sys.executable,
                        "tools/review_workflows/run_didactic_gates.py",
                        "--gate",
                        "G-DID-01",
                        "--state-dir",
                        str(sdir),
                        "--output-dir",
                        str(out_dir),
                        "--write-reports",
                    ],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
                self.assertEqual(cli_proc.returncode, 0, cli_proc.stderr)
            else:
                with mock.patch.object(
                    common, "check_admission", return_value={"admitted": True}
                ):
                    cli_rc = run_didactic_gates.main(
                        [
                            "--root", str(ROOT),
                            "--gate", "G-DID-01",
                            "--state-dir", str(sdir),
                            "--output-dir", str(out_dir),
                            "--write-reports",
                        ]
                    )
                self.assertEqual(cli_rc, 0)
            self.assertTrue((out_dir / "G-DID-01.json").is_file())
            self.assertTrue((out_dir / "didactic_gates_summary.md").is_file())

            # W10 emits machine-readable verdict structure
            verdict = w10_final_release_acceptance.run_w10(
                root=fixture_root, state_dir=sdir, dry_run=True
            )
            self.assertEqual(verdict["release_verdict"], "FAIL")
            self.assertIn("didactic_gates_summary", verdict)
            self.assertIn("w08_provenance", verdict)
            self.assertEqual(verdict["w08_provenance"]["render_provenance"], "not_verified")
            self.assertTrue(verdict["buchstand_check"]["ok"])
            self.assertEqual(verdict["buchstand_check"]["artifact_sha256"], fixture_outputs)

            # W10 active non-dry mode forwards pdf_dir/w08_matrix_path/render_root and dry_run=False
            # to evaluate_all_gates, propagates G-DID-08 provenance, and still fails closed on
            # trust_configuration_missing.
            pdf_dir = Path(tmp) / "pdfs"
            render_dir = Path(tmp) / "rendered"
            for edition, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
                _write_minimal_pdf(pdf_dir / Path(rel_pdf).name, page_count=1, tag=edition)
                _render_w08_fixture(pdf_dir / Path(rel_pdf).name, render_dir / edition)
            alt_matrix = Path(tmp) / "exported_matrix.json"
            common.write_json_ascii(
                alt_matrix, _build_complete_w08_matrix(pdf_dir, render_dir=render_dir)
            )
            g8_active = {
                "overall_status": "PASS",
                "dry_run": False,
                "gates": {
                    "G-DID-08": {
                        "gate_id": "G-DID-08",
                        "status": "PASS",
                        "checks": {
                            "w08_coverage_matrix": {
                                "status": "pass",
                                "render_provenance": "verified",
                                "renderer": "pdftoppm",
                                "renderer_version": "26.07.0",
                                "render_dpi": 96,
                                "coverage_pct": 100.0,
                                "matrix_path": str(alt_matrix),
                            }
                        },
                        "errors": [],
                    }
                },
            }
            candidate = Path(tmp) / "w10_candidate"
            candidate_state = candidate / "state"
            candidate_sha = "a" * 40
            expected_outputs = _write_w10_buchstand_fixture(candidate)
            for _, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
                name = Path(rel_pdf).name
                shutil.copyfile(pdf_dir / name, candidate / "docs" / name)
                expected_outputs[name] = common.sha256_file(pdf_dir / name)
            common.write_json_ascii(candidate / "docs" / "ARGESIM_Buchstand.json", {
                "outputs_sha256": expected_outputs,
            })
            g8_active["gates"]["G-DID-08"]["checks"]["w08_coverage_matrix"]["editions"] = {
                edition: {"pdf_sha256": expected_outputs[Path(rel_pdf).name]}
                for edition, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS
            }
            shutil.copytree(sdir / "findings", candidate_state / "findings")
            gates_dir = candidate / common.GRAND_REVISION_REL / "gates"
            manifest_rel = "docs/ARGESIM_Buchstand.json"
            manifest_sha = common.sha256_file(candidate / manifest_rel)
            pdf_hashes = {Path(path).name: expected_outputs[Path(path).name]
                          for _, path in w08_pdf_page_audit.VOLUME_PDFS}
            publication_digests = {
                "manifest_sha256": manifest_sha,
                "outputs_sha256": expected_outputs,
                "pdf_sha256": pdf_hashes,
            }
            for gate in w10_final_release_acceptance.REQUIRED_GATES_1_TO_5:
                report = {"git_commit": candidate_sha, "gate": gate, "exit_code": 0, "status": "PASS"}
                if gate == "publication":
                    names = ["canonical_book_build", *(f"pdf_visual_text_check_{Path(name).stem}" for name in pdf_hashes)]
                    steps = [{"name": name, "exit_code": 0, "status": "PASS"} for name in names]
                    steps[0]["stdout_tail"] = json.dumps({"source_commit": candidate_sha, **publication_digests})
                    report.update(publication_digests, steps=steps)
                common.write_json_ascii(gates_dir / f"{gate}_report.json", report)
            ext_sha = {
                "m14_offline_acceptance.json": "0" * 64,
                "ARGESIM_Full_Rechenlabor.zip": "0" * 64,
                **{
                    f"gates_1_to_5_{gate}": common.sha256_file(gates_dir / f"{gate}_report.json")
                    for gate in w10_final_release_acceptance.REQUIRED_GATES_1_TO_5
                },
            }
            for role in ("critic", "challenger", "auditor", "success_auditor"):
                common.write_json_ascii(
                    candidate_state / "reviews" / f"{role}.json",
                    {
                        "reviewer_id": f"fixture-{role}", "reviewer_role": role,
                        "commit_sha": candidate_sha, "verdict": "PASS",
                        "evidence_sha256": {manifest_rel: manifest_sha},
                        "external_acceptance_sha256": ext_sha,
                    },
                )
            with (
                mock.patch.object(common, "check_admission", return_value={"admitted": True}),
                mock.patch.object(common, "git_rev_parse", return_value=candidate_sha),
                mock.patch.object(
                    w10_final_release_acceptance.run_didactic_gates,
                    "evaluate_all_gates",
                    return_value=g8_active,
                ) as eval_all_mock,
            ):
                active_verdict = w10_final_release_acceptance.run_w10(
                    root=candidate,
                    state_dir=candidate_state,
                    pdf_dir=pdf_dir,
                    w08_matrix_path=alt_matrix,
                    render_root=render_dir,
                    dry_run=False,
                )
            eval_all_mock.assert_called_once_with(
                root=candidate,
                state_dir=candidate_state,
                pdf_dir=pdf_dir,
                w08_matrix_path=alt_matrix,
                render_root=render_dir,
                dry_run=False,
            )
            self.assertTrue(active_verdict["buchstand_check"]["ok"])
            self.assertTrue(active_verdict["g_did_08_pdf_binding"]["ok"])
            self.assertEqual(active_verdict["buchstand_check"]["artifact_sha256"], expected_outputs)
            self.assertTrue(active_verdict["gates_1_to_5"]["ok"])
            self.assertTrue(active_verdict["findings_closure"]["ok"])
            self.assertEqual(active_verdict["didactic_gates_summary"]["overall_status"], "PASS")
            g8_out = active_verdict["didactic_gates_summary"]["g_did_08"]
            self.assertEqual(g8_out["render_provenance"], "verified")
            self.assertEqual(g8_out["renderer"], "pdftoppm")
            self.assertEqual(g8_out["renderer_version"], "26.07.0")
            self.assertEqual(g8_out["render_dpi"], 96)
            self.assertEqual(g8_out["coverage_pct"], 100.0)
            self.assertEqual(active_verdict["w08_provenance"], g8_out)
            signoffs = active_verdict["adversarial_signoffs"]
            self.assertEqual(signoffs["signature_status"], "trust_configuration_missing")
            self.assertEqual(
                signoffs["errors"], ["Missing trust configuration for adversarial signoff signatures"]
            )
            self.assertFalse(signoffs["ok"])
            self.assertEqual(active_verdict["release_verdict"], "FAIL")

            # Real W10 CLI --execute with real G-DID-08 fixture evaluation fails closed on
            # missing trust configuration while reporting verified G-DID-08 provenance.
            with (
                mock.patch.object(
                    common, "run_serialized_command", side_effect=_run_w08_fixture_command
                ),
                mock.patch.object(common, "check_admission", return_value={"admitted": True}),
                mock.patch.object(
                    w10_final_release_acceptance.run_didactic_gates,
                    "evaluate_all_gates",
                    wraps=run_didactic_gates.evaluate_all_gates,
                ) as wrapped_eval,
            ):
                w10_out = Path(tmp) / "w10_verdict.json"
                w10_code = w10_final_release_acceptance.main(
                    [
                        "--root", str(ROOT),
                        "--state-dir", str(sdir),
                        "--pdf-dir", str(pdf_dir),
                        "--w08-matrix-path", str(alt_matrix),
                        "--render-root", str(render_dir),
                        "--execute",
                        "--output", str(w10_out),
                    ]
                )
            self.assertEqual(w10_code, 1)
            self.assertEqual(wrapped_eval.call_args.kwargs["dry_run"], False)
            self.assertEqual(wrapped_eval.call_args.kwargs["pdf_dir"], pdf_dir.resolve())
            self.assertEqual(wrapped_eval.call_args.kwargs["w08_matrix_path"], alt_matrix.resolve())
            w10_payload = json.loads(w10_out.read_text(encoding="ascii"))
            self.assertEqual(w10_payload["w08_provenance"]["render_provenance"], "verified")
            self.assertEqual(w10_payload["w08_provenance"]["coverage_pct"], 100.0)
            self.assertEqual(
                w10_payload["adversarial_signoffs"]["signature_status"],
                "trust_configuration_missing",
            )

            # dispatch_workflow forwards render_root/pdf_dir/w08_matrix_path to G-DID-08.
            from tools.review_workflows import dispatch_workflow

            with (
                mock.patch.object(
                    common, "run_serialized_command", side_effect=_run_w08_fixture_command
                ),
                mock.patch.object(common, "check_admission", return_value={"admitted": True}),
            ):
                disp_res = dispatch_workflow.dispatch_workflow(
                    workflow="G-DID",
                    root=ROOT,
                    state_dir=sdir,
                    runs_dir=Path(tmp) / "runs",
                    gate="G-DID-08",
                    pdf_dir=pdf_dir,
                    w08_matrix_path=alt_matrix,
                    render_root=render_dir,
                    execute=True,
                    review_mode="local_deterministic",
                )
            self.assertEqual(disp_res["status"], "pass", disp_res)
            self.assertEqual(
                disp_res["workflow_report"]["gates"]["G-DID-08"]["checks"][
                    "w08_coverage_matrix"
                ]["render_provenance"],
                "verified",
            )

    def test_hardware_lock_single_thread_env_and_agy_dispatch(self) -> None:
        env = common.single_thread_env()
        self.assertEqual(env["OMP_NUM_THREADS"], "1")
        self.assertEqual(env["OPENBLAS_NUM_THREADS"], "1")
        self.assertEqual(env["MKL_NUM_THREADS"], "1")

        with tempfile.TemporaryDirectory(prefix="argesim-lock-") as tmp:
            lock_path = Path(tmp) / "test.lock"
            with common.serialized_heavy_lock(lock_path) as acquired:
                self.assertEqual(acquired, lock_path)
                self.assertTrue(lock_path.is_file())

            schema_path = Path(tmp) / "schema.json"
            schema_path.write_text("{}", encoding="ascii")
            cmd = common.build_agy_command(
                "reviewer_a_math",
                "Audit ch05",
                agy_bin="agy",
                json_schema_path=schema_path,
                model="claude-opus-5-5-high",
                read_only=True,
            )
            self.assertIn("--sandbox", cmd)
            self.assertIn("--mode", cmd)
            self.assertIn("plan", cmd)
            self.assertIn("--json-schema", cmd)
            dispatch = common.dispatch_agy_review(
                "reviewer_a_math",
                "Audit ch05",
                json_schema_path=schema_path,
                dry_run=True,
            )
            self.assertEqual(dispatch["mode"], "dry_run")
            self.assertTrue(dispatch["read_only_enforced"])
            self.assertIn("--add-dir", dispatch["command"])
            add_idx = dispatch["command"].index("--add-dir")
            self.assertEqual(dispatch["command"][add_idx + 1], str(common.REPO_ROOT))

    def test_w06_isolated_execution_core_bachelor(self) -> None:
        head_sha = common.git_rev_parse(ROOT, "HEAD")
        with (
            mock.patch.object(common, "check_admission", return_value={"admitted": True}),
            mock.patch.object(
                common, "admission_guard", side_effect=lambda *a, **k: contextlib.nullcontext()
            ),
        ):
            if w06_laboratory_audit._matches_candidate(ROOT, head_sha):
                res = w06_laboratory_audit.run_w06(
                    root=ROOT, labs_filter=["core_bachelor"], dry_run=False
                )
            else:
                dirty_res = w06_laboratory_audit.run_w06(
                    root=ROOT, labs_filter=["core_bachelor"], dry_run=False
                )
                self.assertEqual(dirty_res["status"], "fail")
                self.assertIn(
                    "Laboratory execution requires a clean candidate checkout",
                    dirty_res["errors"],
                )
                with mock.patch.object(
                    w06_laboratory_audit, "_matches_candidate", return_value=True
                ):
                    res = w06_laboratory_audit.run_w06(
                        root=ROOT, labs_filter=["core_bachelor"], dry_run=False
                    )
        self.assertEqual(res["status"], "pass", res)
        self.assertEqual(res["standard_labs"][0]["execution"]["exit_code"], 0)

    def test_execution_plan_strict_yaml_and_dag_validation(self) -> None:
        plan_path = (
            ROOT / "docs" / "quality" / "didactic_excellence" / "execution_plan.yaml"
        )
        plan = common.load_yaml_strict(plan_path)
        wps, struct_errs = common.extract_execution_plan_work_packages(plan)
        self.assertEqual(struct_errs, [])
        dag = common.validate_execution_plan_dag(plan_path)
        self.assertEqual(dag["status"], "pass")
        self.assertGreaterEqual(dag["work_package_count"], 30)

        # Verify M9 parallel Band I/II join, M9-05-CTRL, M10-AGY-01, M10-01..03, and INFRA edges
        self.assertIn("WP-M8-03", wps["WP-M9-02"]["dependencies"])
        self.assertIn("WP-M9-01", wps["WP-M9-02"]["dependencies"])
        self.assertEqual(sorted(wps["WP-M9-03"]["dependencies"]), ["WP-M8-03", "WP-M9-01"])
        self.assertIn("WP-M9-02", wps["WP-M9-04"]["dependencies"])
        self.assertIn("WP-M9-03", wps["WP-M9-04"]["dependencies"])
        self.assertIn("WP-M9-04", wps["WP-M9-05-CTRL"]["dependencies"])
        self.assertIn("WP-M9-05-CTRL", wps["WP-M10-AGY-01"]["dependencies"])
        for wp_id in ("WP-M10-01", "WP-M10-02", "WP-M10-03"):
            self.assertIn("WP-M9-05-CTRL", wps[wp_id]["dependencies"])
            self.assertIn("WP-M10-AGY-01", wps[wp_id]["dependencies"])
        self.assertIn("WP-M14-02", wps["WP-INFRA-ACP-01"]["dependencies"])

        # Synthetic duplicate YAML mapping keys must fail strictly (both PyYAML & fallback)
        dup_yaml = """
schema_version: "1.0"
milestones:
  M10:
    work_packages:
      WP-M10-01:
      WP-M10-01:
        objective: "Duplicate key"
        inputs: []
        dependencies: []
        assigned_agent: "author_band1"
        file_ownership: []
        expected_outputs: []
        acceptance_criteria: []
        verification_assignment: []
"""
        with self.assertRaisesRegex(ValueError, "Duplicate YAML mapping key"):
            common.load_yaml_strict(dup_yaml)
        with self.assertRaisesRegex(ValueError, "Duplicate YAML mapping key"):
            common._parse_yaml_strict_fallback(dup_yaml)
        with self.assertRaisesRegex(ValueError, "Duplicate YAML mapping key"):
            common.validate_execution_plan_dag(dup_yaml)

        # Synthetic missing dependency must fail
        missing_dep_yaml = """
schema_version: "1.0"
milestones:
  M9:
    work_packages:
      WP-A:
        objective: "A"
        inputs: []
        dependencies:
          - "WP-NONEXISTENT"
        assigned_agent: "integrator"
        file_ownership: []
        expected_outputs: []
        acceptance_criteria: []
        verification_assignment: []
"""
        with self.assertRaisesRegex(ValueError, "Missing dependency 'WP-NONEXISTENT'"):
            common.validate_execution_plan_dag(missing_dep_yaml)
        non_raising = common.validate_execution_plan_dag(
            missing_dep_yaml, raise_on_error=False
        )
        self.assertEqual(non_raising["status"], "fail")

        # Synthetic DAG cycle must fail
        cycle_yaml = """
schema_version: "1.0"
milestones:
  M9:
    work_packages:
      WP-A:
        objective: "A"
        inputs: []
        dependencies:
          - "WP-B"
        assigned_agent: "integrator"
        file_ownership: []
        expected_outputs: []
        acceptance_criteria: []
        verification_assignment: []
      WP-B:
        objective: "B"
        inputs: []
        dependencies:
          - "WP-A"
        assigned_agent: "integrator"
        file_ownership: []
        expected_outputs: []
        acceptance_criteria: []
        verification_assignment: []
"""
        with self.assertRaisesRegex(ValueError, "Cycle detected"):
            common.validate_execution_plan_dag(cycle_yaml)

    def test_m10_systemic_tex_bib_masters_and_prose_hygiene(self) -> None:
        canonical_dir = ROOT / "book" / "canonical"
        preamble = (canonical_dir / "preamble.tex").read_text(encoding="ascii")
        self.assertIn("\\c_colon_str", preamble)
        self.assertNotIn("\\seq_set_split:Nnn \\l_tmpa_seq { : }", preamble)
        for env, ctr in (
            ("definitionbox", "argedef"),
            ("satzbox", "argesatz"),
            ("rechenbeispiel", "argebsp"),
            ("algorithmus", "argealg"),
        ):
            self.assertNotIn(f"[use counter={ctr}]", preamble)
            self.assertIn(f"\\refstepcounter{{{ctr}}}", preamble)
            self.assertIn(f"\\newenvironment{{{env}}}", preamble)

        # Masters: appF in band3_anwendungen.tex and \clearpage (openany) before Parts in gesamtausgabe.tex
        band3_master = (ROOT / "book" / "masters" / "band3_anwendungen.tex").read_text(
            encoding="ascii"
        )
        self.assertIn("appF_literatur_und_rechenstand.tex", band3_master)
        self.assertEqual(band3_master.count("\\bibliography{"), 0)

        gesa_master = (ROOT / "book" / "masters" / "gesamtausgabe.tex").read_text(
            encoding="ascii"
        )
        self.assertNotIn("(v10.0)", gesa_master)
        parts = list(re.finditer(r"\\part\{", gesa_master))
        self.assertEqual(len(parts), 4)
        for m in parts:
            preceding = gesa_master[max(0, m.start() - 40) : m.start()]
            self.assertIn("\\clearpage", preceding)
            self.assertNotIn("\\cleardoublepage", preceding)

        # BibTeX & appF bibliographic integrity (M8-B3B-008 & M8-B3B-009)
        bib_core = (canonical_dir / "bib_core.bib").read_text(encoding="ascii")
        self.assertIn("arXiv:2403.12553", bib_core)
        self.assertNotIn("2403.03542", bib_core)
        self.assertIn("Robert Joseph", bib_core)

        bib_band3 = (canonical_dir / "bib_band3.bib").read_text(encoding="ascii")
        self.assertIn("arXiv:2601.11428", bib_band3)
        self.assertNotIn("2609.23529", bib_band3)
        self.assertIn("Zhou, Nannan", bib_band3)
        self.assertIn("arXiv:2611.19753", bib_band3)
        self.assertIn("Pitt, David", bib_band3)
        self.assertIn("Schiftner, Alexander", bib_band3)

        appf = (canonical_dir / "appendices" / "appF_literatur_und_rechenstand.tex").read_text(
            encoding="ascii"
        )
        self.assertIn("arXiv:2403.12553", appf)
        self.assertNotIn("2403.03542", appf)
        self.assertIn("arXiv:2601.11428", appf)

        bib_band2 = (canonical_dir / "bib_band2.bib").read_text(encoding="ascii")
        self.assertIn("10.11128/sne.32.bncp2.10625", bib_band2)
        self.assertIn("10.11128/sne.33.bncp2.10646", bib_band2)
        self.assertIn("Jammer, David and Junglas, Peter and Pawletta, Sven", bib_band2)
        self.assertNotIn("Jammer, Tim", bib_band2)
        self.assertNotIn("Jammer, Dominik", bib_band3)
        self.assertNotIn("jammer2022cp2rope", bib_band3)

        # ch23..ch28 must not have \section{Leitfrage: ...}
        for ch_num in range(23, 29):
            matches = list((canonical_dir / "band3").glob(f"ch{ch_num}_*.tex"))
            self.assertEqual(len(matches), 1)
            ch_text = matches[0].read_text(encoding="ascii")
            self.assertIsNone(
                re.search(r"\\section(?:\[[^\]]*\])?\{(?:\\texorpdfstring\{)?Leitfrage", ch_text),
                f"{matches[0].name} still contains \\section{{Leitfrage:...}}",
            )

        # Zero mechanical (Niveau ...) tags and zero internal ticket/PR/ADR IDs in canonical prose
        niveau_re = re.compile(r"\(Niveau~[A-H0-9]")
        ticket_re = re.compile(
            r"\b(M0-P\d+-\d+|M2-SOL-\d+|M6-BOOK-\d+|M8-[A-Z0-9]+-\d+|WP-[A-Z0-9-]+|DID-\d+|ADR-\d+|R\d+-[A-Z]-\d+|BEF-\d+)\b|PR[\s~]*\\?#\d+"
        )
        for tex_path in sorted(canonical_dir.rglob("*.tex")):
            for line_no, line in enumerate(tex_path.read_text(encoding="ascii").splitlines(), 1):
                if line.lstrip().startswith("%"):
                    continue
                self.assertIsNone(
                    niveau_re.search(line),
                    f"Mechanical Niveau tag at {tex_path.relative_to(ROOT)}:{line_no}: {line}",
                )
                self.assertIsNone(
                    ticket_re.search(line),
                    f"Internal ticket ID in prose at {tex_path.relative_to(ROOT)}:{line_no}: {line}",
                )


if __name__ == "__main__":
    unittest.main()
