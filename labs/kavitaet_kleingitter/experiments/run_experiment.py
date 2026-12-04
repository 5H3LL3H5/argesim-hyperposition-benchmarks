"""Standardized experiment entrypoint for lab 'kavitaet_kleingitter'."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from impl import run_lab_checks  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)
    report = run_lab_checks()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Experiment check PASS: {report['lab_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
