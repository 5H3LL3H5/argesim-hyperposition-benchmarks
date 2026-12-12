# Pre-v12 Harness rules

Implementers, reviewers and the publisher read this before acting. GitHub issues own runtime state, claims and completion. The repository records the phase, causal edges, reasons and proof required for each handoff. Change either branch through its reviewed PR. Coordination and the release sequence come from [board #114](https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks/issues/114#issuecomment-7536631435).

| Trigger | Owner | Required input | Result |
|---|---|---|---|
| An author loop begins or resumes | Existing project control, dry run | Pre-release phase, actual prerequisites, GitHub state and reservations, any pending handoff | Finish the current exact-pin review and apply its justified, idempotent label proposal through the authorized board operator first. Among remaining READY actions only, lowest numeric priority wins, then lowest issue ID; unspecified priorities tie last. Return one next action. Repeating the observation starts no work. |
| An in-scope pre-v12 issue is ready | Codex, sole source and registry writer | Current issue and reservation, exact base, scope, required upstream deliverables | Make a focused change in a clean isolated checkout. Record issue, base, tests and evidence with a small local commit. The nine source issues contribute evidence to one #152 head. Packet groupings and reading order impose no extra dependency. |
| Author hands off a candidate or correction | Independent Astra | Exact commit/tree and parent, or checked diff digest bound to the resulting commit, plus issue scope and evidence | Apply the [reviewer impact check](../../../../tools/review_workflows/README.md#reviewer-impact-check) and return a scoped verdict on that pin. A correction gets a new pin. #132 requires a separate common-head source verdict. |
| A reviewed delta is authorized for publication | Authorized publisher | Trusted independent PASS for this scope; exact repository, PR, current remote head/base, reviewed contiguous commits | If already present, acknowledge once. Otherwise fast-forward only the authorized #152 branch. Hold on divergence. Main-portable changes use a separate reviewed PR. Direct main writes, force updates and blanket permissions are outside this route. |
| A check, issue or review observation changes, or the existing monitor wakes | Read-only decision step | Fresh authoritative issue/PR/run observations and exact revision | Evaluate once. An event confers no authority. For issue completion, compare the authenticated independent **whole-issue** receipt with GitHub and propose only the necessary lifecycle label delta. An already reached state produces no update. The observer never closes or deletes an issue. |
| First release candidate requested | Source reviewer, then authorized build operator | Trusted Astra source acceptance on exact #152 head/base and edition, all requisite source gates passed, no P0-P3, each P4 explicitly nonblocking | Reuse the matching candidate run. Unknown acknowledgement, failed or ambiguous run means HOLD. The trigger trial is dry-run only. Future production integration needs a single atomic STARTING reservation per repository, source, edition and mode before dispatch; no such reservation is implemented here. |
| Final bytes are available | Independent visual reviewers and W10 signatories, then release owner | Accepted source, four finished PDFs, both ZIPs, bound manifest, W08 evidence and existing W10 inputs | Verify those same bytes. #132 source PASS alone cannot authorize release. The owner controls publication; #123 follows verified public v12. Skips, a previous-edition archive or a self-reported PASS provide no v12 acceptance. |
| Contradiction, changed pin, missing proof or conflicting reservation | Current handoff owner | Exact mismatch and affected scope | HOLD that handoff and identify the missing evidence. Preserve other reservations and existing gates. #119 stays with AGY; #153-156 and #158 remain blocked post-release and outside this batch. |

The [fixed v12 DAG and per-issue proof requirements](issue-reconciliation.yaml) distinguish packet availability from whole-issue completion. Record the status observer, authenticated reviewer and authorized publisher separately. The issuer of a review must be independent of the author of the reviewed work.

Project control's `validate-dag --plan` checks missing edges and cycles. Its `v12-next --snapshot FILE` reads GitHub REST `issues` and `pr`, independently expected `head` and `base`, observed `active` handoff (or explicitly idle `null`), and optional numeric `priorities` by issue ID. At this pin the CLI returns HOLD without an authenticated observation provider. Only the pure decision function accepts that provider from a trusted caller. An operator can reuse a verified receipt on its exact scope without asking for the same review again.

### Choosing a model for one handoff

Run `python3 tools/review_workflows/project_control.py select-role --task task.json --provider openai --capabilities caps.json`.
The operator supplies the classification and an opaque task ID unique to the revision and attempt. Use canonical role-instance IDs from the assignment. A reviewer needs a distinct `author_instance` even when both use the same engine.

| Classification | Minimum | Result |
|---|---|---|
| Mechanical, e.g. comparing hashes | None | `SCRIPT`, even without an engine or capability file |
| Routine implementation or review | STANDARD | Select the role's configured model and effort |
| Planning, math, release judgment or sensitive state transitions | DEEP | Require an explicitly supported DEEP choice |

A sample judgment task is `{"task":"example-r1","kind":"judgment","role":"implementer","instance":"author-1","risk":"routine"}`. Choose a role from `planner`, `implementer` and `reviewer`, and a risk from `routine`, `math`, `release` and `sensitive-state`. An optional `override` repeats the exact `task` and `role` and requests a higher `profile` or an allowed `effort`. For a script, `{"kind":"mechanical"}` suffices.

The [engine mapping](role-models.json) lists the default pair first, followed by any permitted stronger task choices for that role and profile. Supply an alternate table with `--mapping`. The OpenAI example defaults to Sol high for implementation and Astra for planning and deep review. The AGY example uses the tier-specific Neon IDs in the [engine registry](../agent_registry.json). A current operator capability configuration must separately admit the exact provider, profile, model and effort. For the sample task the input shape is `{"openai":{"STANDARD":{"gpt-6.2-sol":["high"]}}}`. Missing support returns `HOLD` (exit 2).

A profile upgrade compares the selected effort with the supported default for this role and risk before the override. It must meet or exceed that default in the provider's declared effort order. Distinct model IDs require a documented common effort scale in `effort_family`, as for the [tier-specific Neon IDs](../decisions/agy_workflow_inspection.md). A weaker or incomparable choice returns `HOLD`.

`selected` is the proposed configuration. CLI output leaves `actual` null. A trusted caller may later supply independently verified invocation readback for the same task attempt, role and instance. A mismatch reports both configurations and returns `HOLD`. Execution and independent review remain separate handoffs.

### Workflow triggers

Path filters select a workflow. Consult the [Studienbuch trigger table and rollout prerequisites](../../../../README.md#when-studienbuch-builds-the-full-candidate) to identify the requested deliverable.

| Trigger | Owner | Required input | Result |
|---|---|---|---|
| PR, main push or manual [reference-suite](../../../../.github/workflows/reference-suite.yml) | Reference CI | Matching published edition for the four-interpreter matrix | Stable required summary fails for missing, skipped or failed required results. |
| PR to main or main push except ignored evidence/report paths; manual [didactic-delta-review](../../../../.github/workflows/didactic-delta-review.yml) | W09 | Compared source revisions | Impact analysis for review. Independent acceptance remains outstanding. |
| Matching PR/main push, book tag, manual or reusable [studienbuch](../../../../.github/workflows/studienbuch.yml) | Book CI | Source and operator checks plus published edition, manifest and PDF checks when applicable | Ordinary Gate 5 is NOT_REQUESTED. First production requires an authorized direct branch dispatch bound to authenticated source acceptance and a STARTING reservation. Strict dispatch, book tag or strict reusable call verifies existing published bytes and requires trusted W10/M14 evidence and offline checks on the bound Full ZIP. An unavailable authority or evidence transport blocks the relevant route. |
| S7 paths on PR; main push or manual [s7-reference](../../../../.github/workflows/s7-reference.yml) | S7 CI | Pinned reference inputs and validators | Reference reproduction and recovery receipts on the configured interpreters. |
| Explicit [cloud-pdf-validate](../../../../.github/workflows/cloud-pdf-validate.yml) | Authorized preview operator | Accepted cloud snapshot and affected volume | Use the existing volume preview for layout. For an actually changed SVG inspect its bytes; for a changed figure PDF use `scripts/render_pdf_pages.py` on its affected page. Producer/registry changes require an identified figure. Plumbing verification needs its own justification. |
| Explicit [cp2-qss-langlauf](../../../../.github/workflows/cp2-qss-langlauf.yml) | Authorized benchmark operator | Requested long run and selected checkpoints or published seeds | Checkpointed CP2 integration. A book or ticket edit never requests this run. |
