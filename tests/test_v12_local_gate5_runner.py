"""Fixture-only tests for publication invocation and durable run readback."""

import json
import multiprocessing
import os
import tempfile
import time
import unittest
from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial
from pathlib import Path
from threading import Event
from unittest.mock import patch

from tests.test_v12_candidate_readiness import candidate_fixture
from tools.review_workflows import v12_local_gate5 as gate5
from tools.review_workflows.v12_local_gate5_runner import local_publication


class LocalPublication(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        scratch = Path(tmp.name)
        self.authority = scratch / "authority"
        self.authority.mkdir()
        self.checkout = scratch / "checkout"
        self.checkout.mkdir()
        self.stage = self.authority / "first-candidate-stage"
        self.report = self.authority / "first-candidate-gates" / "publication_report.json"
        self.reservation = self.authority / "first-candidate.json"
        self.history = self.authority / "first-candidate-run.json"
        self.invocations = []
        self.worker = None
        self.accepted = None
        self.workers = ThreadPoolExecutor(max_workers=1)
        self.addCleanup(self.workers.shutdown)
        self.release = Event()
        self.release.set()
        self.addCleanup(self.release.set)

        draft, review, _ = candidate_fixture()
        deployment = {name: review[name] for name in ("repository", "pr", "head", "base")}
        deployment["tree"] = "e" * 40
        self.key = dict(deployment, edition="v12.0", mode="produce_candidate")
        trust_path = scratch / "fixture-deployment.json"
        trust_path.write_text(json.dumps(deployment), encoding="ascii")
        self.context = dict(checkout=self.checkout, trust_path=trust_path, checkout_head=deployment["head"],
                            checkout_tree=deployment["tree"], draft=draft, receipt=b"fixture", signature=b"")
        verify = patch.object(gate5, "_verify_source_review", return_value=(int(time.time()), 3600))
        verify.start()
        self.addCleanup(verify.stop)

    def call(self, **overrides):
        context = dict(self.context, verify_active=self.verify_active)
        return local_publication(self.authority, **dict(context, **overrides))

    def verify_active(self, run):
        binding = {name: run[name] for name in ("key", "reservation_id", "run_id", "attempt")}
        return self.worker is not None and not self.worker.done() and binding == self.accepted

    def launch_fixture(self, argv, *, cwd, run, record_run, status="in_progress", exit_code=0):
        self.assertEqual(cwd, self.checkout)
        self.assertEqual(argv, (
            "python3", "scripts/run_quality_gates.py", "--gate", "publication",
            "--expected-edition", "v12.0", "--publication-stage", str(self.stage),
            "--output-dir", str(self.report.parent),
        ))
        reserved = json.loads(self.reservation.read_bytes())
        self.assertEqual(reserved["state"], "STARTING")
        self.assertEqual(reserved["key"], self.key)
        self.assertEqual(run, dict(key=self.key, reservation_id=reserved["reservation_id"], run_id=1, attempt=1))
        self.assertFalse(self.history.exists())
        started = Future()

        def execute():
            self.accepted = run
            if status == "in_progress":
                self.invocations.append(argv)
            started.set_result(record_run(status))
            self.assertTrue(self.release.wait(timeout=10))
            if status == "queued":
                self.invocations.append(argv)
                record_run("in_progress")
            if exit_code is None:
                raise TimeoutError("fixture: worker lost")
            self.stage.mkdir()
            self.report.parent.mkdir()
            self.report.write_bytes(b"fixture report")
            record_run("completed", exit_code=exit_code)

        self.worker = self.workers.submit(execute)
        return started.result(timeout=5)

    def after_worker(self):
        self.worker.result(timeout=5)
        return self.call(verify_active=None)

    def test_requires_launcher_verifier_and_matching_observations(self):
        self.assertEqual(self.call()["state"], "HOLD")
        self.assertEqual(self.call(launch_gate=self.launch_fixture, verify_active=None)["state"], "HOLD")
        self.assertEqual(self.call(checkout_tree="d" * 40, launch_gate=self.launch_fixture)["state"], "HOLD")
        self.assertFalse(self.reservation.exists())
        self.assertFalse(self.history.exists())
        self.assertEqual(self.invocations, [])

    def test_concurrent_calls_invoke_once_and_reuse_original_locations(self):
        self.release.clear()
        active = dict(state="EXISTING_RUN", run_id=1, attempt=1, status="in_progress")
        self.assertEqual(self.call(launch_gate=self.launch_fixture), active)
        with ThreadPoolExecutor(max_workers=1) as pool:
            try:
                second = pool.submit(self.call, launch_gate=self.launch_fixture)
                self.assertEqual(second.result(timeout=5), active)
                self.assertFalse(self.worker.done())
                self.assertFalse(self.report.exists())
                self.assertEqual(len(self.invocations), 1)
            finally:
                self.release.set()
        finished = dict(active, status="completed", publication_stage=str(self.stage),
                        publication_report=str(self.report))
        self.assertEqual(self.after_worker(), finished)
        self.assertEqual(self.call(launch_gate=self.launch_fixture), finished)
        self.assertEqual(len(self.invocations), 1)

    def test_queued_worker_is_reused_before_execution(self):
        self.release.clear()
        queued = dict(state="EXISTING_RUN", run_id=1, attempt=1, status="queued")
        self.assertEqual(self.call(launch_gate=partial(self.launch_fixture, status="queued")), queued)
        self.assertEqual(self.call(), queued)
        self.assertEqual(self.invocations, [])
        self.release.set()
        self.assertEqual(self.after_worker()["status"], "completed")
        self.assertEqual(len(self.invocations), 1)

    def test_completion_during_active_readback_reuses_original_report(self):
        self.release.clear()
        self.assertEqual(self.call(launch_gate=self.launch_fixture)["status"], "in_progress")

        def finish(run):
            self.release.set()
            self.worker.result(timeout=5)
            return self.verify_active(run)

        finished = self.call(verify_active=finish)
        self.assertEqual(finished["status"], "completed")
        self.assertEqual(finished["publication_report"], str(self.report))
        self.assertEqual(len(self.invocations), 1)

    def test_lost_ack_reconciles_durable_active_start(self):
        self.release.clear()

        def lose_ack(*args, **kwargs):
            self.launch_fixture(*args, **kwargs)
            raise TimeoutError("fixture: acknowledgement lost")

        self.assertIn("acknowledgement lost", self.call(launch_gate=lose_ack)["reason"])
        self.assertEqual(json.loads(self.reservation.read_bytes())["state"], "STARTING")
        self.assertEqual(self.call(), dict(state="EXISTING_RUN", run_id=1, attempt=1, status="in_progress"))
        self.release.set()
        self.assertEqual(self.after_worker()["status"], "completed")
        self.assertEqual(len(self.invocations), 1)

    def test_prelaunch_record_without_accepted_job_stays_on_hold(self):
        def announce(*args, record_run, **kwargs):
            return record_run("in_progress")

        self.assertIn("outcome unknown", self.call(launch_gate=announce)["reason"])
        self.assertEqual(json.loads(self.reservation.read_bytes())["state"], "STARTING")
        self.assertIn("outcome unknown", self.call(launch_gate=self.launch_fixture)["reason"])
        self.assertEqual(self.invocations, [])

    def test_hard_crash_before_acknowledged_start_does_not_retry(self):
        def crash(*args, **kwargs):
            os._exit(73)

        actor = multiprocessing.get_context("fork").Process(target=self.call, kwargs=dict(launch_gate=crash))
        actor.start()
        try:
            actor.join(5)
            self.assertEqual(actor.exitcode, 73)
        finally:
            if actor.is_alive():
                actor.kill()
            actor.join()
            actor.close()
        self.assertEqual(json.loads(self.reservation.read_bytes())["state"], "STARTING")
        self.assertFalse(self.history.exists())
        self.assertIn("unique local run readback required", self.call(launch_gate=self.launch_fixture)["reason"])
        self.assertEqual(self.invocations, [])

    def test_known_failure_keeps_terminal_run_and_does_not_retry(self):
        def fail(*args, **kwargs):
            return self.launch_fixture(*args, **kwargs, exit_code=2)

        self.call(launch_gate=fail)
        self.assertEqual(self.after_worker()["state"], "HOLD")
        failed = self.history.read_bytes()
        self.assertEqual(json.loads(failed)["conclusion"], "failure")
        self.assertEqual(self.call(launch_gate=fail)["state"], "HOLD")
        self.assertEqual(self.history.read_bytes(), failed)
        self.assertEqual(len(self.invocations), 1)

    def test_worker_crash_after_accepted_start_blocks_readback_and_retry(self):
        self.release.clear()

        def interrupt(*args, **kwargs):
            return self.launch_fixture(*args, **kwargs, exit_code=None)

        self.assertEqual(self.call(launch_gate=interrupt)["status"], "in_progress")
        self.release.set()
        with self.assertRaisesRegex(TimeoutError, "worker lost"):
            self.worker.result(timeout=5)
        self.assertEqual(json.loads(self.history.read_bytes())["status"], "in_progress")
        self.assertIn("outcome unknown", self.call(launch_gate=self.launch_fixture)["reason"])
        self.assertEqual(len(self.invocations), 1)

    def test_missing_original_report_blocks_reuse_without_rerun(self):
        self.call(launch_gate=self.launch_fixture)
        self.assertEqual(self.after_worker()["status"], "completed")
        self.report.unlink()
        self.assertIn("report unavailable", self.call(launch_gate=self.launch_fixture)["reason"])
        self.assertEqual(len(self.invocations), 1)

    def test_existing_stage_blocks_execution(self):
        self.stage.symlink_to(self.checkout / "missing", target_is_directory=True)
        self.assertIn("must be unused", self.call(launch_gate=self.launch_fixture)["reason"])
        self.assertEqual(self.invocations, [])
        self.assertFalse(self.history.exists())

    def test_conflicting_readback_preserves_reservation(self):
        self.call(launch_gate=self.launch_fixture)
        self.assertEqual(self.after_worker()["status"], "completed")
        bound = self.reservation.read_bytes()
        run = json.loads(self.history.read_bytes())
        for conflict in (dict(key=dict(self.key, base="f" * 40)), dict(reservation_id="f" * 32)):
            with self.subTest(conflict=conflict):
                self.history.write_text(json.dumps(dict(run, **conflict)), encoding="ascii")
                self.assertEqual(self.call(launch_gate=self.launch_fixture)["state"], "HOLD")
        self.assertEqual(self.reservation.read_bytes(), bound)
        self.assertEqual(len(self.invocations), 1)
