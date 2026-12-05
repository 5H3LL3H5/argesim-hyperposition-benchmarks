"""Integration tests for native AGY skills, dispatch_workflow, and W09 main delta orchestration."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.review_workflows import (  # noqa: E402
    common,
    dispatch_workflow,
    resource_controller,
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
        env = resource_controller.build_controlled_env()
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


class TestW09MainDeltaOrchestration(unittest.TestCase):
    def test_transitive_rename_deletion_macro_fallback_and_non_ancestor(self) -> None:
        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-w09-repo-", dir=disk_base) as tmp:
            repo = Path(tmp) / "repo"
            shas = _init_mini_repo(repo)
            green_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc(3.5)
            )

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


if __name__ == "__main__":
    unittest.main()
