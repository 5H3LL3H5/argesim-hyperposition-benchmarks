"""Validate traceability manifest JSON files against schema.json."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA = (
    ROOT / "docs" / "quality" / "grand_revision" / "traceability" / "schema.json"
)
DEFAULT_MANIFEST_DIR = (
    ROOT / "docs" / "quality" / "grand_revision" / "traceability" / "manifests"
)

ARTIFACT_ID_RE = re.compile(r"^[A-Za-z0-9._:/-]+$")
GIT_COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
UTC_RE = re.compile(
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?(Z|\+00:00)$"
)
ARTIFACT_TYPES = frozenset({"figure", "table", "dataset"})
REQUIRED_FIELDS = (
    "artifact_id",
    "artifact_type",
    "git_commit",
    "experiment_id",
    "config_path",
    "solver_id",
    "solver_version",
    "seed",
    "command",
    "data_path",
    "data_sha256",
    "figure_id",
    "book_section",
    "verified_utc",
)


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and len(value.strip()) > 0


def validate_record(record: Any, source: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(record, dict):
        return [f"{source}: manifest record must be a JSON object"]
    for field in REQUIRED_FIELDS:
        if field not in record:
            errors.append(f"{source}: missing required field '{field}'")
    if errors:
        return errors

    artifact_id = record["artifact_id"]
    if not isinstance(artifact_id, str) or not ARTIFACT_ID_RE.fullmatch(artifact_id):
        errors.append(f"{source}: invalid artifact_id {artifact_id!r}")

    artifact_type = record["artifact_type"]
    if artifact_type not in ARTIFACT_TYPES:
        errors.append(
            f"{source} ({artifact_id}): invalid artifact_type {artifact_type!r}"
        )

    if not isinstance(record["git_commit"], str) or not GIT_COMMIT_RE.fullmatch(
        record["git_commit"]
    ):
        errors.append(
            f"{source} ({artifact_id}): invalid git_commit {record['git_commit']!r}"
        )

    for key in (
        "experiment_id",
        "config_path",
        "solver_id",
        "solver_version",
        "data_path",
        "book_section",
    ):
        if not _is_nonempty_str(record[key]):
            errors.append(f"{source} ({artifact_id}): '{key}' must be non-empty string")

    seed = record["seed"]
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        errors.append(f"{source} ({artifact_id}): 'seed' must be integer or null")

    command = record["command"]
    if isinstance(command, str):
        if not command.strip():
            errors.append(f"{source} ({artifact_id}): 'command' string is empty")
    elif isinstance(command, list):
        if not command or not all(_is_nonempty_str(item) for item in command):
            errors.append(
                f"{source} ({artifact_id}): 'command' array must contain non-empty strings"
            )
    else:
        errors.append(
            f"{source} ({artifact_id}): 'command' must be string or string array"
        )

    if not isinstance(record["data_sha256"], str) or not SHA256_RE.fullmatch(
        record["data_sha256"]
    ):
        errors.append(
            f"{source} ({artifact_id}): invalid data_sha256 {record['data_sha256']!r}"
        )

    figure_id = record["figure_id"]
    if figure_id is not None and not _is_nonempty_str(figure_id):
        errors.append(
            f"{source} ({artifact_id}): 'figure_id' must be non-empty string or null"
        )
    if artifact_type == "figure" and not _is_nonempty_str(figure_id):
        errors.append(
            f"{source} ({artifact_id}): figure record requires non-empty 'figure_id'"
        )

    if not isinstance(record["verified_utc"], str) or not UTC_RE.fullmatch(
        record["verified_utc"]
    ):
        errors.append(
            f"{source} ({artifact_id}): invalid verified_utc {record['verified_utc']!r}"
        )

    return errors


def extract_records(payload: Any, source: str) -> tuple[list[dict[str, Any]], list[str]]:
    if isinstance(payload, dict):
        if "records" in payload and not all(k in payload for k in REQUIRED_FIELDS):
            records = payload["records"]
            if not isinstance(records, list):
                return [], [f"{source}: 'records' must be a list"]
            return records, []
        return [payload], []
    if isinstance(payload, list):
        if not payload:
            return [], [f"{source}: manifest array cannot be empty"]
        return payload, []
    return [], [f"{source}: expected JSON object or array"]


def verify_manifests(
    paths: list[Path],
    *,
    root: Path = ROOT,
    schema_path: Path = DEFAULT_SCHEMA,
    check_files: bool = False,
    allow_empty: bool = False,
) -> dict[str, Any]:
    errors: list[str] = []
    if not schema_path.is_file():
        errors.append(f"Missing schema file: {schema_path}")
    else:
        try:
            json.loads(schema_path.read_text(encoding="ascii"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"Invalid schema file {schema_path}: {exc}")

    if not paths:
        if allow_empty and not errors:
            return {
                "status": "pass",
                "files_checked": 0,
                "records_checked": 0,
                "error_count": 0,
                "errors": [],
            }
        errors.append("No traceability manifest JSON files found.")

    seen_ids: dict[str, str] = {}
    records_checked = 0
    for path in paths:
        rel = path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)
        try:
            raw = path.read_bytes()
            if any(b > 0x7F for b in raw):
                errors.append(f"{rel}: manifest contains non-ASCII bytes")
                continue
            payload = json.loads(raw.decode("ascii"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{rel}: failed to parse JSON: {exc}")
            continue

        records, extract_errors = extract_records(payload, rel)
        errors.extend(extract_errors)
        for idx, rec in enumerate(records):
            records_checked += 1
            rec_label = f"{rel}[{idx}]"
            rec_errors = validate_record(rec, rec_label)
            errors.extend(rec_errors)
            if isinstance(rec, dict) and isinstance(rec.get("artifact_id"), str):
                aid = rec["artifact_id"]
                if aid in seen_ids:
                    errors.append(
                        f"{rec_label}: duplicate artifact_id '{aid}' "
                        f"(already seen in {seen_ids[aid]})"
                    )
                else:
                    seen_ids[aid] = rec_label
            if check_files and not rec_errors and isinstance(rec, dict):
                data_file = root / rec["data_path"]
                if not data_file.is_file():
                    errors.append(
                        f"{rec_label} ({rec['artifact_id']}): missing data_path {rec['data_path']}"
                    )
                else:
                    actual_sha = hashlib.sha256(data_file.read_bytes()).hexdigest()
                    if actual_sha != rec["data_sha256"]:
                        errors.append(
                            f"{rec_label} ({rec['artifact_id']}): data_sha256 mismatch "
                            f"for {rec['data_path']}"
                        )

    return {
        "status": "pass" if not errors else "fail",
        "files_checked": len(paths),
        "records_checked": records_checked,
        "error_count": len(errors),
        "errors": errors,
    }


def collect_paths(targets: list[str] | None) -> list[Path]:
    if not targets:
        if not DEFAULT_MANIFEST_DIR.is_dir():
            return []
        return sorted(DEFAULT_MANIFEST_DIR.glob("*.json"))
    collected: list[Path] = []
    for target in targets:
        p = Path(target) if Path(target).is_absolute() else ROOT / target
        if p.is_dir():
            collected.extend(sorted(p.glob("*.json")))
        elif p.is_file():
            collected.append(p)
        else:
            collected.append(p)
    return collected


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths",
        nargs="*",
        help="Manifest JSON files or directories (default: traceability/manifests/)",
    )
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    parser.add_argument(
        "--check-files",
        action="store_true",
        help="Verify data_path exists and matches data_sha256",
    )
    parser.add_argument(
        "--allow-empty",
        action="store_true",
        help="Exit 0 if no manifest files exist yet",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)

    paths = collect_paths(args.paths or None)
    report = verify_manifests(
        paths,
        root=ROOT,
        schema_path=args.schema.resolve(),
        check_files=args.check_files,
        allow_empty=args.allow_empty,
    )
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        if report["error_count"] == 0:
            print(
                f"Traceability check PASS: {report['records_checked']} record(s) "
                f"across {report['files_checked']} file(s)."
            )
        else:
            print(
                f"Traceability check FAIL: {report['error_count']} error(s):",
                file=sys.stderr,
            )
            for err in report["errors"]:
                print(f"  - {err}", file=sys.stderr)
    return 0 if report["error_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
