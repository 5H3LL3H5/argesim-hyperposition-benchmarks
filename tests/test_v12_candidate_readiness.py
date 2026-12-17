"""Offline observations at the boundary between Astra review and candidate production."""
import hashlib
import json
import unittest

from scripts import v12_candidate_readiness as ready


def candidate_fixture():
    head, base = "a" * 40, "b" * 40
    repo = {"full_name": ready.REPO}
    pr = dict(number=152, draft=True, state="open", head=dict(repo=repo, ref=ready.REF, sha=head),
                   base=dict(repo=repo, ref="main", sha=base))
    review = dict(reviewer="Astra", decision="accepted_for_produce_candidate", head=head,
                       pr=152, repository=ready.REPO, base=base, edition="v12.0", findings=[],
                       source_gates=dict(source="PASS", operator_source_tests="PASS",
                                         independent_source_tests="PASS", **{"didactic-delta-hosted": "PASS"}))
    run = dict(id=19, run_attempt=1, display_title="Studienbuch candidate=true release=false v12.0",
                    repository=repo, head_repository=repo, event="workflow_dispatch", path=ready.WORKFLOW,
                    head_sha=head, head_branch=ready.REF, status="queued", conclusion=None)
    return pr, review, run


class CandidateReadiness(unittest.TestCase):
    def setUp(self):
        self.pr, self.review, self.run = candidate_fixture()
        self.head, self.base = self.pr["head"]["sha"], self.pr["base"]["sha"]

    def assess(self, *runs, review=None, authenticated=True, first=True, total=None):
        data = json.dumps(self.review if review is None else review).encode()
        # This is the independent observer test double; there is no live verifier.
        digest = hashlib.sha256(data).hexdigest() if authenticated else None
        page = dict(workflow_runs=list(runs), total_count=len(runs) if total is None else total)
        return ready.assess(self.head, self.pr, page, data, verified_astra_sha256=digest, first_request=first)

    def test_ready_for_first_request_after_source_acceptance(self):
        result = self.assess()
        self.assertEqual((result["state"], result["ref"]), ("READY", ready.REF))
        self.assertEqual(result["inputs"], dict(produce_candidate=True, accepted_source_sha=self.head,
                                               expected_edition="v12.0", release_check=False))
        self.review["findings"] = [dict(severity="P4", non_blocking=True)]
        self.assertEqual(self.assess(dict(self.run, display_title="Studienbuch candidate=false release=false v12.0"))["state"], "READY")
        self.assertEqual(self.assess(dict(self.run, display_title="Studienbuch candidate=true release=false v11.1"))["state"], "READY")

    def test_resume_finds_the_same_run_and_attempt(self):
        for status, conclusion in (("queued", None), ("in_progress", None), ("completed", "success")):
            run = dict(self.run, status=status, conclusion=conclusion, run_attempt=2)
            with self.subTest(status=status):
                observed = self.assess(run, first=False)
                self.assertEqual((observed["state"], observed["run_id"], observed["attempt"]), ("EXISTING_RUN", 19, 2))
                self.assertEqual(self.assess(run, first=False), observed)
        self.assertEqual(self.assess(first=False)["state"], "HOLD")

    def test_incomplete_ambiguous_failed_and_stale_observations_hold(self):
        for updates in (dict(status="completed", conclusion="failure"), dict(status="waiting"),
                        dict(display_title="Studienbuch"), dict(event="pull_request"), dict(head_branch="other"),
                        dict(display_title="Studienbuch candidate=false release=true v12.0"),
                        dict(head_sha="d" * 40), dict(path=".github/workflows/other.yml")):
            with self.subTest(updates=updates):
                self.assertEqual(self.assess(dict(self.run, **updates))["state"], "HOLD")
        self.assertEqual(self.assess(total=1)["state"], "HOLD")
        self.assertEqual(self.assess(self.run, dict(self.run, id=20))["state"], "HOLD")
        for side in ("base", "head"):
            old = self.pr[side]["sha"]
            self.pr[side]["sha"] = "c" * 40
            self.assertEqual(self.assess()["state"], "HOLD")
            self.pr[side]["sha"] = old

    def test_untrusted_or_blocking_receipt_cannot_select_candidate(self):
        self.review["trusted"] = True
        self.assertEqual(self.assess(authenticated=False)["state"], "HOLD")
        raw = json.dumps(self.review).encode()
        digest = hashlib.sha256(raw).hexdigest()
        page = dict(workflow_runs=[], total_count=0)
        changed = ready.assess(self.head, self.pr, page, raw + b" ", verified_astra_sha256=digest, first_request=True)
        self.assertEqual(changed["state"], "HOLD")
        for grade in ("P0", "P1", "P2", "P3", "unknown"):
            review = dict(self.review, findings=[dict(severity=grade, non_blocking=True)])
            self.assertEqual(self.assess(review=review)["state"], "HOLD")
        for finding in ({"severity": "P4"}, {"severity": "P4", "non_blocking": "true"}, "approved"):
            self.assertEqual(self.assess(review=dict(self.review, findings=[finding]))["state"], "HOLD")
        for field in ("reviewer", "decision", "repository", "pr", "base", "head", "edition", "findings"):
            incomplete = self.review.copy()
            del incomplete[field]
            self.assertEqual(self.assess(review=incomplete)["state"], "HOLD")
        for name in self.review["source_gates"]:
            gates = dict(self.review["source_gates"])
            del gates[name]
            self.assertEqual(self.assess(review=dict(self.review, source_gates=gates))["state"], "HOLD")
        gates = dict(self.review["source_gates"], independent_source_tests="PENDING")
        self.assertEqual(self.assess(review=dict(self.review, source_gates=gates))["state"], "HOLD")
