---
name: w05-figure-audit
description: Execute W05 figure audit covering book/figures/**, 114 legacy SVGs (DID-001), 12-field registry, and traceability manifests.
---

# W05: Figure Audit & DID-001 Legacy SVG Analysis

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/w05 && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow W05 --role reviewer_g_visual --execute --json
```
