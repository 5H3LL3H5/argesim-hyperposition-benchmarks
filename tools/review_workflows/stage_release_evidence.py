#!/usr/bin/env python3
"""Stage a detached release evidence tar from owner-authenticated pins."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile
from pathlib import Path
from typing import BinaryIO, Iterator


DESTINATION = "argesim-release-evidence"
DIRECTORIES = {"gates", "renders", "state"}
FILES = {"ARGESIM_Full_Rechenlabor.zip", "m14_offline_acceptance.json"}


class StagingError(ValueError):
    """A staging failure safe to report in workflow logs."""


def extract_bundle(bundle: BinaryIO, destination: Path) -> None:
    def checked_members(archive: tarfile.TarFile) -> Iterator[tarfile.TarInfo]:
        seen = set()
        has_files = False
        for member in archive:
            parts = member.name.split("/")
            if (
                any(part in {"", ".", ".."} for part in parts)
                or "\\" in member.name
                or any(not 32 <= ord(char) <= 126 for char in member.name)
                or member.name in seen
            ):
                raise StagingError("unsafe or duplicate evidence archive path")
            seen.add(member.name)
            if member.type not in {tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE}:
                raise StagingError("unsupported evidence archive member type")
            if member.sparse is not None or member.size < 0 or (member.isdir() and member.size):
                raise StagingError("unsupported evidence archive member size or encoding")
            if parts[0] in DIRECTORIES:
                if len(parts) == 1 and not member.isdir():
                    raise StagingError("expected an evidence directory")
            elif len(parts) != 1 or parts[0] not in FILES or not member.isreg():
                raise StagingError("unexpected evidence archive path")
            has_files |= member.isreg()
            yield member.replace(mode=None, mtime=None)
        if not has_files:
            raise StagingError("evidence archive contains no files")

    with tarfile.open(fileobj=bundle, mode="r:", errorlevel=2) as archive:
        archive.extractall(destination, members=checked_members(archive), filter="data")


def stage(
    bundle: Path,
    checkout: Path,
    runner_temp: Path,
    *,
    release_commit: str,
    manifest_sha256: str,
    bundle_sha256: str,
) -> None:
    # The caller obtains these three pins together from protected owner configuration.
    if not (
        re.fullmatch(r"[0-9a-f]{40}", release_commit)
        and re.fullmatch(r"[0-9a-f]{64}", manifest_sha256)
        and re.fullmatch(r"[0-9a-f]{64}", bundle_sha256)
    ):
        raise StagingError("missing or malformed owner pins")
    actual_commit = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(checkout), "rev-parse", "--verify", "HEAD^{commit}"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    if actual_commit != release_commit:
        raise StagingError("checkout does not match the authorized release commit")
    manifest = checkout.resolve(strict=True) / "docs" / "ARGESIM_Buchstand.json"
    if manifest.resolve(strict=True) != manifest or not manifest.is_file():
        raise StagingError("expected a regular checkout manifest")
    with manifest.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != manifest_sha256:
            raise StagingError("checkout manifest does not match the authorized digest")

    destination = runner_temp / DESTINATION
    if destination.exists() or destination.is_symlink():
        raise StagingError("evidence destination already exists")
    with tempfile.TemporaryDirectory(prefix=".argesim-release-", dir=runner_temp) as work:
        staging = Path(work) / "evidence"
        staging.mkdir(mode=0o700)
        with tempfile.TemporaryFile(dir=work) as snapshot:
            with open(
                bundle,
                "rb",
                opener=lambda path, flags: os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK),
            ) as source:
                if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                    raise StagingError("expected a regular evidence archive")
                shutil.copyfileobj(source, snapshot)
            snapshot.seek(0)
            if hashlib.file_digest(snapshot, "sha256").hexdigest() != bundle_sha256:
                raise StagingError("evidence archive does not match the authorized digest")
            snapshot.seek(0)
            extract_bundle(snapshot, staging)
        staging.rename(destination)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--runner-temp", type=Path, required=True)
    parser.add_argument("--release-commit", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--bundle-sha256", required=True)
    args = parser.parse_args()
    try:
        stage(
            args.bundle, args.checkout, args.runner_temp,
            release_commit=args.release_commit,
            manifest_sha256=args.manifest_sha256,
            bundle_sha256=args.bundle_sha256,
        )
    except StagingError as exc:
        parser.exit(1, f"Release evidence staging refused: {exc}\n")
    except (OSError, subprocess.SubprocessError, tarfile.TarError, EOFError):
        parser.exit(1, "Release evidence staging failed while reading or extracting inputs\n")


if __name__ == "__main__":
    main()
