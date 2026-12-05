"""W04: Blind Algorithm Reconstruction Packager & Isolated Test Runner."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import common, resource_controller  # noqa: E402

ALGO_BLOCK_RE = re.compile(
    r"(\\begin\{algorithmus\}(?:\[[^\]]*\])?.*?\\end\{algorithmus\})",
    re.DOTALL,
)
DEF_BLOCK_RE = re.compile(
    r"(\\begin\{definitionbox\}(?:\[[^\]]*\])?.*?\\end\{definitionbox\})",
    re.DOTALL,
)
SATZ_BLOCK_RE = re.compile(
    r"(\\begin\{satzbox\}(?:\[[^\]]*\])?.*?\\end\{satzbox\})",
    re.DOTALL,
)

FORBIDDEN_BLIND_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"argesim_benchmarks[/\\.]solvers", re.IGNORECASE),
    re.compile(r"labs[/\\][^/\s]+[/\\]impl\.(?:py|cpp|hpp|h)", re.IGNORECASE),
    re.compile(r"from\s+argesim_benchmarks\.solvers\b"),
    re.compile(r"import\s+argesim_benchmarks\.solvers\b"),
)


def _sanitize_text_for_blind_bundle(text: str) -> str:
    """Strip any solver-code or lab-impl path hints from extracted textbook blocks."""
    cleaned = text
    for pat in FORBIDDEN_BLIND_PATTERNS:
        cleaned = pat.sub("[REDACTED_IMPLEMENTATION_REF]", cleaned)
    return cleaned


def extract_blind_algorithm_bundle(
    chapter_path: Path,
    *,
    output_dir: Path,
    algo_id: str | None = None,
    root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Extract ONLY textbook algorithm descriptions & prerequisites into output_dir."""
    rel = (
        chapter_path.relative_to(root).as_posix()
        if chapter_path.is_relative_to(root)
        else chapter_path.as_posix()
    )
    if "argesim_benchmarks/solvers" in rel or re.search(r"labs/.+/impl\.", rel):
        raise ValueError(f"Refusing to extract blind bundle from implementation path: {rel}")

    raw_text = chapter_path.read_text(encoding="utf-8")
    algo_blocks = [
        _sanitize_text_for_blind_bundle(blk) for blk in ALGO_BLOCK_RE.findall(raw_text)
    ]
    def_blocks = [
        _sanitize_text_for_blind_bundle(blk) for blk in DEF_BLOCK_RE.findall(raw_text)
    ]
    satz_blocks = [
        _sanitize_text_for_blind_bundle(blk) for blk in SATZ_BLOCK_RE.findall(raw_text)
    ]

    bundle_id = algo_id or chapter_path.stem
    bundle_dir = output_dir / bundle_id
    bundle_dir.mkdir(parents=True, exist_ok=True)

    spec_lines = [
        f"# Blind Algorithm Specification: {bundle_id}",
        f"Source Chapter: {rel}",
        "Blind textbook-only specification (external reference implementations withheld).",
        "",
    ]
    for idx, blk in enumerate(algo_blocks, start=1):
        spec_lines.extend([f"## Algorithm Block {idx}", "```latex", blk, "```", ""])
    if not algo_blocks:
        spec_lines.append("NO \\begin{algorithmus} BLOCK FOUND IN CHAPTER.")

    prereq_lines = [f"# Mathematical Prerequisites: {bundle_id}", ""]
    for idx, blk in enumerate(def_blocks + satz_blocks, start=1):
        prereq_lines.extend([f"## Prerequisite Block {idx}", "```latex", blk, "```", ""])

    spec_path = bundle_dir / "algorithm_spec.md"
    prereq_path = bundle_dir / "prerequisites.md"
    manifest_path = bundle_dir / "bundle_manifest.json"

    spec_bytes = ("\n".join(spec_lines) + "\n").encode("ascii")
    prereq_bytes = ("\n".join(prereq_lines) + "\n").encode("ascii")
    common.assert_ascii_bytes(spec_bytes, "algorithm_spec.md")
    common.assert_ascii_bytes(prereq_bytes, "prerequisites.md")
    spec_path.write_bytes(spec_bytes)
    prereq_path.write_bytes(prereq_bytes)

    manifest = {
        "bundle_id": bundle_id,
        "source_chapter": rel,
        "algorithm_blocks_count": len(algo_blocks),
        "prerequisite_blocks_count": len(def_blocks) + len(satz_blocks),
        "isolation_mode": "textbook_only_blind_bundle",
        "files": ["algorithm_spec.md", "prerequisites.md"],
    }
    common.write_json_ascii(manifest_path, manifest)

    leaks = verify_blind_bundle_isolation(bundle_dir)
    if leaks:
        raise RuntimeError(f"Blind bundle isolation violation: {leaks}")
    return {
        "bundle_id": bundle_id,
        "bundle_dir": bundle_dir.as_posix(),
        "manifest": manifest,
        "isolation_clean": True,
    }


