# Detached Didactic Gate Reports Policy

Detached `G-DID-01..08` reports, signed role verdicts (`pass3_*.json`), and
`release_verdict.json` are generated outside candidate Git commits via
`--state-dir` and `--gates-dir` (and `--m14-report` / `--full-zip` for `W10`)
to prevent circular commit-hash self-references and stale tracked gate reports.

Authoritative v11.0 evidence bundles are archived immutably outside the Git
tree with zero private keys (`SHA256SUMS` + `.tar.gz`).
