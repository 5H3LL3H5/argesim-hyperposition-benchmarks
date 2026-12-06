"""Shared contract, runtime configuration, integrity, and evaluator helpers for ARGESIM labs."""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

DEFAULT_THREAD_ENV: dict[str, str] = {
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
}

DEP_IMPORT_ALIASES: dict[str, tuple[str, ...]] = {
    "pymupdf": ("pymupdf", "fitz"),
    "fitz": ("fitz", "pymupdf"),
}

IGNORED_REL_PARTS = frozenset({"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"})
IGNORED_SUFFIXES = frozenset({".pyc", ".pyo"})


def _sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def _atomic_write_text(dest: Path, text: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("ascii")
    with tempfile.NamedTemporaryFile(
        dir=dest.parent, prefix=f".{dest.name}.", suffix=".tmp", delete=False
    ) as tmp:
        tmp.write(data)
        tmp.flush()
        tmp_path = Path(tmp.name)
    try:
        os.replace(tmp_path, dest)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _check_spec_available(dep_name: str) -> bool:
    candidates = DEP_IMPORT_ALIASES.get(dep_name, (dep_name,))
    for mod in candidates:
        try:
            if importlib.util.find_spec(mod) is not None:
                return True
        except (ImportError, ValueError):
            continue
    return False


def load_lab_config(lab_dir: Path) -> dict[str, Any]:
    cfg_path = lab_dir / "config" / "lab_config.json"
    raw = cfg_path.read_bytes()
    for idx, b in enumerate(raw):
        if b > 0x7F:
            raise ValueError(f"{cfg_path}: non-ASCII byte 0x{b:02x} at offset {idx}")
    payload = json.loads(raw.decode("ascii"))
    if not isinstance(payload, dict):
        raise ValueError(f"{cfg_path}: expected JSON object")
    return payload


def apply_runtime_config(config: dict[str, Any]) -> dict[str, Any]:
    """Enforce deterministic_seed and thread_env from lab_config.json."""
    errors: list[str] = []
    seed_raw = config.get("deterministic_seed", 42)
    if isinstance(seed_raw, bool) or not isinstance(seed_raw, int):
        errors.append(f"Invalid deterministic_seed: {seed_raw!r}")
        seed = 42
    else:
        seed = int(seed_raw)

    thread_env_raw = config.get("thread_env")
    applied_threads: dict[str, str] = {}
    if not isinstance(thread_env_raw, dict) or not thread_env_raw:
        errors.append("Missing or empty thread_env in lab_config.json")
        thread_env = dict(DEFAULT_THREAD_ENV)
    else:
        thread_env = {str(k): str(v) for k, v in thread_env_raw.items()}

    for key, val in thread_env.items():
        os.environ[key] = val
        applied_threads[key] = os.environ[key]

    random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)

    seeded_backends = ["python_random", "PYTHONHASHSEED"]
    if _check_spec_available("numpy"):
        import numpy as np

        np.random.seed(seed)
        seeded_backends.append("numpy")
    if _check_spec_available("torch"):
        import torch

        torch.manual_seed(seed)
        seeded_backends.append("torch")

    return {
        "status": "ok" if not errors else "fail",
        "deterministic_seed": seed,
        "thread_env": applied_threads,
        "seeded_backends": seeded_backends,
        "errors": errors,
    }


def check_dependencies(config: dict[str, Any]) -> dict[str, Any]:
    """Inspect required_dependencies and optional_dependencies declared in lab_config.json."""
    required = [str(x) for x in (config.get("required_dependencies") or ())]
    optional = [str(x) for x in (config.get("optional_dependencies") or ())]

    req_available = [d for d in required if _check_spec_available(d)]
    req_missing = [d for d in required if d not in req_available]
    opt_available = [d for d in optional if _check_spec_available(d)]
    opt_missing = [d for d in optional if d not in opt_available]

    if req_missing:
        status = "missing_required"
    elif opt_missing:
        status = "partial"
    else:
        status = "ok"
    return {
        "status": status,
        "required": required,
        "required_available": req_available,
        "required_missing": req_missing,
        "optional": optional,
        "optional_available": opt_available,
        "optional_missing": opt_missing,
    }


