---
name: didactic-gates
description: Evaluate Didactic Quality Gates G-DID-01 through G-DID-08 individually or as a complete suite.
---

# Didactic Quality Gates (`G-DID-01`..`G-DID-08`)

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/gdid && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow G-DID --gate all --execute --json
```
