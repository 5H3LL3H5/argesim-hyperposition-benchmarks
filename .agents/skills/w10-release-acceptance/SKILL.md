---
name: w10-release-acceptance
description: Execute W10 final release acceptance pipeline checking ARGESIM_Buchstand.json, Gates 1-5, G-DID-01..08, findings closure, and adversarial signoffs.
---

# W10: Final Release Acceptance

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/w10 && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow W10 --execute --json
```
