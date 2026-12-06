"""Validate inputs and immutable cloud snapshot refs for cloud-pdf-validate.yml."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

VALID_VOLUMES = frozenset({"band1", "band2", "band3", "gesamtausgabe", "all"})
COMMIT_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SNAPSHOT_REF_RE = re.compile(r"^cloud/[A-Za-z0-9._/-]+$")


class ValidationError(ValueError):
    """Raised when workflow inputs or git snapshot state fail validation."""


def validate_commit_sha(commit_sha: str) -> str:
    """Require an exact 40-character lowercase hexadecimal commit SHA."""
    if not isinstance(commit_sha, str) or not COMMIT_SHA_RE.fullmatch(commit_sha):
        raise ValidationError(
            "commit_sha must be an exact 40-character lowercase hexadecimal SHA."
        )
    return commit_sha


def validate_snapshot_ref(snapshot_ref: str) -> str:
    """Require an immutable cloud/* branch name without traversal or metacharacters."""
    if not isinstance(snapshot_ref, str) or not SNAPSHOT_REF_RE.fullmatch(snapshot_ref):
        raise ValidationError(
            "snapshot_ref must match ^cloud/[A-Za-z0-9._/-]+$."
        )
    if (
        ".." in snapshot_ref
        or "//" in snapshot_ref
        or "@{" in snapshot_ref
        or snapshot_ref.endswith("/")
        or snapshot_ref.endswith(".")
        or snapshot_ref.endswith(".lock")
    ):
        raise ValidationError(
            f"snapshot_ref contains forbidden git ref pattern: {snapshot_ref!r}"
        )
    segments = snapshot_ref.split("/")
    for seg in segments:
        if not seg or seg.startswith(".") or seg.endswith(".") or seg.endswith(".lock"):
            raise ValidationError(
                f"snapshot_ref contains invalid path segment: {seg!r}"
            )
    return snapshot_ref


def validate_volume(volume: str) -> str:
    """Require one of the supported textbook volume targets."""
    if not isinstance(volume, str) or volume not in VALID_VOLUMES:
        allowed = ", ".join(sorted(VALID_VOLUMES))
        raise ValidationError(f"volume must be one of ({allowed}); got {volume!r}.")
    return volume


def validate_request_inputs(
    commit_sha: str, snapshot_ref: str, volume: str
) -> tuple[str, str, str]:
    """Validate all three workflow inputs before executing any git command."""
    return (
        validate_commit_sha(commit_sha),
        validate_snapshot_ref(snapshot_ref),
        validate_volume(volume),
    )


def _run_git(repo_root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )


def _rev_parse_commit(repo_root: Path, rev: str) -> str:
    proc = _run_git(repo_root, ["rev-parse", "--verify", f"{rev}^{{commit}}"])
    if proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip() or f"exit {proc.returncode}"
        raise ValidationError(f"Unable to resolve git commit for {rev!r}: {detail}")
    return proc.stdout.strip()


def _is_shallow_repo(repo_root: Path) -> bool:
    if (repo_root / ".git" / "shallow").exists():
        return True
    proc = _run_git(repo_root, ["rev-parse", "--is-shallow-repository"])
    return proc.returncode == 0 and proc.stdout.strip() == "true"


def verify_git_snapshot(
    repo_root: Path,
    commit_sha: str,
    snapshot_ref: str,
    *,
    fetch_remote: bool = True,
    remote: str = "origin",
    verify_workflow_is_main: bool = True,
    github_workflow_sha: str | None = None,
) -> dict[str, str]:
    """Fetch main and snapshot_ref, then verify commit_sha is an exact cloud snapshot."""
    clean_sha = validate_commit_sha(commit_sha)
    clean_ref = validate_snapshot_ref(snapshot_ref)

    fmt_proc = _run_git(repo_root, ["check-ref-format", f"refs/heads/{clean_ref}"])
    if fmt_proc.returncode != 0:
        raise ValidationError(f"snapshot_ref failed git check-ref-format: {clean_ref!r}")

    workflow_sha = _rev_parse_commit(repo_root, "HEAD")

    if fetch_remote:
        main_spec = "+refs/heads/main:refs/remotes/origin/main"
        snap_spec = f"+refs/heads/{clean_ref}:refs/remotes/origin/{clean_ref}"
        for spec in (main_spec, snap_spec):
            fetch_cmd = ["fetch", "--no-tags", "--filter=blob:none"]
            if _is_shallow_repo(repo_root):
                fetch_cmd.append("--unshallow")
            fetch_cmd.extend([remote, spec])
            fetch_proc = _run_git(repo_root, fetch_cmd)
            if fetch_proc.returncode != 0:
                detail = (
                    fetch_proc.stderr.strip()
                    or fetch_proc.stdout.strip()
                    or f"exit {fetch_proc.returncode}"
                )
                raise ValidationError(f"git fetch failed for {spec!r}: {detail}")

    main_sha = _rev_parse_commit(repo_root, "refs/remotes/origin/main")
    if verify_workflow_is_main and workflow_sha != main_sha:
        raise ValidationError(
            f"Trusted workflow checkout HEAD {workflow_sha} does not match "
            f"origin/main ({main_sha})."
        )
    clean_gh_wf_sha = ""
    if github_workflow_sha is not None and github_workflow_sha.strip():
        clean_gh_wf_sha = validate_commit_sha(github_workflow_sha.strip())
        if verify_workflow_is_main and (
            clean_gh_wf_sha != workflow_sha or clean_gh_wf_sha != main_sha
        ):
            raise ValidationError(
                f"GitHub workflow_sha {clean_gh_wf_sha} does not match "
                f"validator checkout {workflow_sha} / origin/main ({main_sha})."
            )
    if clean_sha == main_sha:
        raise ValidationError(
            f"Target commit_sha {clean_sha} matches origin/main and is forbidden."
        )

    anc_proc = _run_git(
        repo_root,
        ["merge-base", "--is-ancestor", clean_sha, main_sha],
    )
    if anc_proc.returncode == 0:
        raise ValidationError(
            f"Target commit_sha {clean_sha} is an ancestor of origin/main ({main_sha})."
        )
    if anc_proc.returncode != 1:
        detail = (
            anc_proc.stderr.strip()
            or anc_proc.stdout.strip()
            or f"exit {anc_proc.returncode}"
        )
        raise ValidationError(
            f"git merge-base --is-ancestor failed unexpectedly: {detail}"
        )

    snap_sha = _rev_parse_commit(repo_root, f"refs/remotes/origin/{clean_ref}")
    if snap_sha != clean_sha:
        raise ValidationError(
            f"Snapshot ref origin/{clean_ref} resolves to {snap_sha}, "
            f"expected {clean_sha}."
        )

    return {
        "target_sha": clean_sha,
        "snapshot_ref": clean_ref,
        "workflow_sha": workflow_sha,
        "validator_checkout_sha": workflow_sha,
        "github_workflow_sha": clean_gh_wf_sha,
        "main_sha": main_sha,
    }


def write_github_output(output_path: Path, values: dict[str, str]) -> None:
    """Append validated single-line key=value outputs to GITHUB_OUTPUT."""
    lines: list[str] = []
    for key, value in values.items():
        if any(ch in key or ch in value for ch in ("\n", "\r", "=")):
            raise ValidationError(f"Unsafe character in output pair {key!r}={value!r}.")
        lines.append(f"{key}={value}\n")
    with output_path.open("a", encoding="ascii") as handle:
        handle.writelines(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path.cwd(),
        help="Path to repository checkout (default: current working directory).",
    )
    parser.add_argument(
        "--no-fetch",
        action="store_true",
        help="Skip git fetch and validate against already-fetched refs.",
    )
    args = parser.parse_args(argv)

    commit_sha = os.environ.get("INPUT_COMMIT_SHA", "")
    snapshot_ref = os.environ.get("INPUT_SNAPSHOT_REF", "")
    volume = os.environ.get("INPUT_VOLUME", "")
    github_workflow_sha = os.environ.get("INPUT_GITHUB_WORKFLOW_SHA", "")

    try:
        clean_sha, clean_ref, clean_volume = validate_request_inputs(
            commit_sha, snapshot_ref, volume
        )
        verified = verify_git_snapshot(
            args.repo_root.resolve(),
            clean_sha,
            clean_ref,
            fetch_remote=not args.no_fetch,
            github_workflow_sha=github_workflow_sha or None,
        )
        outputs = {
            "target_sha": verified["target_sha"],
            "snapshot_ref": verified["snapshot_ref"],
            "build_volume": clean_volume,
            "volume": clean_volume,
            "workflow_sha": verified["workflow_sha"],
            "validator_checkout_sha": verified["validator_checkout_sha"],
            "main_sha": verified["main_sha"],
        }
        github_output = os.environ.get("GITHUB_OUTPUT", "").strip()
        if github_output:
            write_github_output(Path(github_output), outputs)
    except (ValidationError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    summary = {
        "status": "ok",
        **outputs,
        "main_sha": verified["main_sha"],
    }
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
