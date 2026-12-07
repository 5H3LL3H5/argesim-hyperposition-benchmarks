# Cloud PDF Validation Workflow (`cloud-pdf-validate.yml`)

This workflow provides an isolated, read-only cloud validation build for
ARGESIM textbook volumes (`band1`, `band2`, `band3`, `gesamtausgabe`, or `all`)
from pinned `cloud/*` snapshots without modifying `main` or running
long-running CP2 simulation jobs.

## Trigger and Inputs

Trigger: `workflow_dispatch` only (PR checks on these infrastructure files run
automatically via `reference-suite.yml`).

Inputs:
- `commit_sha` (required string): Exact 40-character lowercase hexadecimal commit
  SHA to validate.
- `snapshot_ref` (required string): Snapshot branch matching
  `^cloud/[A-Za-z0-9._/-]+$`.
- `volume` (choice, default `band1`): One of `band1`, `band2`, `band3`,
  `gesamtausgabe`, `all`.

## Usage

Board #114 task coordination is not authorization to dispatch this workflow.
Obtain explicit user approval for the manual dispatch and follow applicable
`AGENTS.md` rules for any separate operation.

1. Use an authorized `cloud/<name>` branch for the exact commit. Treat the ref
   as immutable by coordination policy; do not advance or reuse it:
   ```bash
   git push origin <commit_sha>:refs/heads/cloud/<snapshot-name>
   ```
2. Dispatch the workflow from `main`:
   ```bash
   gh workflow run cloud-pdf-validate.yml --ref main \
     -f commit_sha=<40-hex-sha> \
     -f snapshot_ref=cloud/<snapshot-name> \
     -f volume=band1
   ```
3. Download the artifact `ARGESIM-Cloud-PDF-Validation-<commit_sha>-<volume>`
   and verify `ARGESIM_Cloud_PDF_Manifest.json`.

## Security Controls

- Least-privilege token scope: `permissions: contents: read` at both workflow
  and job level, and `persist-credentials: false` on all `actions/checkout@v4`
  steps.
- Zero shell interpolation of dispatch inputs: `${{ inputs.* }}` is never placed
  inside `run:` scripts. Inputs pass only via `env:` into
  `scripts/validate_cloud_pdf_request.py`.
- Trusted-branch preflight: `scripts/validate_cloud_pdf_request.py` runs on the
  default branch (`main`) before checking out `commit_sha`. It enforces:
  - strict 40-hex lowercase `commit_sha`,
  - strict `cloud/*` `snapshot_ref` without `..`, `//`, `@{`, `.lock`, or
    metacharacters,
  - `git fetch --no-tags --filter=blob:none` (unshallowing if shallow) of
    `main` and the requested `cloud/*` ref so full commit ancestry is checked,
  - rejection if `commit_sha` equals or is an ancestor of `origin/main`,
  - exact match between `origin/<snapshot_ref>^{commit}` and `commit_sha` at
    preflight. The workflow then checks out and verifies that exact SHA. This
    does not establish permanent branch protection.
- Bounded execution: `timeout-minutes: 45` and `concurrency` grouped per
  `commit_sha` and `volume` (`cancel-in-progress: false`).

## Outputs and Pinning

- Host Python 3.12 dependencies are pinned to `numpy==2.2.6`, `scipy==1.17.0`,
  `pypdf==6.21.4`, `matplotlib==3.10.8`, and `PyMuPDF==1.26.6`.
- PDF compilation runs inside `debian:trixie-slim` with XeLaTeX and
  `PyMuPDF==1.26.6` via `scripts/build_studienbuch.py --volume <vol> --output-dir /out`
  followed by `--verify-pdf` (and `--check` when `volume=all`).
- `ARGESIM_Cloud_PDF_Manifest.json` records `schema_version`, `workflow_ref`,
  `workflow_sha`, `github_workflow_sha`, `validator_checkout_sha`, `main_sha`,
  `github_run_id`, `github_run_attempt`, `source_commit_sha`, `snapshot_ref`,
  `volume`, `pdf_verification_passed`, `generated_at_utc`, and
  `outputs_sha256`. If `main` advances between checkout and verification,
  validation fails closed; retry the dispatch against the new `main` head
  rather than relabeling an older run.
