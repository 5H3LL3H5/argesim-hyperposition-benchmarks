"""W02: Leitbeispiel Continuity Audit across Band I, II, and III chapter prose."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import common  # noqa: E402

LEITBEISPIEL_PROFILES: dict[str, dict[str, Any]] = {
    "LB-01": {
        "title": "Feder-Masse-Daempfer",
        "keywords": ("Feder-Masse", "Federwagen", "harmonisch", "Daempfer", "Oszillator"),
        "expected_chapters": {
            "band1": ["I.1", "I.2", "I.4", "I.5", "I.6"],
            "band2": ["II.1", "II.2"],
            "band3": ["III.1", "III.2"],
        },
    },
    "LB-02": {
        "title": "Elektrischer Schwingkreis (RC/RLC/C21)",
        "keywords": ("Schwingkreis", "RC-Glied", "RLC", "Diode", "Kirchhoff", "C21"),
        "expected_chapters": {
            "band1": ["I.2", "I.7", "I.8", "I.9"],
            "band2": ["II.3", "II.4", "II.5", "II.7", "II.8"],
            "band3": ["III.3"],
        },
    },
    "LB-03": {
        "title": "Chemische Reaktionssysteme (C01)",
        "keywords": ("Lithium", "Cluster", "C01", "Reaktionskinetik", "Stoechiometrie"),
        "expected_chapters": {
            "band1": ["I.1", "I.2", "I.7"],
            "band2": ["II.3", "II.8"],
            "band3": ["III.2"],
        },
    },
    "LB-04": {
        "title": "Mechanisches / Stiftpendel (C07, C21)",
        "keywords": ("Pendel", "Stiftpendel", "C07", "Lagrange", "RATTLE"),
        "expected_chapters": {
            "band1": ["I.1", "I.4", "I.8", "I.9"],
            "band2": ["II.4", "II.5"],
            "band3": ["III.2"],
        },
    },
    "LB-05": {
        "title": "Kran mit pendelnder Last (C13)",
        "keywords": (
            "LB-05",
            "Kran",
            "C13",
            "Laufkatze",
            "pendelnder Last",
            "c13_crane",
        ),
        "expected_chapters": {
            "band1": ["I.2", "I.4", "I.8", "I.9"],
            "band2": ["II.1", "II.4", "II.5", "II.7"],
            "band3": ["III.10", "III.11", "III.12"],
        },
    },
    "LB-06": {
        "title": "Stoss- und Kontaktprobleme (C12, C21)",
        "keywords": ("C12", "Stoss", "Kontakt", "Saltation", "Zeno", "Brent"),
        "expected_chapters": {
            "band1": ["I.3", "I.9"],
            "band2": ["II.5", "II.9"],
            "band3": ["III.2", "III.3"],
        },
    },
    "LB-07": {
        "title": "Waermeleitung und Diffusion (C19R)",
        "keywords": ("Waermeleitung", "Diffusion", "C19R", "Linienmethode", "Abkuehl"),
        "expected_chapters": {
            "band1": ["I.1", "I.2", "I.10"],
            "band2": ["II.10", "II.11"],
            "band3": ["III.4", "III.6"],
        },
    },
    "LB-08": {
        "title": "Kavitaetsstroemung (CP2)",
        "keywords": ("Kavitaet", "CP2", "D2Q9", "LBM", "Ghia"),
        "expected_chapters": {
            "band1": ["I.1", "I.10"],
            "band2": ["II.11", "II.12"],
            "band3": ["III.5", "III.8"],
        },
    },
    "LB-09": {
        "title": "ARGESIM-Benchmarkfamilie (C01-C22, CP1-CP2)",
        "keywords": ("ARGESIM", "C01", "C13", "CP2", "Benchmark"),
        "expected_chapters": {
            "band1": ["I.1", "I.2", "I.10"],
            "band2": ["II.1", "II.12"],
            "band3": ["III.1", "III.2", "III.3", "III.12"],
        },
    },
}


def _compile_keyword_pattern(keywords: tuple[str, ...]) -> re.Pattern[str]:
    escaped = [re.escape(k) for k in keywords]
    # Handle ASCII umlaut expansions inside TeX sources (e.g. Waerme -> W\"arme).
    expanded: list[str] = []
    for pat in escaped:
        p = (
            pat.replace("ae", r"(?:ae|\\\"a)")
            .replace("oe", r"(?:oe|\\\"o)")
            .replace("ue", r"(?:ue|\\\"u)")
        )
        expanded.append(p)
    return re.compile("|".join(expanded), re.IGNORECASE)


def _scan_tex_mentions(tex_path: Path, pattern: re.Pattern[str]) -> dict[str, Any]:
    raw = tex_path.read_bytes()
    lines = raw.decode("utf-8").splitlines()
    hit_lines: list[int] = []
    for idx, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        if stripped.startswith("%"):
            continue
        if pattern.search(line):
            hit_lines.append(idx)
    return {
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "mention_count": len(hit_lines),
        "sample_lines": hit_lines[:10],
        # Reject single-line passing mentions as insufficient prose coverage.
        "substantive_prose": len(hit_lines) >= 3,
    }


def _discover_specs(
    root: Path, specs_dir: Path | None
) -> tuple[dict[str, str], list[str]]:
    target_dir = specs_dir or (
        root / common.DIDACTIC_EXCELLENCE_REL / "leitbeispiele"
    )
    loaded: dict[str, str] = {}
    errors: list[str] = []
    if target_dir.is_dir():
        for json_path in sorted(target_dir.glob("LB-*.json")):
            try:
                raw = json_path.read_bytes()
                spec = json.loads(common.assert_ascii_bytes(raw, str(json_path)))
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                errors.append(f"{json_path}: {exc}")
                continue
            errs = common.validate_leitbeispiel_spec(spec, source=json_path.name)
            errors.extend(errs)
            if not errs:
                lb_id = spec["example_id"]
                if lb_id != json_path.stem or lb_id in loaded:
                    errors.append(f"{json_path}: inconsistent or duplicate example_id {lb_id}")
                else:
                    loaded[lb_id] = hashlib.sha256(raw).hexdigest()
    return loaded, errors


def candidate_source_digests(
    root: Path, candidate_sha: str, source_paths: list[str],
) -> dict[str, str]:
    digests = {}
    for path in source_paths:
        try:
            result = subprocess.run(
                ["git", "cat-file", "blob", f"{candidate_sha}:{path}"],
                cwd=root, capture_output=True, check=False,
            )
        except OSError:
            break
        if result.returncode == 0:
            digests[path] = hashlib.sha256(result.stdout).hexdigest()
    return digests


def run_w02(
    *,
    root: Path = REPO_ROOT,
    specs_dir: Path | None = None,
    require_specs: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W02",
            "name": "Leitbeispiel Continuity",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
            "spec_errors": [admission["reason"]],
            "complete_threads": 0,
            "specs_loaded": [],
        }
    chapters = common.discover_canonical_chapters(root)
    chapters_by_id = {ch["chapter_id"]: ch for ch in chapters}
    fm_app = common.discover_frontmatter_and_appendices(root)

    loaded_specs, spec_errors = _discover_specs(root, specs_dir)
    missing = sorted(set(common.LEITBEISPIEL_IDS) - set(loaded_specs))
    if require_specs and missing:
        spec_errors.append(f"Missing canonical 15-field specs for: {missing}")

    continuity_matrix: dict[str, Any] = {}
    gap_findings: list[dict[str, Any]] = []
    commit = common.git_rev_parse(root, "HEAD")
    if not commit:
        spec_errors.append("Cannot resolve candidate HEAD commit")
    source_digests: dict[str, str] = {}

    for lb_id in common.LEITBEISPIEL_IDS:
        profile = LEITBEISPIEL_PROFILES[lb_id]
        pattern = _compile_keyword_pattern(tuple(profile["keywords"]))

        # Inspect frontmatter separately so frontmatter-only mentions never count.
        frontmatter_hits: dict[str, int] = {}
        for fm_rel in fm_app["frontmatter"]:
            fm_scan = _scan_tex_mentions(root / fm_rel, pattern)
            source_digests[fm_rel] = fm_scan["source_sha256"]
            if fm_scan["mention_count"] > 0:
                frontmatter_hits[fm_rel] = fm_scan["mention_count"]

        band_results: dict[str, Any] = {}
        missing_or_weak: list[str] = []
        for band_name, expected_cids in profile["expected_chapters"].items():
            chap_details: dict[str, Any] = {}
            for cid in expected_cids:
                ch_info = chapters_by_id.get(cid)
                if not ch_info:
                    chap_details[cid] = {
                        "present_in_prose": False,
                        "substantive_prose": False,
                        "mention_count": 0,
                        "error": "chapter file missing",
                    }
                    missing_or_weak.append(cid)
                    continue
                scan = _scan_tex_mentions(root / ch_info["source_path"], pattern)
                source_digests[ch_info["source_path"]] = scan["source_sha256"]
                chap_details[cid] = {
                    "source_path": ch_info["source_path"],
                    "present_in_prose": scan["mention_count"] > 0,
                    "substantive_prose": scan["substantive_prose"],
                    "mention_count": scan["mention_count"],
                    "sample_lines": scan["sample_lines"],
                }
                if not scan["substantive_prose"]:
                    missing_or_weak.append(cid)
            band_results[band_name] = chap_details

        all_bands_substantive = len(missing_or_weak) == 0
        continuity_matrix[lb_id] = {
            "title": profile["title"],
            "has_15_field_spec": lb_id in loaded_specs,
            "frontmatter_mentions": frontmatter_hits,
            "prose_continuity_by_band": band_results,
            "missing_or_weak_chapters": missing_or_weak,
            "continuity_complete": all_bands_substantive,
        }

        for cid in missing_or_weak:
            ch_info = chapters_by_id.get(cid, {})
            src_path = ch_info.get("source_path", "book/canonical")
            gap_findings.append(
                {
                    "finding_id": f"W02-{lb_id}-{cid.replace('.', '_')}",
                    "reviewer_id": "Reviewer I",
                    "reviewer_role": "Leitbeispiel Continuity",
                    "reviewer_model": "workflow_structural_probe",
                    "reviewed_commit": commit,
                    "volume": ch_info.get("volume", "unknown"),
                    "chapter_id": cid,
                    "section_id": f"{cid}_leitbeispiel_{lb_id}",
                    "pdf_page": None,
                    "source_path": src_path,
                    "source_line_start": 1,
                    "source_line_end": max(1, int(ch_info.get("line_count", 1))),
                    "category": "leitbeispiel_continuity",
                    "severity": "P1",
                    "problem": (
                        f"{lb_id} ({profile['title']}) lacks substantive prose "
                        f"coverage in chapter {cid}."
                    ),
                    "evidence": (
                        f"Prose scan of {src_path} found insufficient substantive "
                        f"occurrences for {lb_id} (frontmatter mentions alone rejected)."
                    ),
                    "impact_on_learning": (
                        "Students lose cross-volume modeling-to-solver continuity."
                    ),
                    "proposed_correction": (
                        f"Author substantive {lb_id} derivation/solver/example prose in {cid}."
                    ),
                    "acceptance_criteria": (
                        f"Reviewer I verifies substantive {lb_id} prose across Band I-III."
                    ),
                    "verification_method": "python3 tools/review_workflows/w02_leitbeispiel_continuity.py --json",
                    "status": "discovered",
                    "fixing_commit": "",
                    "verification_commit": "",
                }
            )

    if commit:
        candidate_digests = candidate_source_digests(root, commit, sorted(source_digests))
        for path, digest in source_digests.items():
            if candidate_digests.get(path) != digest:
                spec_errors.append(f"{path}: scanned prose differs from candidate Git tree")

    complete_count = sum(
        1 for entry in continuity_matrix.values() if entry["continuity_complete"]
    )
    status = "fail" if spec_errors else ("pass" if complete_count == len(common.LEITBEISPIEL_IDS) else "gap_detected")
    return {
        "workflow": "W02",
        "name": "Leitbeispiel Continuity",
        "status": status,
        "dry_run": dry_run,
        "admission": admission,
        "reviewed_commit": commit,
        "candidate_sha": commit,
        "source_sha256": source_digests,
        "spec_sha256": loaded_specs,
        "specs_loaded": sorted(loaded_specs),
        "spec_errors": spec_errors,
        "complete_threads": complete_count,
        "total_threads": len(common.LEITBEISPIEL_IDS),
        "continuity_matrix": continuity_matrix,
        "gap_findings": gap_findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--specs-dir", type=Path, default=None)
    parser.add_argument("--require-specs", action="store_true")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    report = run_w02(
        root=args.root.resolve(),
        specs_dir=args.specs_dir.resolve() if args.specs_dir else None,
        require_specs=args.require_specs,
        dry_run=args.dry_run,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
