"""Small offline checks for the v12 artifact preflight and final-page handoff."""
import json
import os
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import call, patch

from scripts import build_studienbuch as book
from scripts import run_quality_gates as gates
from tests.release_fixture import Fixture
from tests.test_cloud_pdf_validate_workflow import _load_yaml_no_duplicates, yaml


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
        self.assertNotIn("if:", source.split("    steps:", 1)[1])
        for suite in ("test_cp2_accuracy", "test_cp2_operators", "test_sciml_operators",
                      "test_deep_review_runtime.OperatorReviewRegressions", "test_mpc_control"):
            self.assertIn("tests." + suite, source)
        self.assertIn("!inputs.produce_candidate", archive)
        self.assertIn("docs/" + book.OPERATOR_LAB, archive)

    def test_book_manifest_before_dependencies_and_source_only_build(self):
        text = (book.ROOT / ".github/workflows/studienbuch.yml").read_text()
        self.assertLess(text.index("--check-manifest-edition"), text.index("sudo apt-get"))
        self.assertLess(text.index("--check-manifest-edition"), text.index("python -m pip install"))
        self.assertIn("SOURCE: ${{ needs.source.result }}", text)
        self.assertIn("BOOK: ${{ needs.book.result }}", text)
        self.assertEqual(text.count("--gate publication --publication-stage /out"), 1)


