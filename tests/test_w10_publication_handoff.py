"""Exercise the W10 handoff with inert producer files and no signing keys."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import scripts
from scripts import release_archive_guard as guard
from scripts import run_quality_gates
from tools.review_workflows import w10_final_release_acceptance as w10

PDFS = tuple(Path(path).name for _, path in w10.w08_pdf_page_audit.VOLUME_PDFS)
OUTPUTS = w10.REQUIRED_BUCHSTAND_OUTPUTS
MANIFEST = "ARGESIM_Buchstand.json"
sha256 = w10.common.sha256_file


class TestW10PublicationHandoff(unittest.TestCase):
    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory(prefix="argesim-w10-handoff-")
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.root = self.scratch / "checkout"
        self.docs = self.root / "docs"
        self.docs.mkdir(parents=True)
        self.git("init", "-q")
        self.source_file = self.root / "source.txt"
        self.source_file.write_bytes(b"approved fixture source\n")
        self.source = self.commit("source")
        self.gates = self.scratch / "gates"
        self.publication = self.gates / "publication_report.json"
        stage = self.scratch / "producer-output"
        self.outputs = {}

        def fake_step(name, command, **kwargs):
            stdout = ""
            if name == "canonical_book_build":
                for output in OUTPUTS:
                    (stage / output).write_bytes(f"inert {output}\n".encode("ascii"))
                self.outputs = {output: sha256(stage / output) for output in OUTPUTS}
                w10.common.write_json_ascii(stage / MANIFEST, {"edition": "v12.0", "outputs_sha256": self.outputs})
                stdout = "fixture producer output\n" + json.dumps({
                    "source_commit": self.source,
                    "manifest_sha256": sha256(stage / MANIFEST),
                    "outputs_sha256": self.outputs,
                    "pdf_sha256": {name: self.outputs[name] for name in PDFS},
                })
            return {"name": name, "command": command, "status": "PASS", "exit_code": 0,
                    "duration_s": 0.0, "stdout_tail": stdout}

        producer = SimpleNamespace(
            ALL_PDFS=PDFS, PDF=PDFS[-1], DISTRIBUTION_OUTPUTS=OUTPUTS, RECORD=MANIFEST,
            sha256=sha256, output_hashes=lambda path: {output: sha256(path / output) for output in OUTPUTS},
        )
        with (
            mock.patch.object(scripts, "build_studienbuch", producer, create=True),
            mock.patch.object(run_quality_gates, "ROOT", self.root),
            mock.patch.object(run_quality_gates, "_git_commit", return_value=self.source),
            mock.patch.object(run_quality_gates, "resolve_toolchain", return_value={
                "python": sys.executable, "xelatex": "inert", "local_pymupdf": True, "docker": None,
            }),
            mock.patch.object(run_quality_gates, "_run_step", side_effect=fake_step) as steps,
        ):
            code, self.report = run_quality_gates.execute_gate(
                "publication", out_dir=self.gates, publication_stage=stage
            )
        self.assertEqual(code, 0, self.report)
        self.assertEqual(steps.call_count, 5)
        self.original = self.publication.read_bytes()
        shutil.copytree(stage, self.docs, dirs_exist_ok=True)
        self.candidate = self.commit("artifacts")
        self.state = self.scratch / "state"
        w10.common.write_json_ascii(self.state / "findings" / "findings_db_v11.json", {"findings": []})
        self.full_zip = self.scratch / "full.zip"
        self.full_zip.write_bytes(b"inert full archive\n")
        self.m14 = self.scratch / "m14.json"
        self.set_candidate_evidence(self.candidate)

    def git(self, *args: str) -> bytes:
        return guard.git(self.root, "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
                         "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args)

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD").decode("ascii").strip()

    def set_candidate_evidence(self, candidate: str) -> None:
        m14_gates = {f"A{i:02d}": {"status": "PASS"} for i in range(1, 12)}
        full_sha = sha256(self.full_zip)
        m14_gates["A08"]["evidence"] = {"variants": {
            "core": {"sha256": self.outputs["ARGESIM_Bachelor_Rechenlabor.zip"]}, "full": {"sha256": full_sha},
        }}
        w10.common.write_json_ascii(self.m14, {"commit": self.source, "status": "PASS", "gates": m14_gates})
        self.signed_ext = {"m14_offline_acceptance.json": sha256(self.m14),
                           "ARGESIM_Full_Rechenlabor.zip": full_sha,
                           w10.PUBLICATION_GATE_EVIDENCE: sha256(self.publication)}
        for gate in w10.REQUIRED_GATES_1_TO_5[:-1]:
            path = self.gates / f"{gate}_report.json"
            w10.common.write_json_ascii(path, {"git_commit": candidate, "gate": gate, "exit_code": 0, "status": "PASS"})
            self.signed_ext[f"gates_1_to_5_{gate}"] = sha256(path)

    def verdict(self, *, verified=True, didactic_pass=True, dry_run=False):
        matrix = {"editions": {edition: {"pdf_sha256": self.outputs[Path(path).name]}
                               for edition, path in w10.w08_pdf_page_audit.VOLUME_PDFS}}
        status = "PASS" if didactic_pass else "FAIL"
        didactic = {"overall_status": status, "gates": {"G-DID-08": {
            "status": status, "checks": {"w08_coverage_matrix": matrix},
        }}}
        with (
            mock.patch.object(w10.common, "check_admission", return_value={"admitted": True}),
            mock.patch.object(w10, "_check_adversarial_signoffs", return_value={
                "ok": verified, "signed_external_sha256": self.signed_ext,
            }) as signoffs,
            mock.patch.object(w10.run_didactic_gates, "evaluate_all_gates", return_value=didactic) as gates,
        ):
            result = w10.run_w10(root=self.root, gates_dir=self.gates, state_dir=self.state,
                                 m14_report=self.m14, full_zip=self.full_zip, dry_run=dry_run)
        self.assertEqual(signoffs.call_args.args[2], result["commit_sha"])
        self.assertEqual(gates.call_args.kwargs["root"], self.root)
        self.assertEqual(gates.call_args.kwargs["dry_run"], dry_run)
        return result

    def assert_rejected(self, reason: str) -> None:
        verdict = self.verdict()
        gate = verdict["gates_1_to_5"]
        self.assertIsNone(gate["publication_handoff"], gate)
        self.assertFalse(gate["ok"], gate)
        self.assertIn(reason, "\n".join(gate["errors"]))
        self.assertEqual(verdict["release_verdict"], "FAIL")

    def check_same_head_schema(self, report):
        w10.common.write_json_ascii(self.publication, report)
        return w10._check_gates_1_to_5(
            self.root, self.source, gates_dir=self.gates,
            buchstand=w10._check_buchstand(self.root), signoffs={},
        )

    def test_same_head_publication_receipt_schema(self) -> None:
        self.set_candidate_evidence(self.source)
        gate = self.check_same_head_schema(self.report)
        self.assertTrue(gate["ok"], gate)
        self.assertIsNone(gate["publication_handoff"], gate)

        digest_fields = ("manifest_sha256", "outputs_sha256", "pdf_sha256")
        for absent in (*((field,) for field in digest_fields), digest_fields):
            with self.subTest(absent=absent):
                report = {key: value for key, value in self.report.items() if key not in absent}
                gate = self.check_same_head_schema(report)
                self.assertFalse(gate["ok"], gate)
                self.assertIn("Gate publication: publication report digests disagree with the producer receipt",
                              gate["errors"])

    def test_embedded_receipt_identifies_producer_without_outer_metadata(self) -> None:
        receipt_output = self.report["steps"][0]["stdout_tail"]
        report = {"steps": [{"stdout_tail": receipt_output}]}
        self.assertFalse(w10._is_legacy_publication_report(report))

    def test_same_head_requires_positive_pre_receipt_steps(self) -> None:
        self.set_candidate_evidence(self.source)
        legacy = {"gate": "publication", "git_commit": self.source, "status": "PASS", "exit_code": 0}
        for fields in ({}, {"steps": []}, {"steps": None}, {"steps": [{}, {}]}):
            with self.subTest(fields=fields):
                gate = self.check_same_head_schema({**legacy, **fields})
                self.assertFalse(gate["ok"], gate)

    def test_same_head_accepts_pre_receipt_report_formats(self) -> None:
        self.set_candidate_evidence(self.source)
        legacy = {"gate": "publication", "git_commit": self.source, "status": "PASS", "exit_code": 0}

        def step(name, command, stdout=""):
            return {"name": name, "command": command, "stdout_tail": stdout, "status": "PASS", "exit_code": 0}

        for mode, pdfs in (("docker", PDFS[-1:]), ("docker", PDFS), ("native", PDFS)):
            with self.subTest(mode=mode, pdf_count=len(pdfs)):
                docker = ["/usr/bin/docker", "run", "--rm", "-v", "/checkout:/work:ro"]
                image_python = ["argesim-book-toolchain:trixie", "python3"]
                python = ["/usr/bin/python3"]
                verify_pdf = ["scripts/build_studienbuch.py", "--verify-pdf"]
                if len(pdfs) == 1:  # f5a546d
                    steps = [step("verify_published_pdf_docker", docker + image_python + verify_pdf)]
                    render = python
                    stage, pages, renderer = "/checkout/docs", "1-5", "--docker-pymupdf"
                else:  # 06a3f49 and the corresponding native branch of its runner
                    verify = docker + ["-w", "/work"] + image_python if mode == "docker" else python
                    steps = [
                        step(f"verify_published_pdf_{mode}", verify + verify_pdf + ["--volume", "all"]),
                        step("canonical_book_build", python + ["/checkout/book/build/build_books.py",
                             "--output-dir", "/staged"], "Book build PASS (built=4, skipped=[])\n"),
                    ]
                    render = (docker + ["-v", "/staged:/stage_out:ro", "-w", "/work"] + image_python
                              if mode == "docker" else python)
                    stage, pages, renderer = ("/stage_out" if mode == "docker" else "/staged"), "all", "--pymupdf"
                steps.extend(
                    step(f"pdf_visual_text_check_{Path(name).stem}",
                         render + ["scripts/render_pdf_pages.py", f"{stage}/{name}", "--pages", pages,
                                   "--dpi", "72", "--require-german-umlauts", renderer],
                         "PDF render/check PASS: 1 page(s), 0 blank, 0 edge-clipped, NFC clean.\n")
                    for name in pdfs
                )
                gate = self.check_same_head_schema({**legacy, "steps": steps})
                self.assertTrue(gate["ok"], gate)
                self.assertIsNone(gate["publication_handoff"], gate)

    def test_same_head_outer_source_commit_must_match_git_commit(self) -> None:
        self.set_candidate_evidence(self.source)
        gate = self.check_same_head_schema({**self.report, "source_commit": self.source})
        self.assertTrue(gate["ok"], gate)
        for wrong_source in (self.candidate, None):
            with self.subTest(source_commit=wrong_source):
                gate = self.check_same_head_schema({**self.report, "source_commit": wrong_source})
                self.assertFalse(gate["ok"], gate)
                self.assertIn("Gate publication: publication report source_commit must match git_commit", gate["errors"])

    def test_child_outer_source_commit_must_match_git_commit(self) -> None:
        for source in (self.source, self.candidate, None):
            with self.subTest(source_commit=source):
                w10.common.write_json_ascii(self.publication, {**self.report, "source_commit": source})
                self.signed_ext[w10.PUBLICATION_GATE_EVIDENCE] = sha256(self.publication)
                if source == self.source:
                    verdict = self.verdict()
                    self.assertEqual(verdict["release_verdict"], "PASS", verdict)
                    self.assertEqual(verdict["gates_1_to_5"]["publication_handoff"]["source_commit"], self.source)
                else:
                    self.assert_rejected("publication report source_commit must match git_commit")

    def test_m14_names_and_publication_source_are_required(self) -> None:
        baseline = json.loads(self.m14.read_text(encoding="ascii"))

        def check(data, gates_1_5=None):
            w10.common.write_json_ascii(self.m14, data)
            if gates_1_5 is None:
                gates_1_5 = {"publication_handoff": {"source_commit": self.source}}
            result = w10._check_external_evidence_binding(
                root=self.root, candidate_sha=self.candidate, buchstand={"artifact_sha256": self.outputs},
                signoffs={}, gates_1_5=gates_1_5,
                m14_report=self.m14, full_zip=self.full_zip, dry_run=False,
            )
            # No signatures are supplied in this metadata test.
            self.assertFalse(result["ok"])
            return [e for e in result["errors"] if e.startswith("M14 ")]

        self.assertEqual(check(baseline), [])
        variants = baseline["gates"]["A08"]["evidence"]["variants"]
        malformed = [
            [],
            {"variants": None},
            {"variants": {**variants, "core": []}},
            {"variants": {**variants, "full": 5}},
        ]
        for evidence in malformed:
            with self.subTest(evidence=evidence):
                gate = {**baseline["gates"]["A08"], "evidence": evidence}
                data = {**baseline, "gates": {**baseline["gates"], "A08": gate}}
                self.assertIn("M14 report A08 requires core and full variant objects", check(data))
        for name in sorted(baseline["gates"]):
            with self.subTest(missing=name):
                gates = dict(baseline["gates"])
                gates["A12"] = gates.pop(name)
                self.assertIn("M14 report must include all 11 acceptance gates (A01..A11)",
                              check({**baseline, "gates": gates}))
        self.assertIn("M14 archive source must match the publication source",
                      check({**baseline, "commit": self.candidate}))
        self.assertIn("M14 archive source must match the publication source",
                      check(baseline, gates_1_5={"publication_handoff": None}))
        self.assertEqual(check({**baseline, "commit": self.candidate},
                               gates_1_5={"publication_handoff": None}), [])
        with mock.patch.object(w10.common, "git_is_ancestor") as ancestry:
            self.assertIn("M14 report missing 40-hex archive_source_commit ('commit')",
                          check({**baseline, "commit": "z" * 40}))
            ancestry.assert_not_called()

    def test_original_report_binds_at_direct_artifact_child(self) -> None:
        verdict = self.verdict()
        self.assertEqual(verdict["release_verdict"], "PASS", verdict)
        self.assertEqual(verdict["gates_1_to_5"]["publication_handoff"], {
            "status": "bound", "source_commit": self.source, "candidate_commit": self.candidate,
            "report_sha256": self.signed_ext[w10.PUBLICATION_GATE_EVIDENCE],
            "manifest_sha256": self.report["manifest_sha256"],
        })
        self.assertEqual(self.publication.read_bytes(), self.original)
        for options in ({"didactic_pass": False}, {"dry_run": True}):
            with self.subTest(options=options):
                held = self.verdict(**options)
                self.assertTrue(held["gates_1_to_5"]["ok"])
                self.assertEqual(held["release_verdict"], "FAIL")
        self.full_zip.write_bytes(b"another full archive\n")
        held = self.verdict()
        self.assertTrue(held["gates_1_to_5"]["ok"])
        self.assertFalse(held["external_evidence_binding"]["ok"])
        self.assertEqual(held["release_verdict"], "FAIL")

    def test_unverified_altered_missing_or_linked_report_fails(self) -> None:
        unverified = self.verdict(verified=False)
        self.assertIsNone(unverified["gates_1_to_5"]["publication_handoff"])
        self.assertEqual(unverified["release_verdict"], "FAIL")
        self.publication.write_bytes(self.original + b"\n")
        self.assert_rejected("verified candidate signoffs")
        w10.common.write_json_ascii(self.publication, {**self.report, "git_commit": self.candidate})
        relabelled = self.verdict()
        self.assertFalse(relabelled["external_evidence_binding"]["ok"])
        self.assertEqual(relabelled["release_verdict"], "FAIL")
        self.signed_ext[w10.PUBLICATION_GATE_EVIDENCE] = sha256(self.publication)
        self.assert_rejected("producer receipt must bind")
        self.publication.unlink()
        self.assert_rejected("Missing gate report")
        detached = self.scratch / "other-report.json"
        detached.write_bytes(self.original)
        self.publication.symlink_to(detached)
        self.assert_rejected("without symlinks or traversal")

    def test_authenticated_report_requires_consistent_successful_producer_output(self) -> None:
        for change, error in (
            ({"git_commit": "f" * 40}, "Git cat-file failed"),
            ({"status": "FAIL"}, "expected 'PASS'"),
            ({"dry_run": True}, "dry run does not count"),
            ({"manifest_sha256": "0" * 64}, "digests disagree"),
            ({"steps": self.report["steps"] + self.report["steps"][:1]}, "one successful producer"),
        ):
            with self.subTest(change=change.keys()):
                w10.common.write_json_ascii(self.publication, {**self.report, **change})
                self.signed_ext[w10.PUBLICATION_GATE_EVIDENCE] = sha256(self.publication)
                self.assert_rejected(error)
        steps = self.report["steps"]
        receipt = json.loads(steps[0]["stdout_tail"].splitlines()[-1])
        for key, value in (("source_commit", self.candidate), ("outputs_sha256", {}), ("pdf_sha256", {})):
            with self.subTest(receipt_field=key):
                producer = {**steps[0], "stdout_tail": json.dumps({**receipt, key: value})}
                w10.common.write_json_ascii(self.publication, {**self.report, "steps": [producer, *steps[1:]]})
                self.signed_ext[w10.PUBLICATION_GATE_EVIDENCE] = sha256(self.publication)
                self.assert_rejected("producer receipt must bind")

    def test_no_other_gate_may_use_source_commit(self) -> None:
        for gate in w10.REQUIRED_GATES_1_TO_5[:-1]:
            with self.subTest(gate=gate):
                self.set_candidate_evidence(self.candidate)
                path = self.gates / f"{gate}_report.json"
                w10.common.write_json_ascii(path, {"git_commit": self.source, "gate": gate, "exit_code": 0, "status": "PASS"})
                self.signed_ext[f"gates_1_to_5_{gate}"] = sha256(path)
                verdict = self.verdict()
                self.assertIn(f"Gate {gate}: git_commit must match candidate HEAD", verdict["gates_1_to_5"]["errors"])
                self.assertEqual(verdict["release_verdict"], "FAIL")

    def test_wrong_parent_and_merge_fail(self) -> None:
        self.git("commit", "--allow-empty", "-qm", "intervening commit")
        self.set_candidate_evidence(guard.repository_head(self.root))
        self.assert_rejected("sole direct parent")
        tree = self.git("rev-parse", "HEAD^{tree}").decode("ascii").strip()
        merge = self.git("commit-tree", tree, "-p", self.source, "-p", self.candidate, "-m", "merge").decode("ascii").strip()
        self.git("checkout", "-q", "--detach", merge)
        self.set_candidate_evidence(merge)
        self.assert_rejected("sole direct parent")

    def test_source_change_on_disk_or_in_child_fails(self) -> None:
        extra = self.root / "extra.txt"
        extra.write_bytes(b"untracked fixture source\n")
        self.assert_rejected("worktree must be clean")
        extra.unlink()
        self.source_file.write_bytes(b"extra source change\n")
        self.assert_rejected("worktree must be clean")
        self.git("commit", "-aqm", "artifact and source changes", "--amend")
        self.set_candidate_evidence(guard.repository_head(self.root))
        self.assert_rejected("only publication artifacts")

    def test_missing_or_changed_worktree_artifacts_fail(self) -> None:
        for name in (MANIFEST, *OUTPUTS):
            with self.subTest(name=name):
                path = self.docs / name
                original = path.read_bytes()
                path.unlink()
                self.assert_rejected("Buchstand must validate")
                path.write_bytes(original + b"\n")
                reason = "producer receipt must bind" if name == MANIFEST else "Buchstand must validate"
                self.assert_rejected(reason)
                path.write_bytes(original)

    def test_git_blob_must_exist_be_regular_and_match_worktree(self) -> None:
        name = PDFS[0]
        path = self.docs / name
        original = path.read_bytes()
        for mode, reason in (("missing", "Git tree is missing"), ("changed", "differs from candidate Git blob"),
                             ("symlink", "regular non-executable Git blob"), ("executable", "regular non-executable Git blob")):
            with self.subTest(mode=mode):
                self.git("checkout", "-qf", "--detach", self.candidate)
                if mode == "missing":
                    path.unlink()
                elif mode == "changed":
                    path.write_bytes(b"different Git artifact\n")
                elif mode == "symlink":
                    path.unlink()
                    path.symlink_to(PDFS[1])
                else:
                    path.chmod(0o755)
                self.git("add", "--", str(path.relative_to(self.root)))
                self.git("commit", "--amend", "-q", "--no-edit")
                self.set_candidate_evidence(guard.repository_head(self.root))
                path.unlink(missing_ok=True)
                path.write_bytes(original)
                self.assert_rejected(reason)

    def test_link_with_matching_worktree_bytes_fails(self) -> None:
        path = self.docs / PDFS[0]
        moved = path.with_suffix(".copy")
        path.rename(moved)
        path.symlink_to(moved.name)
        self.assert_rejected("without symlinks or traversal")
