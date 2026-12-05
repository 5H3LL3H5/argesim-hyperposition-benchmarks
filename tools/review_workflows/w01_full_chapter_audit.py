"""W01: Full Chapter Audit (34 chapters, frontmatter, appendices, appE, citations)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import common  # noqa: E402

SECTION_CMD_RE = re.compile(r"\\(?:sub)?section\*?\s*\{")
NEXT_LABEL_RE = re.compile(r"^\s*\\label\{([^}]+)\}")
EX_LABEL_RE = re.compile(r"\\label\{(ex:[^}]+)\}")
APPE_EX_REF_RE = re.compile(r"\\(?:aufgref|ref)\{(ex:[^}]+)\}")
APPE_SOL_LABEL_RE = re.compile(r"\\label\{(sol:[^}]+)\}")
BIB_KEY_RE = re.compile(r"@[A-Za-z]+\s*\{\s*([^,\s]+)\s*,")
CITE_RE = re.compile(r"\\cite(?:\[[^\]]*\])?\{([^}]+)\}")

W01_REVIEWER_ROLES: dict[str, str] = {
    "Reviewer A": "Mathematical Rigor",
    "Reviewer B": "Didactic Excellence",
    "Reviewer C": "Numerical Software Correctness",
    "Reviewer D": "Performance and HPC",
    "Reviewer E": "Scientific Methodology",
    "Reviewer G": "Visual Engineering",
    "Reviewer J": "Literature and Research Integrity",
    "Reviewer K": "Language and Editorial Quality",
}


def _extract_balanced_braces(text: str, open_brace_idx: int) -> tuple[str, int]:
    depth = 0
    pos = open_brace_idx
    n = len(text)
    while pos < n:
        ch = text[pos]
        if ch == "\\" and pos + 1 < n:
            pos += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace_idx + 1 : pos], pos + 1
        pos += 1
    return text[open_brace_idx + 1 :], n


def _extract_sections(tex_text: str, fallback_prefix: str) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    for match in SECTION_CMD_RE.finditer(tex_text):
        open_idx = match.end() - 1
        title, after_idx = _extract_balanced_braces(tex_text, open_idx)
        line_no = tex_text.count("\n", 0, match.start()) + 1
        lbl_match = NEXT_LABEL_RE.match(tex_text[after_idx:])
        label = (
            lbl_match.group(1).strip()
            if lbl_match
            else f"{fallback_prefix}_s{len(sections) + 1}"
        )
        clean_title = re.sub(r"\s+", " ", title.strip())
        sections.append({"section_id": label, "title": clean_title, "line": line_no})
    return sections


def _chapter_reviewer_matrix(chapter_id: str) -> list[str]:
    reviewers = [
        "Reviewer A",
        "Reviewer B",
        "Reviewer C",
        "Reviewer G",
        "Reviewer J",
        "Reviewer K",
    ]
    if chapter_id.startswith(("II.", "III.")):
        reviewers.append("Reviewer D")
    if chapter_id.startswith("III.") or chapter_id in {"I.1", "I.10"}:
        reviewers.append("Reviewer E")
    return reviewers


def check_exercise_alignment(root: Path = REPO_ROOT) -> dict[str, Any]:
    canonical = root / "book" / "canonical"
    chapter_exercises: dict[str, str] = {}
    for tex_path in sorted(canonical.glob("band*/ch*.tex")):
        rel = tex_path.relative_to(root).as_posix()
        text = tex_path.read_text(encoding="utf-8")
        for ex_id in EX_LABEL_RE.findall(text):
            chapter_exercises[ex_id] = rel

    appe_refs: dict[str, str] = {}
    appe_sol_labels: dict[str, str] = {}
    for app_path in sorted((canonical / "appendices").glob("appE*.tex")):
        rel = app_path.relative_to(root).as_posix()
        text = app_path.read_text(encoding="utf-8")
        for ex_id in APPE_EX_REF_RE.findall(text):
            appe_refs[ex_id] = rel
        for sol_id in APPE_SOL_LABEL_RE.findall(text):
            ex_equiv = "ex:" + sol_id.removeprefix("sol:")
            appe_sol_labels[ex_equiv] = rel

    covered_exercises = set(appe_refs) | set(appe_sol_labels)
    missing_in_appe = sorted(set(chapter_exercises) - covered_exercises)
    orphan_in_appe = sorted(covered_exercises - set(chapter_exercises))
    missing_aufgref_macro = sorted(set(chapter_exercises) - set(appe_refs))

    return {
        "total_chapter_exercises": len(chapter_exercises),
        "covered_in_appE": len(covered_exercises & set(chapter_exercises)),
        "explicit_aufgref_or_ref_count": len(appe_refs),
        "explicit_sol_label_count": len(appe_sol_labels),
        "missing_in_appE": missing_in_appe,
        "orphan_in_appE": orphan_in_appe,
        "missing_aufgref_or_ref_tag": missing_aufgref_macro,
        "aligned": not missing_in_appe and not orphan_in_appe,
    }


def check_citation_integrity(root: Path = REPO_ROOT) -> dict[str, Any]:
    canonical = root / "book" / "canonical"
    bib_keys: set[str] = set()
    bib_files: list[str] = []
    for bib_path in sorted(canonical.glob("bib_*.bib")):
        bib_files.append(bib_path.relative_to(root).as_posix())
        text = bib_path.read_text(encoding="utf-8")
        bib_keys.update(BIB_KEY_RE.findall(text))

    cited_keys: dict[str, list[str]] = {}
    for tex_path in sorted(canonical.rglob("*.tex")):
        rel = tex_path.relative_to(root).as_posix()
        text = tex_path.read_text(encoding="utf-8")
        for raw_group in CITE_RE.findall(text):
            for key in raw_group.split(","):
                cleaned = key.strip()
                if cleaned:
                    cited_keys.setdefault(cleaned, []).append(rel)

    missing_keys = sorted(k for k in cited_keys if k not in bib_keys)
    return {
        "bib_files": bib_files,
        "defined_bib_keys": len(bib_keys),
        "cited_keys_count": len(cited_keys),
        "missing_bib_keys": missing_keys,
        "missing_details": {k: cited_keys[k] for k in missing_keys},
        "integrity_ok": len(missing_keys) == 0,
    }


def run_w01(
    *,
    root: Path = REPO_ROOT,
    finding_files: list[Path] | None = None,
    chapter_filter: list[str] | None = None,
    role_filter: list[str] | None = None,
    reviewed_commit: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W01",
            "name": "Full Chapter Audit",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
        }
    chapters = common.discover_canonical_chapters(root)
    fm_app = common.discover_frontmatter_and_appendices(root)
    commit = reviewed_commit or common.git_rev_parse(root, "HEAD") or ("0" * 40)

    selected_chapters = (
        [ch for ch in chapters if ch["chapter_id"] in set(chapter_filter)]
        if chapter_filter
        else chapters
    )
    normalized_roles = {r.strip() for r in role_filter} if role_filter else None

    units: list[dict[str, Any]] = []
    for ch in selected_chapters:
        src = root / ch["source_path"]
        sections = _extract_sections(src.read_text(encoding="utf-8"), ch["chapter_id"])
        reviewers = _chapter_reviewer_matrix(ch["chapter_id"])
        if normalized_roles is not None:
            reviewers = [r for r in reviewers if r in normalized_roles]
        units.append(
            {
                "unit_id": ch["chapter_id"],
                "unit_kind": "chapter",
                "volume": ch["volume"],
                "source_path": ch["source_path"],
                "line_count": ch["line_count"],
                "section_count": len(sections),
                "sections": sections,
                "assigned_reviewers": reviewers,
                "didactic_criteria_count": len(common.DIDACTIC_SUFFICIENCY_CRITERIA),
            }
        )

    if not chapter_filter:
        for idx, fm_path in enumerate(fm_app["frontmatter"], start=1):
            reviewers = ["Reviewer B", "Reviewer I", "Reviewer K"]
            if normalized_roles is not None:
                reviewers = [r for r in reviewers if r in normalized_roles]
            units.append(
                {
                    "unit_id": f"FM-{idx}",
                    "unit_kind": "frontmatter",
                    "volume": Path(fm_path).parent.name,
                    "source_path": fm_path,
                    "line_count": len((root / fm_path).read_text(encoding="utf-8").splitlines()),
                    "assigned_reviewers": reviewers,
                }
            )

        for app_path in fm_app["appendices"]:
            app_id = Path(app_path).stem
            reviewers = [
                "Reviewer A",
                "Reviewer B",
                "Reviewer J",
                "Reviewer K",
            ]
            if normalized_roles is not None:
                reviewers = [r for r in reviewers if r in normalized_roles]
            units.append(
                {
                    "unit_id": app_id,
                    "unit_kind": "appendix",
                    "volume": "appendices",
                    "source_path": app_path,
                    "line_count": len((root / app_path).read_text(encoding="utf-8").splitlines()),
                    "assigned_reviewers": reviewers,
                }
            )

    exercise_alignment = check_exercise_alignment(root)
    citation_integrity = check_citation_integrity(root)

    validated_findings: list[dict[str, Any]] = []
    finding_errors: list[str] = []
    dedup_stats: dict[str, Any] = {
        "input_count": 0,
        "output_count": 0,
        "merged_groups": 0,
        "duplicates_collapsed": 0,
    }
    if finding_files:
        raw_findings: list[dict[str, Any]] = []
        for fpath in finding_files:
            try:
                payload = common.read_json_ascii(fpath)
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                finding_errors.append(f"{fpath}: failed to load ASCII JSON: {exc}")
                continue
            items, errs = common.validate_findings_payload(
                payload, source=fpath.name, allow_empty=False
            )
            finding_errors.extend(errs)
            raw_findings.extend(items)
        validated_findings, dedup_stats = common.deduplicate_findings(raw_findings)

    status = "pass"
    if (
        len(chapters) != 34
        or (chapter_filter and not selected_chapters)
        or not exercise_alignment["aligned"]
        or not citation_integrity["integrity_ok"]
        or finding_errors
    ):
        status = "fail"

    return {
        "workflow": "W01",
        "name": "Full Chapter Audit",
        "status": status,
        "dry_run": dry_run,
        "admission": admission,
        "reviewed_commit": commit,
        "discovery": {
            "chapter_count": len(chapters),
            "frontmatter_count": len(fm_app["frontmatter"]),
            "appendix_count": len(fm_app["appendices"]),
            "total_units": len(units),
        },
        "reviewer_roles": W01_REVIEWER_ROLES,
        "units": units,
        "exercise_alignment": exercise_alignment,
        "citation_integrity": citation_integrity,
        "findings_validation": {
            "error_count": len(finding_errors),
            "errors": finding_errors,
            "dedup_stats": dedup_stats,
            "deduplicated_findings": validated_findings,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--findings",
        type=Path,
        nargs="*",
        default=[],
        help="Optional finding JSON files to validate and deduplicate",
    )
    parser.add_argument(
        "--chapter",
        nargs="*",
        default=None,
        help="Optional chapter IDs to filter (e.g. I.5 II.7)",
    )
    parser.add_argument(
        "--role",
        nargs="*",
        default=None,
        help="Optional reviewer roles to filter (e.g. 'Reviewer A')",
    )
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    report = run_w01(
        root=args.root.resolve(),
        finding_files=list(args.findings),
        chapter_filter=list(args.chapter) if args.chapter else None,
        role_filter=list(args.role) if args.role else None,
        dry_run=args.dry_run,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