@unittest.skipIf(yaml is None, "reference-suite installs PyYAML for workflow tests")
class Gate5Triggers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (book.ROOT / ".github/workflows/studienbuch.yml").read_text()
        cls.workflow = _load_yaml_no_duplicates(text)

    def test_operator_admission_after_source(self):
        operators = self.workflow["jobs"]["operators"]
        self.assertEqual(operators.get("needs"), "source")
        # Exercise the actual disjunction with only the three permitted observations.
        condition = operators["if"]
        prefix, suffix = "${{ !cancelled() && (", ") }}"
        self.assertTrue(condition.startswith(prefix) and condition.endswith(suffix))
        terms = condition[len(prefix):-len(suffix)].split(" || ")
        for event, produce, source_result, admitted in (
            ("workflow_dispatch", True, "success", True),
            ("workflow_dispatch", True, "failure", False),
            ("workflow_dispatch", True, "skipped", False),
            ("workflow_dispatch", False, "failure", True),
            ("pull_request", False, "failure", True),
            ("push", False, "failure", True),
        ):
            with self.subTest(event=event, produce=produce, source=source_result):
                observed = {"github.event_name != 'workflow_dispatch'": event != "workflow_dispatch",
                            "!inputs.produce_candidate": not produce,
                            "needs.source.result == 'success'": source_result == "success"}
                self.assertEqual(set(terms), set(observed))
                self.assertEqual(any(observed[t] for t in terms), admitted)

    def test_event_selection_and_skipped_job(self):
        title = self.workflow["run-name"]
        self.assertIn("github.event_name == 'workflow_dispatch'", title)
        self.assertIn("format('Studienbuch candidate={0} release={1} {2}', inputs.produce_candidate, inputs.release_check,", title)
        self.assertIn("inputs.expected_edition || 'v12.0'", title)
        jobs = self.workflow["jobs"]
        source = jobs["source"]
        selection = next(s for s in source["steps"] if s.get("id") == "publication")
        self.assertEqual(source["outputs"]["publication_mode"], "${{ steps.publication.outputs.mode }}")
        self.assertEqual(selection["env"], {"PRODUCE_CANDIDATE": "${{ inputs.produce_candidate }}",
                                            "RELEASE_CHECK": "${{ inputs.release_check }}"})
        self.assertEqual(jobs["build"]["if"], "${{ !cancelled() && needs.source.outputs.publication_mode != 'NOT_REQUESTED' }}")
        self.assertTrue(self.workflow[True]["workflow_call"]["inputs"]["release_check"]["default"])
        self.assertEqual(self.workflow[True]["push"]["tags"], ["book-v*"])
        conflict = next(s for s in source["steps"] if s["name"].startswith("Reject conflicting"))
        self.assertEqual(conflict["if"], "github.event_name == 'workflow_dispatch' && inputs.produce_candidate && inputs.release_check")
        self.assertEqual(conflict["run"], "exit 1")
        for event, ref, produce, strict, expected in (
            ("pull_request", "refs/pull/152/merge", "", "", "NOT_REQUESTED"),
            ("push", "refs/heads/main", "", "", "NOT_REQUESTED"),
            ("workflow_dispatch", "refs/heads/topic", "false", "false", "NOT_REQUESTED"),
            ("workflow_dispatch", "refs/heads/topic", "true", "false", "candidate"),
            ("workflow_dispatch", "refs/heads/main", "false", "true", "release"),
            ("push", "refs/tags/book-v12.0", "", "", "release"),
            ("push", "refs/tags/other", "", "", "NOT_REQUESTED"),
            # Reusable workflows see the caller event and the callee's typed inputs.
            ("pull_request", "refs/pull/9/merge", "", "true", "release"),
            ("pull_request", "refs/pull/9/merge", "", "false", "NOT_REQUESTED"),
        ):
            with self.subTest(event=event, ref=ref, strict=strict, produce=produce), tempfile.TemporaryDirectory() as tmp:
                out, summary = Path(tmp, "output"), Path(tmp, "summary")
                env = dict(os.environ, GITHUB_EVENT_NAME=event, GITHUB_REF=ref, PRODUCE_CANDIDATE=produce,
                           RELEASE_CHECK=strict, GITHUB_OUTPUT=str(out), GITHUB_STEP_SUMMARY=str(summary))
                subprocess.run(["bash", "-ec", selection["run"]], env=env, check=True)
                self.assertEqual(out.read_text().strip(), "mode=" + expected)
                self.assertIn(expected, summary.read_text())

    def test_published_pdfs_checked_in_book_job_only(self):
        jobs = self.workflow["jobs"]
        published = jobs["book"]
        self.assertEqual(published["if"], "github.event_name != 'workflow_dispatch' || !inputs.produce_candidate")
        steps = published["steps"]
        commands = [s.get("run", "") for s in steps]
        verify = "python -B scripts/build_studienbuch.py --verify-pdf --volume all"
        self.assertIn(verify, commands)
        edition, install, provenance, pdf = (
            next(i for i, cmd in enumerate(commands) if token in cmd)
            for token in ("--check-manifest-edition", "pip install", "--check --expected-edition", verify)
        )
        self.assertIn("PyMuPDF==1.26.6", commands[install].split())
        self.assertLess(edition, install)
        self.assertLess(install, provenance)
        self.assertLess(provenance, pdf)
        self.assertNotIn("if", steps[pdf])
        self.assertNotIn("continue-on-error", steps[pdf])
        build = "\n".join(s.get("run", "") for s in jobs["build"]["steps"])
        self.assertNotIn("--verify-pdf", build)
        self.assertEqual(build.count("--gate publication --publication-stage /out"), 1)

        attachments = {"lab.txt": b"fixture"}
        with patch.object(book, "expected_attachments", return_value=attachments), \
                patch.object(book, "verify_published_pdf") as audit:
            argv = commands[pdf].split()[3:]
            self.assertEqual(book.main(argv), 0)
            self.assertEqual(audit.call_args_list, [
                call(book.DOCS / book.BAND1_PDF, None, volume="band1"),
                call(book.DOCS / book.BAND2_PDF, None, volume="band2"),
                call(book.DOCS / book.BAND3_PDF, None, volume="band3"),
                call(book.DOCS / book.PDF, attachments, volume="gesamtausgabe"),
            ])
            audit.side_effect = ValueError("invalid published PDF")
            with self.assertRaisesRegex(SystemExit, "invalid published PDF"):
                book.main(argv)

    def test_candidate_pin_against_event_and_real_checkout_before_production(self):
        jobs = self.workflow["jobs"]
        inputs = self.workflow[True]["workflow_dispatch"]["inputs"]
        self.assertEqual(inputs["accepted_source_sha"]["type"], "string")
        self.assertNotIn("default", inputs["accepted_source_sha"])
        self.assertEqual(inputs["expected_edition"]["default"], "v12.0")
        steps = jobs["source"]["steps"]
        guard = next(step for step in steps if "ACCEPTED_SOURCE_SHA" in step.get("env", {}))
        self.assertEqual(guard["if"], "steps.publication.outputs.mode == 'candidate'")
        self.assertEqual(guard["env"], dict(ACCEPTED_SOURCE_SHA="${{ inputs.accepted_source_sha }}",
                                            REQUESTED_EDITION="${{ inputs.expected_edition }}"))
        actions = [step.get("uses") for step in steps]
        self.assertLess(actions.index("actions/checkout@v4"), steps.index(guard))
        self.assertLess(steps.index(guard), actions.index("actions/setup-python@v5"))
        build = jobs["build"]["steps"]
        checkout = next(s for s in build if s.get("uses") == "actions/checkout@v4")
        self.assertEqual(checkout["with"]["ref"], "${{ github.sha }}")
        renderer = next(s for s in build if "docker run" in s.get("run", ""))
        self.assertLess(build.index(checkout), build.index(renderer))

        fixture = Fixture()
        self.addCleanup(fixture.close)
        accepted = fixture.head

        def verify(pin, event, requested="v12.0"):
            env = dict(os.environ, ACCEPTED_SOURCE_SHA=pin, GITHUB_SHA=event,
                       REQUESTED_EDITION=requested, EXPECTED_BOOK_EDITION="v12.0")
            return subprocess.run(["bash", "-eu", "-c", guard["run"]], cwd=fixture.root,
                                  env=env, capture_output=True).returncode

        for pin in ("", accepted[:7], "0" * 40):
            with self.subTest(pin=pin):
                self.assertNotEqual(verify(pin, accepted), 0)
        self.assertNotEqual(verify(accepted, accepted, "v11.1"), 0)
        self.assertEqual(verify(accepted, accepted), 0)
        fixture.put("next.txt", b"ref advanced\n")
        fixture.commit()
        self.assertNotEqual(verify(accepted, fixture.head), 0)
        self.assertNotEqual(verify(accepted, accepted), 0)
        self.assertEqual(verify(fixture.head, fixture.head), 0)

    def test_required_build_preconditions_and_uploads(self):
        book_steps = self.workflow["jobs"]["book"]["steps"]
        lab_upload = next(s for s in book_steps if s.get("name") == "Attach the complete offline lab")
        self.assertEqual(lab_upload["if"], "needs.source.outputs.publication_mode == 'release'")
        exercise = next(s for s in book_steps if s.get("name") == "Run the shipped offline lab outside the repository")
        self.assertNotIn("if", exercise)
        build = self.workflow["jobs"]["build"]
        self.assertEqual(build["needs"], ["source", "book"])
        first = build["steps"][0]
        self.assertEqual(first["env"]["MODE"], "${{ needs.source.outputs.publication_mode }}")
        for mode, source, book_result, ok in (
            ("candidate", "success", "skipped", True), ("release", "success", "success", True),
            ("candidate", "failure", "skipped", False), ("candidate", "success", "failure", False),
            ("release", "success", "skipped", False), ("release", "success", "cancelled", False),
            ("release", "failure", "success", False), ("", "success", "success", False),
        ):
            with self.subTest(mode=mode, source=source, book=book_result):
                rc = subprocess.run(["bash", "-ec", first["run"]], capture_output=True,
                                    env=dict(MODE=mode, SOURCE=source, BOOK=book_result)).returncode
                self.assertEqual(rc == 0, ok)
        uploads = [s for s in build["steps"] if s.get("uses") == "actions/upload-artifact@v4"]
        self.assertEqual(len(uploads), 2)
        for step in uploads:
            self.assertEqual(step["with"]["if-no-files-found"], "error")
        self.assertEqual({Path(p).name for p in uploads[0]["with"]["path"].splitlines()},
                         {*book.DISTRIBUTION_OUTPUTS, book.RECORD})

    def test_documented_figure_selection_uses_actual_changed_paths(self):
        guide = (book.ROOT / "README.md").read_text()
        command = "git diff --no-renames" + guide.split("```sh\ngit diff --no-renames", 1)[1].split("\n```", 1)[0]
        fixture = Fixture()
        self.addCleanup(fixture.close)
        base = fixture.head

        def selected():
            return subprocess.check_output(["bash", "-ec", command], cwd=fixture.root, text=True,
                                           env=dict(os.environ, base=base, head=fixture.head)).splitlines()

        fixture.put("README.md", b"prose\n")
        fixture.put("book/figures/band3/generate.py", b"# revised generator\n")
        fixture.commit()
        self.assertEqual(selected(), [])
        changed = "book/figures/band1/fixture.svg"
        added = "book/figures/band3/atlas/example.pdf"
        fixture.put(changed, b"<svg>changed</svg>")
        fixture.put(added, b"fixture PDF")
        fixture.commit()
        self.assertEqual(selected(), [changed, added])
        (fixture.root / changed).unlink()
        fixture.commit()
        self.assertEqual(selected(), [added])
