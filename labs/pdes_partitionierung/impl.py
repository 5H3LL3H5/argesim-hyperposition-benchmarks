"""Verified Python implementation and contract helpers for lab 'pdes_partitionierung'."""

from __future__ import annotations

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    from .model import LAB_DIR, describe_model
except ImportError:
    from model import LAB_DIR, describe_model

REPO_ROOT = LAB_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def verify_sha256_manifest(manifest_path: Path | None = None) -> dict[str, Any]:
    """Verify every file listed in results/SHA256SUMS."""
    target = manifest_path or (LAB_DIR / "results" / "SHA256SUMS")
    if not target.is_file():
        return {"checked": 0, "status": "missing_manifest"}
    checked = 0
    for raw_line in target.read_text(encoding="ascii").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        expected_sha, rel_path = line.split("  ", 1)
        file_path = LAB_DIR / rel_path
        if not file_path.is_file():
            raise FileNotFoundError(f"Missing artifact in SHA256SUMS: {rel_path}")
        actual = hashlib.sha256(file_path.read_bytes()).hexdigest()
        if actual != expected_sha:
            raise ValueError(
                f"SHA-256 mismatch for {rel_path}: {actual} != {expected_sha}"
            )
        checked += 1
    return {"checked": checked, "status": "ok"}


def verify_field_archives() -> dict[str, Any]:
    """Verify any Feldpakete.json archives referenced by this lab."""
    spec = describe_model()
    archives = spec.get("field_archives") or []
    if not archives:
        return {"archives": [], "status": "none_required"}
    from labs._shared.field_loader import verify_archive

    verified = [verify_archive(str(name)) for name in archives]
    return {"archives": verified, "status": "ok"}


def run_cpp_self_check(cpp_path: Path | None = None) -> dict[str, Any]:
    """Compile and execute impl.cpp with -std=c++20 -O2 -Wall -Wextra -Werror."""
    import shutil

    src = cpp_path or (LAB_DIR / "impl.cpp")
    if not src.is_file():
        return {"status": "not_applicable"}
    gxx = shutil.which("g++")
    if not gxx:
        return {"status": "skipped", "reason": "g++ not found"}
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "lab_impl_check"
        extra = ["-fopenmp"] if "#include <omp.h>" in src.read_text(encoding="ascii") else []
        cmd = [gxx, "-std=c++20", "-O2", "-Wall", "-Wextra", "-Werror", *extra, str(src), "-o", str(exe)]
        comp = subprocess.run(cmd, cwd=LAB_DIR, capture_output=True, text=True, check=False)
        if comp.returncode != 0:
            raise RuntimeError(f"C++20 compile failed for {src.name}: {comp.stderr}")
        args = _cpp_self_test_args(Path(tmp))
        if args is None:
            return {"status": "compiled_ok", "binary": exe.name}
        proc = subprocess.run(
            [str(exe), *args], cwd=tmp, capture_output=True, text=True, check=False, timeout=30
        )
        if proc.returncode != 0:
            raise RuntimeError(f"C++20 self-test failed: {proc.stderr}")
        return {"status": "ok", "stdout": proc.stdout.strip()[:400]}


def _cpp_self_test_args(tmp_dir: Path) -> list[str] | None:
    if LAB_DIR.name == "core_bachelor":
        return []
    if LAB_DIR.name == "cp2_operatoren":
        return ["string", "verlet", "33", "0.5", "0.05", "0.01", "string_check.bin"]
    if LAB_DIR.name == "kavitaet_verlauf":
        return ["--verify", "--n", "21", "--steps", "50"]
    if LAB_DIR.name == "kavitaet_vollgitter":
        ckpt = tmp_dir / "steps.txt"
        ckpt.write_text("10\n", encoding="ascii")
        return ["17", "100", "1", "out_d2q9", str(ckpt)]
    if LAB_DIR.name == "pdes_partitionierung":
        return ["--self-check", "--n", "13", "--t-end", "0.05"]
    return []


def run_lab_checks() -> dict[str, Any]:
    """Execute deterministic domain checks for this lab."""
    model_info = describe_model()
    sha_info = verify_sha256_manifest()
    field_info = verify_field_archives()
    cpp_info = run_cpp_self_check()
    return {
        "lab_id": model_info["lab_id"],
        "sha256sums": sha_info,
        "field_archives": field_info,
        "cpp20": cpp_info,
    }
