"""Sync legacy QSS lab archives and Buchstand manifest without rebuilding PDF."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import build_studienbuch as bs  # noqa: E402

SOLVER_FILES = ("_polynomial.py", "advanced_qss.py", "qss.py")
SOLVER_DIRS = (
    bs.AUDIT / "quellen",
    Path("rechenlabor/messplanung/projekt"),
    Path("rechenlabor/kavitaet_vollgitter/basis/original"),
    Path("rechenlabor/kavitaet_kleingitter/original"),
)
REGRESSION_FILE = "test_qss_calendar_regressions.py"
ALLOWED_SYNC_PATHS = frozenset(
    {
        *(f"argesim_benchmarks/solvers/{name}" for name in SOLVER_FILES),
        f"tests/{REGRESSION_FILE}",
        "docs/lehrbuch/gesamtausgabe/pakete/Laborquellen.zip",
        "docs/ARGESIM_Bachelor_Rechenlabor.zip",
        "docs/ARGESIM_Buchstand.json",
        "scripts/sync_legacy_lab_manifest.py",
    }
)


def _git_output(root: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout
    except OSError:
        pass
    return None


def validate_sync_scope(
    docs_dir: Path = bs.DOCS,
    root: Path = ROOT,
) -> None:
    """Reject unrelated textbook or publication source changes before refreshing Buchstand."""
    record_path = docs_dir / bs.RECORD
    if not record_path.is_file():
        raise ValueError(f"Missing manifest: {record_path}")
    current_record = json.loads(record_path.read_text(encoding="utf-8"))
    recorded_outputs = current_record.get("outputs_sha256")
    if not isinstance(recorded_outputs, dict):
        raise ValueError("Invalid outputs_sha256 in ARGESIM_Buchstand.json")

    for name in (*bs.ALL_PDFS, bs.OPERATOR_LAB):
        target = docs_dir / name
        if not target.is_file():
            raise ValueError(f"Missing published output required by Buchstand: {target}")
        if bs.sha256(target) != recorded_outputs.get(name):
            raise ValueError(
                f"Output {name} differs from ARGESIM_Buchstand.json; "
                "rebuild the full edition with build_studienbuch.py instead."
            )

    inside_git = _git_output(root, "rev-parse", "--is-inside-work-tree")
    if inside_git is None or inside_git.strip() != "true":
        return

    try:
        record_rel = record_path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        record_rel = "docs/ARGESIM_Buchstand.json"

    base_commit = (_git_output(root, "log", "-n", "1", "--format=%H", "--", record_rel) or "").strip()
    if not base_commit:
        base_commit = (_git_output(root, "rev-parse", "HEAD") or "").strip()

    changed: set[str] = set()
    status_out = _git_output(root, "status", "--porcelain", "--untracked-files=normal") or ""
    for line in status_out.splitlines():
        if len(line) < 4:
            continue
        raw_path = line[3:].strip()
        if " -> " in raw_path:
            raw_path = raw_path.split(" -> ", 1)[1].strip()
        changed.add(raw_path.strip('"'))

    if base_commit:
        head_out = (_git_output(root, "rev-parse", "HEAD") or "").strip()
        if head_out and head_out != base_commit:
            diff_out = _git_output(root, "diff", "--name-only", base_commit, "HEAD") or ""
            for p in diff_out.splitlines():
                if p.strip():
                    changed.add(p.strip())

    canonical_rels = {
        p.relative_to(root.resolve()).as_posix()
        for p in bs.canonical_source_files()
        if p.resolve().is_relative_to(root.resolve())
    }
    unrelated = sorted(
        p
        for p in changed
        if p not in ALLOWED_SYNC_PATHS
        and (
            p in canonical_rels
            or p.startswith(("book/", "labs/", "argesim_benchmarks/", "nsa_devs/", "docs/ARGESIM_"))
        )
    )
    if unrelated:
        preview = ", ".join(unrelated[:10])
        suffix = f" (+{len(unrelated) - 10} more)" if len(unrelated) > 10 else ""
        raise ValueError(
            "Refusing legacy lab manifest sync with unrelated textbook/publication changes: "
            f"{preview}{suffix}. Rebuild PDFs with scripts/build_studienbuch.py."
        )


def desired_zip_replacements(root: Path = ROOT) -> dict[str, bytes]:
    replacements: dict[str, bytes] = {}
    for name in SOLVER_FILES:
        rel = Path("argesim_benchmarks/solvers") / name
        payload = (root / rel).read_bytes()
        for directory in SOLVER_DIRS:
            replacements[(directory / rel).as_posix()] = payload
    replacements[(bs.AUDIT / "programme" / REGRESSION_FILE).as_posix()] = (
        root / "tests" / REGRESSION_FILE
    ).read_bytes()
    return replacements


def check_sync_status(
    docs_dir: Path = bs.DOCS,
    root: Path = ROOT,
) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    laborquellen = docs_dir / "lehrbuch" / "gesamtausgabe" / "pakete" / "Laborquellen.zip"
    if not laborquellen.is_file():
        return False, [f"Missing archive: {laborquellen}"]

    replacements = desired_zip_replacements(root)
    with zipfile.ZipFile(laborquellen, "r") as archive:
        names = set(archive.namelist())
        for target_name, expected_bytes in sorted(replacements.items()):
            if target_name not in names:
                reasons.append(f"Missing entry in Laborquellen.zip: {target_name}")
            elif archive.read(target_name) != expected_bytes:
                reasons.append(f"Out-of-sync entry in Laborquellen.zip: {target_name}")

    record_path = docs_dir / bs.RECORD
    if not record_path.is_file():
        reasons.append(f"Missing manifest: {record_path}")
    else:
        try:
            current_record = json.loads(record_path.read_text(encoding="utf-8"))
            expected_record = bs.distribution_record(docs_dir)
            if current_record != expected_record:
                reasons.append("ARGESIM_Buchstand.json differs from current sources/outputs")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            reasons.append(f"Failed to compare ARGESIM_Buchstand.json: {exc}")

    return len(reasons) == 0, reasons


def sync_manifest(docs_dir: Path = bs.DOCS, root: Path = ROOT) -> bool:
    """Update Laborquellen.zip, ARGESIM_Bachelor_Rechenlabor.zip, and Buchstand.json.

    Returns True if any files were modified, False if already synced.
    """
    validate_sync_scope(docs_dir=docs_dir, root=root)
    synced, _ = check_sync_status(docs_dir=docs_dir, root=root)
    if synced:
        bs.check(docs_dir)
        return False

    laborquellen = docs_dir / "lehrbuch" / "gesamtausgabe" / "pakete" / "Laborquellen.zip"
    replacements = desired_zip_replacements(root)

    with zipfile.ZipFile(laborquellen, "r") as src:
        entries = src.infolist()
        missing = set(replacements) - {info.filename for info in entries}
        if missing:
            raise ValueError(
                f"Expected entries missing from Laborquellen.zip: {sorted(missing)}"
            )
        with tempfile.NamedTemporaryFile(
            dir=laborquellen.parent, prefix=".laborquellen-", suffix=".zip", delete=False
        ) as tmp:
            tmp_zip = Path(tmp.name)
        try:
            with zipfile.ZipFile(tmp_zip, "w") as dst:
                for info in entries:
                    if info.filename in replacements:
                        bs.write_entry(dst, info.filename, replacements[info.filename])
                    else:
                        data = src.read(info.filename)
                        cloned = zipfile.ZipInfo(info.filename, info.date_time)
                        cloned.compress_type = info.compress_type
                        cloned.external_attr = info.external_attr
                        cloned.create_system = info.create_system
                        dst.writestr(cloned, data)
            tmp_zip.replace(laborquellen)
        except Exception:
            tmp_zip.unlink(missing_ok=True)
            raise

    lab_path = docs_dir / bs.LAB
    with tempfile.NamedTemporaryFile(
        dir=docs_dir, prefix=".bachelor-lab-", suffix=".zip", delete=False
    ) as tmp:
        tmp_lab = Path(tmp.name)
    try:
        bs.core_lab(tmp_lab)
        tmp_lab.replace(lab_path)
    except Exception:
        tmp_lab.unlink(missing_ok=True)
        raise

    record = bs.distribution_record(docs_dir)
    record_path = docs_dir / bs.RECORD
    record_path.write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )
    bs.check(docs_dir)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify sync status without modifying archives or manifests",
    )
    args = parser.parse_args(argv)

    try:
        if args.check:
            synced, reasons = check_sync_status(docs_dir=bs.DOCS, root=ROOT)
            if synced:
                bs.check(bs.DOCS)
                print("Legacy lab manifest sync CHECK PASS: already synchronized.")
                return 0
            print("Legacy lab manifest sync CHECK FAIL:", file=sys.stderr)
            for reason in reasons:
                print(f"  - {reason}", file=sys.stderr)
            return 1
        changed = sync_manifest(docs_dir=bs.DOCS, root=ROOT)
        if changed:
            print("Legacy lab manifest synchronized cleanly (PDF untouched).")
        else:
            print("Legacy lab manifest already synchronized (no-op).")
        return 0
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"Sync error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
