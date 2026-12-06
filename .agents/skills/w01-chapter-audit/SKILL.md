---
name: w01-chapter-audit
description: Execute W01 full or chapter/role-scoped didactic audit across canonical chapters, frontmatter, appendices, appE alignment, and citations.
---

# W01: Full or Scoped Chapter Audit

Run deterministic discovery plus optional separate-context specialist reviews without re-entering the master prompt.

## Parameters
- `--chapter <ID ...>`: optional chapter filter (e.g. `I.5 II.7`)
- `--role <agent ...>`: optional specialist reviewer (`reviewer_a_math`, `reviewer_b_didactic`, `reviewer_c_numerical`, `reviewer_d_performance`, `reviewer_e_science`, `reviewer_g_visual`, `reviewer_j_literature`, `reviewer_k_editorial`)
- `--dry-run` or `--execute`

## Execution
```bash
export TMPDIR=/home/lstenzel/.cache/argesim-tmp/w01 && mkdir -p -m 0700 "$TMPDIR" && export TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/dispatch_workflow.py --workflow W01 --chapter I.5 --role reviewer_a_math --execute --json
```
Read-only enforcement: specialist agents run under `--sandbox --mode plan` and must cite file paths, line numbers, equations, and 15-criterion sufficiency evidence (`substantive_evidence_verified: true`).
