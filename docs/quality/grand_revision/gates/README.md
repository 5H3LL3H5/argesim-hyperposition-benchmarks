# Detached Quality Gate Reports Policy

Historical v10/M7 tracked gate reports (`eb7bc09` / `648a37b`) were removed to
prevent stale commit-pinned gate snapshots from misleading release audits.
Current `fast`, `numerical`, `laboratory`, `scientific`, and `publication`
gate reports are generated detached outside the candidate commit (`--output-dir`)
and bound cryptographically by `W10` via `--gates-dir` and signed role
`external_acceptance_sha256` payloads.
