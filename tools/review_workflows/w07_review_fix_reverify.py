"""W07: Review-Fix-Reverify Coordinator with Disjoint Ownership & Worktrees."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import common  # noqa: E402


def check_disjoint_file_ownership(
    work_packages: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    seen: dict[str, str] = {}
    conflicts: list[str] = []
    for wp in work_packages:
        wp_id = str(wp.get("wp_id", "unknown_wp"))
        for fpath in wp.get("file_ownership", []):
            norm = Path(str(fpath)).as_posix()
            if norm in seen and seen[norm] != wp_id:
                conflicts.append(
                    f"Overlapping file ownership for {norm!r}: {seen[norm]} vs {wp_id}"
                )
            else:
                seen[norm] = wp_id
    return len(conflicts) == 0, conflicts


def build_fix_work_packages(
    findings: list[dict[str, Any]],
    *,
    worktree_base: Path | None = None,
) -> list[dict[str, Any]]:
    from tools.review_workflows import resource_controller

    wt_base = worktree_base or (resource_controller.default_tmpdir_root() / "w07_worktrees")
    by_source: dict[str, list[dict[str, Any]]] = {}
    for f in findings:
        if f.get("status") in {"confirmed", "assigned", "in_progress", "rejected_with_evidence"}:
            by_source.setdefault(str(f["source_path"]), []).append(f)

    packages: list[dict[str, Any]] = []
    for idx, (src_path, items) in enumerate(sorted(by_source.items()), start=1):
        wp_id = f"WP-FIX-{idx:03d}"
        branch = f"fix/{wp_id.lower()}"
        wt_path = (wt_base / wp_id.lower()).as_posix()
        affected_tests = _infer_affected_tests(src_path)
        packages.append(
            {
                "wp_id": wp_id,
                "branch": branch,
                "worktree_path": wt_path,
                "worktree_commands": [
                    f"git worktree add -b {branch} {wt_path}",
                    f"git -C {wt_path} status",
                ],
                "file_ownership": [src_path],
                "finding_ids": [str(x["finding_id"]) for x in items],
                "affected_tests": affected_tests,
                "verification_assignment": "independent_reviewer_distinct_from_fixer",
            }
        )
    return packages


def _infer_affected_tests(source_path: str) -> list[str]:
    tests = ["python3 scripts/check_ascii.py"]
    if source_path.startswith("book/"):
        tests.extend(
            [
                "python3 -m unittest tests.test_grand_revision_infra",
                "python3 scripts/run_quality_gates.py --gate fast",
            ]
        )
    elif source_path.startswith("labs/"):
        tests.append("python3 scripts/run_quality_gates.py --gate laboratory")
    elif source_path.startswith("argesim_benchmarks/solvers/sciml"):
        tests.append("python3 scripts/run_quality_gates.py --gate scientific")
    elif source_path.startswith(("argesim_benchmarks/", "nsa_devs/")):
        tests.append("python3 scripts/run_quality_gates.py --gate numerical")
    else:
        tests.append("python3 scripts/run_quality_gates.py --gate fast")
    return tests


def verify_reverification_transitions(
    records: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    for rec in records:
        finding = rec.get("finding")
        target_status = rec.get("target_status")
        if not isinstance(finding, dict) or not isinstance(target_status, str):
            errors.append("Invalid reverification record (missing finding/target_status)")
            continue
        errs = common.validate_finding_transition(
            finding,
            target_status,
            fixing_commit=rec.get("fixing_commit"),
            verification_commit=rec.get("verification_commit"),
            verifier_id=rec.get("verifier_id"),
            fixer_id=rec.get("fixer_id"),
            rejection_evidence=rec.get("rejection_evidence"),
        )
        errors.extend(errs)
        results.append(
            {
                "finding_id": finding.get("finding_id"),
                "from_status": finding.get("status"),
                "target_status": target_status,
                "valid": len(errs) == 0,
                "errors": errs,
            }
        )
    return results, errors


def run_w07(
    *,
    root: Path = REPO_ROOT,
    findings_path: Path | None = None,
    reverification_path: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W07",
            "name": "Review-Fix-Reverify Coordinator",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
            "findings_evaluated": 0,
            "disjoint_ownership_ok": False,
            "work_packages": [],
            "reverification_checks": [],
            "errors": [admission["reason"]],
        }
    fdb_path = findings_path or (
        root / common.DIDACTIC_EXCELLENCE_REL / "findings" / "findings_db_v11.json"
    )
    findings: list[dict[str, Any]] = []
    errors: list[str] = []
    if fdb_path.is_file():
        try:
            payload = common.read_json_ascii(fdb_path)
            findings, verrs = common.validate_findings_payload(
                payload, source=fdb_path.name, allow_empty=True
            )
            errors.extend(verrs)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{fdb_path}: {exc}")

    work_packages = build_fix_work_packages(findings)
    disjoint_ok, ownership_conflicts = check_disjoint_file_ownership(work_packages)
    errors.extend(ownership_conflicts)

    reverify_results: list[dict[str, Any]] = []
    if reverification_path and reverification_path.is_file():
        try:
            rev_payload = common.read_json_ascii(reverification_path)
            rev_list = (
                rev_payload
                if isinstance(rev_payload, list)
                else rev_payload.get("transitions", [])
            )
            reverify_results, rev_errs = verify_reverification_transitions(rev_list)
            errors.extend(rev_errs)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{reverification_path}: {exc}")

    return {
        "workflow": "W07",
        "name": "Review-Fix-Reverify Coordinator",
        "status": "pass" if not errors else "fail",
        "dry_run": dry_run,
        "admission": admission,
        "findings_evaluated": len(findings),
        "disjoint_ownership_ok": disjoint_ok,
        "work_packages": work_packages,
        "reverification_checks": reverify_results,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--findings", type=Path, default=None)
    parser.add_argument("--reverification", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    report = run_w07(
        root=args.root.resolve(),
        findings_path=args.findings.resolve() if args.findings else None,
        reverification_path=(
            args.reverification.resolve() if args.reverification else None
        ),
        dry_run=args.dry_run,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
