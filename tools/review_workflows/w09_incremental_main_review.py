"""W09: Compatibility alias forwarding to w09_main_delta_review."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows.w09_main_delta_review import (  # noqa: E402, F401
    analyze_delta_impact,
    compute_dedup_key,
    load_last_reviewed_revision,
    main,
    resolve_default_base_ref,
    run_w09,
)

if __name__ == "__main__":
    raise SystemExit(main())
