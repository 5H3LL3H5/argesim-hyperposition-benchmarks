---
name: w04-blind-algo-reconstruction
description: Execute W04 blind textbook algorithm reconstruction strictly excluding argesim_benchmarks/solvers/** and labs/**/impl.*.
---

# W04: Blind Algorithm Reconstruction

Extracts textbook-only algorithm bundles into disk-backed `TMPDIR`, verifies zero implementation leakage, and invokes an isolated reviewer context restricted to the bundle directory.

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/w04 && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow W04 --chapter I.5 --role reviewer_h_student --execute --json
```
