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
EDITION = "v12.0"
DIGEST = re.compile(r"[0-9a-f]{64}")
OBSERVATION_ERRORS = (KeyError, TypeError, ValueError, AttributeError, OSError)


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


def _accepted(reader, issue, pr, scope, required, *, roles=("Astra",), verdict="PASS",
              match_issue_update=False, release=False):
    head = pr["head"]["sha"]
    review = reader(issue["number"], head, scope)
    if review is None:
        return None
    require(review.role in roles, "observation did not come from the assigned authority")
    body = decode(review.receipt)
    binding = dict(repository=REPO, issue=issue["number"], head=head, base=pr["base"]["sha"], scope=scope,
                   reviewer_role=review.role, verdict=verdict,
                   issue_body_sha256=hashlib.sha256(issue["body"].encode()).hexdigest())
    if match_issue_update:
        require(bool(issue["updated_at"]), "missing GitHub issue observation time")
        binding["issue_updated_at"] = issue["updated_at"]
    if release:
        binding["edition"] = EDITION
    require(all(body.get(k) == v for k, v in binding.items()), "stale, partial or mismatched review")
    evidence = body.get("evidence")
    require(isinstance(evidence, dict) and set(required) <= evidence.keys()
            and all(DIGEST.fullmatch(evidence[k]) for k in required),
            "missing reviewed completion evidence")
    return evidence


def _handoff_held(key, dependencies, held):
    unavailable = [dep for dep in dependencies if dep in held]
    if unavailable:
        held[key] = "held prerequisite: " + ", ".join(unavailable)
    return key in held


def _observed_handoffs(nodes, order, issues, reader):
    observed = {}
    held = {}
    pr = issues[152]
    for key in order:
        node = nodes[key]
        deps = node["dependencies"]
        if _handoff_held(key, deps, held):
            continue
        issue = issues[node["issue"]]
        try:
            evidence = _accepted(reader, issue, pr, key, [key], roles=node["observation_sources"],
                                 verdict=node.get("observation_verdict", "PASS"),
                                 release=issue["number"] in (132, 123))
            if evidence is not None:
                require(_pre_release(_labels(issue)[0]), "accepted handoff changed phase")
                require(set(deps).issubset(observed), "observed handoff lacks prerequisite evidence on this pin")
                observed[key] = evidence[key]
        except OBSERVATION_ERRORS as exc:
            if deps:  # A contradiction at the shared candidate or a release gate needs reconciliation.
                raise
            held[key] = str(exc)
    if pr["merged"]:
        require("final-acceptance" in observed, "merged PR lacks verified final acceptance; reconcile evidence")
    if "publication" in observed:
        require(pr["merged"], "publication conflicts with the observed PR")
    return observed, held


def _context(snapshot):
    plan = common.load_yaml_strict(PLAN)
    order = common.validate_execution_plan_dag(plan)["topological_order"]
    nodes = plan["milestones"]["pre_release"]["work_packages"]
    pr = snapshot["pr"]
    head = snapshot["head"]
    require(pr["number"] == 152 and pr["head"]["repo"]["full_name"] == REPO == pr["base"]["repo"]["full_name"]
            and pr["head"]["ref"] == "codex/v12-integration" and pr["base"]["ref"] == "main"
            and SHA.fullmatch(head) and head == pr["head"]["sha"]
            and SHA.fullmatch(snapshot["base"]) and snapshot["base"] == pr["base"]["sha"],
            "unexpected PR or source/base revision")
    require(_pre_release(_labels(pr)[0]), "PR outside the pre-release phase")
    require(snapshot.get("edition", EDITION) == EDITION, "unexpected requested edition")
    # Draft and ready-for-review are both open for observation. Neither grants
    # a build or publication authorization. A merged PR only reconciles evidence.
    require((pr["state"] == "open" and pr["merged"] is False and type(pr["draft"]) is bool)
            or (pr["state"] == "closed" and pr["merged"] is True), "unexpected PR state")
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
    return nodes, order, issues


def _labels(issue):
    labels = {item["name"] for item in issue["labels"]}
    states = sorted(v for v in labels if v.startswith("state:"))
    require(len(states) <= 1, "conflicting lifecycle labels")
    return labels, states


def _pre_release(labels):
    return {v for v in labels if v.startswith("phase:")} <= {"phase:pre-release"}


