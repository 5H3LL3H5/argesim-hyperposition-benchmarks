"""Small offline checks for the v12 artifact preflight and final-page handoff."""
import json
import os
import subprocess
import sys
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
        self.assertIn("needs.source.outputs.publication_mode != 'candidate'", archive)
        self.assertIn("docs/" + book.OPERATOR_LAB, archive)

    def test_book_manifest_before_dependencies_and_source_only_build(self):
        text = (book.ROOT / ".github/workflows/studienbuch.yml").read_text()
        self.assertLess(text.index("--check-manifest-edition"), text.index("sudo apt-get"))
        self.assertLess(text.index("--check-manifest-edition"), text.index("python -m pip install"))
        self.assertIn("needs.source.result == 'success'", text)
        self.assertNotIn("--full-lab", text)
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

    def test_event_selection(self):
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
        self.assertEqual(jobs["build"]["if"], "${{ !cancelled() && needs.source.result == 'success' && needs.source.outputs.publication_mode == 'candidate' }}")
        reusable_inputs = self.workflow[True]["workflow_call"]["inputs"]
        self.assertTrue(reusable_inputs["release_check"]["default"])
        self.assertNotIn("produce_candidate", reusable_inputs)
        self.assertEqual(self.workflow[True]["push"]["tags"], ["book-v*"])
        authorized = "refs/heads/codex/v12-integration"
        repo = "5H3LL3H5/argesim-hyperposition-benchmarks"
        for event, ref, produce, strict, expected in (
            ("pull_request", "refs/pull/152/merge", "", "", "NOT_REQUESTED"),
            ("pull_request", "refs/pull/152/merge", "true", "", None),
            ("push", "refs/heads/main", "", "", "NOT_REQUESTED"),
            ("push", authorized, "true", "false", None),
            ("workflow_dispatch", "refs/heads/topic", "false", "false", "NOT_REQUESTED"),
            ("workflow_dispatch", "refs/heads/topic", "true", "false", None),
            ("workflow_dispatch", "refs/heads/main", "true", "false", None),
            ("workflow_dispatch", authorized, "true", "false", "candidate"),
            ("workflow_dispatch", authorized, "true", "true", None),
            ("workflow_dispatch", authorized, "false", "true", "strict"),
            ("workflow_dispatch", "refs/tags/book-v12.0", "true", "false", None),
            ("workflow_dispatch", "refs/tags/book-v12.0", "true", "true", None),
            ("workflow_dispatch", "refs/tags/book-v12.0", "false", "false", "strict"),
            ("workflow_dispatch", "refs/tags/book-v12.0", "false", "true", "strict"),
            ("workflow_dispatch", "refs/tags/other", "true", "false", None),
            ("push", "refs/tags/book-v12.0", "", "", "strict"),
            ("push", "refs/tags/other", "", "", "NOT_REQUESTED"),
            # Reusable workflows see the caller event and the callee's typed inputs.
            ("pull_request", "refs/pull/9/merge", "", "true", "strict"),
            ("pull_request", "refs/pull/9/merge", "", "false", "NOT_REQUESTED"),
            ("workflow_dispatch", authorized, "", "true", "strict"),
        ):
            with self.subTest(event=event, ref=ref, strict=strict, produce=produce), tempfile.TemporaryDirectory() as tmp:
                out, summary = Path(tmp, "output"), Path(tmp, "summary")
                workflow = "caller" if not produce else "studienbuch"
                env = dict(GITHUB_EVENT_NAME=event, GITHUB_REF=ref, GITHUB_REPOSITORY=repo,
                           GITHUB_WORKFLOW_REF=f"{repo}/.github/workflows/{workflow}.yml@{ref}",
                           PRODUCE_CANDIDATE=produce, RELEASE_CHECK=strict,
                           GITHUB_OUTPUT=str(out), GITHUB_STEP_SUMMARY=str(summary))
                result = subprocess.run(["bash", "-euc", selection["run"]], env=env, capture_output=True)
                if expected is None:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(out.exists())
                    continue
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertEqual(out.read_text().strip(), "mode=" + expected)
                self.assertIn(expected, summary.read_text())

        for repository, workflow in ((repo, "caller"), ("fork/repo", "studienbuch")):
            with self.subTest(repository=repository, workflow=workflow):
                result = subprocess.run(["bash", "-euc", selection["run"]], capture_output=True,
                                        env=dict(GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF=authorized,
                                                 GITHUB_REPOSITORY=repository, PRODUCE_CANDIDATE="true",
                                                 RELEASE_CHECK="false", GITHUB_OUTPUT="/dev/null",
                                                 GITHUB_STEP_SUMMARY="/dev/null",
                                                 GITHUB_WORKFLOW_REF=f"{repository}/.github/workflows/{workflow}.yml@{authorized}"))
                self.assertNotEqual(result.returncode, 0)

    def test_published_pdfs_checked_in_book_job_only(self):
        jobs = self.workflow["jobs"]
        published = jobs["book"]
        self.assertEqual(published["if"], "needs.source.outputs.publication_mode != 'candidate'")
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
        route_guard = commands[edition].split("\npython ", 1)[0]
        for mode, ok in (("NOT_REQUESTED", True), ("strict", True), ("", False), ("candidate", False)):
            result = subprocess.run(["bash", "-euc", route_guard], capture_output=True,
                                    env=dict(PUBLICATION_MODE=mode))
            self.assertEqual(result.returncode == 0, ok)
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
        edition = next(s for s in steps if "--check-source-edition" in s.get("run", ""))
        authority = next(s for s in steps if s.get("name", "").startswith("Require authenticated"))
        self.assertEqual(authority["if"], "steps.publication.outputs.mode == 'candidate'")
        self.assertLess(steps.index(edition), steps.index(authority))
        self.assertNotIn("continue-on-error", authority)
        blocked = subprocess.run(["bash", "-euc", authority["run"]], capture_output=True, env={})
        self.assertEqual(blocked.returncode, 1)
        self.assertIn(b"atomic STARTING reservation", blocked.stdout)
        build = jobs["build"]["steps"]
        checkout = next(s for s in build if s.get("uses") == "actions/checkout@v4")
        self.assertEqual(checkout["with"]["ref"], "${{ github.sha }}")
        renderer = next(s for s in build if "docker run" in s.get("run", ""))
        self.assertLess(build.index(checkout), build.index(renderer))

        fixture = Fixture()
        self.addCleanup(fixture.close)
        accepted = fixture.head

        def verify(pin, event, requested="v12.0", expected="v12.0"):
            env = dict(os.environ, ACCEPTED_SOURCE_SHA=pin, GITHUB_SHA=event,
                       REQUESTED_EDITION=requested, EXPECTED_BOOK_EDITION=expected)
            return subprocess.run(["bash", "-eu", "-c", guard["run"]], cwd=fixture.root,
                                  env=env, capture_output=True).returncode

        for pin in ("", accepted[:7], "0" * 40):
            with self.subTest(pin=pin):
                self.assertNotEqual(verify(pin, accepted), 0)
        self.assertNotEqual(verify(accepted, accepted, "v11.1"), 0)
        self.assertNotEqual(verify(accepted, accepted, "v11.1", "v11.1"), 0)
        self.assertEqual(verify(accepted, accepted), 0)
        fixture.put("next.txt", b"ref advanced\n")
        fixture.commit()
        self.assertNotEqual(verify(accepted, fixture.head), 0)
        self.assertNotEqual(verify(accepted, accepted), 0)
        self.assertEqual(verify(fixture.head, fixture.head), 0)

    def test_required_build_preconditions_and_uploads(self):
        build = self.workflow["jobs"]["build"]
        self.assertEqual(build["needs"], ["source", "operators"])
        first = build["steps"][0]
        self.assertEqual(first["env"]["OPERATORS"], "${{ needs.operators.result }}")
        for attempt, operators, ok in (
            ("1", "success", True), ("2", "success", False), ("", "success", False),
            ("1", "failure", False), ("1", "skipped", False), ("1", "cancelled", False), ("1", "", False),
        ):
            with self.subTest(attempt=attempt, operators=operators):
                rc = subprocess.run(["bash", "-euc", first["run"]], capture_output=True,
                                    env=dict(GITHUB_RUN_ATTEMPT=attempt, OPERATORS=operators)).returncode
                self.assertEqual(rc == 0, ok)
        uploads = [s for s in build["steps"] if s.get("uses") == "actions/upload-artifact@v4"]
        self.assertEqual(len(uploads), 2)
        for step in uploads:
            self.assertEqual(step["with"]["if-no-files-found"], "error")
        self.assertEqual({Path(p).name for p in uploads[0]["with"]["path"].splitlines()},
                         {*book.DISTRIBUTION_OUTPUTS, book.RECORD})
        self.assertEqual(Path(uploads[1]["with"]["path"]).name, "publication_report.json")

    def test_strict_laboratory_reports_preserve_clean_checkout(self):
        steps = self.workflow["jobs"]["book"]["steps"]
        laboratory = next(s for s in steps if s.get("name") == "Run all unpacked 11-part labs under labs/")
        fixture = Fixture()
        self.addCleanup(fixture.close)
        fixture.put(".gitignore", (book.ROOT / ".gitignore").read_bytes())
        fixture.put("scripts/quality_gates_fixture.py", Path(gates.__file__).read_bytes())
        fixture.put(
            "scripts/run_quality_gates.py",
            b"import quality_gates_fixture as gates\n\n"
            b"def inert_laboratory(toolchain):\n"
            b"    return {'gate': 'laboratory', 'status': 'PASS', 'exit_code': 0, 'steps': []}\n\n"
            b"gates.run_laboratory_gate = inert_laboratory\n"
            b"raise SystemExit(gates.main())\n",
        )
        fixture.commit()

        runner_temp = fixture.base / "runner temp"
        imported = runner_temp / "argesim-release-evidence" / "gates" / "laboratory_report.json"
        imported.parent.mkdir(parents=True)
        imported.write_bytes(b"detached evidence")
        (fixture.base / "python").symlink_to(sys.executable)
        status = ("-c", "core.fsmonitor=false", "status", "--porcelain",
                  "--untracked-files=all", "--ignore-submodules=none")
        before = fixture.git(*status)
        self.assertEqual(before, "")
        result = subprocess.run(
            ["bash", "-ec", laboratory["run"]], cwd=fixture.root, capture_output=True,
            env=dict(PATH=str(fixture.base) + os.pathsep + os.defpath, RUNNER_TEMP=str(runner_temp),
                     PUBLICATION_MODE="strict"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(fixture.git(*status), before)
        reports = runner_temp / "argesim-local-laboratory-reports"
        report = json.loads((reports / "laboratory_report.json").read_bytes())
        self.assertEqual((report["gate"], report["status"], report["git_commit"]),
                         ("laboratory", "PASS", fixture.head))
        self.assertTrue((reports / "laboratory_report.md").is_file())
        self.assertEqual(imported.read_bytes(), b"detached evidence")

    def test_strict_verification_requires_transport_and_a_successful_w10_execution(self):
        published = self.workflow["jobs"]["book"]
        steps = published["steps"]
        findings = next(s for s in steps if s.get("id") == "findings")
        self.assertEqual(published["env"]["PUBLICATION_MODE"], "${{ needs.source.outputs.publication_mode }}")
        self.assertIn('if [[ "$PUBLICATION_MODE" == strict ]]; then args+=(--strict); fi', findings["run"])
        self.assertEqual(findings["shell"], "bash")
        transport, verify, summary = steps[-3:]
        for step in (transport, verify):
            self.assertEqual(step["if"], "needs.source.outputs.publication_mode == 'strict'")
            self.assertNotIn("continue-on-error", step)
        result = subprocess.run(["bash", "-euc", transport["run"]], capture_output=True, env={})
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"no trusted transport", result.stdout)
        self.assertEqual(verify["shell"], "bash")
        self.assertEqual(summary["if"], "${{ !cancelled() && needs.source.outputs.publication_mode == 'strict' }}")
        self.assertEqual(summary["env"]["VERIFICATION"], "${{ steps.strict_verification.outcome }}")
        self.assertEqual(verify["id"], "strict_verification")
        for outcome in ("success", "skipped", "failure", "cancelled", ""):
            result = subprocess.run(["bash", "-euc", summary["run"]], capture_output=True,
                                    env=dict(VERIFICATION=outcome))
            self.assertEqual(result.returncode == 0, outcome == "success")
        for flag in ("--state-dir", "--gates-dir", "--w08-matrix-path", "--render-root",
                     "--trust-roots", "--m14-report", "--full-zip"):
            self.assertIn(flag, verify["run"])

        for w10, extract, lab, cavity in ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0),
                                        (0, 0, 0, 1), (0, 0, 0, 0)):
            with self.subTest(w10=w10, extract=extract, lab=lab, cavity=cavity), tempfile.TemporaryDirectory() as tmp:
                python = Path(tmp, "python")
                python.write_text('#!/bin/bash\n'
                                  'echo "$PWD $*" >> "$CALLS"\n'
                                  'case "$*" in\n'
                                  '  *w10_final_release_acceptance.py*) exit "$W10";;\n'
                                  '  *zipfile*) exit "$EXTRACT";;\n'
                                  '  *pruefen.py*) exit "$LAB";;\n'
                                  '  *test_figures.py*) exit "$CAVITY";;\n'
                                  '  *) exit 99;;\nesac\n')
                python.chmod(0o700)
                calls = Path(tmp, "calls")
                result = subprocess.run(["bash", "-euc", verify["run"]], capture_output=True,
                                        env=dict(PATH=tmp + os.pathsep + os.defpath, RUNNER_TEMP=tmp,
                                                 CALLS=str(calls), W10=str(w10), EXTRACT=str(extract),
                                                 LAB=str(lab), CAVITY=str(cavity)))
                self.assertEqual(result.returncode, int(any((w10, extract, lab, cavity))))
                commands = calls.read_text().splitlines()
                archive = str(Path(tmp, "argesim-release-evidence", "ARGESIM_Full_Rechenlabor.zip"))
                self.assertIn(f"--full-zip {archive}", commands[0])
                self.assertIn(f"--trust-roots {tmp}/argesim-release-trust-roots.json", commands[0])
                self.assertIn("--execute", commands[0])
                self.assertEqual(len(commands), 1 if w10 else 2 if extract else 3 if lab else 4)
                if not w10:
                    self.assertIn(f"-m zipfile -e {archive}", commands[1])
                if not (w10 or extract):
                    self.assertTrue(commands[2].startswith(tmp + "/argesim-lab."))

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
