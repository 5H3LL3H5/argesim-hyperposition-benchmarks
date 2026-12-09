# Detached Quality Gate Reports Policy

Historical v10/M7 tracked gate reports (`eb7bc09` / `648a37b`) were removed to
prevent stale commit-pinned gate snapshots from misleading release audits.
Current `fast`, `numerical`, `laboratory`, `scientific`, and `publication`
gate reports are generated detached outside the candidate commit (`--output-dir`)
and bound cryptographically by `W10` via `--gates-dir` and signed role
`external_acceptance_sha256` payloads.

The [gate runbook](../../../../README.md#six-automated-quality-gates) selects
one detached `GATES_DIR` per candidate. Pass the same directory to the
[W10 acceptance procedure](../../../../.agents/skills/w10-release-acceptance/SKILL.md)
with the other independent acceptance inputs.

For a PR CI receipt run `python3 scripts/pr_ci_receipt.py --pr NUMBER --run ID --attempt N`.
It reads the completed attempt from GitHub using `gh`, including the checkout
action's log and the current PR and workflow metadata. Retain the JSON as a
point-in-time observation. Repeat the read when the PR or attempt changes.
W09 success covers hosted impact analysis only. A receipt grants no release or
review approval. Unavailable logs or mismatched metadata block the observation.
