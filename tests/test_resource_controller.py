"""Tests for dynamic host resource admission controller and workflow integration."""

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
    w10_final_release_acceptance,
)

KIB_PER_GIB = resource_controller.KIB_PER_GIB


def _make_sample(
    *,
    mem_available_gib: float = 4.0,
    mem_free_gib: float = 2.0,
    swap_used_gib: float = 0.0,
    swap_total_gib: float = 2.0,
    psi_memory: dict[str, dict[str, float]] | None = None,
    psi_cpu: dict[str, dict[str, float]] | None = None,
    psi_io: dict[str, dict[str, float]] | None = None,
    pswpin_per_s: float = 0.0,
    pswpout_per_s: float = 0.0,
    oom_kill_delta: int = 0,
    oom_kill_total: int = 0,
) -> dict[str, Any]:
    return {
        "mem_total_kib": int(8 * KIB_PER_GIB),
        "mem_free_kib": int(mem_free_gib * KIB_PER_GIB),
        "mem_available_kib": int(mem_available_gib * KIB_PER_GIB),
        "mem_available_gib": mem_available_gib,
        "mem_free_gib": mem_free_gib,
        "swap_total_kib": int(swap_total_gib * KIB_PER_GIB),
        "swap_free_kib": int(max(0.0, swap_total_gib - swap_used_gib) * KIB_PER_GIB),
        "swap_used_gib": swap_used_gib,
        "swap_total_gib": swap_total_gib,
        "cpu": {"logical_cpus": 4, "physical_cores": 2},
        "pressure": {
            "memory": psi_memory,
            "cpu": psi_cpu,
            "io": psi_io,
        },
        "vmstat": {
            "pswpin": 1000,
            "pswpout": 2000,
            "oom_kill": oom_kill_total,
            "pswpin_delta": 0,
            "pswpout_delta": 0,
            "oom_kill_delta": oom_kill_delta,
            "pswpin_per_s": pswpin_per_s,
            "pswpout_per_s": pswpout_per_s,
            "interval_s": 1.0,
        },
    }


class _FakeClock:
    def __init__(self, start: float = 0.0) -> None:
        self.now = float(start)

    def __call__(self) -> float:
        return self.now

    def advance(self, delta: float) -> float:
        self.now += float(delta)
        return self.now


