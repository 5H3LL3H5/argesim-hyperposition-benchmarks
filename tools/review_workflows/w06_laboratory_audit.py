"""W06: Laboratory Audit (20 11-part labs + labs/_mini_experiments/* in python3 -I -B)."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import (  # noqa: E402
    common,
    resource_controller,
    w02_leitbeispiel_continuity,
)

REQUIRED_11_ENTRIES: tuple[str, ...] = (
    "README.md",
    "model.py",
    "config",
    "reference",
    "experiments",
    "results",
    "tests",
    "figures",
    "evaluate.py",
    "exercises.md",
)

MINI_ELEMENT_ALIASES: dict[str, tuple[str, ...]] = {
    "learning_objective": ("learning_objective", "learning objective", "lernziel"),
    "mathematical_model": ("mathematical_model", "mathematical model", "mathematisches modell"),
    "setup": ("setup", "aufbau", "parameter"),
    "executable_code": ("executable_code", "executable code", "code"),
    "expected_behavior": ("expected_behavior", "expected behavior", "erwartetes verhalten"),
    "tasks": ("tasks", "aufgaben"),
    "independent_reference": (
        "independent_reference",
        "independent reference",
        "unabhaengige referenz",
    ),
    "interpretation": ("interpretation", "auswertung"),
    "typical_errors": ("typical_errors", "typical errors", "typische fehler"),
    "solution_guidance": ("solution_guidance", "solution guidance", "loesungshinweise"),
}


def verify_sha256sums_file(base_dir: Path, sums_file: Path) -> dict[str, Any]:
    if not sums_file.is_file():
        return {
            "present": False,
            "checked": 0,
            "errors": [f"Missing SHA256SUMS: {sums_file}"],
            "ok": False,
        }
    raw = sums_file.read_bytes()
    try:
        text = common.assert_ascii_bytes(raw, sums_file.as_posix())
    except ValueError as exc:
        return {"present": True, "checked": 0, "errors": [str(exc)], "ok": False}

    errors: list[str] = []
    checked = 0
    verified: dict[str, str] = {}
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "  " not in line:
            errors.append(f"{sums_file}:{lineno}: malformed SHA256SUMS line")
            continue
        expected_sha, rel_path = line.split("  ", 1)
        if not common.SHA256_RE.fullmatch(expected_sha):
            errors.append(f"{sums_file}:{lineno}: invalid sha256 {expected_sha!r}")
            continue
        target = (base_dir / rel_path).resolve()
        if not target.is_relative_to(base_dir.resolve()):
            errors.append(f"{sums_file}:{lineno}: path escapes {base_dir}: {rel_path}")
            continue
        if not target.is_file():
            errors.append(f"{sums_file}:{lineno}: missing file {rel_path}")
            continue
        actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            errors.append(
                f"{sums_file}:{lineno}: sha256 mismatch for {rel_path} "
                f"(expected {expected_sha[:12]}, got {actual_sha[:12]})"
            )
        else:
            verified[rel_path] = actual_sha
        checked += 1
    if checked == 0 and not errors:
        errors.append(f"{sums_file}: empty SHA256SUMS")
    return {
        "present": True,
        "checked": checked,
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "verified_files_sha256": verified,
        "errors": errors,
        "ok": len(errors) == 0,
    }


def _run_isolated_python(
    script_path: Path,
    cwd: Path,
    timeout_s: int = 120,
    *,
    candidate: tuple[Path, str] | None = None,
) -> dict[str, Any]:
    cmd = [
        "env",
        "-u",
        "PYTHONPATH",
        "-u",
        "PYTHONHOME",
        sys.executable,
        "-I",
        "-B",
        str(script_path),
    ]
    try:
        with common.admission_guard("light", dry_run=False, label=script_path.name):
            script_sha256 = common.sha256_file(script_path)
            if candidate:
                root, sha = candidate
                rel = script_path.relative_to(root).as_posix()
                digests = w02_leitbeispiel_continuity.candidate_source_digests(root, sha, [rel])
                if digests.get(rel) != script_sha256:
                    raise ValueError("Entry script differs from the candidate Git tree")
            proc = subprocess.run(
                cmd,
                cwd=cwd,
                env=common.single_thread_env(),
                capture_output=True,
                timeout=timeout_s,
                check=False,
            )
            unchanged = common.sha256_file(script_path) == script_sha256
    except resource_controller.AdmissionDeniedError as exc:
        return {
            "command": cmd,
            "exit_code": 75,
            "stdout": "",
            "stderr": str(exc),
            "ok": False,
            "status": "resource_deferred",
        }
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        return {"command": cmd, "exit_code": None, "ok": False, "error": str(exc)}
    return {
        "command": cmd,
        "executed": True,
        "script_sha256": script_sha256,
        "stdout_sha256": hashlib.sha256(proc.stdout).hexdigest(),
        "stderr_sha256": hashlib.sha256(proc.stderr).hexdigest(),
        "exit_code": proc.returncode,
        "stdout": proc.stdout.decode("utf-8", errors="replace"),
        "stderr": proc.stderr.decode("utf-8", errors="replace"),
        "ok": proc.returncode == 0 and unchanged,
    }


def audit_standard_lab(
    lab_dir: Path, *, dry_run: bool = False, candidate: tuple[Path, str] | None = None,
) -> dict[str, Any]:
    missing_entries = [e for e in REQUIRED_11_ENTRIES if not (lab_dir / e).exists()]
    has_impl = (lab_dir / "impl.py").is_file() or (lab_dir / "impl.cpp").is_file()
    if not has_impl:
        missing_entries.append("impl.py|impl.cpp")

    sha_report = verify_sha256sums_file(lab_dir, lab_dir / "results" / "SHA256SUMS")
    inspected_sources = sorted(
        p.relative_to(lab_dir).as_posix()
        for p in lab_dir.rglob("*")
        if p.is_file() and p.suffix in {".py", ".cpp", ".hpp", ".h"}
    )

    exec_report: dict[str, Any] | None = None
    if not dry_run and not missing_entries and sha_report["ok"] and (lab_dir / "evaluate.py").is_file():
        exec_report = _run_isolated_python(lab_dir / "evaluate.py", cwd=lab_dir, candidate=candidate)

    ok = (
        not missing_entries
        and sha_report["ok"]
        and (dry_run or (exec_report is not None and exec_report["ok"]))
    )
    return {
        "lab_id": lab_dir.name,
        "missing_11_part_entries": missing_entries,
        "sha256sums": sha_report,
        "inspected_sources_count": len(inspected_sources),
        "inspected_sources": inspected_sources,
        "execution": exec_report,
        "status": ("structural_only" if dry_run else "pass") if ok else "fail",
    }


def audit_mini_experiment(
    mini_dir: Path, *, dry_run: bool = False, candidate: tuple[Path, str] | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    contract_path = mini_dir / "contract.json"
    readme_path = mini_dir / "README.md"
    present_elements: dict[str, bool] = {
        elem: False for elem in common.MINI_EXPERIMENT_REQUIRED_ELEMENTS
    }

    if contract_path.is_file():
        try:
            contract = common.read_json_ascii(contract_path)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{contract_path.name}: {exc}")
            contract = {}
        if isinstance(contract, dict):
            for elem in common.MINI_EXPERIMENT_REQUIRED_ELEMENTS:
                val = contract.get(elem)
                if isinstance(val, dict) and val:
                    present_elements[elem] = True
                elif isinstance(val, list) and val:
                    present_elements[elem] = True
                elif common.is_nonempty_str(val):
                    present_elements[elem] = True
    if readme_path.is_file():
        readme_text = readme_path.read_text(encoding="utf-8", errors="replace").lower()
        for elem, aliases in MINI_ELEMENT_ALIASES.items():
            if not present_elements[elem] and any(a in readme_text for a in aliases):
                present_elements[elem] = True

    py_scripts = sorted(mini_dir.glob("*.py"))
    if not py_scripts:
        errors.append("Missing executable Python script (*.py)")
    else:
        present_elements["executable_code"] = True

    missing_elements = [k for k, ok in present_elements.items() if not ok]
    if missing_elements:
        errors.append(f"Missing 10-element contract items: {missing_elements}")

    sums_file = (
        mini_dir / "SHA256SUMS"
        if (mini_dir / "SHA256SUMS").is_file()
        else mini_dir / "results" / "SHA256SUMS"
    )
    sha_report = verify_sha256sums_file(mini_dir, sums_file)
    if not sha_report["ok"]:
        errors.extend(sha_report["errors"])

    exec_report: dict[str, Any] | None = None
    entry_script = next(
        (
            mini_dir / cand
            for cand in ("evaluate.py", "run.py", "experiment.py")
            if (mini_dir / cand).is_file()
        ),
        py_scripts[0] if py_scripts else None,
    )
    if not dry_run and entry_script is not None and not errors:
        exec_report = _run_isolated_python(entry_script, cwd=mini_dir, candidate=candidate)
        if not exec_report["ok"]:
            errors.append(f"Isolated execution failed (exit={exec_report['exit_code']})")

    return {
        "mini_experiment_id": mini_dir.name,
        "elements_present": present_elements,
        "missing_elements": missing_elements,
        "sha256sums": sha_report,
        "execution": exec_report,
        "errors": errors,
        "status": ("structural_only" if dry_run else "pass") if not errors else "fail",
    }


def _matches_candidate(root: Path, candidate_sha: str | None) -> bool:
    if not candidate_sha or common.git_rev_parse(root, "HEAD") != candidate_sha:
        return False
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"],
            cwd=root, capture_output=True, check=False,
        )
    except OSError:
        return False
    return result.returncode == 0 and not result.stdout


def run_w06(
    *,
    root: Path = REPO_ROOT,
    labs_filter: list[str] | None = None,
    require_mini_experiments: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W06",
            "name": "Laboratory Audit",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
            "standard_labs_audited": 0,
            "mini_experiments_count": 0,
            "errors": [admission["reason"]],
        }
    labs_root = root / "labs"
    if not labs_root.is_dir():
        return {
            "workflow": "W06",
            "name": "Laboratory Audit",
            "status": "fail",
            "errors": [f"Missing labs/ directory at {labs_root}"],
        }

    candidate_sha = common.git_rev_parse(root, "HEAD")
    errors: list[str] = []
    if not candidate_sha:
        errors.append("Cannot resolve candidate HEAD commit")
    if not dry_run and not _matches_candidate(root, candidate_sha):
        errors.append("Laboratory execution requires a clean candidate checkout")
    inspect_only = dry_run or bool(errors)
    candidate = (root, candidate_sha) if candidate_sha and not inspect_only else None

    all_standard_dirs = sorted(
        p for p in labs_root.iterdir() if p.is_dir() and not p.name.startswith("_")
    )
    selected_dirs = [
        d for d in all_standard_dirs if not labs_filter or d.name in set(labs_filter)
    ]
    standard_results = [
        audit_standard_lab(d, dry_run=inspect_only, candidate=candidate) for d in selected_dirs
    ]

    mini_root = labs_root / "_mini_experiments"
    mini_dirs = (
        sorted(p for p in mini_root.iterdir() if p.is_dir() and not p.name.startswith("."))
        if mini_root.is_dir()
        else []
    )
    mini_results = [
        audit_mini_experiment(d, dry_run=inspect_only, candidate=candidate) for d in mini_dirs
    ]

    if not inspect_only:
        if _matches_candidate(root, candidate_sha):
            for result in standard_results + mini_results:
                execution = result["execution"]
                if execution is not None and "script_sha256" in execution:
                    execution["candidate_sha"] = candidate_sha
                    execution["manifest_sha256"] = result["sha256sums"]["manifest_sha256"]
        else:
            errors.append("Candidate checkout changed during laboratory execution")
    missing_labs = set(labs_filter or ()) - {d.name for d in selected_dirs}
    if missing_labs:
        errors.append(f"Requested labs not found: {sorted(missing_labs)}")
    if not labs_filter and len(all_standard_dirs) != 20:
        errors.append(f"Expected 20 standard labs, found {len(all_standard_dirs)}")
    if require_mini_experiments and len(mini_dirs) < 18:
        errors.append(
            f"Expected >= 18 student mini-experiments under labs/_mini_experiments/, found {len(mini_dirs)}"
        )

    expected_status = "structural_only" if inspect_only else "pass"
    failed = any(r["status"] != expected_status for r in standard_results + mini_results)
    status = expected_status if not errors and not failed else "fail"
    if dry_run:
        errors.append("Dry run produced no laboratory execution receipts")

    return {
        "workflow": "W06",
        "name": "Laboratory Audit",
        "status": status,
        "dry_run": dry_run,
        "admission": admission,
        "candidate_sha": candidate_sha,
        "standard_labs_total": len(all_standard_dirs),
        "standard_labs_audited": len(standard_results),
        "standard_labs": standard_results,
        "mini_experiments_dir_present": mini_root.is_dir(),
        "mini_experiments_count": len(mini_results),
        "mini_experiments": mini_results,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--labs", nargs="*", default=None)
    parser.add_argument("--require-mini-experiments", action="store_true")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    report = run_w06(
        root=args.root.resolve(),
        labs_filter=args.labs,
        require_mini_experiments=args.require_mini_experiments,
        dry_run=args.dry_run,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
