"""Synthetic provider admission at the local Gate 5 runner boundary."""

import json
import tempfile
import unittest
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from tests.test_v12_candidate_readiness import candidate_fixture
from tools.review_workflows import v12_local_gate5 as gate5
from tools.review_workflows.v12_local_gate5_runner import local_publication


class ProviderAdmission(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(temporary.cleanup)
        scratch = Path(temporary.name)
        self.authority = scratch / "authority"
        self.authority.mkdir()
        self.checkout = scratch / "checkout"
        self.checkout.mkdir()
        self.trust_path = scratch / "deployment.json"
        self.reservation = self.authority / "first-candidate.json"
        self.history = self.authority / "first-candidate-run.json"
        self.now = 1_000
        clock = patch.object(gate5, "time", Mock(time=lambda: self.now))
        clock.start()
        self.addCleanup(clock.stop)
        signature = patch.object(gate5, "_verify_ed25519_signature")
        self.openssl = signature.start()
        self.addCleanup(signature.stop)
        self.addCleanup(self.openssl.assert_not_called)

        self.draft, receipt, _ = candidate_fixture()
        self.policy = {field: receipt[field] for field in ("repository", "pr", "head", "base", "edition")}
        self.policy.update(algorithm="provider", tree="e" * 40, role=gate5.ROLE, purpose=gate5.PURPOSE,
                           source_author="fixture:author", issuer_id="fixture:issuer", reviewer_id="fixture:reviewer",
                           workflow_ids=["fixture:workflow", "fixture:ci"], max_age_seconds=60, max_status_age_seconds=5)
        self.key = {field: self.policy[field] for field in ("repository", "pr", "head", "tree", "base", "edition")}
        self.key["mode"] = gate5.MODE
        self.receipt = dict(receipt, issue=132, scope="SOURCE_132", verdict="PASS", tree=self.key["tree"],
                            mode=gate5.MODE, role=gate5.ROLE, purpose=gate5.PURPOSE,
                            author=self.policy["source_author"], issued_at=self.now - 10,
                            findings=[dict(severity="P4", non_blocking=True)])
        self.observation = gate5.ProviderSourceReview(
            issuer_id=self.policy["issuer_id"], reviewer_id=self.policy["reviewer_id"], review_id="fixture:review",
            status="active", active_count=1, revoked=False, conflicting=False, observed_at=self.now,
            receipt=json.dumps(self.receipt).encode("ascii"),
        )
        self.verifier = Mock(return_value=self.observation)
        self.launch = Mock(side_effect=self.accept_fixture)
        self.write_policy(self.policy)

    def write_policy(self, policy):
        self.trust_path.write_text(json.dumps(policy), encoding="ascii")

    def call(self, **overrides):
        args = dict(checkout=self.checkout, trust_path=self.trust_path, checkout_head=self.key["head"],
                    checkout_tree=self.key["tree"], draft=self.draft, review_id=self.observation.review_id,
                    verify_provider_review=self.verifier, verify_active=lambda run: True, launch_gate=self.launch)
        return local_publication(self.authority, **dict(args, **overrides))

    def accept_fixture(self, argv, *, cwd, run, record_run):
        record = json.loads(self.reservation.read_bytes())
        self.assertEqual((record["state"], record["key"], record["reservation_id"]),
                         ("STARTING", self.key, run["reservation_id"]))
        return record_run("queued")

    def assert_hold_before_start(self, **overrides):
        result = self.call(**overrides)
        self.assertEqual(result["state"], "HOLD", result)
        self.assertFalse(self.reservation.exists())
        self.assertFalse(self.history.exists())
        self.launch.assert_not_called()
        return result

    def test_exact_review_reserves_once_and_reconciles_lost_ack(self):
        def lose_ack(*args, **kwargs):
            self.accept_fixture(*args, **kwargs)
            raise TimeoutError("fixture acknowledgement lost")

        self.launch.side_effect = lose_ack
        self.assertIn("acknowledgement lost", self.call()["reason"])
        self.assertEqual(json.loads(self.reservation.read_bytes())["state"], "STARTING")
        self.verifier.assert_called_once_with(issuer_id=self.observation.issuer_id,
                                              reviewer_id=self.observation.reviewer_id,
                                              candidate_key=self.key, review_id=self.observation.review_id)
        self.assertEqual(self.call(launch_gate=None),
                         dict(state="EXISTING_RUN", run_id=1, attempt=1, status="queued"))
        self.assertEqual(json.loads(self.reservation.read_bytes())["state"], "BOUND")
        self.launch.assert_called_once()
        self.assertEqual(self.verifier.call_count, 2)

    def test_policy_requires_explicit_mode_and_independent_ids(self):
        for changes in (dict(algorithm="unknown"), dict(algorithm="ed25519"), dict(public_key_pem="fixture"),
                        dict(issuer_id=self.policy["source_author"]), dict(reviewer_id=self.policy["source_author"]),
                        dict(issuer_id="fixture:workflow"), dict(reviewer_id="fixture:ci"),
                        dict(reviewer_id=self.policy["issuer_id"]), dict(reviewer_id=""), dict(workflow_ids=[]),
                        dict(max_status_age_seconds=True), dict(edition="v11.1")):
            with self.subTest(changes=changes):
                self.write_policy(dict(self.policy, **changes))
                self.assert_hold_before_start()
        for field in ("algorithm", "issuer_id", "reviewer_id", "source_author", "workflow_ids"):
            with self.subTest(missing=field):
                self.write_policy({name: value for name, value in self.policy.items() if name != field})
                self.assert_hold_before_start()
        self.verifier.assert_not_called()

    def test_provider_inputs_require_launcher_and_external_policy(self):
        for overrides in (dict(verify_provider_review=None), dict(review_id=None), dict(receipt=b"dispatch claim"),
                          dict(signature=b"ordinary CI"), dict(checkout_tree="d" * 40)):
            with self.subTest(overrides=overrides):
                self.assert_hold_before_start(**overrides)
        internal = self.checkout / "deployment.json"
        internal.write_bytes(self.trust_path.read_bytes())
        self.assert_hold_before_start(trust_path=internal)
        self.verifier.assert_not_called()

    def test_signed_mode_rejects_provider_inputs(self):
        signed = {name: value for name, value in self.policy.items() if name not in gate5.PROVIDER_FIELDS}
        self.write_policy(dict(signed, algorithm="ed25519"))
        with patch.object(gate5, "_verify_source_review") as verify_signed:
            self.assert_hold_before_start(receipt=b"fixture", signature=b"fixture")
            verify_signed.assert_not_called()
        self.verifier.assert_not_called()

    def test_unavailable_or_unauthenticated_observation_and_no_fallback(self):
        with patch.object(gate5, "_verify_source_review") as verify_signed:
            for value in (None, dict(status="APPROVED"), dict(conclusion="success")):
                with self.subTest(value=value):
                    self.verifier.return_value = value
                    self.assert_hold_before_start()
            self.verifier.side_effect = TimeoutError("fixture")
            self.assertIn("provider source review unavailable", self.assert_hold_before_start()["reason"])
            verify_signed.assert_not_called()

    def test_only_unique_active_matching_observation_is_accepted(self):
        for changes in (dict(status="unknown"), dict(status="APPROVED"), dict(active_count=0), dict(active_count=2),
                        dict(active_count=True), dict(revoked=True), dict(conflicting=True), dict(revoked=None),
                        dict(issuer_id="fixture:another-issuer"), dict(reviewer_id="fixture:another-reviewer"),
                        dict(review_id="fixture:another-review"), dict(observed_at=self.now + 1),
                        dict(observed_at=self.now - 6)):
            with self.subTest(changes=changes):
                self.verifier.return_value = replace(self.observation, **changes)
                self.assert_hold_before_start()

    def test_review_uses_shared_source_binding_and_gates(self):
        changes = dict(head="f" * 40, tree="f" * 40, base="f" * 40, repository="fixture/other", pr=151,
                       edition="v11.1", issue=131, scope="SOURCE_DELTA", verdict="HOLD", mode="release_check",
                       purpose="other", author="fixture:another-author", role="ci", reviewer="workflow",
                       decision="APPROVED", issued_at=self.now + 1, source_gates={},
                       findings=[dict(severity="P4")])
        cases = [{field: value} for field, value in changes.items()]
        cases.extend((dict(issued_at=self.now - 61), dict(findings=[dict(severity="P3", non_blocking=True)])))
        for change in cases:
            with self.subTest(change=change):
                receipt = json.dumps(dict(self.receipt, **change)).encode("ascii")
                self.verifier.return_value = replace(self.observation, receipt=receipt)
                self.assert_hold_before_start()
        self.verifier.return_value = replace(self.observation, observed_at=self.now - 2,
                                             receipt=json.dumps(dict(self.receipt, issued_at=self.now - 1)).encode("ascii"))
        self.assertIn("predates", self.assert_hold_before_start()["reason"])

    def test_both_freshness_limits_are_rechecked_under_lock(self):
        lock = gate5.common.serialized_heavy_lock

        @contextmanager
        def enter_after_expiry(path):
            self.verifier.assert_called_once()
            with lock(path):
                self.now += 6
                yield

        for limits, message in ((dict(), "provider status observation"),
                                (dict(max_age_seconds=15, max_status_age_seconds=10), "source review")):
            with self.subTest(limits=limits), patch.object(gate5.common, "serialized_heavy_lock", enter_after_expiry):
                self.now = 1_000
                self.verifier.reset_mock()
                self.write_policy(dict(self.policy, **limits))
                self.assertIn(message + " is stale", self.assert_hold_before_start()["reason"])
                self.verifier.assert_called_once()

    def test_expiry_while_syncing_starting_does_not_launch_or_retry(self):
        persist = gate5._persist

        def sync_starting(path, record):
            persist(path, record)
            self.now += 6

        with patch.object(gate5, "_persist", sync_starting):
            self.assertIn("provider status observation is stale", self.call()["reason"])
        self.assertEqual(json.loads(self.reservation.read_bytes())["state"], "STARTING")
        self.verifier.return_value = replace(self.observation, observed_at=self.now)
        self.assertEqual(self.call()["state"], "HOLD")
        self.assertFalse(self.history.exists())
        self.launch.assert_not_called()