class TestResourceStateMachine(unittest.TestCase):
    def test_four_tiers_exact_limits(self) -> None:
        cases = [
            (3.0, "GREEN", {"max_workers": 3, "max_light_tasks": 2, "max_heavy_tasks": 1}),
            (2.5, "GREEN", {"max_workers": 3, "max_light_tasks": 2, "max_heavy_tasks": 1}),
            (2.49, "YELLOW", {"max_workers": 2, "max_light_tasks": 1, "max_heavy_tasks": 0}),
            (1.5, "YELLOW", {"max_workers": 2, "max_light_tasks": 1, "max_heavy_tasks": 0}),
            (1.49, "ORANGE", {"max_workers": 1, "max_light_tasks": 1, "max_heavy_tasks": 0}),
            (0.75, "ORANGE", {"max_workers": 1, "max_light_tasks": 1, "max_heavy_tasks": 0}),
            (0.74, "RED", {"max_workers": 0, "max_light_tasks": 0, "max_heavy_tasks": 0}),
        ]
        for mem_gib, expected_state, expected_limits in cases:
            ev = resource_controller.evaluate_resource_state(
                _make_sample(mem_available_gib=mem_gib)
            )
            self.assertEqual(ev["state"], expected_state, f"mem={mem_gib}")
            self.assertEqual(ev["limits"], expected_limits, f"mem={mem_gib}")

    def test_memavailable_precedence_and_proc_parsing_without_psi(self) -> None:
        with tempfile.TemporaryDirectory(prefix="argesim-proc-") as tmp:
            proc = Path(tmp)
            # MemFree is tiny (<0.1 GiB) while MemAvailable is 3.0 GiB;
            # static swap is 95% full; cumulative oom_kill is 7; no /proc/pressure dir.
            (proc / "meminfo").write_text(
                "\n".join(
                    [
                        f"MemTotal:       {8 * KIB_PER_GIB} kB",
                        f"MemFree:        {int(0.08 * KIB_PER_GIB)} kB",
                        f"MemAvailable:   {3 * KIB_PER_GIB} kB",
                        f"SwapTotal:      {2 * KIB_PER_GIB} kB",
                        f"SwapFree:       {int(0.1 * KIB_PER_GIB)} kB",
                    ]
                )
                + "\n",
                encoding="ascii",
            )
            (proc / "vmstat").write_text(
                "pswpin 50000\npswpout 90000\noom_kill 7\n",
                encoding="ascii",
            )
            (proc / "cpuinfo").write_text(
                "processor\t: 0\nphysical id\t: 0\ncore id\t\t: 0\n\n"
                "processor\t: 1\nphysical id\t: 0\ncore id\t\t: 1\n",
                encoding="ascii",
            )

            sample = resource_controller.sample_host_resources(proc_root=proc)
            self.assertIsNone(sample["pressure"]["memory"])
            self.assertIsNone(sample["pressure"]["cpu"])
            self.assertIsNone(sample["pressure"]["io"])
            self.assertEqual(sample["cpu"], {"logical_cpus": 2, "physical_cores": 2})

            ev = resource_controller.evaluate_resource_state(sample)
            self.assertEqual(ev["state"], "GREEN")
            self.assertEqual(ev["limits"], resource_controller.STATE_LIMITS["GREEN"])

    def test_static_swap_and_low_cpu_do_not_downgrade(self) -> None:
        sample = _make_sample(
            mem_available_gib=3.2,
            mem_free_gib=0.1,
            swap_used_gib=1.9,
            swap_total_gib=2.0,
            psi_cpu={"some": {"avg10": 0.0, "avg60": 0.0}},
            pswpin_per_s=0.0,
            pswpout_per_s=0.0,
            oom_kill_total=12,
            oom_kill_delta=0,
        )
        ev = resource_controller.evaluate_resource_state(sample)
        self.assertEqual(ev["state"], "GREEN")

    def test_psi_and_active_swap_thrashing_take_most_restrictive(self) -> None:
        # MemAvailable is GREEN (4.0 GiB), but PSI memory is ORANGE.
        ev_psi_orange = resource_controller.evaluate_resource_state(
            _make_sample(
                mem_available_gib=4.0,
                psi_memory={
                    "some": {"avg10": 18.0, "avg60": 16.0},
                    "full": {"avg10": 6.0, "avg60": 3.0},
                },
            )
        )
        self.assertEqual(ev_psi_orange["state"], "ORANGE")

        # MemAvailable is YELLOW (2.0 GiB), but active swap thrashing is RED.
        ev_swap_red = resource_controller.evaluate_resource_state(
            _make_sample(
                mem_available_gib=2.0,
                pswpin_per_s=320.0,
                pswpout_per_s=240.0,
            )
        )
        self.assertEqual(ev_swap_red["state"], "RED")

        # Active oom_kill delta triggers RED.
        ev_oom_red = resource_controller.evaluate_resource_state(
            _make_sample(mem_available_gib=4.0, oom_kill_delta=1)
        )
        self.assertEqual(ev_oom_red["state"], "RED")