def verify_blind_bundle_isolation(bundle_dir: Path) -> list[str]:
    """Ensure NO solver implementation path or source file leaked into bundle_dir."""
    violations: list[str] = []
    for path in sorted(bundle_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(bundle_dir).as_posix()
        if "solvers" in path.parts or path.name.startswith("impl."):
            violations.append(f"Forbidden implementation file in bundle: {rel}")
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        for pat in FORBIDDEN_BLIND_PATTERNS:
            if pat.search(content):
                violations.append(
                    f"Forbidden solver/impl reference ({pat.pattern}) in {rel}"
                )
    return violations


def run_reconstructed_algorithm_tests(
    candidate_dir: Path,
    test_script: Path,
    *,
    timeout_s: int = 60,
) -> dict[str, Any]:
    """Execute reconstructed algorithm tests in an isolated python3 -I -B process."""
    leaks = verify_blind_bundle_isolation(candidate_dir)
    if leaks:
        return {
            "status": "fail",
            "exit_code": 1,
            "error": "Isolation violation before execution",
            "violations": leaks,
        }
    controlled = resource_controller.build_controlled_env(create=True, ensure_disk_backed=True)
    clean_env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "TMPDIR": controlled["TMPDIR"],
        "TMP": controlled["TMP"],
        "TEMP": controlled["TEMP"],
        **common.SINGLE_THREAD_ENV,
    }
    cmd = ["python3", "-I", "-B", str(test_script)]
    try:
        with common.admission_guard("light", dry_run=False, label=test_script.name):
            proc = subprocess.run(
                cmd,
                cwd=candidate_dir,
                env=clean_env,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
    except resource_controller.AdmissionDeniedError as exc:
        return {
            "status": "resource_deferred",
            "exit_code": 75,
            "command": cmd,
            "stdout": "",
            "stderr": str(exc),
        }
    return {
        "status": "pass" if proc.returncode == 0 else "fail",
        "exit_code": proc.returncode,
        "command": cmd,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


def run_w04(
    *,
    root: Path = REPO_ROOT,
    bundle_out_dir: Path | None = None,
    chapter_ids: list[str] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W04",
            "name": "Blind Algorithm Reconstruction",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
            "chapters_with_algorithms": 0,
            "generated_bundles": [],
        }
    chapters = common.discover_canonical_chapters(root)
    selected = [
        ch for ch in chapters if not chapter_ids or ch["chapter_id"] in set(chapter_ids)
    ]

    discovered_algos: list[dict[str, Any]] = []
    for ch in selected:
        raw = (root / ch["source_path"]).read_text(encoding="utf-8")
        blocks = ALGO_BLOCK_RE.findall(raw)
        if blocks:
            discovered_algos.append(
                {
                    "chapter_id": ch["chapter_id"],
                    "source_path": ch["source_path"],
                    "algorithm_count": len(blocks),
                }
            )

    bundles: list[dict[str, Any]] = []
    if bundle_out_dir is not None and not dry_run:
        for ch in selected:
            raw = (root / ch["source_path"]).read_text(encoding="utf-8")
            if ALGO_BLOCK_RE.search(raw):
                bundles.append(
                    extract_blind_algorithm_bundle(
                        root / ch["source_path"],
                        output_dir=bundle_out_dir,
                        algo_id=ch["chapter_id"].replace(".", "_"),
                        root=root,
                    )
                )

    return {
        "workflow": "W04",
        "name": "Blind Algorithm Reconstruction",
        "status": "pass" if discovered_algos else "fail",
        "dry_run": dry_run,
        "admission": admission,
        "excluded_sources": [
            "argesim_benchmarks/solvers/**",
            "labs/**/impl.*",
        ],
        "chapters_with_algorithms": len(discovered_algos),
        "total_algorithm_blocks": sum(a["algorithm_count"] for a in discovered_algos),
        "discovered": discovered_algos,
        "generated_bundles": bundles,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--bundle-out", type=Path, default=None)
    parser.add_argument("--chapters", nargs="*", default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    report = run_w04(
        root=args.root.resolve(),
        bundle_out_dir=args.bundle_out.resolve() if args.bundle_out else None,
        chapter_ids=args.chapters,
        dry_run=args.dry_run,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
