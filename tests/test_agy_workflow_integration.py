"""Integration tests for native AGY skills, dispatch_workflow, and W09 main delta orchestration."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.review_workflows import (  # noqa: E402
    common,
    dispatch_workflow,
    resource_controller,
    run_didactic_gates,
    w09_main_delta_review,
)


def _sample_rc(mem_gib: float = 3.5) -> dict[str, Any]:
    kib = resource_controller.KIB_PER_GIB
    return {
        "mem_total_kib": int(8 * kib),
        "mem_free_kib": int(1.5 * kib),
        "mem_available_kib": int(mem_gib * kib),
        "mem_available_gib": mem_gib,
        "mem_free_gib": 1.5,
        "swap_total_kib": int(kib),
        "swap_free_kib": int(0.9 * kib),
        "swap_used_gib": 0.1,
        "swap_total_gib": 1.0,
        "cpu": {"logical_cpus": 4, "physical_cores": 2},
        "pressure": {"memory": None, "cpu": None, "io": None},
        "vmstat": {
            "pswpin": 0,
            "pswpout": 0,
            "oom_kill": 0,
            "pswpin_delta": 0,
            "pswpout_delta": 0,
            "oom_kill_delta": 0,
            "pswpin_per_s": 0.0,
            "pswpout_per_s": 0.0,
            "interval_s": 0.0,
        },
    }


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_mini_repo(repo: Path) -> dict[str, str]:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test User")

    (repo / "book" / "canonical" / "band1").mkdir(parents=True)
    (repo / "book" / "canonical" / "band2").mkdir(parents=True)
    (repo / "book" / "canonical" / "appendices").mkdir(parents=True)
    (repo / "book" / "figures" / "band1").mkdir(parents=True)
    (repo / "docs" / "quality" / "grand_revision" / "traceability" / "manifests").mkdir(parents=True)
    (repo / "docs" / "quality" / "didactic_excellence" / "findings").mkdir(parents=True)

    (repo / "book" / "canonical" / "preamble.tex").write_text("% preamble\n", encoding="ascii")
    (repo / "book" / "canonical" / "band1" / "00_frontmatter.tex").write_text("% fm1\n", encoding="ascii")
    (repo / "book" / "canonical" / "band1" / "ch01_a.tex").write_text("\\chapter{A}\n", encoding="ascii")
    (repo / "book" / "canonical" / "band1" / "ch02_b.tex").write_text("\\chapter{B}\n", encoding="ascii")
    (repo / "book" / "canonical" / "band2" / "ch11_c.tex").write_text("\\chapter{C}\n", encoding="ascii")
    (repo / "book" / "canonical" / "appendices" / "appE_band1_loesungen.tex").write_text(
        "\\section{Sol}\n", encoding="ascii"
    )
    (repo / "book" / "figures" / "figure_registry.csv").write_text(
        "figure_id,generator_script,input_data_paths,traceability_id,band,chapter,print_width_pt,print_height_pt,visual_check_status\n"
        "fig_I_01,book/figures/band1/gen.py,data/c01.json,fig:I_01,band1,I.1,400,250,pass\n",
        encoding="ascii",
    )
    (repo / "docs" / "quality" / "grand_revision" / "didactic_graph.json").write_text(
        json.dumps(
            {
                "chapters": [
                    {
                        "chapter_id": "I.1",
                        "band": "I",
                        "canonical_file": "book/canonical/band1/ch01_a.tex",
                        "unlocks": ["I.2"],
                        "linked_labs": ["labs/core_bachelor"],
                        "argesim_benchmarks": ["C01"],
                    },
                    {
                        "chapter_id": "I.2",
                        "band": "I",
                        "canonical_file": "book/canonical/band1/ch02_b.tex",
                        "unlocks": ["II.1"],
                        "linked_labs": [],
                        "argesim_benchmarks": [],
                    },
                    {
                        "chapter_id": "II.1",
                        "band": "II",
                        "canonical_file": "book/canonical/band2/ch11_c.tex",
                        "unlocks": [],
                        "linked_labs": [],
                        "argesim_benchmarks": [],
                    },
                ]
            }
        ),
        encoding="ascii",
    )
    (repo / "docs" / "quality" / "didactic_excellence" / "findings" / "findings_db_v11.json").write_text(
        json.dumps(
            {
                "findings": [
                    {
                        "finding_id": "F-REG-01",
                        "reviewer_id": "reviewer_a_math",
                        "reviewer_role": "Mathematical Rigor",
                        "reviewer_model": "claude-opus-5-5-high",
                        "reviewed_commit": "1234567",
                        "volume": "band1",
                        "chapter_id": "I.1",
                        "section_id": "sec:1",
                        "pdf_page": 1,
                        "source_path": "book/canonical/band1/ch01_a.tex",
                        "source_line_start": 1,
                        "source_line_end": 1,
                        "category": "mathematical_rigor",
                        "severity": "P1",
                        "problem": "Original verified finding on ch01_a.tex",
                        "evidence": "Line 1 evidence",
                        "impact_on_learning": "Blocks comprehension",
                        "proposed_correction": "Fix line 1",
                        "acceptance_criteria": "Verified line 1",
                        "verification_method": "W01",
                        "status": "verified",
                        "fixing_commit": "1234567",
                        "verification_commit": "2345678",
                    }
                ]
            }
        ),
        encoding="ascii",
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "base")
    base_sha = _git(repo, "rev-parse", "HEAD")

    # Commit 2: edit ch01_a.tex -> transitive I.1 -> I.2 -> II.1 + regression finding F-REG-01
    (repo / "book" / "canonical" / "band1" / "ch01_a.tex").write_text(
        "\\chapter{A updated}\n", encoding="ascii"
    )
    _git(repo, "add", "book/canonical/band1/ch01_a.tex")
    _git(repo, "commit", "-m", "edit ch01")
    edit_sha = _git(repo, "rev-parse", "HEAD")

    # Commit 3: rename ch02_b.tex, delete preamble/unused, add unmapped script
    (repo / "book" / "canonical" / "band1" / "ch02_b.tex").rename(
        repo / "book" / "canonical" / "band1" / "ch02_b_renamed.tex"
    )
    (repo / "book" / "canonical" / "band1" / "00_frontmatter.tex").unlink()
    (repo / "custom_tool.py").write_text("print('fallback')\n", encoding="ascii")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "rename delete unmapped")
    rename_sha = _git(repo, "rev-parse", "HEAD")

    # Branch off base_sha to test non-ancestor rejection
    _git(repo, "checkout", "-b", "side_branch", base_sha)
    (repo / "side.txt").write_text("side\n", encoding="ascii")
    _git(repo, "add", "side.txt")
    _git(repo, "commit", "-m", "side")
    side_sha = _git(repo, "rev-parse", "HEAD")
    _git(repo, "checkout", "-f", rename_sha)

    return {
        "base": base_sha,
        "edit": edit_sha,
        "rename": rename_sha,
        "side": side_sha,
    }


class TestNativeSkillsAndDispatcher(unittest.TestCase):
    def setUp(self) -> None:
        common.reset_admission_controller()
        disk_base = resource_controller.resolve_disk_tmpdir()
        self._env_tmpdir = tempfile.TemporaryDirectory(
            prefix="argesim-agy-env-", dir=disk_base
        )
        self._test_tmp = Path(self._env_tmpdir.name)
        self._state_file = self._test_tmp / "rc_state.json"
        self._env_patcher = mock.patch.dict(
            os.environ,
            {"ARGESIM_RESOURCE_STATE_FILE": str(self._state_file)},
        )
        self._env_patcher.start()

    def tearDown(self) -> None:
        common.reset_admission_controller()
        self._env_patcher.stop()
        self._env_tmpdir.cleanup()

    def test_native_skills_registered_and_pure_ascii(self) -> None:
        skills_dir = ROOT / ".agents" / "skills"
        expected = {
            "w01-chapter-audit",
            "w02-leitbeispiel-continuity",
            "w03-math-reconstruction",
            "w04-blind-algo-reconstruction",
            "w05-figure-audit",
            "w06-laboratory-audit",
            "w07-review-fix-reverify",
            "w08-pdf-page-audit",
            "w09-main-delta-review",
            "w10-release-acceptance",
            "didactic-gates",
        }
        present = {p.name for p in skills_dir.iterdir() if p.is_dir()}
        self.assertTrue(expected.issubset(present), f"Missing skills: {expected - present}")
        for name in expected:
            skill_md = skills_dir / name / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing {skill_md}")
            raw = skill_md.read_bytes()
            common.assert_ascii_bytes(raw, skill_md.as_posix())
            text = raw.decode("ascii")
            self.assertIn(f"name: {name}", text)
            self.assertIn("description:", text)

    def test_dispatch_cli_help_and_parameter_validation(self) -> None:
        env = resource_controller.build_controlled_env(
            tmpdir=self._test_tmp / "cli_tmp",
            extra_env={"ARGESIM_RESOURCE_STATE_FILE": str(self._state_file)},
        )
        help_proc = subprocess.run(
            [sys.executable, "tools/review_workflows/dispatch_workflow.py", "--help"],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(help_proc.returncode, 0, help_proc.stderr)
        for flag in (
            "--workflow",
            "--chapter",
            "--role",
            "--base",
            "--head",
            "--gate",
            "--resume-run",
            "--review-mode",
            "--dry-run",
            "--execute",
        ):
            self.assertIn(flag, help_proc.stdout)

        bad_role = subprocess.run(
            [
                sys.executable,
                "tools/review_workflows/dispatch_workflow.py",
                "--workflow",
                "W01",
                "--role",
                "nonexistent_role",
            ],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertNotEqual(bad_role.returncode, 0)

    def test_no_false_acceptance_rejects_exit0_only_and_metadata_only(self) -> None:
        # Exit 0 with empty response must be rejected
        ok1, reasons1 = common.verify_review_substantive_evidence(
            {
                "mode": "executed",
                "returncode": 0,
                "stdout": json.dumps({"status": "SUCCESS", "response": ""}),
            }
        )
        self.assertFalse(ok1)
        self.assertTrue(reasons1)

        # Exit 0 with denied_actions must be rejected
        ok2, reasons2 = common.verify_review_substantive_evidence(
            {
                "mode": "executed",
                "returncode": 0,
                "stdout": json.dumps(
                    {
                        "status": "SUCCESS",
                        "response": "Tried to inspect file",
                        "denied_actions": [{"action": "read_file"}],
                    }
                ),
            }
        )
        self.assertFalse(ok2)
        self.assertTrue(any("Denied tool actions" in r for r in reasons2))

        # Explicit metadata_only=True must be rejected
        ok3, _ = common.verify_review_substantive_evidence(
            {
                "mode": "executed",
                "returncode": 0,
                "metadata_only": True,
                "response": "A" * 100,
            }
        )
        self.assertFalse(ok3)

        # Dry run cannot satisfy substantive evidence
        ok4, _ = common.verify_review_substantive_evidence({"mode": "dry_run"})
        self.assertFalse(ok4)

        # Valid substantive review passes
        ok5, reasons5 = common.verify_review_substantive_evidence(
            {
                "mode": "executed",
                "returncode": 0,
                "stdout": json.dumps(
                    {
                        "status": "SUCCESS",
                        "response": (
                            "Verified book/canonical/band1/ch05_ode_explizit.tex lines 258 and 511: "
                            "modified Hamiltonian bounded oscillation holds for 0 < h*omega < 2."
                        ),
                    }
                ),
            }
        )
        self.assertTrue(ok5, reasons5)

    def test_role_dispatch_sandbox_and_checkpoint_resume_on_resource_denial(self) -> None:
        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-disp-", dir=disk_base) as tmp:
            tpath = Path(tmp)
            runs_dir = tpath / "runs"

            # 1) RED controller defers execution and saves resumable checkpoint
            red_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc(0.4)
            )
            deferred = dispatch_workflow.dispatch_workflow(
                workflow="W01",
                root=ROOT,
                runs_dir=runs_dir,
                chapters=["I.5"],
                roles=["reviewer_a_math"],
                review_mode="agy_headless",
                execute=True,
                tmpdir=tpath / "scratch",
                controller=red_ctrl,
            )
            self.assertEqual(deferred["status"], "resource_deferred")
            self.assertTrue(deferred["resumable"])
            self.assertFalse(deferred["substantive_evidence_verified"])
            cp_path = Path(deferred["checkpoint_path"])
            self.assertTrue(cp_path.is_file())

            # 2) Recover to GREEN and resume same run_id using a controlled specialist adapter
            green_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc(3.5)
            )

            def fake_exec(**kwargs: Any) -> dict[str, Any]:
                cmd = common.build_agy_command(
                    kwargs["role"],
                    kwargs["prompt"],
                    read_only=True,
                    allow_read_file=True,
                    add_dirs=[kwargs["root"]],
                )
                return {
                    "mode": "executed",
                    "agent": kwargs["role"],
                    "command": cmd,
                    "returncode": 0,
                    "read_only_enforced": True,
                    "stdout": json.dumps(
                        {
                            "status": "SUCCESS",
                            "response": (
                                "Verified ch05_ode_explizit.tex lines 258-522: PASS across 15 criteria."
                            ),
                        }
                    ),
                }

            resumed = dispatch_workflow.dispatch_workflow(
                root=ROOT,
                runs_dir=runs_dir,
                resume_run_id=deferred["run_id"],
                execute=True,
                tmpdir=tpath / "scratch",
                controller=green_ctrl,
                specialist_executor=fake_exec,
            )
            self.assertEqual(resumed["status"], "pass", resumed)
            self.assertEqual(resumed["run_id"], deferred["run_id"])
            self.assertTrue(resumed["substantive_evidence_verified"])
            rev = resumed["specialist_reviews"]["reviewer_a_math"]
            self.assertIn("--sandbox", rev["command"])
            self.assertIn("--mode", rev["command"])
            self.assertIn("plan", rev["command"])
            self.assertTrue((runs_dir / deferred["run_id"] / "specialist_reviewer_a_math.json").is_file())

    def test_local_deterministic_with_roles_never_reports_substantive_verified(self) -> None:
        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-locdet-", dir=disk_base) as tmp:
            tpath = Path(tmp)
            green_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc(3.5)
            )
            res = dispatch_workflow.dispatch_workflow(
                workflow="W01",
                root=ROOT,
                runs_dir=tpath / "runs",
                chapters=["I.5"],
                roles=["reviewer_a_math"],
                review_mode="local_deterministic",
                execute=True,
                tmpdir=tpath / "scratch",
                controller=green_ctrl,
            )
            self.assertEqual(res["status"], "pass")
            self.assertFalse(res["substantive_evidence_verified"])
            self.assertEqual(
                res["specialist_reviews"]["reviewer_a_math"]["mode"],
                "dry_run",
            )

    def test_dispatch_workflow_explicit_controller_overrides_global_for_inner_workflows(self) -> None:
        red_ctrl = resource_controller.AdmissionController(
            sampler=lambda: _sample_rc(0.4)
        )
        green_ctrl = resource_controller.AdmissionController(
            sampler=lambda: _sample_rc(3.5)
        )
        common.reset_admission_controller(red_ctrl)
        res = dispatch_workflow.dispatch_workflow(
            workflow="W01",
            root=ROOT,
            runs_dir=self._test_tmp / "runs_override",
            chapters=["I.5"],
            review_mode="local_deterministic",
            execute=True,
            tmpdir=self._test_tmp / "scratch_override",
            controller=green_ctrl,
        )
        self.assertEqual(res["status"], "pass", res)
        self.assertEqual(res["workflow_report"]["status"], "pass")
        self.assertIs(common.get_admission_controller(), red_ctrl)

    def test_w04_blind_workspace_stages_only_requested_agent_and_all_bundles(self) -> None:
        from tools.review_workflows import w04_algorithm_reconstruction

        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-w04blind-", dir=disk_base) as tmp:
            tpath = Path(tmp)
            green_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc(3.5)
            )
            observed: dict[str, Any] = {}

            def inspect_exec(**kwargs: Any) -> dict[str, Any]:
                cwd = Path(kwargs["cwd"]).resolve()
                add_dirs = [Path(d).resolve() for d in kwargs["add_dirs"]]
                observed["cwd"] = cwd
                observed["add_dirs"] = add_dirs
                observed["blind_bundle_dirs"] = list(kwargs.get("blind_bundle_dirs", []))
                observed["prompt"] = kwargs["prompt"]
                observed["staged_agents"] = sorted(
                    p.name for p in (cwd / ".agents" / "agents").iterdir()
                )
                observed["top_entries"] = sorted(p.name for p in cwd.iterdir())
                observed["iso_violations"] = w04_algorithm_reconstruction.verify_blind_bundle_isolation(
                    cwd / "bundles"
                )
                return {
                    "mode": "executed",
                    "agent": kwargs["role"],
                    "returncode": 0,
                    "stdout": json.dumps(
                        {
                            "status": "SUCCESS",
                            "response": (
                                "Verified blind bundles ch05_ode_explizit and ch06_steife_ode "
                                "algorithm_spec.md and prerequisites.md: PASS."
                            ),
                        }
                    ),
                }

            res = dispatch_workflow.dispatch_workflow(
                workflow="W04",
                root=ROOT,
                runs_dir=tpath / "runs",
                chapters=["I.5", "I.6"],
                roles=["reviewer_h_student"],
                review_mode="agy_headless",
                execute=True,
                tmpdir=tpath / "scratch",
                controller=green_ctrl,
                specialist_executor=inspect_exec,
            )
            self.assertEqual(res["status"], "pass", res)
            self.assertTrue(res["substantive_evidence_verified"])
            self.assertEqual(len(observed["add_dirs"]), 1)
            self.assertEqual(observed["cwd"], observed["add_dirs"][0])
            self.assertNotIn(ROOT.resolve(), observed["add_dirs"])
            self.assertEqual(observed["staged_agents"], ["reviewer_h_student.md"])
            self.assertTrue(set(observed["top_entries"]).issubset({"bundles", ".agents"}))
            self.assertEqual(len(observed["blind_bundle_dirs"]), 2)
            for bdir in observed["blind_bundle_dirs"]:
                self.assertIn(bdir, observed["prompt"])
            self.assertEqual(observed["iso_violations"], [])


class TestW09MainDeltaOrchestration(unittest.TestCase):
    def setUp(self) -> None:
        common.reset_admission_controller()
        disk_base = resource_controller.resolve_disk_tmpdir()
        self._env_tmpdir = tempfile.TemporaryDirectory(
            prefix="argesim-w09-env-", dir=disk_base
        )
        self._state_file = Path(self._env_tmpdir.name) / "rc_state.json"
        self._env_patcher = mock.patch.dict(
            os.environ,
            {"ARGESIM_RESOURCE_STATE_FILE": str(self._state_file)},
        )
        self._env_patcher.start()

    def tearDown(self) -> None:
        common.reset_admission_controller()
        self._env_patcher.stop()
        self._env_tmpdir.cleanup()

    def test_transitive_rename_deletion_macro_fallback_and_non_ancestor(self) -> None:
        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-w09-repo-", dir=disk_base) as tmp:
            repo = Path(tmp) / "repo"
            shas = _init_mini_repo(repo)
            green_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc(3.5)
            )
            common.reset_admission_controller(green_ctrl)

            # 1) Impact-only never reports review_status == "completed"
            imp1 = w09_main_delta_review.run_w09(
                root=repo,
                base_ref=shas["base"],
                head_ref=shas["edit"],
                execute_reviews=False,
                controller=green_ctrl,
            )
            self.assertEqual(imp1["status"], "pass")
            self.assertEqual(imp1["review_status"], "impact_analyzed_review_pending")
            self.assertFalse(imp1["substantive_evidence_verified"])
            self.assertIn("I.1", imp1["impact"]["directly_impacted_chapters"])
            # Transitive unlock: I.1 -> I.2 -> II.1
            self.assertIn("I.2", imp1["impact"]["downstream_unlocked_chapters"])
            self.assertIn("II.1", imp1["impact"]["transitive_downstream_chapters"])
            # Regression finding on ch01_a.tex detected
            self.assertIn("F-REG-01", imp1["verified_findings_requiring_regression_recheck"])

            # 2) Rename + deletion + unmapped fallback detection
            imp2 = w09_main_delta_review.run_w09(
                root=repo,
                base_ref=shas["edit"],
                head_ref=shas["rename"],
                execute_reviews=False,
                controller=green_ctrl,
            )
            self.assertIn(
                "book/canonical/band1/00_frontmatter.tex",
                imp2["deleted_files"],
            )
            self.assertEqual(len(imp2["renamed_files"]), 1)
            self.assertEqual(
                imp2["renamed_files"][0]["old_path"],
                "book/canonical/band1/ch02_b.tex",
            )
            self.assertIn("I.2", imp2["impact"]["directly_impacted_chapters"])
            self.assertTrue(imp2["impact"]["conservative_fallback_triggered"])
            self.assertIn("custom_tool.py", imp2["impact"]["unmapped_changes"])

            # 3) Non-ancestor and invalid ref rejected
            bad_non_anc = w09_main_delta_review.run_w09(
                root=repo,
                base_ref=shas["side"],
                head_ref=shas["rename"],
                controller=green_ctrl,
            )
            self.assertEqual(bad_non_anc["status"], "fail")
            self.assertEqual(bad_non_anc["review_status"], "invalid_baseline")

            bad_missing = w09_main_delta_review.run_w09(
                root=repo,
                base_ref="0000000",
                head_ref=shas["rename"],
                controller=green_ctrl,
            )
            self.assertEqual(bad_missing["status"], "fail")
            self.assertEqual(bad_missing["review_status"], "invalid_baseline")

    def test_w09_deduplication_failure_propagation_and_interrupted_resume(self) -> None:
        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-w09-exec-", dir=disk_base) as tmp:
            repo = Path(tmp) / "repo"
            shas = _init_mini_repo(repo)
            runs_dir = Path(tmp) / "runs"
            green_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc(3.5)
            )
            common.reset_admission_controller(green_ctrl)

            # 1) Metadata-only / empty specialist failure propagates to review_status == "failed"
            def empty_exec(**kwargs: Any) -> dict[str, Any]:
                return {
                    "mode": "executed",
                    "agent": kwargs["role"],
                    "returncode": 0,
                    "stdout": json.dumps({"status": "SUCCESS", "response": ""}),
                }

            failed_run = w09_main_delta_review.run_w09(
                root=repo,
                base_ref=shas["base"],
                head_ref=shas["edit"],
                runs_dir=runs_dir,
                roles_filter=["reviewer_a_math"],
                workflows_filter=[],
                execute_reviews=True,
                update_last_reviewed=True,
                tmpdir=Path(tmp) / "scratch",
                controller=green_ctrl,
                specialist_executor=empty_exec,
            )
            self.assertEqual(failed_run["status"], "fail")
            self.assertEqual(failed_run["review_status"], "failed")
            self.assertFalse(failed_run["substantive_evidence_verified"])
            # Failed run MUST NOT update w09_last_reviewed.json
            self.assertFalse((runs_dir / "w09_last_reviewed.json").is_file())

            # 2) Interrupted run (first role succeeds, second hits resource_deferred) -> resume completes
            calls: list[str] = []

            def partial_then_defer(**kwargs: Any) -> dict[str, Any]:
                role = kwargs["role"]
                calls.append(role)
                if role == "reviewer_b_didactic":
                    return {
                        "mode": "resource_deferred",
                        "agent": role,
                        "admission": {"admitted": False, "reason": "ORANGE"},
                    }
                return {
                    "mode": "executed",
                    "agent": role,
                    "returncode": 0,
                    "stdout": json.dumps(
                        {
                            "status": "SUCCESS",
                            "response": f"{role} verified ch01_a.tex line 1: PASS.",
                        }
                    ),
                }

            interrupted = w09_main_delta_review.run_w09(
                root=repo,
                base_ref=shas["base"],
                head_ref=shas["edit"],
                runs_dir=runs_dir,
                roles_filter=["reviewer_a_math", "reviewer_b_didactic"],
                workflows_filter=[],
                execute_reviews=True,
                tmpdir=Path(tmp) / "scratch",
                controller=green_ctrl,
                specialist_executor=partial_then_defer,
            )
            self.assertEqual(interrupted["status"], "resource_deferred")
            self.assertEqual(interrupted["review_status"], "resource_deferred")

            # Resume: reviewer_a_math is skipped (already verified), only reviewer_b_didactic runs!
            calls.clear()

            def ok_exec(**kwargs: Any) -> dict[str, Any]:
                role = kwargs["role"]
                calls.append(role)
                return {
                    "mode": "executed",
                    "agent": role,
                    "returncode": 0,
                    "stdout": json.dumps(
                        {
                            "status": "SUCCESS",
                            "response": f"{role} verified ch01_a.tex line 1: PASS.",
                        }
                    ),
                }

            resumed = w09_main_delta_review.run_w09(
                root=repo,
                base_ref=shas["base"],
                head_ref=shas["edit"],
                runs_dir=runs_dir,
                resume_run_id=interrupted["run_id"],
                roles_filter=["reviewer_a_math", "reviewer_b_didactic"],
                workflows_filter=[],
                execute_reviews=True,
                update_last_reviewed=True,
                tmpdir=Path(tmp) / "scratch",
                controller=green_ctrl,
                specialist_executor=ok_exec,
            )
            self.assertEqual(resumed["status"], "pass", resumed)
            self.assertEqual(resumed["review_status"], "completed")
            self.assertTrue(resumed["substantive_evidence_verified"])
            self.assertEqual(calls, ["reviewer_b_didactic"])
            self.assertTrue((runs_dir / "w09_last_reviewed.json").is_file())

            # 3) Idempotent rerun deduplicates on (repo, head_sha, review_config)
            calls.clear()
            deduped = w09_main_delta_review.run_w09(
                root=repo,
                base_ref=shas["base"],
                head_ref=shas["edit"],
                runs_dir=runs_dir,
                roles_filter=["reviewer_a_math", "reviewer_b_didactic"],
                workflows_filter=[],
                execute_reviews=True,
                tmpdir=Path(tmp) / "scratch",
                controller=green_ctrl,
                specialist_executor=ok_exec,
            )
            self.assertTrue(deduped.get("deduplicated_rerun"))
            self.assertEqual(deduped["cached_from_run_id"], resumed["run_id"])
            self.assertEqual(calls, [])

            # 4) Workflow failure propagates when W01 fails on incomplete mini repo
            wf_fail = w09_main_delta_review.run_w09(
                root=repo,
                base_ref=shas["base"],
                head_ref=shas["edit"],
                runs_dir=runs_dir,
                roles_filter=["reviewer_a_math"],
                workflows_filter=["W01"],
                execute_reviews=True,
                tmpdir=Path(tmp) / "scratch",
                controller=green_ctrl,
                specialist_executor=ok_exec,
            )
            self.assertEqual(wf_fail["status"], "fail")
            self.assertEqual(wf_fail["review_status"], "failed")

    def test_standalone_w09_resume_restores_checkpoint_without_repeating_args(self) -> None:
        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-w09-res-", dir=disk_base) as tmp:
            repo = Path(tmp) / "repo"
            shas = _init_mini_repo(repo)
            runs_dir = Path(tmp) / "runs"
            green_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc(3.5)
            )
            common.reset_admission_controller(green_ctrl)
            calls: list[str] = []

            def partial_exec(**kwargs: Any) -> dict[str, Any]:
                role = kwargs["role"]
                calls.append(role)
                if role == "reviewer_a_math":
                    return {
                        "mode": "executed",
                        "agent": role,
                        "returncode": 0,
                        "stdout": json.dumps(
                            {
                                "status": "SUCCESS",
                                "response": "reviewer_a_math verified ch01_a.tex line 1: PASS.",
                            }
                        ),
                    }
                return {
                    "mode": "resource_deferred",
                    "agent": role,
                    "reason": "Simulated RED deferral",
                }

            interrupted = w09_main_delta_review.run_w09(
                root=repo,
                base_ref=shas["base"],
                head_ref=shas["edit"],
                runs_dir=runs_dir,
                roles_filter=["reviewer_a_math", "reviewer_b_didactic"],
                workflows_filter=[],
                evaluate_gates=False,
                execute_reviews=True,
                tmpdir=Path(tmp) / "scratch",
                controller=green_ctrl,
                specialist_executor=partial_exec,
            )
            self.assertEqual(interrupted["status"], "resource_deferred")
            cp_data = common.read_json_ascii(Path(interrupted["checkpoint_path"]))
            self.assertEqual(cp_data["roles_filter"], ["reviewer_a_math", "reviewer_b_didactic"])
            self.assertEqual(cp_data["workflows_filter"], [])
            self.assertFalse(cp_data["evaluate_gates"])

            # Move HEAD forward on an unrelated file so omitting --head proves checkpoint head_commit wins
            (repo / "unrelated_note.txt").write_text("later\n", encoding="ascii")
            _git(repo, "add", "unrelated_note.txt")
            _git(repo, "commit", "-m", "later")

            calls.clear()

            def ok_exec(**kwargs: Any) -> dict[str, Any]:
                role = kwargs["role"]
                calls.append(role)
                return {
                    "mode": "executed",
                    "agent": role,
                    "returncode": 0,
                    "stdout": json.dumps(
                        {
                            "status": "SUCCESS",
                            "response": f"{role} verified ch01_a.tex line 1: PASS.",
                        }
                    ),
                }

            # Resume WITHOUT passing base_ref, head_ref, roles_filter, or workflows_filter
            resumed = w09_main_delta_review.run_w09(
                root=repo,
                runs_dir=runs_dir,
                resume_run_id=interrupted["run_id"],
                execute_reviews=True,
                tmpdir=Path(tmp) / "scratch",
                controller=green_ctrl,
                specialist_executor=ok_exec,
            )
            self.assertEqual(resumed["status"], "pass", resumed)
            self.assertEqual(resumed["review_status"], "completed")
            self.assertEqual(resumed["base_commit"], shas["base"])
            self.assertEqual(resumed["head_commit"], shas["edit"])
            self.assertEqual(resumed["selected_roles"], ["reviewer_a_math", "reviewer_b_didactic"])
            self.assertEqual(resumed["selected_workflows"], [])
            self.assertEqual(calls, ["reviewer_b_didactic"])

            # Also verify evaluate_gates=True is persisted & restored when omitted on resume
            gated_interrupted = w09_main_delta_review.run_w09(
                root=repo,
                base_ref=shas["base"],
                head_ref=shas["edit"],
                runs_dir=runs_dir,
                roles_filter=["reviewer_a_math", "reviewer_b_didactic"],
                workflows_filter=[],
                evaluate_gates=True,
                execute_reviews=True,
                tmpdir=Path(tmp) / "scratch",
                controller=green_ctrl,
                specialist_executor=partial_exec,
            )
            self.assertEqual(gated_interrupted["status"], "resource_deferred")
            resumed_gated = w09_main_delta_review.run_w09(
                root=repo,
                runs_dir=runs_dir,
                resume_run_id=gated_interrupted["run_id"],
                execute_reviews=True,
                tmpdir=Path(tmp) / "scratch",
                controller=green_ctrl,
                specialist_executor=ok_exec,
            )
            self.assertTrue(resumed_gated["gate_results"])

            # Missing checkpoint id must fail explicitly
            missing_rc = w09_main_delta_review.main(
                [
                    "--root",
                    str(repo),
                    "--runs-dir",
                    str(runs_dir),
                    "--resume-run",
                    "w09_missing_id",
                    "--tmpdir",
                    str(Path(tmp) / "scratch"),
                ]
            )
            self.assertNotEqual(missing_rc, 0)

    def test_w09_resume_preserves_failed_gates_and_traverses_indirect_unlocks(self) -> None:
        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-w09-codex-", dir=disk_base) as tmp:
            repo = Path(tmp) / "repo"
            shas = _init_mini_repo(repo)
            runs_dir = Path(tmp) / "runs"
            green_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc(3.5)
            )
            common.reset_admission_controller(green_ctrl)

            # 1) Indirect solver-only delta lands on I.1 via immediate_downstream and must
            # traverse unlocks edges I.1 -> I.2 -> II.1 into transitive_downstream_chapters.
            with mock.patch.object(
                common,
                "git_diff_name_status",
                return_value=[{"status": "M", "path": "argesim_benchmarks/solvers/c01_impl.py"}],
            ):
                indirect = w09_main_delta_review.analyze_delta_impact(
                    root=repo,
                    base_sha=shas["base"],
                    head_sha=shas["edit"],
                )
            imp = indirect["impact"]
            self.assertEqual(imp["directly_impacted_chapters"], [])
            self.assertIn("I.1", imp["downstream_unlocked_chapters"])
            self.assertIn("I.2", imp["transitive_downstream_chapters"])
            self.assertIn("II.1", imp["transitive_downstream_chapters"])
            self.assertEqual(
                sorted(set(imp["directly_impacted_chapters"]) | set(imp["downstream_unlocked_chapters"])),
                ["I.1", "I.2", "II.1"],
            )

            # 2) Cached FAIL gate verdict on checkpoint must NOT be skipped to completed
            def ok_exec(**kwargs: Any) -> dict[str, Any]:
                role = kwargs["role"]
                return {
                    "mode": "executed",
                    "agent": role,
                    "returncode": 0,
                    "stdout": json.dumps(
                        {
                            "status": "SUCCESS",
                            "response": f"{role} verified ch01_a.tex line 1: PASS.",
                        }
                    ),
                }

            with mock.patch.object(
                run_didactic_gates,
                "evaluate_gate",
                side_effect=lambda gid, **kw: {
                    "gate_id": gid,
                    "status": "FAIL",
                    "errors": [f"simulated {gid} failure"],
                },
            ):
                first_fail = w09_main_delta_review.run_w09(
                    root=repo,
                    base_ref=shas["base"],
                    head_ref=shas["edit"],
                    runs_dir=runs_dir,
                    roles_filter=["reviewer_a_math"],
                    workflows_filter=[],
                    evaluate_gates=True,
                    execute_reviews=True,
                    update_last_reviewed=True,
                    tmpdir=Path(tmp) / "scratch",
                    controller=green_ctrl,
                    specialist_executor=ok_exec,
                )
            self.assertEqual(first_fail["status"], "fail")
            self.assertEqual(first_fail["review_status"], "failed")
            self.assertFalse((runs_dir / "w09_last_reviewed.json").exists())

            with mock.patch.object(
                run_didactic_gates,
                "evaluate_gate",
                side_effect=lambda gid, **kw: {
                    "gate_id": gid,
                    "status": "FAIL",
                    "errors": [f"persisting {gid} failure"],
                },
            ):
                resumed_fail = w09_main_delta_review.run_w09(
                    root=repo,
                    runs_dir=runs_dir,
                    resume_run_id=first_fail["run_id"],
                    execute_reviews=True,
                    update_last_reviewed=True,
                    tmpdir=Path(tmp) / "scratch",
                    controller=green_ctrl,
                    specialist_executor=ok_exec,
                )
            self.assertEqual(resumed_fail["status"], "fail")
            self.assertEqual(resumed_fail["review_status"], "failed")
            self.assertFalse(resumed_fail["substantive_evidence_verified"])
            self.assertTrue(any("Gate " in err for err in resumed_fail["errors"]))
            self.assertFalse((runs_dir / "w09_last_reviewed.json").exists())

            # Once fixed, resuming the same run_id re-evaluates FAIL gates and completes cleanly
            with mock.patch.object(
                run_didactic_gates,
                "evaluate_gate",
                side_effect=lambda gid, **kw: {
                    "gate_id": gid,
                    "status": "PASS",
                    "errors": [],
                },
            ):
                resumed_pass = w09_main_delta_review.run_w09(
                    root=repo,
                    runs_dir=runs_dir,
                    resume_run_id=first_fail["run_id"],
                    execute_reviews=True,
                    update_last_reviewed=True,
                    tmpdir=Path(tmp) / "scratch",
                    controller=green_ctrl,
                    specialist_executor=ok_exec,
                )
            self.assertEqual(resumed_pass["status"], "pass")
            self.assertEqual(resumed_pass["review_status"], "completed")
            self.assertTrue((runs_dir / "w09_last_reviewed.json").is_file())


if __name__ == "__main__":
    unittest.main()
