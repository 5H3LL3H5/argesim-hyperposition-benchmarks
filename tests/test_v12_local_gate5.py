"""Offline local Gate 5 fixtures with ephemeral test keys and a fake producer."""

import json
import multiprocessing
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from scripts import v12_candidate_readiness as readiness
from tests.test_v12_candidate_readiness import candidate_fixture
from tools.review_workflows import v12_local_gate5 as gate5


class FakeRunner:
    def __init__(self, directory, behavior="ack"):
        self.directory = directory
        self.reservation = directory / "first-candidate.json"
        self.history = directory / "fake-runs.json"
        self.invocations = directory / "fake-invocations"
        self.behavior = behavior
        self.read_keys = []

    def read_runs(self, key):
        self.read_keys.append(key)
        return json.loads(self.history.read_bytes()) if self.history.exists() else []

    def produce(self, key, reservation_id):
        assert json.loads(self.reservation.read_bytes()) == dict(
            state="STARTING", key=key, reservation_id=reservation_id)
        with self.invocations.open("a", encoding="ascii") as handle:
            handle.write("start\n")
        if self.behavior == "crash":
            os._exit(73)
        status, conclusion = ("in_progress", None) if self.behavior == "active" else ("completed", "success")
        run = dict(key=key, reservation_id=reservation_id, run_id=19, attempt=1,
                   status=status, conclusion=conclusion)
        self.history.write_text(json.dumps([run]), encoding="ascii")
        if self.behavior == "lost_ack":
            raise TimeoutError("lost producer acknowledgement")
        return (20, 1) if self.behavior == "wrong_ack" else (19, 1)


def _actor(directory, trust, context, receipt, signature, behavior, results, barrier=None):
    runner = FakeRunner(directory, behavior)
    if barrier is not None:
        barrier.wait(timeout=15)
    results.put(gate5.local_gate5(directory, trust_path=trust, receipt=receipt, signature=signature,
                                 read_runs=runner.read_runs, producer=runner.produce, **context))


