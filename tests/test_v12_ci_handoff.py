"""Small offline checks for the v12 artifact preflight and final-page handoff."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import build_studienbuch as book
from scripts import run_quality_gates as gates
from tests.release_fixture import Fixture


class ReleasePages(unittest.TestCase):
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
                    for pdf in book.ALL_PDFS:
                        path = stage / pdf
                        path.write_bytes(b"finished")
                        hashes[pdf] = book.sha256(path)
                    receipt = dict(source_commit=fixture.head, pdf_sha256=hashes)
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

    def test_book_manifest_before_dependencies_and_source_only_build(self):
        text = (book.ROOT / ".github/workflows/studienbuch.yml").read_text()
        self.assertLess(text.index("--check-manifest-edition"), text.index("sudo apt-get"))
        self.assertLess(text.index("--check-manifest-edition"), text.index("python -m pip install"))
        self.assertIn("needs.source.result == 'success'", text)
        self.assertIn("needs.book.result == 'success' || (github.event_name == 'workflow_dispatch' && inputs.produce_candidate)", text)
        self.assertEqual(text.count("--gate publication --publication-stage /out"), 1)
