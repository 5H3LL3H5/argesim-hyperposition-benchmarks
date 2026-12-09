"""Fixed pre-v12 graph and dry-run board handoffs using offline observations."""
import copy
import hashlib
import json
import unittest

from tools.review_workflows import common, project_control
from tools.review_workflows import v12_issue_handoff as handoff

PACKETS = {"band-I": 124, "band-II": 125, "band-III": 126, "atlas": 127,
           "listings": 128, "source-transfer": 131, "editorial-guide": 133,
           "teaching-pilots": 134, "registry": 138}
SOURCE = "1" * 40
VISUAL = {"band-I": "accepted_band_I_layout", "band-II": "accepted_band_II_layout",
          "band-III": "accepted_band_III_layout", "atlas": "accepted_atlas_embedding_and_layout",
          "listings": "accepted_listing_layout", "registry": "accepted_registry_pdf_integration"}


class V12IssueHandoff(unittest.TestCase):
    def setUp(self):
        self.nodes = common.load_yaml_strict(handoff.PLAN)["milestones"]["pre_release"]["work_packages"]
        self.issues = {}
        for n in [*PACKETS.values(), 132, 123]:
            labels = ["state:claimed", "owner:codex"]
            if n == 132:
                labels = ["state:blocked", "owner:letta"]
            if n == 123:
                labels = []
            self.issues[n] = dict(number=n, body=f"Issue {n} DoD", state="open", updated_at="2026-12-09T12:00:00Z",
                                  url=f"https://api.github.com/repos/{handoff.REPO}/issues/{n}",
                                  labels=[{"name": v} for v in ["documentation", *labels]])
        repo = {"full_name": handoff.REPO}
        pr = dict(number=152, state="open", draft=True, merged=False, body="v12", labels=[],
                  head=dict(repo=repo, ref="codex/v12-integration", sha=SOURCE),
                  base=dict(repo=repo, ref="main", sha="2" * 40))
        self.snapshot = dict(issues=list(self.issues.values()), pr=pr, head=SOURCE,
                             base=pr["base"]["sha"], active=None)
        self.receipts = {}

    def read(self, number, head, scope):
        return self.receipts.get((number, scope))

    def put(self, number, lookup_scope, keys, role="Astra", verdict="PASS", **changes):
        issue = self.snapshot["pr"] if number == 152 else self.issues[number]
        record = dict(repository=handoff.REPO, issue=number, head=SOURCE, scope=lookup_scope, reviewer_role=role,
                      base=self.snapshot["base"], edition="v12.0",
                      verdict=verdict, issue_body_sha256=hashlib.sha256(issue["body"].encode()).hexdigest(),
                      evidence={k: hashlib.sha256(k.encode()).hexdigest() for k in keys})
        if lookup_scope == "whole_issue":
            record["issue_updated_at"] = issue["updated_at"]
        record.update(changes)
        self.receipts[number, lookup_scope] = handoff.AuthenticatedReview(role, json.dumps(record).encode())

    def observe(self, key):
        node = self.nodes[key]
        self.put(node["issue"], key, [key], node["observation_sources"][0], node.get("observation_verdict", "PASS"))

    def observe_source(self):
        for key in (*PACKETS, "integrated-source", "source-acceptance"):
            self.observe(key)

    def visual_review(self, key, **changes):
        scope = VISUAL[key]
        self.put(PACKETS[key], scope, [scope, "candidate-bytes"], "W08", **changes)

    def ready(self):
        return handoff.next_v12_action(self.snapshot, read_verified=self.read)

    def propose(self, number=124):
        return handoff.propose_v12_issue_completion(self.snapshot, number, read_verified=self.read)

    def test_exact_causal_graph_and_diagnostics(self):
        result = project_control.validate_execution_plan(handoff.PLAN)
        self.assertEqual((result["status"], result["work_package_count"], result["edge_count"]), ("pass", 16, 15))
        self.assertEqual({k: n["issue"] for k, n in self.nodes.items() if not n["dependencies"]}, PACKETS)
        self.assertEqual(set(self.nodes["integrated-source"]["dependencies"]), set(PACKETS))
        chain = ["integrated-source", "source-acceptance", "candidate-bytes", "visual",
                 "final-acceptance", "publication", "epic"]
        for before, after in zip(chain, chain[1:]):
            self.assertEqual(self.nodes[after]["dependencies"], [before])
        for dep, reason in [("epic", "Cycle"), ("invented", "Missing dependency")]:
            nodes = copy.deepcopy(self.nodes)
            nodes["atlas"]["dependencies"] = [dep]
            out = common.validate_execution_plan_dag({"milestones": {"pre_release": {"work_packages": nodes}}},
                                                     raise_on_error=False)
            self.assertTrue(any(reason in e for e in out["errors"]))

    def test_phase_and_prerequisites_before_numeric_priority_then_id(self):
        self.snapshot["priorities"] = {"153": -100, "132": -99, "152": -98, "125": -9, "124": -8, "127": -8}
        self.issues[125]["labels"].append({"name": "phase:post-release"})
        self.assertEqual(self.ready()["issue"], 124)
        self.issues[124]["labels"] = [{"name": "state:blocked"}]
        self.assertEqual(self.ready()["issue"], 127)
        self.issues[127]["labels"] = [{"name": "state:claimed"}, {"name": "owner:agy"}]
        self.assertEqual(self.ready()["issue"], 126)
        self.assertEqual(self.propose(153)["action"], "HOLD")

    def test_receipt_must_be_independent_complete_and_current(self):
        required = self.nodes["band-I"]["issue_completion_evidence"]
        self.assertEqual(self.propose()["action"], "AWAIT_REVIEW")
        for role, keys, changes in [
            ("Codex", required, {"reviewer_role": "Astra"}), ("Astra", required[:1], {}),
            ("Astra", required, {"head": "3" * 40}), ("Astra", required, {"issue": 125}),
            ("Astra", required, {"scope": "source_delta"}), ("Astra", required, {"verdict": "PENDING"}),
            ("Astra", required, {"issue_body_sha256": "0"*64}),
            ("Astra", required, {"issue_updated_at": "2026-12-08T12:00:00Z"}),
        ]:
            with self.subTest(role=role, keys=keys, changes=changes):
                self.put(124, "whole_issue", keys, role, **changes)
                self.assertEqual(self.propose()["action"], "HOLD")
        self.put(124, "whole_issue", required)
        self.snapshot["pr"]["base"]["sha"] = "3"*40
        self.assertEqual(self.propose()["action"], "HOLD")

    def test_verified_proposal_preserves_other_labels_and_lost_ack(self):
        self.put(134, "whole_issue", self.nodes["teaching-pilots"]["issue_completion_evidence"])
        self.observe("teaching-pilots")
        self.snapshot["active"] = dict(node="teaching-pilots", head=SOURCE, scope="whole_issue")
        before = copy.deepcopy(self.snapshot)
        proposal = self.propose(134)
        self.assertEqual((proposal["action"], proposal["remove"], proposal["add"]),
                         ("PROPOSE_LABELS", ["state:claimed"], ["state:done"]))
        self.assertEqual(proposal["observed_updated_at"], self.issues[134]["updated_at"])
        self.assertEqual(self.ready(), proposal)
        self.assertEqual(self.ready(), proposal)
        self.assertEqual(self.snapshot, before)
        self.issues[134]["labels"][1]["name"] = "state:done"
        self.issues[134]["updated_at"] = "2026-12-09T12:05:00Z"
        self.assertEqual(self.propose(134)["action"], "NO_CHANGE")
        self.assertEqual(self.ready()["issue"], 124)

    def test_pending_delta_holds_loop_and_packet_never_completes_issue(self):
        self.snapshot["active"] = dict(node="band-I", head=SOURCE, scope="source_delta")
        self.observe("band-I")  # LettaHead packet is available on these exact inputs.
        self.assertEqual(self.ready()["action"], "AWAIT_REVIEW")
        self.put(124, "source_delta", ["band-I"], head="4"*40)
        self.assertEqual(self.ready()["action"], "HOLD")
        self.put(124, "source_delta", ["band-I"])
        self.assertEqual(self.ready()["action"], "REVIEWED_DELTA")
        self.assertEqual(self.ready()["issue"], 124)
        self.assertEqual(self.propose()["action"], "AWAIT_REVIEW")
        self.snapshot["active"]["scope"] = "whole_issue"
        self.assertEqual(self.ready()["action"], "AWAIT_REVIEW")

    def test_source_artifact_and_release_boundaries(self):
        for key in PACKETS:
            self.observe(key)
        self.assertEqual(self.ready()["node"], "integrated-source")
        self.observe("integrated-source")
        self.assertEqual(self.ready()["action"], "HOLD")  # Actual blocked #132 label
        self.issues[132]["labels"][1]["name"] = "state:in-review"
        self.assertEqual(self.ready()["node"], "source-acceptance")
        self.observe("source-acceptance")
        self.assertEqual(self.ready()["action"], "AWAIT_GATE")
        self.assertEqual(self.ready()["node"], "candidate-bytes")
        for key in ("candidate-bytes", "visual"):
            self.observe(key)
        self.put(132, "whole_issue", self.nodes["final-acceptance"]["issue_completion_evidence"])
        self.assertEqual(self.propose(132)["action"], "HOLD")
        self.observe("final-acceptance")
        self.assertEqual(self.propose(132)["action"], "PROPOSE_LABELS")
        self.put(123, "whole_issue", self.nodes["epic"]["issue_completion_evidence"])
        self.assertEqual(self.propose(123)["action"], "HOLD")
        self.observe("publication")
        self.assertEqual(self.propose(123)["action"], "HOLD")
        self.snapshot["pr"].update(state="closed", merged=True)
        self.assertEqual(self.propose(123)["action"], "PROPOSE_LABELS")
        self.observe("epic")
        for issue in self.issues.values():
            issue["labels"] = [{"name": "state:done"}]
        self.assertEqual(self.ready()["action"], "AWAIT_REVIEW")
        for key in PACKETS:
            node = self.nodes[key]
            self.put(node["issue"], "whole_issue", node["issue_completion_evidence"])
            if key in VISUAL:
                self.visual_review(key)
        self.assertEqual(self.ready()["action"], "EXHAUSTED")

    def test_receipts_cannot_cross_base_or_release_edition(self):
        self.issues[132]["labels"][1]["name"] = "state:in-review"
        self.observe_source()
        self.assertEqual(self.ready()["node"], "candidate-bytes")
        self.put(134, "whole_issue", self.nodes["teaching-pilots"]["issue_completion_evidence"])
        self.assertEqual(self.propose(134)["action"], "PROPOSE_LABELS")
        old_source = self.receipts[132, "source-acceptance"]
        self.snapshot["base"] = self.snapshot["pr"]["base"]["sha"] = "3" * 40
        self.assertEqual(self.propose(134)["action"], "HOLD")
        self.assertEqual(self.ready()["action"], "HOLD")
        self.observe_source()
        del self.receipts[134, "whole_issue"]
        self.receipts[132, "source-acceptance"] = old_source
        self.assertEqual(self.ready()["action"], "HOLD")
        for edition in (None, "v11.1"):
            with self.subTest(edition=edition):
                self.put(132, "source-acceptance", ["source-acceptance"], edition=edition)
                self.assertEqual(self.ready()["action"], "HOLD")
        self.observe("source-acceptance")
        self.assertEqual(self.ready()["node"], "candidate-bytes")

    def test_pr_phase_merge_and_open_review(self):
        pr = self.snapshot["pr"]
        pr.update(state="closed", merged=True)
        self.assertEqual(self.ready()["action"], "HOLD")
        pr.update(state="open", merged=False)
        for key in PACKETS:
            self.observe(key)
        pr["labels"] = [{"name": "phase:post-release"}]
        self.assertEqual(self.ready()["action"], "HOLD")
        pr.update(labels=[], draft=False)
        self.assertEqual(self.ready()["node"], "integrated-source")
        self.issues[132]["labels"][1]["name"] = "state:in-review"
        self.observe("integrated-source")
        self.assertEqual(self.ready()["node"], "source-acceptance")
        self.observe("source-acceptance")
        self.assertEqual(self.ready()["node"], "candidate-bytes")
        for key in ("candidate-bytes", "visual", "final-acceptance"):
            self.observe(key)
        pr.update(state="closed", merged=True)
        self.assertEqual(self.ready()["node"], "publication")

    def test_issue_visual_evidence_matches_approved_finished_bytes(self):
        self.observe_source()  # Source acceptance precedes any rendered evidence.
        for key, scope in VISUAL.items():
            number = PACKETS[key]
            with self.subTest(issue=number):
                self.put(number, "whole_issue", self.nodes[key]["issue_completion_evidence"])
                self.visual_review(key)
                self.assertEqual(self.propose(number)["action"], "HOLD")
                self.observe("candidate-bytes")
                del self.receipts[number, scope]
                self.assertEqual(self.propose(number)["action"], "HOLD")
                for wrong in (scope, "candidate-bytes"):
                    evidence = {k: hashlib.sha256(k.encode()).hexdigest() for k in (scope, "candidate-bytes")}
                    evidence[wrong] = "f" * 64
                    self.visual_review(key, evidence=evidence)
                    self.assertEqual(self.propose(number)["action"], "HOLD")
                self.visual_review(key)
                self.assertEqual(self.propose(number)["action"], "PROPOSE_LABELS")
                del self.receipts[132, "candidate-bytes"]
        self.issues[132]["labels"][1]["name"] = "state:in-review"
        del self.receipts[132, "source-acceptance"]
        self.assertEqual(self.ready()["node"], "source-acceptance")

    def test_inactive_partial_whole_issue_holds_only_its_label(self):
        for key in PACKETS:
            self.observe(key)
        self.put(125, "whole_issue", ["band_II_complete_semantic_and_findings_review"])
        self.assertEqual(self.propose(125)["action"], "HOLD")
        result = self.ready()
        self.assertEqual((result["action"], result.get("node")), ("READY", "integrated-source"))

        self.observe("integrated-source")
        self.issues[132]["labels"][1]["name"] = "state:in-review"
        self.observe("source-acceptance")
        result = self.ready()
        self.assertEqual((result["action"], result.get("node")), ("AWAIT_GATE", "candidate-bytes"))
        self.assertEqual(self.propose(125)["action"], "HOLD")
        self.snapshot["active"] = dict(node="band-II", head=SOURCE, scope="whole_issue")
        self.assertEqual(self.ready()["action"], "HOLD")

    def test_partial_source_packet_holds_its_dependents(self):
        self.put(125, "band-II", [], role="Codex", verdict="OBSERVED")
        self.snapshot["priorities"] = {"125": -10}
        result = self.ready()
        self.assertEqual((result["action"], result.get("issue")), ("READY", 124))
        for key in PACKETS:
            if key != "band-II":
                self.observe(key)
        self.assertEqual(self.ready()["action"], "HOLD")
        self.observe("integrated-source")
        self.issues[132]["labels"][1]["name"] = "state:in-review"
        self.observe("source-acceptance")
        self.assertEqual(self.ready()["action"], "HOLD")
        self.receipts[125, "band-II"] = handoff.AuthenticatedReview("Codex", b"{")
        self.assertEqual(self.ready()["action"], "HOLD")
        self.observe("band-II")
        result = self.ready()
        self.assertEqual((result["action"], result.get("node")), ("AWAIT_GATE", "candidate-bytes"))

    def test_no_trust_from_snapshot_or_missing_or_contradictory_observations(self):
        self.snapshot["verified"] = True
        self.assertEqual(handoff.next_v12_action(self.snapshot)["action"], "HOLD")
        self.observe("candidate-bytes")
        self.assertEqual(self.ready()["action"], "HOLD")
        self.receipts.clear()
        self.snapshot["issues"].pop()
        self.assertEqual(self.ready()["action"], "HOLD")
