"""Tests for tools/review_workflows/project_control.py (DAG, reconciliation, dynamic forecast)."""

from __future__ import annotations

import json
import shutil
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
    project_control,
    resource_controller,
)


def _sample_rc_sample(mem_gib: float = 3.5) -> dict[str, Any]:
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


def _copy_state_dir(dst_state: Path) -> Path:
    src_state = ROOT / "docs" / "quality" / "didactic_excellence"
    dst_state.mkdir(parents=True, exist_ok=True)
    for name in ("execution_plan.yaml", "progress.json", "agent_registry.json"):
        shutil.copy2(src_state / name, dst_state / name)
    (dst_state / "findings").mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        src_state / "findings" / "findings_db_v11.json",
        dst_state / "findings" / "findings_db_v11.json",
    )
    return dst_state


class TestProjectControl(unittest.TestCase):
    def test_strict_yaml_duplicate_key_cycle_and_missing_dep_rejected(self) -> None:
        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-pc-dag-", dir=disk_base) as tmp:
            tpath = Path(tmp)

            dup_file = tpath / "dup.yaml"
            dup_file.write_text(
                "schema_version: '1.0'\n"
                "milestones:\n"
                "  M10:\n"
                "    work_packages:\n"
                "      WP-1:\n"
                "      WP-1:\n"
                "        objective: x\n"
                "        inputs: []\n"
                "        dependencies: []\n"
                "        assigned_agent: integrator\n"
                "        file_ownership: []\n"
                "        expected_outputs: []\n"
                "        acceptance_criteria: []\n"
                "        verification_assignment: []\n",
                encoding="ascii",
            )
            res_dup = project_control.validate_execution_plan(dup_file, raise_on_error=False)
            self.assertEqual(res_dup["status"], "fail")
            self.assertTrue(any("Duplicate YAML mapping key" in e for e in res_dup["errors"]))

            cyc_file = tpath / "cycle.yaml"
            cyc_file.write_text(
                "schema_version: '1.0'\n"
                "milestones:\n"
                "  M10:\n"
                "    work_packages:\n"
                "      WP-A:\n"
                "        objective: a\n"
                "        inputs: []\n"
                "        dependencies: ['WP-B']\n"
                "        assigned_agent: integrator\n"
                "        file_ownership: []\n"
                "        expected_outputs: []\n"
                "        acceptance_criteria: []\n"
                "        verification_assignment: []\n"
                "      WP-B:\n"
                "        objective: b\n"
                "        inputs: []\n"
                "        dependencies: ['WP-A']\n"
                "        assigned_agent: integrator\n"
                "        file_ownership: []\n"
                "        expected_outputs: []\n"
                "        acceptance_criteria: []\n"
                "        verification_assignment: []\n",
                encoding="ascii",
            )
            res_cyc = project_control.validate_execution_plan(cyc_file, raise_on_error=False)
            self.assertEqual(res_cyc["status"], "fail")
            self.assertTrue(any("Cycle detected" in e for e in res_cyc["errors"]))

            miss_file = tpath / "missing_dep.yaml"
            miss_file.write_text(
                "schema_version: '1.0'\n"
                "milestones:\n"
                "  M10:\n"
                "    work_packages:\n"
                "      WP-A:\n"
                "        objective: a\n"
                "        inputs: []\n"
                "        dependencies: ['WP-GHOST']\n"
                "        assigned_agent: integrator\n"
                "        file_ownership: []\n"
                "        expected_outputs: []\n"
                "        acceptance_criteria: []\n"
                "        verification_assignment: []\n",
                encoding="ascii",
            )
            res_miss = project_control.validate_execution_plan(miss_file, raise_on_error=False)
            self.assertEqual(res_miss["status"], "fail")
            self.assertTrue(any("Missing dependency 'WP-GHOST'" in e for e in res_miss["errors"]))

    def test_stale_state_detection_and_reconciliation_checkpoints(self) -> None:
        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-pc-rec-", dir=disk_base) as tmp:
            sdir = _copy_state_dir(Path(tmp) / "state")
            ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc_sample(3.5)
            )

            # Live copy starts clean
            drift0 = project_control.detect_status_drift(root=ROOT, state_dir=sdir)
            self.assertEqual(drift0["status"], "clean", drift0)

            # Introduce stale commit ref + unknown status + false release_ready_status
            prog = common.read_json_ascii(sdir / "progress.json")
            prog["verified_commits"]["bogus"] = "deadbeefdeadbeef"
            prog["milestones"]["M10"]["work_packages"]["WP-M10-01"]["status"] = "unknown"
            prog["release_blockers"] = [
                {"blocker_id": "SYNTHETIC-OPEN-BLOCKER", "blocking_release": True}
            ]
            prog["release_ready_status"] = True
            common.write_json_ascii(sdir / "progress.json", prog)

            drift1 = project_control.detect_status_drift(root=ROOT, state_dir=sdir)
            self.assertEqual(drift1["status"], "stale")
            kinds = {d["kind"] for d in drift1["drift_items"]}
            self.assertIn("stale_commit_ref", kinds)
            self.assertIn("unknown_wp_status", kinds)
            self.assertIn("invalid_release_ready_flag", kinds)

            # Reconcile preserves historical_checkpoints and binds git_commit + timestamp_utc
            rec = project_control.reconcile_progress(
                root=ROOT,
                state_dir=sdir,
                wp_updates={"WP-M10-AGY-01": {"status": "awaiting_verification"}},
                controller=ctrl,
                write=True,
            )
            self.assertTrue(rec["written"])
            self.assertTrue(common.GIT_COMMIT_RE.fullmatch(rec["git_commit"]))
            self.assertEqual(rec["schema_version"], "1.0")
            updated = common.read_json_ascii(sdir / "progress.json")
            self.assertEqual(
                updated["milestones"]["M10"]["work_packages"]["WP-M10-AGY-01"]["status"],
                "awaiting_verification",
            )
            self.assertGreaterEqual(len(updated["historical_checkpoints"]), 1)

    def test_forecast_impossible_red_schedule_blocked_heavy_and_recalculation(self) -> None:
        disk_base = resource_controller.resolve_disk_tmpdir()
        with tempfile.TemporaryDirectory(prefix="argesim-pc-fc-", dir=disk_base) as tmp:
            sdir = _copy_state_dir(Path(tmp) / "state")
            # Ensure temp copy starts before WP-M10-AGY-01 and M10-M14/INFRA completion
            # regardless of live progress.json progression
            prog = common.read_json_ascii(sdir / "progress.json")
            prog["release_blockers"] = [
                {"blocker_id": "M10-SYNTH-BLOCKER", "blocking_release": True},
                {"blocker_id": "M11-SYNTH-BLOCKER", "blocking_release": True},
                {"blocker_id": "M13-SYNTH-BLOCKER", "blocking_release": True},
            ]
            for ms_id in ("M10", "M11", "M12", "M13", "M14", "INFRA"):
                ms_wps = prog.get("milestones", {}).get(ms_id, {}).get("work_packages", {})
                for wp_id, wp_data in ms_wps.items():
                    if isinstance(wp_data, dict):
                        wp_data["status"] = (
                            "awaiting_verification" if wp_id == "WP-M10-AGY-01" else "pending"
                        )
            common.write_json_ascii(sdir / "progress.json", prog)

            # 1) RED state -> impossible schedule (max_workers == 0)
            red_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc_sample(0.4)
            )
            fc_red = project_control.generate_forecast(
                root=ROOT, state_dir=sdir, controller=red_ctrl, write=False
            )
            self.assertFalse(fc_red["resource_constrained_schedule"]["schedule_feasible"])
            self.assertEqual(
                fc_red["resource_constrained_schedule"]["schedule_status"],
                "impossible_under_red_state",
            )

            # 2) ORANGE state -> feasible locally with deferred heavy gate (max_heavy_tasks == 0)
            orange_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc_sample(1.1)
            )
            fc_orange = project_control.generate_forecast(
                root=ROOT, state_dir=sdir, controller=orange_ctrl, write=False
            )
            self.assertTrue(fc_orange["resource_constrained_schedule"]["schedule_feasible"])
            self.assertTrue(fc_orange["resource_constrained_schedule"]["heavy_gate_blocked"])
            self.assertEqual(
                fc_orange["resource_constrained_schedule"]["schedule_status"],
                "feasible_with_deferred_heavy_gates",
            )
            self.assertEqual(fc_orange["remaining_work_duration_forecast"]["status"], "unknown")
            self.assertGreaterEqual(len(fc_orange["deferred_blockers"]), 3)
            self.assertIn("WP-M10-AGY-01", fc_orange["dag_summary"]["remaining_critical_path"])

            # 3) Calibrated durations + WP transition recalculation
            green_ctrl = resource_controller.AdmissionController(
                sampler=lambda: _sample_rc_sample(3.5)
            )
            plan_wps, _ = common.extract_execution_plan_work_packages(
                common.load_yaml_strict(sdir / "execution_plan.yaml")
            )
            models = {wp_id: (60.0, 120.0, 240.0) for wp_id in plan_wps}
            fc_before = project_control.generate_forecast(
                root=ROOT,
                state_dir=sdir,
                controller=green_ctrl,
                duration_models=models,
                write=False,
            )
            rem_before = fc_before["scope_progress"]["remaining_count"]
            exp_before = fc_before["remaining_work_duration_forecast"]["expected_s"]

            # Transition WP-M10-AGY-01 -> completed and verify recalculation
            project_control.reconcile_progress(
                root=ROOT,
                state_dir=sdir,
                wp_updates={"WP-M10-AGY-01": {"status": "completed"}},
                controller=green_ctrl,
                write=True,
            )
            fc_after = project_control.generate_forecast(
                root=ROOT,
                state_dir=sdir,
                controller=green_ctrl,
                duration_models=models,
                write=True,
            )
            self.assertEqual(fc_after["scope_progress"]["remaining_count"], rem_before - 1)
            self.assertLess(
                fc_after["remaining_work_duration_forecast"]["expected_s"], exp_before
            )
            self.assertNotIn(
                "WP-M10-AGY-01",
                fc_after["dag_summary"]["remaining_critical_path"],
            )
            self.assertTrue((sdir / "forecast" / "forecast_latest.json").is_file())
            self.assertTrue((sdir / "forecast" / "forecast_latest.md").is_file())

    def test_forecast_reports_unresolved_statuses_and_release_inventory(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-pc-scope-") as tmp:
            sdir = _copy_state_dir(Path(tmp) / "state")
            statuses = ["awaiting_verification"] * 80 + [
                "confirmed", "confirmed", "verified", "rejected_with_evidence", "blocked"
            ]
            common.write_json_ascii(
                sdir / "findings" / "findings_db_v11.json",
                {"findings": [{"status": status, "severity": "P2"} for status in statuses]},
            )
            ctrl = resource_controller.AdmissionController(sampler=lambda: _sample_rc_sample())
            fc = project_control.generate_forecast(root=ROOT, state_dir=sdir, controller=ctrl)

        self.assertEqual(fc["findings_summary"]["total_remaining"], 82)
        self.assertEqual(
            fc["findings_summary"]["remaining_by_status"], {"awaiting_verification": 80, "confirmed": 2}
        )
        acp = "WP-INFRA-ACP-01"
        self.assertEqual(fc["work_packages"][acp]["dependencies"], ["WP-M14-02"])
        release_scope = fc["release_scope_progress"]
        self.assertEqual(release_scope["excluded_post_release_work_packages"], [acp])
        global_total = fc["scope_progress"]["total_work_packages"]
        release_total = global_total - 1
        self.assertEqual(release_scope["total_work_packages"], release_total)
        self.assertEqual(release_scope["accounted_work_packages"], release_total)
        for key in ("implemented", "verified_locally", "release_ready"):
            self.assertEqual(
                release_scope[f"{key}_count"], fc["scope_progress"][f"{key}_count"] - fc["work_packages"][acp][key]
            )
        md = project_control.render_forecast_markdown(fc)
        self.assertIn("Remaining Findings (82)", md)
        self.assertIn("awaiting_verification=`80`, confirmed=`2`", md)
        self.assertIn(f"`{release_total}/{release_total}` WPs accounted for; `{global_total}` global WPs", md)
        self.assertIn(f"Post-release/non-blocking (global only): `{acp}`", md)

    def test_cli_validate_dag_and_forecast_json_ascii(self) -> None:
        env = resource_controller.build_controlled_env()
        proc = subprocess.run(
            [
                sys.executable,
                "tools/review_workflows/project_control.py",
                "validate-dag",
                "--json",
            ],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        proc.stdout.encode("ascii")
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "pass")
        self.assertGreaterEqual(payload["work_package_count"], 30)


if __name__ == "__main__":
    unittest.main()
