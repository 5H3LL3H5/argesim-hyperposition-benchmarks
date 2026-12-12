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

### Offline local Gate 5 operator fixture

Exercise the local adapter with
`python3 -B -m unittest tests.test_v12_local_gate5` from the checkout root
with OpenSSL available. The fixture uses ephemeral Ed25519 keys, a temporary
authority directory and a fake producer. Its results cover local
reservation and recovery.

The local operator calls `tools.review_workflows.v12_local_gate5.local_gate5`
with `directory`, `trust_path`, `checkout_head`, `checkout_tree`, `draft`,
`receipt`, `signature`, `read_runs` and, for first production, `producer`.
The caller must supply `trust_path` from protected owner deployment
configuration outside the checkout. Its JSON binds
`repository=5H3LL3H5/argesim-hyperposition-benchmarks`, `pr=152` and the
expected `head`, `tree` and `base` as full Git hashes. It also supplies
`role=independent_source_reviewer`, `purpose=gate5_local_candidate`,
`reviewer=Astra`, `algorithm=ed25519`, the `source_author` identity, a
positive integer `max_age_seconds` and a dedicated Ed25519 SPKI
`public_key_pem`.

At launch, the authorized caller resolves `HEAD` and `HEAD^{tree}` from the
clean candidate checkout and obtains the current Draft #152 PR object through
an authenticated, authorized lookup. Pass those independent observations as
`checkout_head`, `checkout_tree` and `draft`. The adapter compares them
with the deployment pins before checking the signed review. When the pins
change, the owner supplies fresh configuration and a matching current review.

Supply the exact ASCII JSON receipt bytes and the detached 64-byte signature
for that receipt. The receipt binds repository, PR, head, tree, base and
edition. It records `reviewer=Astra`,
`decision=accepted_for_produce_candidate`, `issue=132`, `scope=SOURCE_132`,
`verdict=PASS`, `mode=produce_candidate`, the configured role, purpose and
author, the required source gate results and finding disposition, and an
integer UTC Unix `issued_at`.

For the local path, all callers use one pre-existing owner-controlled
directory outside Git on the same local POSIX filesystem. Preserve its
`first-candidate.lock` inode and `first-candidate.json` across restarts.
`read_runs(key)` supplies the complete verified local history for that key,
which includes the validated head, tree and base.
An empty list attests empty history. Return `None` or raise if readback is
unavailable. Each run supplies `key`, `reservation_id`, `run_id`,
`attempt`, `status` and `conclusion`. Under the lock, the adapter syncs
STARTING before calling `producer(key, reservation_id)`. The producer
preserves the reservation ID in durable history and returns the
`(run_id, attempt)` acknowledgement. For lost acknowledgement, omit
`producer` and supply readback to reconcile a unique matching run.
Unknown, conflicting or legacy state requires reconciliation on HOLD.

Live local operation requires separately provisioned Astra trust, a current
signed #132 receipt for the selected pins, an owner-designated shared
authority directory, and an authorized producer with verified durable
readback. The GitHub workflow has its own live authority and dispatch
binding requirement.

#### Offline provider admission prototype

The trusted launcher selects a protected policy outside the checkout. The
provider policy uses `algorithm=provider`, the same repository, PR, head,
tree, base, role, purpose, source author and review age fields, and adds
`edition`, `issuer_id`, `reviewer_id`, `workflow_ids` and
`max_status_age_seconds`. The owner supplies canonical immutable IDs in one
identity scheme, including the author and all workflow and CI principals,
and establishes independent control of the issuer and reviewer. The shared
receipt format retains the logical reviewer name `Astra`. Authentication
uses the immutable issuer and reviewer IDs.

The launcher binds `verify_provider_review` and passes a lookup `review_id`.
The verifier must authenticate the receipt and all three IDs, and check the
authoritative current status for the exact candidate's source review scope,
including competing records and revocation. Return a `ProviderSourceReview`
with one active record, explicit revocation and conflict flags, and the UTC
Unix time of the authoritative status observation. An incomplete observation,
dispatch claim, PR comment or ordinary CI outcome cannot supply this proof.
Provide either the provider inputs or the detached Ed25519 receipt/signature
inputs for the matching policy.

The verifier runs before locking. Admission checks both age limits after
local readback under the lock and again before a new launch after syncing
STARTING. Freshness is bounded by the observation window. Expiry after
STARTING retains the reservation for reconciliation. The launcher still
supplies the clean detached checkout, independent current pins, local worker
and verified readback under the existing runner contract. The prototype
supplies the interface and synthetic tests. The owner must supply policy and
the authoritative verifier before local operation.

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