class TestBackpressureAndHysteresis(unittest.TestCase):
    def test_immediate_downgrade_does_not_kill_active_slots(self) -> None:
        clock = _FakeClock(0.0)
        current = {"sample": _make_sample(mem_available_gib=4.0)}
        ctrl = resource_controller.AdmissionController(
            hysteresis_seconds=120.0,
            clock=clock,
            sampler=lambda: current["sample"],
        )

        w1 = ctrl.acquire_slot("worker", label="w1")
        w2 = ctrl.acquire_slot("worker", label="w2")
        w3 = ctrl.acquire_slot("worker", label="w3")
        h1 = ctrl.acquire_slot("heavy", label="h1")
        self.assertIsNotNone(w1)
        self.assertIsNotNone(w2)
        self.assertIsNotNone(w3)
        self.assertIsNotNone(h1)
        self.assertFalse(ctrl.can_admit("worker"))
        self.assertFalse(ctrl.can_admit("heavy"))

        # Pressure worsens to ORANGE immediately.
        clock.advance(5.0)
        current["sample"] = _make_sample(mem_available_gib=1.1)
        snap = ctrl.update()
        self.assertEqual(snap["effective_state"], "ORANGE")
        self.assertEqual(snap["limits"]["max_workers"], 1)
        self.assertEqual(snap["limits"]["max_heavy_tasks"], 0)
        # Active slots remain intact (never killed abruptly).
        self.assertEqual(snap["active_counts"], {"workers": 3, "light_tasks": 0, "heavy_tasks": 1})
        self.assertFalse(ctrl.can_admit("worker"))

        # Drain existing workers; once 0/1 remain, new worker can be admitted.
        self.assertTrue(ctrl.release_slot(w1))
        self.assertTrue(ctrl.release_slot(w2))
        self.assertFalse(ctrl.can_admit("worker"))
        self.assertTrue(ctrl.release_slot(w3))
        self.assertTrue(ctrl.release_slot(h1))
        self.assertTrue(ctrl.can_admit("worker"))
        self.assertFalse(ctrl.can_admit("heavy"))

    def test_hysteresis_requires_120s_and_steps_up_one_tier_at_a_time(self) -> None:
        clock = _FakeClock(0.0)
        current = {"sample": _make_sample(mem_available_gib=0.5)}  # RED
        ctrl = resource_controller.AdmissionController(
            hysteresis_seconds=120.0,
            clock=clock,
            sampler=lambda: current["sample"],
        )
        self.assertEqual(ctrl.status()["effective_state"], "RED")
        self.assertEqual(ctrl.status()["limits"]["max_workers"], 0)

        # Host recovers to GREEN at t=10.
        clock.advance(10.0)
        current["sample"] = _make_sample(mem_available_gib=4.0)
        snap = ctrl.update()
        self.assertEqual(snap["raw_state"], "GREEN")
        self.assertEqual(snap["effective_state"], "RED")

        # At t=129.9 (119.9s < 120s), still RED.
        clock.advance(119.9)
        snap = ctrl.update()
        self.assertEqual(snap["effective_state"], "RED")
        self.assertEqual(snap["limits"]["max_workers"], 0)

        # At t=130.0 (120.0s >= 120s), increases by +1 tier only: RED -> ORANGE.
        clock.advance(0.1)
        snap = ctrl.update()
        self.assertEqual(snap["effective_state"], "ORANGE")
        self.assertEqual(snap["limits"]["max_workers"], 1)
        self.assertEqual(snap["limits"]["max_heavy_tasks"], 0)

        # Even if clock jumps by 500s in one step, only +1 tier per evaluation: ORANGE -> YELLOW.
        clock.advance(500.0)
        snap = ctrl.update()
        self.assertEqual(snap["effective_state"], "YELLOW")
        self.assertEqual(snap["limits"]["max_workers"], 2)
        self.assertEqual(snap["limits"]["max_heavy_tasks"], 0)

        # Partial regression to ORANGE resets continuous safer timer for YELLOW -> GREEN.
        clock.advance(60.0)
        current["sample"] = _make_sample(mem_available_gib=1.2)  # ORANGE -> immediate downgrade!
        snap = ctrl.update()
        self.assertEqual(snap["effective_state"], "ORANGE")

        # Recover back to GREEN and step ORANGE -> YELLOW -> GREEN cleanly.
        clock.advance(10.0)
        current["sample"] = _make_sample(mem_available_gib=4.0)
        self.assertEqual(ctrl.update()["effective_state"], "ORANGE")

        clock.advance(120.0)
        self.assertEqual(ctrl.update()["effective_state"], "YELLOW")

        clock.advance(119.0)
        self.assertEqual(ctrl.update()["effective_state"], "YELLOW")

        clock.advance(1.0)
        snap = ctrl.update()
        self.assertEqual(snap["effective_state"], "GREEN")
        self.assertEqual(snap["limits"], resource_controller.STATE_LIMITS["GREEN"])


