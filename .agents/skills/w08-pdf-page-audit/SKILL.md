---
name: w08-pdf-page-audit
description: Verifies physical PDF pages for W08 across Band I, Band II, Band III, and Gesamtausgabe. Use for direct page-image inspection, changed-page shards, authenticated render inventory, and release coverage evidence.
---

# W08: Direct PDF Page Audit

## 1. Pin and stage

- Verify the coordinator's commit, successful run/artifact, exact digests of all
  four PDFs, renderer version/configuration, and page scope. A workflow's own
  Git SHA need not be the artifact source; verify its input ref/provenance.
- Use one private, disk-backed staging directory with a single authorized state
  writer. Keep it outside released sources. Never carry coverage onto an
  unpinned rebuild or from a physical page number alone.
- Rendering is a separate, serialized, resource-admitted operation. Require
  `AdmissionController` `GREEN` (`max_heavy_tasks >= 1`) and private disk-backed
  `TMPDIR`, `TMP`, and `TEMP`. Do not launch runs or use other machines without
  authorization. The legacy dispatcher preview below is optional and is not a
  render, page review, or gate verdict.

```bash
python3 tools/review_workflows/dispatch_workflow.py --workflow W08 --dry-run --json
```

Use the repository renderer for the pinned PDFs at `96 DPI` (`pdftoppm -png -r
96`, recorded native version). Use `render_root/<edition>/page-<physical>.png`,
where editions are `band1`, `band2`, `band3`, and `gesamtausgabe`. Preserve the
native zero-padding width set by the full edition's page count. Require the
complete 1..N inventory with no aliases, stale files, or missing output.

## 2. Bind manifests and plan shards

Run from the pinned checkout. The variables below represent exact coordinator
inputs in private staging. `render-manifest` inventories previously rendered
files; it does not render. A digest is not a signature. Publish exact manifest
file SHA-256 separately through the verified coordinator channel after checking
the actual trusted renderer inputs and outputs. Do not take a digest from the
untrusted payload it is meant to authenticate. For the attested path, use the
separate coordinator-approved producer receipt and its out-of-band digest. Do
not self-attest. If both receipt arguments are omitted, the manifest records
`unverified_import`, not attested producer provenance.

```bash
W08=tools/review_workflows/w08_visual_verification_workflow.py
python3 "$W08" render-manifest --pdf-dir "$PDF_DIR" --render-root "$RENDER_ROOT" \
  --producer-receipt "$PRODUCER_RECEIPT" \
  --producer-receipt-sha256 "$PRODUCER_RECEIPT_SHA" --output "$MANIFEST"
python3 "$W08" plan-shards --pdf-dir "$PDF_DIR" --render-root "$RENDER_ROOT" \
  --manifest "$MANIFEST" --manifest-sha256 "$MANIFEST_SHA" \
  --state-out "$STATE" --shards-out "$SHARDS" --batch-size 10
```

For carry-forward, add all four `--old-manifest`, `--old-manifest-sha256`,
`--old-state`, and `--old-state-sha256` arguments for independently bound
prior pipeline outputs. A legacy coverage claim without that binding is not
automatically imported. Carry only the same edition and physical page with
identical PNG bytes and renderer profile, prior `verified` direct inspection,
and no unresolved finding. Reinspect new, changed, relocated, and prior
`needs_fix` pages. If the PDF changed, a repeated PNG digest in either edition
is ambiguous and also needs reinspection. Do not use content matches to shift
review scope.
Carry-forward must retain origin evidence. A rebuild or missing page cannot
erase an earlier unresolved finding; obtain an explicit adjudication bound to
new review evidence or leave release blocked.

Verify that the assigned shard lists partition every pending page exactly
once. Lease only a disjoint shard that the coordinator has offered. Work from
the immutable manifest and check each PNG against the expected hash before
viewing. Use one physical page image per visual inspection, at native quality
or zoom as necessary. Do not count OCR, PDF text, metadata, sampling, or
contact sheets as `direct_page_image`. Look for clipped content, display and
label errors, figure/table readability, equation layout, continuity, references,
and whether prior fixes actually show on the page.

