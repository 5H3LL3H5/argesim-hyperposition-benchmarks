"""W09: Incremental Commit-Diff Impact Analyzer via didactic_graph.json."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import common  # noqa: E402


def _load_didactic_graph(root: Path) -> dict[str, Any]:
    graph_path = root / common.GRAND_REVISION_REL / "didactic_graph.json"
    if not graph_path.is_file():
        return {"chapters": []}
    return common.read_json_ascii(graph_path)


def _load_figure_registry(root: Path) -> list[dict[str, str]]:
    reg_path = root / "book" / "figures" / "figure_registry.csv"
    if not reg_path.is_file():
        return []
    with reg_path.open("r", encoding="ascii", newline="") as handle:
        return list(csv.DictReader(handle))


def run_w09(
    *,
    root: Path = REPO_ROOT,
    base_ref: str = "HEAD~1",
    head_ref: str = "HEAD",
    findings_path: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W09",
            "name": "Incremental Commit-Diff Review",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
            "base_ref": base_ref,
            "head_ref": head_ref,
        }
    base_sha = common.git_rev_parse(root, base_ref) or base_ref
    head_sha = common.git_rev_parse(root, head_ref) or head_ref
    changed_entries = common.git_diff_name_status(root, base_ref, head_ref)
    changed_paths = [e["path"] for e in changed_entries]

    graph = _load_didactic_graph(root)
    chapters = graph.get("chapters", [])
    by_cid = {ch["chapter_id"]: ch for ch in chapters if isinstance(ch, dict)}
    by_file = {ch["canonical_file"]: ch["chapter_id"] for ch in chapters if isinstance(ch, dict)}
    fig_rows = _load_figure_registry(root)

    directly_impacted_chapters: set[str] = set()
    downstream_chapters: set[str] = set()
    impacted_figures: set[str] = set()
    impacted_solvers: set[str] = set()
    impacted_labs: set[str] = set()
    impacted_appendices: set[str] = set()

    for path in changed_paths:
        if path in by_file:
            directly_impacted_chapters.add(by_file[path])
        if path.startswith("book/canonical/appendices/"):
            impacted_appendices.add(path)
        if path.startswith("book/figures/"):
            for row in fig_rows:
                fid = row.get("figure_id", "")
                gen = row.get("generator_script", "")
                if fid and (fid in path or gen == path):
                    impacted_figures.add(fid)
                    if row.get("chapter"):
                        directly_impacted_chapters.add(row["chapter"])
        if path.startswith("argesim_benchmarks/solvers/"):
            impacted_solvers.add(path)
        if path.startswith("labs/"):
            parts = Path(path).parts
            if len(parts) >= 2:
                impacted_labs.add(f"labs/{parts[1]}")

    for row in fig_rows:
        inputs = [p.strip() for p in row.get("input_data_paths", "").split(";") if p.strip()]
        if any(inp in changed_paths for inp in inputs):
            if row.get("figure_id"):
                impacted_figures.add(row["figure_id"])
            if row.get("chapter"):
                directly_impacted_chapters.add(row["chapter"])

    for cid in sorted(directly_impacted_chapters):
        ch = by_cid.get(cid, {})
        for lab in ch.get("linked_labs", []):
            impacted_labs.add(str(lab))
        for nxt in ch.get("unlocks", []):
            if nxt not in directly_impacted_chapters:
                downstream_chapters.add(str(nxt))

    regression_candidates: list[str] = []
    fdb_path = findings_path or (
        root / common.DIDACTIC_EXCELLENCE_REL / "findings" / "findings_db_v11.json"
    )
    if fdb_path.is_file():
        try:
            payload = common.read_json_ascii(fdb_path)
            for item in payload.get("findings", []):
                if not isinstance(item, dict):
                    continue
                if item.get("status") == "verified" and (
                    item.get("source_path") in changed_paths
                    or item.get("chapter_id") in directly_impacted_chapters
                ):
                    regression_candidates.append(str(item.get("finding_id")))
        except (OSError, ValueError, json.JSONDecodeError):
            pass

    return {
        "workflow": "W09",
        "name": "Incremental Commit-Diff Review",
        "status": "pass",
        "dry_run": dry_run,
        "admission": admission,
        "base_ref": base_ref,
        "head_ref": head_ref,
        "base_commit": base_sha,
        "head_commit": head_sha,
        "changed_files_count": len(changed_entries),
        "changed_files": changed_entries,
        "impact": {
            "directly_impacted_chapters": sorted(directly_impacted_chapters),
            "downstream_unlocked_chapters": sorted(downstream_chapters),
            "impacted_appendices": sorted(impacted_appendices),
            "impacted_figures": sorted(impacted_figures),
            "impacted_solvers": sorted(impacted_solvers),
            "impacted_labs": sorted(impacted_labs),
        },
        "verified_findings_requiring_regression_recheck": sorted(regression_candidates),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--base", default="HEAD~1")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--findings", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    report = run_w09(
        root=args.root.resolve(),
        base_ref=args.base,
        head_ref=args.head,
        findings_path=args.findings.resolve() if args.findings else None,
        dry_run=args.dry_run,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
