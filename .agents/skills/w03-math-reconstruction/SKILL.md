---
name: w03-math-reconstruction
description: Execute W03 mathematical proof reconstruction and /boost adversarial escalation across central theorems and 46 depth topics.
---

# W03: Mathematical Proof Reconstruction

Audits proof reconstruction records and escalates disputed or high-complexity proofs to independent adversarial verification (`--effort xhigh`).

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/w03 && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow W03 --chapter I.5 --role reviewer_a_math --effort xhigh --execute --json
```