## 3. Submit and ingest completed batches

Submit one JSON object with `schema_version: 1`, the external
`manifest_sha256`, the assigned `shard_id`, and `pages` containing exactly the
assigned physical pages. For each page record the edition, physical
`page_number`, `pdf_sha256`, `rendered_page_sha256`, `inspection_mode:
direct_page_image`, `review_status` (`verified` or `needs_fix`), `reviewer_id`,
`reviewer_model`, page-specific `verification_evidence`, and `findings`.
Record finding ID, severity `P0` through `P3`, and status; closure requires
explicit verification evidence and authorized adjudication, not omission of
the old finding. A page with an unresolved finding cannot be verified.

The coordinator seals and checks the actual batch and its assigned reviewer,
then ingests once. Keep the original state as rollback evidence. Use the
digests of the coordinator-approved current state, shard plan, and batch,
not filenames, reviewer assertion alone, or arbitrary sidecars. Sealing the
batch digest does not create the separate coordinator approval. Obtain that
approval artifact and verify its digest out of band before ingesting.

```bash
python3 "$W08" ingest-batch --pdf-dir "$PDF_DIR" --render-root "$RENDER_ROOT" \
  --manifest "$MANIFEST" --manifest-sha256 "$MANIFEST_SHA" \
  --state "$STATE" --state-sha256 "$STATE_SHA" \
  --shards "$SHARDS" --shards-sha256 "$SHARDS_SHA" \
  --batch "$BATCH" --batch-sha256 "$BATCH_SHA" \
  --batch-approval "$BATCH_APPROVAL" --batch-approval-sha256 "$BATCH_APPROVAL_SHA" \
  --state-out "$NEXT_STATE"
```

After readback, authorize the new state digest before the next ingest. Reject
and reconcile overlaps, stale hashes, unknown pages, or conflicting evidence;
never mark them covered by retrying a mutation blindly. `needs_fix` must be
assigned for reinspection after correction; do not edit an ingested record to
`verified` by hand.

## 4. Report and check candidate release coverage

`validate-release` checks direct coverage and unresolved findings; it does not
make an unverified import attested or independently verify producer provenance.

```bash
python3 "$W08" status-report --pdf-dir "$PDF_DIR" --render-root "$RENDER_ROOT" \
  --manifest "$MANIFEST" --manifest-sha256 "$MANIFEST_SHA" \
  --state "$FINAL_STATE" --state-sha256 "$FINAL_STATE_SHA" \
  --json-out "$STATUS_JSON" --markdown-out "$STATUS_MD"
python3 "$W08" validate-release --pdf-dir "$PDF_DIR" --render-root "$RENDER_ROOT" \
  --manifest "$MANIFEST" --manifest-sha256 "$MANIFEST_SHA" \
  --state "$FINAL_STATE" --state-sha256 "$FINAL_STATE_SHA"
python3 "$W08" export-matrix --pdf-dir "$PDF_DIR" --render-root "$RENDER_ROOT" \
  --manifest "$MANIFEST" --manifest-sha256 "$MANIFEST_SHA" \
  --state "$FINAL_STATE" --state-sha256 "$FINAL_STATE_SHA" \
  --output "$MATRIX"
```

Report coverage per edition, integer totals, carried versus invalidated pages,
and unresolved findings. Require 100% verified direct coverage of all four
editions and zero open P0-P3 or prior obligations. Report incomplete state
without release credit. The pipeline checks identity and evidence consistency;
it cannot establish that a reviewer actually saw a page or that an inventory
was honestly produced. Preserve independent reviewer records. The authorized
G-DID-08 release check must independently rerender the exact final PDFs using
the trusted matching Poppler profile and compare every actual PNG. Pass the
explicit render root to the release verifier. No pipeline result, manifest
digest, dry run, or stale successful build substitutes for that check or the
independent release signoffs.
