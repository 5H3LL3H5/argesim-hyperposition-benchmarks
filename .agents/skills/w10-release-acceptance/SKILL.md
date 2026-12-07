---
name: w10-release-acceptance
description: Execute W10 final release acceptance pipeline checking ARGESIM_Buchstand.json, Gates 1-5, G-DID-01..08, findings closure, and adversarial signoffs.
---

# W10: Final Release Acceptance

## Execution

Use the dedicated W10 CLI against the pinned checkout with the coordinator's
verified detached inputs. Supply the explicit trust-root path; the tracked
public-key file is not an implicit fallback. Keep outputs in authorized private,
disk-backed scratch (`ARGESIM_TMPDIR_ROOT` below) and retain resource admission
requirements. The unified dispatcher does not forward all detached W10 inputs;
its W10 preview is not release acceptance.

```bash
: "${ARGESIM_TMPDIR_ROOT:?Set this to an authorized private disk-backed scratch root}"
TMPDIR="$(mktemp -d "$ARGESIM_TMPDIR_ROOT/w10.XXXXXX")" || exit 1
export TMPDIR TMP="$TMPDIR" TEMP="$TMPDIR"
python3 tools/review_workflows/w10_final_release_acceptance.py --execute --json \
  --gates-dir "$GATES_DIR" --m14-report "$M14_REPORT" --full-zip "$FULL_ZIP" \
  --trust-roots "$TRUST_ROOTS" --pdf-dir "$PDF_DIR" \
  --w08-matrix-path "$W08_MATRIX" --render-root "$RENDER_ROOT" \
  --output "$TMPDIR/w10_acceptance.json"
```