def _validate_manifest_rel_path(rel_path: str, manifest_label: str, lineno: int) -> str:
    if not rel_path or "\x00" in rel_path or "\\" in rel_path or rel_path.startswith("/"):
        raise ValueError(f"{manifest_label}:{lineno}: unsafe relative path {rel_path!r}")
    posix = PurePosixPath(rel_path)
    if posix.is_absolute() or any(part in {"", ".", ".."} for part in posix.parts):
        raise ValueError(f"{manifest_label}:{lineno}: invalid relative path {rel_path!r}")
    return posix.as_posix()


def parse_and_verify_sha256_manifest(
    lab_dir: Path,
    manifest_path: Path,
    *,
    require_nonempty: bool = True,
) -> dict[str, Any]:
    """Stream-verify every entry in a SHA256SUMS manifest with path and uniqueness checks."""
    if not manifest_path.is_file():
        return {
            "manifest": manifest_path.relative_to(lab_dir).as_posix()
            if manifest_path.is_relative_to(lab_dir)
            else str(manifest_path),
            "checked": 0,
            "paths": [],
            "status": "missing_manifest",
        }
    raw = manifest_path.read_bytes()
    for idx, b in enumerate(raw):
        if b > 0x7F:
            raise ValueError(f"{manifest_path}: non-ASCII byte 0x{b:02x} at offset {idx}")
    text = raw.decode("ascii")
    lab_root = lab_dir.resolve()
    seen: set[str] = set()
    checked = 0
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "  " not in line:
            raise ValueError(f"{manifest_path}:{lineno}: malformed SHA256SUMS line")
        expected_sha, raw_rel = line.split("  ", 1)
        if not SHA256_RE.fullmatch(expected_sha):
            raise ValueError(f"{manifest_path}:{lineno}: invalid sha256 {expected_sha!r}")
        rel_posix = _validate_manifest_rel_path(raw_rel, manifest_path.name, lineno)
        if rel_posix in seen:
            raise ValueError(f"{manifest_path}:{lineno}: duplicate entry {rel_posix!r}")
        seen.add(rel_posix)
        target = (lab_root / rel_posix).resolve()
        if not target.is_relative_to(lab_root):
            raise ValueError(f"{manifest_path}:{lineno}: path escapes lab dir: {rel_posix!r}")
        if not target.is_file():
            raise FileNotFoundError(f"{manifest_path}:{lineno}: missing file {rel_posix}")
        actual = _sha256_file(target)
        if actual != expected_sha:
            raise ValueError(
                f"{manifest_path}:{lineno}: SHA-256 mismatch for {rel_posix}: "
                f"{actual} != {expected_sha}"
            )
        checked += 1
    if require_nonempty and checked == 0:
        raise ValueError(f"{manifest_path}: empty SHA256SUMS manifest")
    return {
        "manifest": manifest_path.relative_to(lab_dir).as_posix()
        if manifest_path.is_relative_to(lab_dir)
        else str(manifest_path),
        "checked": checked,
        "paths": sorted(seen),
        "status": "ok",
    }


