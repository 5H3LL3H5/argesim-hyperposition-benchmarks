"""Read-only pre-v12 issue proposals. No board writer, dispatch or review verifier."""
from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from typing import NamedTuple

from scripts.release_archive_guard import SHA, decode, require
from tools.review_workflows import common

PLAN = common.REPO_ROOT / common.DIDACTIC_EXCELLENCE_REL / "v12/issue-reconciliation.yaml"
REPO = "5H3LL3H5/argesim-hyperposition-benchmarks"
DIGEST = re.compile(r"[0-9a-f]{64}")


class AuthenticatedReview(NamedTuple):
    # Role comes from the independent verifier, outside the receipt payload.
    role: str
    receipt: bytes


# The trusted reader authenticates the origin, rejects superseded observations,
# and verifies the referenced evidence against the current issue and its
# authoritative scope clarifications. Availability of a packet
# can be observed by its author; only independent Astra can attest issue DoD.
# None means it positively observed no applicable receipt. An unavailable or
# ambiguous observation raises ValueError. There is no live adapter at this pin.
ReviewReader = Callable[[int, str, str], AuthenticatedReview | None]


def _accepted(reader, issue, head, scope, required, *, roles=("Astra",), verdict="PASS", match_issue_update=False):
    review = reader(issue["number"], head, scope)
    if review is None:
        return False
    require(review.role in roles, "observation did not come from the assigned authority")
    body = decode(review.receipt)
    binding = dict(repository=REPO, issue=issue["number"], head=head, scope=scope,
                   reviewer_role=review.role, verdict=verdict,
                   issue_body_sha256=hashlib.sha256(issue["body"].encode()).hexdigest())
    if match_issue_update:
        require(bool(issue["updated_at"]), "missing GitHub issue observation time")
        binding["issue_updated_at"] = issue["updated_at"]
    require(all(body.get(k) == v for k, v in binding.items()), "stale, partial or mismatched review")
    evidence = body.get("evidence")
    require(isinstance(evidence, dict) and set(required) <= evidence.keys()
            and all(DIGEST.fullmatch(evidence[k]) for k in required),
            "missing reviewed completion evidence")
    return True


def _observed_handoffs(nodes, issues, head, reader):
    observed = set()
    for key, node in nodes.items():
        sources = node["observation_sources"]
        if _accepted(reader, issues[node["issue"]], head, key, [key], roles=sources,
                     verdict=node.get("observation_verdict", "PASS")):
            require(_pre_release(_labels(issues[node["issue"]])[0]), "accepted handoff changed phase")
            observed.add(key)
    require(all(set(nodes[k]["dependencies"]) <= observed for k in observed),
            "observed handoff lacks prerequisite evidence on this pin")
    if "publication" in observed:
        require(issues[152].get("merged") is True and issues[152]["state"] == "closed",
                "publication conflicts with the observed PR")
    return observed


def _context(snapshot):
    plan = common.load_yaml_strict(PLAN)
    common.validate_execution_plan_dag(plan)
    nodes = plan["milestones"]["pre_release"]["work_packages"]
    pr = snapshot["pr"]
    head = snapshot["head"]
    require(pr["number"] == 152 and pr["head"]["repo"]["full_name"] == REPO == pr["base"]["repo"]["full_name"]
            and pr["head"]["ref"] == "codex/v12-integration" and pr["base"]["ref"] == "main"
            and SHA.fullmatch(head) and head == pr["head"]["sha"]
            and SHA.fullmatch(snapshot["base"]) and snapshot["base"] == pr["base"]["sha"],
            "unexpected PR or source/base revision")
    require((pr["state"] == "open" and pr["draft"] is True)
            or (pr["state"] == "closed" and pr.get("merged") is True), "unexpected PR state")
    issues = {}
    needed = {node["issue"] for node in nodes.values()} - {152}
    for issue in snapshot["issues"]:
        number = issue["number"]
        if number not in needed:
            continue
        require(number not in issues and "pull_request" not in issue and
                issue["url"] == f"https://api.github.com/repos/{REPO}/issues/{number}", "unexpected issue identity")
        issues[number] = issue
    require(set(issues) == needed, "incomplete GitHub issue observation")
    issues[152] = pr
    return nodes, issues, head


def _labels(issue):
    labels = {item["name"] for item in issue["labels"]}
    states = sorted(v for v in labels if v.startswith("state:"))
    require(len(states) <= 1, "conflicting lifecycle labels")
    return labels, states


def _pre_release(labels):
    return {v for v in labels if v.startswith("phase:")} <= {"phase:pre-release"}


def _completion(nodes, issue, head, reader, issues, observed=None, *, confirm_readback=False):
    number = issue["number"]
    spec = next(node for node in nodes.values()
                if node["issue"] == number and "issue_completion_evidence" in node)
    labels, states = _labels(issue)
    require(_pre_release(labels), "issue outside the pre-release phase")
    reached = states == ["state:done"] or issue["state"] == "closed"
    if reached and not confirm_readback:
        return dict(action="NO_CHANGE", issue=number)
    require(issue["state"] in ("open", "closed"), "unknown issue state")
    require(reached or states in (["state:claimed"], ["state:in-review"], ["state:ready"], ["state:blocked"])
            or (number == 123 and not states), "unknown board lifecycle")
    if not reader or not _accepted(reader, issue, head, "whole_issue", spec["issue_completion_evidence"],
                                   match_issue_update=not reached):
        return dict(action="AWAIT_REVIEW", issue=number)
    if "completion_requires" in spec:
        if observed is None:
            observed = _observed_handoffs(nodes, issues, head, reader)
        require(set(spec["completion_requires"]) <= observed, "required acceptance gate still outstanding")
    if reached:
        return dict(action="NO_CHANGE", issue=number)
    return dict(action="PROPOSE_LABELS", issue=number, head=head, observed_updated_at=issue["updated_at"],
                remove=states, add=["state:done"])


