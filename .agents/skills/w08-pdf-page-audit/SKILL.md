---
name: w08-pdf-page-audit
description: Execute W08 serialized PDF page manifest and visual inspection audit across Band I, Band II, Band III, and Gesamtausgabe.
---

# W08: Serialized PDF Page Audit

Note: Heavy PDF rendering requires `AdmissionController` `GREEN` (`max_heavy_tasks >= 1`) and disk-backed `TMPDIR`.

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/w08 && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow W08 --dry-run --json
```
