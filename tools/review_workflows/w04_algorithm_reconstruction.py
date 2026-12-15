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
    r"(\\begin\s*\{algorithmus\}(?:\[[^\]]*\])?.*?\\end\s*\{algorithmus\})",
    re.DOTALL,
)
DEF_BLOCK_RE = re.compile(
    r"(\\begin\s*\{definitionbox\}(?:\[[^\]]*\])?.*?\\end\s*\{definitionbox\})",
    re.DOTALL,
)
SATZ_BLOCK_RE = re.compile(
    r"(\\begin\s*\{satzbox\}(?:\[[^\]]*\])?.*?\\end\s*\{satzbox\})",
    re.DOTALL,
)

FORBIDDEN_BLIND_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"argesim_benchmarks[/\\.]solvers", re.IGNORECASE),
    re.compile(r"labs[/\\](?:[^/\\\s]+[/\\])+impl\.(?:py|cpp|hpp|h)", re.IGNORECASE),
    re.compile(r"from\s+argesim_benchmarks\.solvers\b"),
    re.compile(r"import\s+argesim_benchmarks\.solvers\b"),
)


# A TeX control word here ends before any nonletter, including a digit
# or underscore. This also applies after normalizing escaped separators.
_CONTROL_END = r"(?![A-Za-z])"

# Scan the source and a compact spelling of ordinary typeset paths. This
# is a text check, never macro expansion, file access or TeX execution.
# A dimension ends at its unit, even when the next character is a
# letter. Keep that letter for the path check (e.g. \kern0ptbenchmarks).
_TEX_AMOUNT = r"(?:[+-]\s*)*(?:\d+(?:[.,]\d*)?|[.,]\d+)\s*"
_TEX_UNIT = r"(?i:(?:true\s*)?(?:pt|pc|bp|in|cm|mm|dd|cc|sp|em|ex))"
_TEX_LENGTH = _TEX_AMOUNT + _TEX_UNIT
_TEX_FLEX = _TEX_AMOUNT + r"(?:" + _TEX_UNIT + r"|(?i:fil{1,3}))"
_TEX_GLUE = (
    _TEX_LENGTH
    + r"(?:\s*(?i:plus)\s*" + _TEX_FLEX + r")?"
    + r"(?:\s*(?i:minus)\s*" + _TEX_FLEX + r")?"
)
# Of the layout controls below, only the line break commands take a
# strength. A literal strength can be grouped, e.g. \linebreak [{0}].
# Keep brackets printed after other controls as part of the text.
_TEX_BREAK_OPTION = r"(?:\s*\[[\s{}+-]*\d[\s{}\d]*\])?"
_PATH_LAYOUT = re.compile(
    r"\\discretionary\s*\{[^{}]*\}\s*\{[^{}]*\}\s*\{([^{}]*)\}"
    r"|\\hspace\s*\*?\s*\{[^{}]*\}"
    r"|\\kern\s*" + _TEX_LENGTH
    + r"|\\hskip\s*" + _TEX_GLUE
    + r"|\\penalty\s*[+-]?\s*\d+"
    r"|\\(?:no)?linebreak" + _CONTROL_END + _TEX_BREAK_OPTION
    + r"|\\(?:allowbreak|nobreak|break|newline|ttfamily|normalfont|relax)"
    + _CONTROL_END
    + r"|\\(?:[a-zA-Z]+\*?\s*(?=\{)|[- ,;:!/\\])"
)


def _forbidden_reference(text: str) -> str | None:
    for pattern in FORBIDDEN_BLIND_PATTERNS:
        if pattern.search(text):
            return pattern.pattern

    # Check with and without comments so neither a literal percent sign
    # nor a TeX comment that joins two fragments can conceal the path.
    for view in (text, re.sub(r"%[^\n]*", "", text)):
        view = re.sub(r"\\_|\\textunderscore" + _CONTROL_END, "_", view)
        view = re.sub(r"\\(?:slash|textbackslash|backslash)" + _CONTROL_END, "/", view)
        view = _PATH_LAYOUT.sub(r"\1", view)
        compact = re.sub(r"[\s{}$~]", "", view)
        for pattern in FORBIDDEN_BLIND_PATTERNS:
            if pattern.search(compact):
                return pattern.pattern
    return None


def _sanitize_text_for_blind_bundle(text: str) -> str:
    """Strip any solver-code or lab-impl path hints from extracted textbook blocks."""
    cleaned = text
    for pat in FORBIDDEN_BLIND_PATTERNS:
        cleaned = pat.sub("[REDACTED_IMPLEMENTATION_REF]", cleaned)
    if _forbidden_reference(cleaned):
        raise ValueError("Unsafe W04 typeset implementation path")
    return cleaned


