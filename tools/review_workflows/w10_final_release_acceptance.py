"""W10: Final Release Acceptance Orchestrator emitting release_verdict.json."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import common  # noqa: E402
from tools.review_workflows import run_didactic_gates  # noqa: E402
from tools.review_workflows import w08_pdf_page_audit  # noqa: E402

REQUIRED_BUCHSTAND_OUTPUTS: tuple[str, ...] = (
    "ARGESIM_Band_I_Grundlagen.pdf",
    "ARGESIM_Band_II_Solvertechnik.pdf",
    "ARGESIM_Band_III_Anwendungen.pdf",
    "ARGESIM_SOLVER_STUDY.pdf",
    "ARGESIM_Bachelor_Rechenlabor.zip",
    "ARGESIM_Operatoren_Vergleichsstudie.zip",
)

REQUIRED_GATES_1_TO_5: tuple[str, ...] = (
    "fast",
    "numerical",
    "laboratory",
    "scientific",
    "publication",
)


def _read_object(path: Path) -> tuple[dict[str, Any], str]:
    def unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key {key!r}")
            result[key] = value
        return result

    raw = path.read_bytes()
    data = json.loads(common.assert_ascii_bytes(raw, str(path)), object_pairs_hook=unique_keys)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    return data, hashlib.sha256(raw).hexdigest()


def _check_buchstand(root: Path) -> dict[str, Any]:
    docs_dir = root / "docs"
    buch_path = docs_dir / "ARGESIM_Buchstand.json"
    if not buch_path.is_file():
        return {"present": False, "ok": False, "errors": ["Missing ARGESIM_Buchstand.json"]}
    try:
        data, digest = _read_object(buch_path)
        outputs = data.get("outputs_sha256")
        if not isinstance(outputs, dict) or not outputs:
            raise ValueError("expected non-empty outputs_sha256")
    except (OSError, ValueError) as exc:
        return {"present": True, "ok": False, "errors": [f"{buch_path}: {exc}"]}
    errors = [
        f"Missing required artifact in outputs_sha256: docs/{name}"
        for name in REQUIRED_BUCHSTAND_OUTPUTS
        if name not in outputs
    ]
    verified: dict[str, str] = {}
    for name, expected_sha in outputs.items():
        if Path(name).name != name or name in ("", ".", ".."):
            errors.append(f"Invalid artifact name: {name!r}")
            continue
        if not isinstance(expected_sha, str) or not common.SHA256_RE.fullmatch(expected_sha):
            errors.append(f"Invalid SHA-256 for docs/{name}")
            continue
        try:
            target = (docs_dir / name).resolve()
            if not target.is_relative_to(docs_dir.resolve()):
                raise ValueError("artifact escapes docs/")
            if not target.is_file():
                raise ValueError("expected a regular artifact file")
            actual_sha = common.sha256_file(target)
        except (OSError, RuntimeError, ValueError) as exc:
            errors.append(f"docs/{name}: {exc}")
            continue
        verified[name] = actual_sha
        if actual_sha != expected_sha:
            errors.append(
                f"SHA-256 mismatch for docs/{name}: "
                f"expected {expected_sha[:12]}, got {actual_sha[:12]}"
            )
    return {
        "present": True,
        "edition": data.get("edition"),
        "manifest_sha256": digest,
        "artifact_sha256": verified,
        "checked_artifacts": len(verified),
        "errors": errors,
        "ok": len(errors) == 0,
    }


def _check_g_did_08_pdf_binding(pdf_dir: Path, buchstand: dict[str, Any]) -> dict[str, Any]:
    """Bind the effective G-DID-08 PDF files to the validated release manifest."""
    errors: list[str] = []
    actual_hashes: dict[str, str] = {}
    if not buchstand["ok"]:
        errors.append("Cannot bind G-DID-08 PDFs without a valid docs/ARGESIM_Buchstand.json")
    else:
        expected_hashes = buchstand["artifact_sha256"]
        for _, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
            name = Path(rel_pdf).name
            expected_sha = expected_hashes.get(name)
            if expected_sha is None:
                errors.append(f"Missing validated SHA-256 for {rel_pdf}")
                continue
            path = pdf_dir / name
            try:
                if not path.is_file():
                    raise ValueError("missing or not a regular PDF file")
                actual_sha = common.sha256_file(path)
            except (OSError, ValueError) as exc:
                errors.append(f"{name}: {exc}")
                continue
            actual_hashes[name] = actual_sha
            if actual_sha != expected_sha:
                errors.append(
                    f"SHA-256 mismatch for {name}: "
                    f"expected {expected_sha[:12]}, got {actual_sha[:12]}"
                )
    return {
        "pdf_dir": str(pdf_dir),
        "artifact_sha256": actual_hashes,
        "errors": errors,
        "ok": not errors,
    }


def _bind_g_did_08_review_digests(
    binding: dict[str, Any], matrix: dict[str, Any]
) -> None:
    """Join the gate's observed byte identities, not just files checked before it."""
    editions = matrix.get("editions")
    if not isinstance(editions, dict):
        editions = {}
    hashes = binding["artifact_sha256"]
    for edition, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
        name = Path(rel_pdf).name
        record = editions.get(edition)
        if not isinstance(record, dict) or record.get("pdf_sha256") != hashes[name]:
            binding["errors"].append(f"G-DID-08 did not verify the Buchstand PDF digest for {name}")
    binding["ok"] = not binding["errors"]


