"""GitHub readback contract for the completed #152 W09 run."""
import io
import unittest
import zipfile

from scripts import pr_ci_receipt as ci

HEAD = "db81d4bd01254862dd77d6f82577b6c9992113c3"
BASE = "fd16647b3a08f2453e329d3e4bba21eb95228bbb"
MERGE = "65a5af24c172c95819aa4a1ab37bddae4eb48907"


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.pr = dict(number=152, state="open", merge_commit_sha=MERGE, head={"sha": HEAD},
                       base={"sha": BASE, "repo": {"full_name": ci.REPO}})
        self.run = dict(id=48304378279, run_attempt=1, status="completed", conclusion="success",
                        event="pull_request", repository={"full_name": ci.REPO}, path=ci.W09, head_sha=HEAD,
                        pull_requests=[dict(number=152, head={"sha": HEAD}, base={"sha": BASE})])

    def test_completed_impact_is_only_analysis(self):
        result = ci.receipt(self.pr, self.run, self.run, MERGE, [BASE, HEAD], 1)
        self.assertEqual(result, dict(repository=ci.REPO, pr=152, pr_head=HEAD, pr_base=BASE,
                                      checkout_merge=MERGE, workflow=ci.W09, run_id=48304378279,
                                      attempt=1, result="success", scope="impact_analysis_only"))

    def test_changed_base_merge_attempt_and_new_run(self):
        for pr, latest in [(dict(self.pr, base=dict(self.pr["base"], sha="a"*40)), self.run),
                           (dict(self.pr, merge_commit_sha="b"*40), self.run),
                           (self.pr, dict(self.run, run_attempt=2)), (self.pr, dict(self.run, id=48304378280))]:
            with self.subTest(pr=pr, latest=latest), self.assertRaises(ValueError):
                ci.receipt(pr, self.run, latest, MERGE, [BASE, HEAD], 1)

    def test_immutable_merge_parents_override_a_moving_pr_association(self):
        with self.assertRaises(ValueError):
            ci.receipt(self.pr, self.run, self.run, MERGE, ["a"*40, HEAD], 1)

    def test_checkout_log_is_scoped_to_action_step(self):
        step = dict(name="Check out repository with history for W09 diff", conclusion="success",
                    started_at="2026-12-09T12:42:34Z", completed_at="2026-12-09T12:42:50Z")
        jobs = [dict(name="job", steps=[step])]
        checkout = ("2026-12-09T12:42:34.90Z ##[group]Run actions/checkout@v4\n"
                    "2026-12-09T12:42:50.77Z [command]/usr/bin/git log -1 --format=%H\n"
                    f"2026-12-09T12:42:50.78Z {MERGE}\n")
        later = checkout.replace("12:42:", "12:45:").replace(MERGE, HEAD)
        for log, valid in ((later, False), (checkout + later, True)):
            with self.subTest(valid=valid), zipfile.ZipFile(io.BytesIO(), "w") as logs:
                logs.writestr("0_job.txt", log)
                if valid:
                    self.assertEqual(ci.checkout_commit(logs, jobs), MERGE)
                else:
                    with self.assertRaises(ValueError):
                        ci.checkout_commit(logs, jobs)
