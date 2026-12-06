---
name: w06-laboratory-audit
description: Execute W06 isolated audit of all 20 11-part labs and labs/_mini_experiments/* with SHA256SUMS verification.
---

# W06: Laboratory & Mini-Experiment Audit

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/w06 && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow W06 --execute --json
```