def _completion(nodes, order, issue, reader, issues, observed=None, *, confirm_readback=False):
    number = issue["number"]
    key, spec = next((key, node) for key, node in nodes.items()
                     if node["issue"] == number and "issue_completion_evidence" in node)
    labels, states = _labels(issue)
    require(_pre_release(labels), "issue outside the pre-release phase")
    reached = states == ["state:done"] or issue["state"] == "closed"
    if reached and not confirm_readback:
        return dict(action="NO_CHANGE", issue=number)
    require(issue["state"] in ("open", "closed"), "unknown issue state")
    require(reached or states in (["state:claimed"], ["state:in-review"], ["state:ready"], ["state:blocked"])
            or (number == 123 and not states), "unknown board lifecycle")
    whole = reader and _accepted(reader, issue, issues[152], "whole_issue", spec["issue_completion_evidence"],
                                 match_issue_update=not reached, release=number in (132, 123))
    if not whole:
        return dict(action="AWAIT_REVIEW", issue=number)
    if observed is None:
        observed, held = _observed_handoffs(nodes, order, issues, reader)
        require(key not in held, held.get(key, "issue handoff is held"))
    if not set(spec.get("completion_requires", [])).issubset(observed):
        return dict(action="HOLD", issue=number, reason="required acceptance gate still outstanding")
    visual = spec.get("completion_visual")
    if visual:
        if "candidate-bytes" not in observed:
            return dict(action="HOLD", issue=number, reason="finished candidate bytes still outstanding")
        audit = _accepted(reader, issue, issues[152], visual, [visual, "candidate-bytes"],
                          roles=("W08", "Astra"), release=True)
        if audit is None:
            return dict(action="HOLD", issue=number, reason="individual visual review still outstanding")
        require(audit["candidate-bytes"] == observed["candidate-bytes"] and audit[visual] == whole[visual],
                "issue visual review must match the Gate 5 candidate and the whole-issue evidence")
    if reached:
        return dict(action="NO_CHANGE", issue=number)
    pr = issues[152]
    return dict(action="PROPOSE_LABELS", issue=number, head=pr["head"]["sha"], base=pr["base"]["sha"],
                observed_updated_at=issue["updated_at"],
                remove=states, add=["state:done"])


def propose_v12_issue_completion(snapshot, number, *, read_verified: ReviewReader | None = None):
    """Compare one current GitHub issue with an externally verified whole-issue receipt."""
    try:
        nodes, order, issues = _context(snapshot)
        require(number in issues and number != 152, "outside pre-v12 issue scope")
        return _completion(nodes, order, issues[number], read_verified, issues)
    except OBSERVATION_ERRORS as exc:
        return dict(action="HOLD", reason=str(exc))


def next_v12_action(snapshot, *, read_verified: ReviewReader | None = None):
    """Choose one observation or handoff. Repeated calls have no side effects.

    Input is a fresh PR and issue readback, independently expected head, and
    either an observed active {node, head, scope} or an explicitly idle loop
    (active=null). Optional priorities are numeric preferences on already-ready
    nodes. Neither a payload field nor a CLI argument can install a verifier.
    """
    try:
        nodes, order, issues = _context(snapshot)
        head = snapshot["head"]
        require(read_verified is not None, "independent receipt observation unavailable")
        accepted, held = _observed_handoffs(nodes, order, issues, read_verified)
        active = snapshot["active"]
        if active is not None:
            key = active["node"]
            require(key in nodes and active["head"] == head, "pending handoff changed revision or scope")
            require(active["scope"] in ("source_delta", "whole_issue"), "unknown pending handoff")
        terminal = len(accepted) == len(nodes)
        completions = {}
        for key in order:
            node = nodes[key]
            # A malformed receipt holds its own handoff and descendants. A
            # missing later visual gate holds only whole-issue completion.
            if _handoff_held(key, node["dependencies"], held) or "issue_completion_evidence" not in node:
                continue
            number = node["issue"]
            issue = issues[number]
            if not _pre_release(_labels(issue)[0]):
                continue
            current = active is not None and nodes[active["node"]]["issue"] == number
            try:
                confirm = terminal or (current and active["scope"] == "whole_issue")
                completions[number] = _completion(nodes, order, issue, read_verified, issues, accepted,
                                                  confirm_readback=confirm)
            except OBSERVATION_ERRORS as exc:
                if node["dependencies"] or current or terminal:
                    raise
                held[key] = str(exc)
        if active is not None:
            key = active["node"]
            require(key not in held, held.get(key, "pending handoff is held"))
            issue = issues[nodes[key]["issue"]]
            require(_pre_release(_labels(issue)[0]), "pending handoff changed phase")
            require(set(nodes[key]["dependencies"]).issubset(accepted), "pending handoff lost a prerequisite")
            if active["scope"] == "whole_issue":
                require(issue["number"] != 152, "PR is not a task issue")
                result = completions[issue["number"]]
                if result["action"] != "NO_CHANGE":
                    return result
            else:
                require(not issues[152]["merged"], "merged PR cannot resume a source delta")
                if not _accepted(read_verified, issue, issues[152], "source_delta", [key]):
                    return dict(action="AWAIT_REVIEW", issue=issue["number"], node=key)
                require(key in accepted, "reviewed delta still awaits its scoped handoff")
                result = completions.get(issue["number"])
                if result and result["action"] in ("PROPOSE_LABELS", "HOLD"):
                    return result
                return dict(action="REVIEWED_DELTA", issue=issue["number"], node=key, head=head)
        # A lost acknowledgement must reproduce the outstanding label proposal.
        # Only GitHub readback of that label allows the loop to move on.
        for node in nodes.values():
            if "issue_completion_evidence" not in node:
                continue
            result = completions.get(node["issue"])
            if result and (result["action"] == "PROPOSE_LABELS" or (terminal and result["action"] != "NO_CHANGE")):
                return result
        ready = []
        blocked = []
        waiting = []
        for key, node in nodes.items():
            if key in held or key in accepted or not set(node["dependencies"]).issubset(accepted):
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
        return dict(action="HOLD", reason="no eligible handoff", blocked=blocked, held=held)
    except OBSERVATION_ERRORS as exc:
        return dict(action="HOLD", reason=str(exc))
