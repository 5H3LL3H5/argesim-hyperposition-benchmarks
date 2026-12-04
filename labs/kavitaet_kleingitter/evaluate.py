"""Standalone lab evaluator for 'kavitaet_kleingitter' (11-part contract)."""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import json
import sys
import time
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

from impl import run_lab_checks  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="Optional flag to persist regenerated outputs (default: read-only check)",
    )
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    with redirect_stdout(sys.stderr):
        checks = run_lab_checks()
        suite = unittest.defaultTestLoader.discover(
            start_dir=str(LAB_DIR / "tests"),
            pattern="test_*.py",
            top_level_dir=str(LAB_DIR / "tests"),
        )
        runner = unittest.TextTestRunner(stream=sys.stderr, verbosity=0)
        res = runner.run(suite)
    elapsed_s = round(time.perf_counter() - t0, 4)

    summary = {
        "lab_id": 'kavitaet_kleingitter',
        "status": "pass" if res.wasSuccessful() else "fail",
        "write_mode": bool(args.write),
        "tests_run": res.testsRun,
        "failures": len(res.failures),
        "errors": len(res.errors),
        "skipped": len(res.skipped),
        "elapsed_s": elapsed_s,
        "checks": checks,
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if res.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