def _check_findings_closure(state_dir: Path) -> dict[str, Any]:
    fdb_path = state_dir / "findings" / "findings_db_v11.json"
    if not fdb_path.is_file():
        return {
            "present": False,
            "ok": False,
            "open_findings": [],
            "errors": [f"Missing findings DB: {fdb_path}"],
        }
    try:
        payload, digest = _read_object(fdb_path)
    except (OSError, ValueError) as exc:
        return {"present": True, "ok": False, "open_findings": [], "errors": [f"{fdb_path}: {exc}"]}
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
        "findings_sha256": digest,
        "total_findings": len(items),
        "open_findings": open_items,
        "errors": errs,
        "ok": len(errs) == 0,
    }


def _check_gates_1_to_5(root: Path, candidate_sha: str | None) -> dict[str, Any]:
    gates_dir = root / common.GRAND_REVISION_REL / "gates"
    statuses: dict[str, str] = {}
    digests: dict[str, str] = {}
    errors: list[str] = []
    for gname in REQUIRED_GATES_1_TO_5:
        rpath = gates_dir / f"{gname}_report.json"
        if not rpath.is_file():
            statuses[gname] = "MISSING"
            errors.append(f"Missing gate report: {rpath}")
            continue
        try:
            data, digests[gname] = _read_object(rpath)
        except (OSError, ValueError) as exc:
            statuses[gname] = "INVALID"
            errors.append(f"{rpath}: {exc}")
            continue
        if not candidate_sha or data.get("git_commit") != candidate_sha:
            errors.append(f"Gate {gname}: git_commit must match candidate HEAD")
        if data.get("gate") != gname or type(data.get("exit_code")) is not int or data["exit_code"] != 0:
            errors.append(f"Gate {gname}: expected a successful execution of this gate")
        if data.get("dry_run", False) is not False:
            errors.append(f"Gate {gname}: dry run does not count as execution")
        st = str(data.get("status", "UNKNOWN"))
        statuses[gname] = st
        if st != "PASS":
            errors.append(f"Gate {gname} status is {st!r} (expected 'PASS')")
    return {"statuses": statuses, "report_sha256": digests, "errors": errors, "ok": not errors}


