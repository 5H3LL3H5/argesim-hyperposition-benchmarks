"""Deterministically merge grand-revision fragments and validate cross-references."""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import verify_traceability as vt  # noqa: E402

REVISION_DIR = ROOT / "docs" / "quality" / "grand_revision"
COVERAGE_DIR = REVISION_DIR / "coverage"
FINDINGS_DIR = REVISION_DIR / "findings"
TRACEABILITY_DIR = REVISION_DIR / "traceability"
MANIFESTS_DIR = TRACEABILITY_DIR / "manifests"
FIGURES_DIR = ROOT / "book" / "figures"

DIM_COLUMNS = [
    "dim_01_math",
    "dim_02_phys",
    "dim_03_algo",
    "dim_04_sci_rigor",
    "dim_05_completeness",
    "dim_06_clarity",
    "dim_07_didactic_order",
    "dim_08_motivation",
    "dim_09_language",
    "dim_10_notation",
    "dim_11_examples",
    "dim_12_figures",
    "dim_13_crossrefs",
    "dim_14_impl_link",
    "dim_15_repro",
    "dim_16_bachelor_fit",
    "dim_17_reference_fit",
]

COVERAGE_COLUMNS = [
    "unit_id",
    "unit_type",
    "source_path",
    "page_or_section",
    "chapter_or_band",
    "reviewer_pass",
    *DIM_COLUMNS,
    "status",
    "finding_ids",
    "evidence_note",
]

FINDING_COLUMNS = [
    "finding_id",
    "severity",
    "source_origin",
    "legacy_id",
    "location",
    "dimension",
    "description",
    "root_cause",
    "fix_plan",
    "owner_milestone",
    "status",
    "fix_commit",
    "verification_command",
    "verified_by",
]

FIGURE_COLUMNS = [
    "figure_id",
    "generator_script",
    "input_data_paths",
    "traceability_id",
    "band",
    "chapter",
    "print_width_pt",
    "print_height_pt",
    "visual_check_status",
]

VALID_DIM_VALUES = frozenset({"pass", "finding", "na"})
VALID_SEVERITIES = frozenset({"P0", "P1", "P2", "P3"})
VALID_FINDING_STATUSES = frozenset(
    {"open", "in_progress", "fixed", "verified", "blocked"}
)
FINDING_ID_SPLIT_RE = re.compile(r"[\s,;|]+")


def _read_csv_rows(
    path: Path, required_columns: list[str], errors: list[str]
) -> tuple[list[str], list[dict[str, str]]]:
    raw = path.read_bytes()
    if any(b > 0x7F for b in raw):
        errors.append(f"{path}: contains non-ASCII bytes")
        return [], []
    text = raw.decode("ascii")
    reader = csv.DictReader(io.StringIO(text), strict=True)
    fields = list(reader.fieldnames or [])
    missing = [col for col in required_columns if col not in fields]
    if missing:
        errors.append(f"{path}: missing required columns: {missing}")
        return fields, []
    rows: list[dict[str, str]] = []
    for idx, row in enumerate(reader, start=2):
        if None in row or any(v is None for v in row.values()):
            errors.append(f"{path}:{idx}: malformed CSV row (column count mismatch)")
            continue
        rows.append(dict(row))
    return fields, rows


