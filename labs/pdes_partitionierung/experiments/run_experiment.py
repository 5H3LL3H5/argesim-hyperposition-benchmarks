"""Standardized experiment entrypoint for lab 'pdes_partitionierung'."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

LAB_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = LAB_DIR.parents[1]
for _p in (str(LAB_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from impl import get_runtime_config, run_lab_checks  # noqa: E402
from model import describe_model  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional override for deterministic_seed from config/lab_config.json",
    )
    args = parser.parse_args(argv)
    runtime = get_runtime_config()
    model_info = describe_model()
    if args.seed is not None:
        cfg = dict(model_info.get("config") or {})
        cfg["deterministic_seed"] = args.seed
        from labs._shared.lab_runtime import apply_runtime_config

        runtime = apply_runtime_config(cfg)
    checks = run_lab_checks()
    report = {
        "lab_id": model_info["lab_id"],
        "book_section": model_info["book_section"],
        "parameters": model_info.get("parameters", {}),
        "tolerances": model_info.get("tolerances", {}),
        "runtime_config": runtime,
        "checks": checks,
    }
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(
            f"Experiment check PASS: {report['lab_id']} "
            f"(seed={runtime['deterministic_seed']}, "
            f"threads={runtime['thread_env'].get('OMP_NUM_THREADS')})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
