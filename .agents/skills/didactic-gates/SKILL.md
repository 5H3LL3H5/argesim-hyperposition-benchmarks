---
name: didactic-gates
description: Evaluate Didactic Quality Gates G-DID-01 through G-DID-08 individually or as a complete suite.
---

# Didactic Quality Gates (`G-DID-01`..`G-DID-08`)

## Execution
```bash
: "${ARGESIM_TMPDIR_ROOT:?Set this to an authorized private disk-backed scratch root}"
TMPDIR="$(mktemp -d "$ARGESIM_TMPDIR_ROOT/gdid.XXXXXX")" || exit 1
export TMPDIR TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow G-DID --gate all \
  --tmpdir "$TMPDIR" --execute --json
```
