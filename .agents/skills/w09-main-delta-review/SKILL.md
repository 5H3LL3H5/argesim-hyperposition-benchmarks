---
name: w09-main-delta-review
description: Execute W09 incremental main delta-review orchestration across git commits, transitive didactic graph dependencies, specialist reviewers, W07, and G-DID gates.
---

# W09: Incremental Main Delta-Review Orchestration

## Parameters
- `--base <sha>`: optional base commit (defaults to durable `last_reviewed_revision`)
- `--head <sha>`: head commit (default `HEAD`)
- `--role <agent ...>`: optional subset of specialist reviewers
- `--resume-run <run_id>`: resume a deferred or interrupted run

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/w09 && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/w09_main_delta_review.py --base <base_sha> --head <head_sha> --execute --evaluate-gates --json
```
Note: Impact analysis alone never reports `review_status == "completed"`.
