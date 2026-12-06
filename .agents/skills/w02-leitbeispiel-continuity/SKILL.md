---
name: w02-leitbeispiel-continuity
description: Execute W02 Leitbeispiel continuity audit across LB-01..LB-09 canonical specs and Band I/II/III chapter prose.
---

# W02: Leitbeispiel Continuity Audit

Verifies all 9 recurring cross-volume threads (`LB-01`..`LB-09`) against actual chapter prose (rejecting frontmatter-only promises).

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/w02 && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow W02 --role reviewer_i_leitbeispiel --execute --json
```
