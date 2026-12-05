"""W05: Figure Audit across book/figures/** and all 114 legacy SVGs (DID-001)."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import common  # noqa: E402


_LABEL_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:eq|fig|subsubsec|subsec|sec|ch|app|alg|tab|def|satz|bsp|aufg|bm):[A-Za-z0-9_.-]+"
)


def _extract_bookfigure_labels(tex_text: str) -> set[str]:
    labels: set[str] = set()
    idx = 0
    marker = "\\bookfigure"
    length = len(tex_text)
    while True:
        pos = tex_text.find(marker, idx)
        if pos == -1:
            break
        cur = pos + len(marker)
        while cur < length and tex_text[cur].isspace():
            cur += 1
        if cur < length and tex_text[cur] == "[":
            end_opt = tex_text.find("]", cur)
            if end_opt != -1:
                cur = end_opt + 1
        args: list[str] = []
        for _ in range(3):
            while cur < length and tex_text[cur].isspace():
                cur += 1
            if cur >= length or tex_text[cur] != "{":
                break
            depth = 0
            start = cur + 1
            while cur < length:
                ch = tex_text[cur]
                if ch == "\\":
                    cur += 2
                    continue
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        args.append(tex_text[start:cur])
                        cur += 1
                        break
                cur += 1
        if len(args) == 3:
            lbl = args[2].strip()
            if lbl:
                labels.add(lbl)
        idx = cur
    return labels


def collect_canonical_labels(root: Path = REPO_ROOT) -> set[str]:
    canonical_dir = root / "book" / "canonical"
    if not canonical_dir.is_dir():
        return set()
    labels: set[str] = set()
    for tex_path in sorted(canonical_dir.rglob("*.tex")):
        text = tex_path.read_text(encoding="ascii")
        labels.update(re.findall(r"\\label\{([^}]+)\}", text))
        labels.update(_extract_bookfigure_labels(text))
    return labels


def validate_registry_label_targets(
    records: list[dict[str, Any]], labels: set[str]
) -> list[str]:
    errors: list[str] = []
    for rec in records:
        fig_id = str(rec.get("figure_id", "<unknown>"))
        for field in ("related_equation", "book_location"):
            value = str(rec.get(field, ""))
            for token in _LABEL_TOKEN_RE.findall(value):
                if token not in labels:
                    errors.append(
                        f"{fig_id}.{field}: unresolved canonical label {token!r}"
                    )
    return errors


def discover_book_figures(root: Path = REPO_ROOT) -> list[str]:
    fig_dir = root / "book" / "figures"
    if not fig_dir.is_dir():
        return []
    return sorted(
        p.relative_to(root).as_posix()
        for p in fig_dir.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    )


def discover_legacy_svgs(root: Path = REPO_ROOT) -> list[str]:
    lehrbuch_dir = root / "docs" / "lehrbuch"
    if not lehrbuch_dir.is_dir():
        return []
    return sorted(
        p.relative_to(root).as_posix() for p in lehrbuch_dir.rglob("*.svg") if p.is_file()
    )


def _load_v10_figure_registry(root: Path) -> list[dict[str, str]]:
    reg_path = root / "book" / "figures" / "figure_registry.csv"
    if not reg_path.is_file():
        return []
    with reg_path.open("r", encoding="ascii", newline="") as handle:
        return list(csv.DictReader(handle))


def _load_migration_legacy_figures(root: Path) -> set[str]:
    mig_path = root / common.GRAND_REVISION_REL / "migration_matrix.csv"
    if not mig_path.is_file():
        return set()
    mapped_names: set[str] = set()
    svg_re = re.compile(r"([^\s]+\.svg)")
    with mig_path.open("r", encoding="ascii", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("legacy_kind") in {"figure", "legacy_svg_standalone"}:
                path_or_sec = row.get("legacy_path_or_section", "").strip()
                match = svg_re.search(path_or_sec)
                if match:
                    rel_svg = match.group(1)
                    mapped_names.add(rel_svg)
                    mapped_names.add(Path(rel_svg).name)
    return mapped_names


def _load_traceability_figure_ids(root: Path) -> set[str]:
    idx_path = (
        root / common.GRAND_REVISION_REL / "traceability" / "manifest_index.json"
    )
    if not idx_path.is_file():
        return set()
    try:
        data = common.read_json_ascii(idx_path)
    except (OSError, ValueError, json.JSONDecodeError):
        return set()
    ids: set[str] = set()
    for rec in data.get("records", []):
        if isinstance(rec, dict) and rec.get("artifact_type") == "figure":
            if rec.get("artifact_id"):
                ids.add(str(rec["artifact_id"]))
            if rec.get("figure_id"):
                ids.add(str(rec["figure_id"]))
    return ids


def run_w05(
    *,
    root: Path = REPO_ROOT,
    v11_registry_path: Path | None = None,
    require_v11_registry: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W05",
            "name": "Figure Audit & DID-001 Legacy SVG Analysis",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
            "legacy_svgs_count": 0,
            "v11_registry": {"valid_count": 0, "error_count": 1, "errors": [admission["reason"]]},
            "did001_audit": {"missing_traceability": []},
        }
    book_files = discover_book_figures(root)
    legacy_svgs = discover_legacy_svgs(root)
    v10_rows = _load_v10_figure_registry(root)
    migrated_names = _load_migration_legacy_figures(root)
    trace_fig_ids = _load_traceability_figure_ids(root)

    unmapped_legacy_svgs = [
        svg
        for svg in legacy_svgs
        if svg not in migrated_names and Path(svg).name not in migrated_names
    ]

    missing_traceability = [
        row["figure_id"]
        for row in v10_rows
        if row.get("traceability_id") not in trace_fig_ids
        and row.get("figure_id") not in trace_fig_ids
    ]

    reg_path = v11_registry_path or (
        root / common.DIDACTIC_EXCELLENCE_REL / "figure_audit" / "figure_registry_v11.json"
    )
    v11_valid: list[dict[str, Any]] = []
    v11_errors: list[str] = []
    if reg_path.is_file():
        try:
            payload = common.read_json_ascii(reg_path)
            v11_valid, v11_errors = common.validate_figure_registry(
                payload, source=reg_path.name
            )
            if v11_valid and (root / "book" / "canonical").is_dir():
                canonical_labels = collect_canonical_labels(root)
                v11_errors.extend(
                    validate_registry_label_targets(v11_valid, canonical_labels)
                )
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            v11_errors.append(f"{reg_path}: {exc}")
    elif require_v11_registry:
        v11_errors.append(f"Missing 12-field v11 figure registry: {reg_path}")

    did001_gaps = {
        "legacy_svg_total": len(legacy_svgs),
        "v10_consolidated_figures": len(v10_rows),
        "unmapped_legacy_svgs_count": len(unmapped_legacy_svgs),
        "unmapped_legacy_svgs": unmapped_legacy_svgs,
        "missing_traceability": missing_traceability,
    }

    has_blockers = bool(v11_errors or missing_traceability)
    status = "fail" if has_blockers else ("gap_detected" if unmapped_legacy_svgs else "pass")
    return {
        "workflow": "W05",
        "name": "Figure Audit & DID-001 Legacy SVG Analysis",
        "status": status,
        "dry_run": dry_run,
        "admission": admission,
        "book_figures_files_count": len(book_files),
        "legacy_svgs_count": len(legacy_svgs),
        "legacy_svgs": legacy_svgs,
        "v10_registry_count": len(v10_rows),
        "v11_registry": {
            "path": reg_path.as_posix(),
            "present": reg_path.is_file(),
            "valid_count": len(v11_valid),
            "error_count": len(v11_errors),
            "errors": v11_errors,
        },
        "did001_audit": did001_gaps,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--v11-registry", type=Path, default=None)
    parser.add_argument("--require-v11-registry", action="store_true")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    report = run_w05(
        root=args.root.resolve(),
        v11_registry_path=args.v11_registry.resolve() if args.v11_registry else None,
        require_v11_registry=args.require_v11_registry,
        dry_run=args.dry_run,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["status"] in {"pass", "gap_detected"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
