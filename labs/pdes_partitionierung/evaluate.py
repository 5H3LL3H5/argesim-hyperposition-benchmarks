"""Standalone lab evaluator for 'pdes_partitionierung' (11-part contract)."""

from __future__ import annotations

from pathlib import Path
import sys

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[1]
for _p in (str(LAB_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from impl import run_lab_checks  # noqa: E402
from labs._shared.lab_runtime import evaluate_lab_main  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    return evaluate_lab_main(
        LAB_DIR,
        run_checks_fn=run_lab_checks,
        argv=argv,
        min_required_tests=3,
    )


if __name__ == "__main__":
    raise SystemExit(main())