def _check_adversarial_signoffs(
    root: Path, state_dir: Path, candidate_sha: str | None, manifest_sha: str | None,
) -> dict[str, Any]:
    reviews_dir = state_dir / "reviews"
    required_roles = ("critic", "challenger", "auditor", "success_auditor")
    records: dict[str, list[tuple[Path, dict[str, Any], str]]] = {
        role: [] for role in required_roles
    }
    errors: list[str] = []
    for path in sorted(reviews_dir.glob("*.json")):
        try:
            data, digest = _read_object(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{path}: {exc}")
            continue
        role = data.get("reviewer_role")
        if isinstance(role, str) and role in records:
            records[role].append((path, data, digest))

    bound: dict[str, str] = {}
    for role, matches in records.items():
        if len(matches) != 1:
            errors.append(f"{role}: expected one role verdict, found {len(matches)}")
            continue
        path, data, digest = matches[0]
        if (data.get("verdict") != "PASS" or data.get("status", "pass") != "pass"
                or not common.is_nonempty_str(data.get("reviewer_id"))):
            errors.append(f"{path}: {role} requires a reviewer_id and a PASS verdict")
            continue
        if not candidate_sha or data.get("commit_sha") != candidate_sha:
            errors.append(f"{path}: commit_sha must match candidate HEAD")
            continue
        evidence = data.get("evidence_sha256")
        if (not isinstance(evidence, dict) or not manifest_sha
                or evidence.get("docs/ARGESIM_Buchstand.json") != manifest_sha):
            errors.append(f"{path}: evidence_sha256 must bind the release artifact manifest")
            continue
        evidence_errors = []
        for rel, expected in evidence.items():
            try:
                target = (root / rel).resolve()
                if Path(rel).is_absolute() or not target.is_relative_to(root.resolve()):
                    raise ValueError("evidence path must be relative to the candidate root")
                if not isinstance(expected, str) or not common.SHA256_RE.fullmatch(expected):
                    raise ValueError("invalid evidence SHA-256")
                if not target.is_file() or common.sha256_file(target) != expected:
                    raise ValueError("evidence SHA-256 mismatch")
            except (OSError, ValueError) as exc:
                evidence_errors.append(f"{path}: {rel}: {exc}")
        errors.extend(evidence_errors)
        if not evidence_errors:
            bound[role] = digest

    # This checkout has no trusted release-role signature verifier or trust roots.
    errors.append("Missing trust configuration for adversarial signoff signatures")
    return {
        "signoffs_present": {role: bool(matches) for role, matches in records.items()},
        "content_bound_sha256": bound,
        "signature_status": "trust_configuration_missing",
        "errors": errors,
        "ok": False,
    }


def run_w10(
    *,
    root: Path = REPO_ROOT,
    state_dir: Path | None = None,
    pdf_dir: Path | None = None,
    w08_matrix_path: Path | None = None,
    render_root: Path | None = None,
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
    eff_pdf_dir = pdf_dir or (root / "docs")
    eff_w08_matrix_path = w08_matrix_path or (
        sdir / "coverage" / "w08_page_coverage_matrix.json"
    )
    head_sha = common.git_rev_parse(root, "HEAD")

    buchstand = _check_buchstand(root)
    pdf_binding = _check_g_did_08_pdf_binding(eff_pdf_dir, buchstand)
    gates_1_5 = _check_gates_1_to_5(root, head_sha)
    try:
        didactic_gates = run_didactic_gates.evaluate_all_gates(
            root=root,
            state_dir=sdir,
            pdf_dir=eff_pdf_dir,
            w08_matrix_path=eff_w08_matrix_path,
            render_root=render_root,
            dry_run=dry_run,
        )
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        didactic_gates = {"overall_status": "FAIL", "gates": {}, "error": str(exc)}
    findings_closure = _check_findings_closure(sdir)
    signoffs = _check_adversarial_signoffs(root, sdir, head_sha, buchstand.get("manifest_sha256"))

    g8_gate = didactic_gates.get("gates", {}).get("G-DID-08", {})
    g8_checks = g8_gate.get("checks", {}) if isinstance(g8_gate, dict) else {}
    g8_matrix = (
        g8_checks.get("w08_coverage_matrix", {})
        if isinstance(g8_checks, dict)
        else {}
    )
    if not isinstance(g8_matrix, dict):
        g8_matrix = {}
    if not dry_run and pdf_binding["ok"]:
        _bind_g_did_08_review_digests(pdf_binding, g8_matrix)
    w08_provenance = {
        "status": g8_gate.get("status") if isinstance(g8_gate, dict) else None,
        "render_provenance": g8_matrix.get("render_provenance", "not_verified"),
        "renderer": g8_matrix.get("renderer"),
        "renderer_version": g8_matrix.get("renderer_version"),
        "render_dpi": g8_matrix.get("render_dpi"),
        "coverage_pct": g8_matrix.get("coverage_pct", 0.0),
        "matrix_path": g8_matrix.get("matrix_path", str(eff_w08_matrix_path)),
    }

    all_ok = (
        not dry_run
        and bool(head_sha)
        and buchstand["ok"]
        and pdf_binding["ok"]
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
        "g_did_08_pdf_binding": pdf_binding,
        "gates_1_to_5": gates_1_5,
        "didactic_gates_summary": {
            "overall_status": didactic_gates["overall_status"],
            "error": didactic_gates.get("error"),
            "gates": {
                gid: g["status"] for gid, g in didactic_gates["gates"].items()
            },
            "g_did_08": w08_provenance,
        },
        "w08_provenance": w08_provenance,
        "findings_closure": findings_closure,
        "adversarial_signoffs": signoffs,
    }
    return verdict


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--state-dir", type=Path, default=None)
    parser.add_argument("--pdf-dir", type=Path, default=None)
    parser.add_argument("--w08-matrix-path", type=Path, default=None)
    parser.add_argument("--render-root", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--dry-run", action="store_true")
    mode_group.add_argument("--execute", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    verdict = run_w10(
        root=args.root.resolve(),
        state_dir=args.state_dir.resolve() if args.state_dir else None,
        pdf_dir=args.pdf_dir.resolve() if args.pdf_dir else None,
        w08_matrix_path=args.w08_matrix_path.resolve() if args.w08_matrix_path else None,
        render_root=Path(os.path.abspath(args.render_root)) if args.render_root else None,
        dry_run=bool(args.dry_run),
    )
    if args.output:
        common.write_json_ascii(args.output, verdict)
    if args.json or not args.output:
        print(json.dumps(verdict, indent=2, ensure_ascii=True))
    return 0 if verdict["release_verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