def _render_csv(columns: list[str], rows: list[dict[str, str]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf, fieldnames=columns, extrasaction="ignore", lineterminator="\n"
    )
    writer.writeheader()
    for row in rows:
        writer.writerow({col: row.get(col, "") for col in columns})
    return buf.getvalue()


def _parse_finding_ids(cell: str) -> list[str]:
    stripped = cell.strip()
    if not stripped or stripped.lower() in {"none", "na", "n/a", "-"}:
        return []
    return [tok for tok in FINDING_ID_SPLIT_RE.split(stripped) if tok]


def merge_findings(
    revision_dir: Path, errors: list[str]
) -> tuple[list[dict[str, str]], dict[str, Any], list[Path]]:
    findings_dir = revision_dir / "findings"
    fragments = sorted(findings_dir.glob("*.csv")) if findings_dir.is_dir() else []
    merged: list[dict[str, str]] = []
    seen: dict[str, str] = {}

    for frag in fragments:
        _, rows = _read_csv_rows(frag, FINDING_COLUMNS, errors)
        for idx, row in enumerate(rows, start=2):
            fid = row["finding_id"].strip()
            if not fid:
                errors.append(f"{frag}:{idx}: empty finding_id")
                continue
            if fid in seen:
                errors.append(
                    f"{frag}:{idx}: duplicate finding_id '{fid}' "
                    f"(already defined in {seen[fid]})"
                )
                continue
            seen[fid] = frag.name
            sev = row["severity"].strip()
            if sev not in VALID_SEVERITIES:
                errors.append(
                    f"{frag}:{idx} ({fid}): invalid severity {sev!r} "
                    f"(expected one of {sorted(VALID_SEVERITIES)})"
                )
            status = row["status"].strip()
            if status not in VALID_FINDING_STATUSES:
                errors.append(
                    f"{frag}:{idx} ({fid}): invalid status {status!r} "
                    f"(expected one of {sorted(VALID_FINDING_STATUSES)})"
                )
            merged.append({col: row.get(col, "").strip() for col in FINDING_COLUMNS})

    merged.sort(key=lambda r: r["finding_id"])
    sev_counts = Counter(r["severity"] for r in merged)
    status_counts = Counter(r["status"] for r in merged)
    milestone_counts = Counter(r["owner_milestone"] for r in merged)
    summary = {
        "schema_version": "1.0",
        "fragments": [p.name for p in fragments],
        "total_findings": len(merged),
        "by_severity": {k: sev_counts.get(k, 0) for k in sorted(VALID_SEVERITIES)},
        "by_status": {k: status_counts.get(k, 0) for k in sorted(VALID_FINDING_STATUSES)},
        "by_milestone": dict(sorted(milestone_counts.items())),
        "findings": merged,
    }
    return merged, summary, fragments


def merge_coverage(
    revision_dir: Path,
    known_finding_ids: set[str],
    errors: list[str],
) -> tuple[list[dict[str, str]], dict[str, Any], list[Path]]:
    cov_dir = revision_dir / "coverage"
    fragments: list[Path] = []
    if cov_dir.is_dir():
        candidates: list[Path] = []
        candidates.extend(sorted(cov_dir.glob("baseline_pdf*.csv")))
        for name in ("baseline_sources.csv", "revised_canonical.csv"):
            p = cov_dir / name
            if p.is_file():
                candidates.append(p)
        seen_paths: set[Path] = set()
        for p in candidates:
            if p not in seen_paths:
                seen_paths.add(p)
                fragments.append(p)

    merged: list[dict[str, str]] = []
    seen_units: dict[str, str] = {}
    referenced_findings: set[str] = set()

    for frag in fragments:
        _, rows = _read_csv_rows(frag, COVERAGE_COLUMNS, errors)
        for idx, row in enumerate(rows, start=2):
            uid = row["unit_id"].strip()
            if not uid:
                errors.append(f"{frag}:{idx}: empty unit_id")
                continue
            if uid in seen_units:
                errors.append(
                    f"{frag}:{idx}: duplicate unit_id '{uid}' "
                    f"(already defined in {seen_units[uid]})"
                )
                continue
            seen_units[uid] = frag.name

            has_finding_dim = False
            for dim in DIM_COLUMNS:
                val = row[dim].strip()
                if val not in VALID_DIM_VALUES:
                    errors.append(
                        f"{frag}:{idx} ({uid}): {dim} has invalid value {val!r} "
                        f"(expected pass|finding|na)"
                    )
                elif val == "finding":
                    has_finding_dim = True

            fids = _parse_finding_ids(row["finding_ids"])
            if has_finding_dim and not fids:
                errors.append(
                    f"{frag}:{idx} ({uid}): has 'finding' dimension cell(s) "
                    "but finding_ids is empty"
                )
            for fid in fids:
                if fid not in known_finding_ids:
                    errors.append(
                        f"{frag}:{idx} ({uid}): finding_ids references unknown "
                        f"finding_id '{fid}'"
                    )
                else:
                    referenced_findings.add(fid)

            merged.append({col: row.get(col, "").strip() for col in COVERAGE_COLUMNS})

    merged.sort(key=lambda r: (r["unit_type"], r["unit_id"]))
    by_type = Counter(r["unit_type"] for r in merged)
    by_status = Counter(r["status"] for r in merged)
    dim_counts = {
        dim: {
            val: sum(1 for r in merged if r[dim] == val)
            for val in ("pass", "finding", "na")
        }
        for dim in DIM_COLUMNS
    }
    summary = {
        "schema_version": "1.0",
        "fragments": [p.name for p in fragments],
        "total_units": len(merged),
        "by_unit_type": dict(sorted(by_type.items())),
        "by_status": dict(sorted(by_status.items())),
        "dimension_counts": dim_counts,
        "referenced_finding_count": len(referenced_findings),
        "unreferenced_finding_ids": sorted(known_finding_ids - referenced_findings),
    }
    return merged, summary, fragments


def merge_traceability(
    revision_dir: Path, errors: list[str]
) -> tuple[dict[str, Any], list[Path]]:
    manifests_dir = revision_dir / "traceability" / "manifests"
    fragments = sorted(manifests_dir.glob("*.json")) if manifests_dir.is_dir() else []
    records: list[dict[str, Any]] = []
    if fragments:
        schema_path = revision_dir / "traceability" / "schema.json"
        res = vt.verify_manifests(
            fragments,
            root=ROOT,
            schema_path=schema_path,
            check_files=False,
            allow_empty=True,
        )
        errors.extend(res["errors"])
        for frag in fragments:
            try:
                payload = json.loads(frag.read_text(encoding="ascii"))
                recs, _ = vt.extract_records(payload, frag.name)
                records.extend(recs)
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                pass
    records.sort(key=lambda r: str(r.get("artifact_id", "")))
    by_type = Counter(str(r.get("artifact_type", "")) for r in records)
    index = {
        "schema_version": "1.0",
        "fragments": [p.name for p in fragments],
        "total_records": len(records),
        "by_artifact_type": dict(sorted(by_type.items())),
        "records": records,
    }
    return index, fragments


def merge_figures(
    figures_dir: Path, errors: list[str]
) -> tuple[list[dict[str, str]], list[Path]]:
    fragments = (
        sorted(figures_dir.glob("figure_registry_band*.csv"))
        if figures_dir.is_dir()
        else []
    )
    merged: list[dict[str, str]] = []
    seen_ids: dict[str, str] = {}
    for frag in fragments:
        _, rows = _read_csv_rows(frag, FIGURE_COLUMNS, errors)
        for idx, row in enumerate(rows, start=2):
            fig_id = row["figure_id"].strip()
            if not fig_id:
                errors.append(f"{frag}:{idx}: empty figure_id")
                continue
            if fig_id in seen_ids:
                errors.append(
                    f"{frag}:{idx}: duplicate figure_id '{fig_id}' "
                    f"(already in {seen_ids[fig_id]})"
                )
                continue
            seen_ids[fig_id] = frag.name
            merged.append({col: row.get(col, "").strip() for col in FIGURE_COLUMNS})
    merged.sort(key=lambda r: (r["band"], r["chapter"], r["figure_id"]))
    return merged, fragments


def _check_synced_text(
    target: Path,
    expected: str,
    require_synced: bool,
    errors: list[str],
) -> None:
    if not target.is_file():
        if require_synced:
            errors.append(f"Missing merged output: {target}")
        return
    if target.read_text(encoding="ascii", errors="replace") != expected:
        errors.append(
            f"Stale merged output {target}; re-run scripts/merge_revision_state.py"
        )


def run_merge(
    *,
    revision_dir: Path = REVISION_DIR,
    figures_dir: Path = FIGURES_DIR,
    check_only: bool = False,
    require_synced: bool = False,
) -> dict[str, Any]:
    errors: list[str] = []

    findings_rows, findings_summary, finding_frags = merge_findings(revision_dir, errors)
    known_fids = {r["finding_id"] for r in findings_rows}
    cov_rows, cov_summary, cov_frags = merge_coverage(
        revision_dir, known_fids, errors
    )
    trace_index, trace_frags = merge_traceability(revision_dir, errors)
    fig_rows, fig_frags = merge_figures(figures_dir, errors)

    outputs: list[tuple[Path, str, bool]] = []
    if finding_frags:
        outputs.append(
            (
                revision_dir / "findings_db.csv",
                _render_csv(FINDING_COLUMNS, findings_rows),
                True,
            )
        )
        outputs.append(
            (
                revision_dir / "findings_db.json",
                json.dumps(findings_summary, indent=2) + "\n",
                True,
            )
        )
    if cov_frags:
        outputs.append(
            (
                revision_dir / "coverage_matrix.csv",
                _render_csv(COVERAGE_COLUMNS, cov_rows),
                True,
            )
        )
        outputs.append(
            (
                revision_dir / "coverage_summary.json",
                json.dumps(cov_summary, indent=2) + "\n",
                True,
            )
        )
    if trace_frags:
        outputs.append(
            (
                revision_dir / "traceability" / "manifest_index.json",
                json.dumps(trace_index, indent=2) + "\n",
                True,
            )
        )
    if fig_frags:
        outputs.append(
            (
                figures_dir / "figure_registry.csv",
                _render_csv(FIGURE_COLUMNS, fig_rows),
                True,
            )
        )

    if check_only:
        for path, expected, _ in outputs:
            _check_synced_text(path, expected, require_synced, errors)
    elif not errors:
        for path, content, _ in outputs:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="ascii")

    return {
        "status": "pass" if not errors else "fail",
        "mode": "check" if check_only else "merge",
        "fragments": {
            "findings": len(finding_frags),
            "coverage": len(cov_frags),
            "traceability": len(trace_frags),
            "figures": len(fig_frags),
        },
        "counts": {
            "findings": len(findings_rows),
            "coverage_units": len(cov_rows),
            "traceability_records": len(trace_index["records"]),
            "figures": len(fig_rows),
        },
        "outputs_count": len(outputs),
        "error_count": len(errors),
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="validate fragments and cross-references without modifying files",
    )
    parser.add_argument(
        "--require-synced",
        action="store_true",
        help="in --check mode, fail if merged output files are missing or stale",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON report")
    args = parser.parse_args(argv)

    report = run_merge(
        check_only=args.check,
        require_synced=args.require_synced,
    )
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        frags = report["fragments"]
        if report["error_count"] == 0:
            print(
                f"Revision state {report['mode']} PASS: "
                f"findings={frags['findings']} coverage={frags['coverage']} "
                f"traceability={frags['traceability']} figures={frags['figures']}"
            )
        else:
            print(
                f"Revision state {report['mode']} FAIL "
                f"({report['error_count']} error(s)):",
                file=sys.stderr,
            )
            for err in report["errors"]:
                print(f"  - {err}", file=sys.stderr)
    return 0 if report["error_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
