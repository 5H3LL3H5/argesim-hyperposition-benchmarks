"""Small offline checks for the v12 artifact preflight and final-page handoff."""
import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from scripts import build_studienbuch as book
from scripts import run_quality_gates as gates
from tests.release_fixture import Fixture


class ReleasePages(unittest.TestCase):
    def test_final_handoff_covers_both_archives_and_manifest(self):
        fixture = Fixture()
        self.addCleanup(fixture.close)
        native = dict(python="python", xelatex=True, local_pymupdf=True, docker=None,
                      docker_book_image_ready=False)
        real_step = gates._run_step
        outputs = (*book.ALL_PDFS, book.LAB, book.OPERATOR_LAB)
        for change in ("none", "remove Core", "replace Operator and manifest", "replace Operator", "replace manifest"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                stage = Path(tmp)
                manifest = stage / book.RECORD
                audits = []

                def write_manifest(hashes):
                    manifest.write_text(json.dumps({"edition": "v12.0", "outputs_sha256": hashes}))

                def stub(name, cmd, **kwargs):
                    if cmd is None:
                        return real_step(name, None, **kwargs)
                    if name == "canonical_book_build":
                        for pdf in book.ALL_PDFS:
                            (stage / pdf).write_bytes(pdf.encode())
                        for name in (book.LAB, book.OPERATOR_LAB):
                            with zipfile.ZipFile(stage / name, "w") as archive:
                                archive.writestr("payload.txt", name)
                        hashes = {output: book.sha256(stage / output) for output in outputs}
                        write_manifest(hashes)
                        receipt = dict(source_commit=fixture.head, manifest_sha256=book.sha256(manifest),
                                       outputs_sha256=hashes, pdf_sha256={p: hashes[p] for p in book.ALL_PDFS})
                        return dict(exit_code=0, stdout_tail=json.dumps(receipt))
                    audits.append(Path(cmd[cmd.index("--pages") - 1]).name)
                    if audits == list(book.ALL_PDFS):
                        if change == "remove Core":
                            (stage / book.LAB).unlink()
                        elif change in ("replace Operator and manifest", "replace Operator"):
                            with zipfile.ZipFile(stage / book.OPERATOR_LAB, "w") as archive:
                                archive.writestr("unrelated.txt", "replacement")
                            if change == "replace Operator and manifest":
                                write_manifest({p: book.sha256(stage / p) for p in outputs})
                        elif change == "replace manifest":
                            with manifest.open("ab") as stream:
                                stream.write(b"\n")
                    return dict(exit_code=0)

                with patch.object(gates, "ROOT", fixture.root), patch.object(gates, "_run_step", side_effect=stub):
                    report = gates.run_publication_gate(native, publication_stage=stage)
                self.assertEqual(audits, list(book.ALL_PDFS))
                if change == "none":
                    self.assertEqual((report["status"], report["exit_code"]), ("PASS", 0))
                    self.assertEqual(report["outputs_sha256"], {p: book.sha256(stage / p) for p in outputs})
                    self.assertEqual(report["manifest_sha256"], book.sha256(manifest))
                else:
                    self.assertEqual((report["status"], report["exit_code"]), ("FAIL", 1))
                    self.assertEqual(report["steps"][-1]["name"], "publication_handoff")
                    self.assertNotIn("outputs_sha256", report)

    def test_refuses_partial_failed_or_replaced_stage(self):
        fixture = Fixture()
        self.addCleanup(fixture.close)
        native = dict(python="python", xelatex=True, local_pymupdf=True, docker=None,
                      docker_book_image_ready=False)
        real_step = gates._run_step
        for problem in ("nonempty", "failed build", "missing", "rehashed substitution", "wrong commit"):
            with self.subTest(problem=problem), tempfile.TemporaryDirectory() as tmp:
                stage = Path(tmp)
                if problem == "nonempty":
                    (stage / book.PDF).write_bytes(b"old")
                builds = []
                audits = []

                def stub(name, cmd, **kwargs):
                    if cmd is None:
                        return real_step(name, None, **kwargs)
                    if name != "canonical_book_build":
                        audits.append(cmd)
                        return dict(exit_code=0)
                    builds.append(cmd)
                    hashes = {}
                    for output in book.DISTRIBUTION_OUTPUTS:
                        path = stage / output
                        path.write_bytes(b"finished")
                        hashes[output] = book.sha256(path)
                    (stage / book.RECORD).write_text(json.dumps(dict(edition="v12.0", outputs_sha256=hashes)))
                    receipt = dict(source_commit=fixture.head, outputs_sha256=hashes,
                                   manifest_sha256=book.sha256(stage / book.RECORD))
                    if problem == "missing":
                        (stage / book.ALL_PDFS[0]).unlink()
                    elif problem == "rehashed substitution":
                        (stage / book.ALL_PDFS[0]).write_bytes(b"substitute")
                        loose = {p: book.sha256(stage / p) for p in book.ALL_PDFS}
                        (stage / book.RECORD).write_text(json.dumps(dict(edition="v12.0", outputs_sha256=loose)))
                    elif problem == "wrong commit":
                        receipt["source_commit"] = "0"*40
                    return dict(exit_code=int(problem == "failed build"), stdout_tail=json.dumps(receipt))

                with patch.object(gates, "ROOT", fixture.root), patch.object(gates, "_run_step", side_effect=stub):
                    result = gates.run_publication_gate(native, publication_stage=stage)
                self.assertEqual(result["status"], "FAIL")
                self.assertEqual(len(builds), 0 if problem == "nonempty" else 1)
                self.assertEqual(audits, [])


class ReferencePreflight(unittest.TestCase):
    def test_required_summary_shell_fails_closed_for_each_interpreter(self):
        workflow = (book.ROOT / ".github/workflows/reference-suite.yml").read_text()
        self.assertIn("needs: [manifest, test]", workflow)
        self.assertIn("needs: manifest", workflow)
        self.assertIn("if: always()", workflow)
        self.assertEqual(workflow.count("--check-manifest-edition"), 1)
        self.assertIn("steps.unit.outcome == 'success'", workflow)
        for step in ("diode", "ruff", "fast_gate"):
            self.assertIn(f"steps.{step}.outcome", workflow)
        command = next(line.split("run: ", 1)[1] for line in workflow.splitlines()
                       if 'run: test "$MANIFEST/' in line)
        good = dict.fromkeys(("MANIFEST", "MATRIX", "PY310", "PY311", "PY312", "PY313"), "success")
        self.assertEqual(subprocess.run(["bash", "-c", command], env=good).returncode, 0)
        for key in good:
            for bad in ("", "failure", "cancelled", "skipped"):
                with self.subTest(key=key, bad=bad):
                    self.assertNotEqual(subprocess.run(["bash", "-c", command],
                                                       env={**good, key: bad}).returncode, 0)

    def test_operator_source_tests_are_independent_of_previous_edition_zip(self):
        workflow = (book.ROOT / ".github/workflows/studienbuch.yml").read_text()
        job = workflow.split("\n  operators:\n")[1].split("\n  build:\n")[0]
        source, archive = job.split("      - name: Previous-edition regression")
        self.assertNotIn("needs:", source)
        self.assertNotIn("if:", source)
        for suite in ("test_cp2_accuracy", "test_cp2_operators", "test_sciml_operators",
                      "test_deep_review_runtime.OperatorReviewRegressions", "test_mpc_control"):
            self.assertIn("tests." + suite, source)
        self.assertIn("!inputs.produce_candidate", archive)
        self.assertIn("docs/" + book.OPERATOR_LAB, archive)

    def test_book_manifest_before_dependencies_and_source_only_build(self):
        text = (book.ROOT / ".github/workflows/studienbuch.yml").read_text()
        self.assertLess(text.index("--check-manifest-edition"), text.index("sudo apt-get"))
        self.assertLess(text.index("--check-manifest-edition"), text.index("python -m pip install"))
        self.assertIn("needs.source.result == 'success'", text)
        self.assertIn("needs.book.result == 'success' || (github.event_name == 'workflow_dispatch' && inputs.produce_candidate)", text)
        self.assertEqual(text.count("--gate publication --publication-stage /out"), 1)
