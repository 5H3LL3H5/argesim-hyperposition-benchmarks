"""Sync legacy QSS lab archives and Buchstand manifest without rebuilding PDF."""

from __future__ import annotations

import argparse
import json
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