class TestWorkflowIntegrationAndCLI(unittest.TestCase):
    def tearDown(self) -> None:
        common.reset_admission_controller()

    def test_red_state_blocks_non_dry_run_workflows_and_dispatchers(self) -> None:
        red_ctrl = resource_controller.AdmissionController(
            sampler=lambda: _make_sample(mem_available_gib=0.4)
        )
        common.reset_admission_controller(red_ctrl)

        dispatch = common.dispatch_agy_review("reviewer_a_math", "Audit", dry_run=False)
        self.assertIn(dispatch["mode"], {"resource_deferred", "env_blocker"})
        self.assertFalse(dispatch["admission"]["would_admit"])

        ser = common.run_serialized_command([sys.executable, "-c", "print('hi')"])
        self.assertEqual(ser["status"], "resource_deferred")
        self.assertEqual(ser["returncode"], 75)

        self.assertEqual(w01_full_chapter_audit.run_w01(root=ROOT, dry_run=False)["status"], "resource_deferred")
        self.assertEqual(w02_leitbeispiel_continuity.run_w02(root=ROOT, dry_run=False)["status"], "resource_deferred")
        self.assertEqual(w03_mathematical_reconstruction.run_w03(root=ROOT, dry_run=False)["status"], "resource_deferred")
        self.assertEqual(w04_algorithm_reconstruction.run_w04(root=ROOT, dry_run=False)["status"], "resource_deferred")
        self.assertEqual(w05_figure_audit.run_w05(root=ROOT, dry_run=False)["status"], "resource_deferred")
        self.assertEqual(w06_laboratory_audit.run_w06(root=ROOT, dry_run=False)["status"], "resource_deferred")
        self.assertEqual(w07_review_fix_reverify.run_w07(root=ROOT, dry_run=False)["status"], "resource_deferred")
        self.assertEqual(w08_pdf_page_audit.run_w08(root=ROOT, dry_run=False)["status"], "resource_deferred")
        self.assertEqual(w09_incremental_main_review.run_w09(root=ROOT, dry_run=False)["status"], "resource_deferred")
        w10_res = w10_final_release_acceptance.run_w10(root=ROOT, dry_run=False)
        self.assertEqual(w10_res["status"], "resource_deferred")
        self.assertEqual(w10_res["release_verdict"], "FAIL")

        gate_res = run_didactic_gates.evaluate_gate("G-DID-01", root=ROOT, dry_run=False)
        self.assertEqual(gate_res["status"], "FAIL")
        self.assertTrue(any("Resource admission denied" in e for e in gate_res["errors"]))

        # Dry-run structural checks remain unblocked and report admission metadata.
        w01_dry = w01_full_chapter_audit.run_w01(root=ROOT, dry_run=True)
        self.assertEqual(w01_dry["status"], "pass")
        self.assertIn("admission", w01_dry)
        self.assertFalse(w01_dry["admission"]["would_admit"])

    def test_orange_allows_light_but_defers_heavy(self) -> None:
        orange_ctrl = resource_controller.AdmissionController(
            sampler=lambda: _make_sample(mem_available_gib=1.2)
        )
        common.reset_admission_controller(orange_ctrl)

        heavy_res = common.run_serialized_command(
            [sys.executable, "-c", "print('should-not-run')"],
            task_kind="heavy",
        )
        self.assertEqual(heavy_res["status"], "resource_deferred")

        light_res = common.run_serialized_command(
            [sys.executable, "-c", "print('light-ok')"],
            task_kind="light",
        )
        self.assertEqual(light_res["status"], "executed")
        self.assertEqual(light_res["returncode"], 0)
        self.assertIn("light-ok", light_res["stdout"])

    def test_cli_status_json_is_valid_ascii(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "tools/review_workflows/resource_controller.py",
                "--status",
                "--json",
                "--interval",
                "0.05",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        proc.stdout.encode("ascii")
        payload = json.loads(proc.stdout)
        self.assertIn(payload["effective_state"], resource_controller.STATE_ORDER)
        self.assertIn("limits", payload)
        self.assertIn("sample", payload)
        self.assertIn("mem_available_gib", payload["sample"])
        self.assertIn("evaluation", payload)


if __name__ == "__main__":
    unittest.main()
