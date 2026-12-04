"""Enforce strict 7-bit ASCII on all new and rewritten repository files."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ALLOWLIST = Path(__file__).resolve().with_name("ascii_legacy_allowlist.txt")

NEW_STRICT_PREFIXES = (
    "book/",
    "labs/",
    "docs/quality/grand_revision/",
    "docs/adr/",
    "docker/",
)

ENFORCED_ROOTS = (
    "book",
    "labs",
    "docs",
    "docker",
    "argesim_benchmarks",
    "nsa_devs",
    "scripts",
    "tests",
    "benchmarks",
    ".github",
)

TEXT_EXTENSIONS = frozenset(
    {
        ".py",
        ".c",
        ".cpp",
        ".cc",
        ".cxx",
        ".h",
        ".hpp",
        ".sh",
        ".json",
        ".yml",
        ".yaml",
        ".md",
        ".tex",
        ".bib",
        ".csv",
        ".txt",
        ".toml",
        ".ini",
        ".cfg",
        ".jsonl",
    }
)

SPECIAL_FILENAMES = frozenset({"Dockerfile", "Makefile"})

SKIP_DIRS = frozenset(
    {
        ".git",
        ".ruff_cache",
        ".pytest_cache",
        ".mypy_cache",
        "__pycache__",
        "build",
        "dist",
    }
)


def is_checked_file(path: Path) -> bool:
    if not path.is_file():
        return False
    name = path.name
    if name in SPECIAL_FILENAMES or name.endswith(".Dockerfile"):
        return True
    return path.suffix.lower() in TEXT_EXTENSIONS


def is_skipped_part(part: str) -> bool:
    return part in SKIP_DIRS or part.startswith(".venv")


def load_allowlist(allowlist_path: Path) -> tuple[set[str], list[str]]:
    allowed: set[str] = set()
    errors: list[str] = []
    if not allowlist_path.is_file():
        return allowed, [f"Missing allowlist file: {allowlist_path}"]
    raw = allowlist_path.read_bytes()
    if any(b > 0x7F for b in raw):
        errors.append(f"Allowlist file itself is not 7-bit ASCII: {allowlist_path}")
        return allowed, errors
    for lineno, line in enumerate(raw.decode("ascii").splitlines(), start=1):
        entry = line.strip()
        if not entry or entry.startswith("#"):
            continue
        norm = entry.replace("\\", "/").lstrip("./")
        if norm.startswith(NEW_STRICT_PREFIXES):
            errors.append(
                f"{allowlist_path}:{lineno}: new strict path cannot be allowlisted: {norm}"
            )
            continue
        allowed.add(norm)
    return allowed, errors


def iter_repo_files(root: Path, targets: list[str] | None) -> list[Path]:
    files: list[Path] = []
    if targets:
        candidates = [Path(t) if Path(t).is_absolute() else root / t for t in targets]
        for cand in candidates:
            if cand.is_file():
                if is_checked_file(cand):
                    files.append(cand)
            elif cand.is_dir():
                for item in sorted(cand.rglob("*")):
                    rel = item.relative_to(root)
                    if any(is_skipped_part(part) for part in rel.parts):
                        continue
                    if is_checked_file(item):
                        files.append(item)
        return sorted(set(files))

    for item in sorted(root.iterdir()):
        if is_skipped_part(item.name):
            continue
        if item.is_file() and is_checked_file(item):
            files.append(item)
    for folder in ENFORCED_ROOTS:
        base = root / folder
        if not base.is_dir():
            continue
        for item in sorted(base.rglob("*")):
            rel = item.relative_to(root)
            if any(is_skipped_part(part) for part in rel.parts):
                continue
            if is_checked_file(item):
                files.append(item)
    return sorted(set(files))


def first_non_ascii(data: bytes) -> tuple[int, int, int]:
    line = 1
    col = 1
    for byte in data:
        if byte > 0x7F:
            return line, col, byte
        if byte == 0x0A:
            line += 1
            col = 1
        else:
            col += 1
    return 0, 0, 0


def check_ascii(
    root: Path = ROOT,
    allowlist_path: Path = DEFAULT_ALLOWLIST,
    targets: list[str] | None = None,
) -> dict[str, object]:
    allowed, allow_errors = load_allowlist(allowlist_path)
    violations: list[dict[str, object]] = []
    checked = 0
    allowlisted_hits = 0

    for err in allow_errors:
        violations.append({"path": allowlist_path.as_posix(), "error": err})

    for path in iter_repo_files(root, targets):
        rel = path.relative_to(root).as_posix()
        checked += 1
        data = path.read_bytes()
        if not any(b > 0x7F for b in data):
            continue
        if rel in allowed and not rel.startswith(NEW_STRICT_PREFIXES):
            allowlisted_hits += 1
            continue
        line, col, byte = first_non_ascii(data)
        violations.append(
            {
                "path": rel,
                "line": line,
                "column": col,
                "byte": f"0x{byte:02x}",
                "error": f"non-ASCII byte 0x{byte:02x} at line {line}, column {col}",
            }
        )

    return {
        "status": "pass" if not violations else "fail",
        "checked_files": checked,
        "allowlisted_legacy_files": allowlisted_hits,
        "violation_count": len(violations),
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="Optional files or directories to check")
    parser.add_argument(
        "--allowlist",
        type=Path,
        default=DEFAULT_ALLOWLIST,
        help="Path to legacy non-ASCII allowlist",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args(argv)

    report = check_ascii(
        root=ROOT,
        allowlist_path=args.allowlist.resolve(),
        targets=args.paths or None,
    )
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        if report["violation_count"] == 0:
            print(
                f"ASCII check PASS: {report['checked_files']} files checked "
                f"({report['allowlisted_legacy_files']} legacy allowlisted)."
            )
        else:
            print(
                f"ASCII check FAIL: {report['violation_count']} violation(s) "
                f"across {report['checked_files']} files:",
                file=sys.stderr,
            )
            for item in report["violations"]:
                print(f"  - {item['path']}: {item['error']}", file=sys.stderr)
    return 0 if report["violation_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