# Lex the whole chapter before selecting textbook blocks. Every mask
# preserves offsets. A doubled backslash must not start a TeX command.
_LITERAL_NAMES = r"(?:argesimlisting|lstlisting|verbatim|Verbatim|minted|comment)\*?"
_NON_PROSE = re.compile(
    r"(?P<linebreak>\\\\)|(?P<percent>\\%)|(?P<comment>%[^\n]*)"
    r"|\\begin(?:\s|%[^\n]*\n)*\{(?P<code>" + _LITERAL_NAMES + r")\}"
    r".*?(?:(?P<closed>^[ \t]*\\end\{(?P=code)\})|\Z)"
    r"|\\(?:verb(?:\*|(?!\*))|lstinline(?:\[[^\]\n]*\]|(?!\[)))"
    r"(?P<delim>[^\sA-Za-z{}])[^\n]*?(?P=delim)"
    r"|(?P<unsupported>\\(?:verb|lstinline|mintinline)" + _CONTROL_END
    + r"|\\end\s*\{" + _LITERAL_NAMES + r"\})",
    re.DOTALL | re.MULTILINE,
)
_CLOSING_SUFFIX = re.compile(r"[ \t]*(?:\\endgroup[ \t]*)?(?:%[^\n]*)?(?:\n|\Z)")
_DISPLAY = re.compile(r"\\begin\s*\{(equation|align)\}.*?\\end\s*\{\1\}", re.DOTALL)
_EQ_REF = re.compile(r"\\(?:glref|eqref)\s*\{(eq:[\w:.-]+)\}")
_EQ_LABEL = re.compile(r"\\label\s*\{(eq:[\w:.-]+)\}")
_FILE_COMMAND = re.compile(
    r"\\(?:input|include|includegraphics|lstinputlisting|inputminted|verbatiminput|verb|lstinline|mintinline|write|read)"
    + _CONTROL_END
)
_UNSAFE_ENV = re.compile(
    r"\\(?:begin|end)\s*\{(?!equation\}|align\}|aligned\}|array\}|cases\}|[bBpPvV]?matrix\})"
)


def _math_prose(text: str) -> str:
    if "\x00" in text or "\x01" in text:
        raise ValueError("Invalid W04 chapter control character")

    def mask(match: re.Match[str]) -> str:
        if match["unsupported"] or (match["code"] and (
            not match["closed"] or not _CLOSING_SUFFIX.match(text, match.end())
        )):
            raise ValueError("Ambiguous W04 literal boundary")
        if match["percent"]:
            return match[0]
        if match["linebreak"]:
            return "\x01\x01"
        # Do not silently drop a literal from a selected math block.
        return (" " if match["comment"] else "\x00") * len(match[0])

    return _NON_PROSE.sub(mask, text)


def _block_text(block: str) -> str:
    if "\x00" in block or _FILE_COMMAND.search(block):
        raise ValueError("Unsafe W04 textbook block")
    return block.replace("\x01", "\\")


def _referenced_equations(
    chapter: str, algorithms: list[str], prerequisites: list[str]
) -> list[str]:
    """Collect direct local math references once, without following TeX includes."""
    return _active_equations(
        _math_prose(chapter), [_math_prose(s) for s in algorithms],
        [_math_prose(s) for s in prerequisites],
    )


def _active_equations(
    prose: str, algorithms: list[str], prerequisites: list[str]
) -> list[str]:
    wanted = set(_EQ_REF.findall("\n".join(algorithms)))
    wanted.difference_update(_EQ_LABEL.findall("\n".join(algorithms + prerequisites)))
    if not wanted:
        return []

    equations = []
    seen: set[str] = set()
    for match in _DISPLAY.finditer(prose):
        block = match[0]
        labels = [label for label in _EQ_LABEL.findall(block) if label in wanted]
        if not labels:
            continue
        if seen.intersection(labels) or len(labels) != len(set(labels)):
            raise ValueError(f"Ambiguous W04 equation label in {labels}")
        equation = _block_text(block)
        if _UNSAFE_ENV.search(block) or _forbidden_reference(equation):
            raise ValueError(f"Unsafe W04 textbook equation in {labels}")
        seen.update(labels)
        equations.append(equation)
    return equations


def _read_chapter(chapter_path: Path, root: Path) -> tuple[str, str, list[str]]:
    rel = (
        chapter_path.relative_to(root).as_posix()
        if chapter_path.is_relative_to(root)
        else chapter_path.as_posix()
    )
    if _forbidden_reference(rel) or re.search(r"labs/.+/impl\.", rel):
        raise ValueError(f"Refusing to extract blind bundle from implementation path: {rel}")

    active = _math_prose(chapter_path.read_text(encoding="utf-8"))
    return rel, active, ALGO_BLOCK_RE.findall(active)


def extract_blind_algorithm_bundle(
    chapter_path: Path,
    *,
    output_dir: Path,
    algo_id: str | None = None,
    root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Extract ONLY textbook algorithm descriptions & prerequisites into output_dir."""
    rel, active, algorithms = _read_chapter(chapter_path, root)
    return _write_blind_bundle(
        rel, active, algorithms, output_dir, algo_id or chapter_path.stem
    )


def _write_blind_bundle(
    rel: str, active: str, algorithms: list[str], output_dir: Path, bundle_id: str
) -> dict[str, Any]:
    if _forbidden_reference(bundle_id):
        raise ValueError("Unsafe W04 bundle identifier")
    definitions = DEF_BLOCK_RE.findall(active) + SATZ_BLOCK_RE.findall(active)
    equations = _active_equations(active, algorithms, definitions)
    algo_blocks = [_sanitize_text_for_blind_bundle(_block_text(b)) for b in algorithms]
    prerequisites = [_sanitize_text_for_blind_bundle(_block_text(b)) for b in definitions]
    prerequisites.extend(equations)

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
    for idx, blk in enumerate(prerequisites, start=1):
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
        "prerequisite_blocks_count": len(prerequisites),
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
        forbidden = _forbidden_reference(content)
        if forbidden:
            violations.append(f"Forbidden solver/impl reference ({forbidden}) in {rel}")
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
    bundles: list[dict[str, Any]] = []
    for ch in selected:
        rel, active, blocks = _read_chapter(root / ch["source_path"], root)
        if blocks:
            discovered_algos.append(
                {
                    "chapter_id": ch["chapter_id"],
                    "source_path": ch["source_path"],
                    "algorithm_count": len(blocks),
                }
            )
            if bundle_out_dir is not None and not dry_run:
                bundles.append(
                    _write_blind_bundle(
                        rel, active, blocks, bundle_out_dir, ch["chapter_id"].replace(".", "_")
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
