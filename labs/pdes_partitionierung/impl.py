"""Verified Python implementation and contract helpers for lab 'pdes_partitionierung'."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

LAB_DIR = Path(__file__).resolve().parent
REPO_ROOT = LAB_DIR.parents[1]
for _p in (str(LAB_DIR), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from labs._shared.lab_runtime import (  # noqa: E402
    apply_runtime_config,
    parse_and_verify_sha256_manifest,
    run_cpp_self_check as _shared_run_cpp_self_check,
    run_lab_checks as _shared_run_lab_checks,
    verify_field_archives_for_lab,
)
from model import describe_model, load_config  # noqa: E402


def verify_sha256_manifest(manifest_path: Path | None = None) -> dict[str, Any]:
    """Verify every file listed in results/SHA256SUMS."""
    target = manifest_path or (LAB_DIR / "results" / "SHA256SUMS")
    res = parse_and_verify_sha256_manifest(LAB_DIR, target, require_nonempty=True)
    return {"checked": res["checked"], "status": res["status"]}


def verify_field_archives() -> dict[str, Any]:
    """Verify any Feldpakete.json archives referenced by this lab."""
    return verify_field_archives_for_lab(describe_model())


def run_cpp_self_check(cpp_path: Path | None = None) -> dict[str, Any]:
    """Compile and execute impl.cpp with -std=c++20 -O2 -Wall -Wextra -Werror."""
    return _shared_run_cpp_self_check(LAB_DIR, cpp_path=cpp_path)


def run_lab_checks() -> dict[str, Any]:
    """Execute deterministic domain, integrity, dependency, and C++20 checks."""
    return _shared_run_lab_checks(LAB_DIR, describe_model_fn=describe_model)


def get_runtime_config() -> dict[str, Any]:
    """Load and apply deterministic_seed and thread_env from config/lab_config.json."""
    return apply_runtime_config(load_config())
