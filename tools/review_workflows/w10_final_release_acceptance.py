"""W10: Final Release Acceptance Orchestrator emitting release_verdict.json."""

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
from tools.review_workflows import run_didactic_gates  # noqa: E402

REQUIRED_GATES_1_TO_5: tuple[str, ...] = (
    "fast",
    "numerical",
    "laboratory",
    "scientific",
    "publication",
)


def _check_buchstand(root: Path) -> dict[str, Any]:
    buch_path = root / "docs" / "ARGESIM_Buchstand.json"
    if not buch_path.is_file():
        return {"present": False, "ok": False, "errors": ["Missing ARGESIM_Buchstand.json"]}
    data = common.read_json_ascii(buch_path)
    outputs = data.get("outputs_sha256", {})
    errors: list[str] = []
    verified: dict[str, str] = {}
    for name, expected_sha in outputs.items():
        target = root / "docs" / name
        if not target.is_file():
            errors.append(f"Missing artifact docs/{name}")
            continue
        actual_sha = common.sha256_file(target)
        verified[name] = actual_sha
        if actual_sha != expected_sha:
            errors.append(
                f"SHA-256 mismatch for docs/{name}: "
                f"expected {expected_sha[:12]}, got {actual_sha[:12]}"
            )
    return {
        "present": True,
        "edition": data.get("edition"),
        "checked_artifacts": len(verified),
        "errors": errors,
        "ok": len(errors) == 0,
    }


def _check_findings_closure(state_dir: Path) -> dict[str, Any]:
    fdb_path = state_dir / "findings" / "findings_db_v11.json"
    if not fdb_path.is_file():
        return {
            "present": False,
            "ok": False,
            "open_findings": [],
            "errors": [f"Missing findings DB: {fdb_path}"],
        }
    payload = common.read_json_ascii(fdb_path)
    items, errs = common.validate_findings_payload(
        payload, source=fdb_path.name, allow_empty=True
    )
    open_items = [
        f["finding_id"]
        for f in items
        if f.get("status") not in {"verified", "blocked", "rejected_with_evidence"}
    ]
    if open_items:
        errs.append(f"Unclosed findings remain: {open_items}")
    return {
        "present": True,
        "total_findings": len(items),
        "open_findings": open_items,
        "errors": errs,
        "ok": len(errs) == 0,
    }


def _check_gates_1_to_5(root: Path) -> dict[str, Any]:
    gates_dir = root / common.GRAND_REVISION_REL / "gates"
    statuses: dict[str, str] = {}
    errors: list[str] = []
    for gname in REQUIRED_GATES_1_TO_5:
        rpath = gates_dir / f"{gname}_report.json"
        if not rpath.is_file():
            statuses[gname] = "MISSING"
            errors.append(f"Missing gate report: {rpath}")
            continue
        data = common.read_json_ascii(rpath)
        st = str(data.get("status", "UNKNOWN"))
        statuses[gname] = st
        if st != "PASS":
            errors.append(f"Gate {gname} status is {st!r} (expected 'PASS')")
    return {"statuses": statuses, "errors": errors, "ok": len(errors) == 0}


def _check_adversarial_signoffs(state_dir: Path) -> dict[str, Any]:
    reviews_dir = state_dir / "reviews"
    required_roles = ("critic", "challenger", "auditor", "success_auditor")
    present: dict[str, bool] = {}
    errors: list[str] = []
    for role in required_roles:
        matches = (
            sorted(reviews_dir.glob(f"*{role}*.json")) if reviews_dir.is_dir() else []
        )
        present[role] = bool(matches)
        if not matches:
            errors.append(f"Missing adversarial signoff JSON for {role}")
    return {"signoffs_present": present, "errors": errors, "ok": len(errors) == 0}


def run_w10(
    *,
    root: Path = REPO_ROOT,
    state_dir: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W10",
            "name": "Final Release Acceptance",
            "release_verdict": "FAIL",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
        }
    sdir = state_dir or (root / common.DIDACTIC_EXCELLENCE_REL)
    head_sha = common.git_rev_parse(root, "HEAD") or ("0" * 40)

    buchstand = _check_buchstand(root)
    gates_1_5 = _check_gates_1_to_5(root)
    didactic_gates = run_didactic_gates.evaluate_all_gates(
        root=root, state_dir=sdir, dry_run=True
    )
    findings_closure = _check_findings_closure(sdir)
    signoffs = _check_adversarial_signoffs(sdir)

    all_ok = (
        buchstand["ok"]
        and gates_1_5["ok"]
        and didactic_gates["overall_status"] == "PASS"
        and findings_closure["ok"]
        and signoffs["ok"]
    )
    verdict = {
        "workflow": "W10",
        "name": "Final Release Acceptance",
        "release_verdict": "PASS" if all_ok else "FAIL",
        "dry_run": dry_run,
        "admission": admission,
        "commit_sha": head_sha,
        "buchstand_check": buchstand,
        "gates_1_to_5": gates_1_5,
        "didactic_gates_summary": {
            "overall_status": didactic_gates["overall_status"],
            "gates": {
                gid: g["status"] for gid, g in didactic_gates["gates"].items()
            },
        },
        "findings_closure": findings_closure,
        "adversarial_signoffs": signoffs,
    }
    return verdict


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--state-dir", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    verdict = run_w10(
        root=args.root.resolve(),
        state_dir=args.state_dir.resolve() if args.state_dir else None,
        dry_run=args.dry_run,
    )
    if args.output:
        common.write_json_ascii(args.output, verdict)
    if args.json or not args.output:
        print(json.dumps(verdict, indent=2, ensure_ascii=True))
    return 0 if verdict["release_verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
