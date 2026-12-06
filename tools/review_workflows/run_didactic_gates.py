"""Evaluate Didactic Quality Gates G-DID-01..G-DID-08 for ARGESIM v11.0."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import (  # noqa: E402
    common,
    w01_full_chapter_audit,
    w02_leitbeispiel_continuity,
    w03_mathematical_reconstruction,
    w04_algorithm_reconstruction,
    w05_figure_audit,
    w06_laboratory_audit,
    w08_pdf_page_audit,
)

ALL_DIDACTIC_GATES: tuple[str, ...] = tuple(f"G-DID-{i:02d}" for i in range(1, 9))

GATE_TITLES: dict[str, str] = {
    "G-DID-01": "Conceptual Sufficiency (15 criteria across 34 chapters)",
    "G-DID-02": "Mathematical Reconstruction (W03 + /boost)",
    "G-DID-03": "Algorithm Reconstruction (W04 blind isolation)",
    "G-DID-04": "Leitbeispiel Continuity (W02 across LB-01..LB-09)",
    "G-DID-05": "Visual Explanation (W05 12-field registry + DID-001)",
    "G-DID-06": "Learning Transfer (W06 20 labs + mini-experiments + appE)",
    "G-DID-07": "Editorial Consistency (Reviewer K + ASCII + citations)",
    "G-DID-08": "Independent PDF Inspection (W08 all 4 PDFs)",
}


def _load_coverage_records(state_dir: Path) -> tuple[list[dict[str, Any]], list[str]]:
    cov_dir = state_dir / "coverage"
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    if not cov_dir.is_dir():
        return [], [f"Missing coverage directory: {cov_dir}"]
    json_files = sorted(cov_dir.glob("*.json"))
    if not json_files:
        return [], [f"No coverage JSON files found in {cov_dir}"]
    for jpath in json_files:
        if jpath.name in {"coverage_index.json", "w08_page_coverage_matrix.json"}:
            continue
        try:
            payload = common.read_json_ascii(jpath)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{jpath.name}: {exc}")
            continue
        if isinstance(payload, list):
            items = payload
        elif isinstance(payload, dict):
            if "records" in payload:
                items = payload["records"]
            else:
                items = payload.get("coverage_records", [])
        else:
            items = None
        if not isinstance(items, list):
            errors.append(f"{jpath.name}: expected list or 'records' list")
            continue
        for idx, rec in enumerate(items):
            rec_errs = common.validate_coverage_record(rec, f"{jpath.name}[{idx}]")
            errors.extend(rec_errs)
            if not rec_errs:
                records.append(rec)
    return records, errors


def _load_expert_reviews(
    state_dir: Path, keyword: str
) -> tuple[list[dict[str, Any]], list[str]]:
    rev_dir = state_dir / "reviews"
    if not rev_dir.is_dir():
        return [], [f"Missing reviews directory: {rev_dir}"]
    matches = sorted(rev_dir.glob(f"*{keyword}*.json"))
    if not matches:
        return [], [f"No expert review JSON matching *{keyword}*.json in {rev_dir}"]
    loaded: list[dict[str, Any]] = []
    errors: list[str] = []
    for path in matches:
        try:
            data = common.read_json_ascii(path)
            if isinstance(data, dict) and data.get("status") in {"pass", "verified", "PASS"}:
                loaded.append(data)
            else:
                errors.append(f"{path.name}: status is not pass/verified")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{path.name}: {exc}")
    return loaded, errors


def evaluate_gate(
    gate_id: str,
    *,
    root: Path = REPO_ROOT,
    state_dir: Path | None = None,
    pdf_dir: Path | None = None,
    w08_matrix_path: Path | None = None,
    render_root: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    sdir = state_dir or (root / common.DIDACTIC_EXCELLENCE_REL)
    if gate_id not in GATE_TITLES:
        raise ValueError(f"Unknown didactic gate: {gate_id}")

    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "gate_id": gate_id,
            "title": GATE_TITLES[gate_id],
            "status": "FAIL",
            "admission": admission,
            "checks": {},
            "errors": [f"Resource admission denied: {admission['reason']}"],
        }

    checks: dict[str, Any] = {}
    errors: list[str] = []

    if gate_id == "G-DID-01":
        w01 = w01_full_chapter_audit.run_w01(root=root, dry_run=True)
        cov_records, cov_errs = _load_coverage_records(sdir)
        suff_errs = (
            common.validate_coverage_sufficiency(cov_records)
            if cov_records
            else ["No coverage records"]
        )
        checks["w01_discovery"] = w01["discovery"]
        checks["coverage_records_count"] = len(cov_records)
        errors.extend(cov_errs)
        errors.extend(suff_errs)
        if w01["discovery"]["chapter_count"] != 34:
            errors.append("Expected 34 canonical chapters")

    elif gate_id == "G-DID-02":
        w03 = w03_mathematical_reconstruction.run_w03(
            root=root,
            reconstructions_dir=sdir / "mathematical_reconstruction",
            dry_run=dry_run,
        )
        checks["w03"] = {
            "status": w03["status"],
            "reconstructions_loaded": w03["reconstructions_loaded"],
            "pending_central_proofs": w03["pending_central_proofs"],
        }
        if w03["status"] != "pass":
            errors.append(
                f"W03 status={w03['status']} pending={w03['pending_central_proofs']}"
            )
            errors.extend(w03["validation_errors"])

    elif gate_id == "G-DID-03":
        w04 = w04_algorithm_reconstruction.run_w04(root=root, dry_run=True)
        algo_dir = sdir / "algorithm_reconstruction"
        recon_reports = (
            sorted(algo_dir.glob("*/reconstruction_result.json"))
            if algo_dir.is_dir()
            else []
        )
        expected_ids = {
            str(item["chapter_id"]).replace(".", "_")
            for item in w04.get("discovered", [])
            if isinstance(item, dict) and item.get("chapter_id")
        }
        report_by_id = {rp.parent.name: rp for rp in recon_reports}
        missing_ids = sorted(expected_ids - set(report_by_id))
        checks["w04_chapters_with_algorithms"] = w04["chapters_with_algorithms"]
        checks["expected_chapter_ids"] = sorted(expected_ids)
        checks["reconstruction_reports_count"] = len(recon_reports)
        checks["missing_reconstruction_chapters"] = missing_ids
        if not expected_ids:
            errors.append("W04 discovered zero chapters with algorithms")
        if not recon_reports:
            errors.append(f"No algorithm reconstruction_result.json found under {algo_dir}")
        elif missing_ids:
            errors.append(
                f"Missing reconstruction_result.json for W04 chapter(s): {missing_ids}"
            )
        for rp in recon_reports:
            try:
                rdata = common.read_json_ascii(rp)
                if rdata.get("status") != "pass":
                    errors.append(f"{rp.parent.name}: reconstruction status != pass")
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                errors.append(f"{rp}: {exc}")

    elif gate_id == "G-DID-04":
        w02 = w02_leitbeispiel_continuity.run_w02(
            root=root,
            specs_dir=sdir / "leitbeispiele",
            require_specs=True,
            dry_run=dry_run,
        )
        checks["w02"] = {
            "status": w02["status"],
            "complete_threads": w02["complete_threads"],
            "specs_loaded": w02["specs_loaded"],
        }
        if w02["status"] != "pass":
            errors.extend(w02["spec_errors"])
            errors.append(
                f"Leitbeispiel continuity incomplete: {w02['complete_threads']}/9"
            )

    elif gate_id == "G-DID-05":
        w05 = w05_figure_audit.run_w05(
            root=root,
            v11_registry_path=sdir / "figure_audit" / "figure_registry_v11.json",
            require_v11_registry=True,
            dry_run=dry_run,
        )
        checks["w05"] = {
            "status": w05["status"],
            "legacy_svgs_count": w05["legacy_svgs_count"],
            "v11_registry_valid_count": w05["v11_registry"]["valid_count"],
        }
        if w05["v11_registry"]["error_count"] > 0:
            errors.extend(w05["v11_registry"]["errors"])
        if w05["did001_audit"]["missing_traceability"]:
            errors.append(
                f"Missing traceability for: {w05['did001_audit']['missing_traceability']}"
            )
        legacy_audit_path = sdir / "figure_audit" / "legacy_svg_audit.json"
        if not legacy_audit_path.is_file():
            errors.append(f"Missing DID-001 legacy SVG audit artifact: {legacy_audit_path}")

    elif gate_id == "G-DID-06":
        w01 = w01_full_chapter_audit.run_w01(root=root, dry_run=True)
        w06 = w06_laboratory_audit.run_w06(
            root=root, require_mini_experiments=True, dry_run=dry_run
        )
        checks["exercise_alignment"] = w01["exercise_alignment"]
        checks["w06"] = {
            "status": w06["status"],
            "standard_labs_audited": w06.get("standard_labs_audited", 0),
            "mini_experiments_count": w06.get("mini_experiments_count", 0),
        }
        if not w01["exercise_alignment"]["aligned"]:
            errors.append(
                f"Exercise alignment issues: {w01['exercise_alignment']['missing_in_appE']}"
            )
        if w06["status"] != "pass":
            errors.extend(w06.get("errors", []))
            errors.append("W06 laboratory/mini-experiment audit failed")

    elif gate_id == "G-DID-07":
        w01 = w01_full_chapter_audit.run_w01(root=root, dry_run=True)
        rev_k, rev_errs = _load_expert_reviews(sdir, "reviewer_k")
        checks["citation_integrity"] = w01["citation_integrity"]
        checks["reviewer_k_reports"] = len(rev_k)
        if not w01["citation_integrity"]["integrity_ok"]:
            errors.append(
                f"Missing BibTeX keys: {w01['citation_integrity']['missing_bib_keys']}"
            )
        errors.extend(rev_errs)

    elif gate_id == "G-DID-08":
        eff_pdf_dir = pdf_dir or (root / "docs")
        eff_matrix_path = w08_matrix_path or (
            sdir / "coverage" / "w08_page_coverage_matrix.json"
        )
        w08 = w08_pdf_page_audit.run_w08(
            root=root, pdf_dir=eff_pdf_dir, dry_run=True
        )
        rev_pdf, rev_errs = _load_expert_reviews(sdir, "pdf")
        matrix_report = w08_pdf_page_audit.validate_w08_coverage_matrix(
            eff_matrix_path,
            pdf_dir=eff_pdf_dir,
            render_root=render_root,
            require_100_percent=not dry_run,
        )
        checks["w08"] = {
            "status": w08["status"],
            "missing_pdfs": w08["missing_pdfs"],
            "volume_count": len(w08["volumes"]),
        }
        checks["pdf_visual_reviews_count"] = len(rev_pdf)
        checks["w08_coverage_matrix"] = {
            "status": matrix_report["status"],
            "render_provenance": matrix_report.get("render_provenance", "not_verified"),
            "renderer": matrix_report.get("renderer"),
            "renderer_version": matrix_report.get("renderer_version"),
            "render_dpi": matrix_report.get("render_dpi"),
            "matrix_path": matrix_report["matrix_path"],
            "coverage_pct": matrix_report["coverage_pct"],
            "total_expected_pages": matrix_report["total_expected_pages"],
            "total_covered_pages": matrix_report["total_covered_pages"],
            "editions": matrix_report["editions"],
            "error_count": len(matrix_report["errors"]),
        }
        if w08["status"] != "pass":
            errors.append(f"Missing PDFs: {w08['missing_pdfs']}")
        errors.extend(rev_errs)
        if matrix_report["status"] != "pass":
            errors.extend(matrix_report["errors"])

    status = "PASS" if not errors else "FAIL"
    return {
        "gate_id": gate_id,
        "title": GATE_TITLES[gate_id],
        "status": status,
        "admission": admission,
        "checks": checks,
        "errors": errors,
    }


def evaluate_all_gates(
    *,
    root: Path = REPO_ROOT,
    state_dir: Path | None = None,
    gates: list[str] | None = None,
    pdf_dir: Path | None = None,
    w08_matrix_path: Path | None = None,
    render_root: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    selected = gates or list(ALL_DIDACTIC_GATES)
    results: dict[str, Any] = {}
    for gid in selected:
        results[gid] = evaluate_gate(
            gid,
            root=root,
            state_dir=state_dir,
            pdf_dir=pdf_dir,
            w08_matrix_path=w08_matrix_path,
            render_root=render_root,
            dry_run=dry_run,
        )
    overall = (
        "PASS"
        if all(res["status"] == "PASS" for res in results.values())
        else "FAIL"
    )
    return {
        "schema_version": "1.0",
        "overall_status": overall,
        "dry_run": dry_run,
        "admission": admission,
        "gates": results,
    }


def _render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# ARGESIM v11.0 Didactic Quality Gates Report",
        "",
        f"- **Overall Status**: `{report['overall_status']}`",
        "",
        "| Gate | Title | Status | Errors |",
        "|---|---|---|---|",
    ]
    for gid, res in report["gates"].items():
        err_str = "; ".join(res["errors"]) if res["errors"] else "none"
        lines.append(f"| `{gid}` | {res['title']} | **{res['status']}** | {err_str} |")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--state-dir", type=Path, default=None)
    parser.add_argument("--pdf-dir", type=Path, default=None)
    parser.add_argument("--w08-matrix-path", type=Path, default=None)
    parser.add_argument(
        "--render-root", type=Path, default=None,
        help="Required for G-DID-08 release acceptance: reviewed 96-DPI pdftoppm PNGs",
    )
    parser.add_argument(
        "--gate",
        default="all",
        choices=[*ALL_DIDACTIC_GATES, "all"],
        help="Single G-DID-XX gate or 'all'",
    )
    parser.add_argument(
        "--gates",
        nargs="+",
        default=None,
        help="One or more G-DID-XX gates (or 'all') to evaluate",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory for JSON/MD reports when --write-reports is set",
    )
    parser.add_argument(
        "--write-reports",
        action="store_true",
        help="Write JSON and Markdown gate reports to --output-dir",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    sdir = (
        args.state_dir.resolve()
        if args.state_dir
        else (root / common.DIDACTIC_EXCELLENCE_REL)
    )
    if args.gates is not None:
        raw_gates: list[str] = []
        for token in args.gates:
            raw_gates.extend(part.strip() for part in token.split(",") if part.strip())
        if "all" in raw_gates:
            selected = list(ALL_DIDACTIC_GATES)
        else:
            invalid = [g for g in raw_gates if g not in ALL_DIDACTIC_GATES]
            if invalid:
                parser.error(f"Unknown gate(s): {invalid}")
            selected = raw_gates
    else:
        selected = list(ALL_DIDACTIC_GATES) if args.gate == "all" else [args.gate]
    report = evaluate_all_gates(
        root=root,
        state_dir=sdir,
        gates=selected,
        pdf_dir=args.pdf_dir.resolve() if args.pdf_dir else None,
        w08_matrix_path=args.w08_matrix_path.resolve() if args.w08_matrix_path else None,
        render_root=Path(os.path.abspath(args.render_root)) if args.render_root else None,
        dry_run=args.dry_run,
    )

    if args.write_reports and not args.dry_run:
        out_dir = (
            args.output_dir.resolve()
            if args.output_dir
            else (root / common.DIDACTIC_EXCELLENCE_REL / "gates")
        )
        out_dir.mkdir(parents=True, exist_ok=True)
        for gid, gres in report["gates"].items():
            common.write_json_ascii(out_dir / f"{gid}.json", gres)
        common.write_json_ascii(out_dir / "didactic_gates_summary.json", report)
        md_bytes = _render_markdown(report).encode("ascii")
        common.assert_ascii_bytes(md_bytes, "didactic_gates_summary.md")
        (out_dir / "didactic_gates_summary.md").write_bytes(md_bytes)

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    else:
        print(_render_markdown(report))
    return 0 if report["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