class LocalGate5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.signing_dir = Path(tmp.name)
        cls.key = cls.signing_dir / "fixture-signing.pem"
        cls.other_key = cls.signing_dir / "other-fixture-signing.pem"
        for key in (cls.key, cls.other_key):
            subprocess.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(key)],
                           check=True, capture_output=True)
        cls.public_key = subprocess.check_output(
            ["openssl", "pkey", "-in", str(cls.key), "-pubout"], text=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.trust = self.directory / "fixture-public-trust.json"
        draft, review, _ = candidate_fixture()
        tree = "e" * 40
        self.context = dict(checkout_head=draft["head"]["sha"], checkout_tree=tree, draft=draft)
        self.trust_config = dict(role=gate5.ROLE, purpose=gate5.PURPOSE, reviewer="Astra",
                                 algorithm="ed25519", source_author="Sol", max_age_seconds=3600,
                                 public_key_pem=self.public_key, repository=readiness.REPO,
                                 pr=readiness.PR, head=review["head"], tree=tree, base=review["base"])
        self.trust.write_text(json.dumps(self.trust_config), encoding="ascii")
        self.review = dict(review, issue=132, scope="SOURCE_132", verdict="PASS", tree=tree, mode=gate5.MODE,
                           role=gate5.ROLE, purpose=gate5.PURPOSE, author="Sol",
                           issued_at=int(time.time()))
        # Deliberately sign formatted bytes with trailing whitespace.
        self.receipt = json.dumps(self.review, indent=2).encode("ascii") + b"\n"
        self.signature = self.sign(self.receipt)
        self.runner = FakeRunner(self.directory)

    def sign(self, receipt, key=None):
        message = self.directory / "fixture-review.json"
        message.write_bytes(receipt)
        return subprocess.check_output(["openssl", "pkeyutl", "-sign", "-inkey", str(key or self.key),
                                        "-rawin", "-in", str(message)])

    def call(self, *, receipt=None, signature=None, behavior="ack", start=True, **context):
        self.runner.behavior = behavior
        return gate5.local_gate5(self.directory, trust_path=self.trust,
                                 receipt=self.receipt if receipt is None else receipt,
                                 signature=self.signature if signature is None else signature,
                                 read_runs=self.runner.read_runs, producer=self.runner.produce if start else None,
                                 **dict(self.context, **context))

    def run_actors(self, count, behavior, exitcode=0):
        ctx = multiprocessing.get_context("spawn")
        barrier = ctx.Barrier(count) if count > 1 else None
        results = ctx.Queue()
        processes = []
        try:
            for _ in range(count):
                process = ctx.Process(target=_actor, args=(self.directory, self.trust, self.context, self.receipt,
                                      self.signature, behavior, results, barrier))
                process.start()
                processes.append(process)
            for process in processes:
                process.join(20)
                self.assertEqual(process.exitcode, exitcode)
            return [results.get(timeout=5) for _ in processes] if not exitcode else []
        finally:
            for process in processes:
                if process.is_alive():
                    process.kill()
                process.join()
                process.close()
            results.close()

    def assert_one_invocation(self):
        self.assertEqual(self.runner.invocations.read_bytes(), b"start\n")

    def test_concurrent_processes_start_once_and_reuse_completion(self):
        expected = dict(state="EXISTING_RUN", run_id=19, attempt=1, status="completed")
        self.assertEqual(self.run_actors(2, "ack"), [expected, expected])
        completed = self.runner.reservation.read_bytes()
        record = json.loads(completed)
        self.assertEqual(record["state"], "BOUND")
        for field in ("head", "tree", "base"):
            self.assertEqual(record["key"][field], self.trust_config[field])
        self.assertEqual(self.call(start=False), expected)
        self.assertEqual(self.runner.reservation.read_bytes(), completed)
        self.assert_one_invocation()

    def test_changed_draft_requires_fresh_expected_pins_and_matching_review(self):
        head, tree, base = "c" * 40, "d" * 40, "f" * 40
        draft = self.context["draft"]
        draft = dict(draft, head=dict(draft["head"], sha=head), base=dict(draft["base"], sha=base))
        context = dict(checkout_head=head, checkout_tree=tree, draft=draft)
        receipt = json.dumps(dict(self.review, head=head, tree=tree, base=base)).encode("ascii")
        signature = self.sign(receipt)

        self.assertIn("deployment pins disagree",
                      self.call(receipt=receipt, signature=signature, **context)["reason"])
        self.trust.write_text(json.dumps(dict(self.trust_config, head=head, tree=tree, base=base)), encoding="ascii")
        self.assertEqual(self.call(**context)["state"], "HOLD")
        self.assertEqual(self.runner.read_keys, [])
        self.assertFalse(self.runner.reservation.exists())

        self.assertEqual(self.call(receipt=receipt, signature=signature, **context)["state"], "EXISTING_RUN")
        key = dict(repository=readiness.REPO, pr=readiness.PR, head=head, tree=tree, base=base,
                   edition=readiness.EDITION, mode=gate5.MODE)
        self.assertEqual(self.runner.read_keys, [key, key])
        self.assertEqual(json.loads(self.runner.reservation.read_bytes())["key"], key)
        self.assertEqual(self.runner.read_runs(key)[0]["key"], key)
        self.assert_one_invocation()

    def test_matching_config_and_signature_still_require_current_checkout_and_draft(self):
        draft = self.context["draft"]
        for context in (
            dict(checkout_head="c" * 40),
            dict(checkout_tree="d" * 40),
            dict(draft=dict(draft, head=dict(draft["head"], sha="c" * 40))),
            dict(draft=dict(draft, base=dict(draft["base"], sha="c" * 40))),
            dict(draft=dict(draft, number=151)),
            dict(draft=dict(draft, draft=False)),
        ):
            with self.subTest(context=context):
                self.assertEqual(self.call(**context)["state"], "HOLD")
        self.assertEqual(self.runner.read_keys, [])
        self.assertFalse(self.runner.reservation.exists())
        self.assertFalse(self.runner.invocations.exists())

    def test_deployment_configuration_requires_all_pins_and_draft_identity(self):
        for field in ("head", "tree", "base", "repository", "pr"):
            with self.subTest(missing=field):
                config = self.trust_config.copy()
                del config[field]
                self.trust.write_text(json.dumps(config), encoding="ascii")
                self.assertEqual(self.call()["state"], "HOLD")
        for updates in (dict(head="abc"), dict(repository="another/repo"), dict(pr=152.0)):
            with self.subTest(config=updates):
                self.trust.write_text(json.dumps(dict(self.trust_config, **updates)), encoding="ascii")
                self.assertEqual(self.call()["state"], "HOLD")
        self.assertEqual(self.runner.read_keys, [])
        self.assertFalse(self.runner.reservation.exists())

    def test_lost_ack_reconciles_without_rerun(self):
        self.assertEqual(self.call(behavior="lost_ack")["state"], "HOLD")
        self.assertEqual(json.loads(self.runner.reservation.read_bytes())["state"], "STARTING")
        found, = self.run_actors(1, "ack")
        self.assertEqual((found["state"], found["run_id"], found["attempt"]), ("EXISTING_RUN", 19, 1))
        self.assert_one_invocation()

    def test_active_attempt_stays_bound_through_completion(self):
        active = self.call(behavior="active")
        self.assertEqual(active, dict(state="EXISTING_RUN", run_id=19, attempt=1, status="in_progress"))
        run, = self.runner.read_runs(None)
        self.runner.history.write_text(json.dumps([dict(run, status="completed", conclusion="success")]),
                                       encoding="ascii")
        self.assertEqual(self.call(start=False), dict(active, status="completed"))
        self.assertEqual(self.call(), dict(active, status="completed"))
        self.assert_one_invocation()

    def test_hard_crash_keeps_starting_and_cannot_relaunch(self):
        self.run_actors(1, "crash", exitcode=73)
        starting = self.runner.reservation.read_bytes()
        self.assertEqual(json.loads(starting)["state"], "STARTING")
        found, = self.run_actors(1, "ack")
        self.assertEqual(found["state"], "HOLD")
        self.assertEqual(self.runner.reservation.read_bytes(), starting)
        self.assert_one_invocation()

    def test_detached_exact_bytes_and_owner_pinned_key_required(self):
        for receipt, signature in (
            (self.receipt, b""),
            (self.receipt.rstrip(), self.signature),
            (self.receipt, self.sign(self.receipt, self.other_key)),
            (b'{"issue":132,"issue":132}', self.sign(b'{"issue":132,"issue":132}')),
        ):
            with self.subTest(receipt=receipt[-16:], signature_size=len(signature)):
                self.assertEqual(self.call(receipt=receipt, signature=signature)["state"], "HOLD")
        for updates in (dict(role="author"), dict(purpose="w10"), dict(reviewer="Sol"),
                        dict(source_author="astra"), dict(public_key_pem="invalid")):
            with self.subTest(trust=updates):
                self.trust.write_text(json.dumps(dict(self.trust_config, **updates)), encoding="ascii")
                self.assertEqual(self.call()["state"], "HOLD")
        self.trust.unlink()
        self.assertEqual(self.call()["state"], "HOLD")
        self.assertFalse(self.runner.reservation.exists())
        self.assertFalse(self.runner.invocations.exists())

    def test_signed_stale_incomplete_and_self_approved_reviews_hold(self):
        gates = self.review["source_gates"].copy()
        del gates["independent_source_tests"]
        for updates in (
            dict(head="c"*40), dict(tree="b"*40), dict(base="c"*40), dict(edition="v11.1"),
            dict(issued_at=self.review["issued_at"] - 3601),
            dict(issued_at=self.review["issued_at"] + 3600),
            dict(mode="release_check"), dict(scope="SOURCE_DELTA"), dict(verdict="PENDING"), dict(pr=152.0),
            dict(reviewer="Sol"), dict(author="Astra"), dict(source_gates=gates),
            dict(findings=[dict(severity="P3", non_blocking=True)]),
            dict(findings=[dict(severity="P4")]),
        ):
            with self.subTest(review=updates):
                receipt = json.dumps(dict(self.review, **updates)).encode("ascii")
                self.assertEqual(self.call(receipt=receipt, signature=self.sign(receipt))["state"], "HOLD")
        self.assertFalse(self.runner.reservation.exists())
        self.assertFalse(self.runner.invocations.exists())

    def test_readback_opens_no_alternate_run_or_attempt(self):
        self.assertEqual(self.call()["state"], "EXISTING_RUN")
        bound = self.runner.reservation.read_bytes()
        run, = self.runner.read_runs(None)
        for runs in (None, [], [run, run], [dict(run, run_id=20)], [dict(run, attempt=2)],
                     [dict(run, reservation_id="0"*32)], [dict(run, key=dict(run["key"], base="d"*40))],
                     [dict(run, key=dict(run["key"], tree="d"*40))],
                     [dict(run, status="in_progress", conclusion=None)], [dict(run, conclusion="failure")]):
            with self.subTest(runs=runs):
                self.runner.history.write_text(json.dumps(runs), encoding="ascii")
                self.assertEqual(self.call()["state"], "HOLD")
                self.assertEqual(self.runner.reservation.read_bytes(), bound)
        self.assert_one_invocation()

    def test_wrong_ack_stays_on_hold_and_is_preserved(self):
        self.assertEqual(self.call(behavior="wrong_ack")["state"], "HOLD")
        starting = self.runner.reservation.read_bytes()
        self.assertEqual(json.loads(starting)["ack"], [20, 1])
        self.assertEqual(self.call()["state"], "HOLD")
        self.assertEqual(self.runner.reservation.read_bytes(), starting)
        self.assert_one_invocation()

    def test_bad_state_and_unreserved_history_hold_without_launch(self):
        self.runner.reservation.write_bytes(b"{")
        self.assertEqual(self.call()["state"], "HOLD")
        self.assertEqual(self.runner.reservation.read_bytes(), b"{")
        self.runner.reservation.unlink()
        self.runner.history.write_text("[{}]", encoding="ascii")
        self.assertEqual(self.call()["state"], "HOLD")
        self.assertFalse(self.runner.reservation.exists())
        self.assertFalse(self.runner.invocations.exists())