def list_canonical_lab_files(lab_dir: Path) -> list[str]:
    """List all canonical lab files that must be covered by integrity manifests."""
    excluded_rel = {
        "SHA256SUMS",
        "results/SHA256SUMS",
        "results/evaluation_summary.json",
        "results/artifact_manifest.json",
    }
    items: list[str] = []
    for path in sorted(lab_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(lab_dir)
        if any(part in IGNORED_REL_PARTS for part in rel.parts):
            continue
        if path.suffix in IGNORED_SUFFIXES:
            continue
        rel_posix = rel.as_posix()
        if rel_posix in excluded_rel:
            continue
        items.append(rel_posix)
    return items


def verify_integrity_manifests(lab_dir: Path) -> dict[str, Any]:
    """Verify both results/SHA256SUMS and root SHA256SUMS plus full canonical file coverage."""
    results_report = parse_and_verify_sha256_manifest(
        lab_dir, lab_dir / "results" / "SHA256SUMS", require_nonempty=True
    )
    source_report = parse_and_verify_sha256_manifest(
        lab_dir, lab_dir / "SHA256SUMS", require_nonempty=True
    )
    covered = set(results_report.get("paths", [])) | set(source_report.get("paths", []))
    canonical = set(list_canonical_lab_files(lab_dir))
    uncovered = sorted(canonical - covered)
    ok = (
        results_report["status"] == "ok"
        and source_report["status"] == "ok"
        and len(uncovered) == 0
    )
    return {
        "status": "ok" if ok else "fail",
        "results_checked": results_report["checked"],
        "source_checked": source_report["checked"],
        "total_canonical_files": len(canonical),
        "uncovered_files": uncovered,
        "results_manifest": results_report["status"],
        "source_manifest": source_report["status"],
    }


def verify_field_archives_for_lab(model_info: dict[str, Any]) -> dict[str, Any]:
    archives = model_info.get("field_archives") or []
    if not archives:
        return {"archives": [], "status": "none_required"}
    from labs._shared.field_loader import verify_archive

    verified = [verify_archive(str(name)) for name in archives]
    return {"archives": verified, "status": "ok"}


def default_cpp_self_test_args(lab_name: str, tmp_dir: Path) -> list[str] | None:
    if lab_name == "core_bachelor":
        return []
    if lab_name == "cp2_operatoren":
        return ["string", "verlet", "33", "0.5", "0.05", "0.01", "string_check.bin"]
    if lab_name == "kavitaet_verlauf":
        return ["--verify", "--n", "21", "--steps", "50"]
    if lab_name == "kavitaet_vollgitter":
        ckpt = tmp_dir / "steps.txt"
        ckpt.write_text("10\n", encoding="ascii")
        out_dir = tmp_dir / "out_d2q9"
        out_dir.mkdir(parents=True, exist_ok=True)
        return ["17", "100", "1", str(out_dir), str(ckpt)]
    if lab_name == "pdes_partitionierung":
        return ["--self-check", "--n", "13", "--t-end", "0.05"]
    return []


def run_cpp_self_check(
    lab_dir: Path,
    cpp_path: Path | None = None,
    *,
    compile_timeout_s: int = 30,
    run_timeout_s: int = 30,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compile and execute impl.cpp with strict flags and bounded compile/run timeouts."""
    src = cpp_path or (lab_dir / "impl.cpp")
    cfg = config if config is not None else load_lab_config(lab_dir)
    if not src.is_file():
        if bool(cfg.get("has_cpp20_impl")):
            return {
                "status": "fail",
                "reason": "lab_config.json declares has_cpp20_impl=true but impl.cpp is missing",
            }
        return {"status": "not_applicable"}

    gxx = shutil.which("g++")
    if not gxx:
        return {"status": "env_blocker", "reason": "g++ compiler not found in PATH"}

    thread_env = {
        str(k): str(v)
        for k, v in (cfg.get("thread_env") or DEFAULT_THREAD_ENV).items()
    }
    proc_env = {**os.environ, **thread_env}

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        exe = tmp_dir / "lab_impl_check"
        src_text = src.read_text(encoding="ascii")
        extra = ["-fopenmp"] if "#include <omp.h>" in src_text else []
        cmd = [
            gxx,
            "-std=c++20",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Werror",
            *extra,
            str(src),
            "-o",
            str(exe),
        ]
        try:
            comp = subprocess.run(
                cmd,
                cwd=lab_dir,
                env=proc_env,
                capture_output=True,
                text=True,
                check=False,
                timeout=compile_timeout_s,
                start_new_session=True,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                f"C++20 compile timed out after {compile_timeout_s}s for {src.name}"
            ) from exc
        if comp.returncode != 0:
            raise RuntimeError(f"C++20 compile failed for {src.name}: {comp.stderr}")

        args = default_cpp_self_test_args(src.parent.name, tmp_dir)
        if args is None:
            return {"status": "compiled_ok", "binary": exe.name}
        try:
            proc = subprocess.run(
                [str(exe), *args],
                cwd=tmp_dir,
                env=proc_env,
                capture_output=True,
                text=True,
                check=False,
                timeout=run_timeout_s,
                start_new_session=True,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                f"C++20 self-test timed out after {run_timeout_s}s for {src.name}"
            ) from exc
        if proc.returncode != 0:
            raise RuntimeError(f"C++20 self-test failed: {proc.stderr}")
        return {"status": "ok", "stdout": proc.stdout.strip()[:400]}


def run_lab_checks(
    lab_dir: Path,
    *,
    describe_model_fn: Any,
) -> dict[str, Any]:
    """Execute deterministic domain, integrity, dependency, and C++20 checks for a lab."""
    config = load_lab_config(lab_dir)
    runtime_cfg = apply_runtime_config(config)
    model_info = describe_model_fn()
    dep_info = check_dependencies(config)
    sha_info = parse_and_verify_sha256_manifest(
        lab_dir, lab_dir / "results" / "SHA256SUMS", require_nonempty=True
    )
    integrity_info = verify_integrity_manifests(lab_dir)
    field_info = verify_field_archives_for_lab(model_info)
    cpp_info = run_cpp_self_check(lab_dir, config=config)

    id_ok = (
        model_info.get("lab_id") == lab_dir.name
        and config.get("lab_id") == lab_dir.name
    )

    return {
        "lab_id": model_info["lab_id"],
        "lab_id_consistent": id_ok,
        "runtime_config": runtime_cfg,
        "dependencies": dep_info,
        "sha256sums": {"checked": sha_info["checked"], "status": sha_info["status"]},
        "integrity_manifest": integrity_info,
        "field_archives": field_info,
        "cpp20": cpp_info,
    }


def _write_evaluation_outputs(
    lab_dir: Path,
    out_dir: Path,
    summary: dict[str, Any],
) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    eval_path = out_dir / "evaluation_summary.json"
    eval_payload = {
        "generated_by": "evaluate.py --write",
        "lab_id": summary["lab_id"],
        "status": summary["status"],
        "tests_run": summary["tests_run"],
        "executed_tests": summary["executed_tests"],
        "failures": summary["failures"],
        "errors": summary["errors"],
        "skipped": summary["skipped"],
        "checks": summary["checks"],
    }
    _atomic_write_text(
        eval_path, json.dumps(eval_payload, indent=2, sort_keys=True) + "\n"
    )

    artifact_entries: list[dict[str, Any]] = [
        {
            "path": eval_path.name,
            "size": eval_path.stat().st_size,
            "sha256": _sha256_file(eval_path),
        }
    ]
    sums_file = lab_dir / "results" / "SHA256SUMS"
    if sums_file.is_file():
        for raw_line in sums_file.read_text(encoding="ascii").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "  " not in line:
                continue
            _, rel = line.split("  ", 1)
            target = lab_dir / rel
            if target.is_file():
                artifact_entries.append(
                    {
                        "path": rel,
                        "size": target.stat().st_size,
                        "sha256": _sha256_file(target),
                    }
                )

    manifest_path = out_dir / "artifact_manifest.json"
    manifest_payload = {
        "generated_by": "evaluate.py --write",
        "lab_id": summary["lab_id"],
        "artifacts": artifact_entries,
    }
    _atomic_write_text(
        manifest_path, json.dumps(manifest_payload, indent=2, sort_keys=True) + "\n"
    )
    return [str(eval_path), str(manifest_path)]


def evaluate_lab_main(
    lab_dir: Path,
    *,
    run_checks_fn: Any,
    argv: list[str] | None = None,
    min_required_tests: int = 3,
) -> int:
    """Shared CLI entrypoint for labs/*/evaluate.py (V11-CLOUD-021, 024, 026)."""
    parser = argparse.ArgumentParser(
        description=f"Standalone lab evaluator for '{lab_dir.name}' (11-part contract)."
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Regenerate and persist evaluation_summary.json and artifact_manifest.json",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Target directory for --write outputs (default: <lab>/results)",
    )
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    check_error: str | None = None
    checks: dict[str, Any] = {}
    with redirect_stdout(sys.stderr):
        try:
            checks = run_checks_fn()
        except Exception as exc:  # noqa: BLE001
            check_error = f"{type(exc).__name__}: {exc}"
            checks = {"lab_id": lab_dir.name, "error": check_error}

        suite = unittest.defaultTestLoader.discover(
            start_dir=str(lab_dir / "tests"),
            pattern="test_*.py",
            top_level_dir=str(lab_dir / "tests"),
        )
        runner = unittest.TextTestRunner(stream=sys.stderr, verbosity=0)
        res = runner.run(suite)
    elapsed_s = round(time.perf_counter() - t0, 4)

    executed_tests = max(0, int(res.testsRun) - len(res.skipped))
    failure_reasons: list[str] = []
    blocker_reasons: list[str] = []

    if check_error:
        failure_reasons.append(check_error)
    if not checks.get("lab_id_consistent", False):
        failure_reasons.append(
            f"lab_id mismatch (expected {lab_dir.name}, got {checks.get('lab_id')!r})"
        )
    if (checks.get("runtime_config") or {}).get("status") != "ok":
        failure_reasons.append("runtime_config failed")
    dep_status = (checks.get("dependencies") or {}).get("status")
    if dep_status == "missing_required":
        blocker_reasons.append(
            f"missing required dependencies: {checks['dependencies'].get('required_missing')}"
        )
    if (checks.get("sha256sums") or {}).get("status") != "ok":
        failure_reasons.append(
            f"sha256sums status={(checks.get('sha256sums') or {}).get('status')!r}"
        )
    if (checks.get("integrity_manifest") or {}).get("status") != "ok":
        failure_reasons.append(
            f"integrity_manifest status={(checks.get('integrity_manifest') or {}).get('status')!r}"
        )
    if (checks.get("field_archives") or {}).get("status") not in {"ok", "none_required"}:
        failure_reasons.append("field_archives verification failed")
    cpp_status = (checks.get("cpp20") or {}).get("status")
    if cpp_status == "env_blocker":
        blocker_reasons.append(
            f"cpp20 env_blocker: {(checks.get('cpp20') or {}).get('reason', 'missing compiler')}"
        )
    elif cpp_status not in {"ok", "compiled_ok", "not_applicable"}:
        failure_reasons.append(f"cpp20 status={cpp_status!r}")

    if res.testsRun == 0:
        failure_reasons.append("zero unit tests discovered")
    elif executed_tests <= 0:
        failure_reasons.append("all unit tests were skipped")
    if res.testsRun < min_required_tests:
        failure_reasons.append(
            f"tests_run={res.testsRun} < min_required_tests={min_required_tests}"
        )
    if not res.wasSuccessful():
        failure_reasons.append(
            f"unittest failed (failures={len(res.failures)}, errors={len(res.errors)})"
        )

    if failure_reasons:
        status = "fail"
        exit_code = 1
    elif blocker_reasons:
        status = "env_blocker"
        exit_code = 2
    else:
        status = "pass"
        exit_code = 0

    summary: dict[str, Any] = {
        "lab_id": lab_dir.name,
        "status": status,
        "write_mode": bool(args.write),
        "written_files": [],
        "tests_run": res.testsRun,
        "executed_tests": executed_tests,
        "failures": len(res.failures),
        "errors": len(res.errors),
        "skipped": len(res.skipped),
        "elapsed_s": elapsed_s,
        "failure_reasons": failure_reasons,
        "blocker_reasons": blocker_reasons,
        "checks": checks,
    }
    if args.write:
        target_dir = args.output_dir.resolve() if args.output_dir else (lab_dir / "results")
        summary["written_files"] = _write_evaluation_outputs(lab_dir, target_dir, summary)

    print(json.dumps(summary, indent=2, sort_keys=True))
    return exit_code
