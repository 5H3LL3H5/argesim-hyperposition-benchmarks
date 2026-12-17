"""One read-only observation for Draft #152's first v12.0 candidate."""
import hashlib
import re

from scripts.release_archive_guard import SHA, decode, require

REPO = "5H3LL3H5/argesim-hyperposition-benchmarks"
PR = 152
REF = "codex/v12-integration"
WORKFLOW = ".github/workflows/studienbuch.yml"
EDITION = "v12.0"
SOURCE_GATES = {"source", "operator_source_tests", "didactic-delta-hosted", "independent_source_tests"}


def validate_source_review(review, head, base):
    binding = dict(reviewer="Astra", decision="accepted_for_produce_candidate", repository=REPO,
                   pr=PR, head=head, base=base, edition=EDITION)
    require(all(review.get(k) == v for k, v in binding.items()), "review decision or source binding mismatch")
    gates = review["source_gates"]
    require(isinstance(gates, dict) and SOURCE_GATES <= gates.keys()
            and all(v == "PASS" for v in gates.values()), "source gates incomplete or unsuccessful")
    findings = review["findings"]
    require(isinstance(findings, list) and all(isinstance(item, dict) and item.get("severity") == "P4"
            and item.get("non_blocking") is True for item in findings), "blocking or unclassified findings")


def candidate_run(page, head):
    runs = page["workflow_runs"]
    require(isinstance(runs, list) and len(runs) == page["total_count"], "incomplete dispatch history")
    matches = []
    for run in runs:
        require(run["repository"]["full_name"] == REPO and run["head_repository"]["full_name"] == REPO
                and run["event"] == "workflow_dispatch" and run["path"] == WORKFLOW
                and run["head_sha"] == head, "unexpected run in filtered GitHub response")
        # Dispatch inputs are not in the run list. Only the reviewed workflow's
        # input-derived dispatch title identifies the mode and edition.
        title = re.fullmatch(r"Studienbuch candidate=(true|false) release=(true|false) (v[0-9]+\.[0-9]+)",
                             run["display_title"])
        require(title, "prior dispatch has unknown mode or edition")
        require(run["head_branch"] == REF, "inspect dispatch on another ref (a book tag overrides the edition)")
        produce, strict, edition = title.groups()
        if edition != EDITION:
            continue
        require(strict == "false", "inspect the existing release-check request on this source and edition")
        if produce == "false":
            continue
        require(type(run["id"]) is int and run["id"] > 0 and
                type(run["run_attempt"]) is int and run["run_attempt"] > 0, "missing run identity")
        matches.append(run)
    require(len(matches) <= 1, "multiple candidate runs require reconciliation")
    if matches:
        run = matches[0]
        require((run["status"] in ("queued", "in_progress") and run["conclusion"] is None)
                or (run["status"], run["conclusion"]) == ("completed", "success"),
                f"inspect existing run {run['id']} ({run['status']}/{run['conclusion']})")
        return {"run_id": run["id"], "attempt": run["run_attempt"], "status": run["status"]}
    return None


def validate_draft(head, pr):
    require(SHA.fullmatch(head) and pr["number"] == PR and pr["draft"] is True and pr["state"] == "open",
            "expected an open Draft #152 and a full commit pin")
    require(pr["head"]["repo"]["full_name"] == pr["base"]["repo"]["full_name"] == REPO
            and pr["head"]["ref"] == REF and pr["base"]["ref"] == "main" and pr["head"]["sha"] == head,
            "Draft #152 destination or head changed")
    base = pr["base"]["sha"]
    require(SHA.fullmatch(base), "missing PR base")
    return base


def assess(head, pr, page, receipt, *, verified_astra_sha256=None, first_request=False):
    """Only independent test evidence supplies the authenticated digest in this trial."""
    report = dict(repository=REPO, pr=PR, head=head, edition=EDITION, workflow=WORKFLOW, dry_run=True)
    try:
        base = validate_draft(head, pr)
        report.update(base=base)
        existing = candidate_run(page, head)
        if existing:
            report.update(existing)
        require(receipt is not None and hashlib.sha256(receipt).hexdigest() == verified_astra_sha256,
                "current receipt authenticated by independent Astra required")
        validate_source_review(decode(receipt), head, base)
        if existing:
            return dict(report, state="EXISTING_RUN")
        require(first_request, "prior dispatch unknown or acknowledgement pending")
        inputs = dict(produce_candidate=True, accepted_source_sha=head, expected_edition=EDITION, release_check=False)
        return dict(report, state="READY", ref=REF, inputs=inputs)
    except (KeyError, TypeError, ValueError) as exc:
        return dict(report, state="HOLD", reason=str(exc))