def propose_v12_issue_completion(snapshot, number, *, read_verified: ReviewReader | None = None):
    """Compare one current GitHub issue with an externally verified whole-issue receipt."""
    try:
        nodes, issues, head = _context(snapshot)
        require(number in issues and number != 152, "outside pre-v12 issue scope")
        return _completion(nodes, issues[number], head, read_verified, issues)
    except (KeyError, TypeError, ValueError, AttributeError, OSError) as exc:
        return dict(action="HOLD", reason=str(exc))


def next_v12_action(snapshot, *, read_verified: ReviewReader | None = None):
    """Choose one observation or handoff. Repeated calls have no side effects.

    Input is a fresh PR and issue readback, independently expected head, and
    either an observed active {node, head, scope} or an explicitly idle loop
    (active=null). Optional priorities are numeric preferences on already-ready
    nodes. Neither a payload field nor a CLI argument can install a verifier.
    """
    try:
        nodes, issues, head = _context(snapshot)
        require(read_verified is not None, "independent receipt observation unavailable")
        accepted = _observed_handoffs(nodes, issues, head, read_verified)
        active = snapshot["active"]
        if active is not None:
            key = active["node"]
            require(key in nodes and active["head"] == head, "pending handoff changed revision or scope")
            issue = issues[nodes[key]["issue"]]
            require(_pre_release(_labels(issue)[0]), "pending handoff changed phase")
            require(set(nodes[key]["dependencies"]) <= accepted, "pending handoff lost a prerequisite")
            if active["scope"] == "whole_issue":
                require(issue["number"] != 152, "PR is not a task issue")
                result = _completion(nodes, issue, head, read_verified, issues, accepted, confirm_readback=True)
                if result["action"] != "NO_CHANGE":
                    return result
            else:
                require(active["scope"] == "source_delta", "unknown pending handoff")
                if not _accepted(read_verified, issue, head, "source_delta", [key]):
                    return dict(action="AWAIT_REVIEW", issue=issue["number"], node=key)
                require(key in accepted, "reviewed delta still awaits its scoped handoff")
                if issue["number"] != 152:
                    result = _completion(nodes, issue, head, read_verified, issues, accepted)
                    if result["action"] == "PROPOSE_LABELS":
                        return result
                return dict(action="REVIEWED_DELTA", issue=issue["number"], node=key, head=head)
        # A lost acknowledgement must reproduce the outstanding label proposal.
        # Only GitHub readback of that label allows the loop to move on.
        for node in nodes.values():
            if "issue_completion_evidence" in node:
                issue = issues[node["issue"]]
                if not _pre_release(_labels(issue)[0]):
                    continue
                terminal = len(accepted) == len(nodes)
                result = _completion(nodes, issue, head, read_verified, issues, accepted, confirm_readback=terminal)
                if result["action"] == "PROPOSE_LABELS" or (terminal and result["action"] != "NO_CHANGE"):
                    return result
        ready = []
        blocked = []
        waiting = []
        for key, node in nodes.items():
            if key in accepted or not set(node["dependencies"]) <= accepted:
                continue
            number = node["issue"]
            issue = issues[number]
            labels, states = _labels(issue)
            if number != 152 and (issue["state"] != "open" or not _pre_release(labels)
                                  or states in (["state:blocked"], ["state:done"])):
                blocked.append((number, key, sorted(labels), issue["state"]))
                continue
            if node["assigned_agent"] != "Codex":
                waiting.append((number, key))
                continue
            owners = {v for v in labels if v.startswith("owner:")}
            if number != 152 and not (states in (["state:ready"], ["state:claimed"])
                                      and (owners == {"owner:codex"} or (not owners and states == ["state:ready"]))):
                blocked.append((number, key, sorted(labels), issue["state"]))
                continue
            if number == 152 and issue["state"] != "open":
                continue
            priority = snapshot.get("priorities", {}).get(str(number))
            require(priority is None or type(priority) is int, "invalid numeric priority")
            ready.append((priority is None, priority or 0, number, key))
        if ready:
            _, _, number, key = min(ready)
            return dict(action="READY", issue=number, node=key, head=head, next=nodes[key]["objective"])
        if waiting:
            number, key = min(waiting)
            return dict(action="AWAIT_GATE", issue=number, node=key, prerequisite=nodes[key]["inputs"])
        if len(accepted) == len(nodes):
            return dict(action="EXHAUSTED", reason="all handoffs verified")
        return dict(action="HOLD", reason="no eligible handoff", blocked=blocked)
    except (KeyError, TypeError, ValueError, AttributeError, OSError) as exc:
        return dict(action="HOLD", reason=str(exc))
