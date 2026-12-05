---
name: w07-review-fix-reverify
description: Execute W07 review-fix-reverify coordinator enforcing disjoint file ownership, git worktrees, and fixed != verified transitions.
---

# W07: Review-Fix-Reverify Coordinator

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/w07 && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow W07 --execute --json
```
