"""Resolve and verify split binary field archives from Feldpakete.json.

This module provides read access to the ~251 MB multi-part field datasets
stored in docs/lehrbuch/gesamtausgabe/pakete/ without duplicating binary
archives inside labs/.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any
import re
import tempfile

REPO_ROOT = Path(__file__).resolve().parents[2]
PAKETE_DIR = REPO_ROOT / "docs" / "lehrbuch" / "gesamtausgabe" / "pakete"
FELDPAKETE_INDEX = PAKETE_DIR / "Feldpakete.json"


def load_field_index(index_path: Path = FELDPAKETE_INDEX) -> dict[str, dict[str, Any]]:
    """Load the Feldpakete.json archive manifest."""
    if not index_path.is_file():
        raise FileNotFoundError(f"Missing field archive index: {index_path}")
    payload = json.loads(index_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not payload:
        raise ValueError(f"Invalid field archive index in {index_path}")
    return payload


def list_field_archives(index_path: Path = FELDPAKETE_INDEX) -> list[str]:
    """Return sorted archive names registered in Feldpakete.json."""
    return sorted(load_field_index(index_path).keys())


def _resolve_parts_dir(index_path: Path) -> Path:
    override = os.environ.get("ARGESIM_FIELD_PAKETE_DIR")
    if override:
        return Path(override).resolve()
    return index_path.resolve().parent


def assemble_archive_bytes(
    name: str,
    *,
    index_path: Path = FELDPAKETE_INDEX,
    verify: bool = True,
) -> bytes:
    """Concatenate and verify the split parts of field archive ``name``."""
    index = load_field_index(index_path)
    if name not in index:
        raise KeyError(f"Unknown field archive {name!r}; known: {sorted(index)}")
    record = index[name]
    parts_dir = _resolve_parts_dir(index_path)
    chunks: list[bytes] = []
    hasher = hashlib.sha256()
    total_size = 0
    for part_name in record["parts"]:
        part_path = parts_dir / part_name
        if not part_path.is_file():
            raise FileNotFoundError(f"Missing field archive part: {part_path}")
        chunk = part_path.read_bytes()
        chunks.append(chunk)
        hasher.update(chunk)
        total_size += len(chunk)
    expected_size = int(record["size"])
    expected_sha = str(record["sha256"])
    if verify:
        if total_size != expected_size:
            raise ValueError(
                f"Size mismatch for {name}: got {total_size} bytes, expected {expected_size}"
            )
        actual_sha = hasher.hexdigest()
        if actual_sha != expected_sha:
            raise ValueError(
                f"SHA-256 mismatch for {name}: got {actual_sha}, expected {expected_sha}"
            )
    return b"".join(chunks)


def verify_archive(
    name: str,
    *,
    index_path: Path = FELDPAKETE_INDEX,
    check_zip_structure: bool = False,
) -> dict[str, Any]:
    """Verify one multi-part archive without extracting files to disk."""
    index = load_field_index(index_path)
    record = index[name]
    parts_dir = _resolve_parts_dir(index_path)
    hasher = hashlib.sha256()
    total_size = 0
    missing_parts: list[str] = []
    for part_name in record["parts"]:
        part_path = parts_dir / part_name
        if not part_path.is_file():
            missing_parts.append(part_name)
            continue
        with part_path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                hasher.update(block)
                total_size += len(block)
    if missing_parts:
        raise FileNotFoundError(f"{name}: missing part(s): {missing_parts}")
    expected_size = int(record["size"])
    expected_sha = str(record["sha256"])
    actual_sha = hasher.hexdigest()
    if total_size != expected_size:
        raise ValueError(
            f"{name}: size mismatch ({total_size} != {expected_size})"
        )
    if actual_sha != expected_sha:
        raise ValueError(
            f"{name}: sha256 mismatch ({actual_sha} != {expected_sha})"
        )
    member_count: int | None = None
    if check_zip_structure:
        data = assemble_archive_bytes(name, index_path=index_path, verify=False)
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                raise ValueError(f"{name}: corrupt zip member {bad}")
            member_count = len(zf.namelist())
    return {
        "archive": name,
        "parts": len(record["parts"]),
        "size": total_size,
        "sha256": actual_sha,
        "member_count": member_count,
        "status": "ok",
    }


def verify_all(
    *,
    index_path: Path = FELDPAKETE_INDEX,
    check_zip_structure: bool = False,
) -> dict[str, Any]:
    """Verify all multi-part field archives listed in Feldpakete.json."""
    index = load_field_index(index_path)
    results: list[dict[str, Any]] = []
    total_bytes = 0
    for name in sorted(index):
        info = verify_archive(
            name,
            index_path=index_path,
            check_zip_structure=check_zip_structure,
        )
        results.append(info)
        total_bytes += int(info["size"])
    return {
        "status": "pass",
        "index_path": str(index_path),
        "archives_verified": len(results),
        "total_bytes": total_bytes,
        "archives": results,
    }


def open_field_archive(
    name: str,
    *,
    index_path: Path = FELDPAKETE_INDEX,
    verify: bool = True,
) -> zipfile.ZipFile:
    """Open a verified field archive in memory as a ZipFile."""
    data = assemble_archive_bytes(name, index_path=index_path, verify=verify)
    return zipfile.ZipFile(io.BytesIO(data), "r")


def list_field_members(
    name: str,
    *,
    index_path: Path = FELDPAKETE_INDEX,
    verify: bool = True,
) -> list[str]:
    """Return member paths inside verified field archive ``name``."""
    with open_field_archive(name, index_path=index_path, verify=verify) as zf:
        return [info.filename for info in zf.infolist() if not info.is_dir()]


_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _sanitize_relative_member_path(member_name: str) -> PurePosixPath:
    if not isinstance(member_name, str) or not member_name.strip():
        raise ValueError(f"Unsafe field member path: {member_name!r}")
    if "\x00" in member_name or "\\" in member_name or member_name.startswith("/"):
        raise ValueError(f"Unsafe field member path: {member_name!r}")
    posix_path = PurePosixPath(member_name)
    if posix_path.is_absolute():
        raise ValueError(f"Unsafe field member path: {member_name!r}")
    parts = posix_path.parts
    if not parts or any(part in {"", ".", ".."} for part in parts) or ":" in parts[0]:
        raise ValueError(f"Unsafe field member path: {member_name!r}")
    return posix_path


def _atomic_write_bytes(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=dest.parent, prefix=f".{dest.name}.", suffix=".tmp", delete=False
    ) as tmp:
        tmp.write(data)
        tmp.flush()
        tmp_path = Path(tmp.name)
    try:
        os.replace(tmp_path, dest)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _validate_cached_file(
    cached: Path,
    sidecar: Path,
    *,
    archive_name: str,
    archive_sha256: str,
    rel_posix: str,
    index_path: Path,
    verify: bool,
    expected_sha256: str | None,
) -> bytes:
    data = cached.read_bytes()
    actual_sha = hashlib.sha256(data).hexdigest()
    if expected_sha256 is not None and actual_sha != expected_sha256:
        raise ValueError(
            f"Cached field member SHA-256 mismatch for {archive_name}:{rel_posix}: "
            f"{actual_sha} != {expected_sha256}"
        )
    if not verify:
        return data

    if sidecar.is_file():
        try:
            meta = json.loads(sidecar.read_text(encoding="ascii"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(
                f"Corrupt cache metadata for {archive_name}:{rel_posix}: {exc}"
            ) from exc
        pinned_sha = str(meta.get("sha256", "")).lower()
        if (
            meta.get("archive_verified") is False
            or meta.get("archive_sha256") != archive_sha256
            or meta.get("member_name") != rel_posix
            or meta.get("size") != len(data)
            or not _SHA256_RE.fullmatch(pinned_sha)
            or actual_sha != pinned_sha
        ):
            raise ValueError(
                f"Cached field member SHA-256 mismatch for {archive_name}:{rel_posix}: "
                f"got {actual_sha}, expected {pinned_sha or '<invalid>'}"
            )
        return data

    # No pinned sidecar metadata: verify cached bytes against the verified archive.
    with open_field_archive(archive_name, index_path=index_path, verify=True) as zf:
        canonical = zf.read(rel_posix)
    canonical_sha = hashlib.sha256(canonical).hexdigest()
    if len(data) != len(canonical) or actual_sha != canonical_sha:
        raise ValueError(
            f"Unverified cache file SHA-256 mismatch for {archive_name}:{rel_posix}: "
            f"{actual_sha} != {canonical_sha}"
        )
    meta_bytes = (
        json.dumps(
            {
                "archive": archive_name,
                "archive_sha256": archive_sha256,
                "archive_verified": True,
                "member_name": rel_posix,
                "size": len(data),
                "sha256": canonical_sha,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    ).encode("ascii")
    _atomic_write_bytes(sidecar, meta_bytes)
    return data


def read_field_member(
    archive_name: str,
    member_name: str,
    *,
    index_path: Path = FELDPAKETE_INDEX,
    verify: bool = True,
    expected_sha256: str | None = None,
) -> bytes:
    """Read a single member from an archive-keyed verified cache or field archive."""
    safe_rel = _sanitize_relative_member_path(member_name)
    rel_posix = safe_rel.as_posix()

    index = load_field_index(index_path)
    if archive_name not in index:
        raise KeyError(f"Unknown field archive {archive_name!r}; known: {sorted(index)}")
    archive_sha256 = str(index[archive_name]["sha256"]).lower()
    if not _SHA256_RE.fullmatch(archive_sha256):
        raise ValueError(f"Invalid archive sha256 in {index_path} for {archive_name}")

    norm_expected: str | None = None
    if expected_sha256 is not None:
        norm_expected = str(expected_sha256).strip().lower()
        if not _SHA256_RE.fullmatch(norm_expected):
            raise ValueError(f"Invalid expected_sha256: {expected_sha256!r}")

    cache_dir = os.environ.get("ARGESIM_FIELD_CACHE", "").strip()
    cached_path: Path | None = None
    sidecar_path: Path | None = None
    if cache_dir:
        cache_root = Path(cache_dir).resolve()
        archive_cache_dir = (cache_root / archive_sha256).resolve()
        if not archive_cache_dir.is_relative_to(cache_root):
            raise ValueError(f"Cache path escapes ARGESIM_FIELD_CACHE: {archive_cache_dir}")
        cached_path = (archive_cache_dir / rel_posix).resolve()
        if not cached_path.is_relative_to(archive_cache_dir):
            raise ValueError(f"Member path escapes archive cache directory: {rel_posix!r}")
        sidecar_path = cached_path.with_name(cached_path.name + ".sha256.json")
        if cached_path.is_file():
            return _validate_cached_file(
                cached_path,
                sidecar_path,
                archive_name=archive_name,
                archive_sha256=archive_sha256,
                rel_posix=rel_posix,
                index_path=index_path,
                verify=verify,
                expected_sha256=norm_expected,
            )

    with open_field_archive(archive_name, index_path=index_path, verify=verify) as zf:
        data = zf.read(rel_posix)
    actual_sha = hashlib.sha256(data).hexdigest()
    if norm_expected is not None and actual_sha != norm_expected:
        raise ValueError(
            f"Field member SHA-256 mismatch for {archive_name}:{rel_posix}: "
            f"{actual_sha} != {norm_expected}"
        )
    if verify and cached_path is not None and sidecar_path is not None:
        _atomic_write_bytes(cached_path, data)
        meta_bytes = (
            json.dumps(
                {
                    "archive": archive_name,
                    "archive_sha256": archive_sha256,
                    "archive_verified": True,
                    "member_name": rel_posix,
                    "size": len(data),
                    "sha256": actual_sha,
                },
                indent=2,
                sort_keys=True,
            )
            + "\n"
        ).encode("ascii")
        _atomic_write_bytes(sidecar_path, meta_bytes)
    return data


def find_archive_for_member(
    member_name: str,
    *,
    index_path: Path = FELDPAKETE_INDEX,
) -> str | None:
    """Locate which field archive in Feldpakete.json contains ``member_name``."""
    for name in list_field_archives(index_path):
        with open_field_archive(name, index_path=index_path, verify=False) as zf:
            if member_name in zf.namelist():
                return name
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--index",
        type=Path,
        default=FELDPAKETE_INDEX,
        help="Path to Feldpakete.json",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify sizes and SHA-256 digests of all multi-part field archives",
    )
    parser.add_argument(
        "--check-zip",
        action="store_true",
        help="Also verify zip central directory and member CRCs",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List registered field archives",
    )
    parser.add_argument(
        "--members",
        type=str,
        default=None,
        help="List members inside a specific field archive",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    try:
        index_path = args.index.resolve()
        if args.members:
            members = list_field_members(args.members, index_path=index_path)
            if args.json:
                print(json.dumps({"archive": args.members, "members": members}, indent=2))
            else:
                for item in members:
                    print(item)
            return 0
        if args.list:
            archives = list_field_archives(index_path=index_path)
            if args.json:
                print(json.dumps({"archives": archives}, indent=2))
            else:
                for item in archives:
                    print(item)
            return 0
        report = verify_all(index_path=index_path, check_zip_structure=args.check_zip)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(
                f"Field archives PASS: {report['archives_verified']} archive(s), "
                f"{report['total_bytes']} bytes verified."
            )
        return 0
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        if args.json:
            print(json.dumps({"status": "fail", "error": str(exc)}, indent=2))
        else:
            print(f"Field archives FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
