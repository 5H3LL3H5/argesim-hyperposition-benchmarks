"""Publish or verify the canonical v12.0 3-volume textbook and offline labs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from contextlib import contextmanager, nullcontext
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Callable, Iterator, TypedDict

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from book.build import build_books  # noqa: E402
from scripts import build_studienbuch_kompakt as compact  # noqa: E402
from scripts import release_archive_guard  # noqa: E402

DOCS = ROOT / "docs"
BOOK = ROOT / "book"
CANONICAL = BOOK / "canonical"
MASTERS = BOOK / "masters"
FIGURES = BOOK / "figures"
LABS = ROOT / "labs"
MATERIAL = compact.MATERIAL
EDITION = DOCS / "lehrbuch" / "gesamtausgabe"
PRINT = EDITION / "druck"
PACKAGES = EDITION / "pakete"

AUDIT = Path("rechenlabor/qss_pruefung")
COMPARISON = AUDIT / "messung/revisionsvergleich.csv"
REPLAY = COMPARISON.parent / "skalenfix_c635504"
CONTACT = COMPARISON.parent / "kontakt_v919"
MODAL = Path("rechenlabor/modaloperator")
PDES = Path("rechenlabor/pdes_partitionierung")
TRAJECTORY = Path("rechenlabor/kavitaet_verlauf")
MANUSCRIPT = "lehrbuch_numerische_simulation.md"

BAND1_PDF = "ARGESIM_Band_I_Grundlagen.pdf"
BAND2_PDF = "ARGESIM_Band_II_Solvertechnik.pdf"
BAND3_PDF = "ARGESIM_Band_III_Anwendungen.pdf"
PDF = "ARGESIM_SOLVER_STUDY.pdf"
ALL_PDFS = (BAND1_PDF, BAND2_PDF, BAND3_PDF, PDF)

LAB = "ARGESIM_Bachelor_Rechenlabor.zip"
OPERATOR_LAB = "ARGESIM_Operatoren_Vergleichsstudie.zip"
DISTRIBUTION_OUTPUTS = (*ALL_PDFS, LAB, OPERATOR_LAB)
LABORQUELLEN_ZIP = PACKAGES / "Laborquellen.zip"
RECORD = "ARGESIM_Buchstand.json"
REVISION = "v12.0"
DATE = (2026, 12, 4, 0, 0, 0)
M14_BUILD = "M14_BUILD.json"
FIELD_INDEX = PACKAGES / "Feldpakete.json"
MINI_EXPERIMENTS = LABS / "_mini_experiments"
CORE_LABS = (
    "core_bachelor",
    "cp2_feldlabor",
    "cp2_genauigkeit",
    "kavitaet_verlauf",
    "pdes_partitionierung",
    "qss_pruefung",
    "revisionspruefung",
)
RUNTIME_PACKAGES = ("argesim_benchmarks", "nsa_devs")
C18_TRACES = "argesim_benchmarks/data/c18_synthetic_traces.csv"
C18_NOTICE = "docs/C18_FIGURE_RECONSTRUCTION.md"
RUNTIME_SUFFIXES = {".py", ".cpp", ".hpp", ".h", ".csv", ".json"}

Entries = dict[str, tuple[bytes | Path, int]]

VOLUME_MAP: dict[str, list[str]] = {
    "1": ["band1"],
    "2": ["band2"],
    "3": ["band3"],
    "all": ["band1", "band2", "band3", "gesamtausgabe"],
    "band1": ["band1"],
    "band2": ["band2"],
    "band3": ["band3"],
    "gesamtausgabe": ["gesamtausgabe"],
}

VOLUME_PDF_NAMES: dict[str, str] = {
    "band1": BAND1_PDF,
    "band2": BAND2_PDF,
    "band3": BAND3_PDF,
    "gesamtausgabe": PDF,
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_ignored(parts: tuple[str, ...]) -> bool:
    return any(x == "__pycache__" or x.startswith(".") for x in parts)


def canonical_source_files() -> list[Path]:
    files: list[Path] = []
    for folder in (CANONICAL, MASTERS, BOOK / "build"):
        if folder.is_dir():
            for path in folder.rglob("*"):
                if path.is_file() and not _is_ignored(path.relative_to(BOOK).parts):
                    files.append(path)
    if FIGURES.is_dir():
        for path in FIGURES.rglob("*"):
            if (
                path.is_file()
                and not _is_ignored(path.relative_to(FIGURES).parts)
                and path.suffix in {".py", ".csv", ".pdf", ".svg"}
            ):
                files.append(path)
    if LABS.is_dir():
        for path in LABS.rglob("*"):
            if path.is_file() and not _is_ignored(path.relative_to(LABS).parts):
                files.append(path)
    for pkg_dir in (ROOT / "argesim_benchmarks", ROOT / "nsa_devs"):
        if pkg_dir.is_dir():
            for path in pkg_dir.rglob("*"):
                if path.is_file() and not _is_ignored(path.relative_to(pkg_dir).parts):
                    files.append(path)
    if MATERIAL.is_dir():
        for path in MATERIAL.rglob("*"):
            if (
                path.is_file()
                and not _is_ignored(path.relative_to(MATERIAL).parts)
                and path.suffix in compact.MATERIAL_TYPES
            ):
                files.append(path)
    for folder in (EDITION / "daten", EDITION / "rechenlabor"):
        if folder.is_dir():
            for path in folder.rglob("*"):
                if path.is_file() and not _is_ignored(path.relative_to(folder).parts):
                    files.append(path)
    if FIELD_INDEX.is_file():
        files.append(FIELD_INDEX)
        try:
            field_index = json.loads(FIELD_INDEX.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            field_index = {}
        if isinstance(field_index, dict):
            for record in field_index.values():
                if not isinstance(record, dict):
                    continue
                for part in record.get("parts") or ():
                    if isinstance(part, str) and PurePosixPath(part).name == part:
                        part_path = PACKAGES / part
                        if part_path.is_file():
                            files.append(part_path)
    for extra in (
        ROOT / C18_NOTICE,
        DOCS / "evidence" / "cp2-operators.json",
        EDITION / "kapitel" / "16.md",
        EDITION / MANUSCRIPT,
        ROOT / "tests" / "test_qss_calendar_regressions.py",
        ROOT / "scripts" / "build_studienbuch_kompakt.py",
        ROOT / "scripts" / "release_archive_guard.py",
        ROOT / "scripts" / "c18_rights_guard.py",
        Path(__file__).resolve(),
    ):
        if extra.is_file():
            files.append(extra)
    return sorted(set(files))


class _PackageSnapshot:
    """Read package inputs from an immutable Git tree, never worktree bytes."""

    def __init__(
        self, commit: str, tree: bytes, request: BinaryIO, response: BinaryIO
    ) -> None:
        self.commit = commit
        self.request = request
        self.response = response
        self.blobs: dict[Path, bytes] = {}
        for entry in tree.split(b"\0"):
            if entry:
                metadata, name = entry.split(b"\t", 1)
                mode, _, oid = metadata.split()
                if mode in {b"100644", b"100755"}:
                    self.blobs[ROOT / os.fsdecode(name)] = oid

    def files(self, directory: Path) -> list[Path]:
        return sorted(p for p in self.blobs if p.is_relative_to(directory))

    def blocks(self, path: Path) -> Iterator[bytes]:
        if path not in self.blobs:
            raise ValueError(f"Missing package input at {self.commit}: {path.relative_to(ROOT)}")
        oid = self.blobs[path]
        self.request.write(oid + b"\n")
        self.request.flush()
        header = self.response.readline().split()
        if len(header) != 3 or header[:2] != [oid, b"blob"]:
            raise ValueError(f"Cannot read Git blob for {path.relative_to(ROOT)}")
        remaining = int(header[2])
        while remaining:
            block = self.response.read(min(remaining, 1024 * 1024))
            if not block:
                raise ValueError(f"Incomplete Git blob for {path.relative_to(ROOT)}")
            yield block
            remaining -= len(block)
        if self.response.read(1) != b"\n":
            raise ValueError(f"Incomplete Git blob response for {path.relative_to(ROOT)}")

    def read(self, path: Path) -> bytes:
        return b"".join(self.blocks(path))


@contextmanager
def _package_snapshot() -> Iterator[_PackageSnapshot]:
    git = ["git", "--no-replace-objects", "-c", f"safe.directory={ROOT}", "-C", str(ROOT)]
    commit_sha = _release_head()
    tree = release_archive_guard.git(ROOT, "ls-tree", "-r", "-z", commit_sha)
    with subprocess.Popen(
        [*git, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        env=release_archive_guard.git_environment(),
    ) as proc:
        assert proc.stdin is not None and proc.stdout is not None
        yield _PackageSnapshot(commit_sha, tree, proc.stdin, proc.stdout)


def _source_files(directory: Path, snapshot: _PackageSnapshot | None = None) -> list[Path]:
    paths = (
        snapshot.files(directory)
        if snapshot is not None
        else sorted(p for p in directory.rglob("*") if p.is_file())
    )
    return [p for p in paths if not _is_ignored(p.relative_to(directory).parts)]


def verify_measurements() -> None:
    from labs._shared import field_loader

    compact.verify_measurements()
    evidence = json.loads((DOCS / "evidence" / "cp2-operators.json").read_text(encoding="utf-8"))
    for name in ("rope", "cavity"):
        lab_metrics = LABS / "cp2_feldlabor" / "results" / name / f"{name}-metrics.json"
        if lab_metrics.is_file():
            if json.loads(lab_metrics.read_text(encoding="utf-8")) != evidence[name]:
                raise ValueError(f"{lab_metrics} differs from cp2-operators.json")

    field_loader.verify_all(index_path=PACKAGES / "Feldpakete.json", check_zip_structure=False)

    scaling = runpy.run_path(str(EDITION / PDES / "skalierung_pruefen.py"))
    scaling["summaries"]()
    scaling["verify_field_archives"]()
    runpy.run_path(str(EDITION / PDES / "nachweis.py"))["verify"](EDITION)

    with (EDITION / COMPARISON).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    counts = Counter(r["reihe"] for r in rows)
    keys = {(r["reihe"], r["fall"], r["verfahren"], r["einstellung"]) for r in rows}
    if counts != {
        "baseline": 399,
        "extension": 456,
        "selection": 520,
        "rk23": 138,
    } or len(keys) != len(rows):
        raise ValueError(
            "The QSS comparison must contain 1,513 distinct configurations across four suites."
        )
    with (EDITION / REPLAY / "skalenvergleich.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        replay_rows = list(csv.DictReader(stream))
    replay_keys = {
        (r["suite"], r["case"], r["method"], r["level"]) for r in replay_rows
    }
    if replay_keys != keys or len(replay_rows) != len(keys):
        raise ValueError(
            "The full replay on the reviewed solver must cover the same configurations."
        )
    summary = json.loads(
        (EDITION / REPLAY / "skalenvergleich.json").read_text(encoding="utf-8")
    )
    for suite, count in counts.items():
        record = summary[suite]
        name = suite + ".csv"
        if (
            record["configurations"] != count
            or record["archived_csv_sha256"]
            != sha256(EDITION / COMPARISON.parent / name)
            or record["repeated_csv_sha256"] != sha256(EDITION / REPLAY / name)
        ):
            raise ValueError(
                f"Replay manifest does not match the primary measurements for {suite}."
            )
    compare = runpy.run_path(str(EDITION / AUDIT / "kontaktvergleich.py"))["compare"]
    paired, totals = compare(EDITION / REPLAY, EDITION / CONTACT)
    current = EDITION / CONTACT
    with (current / "vergleich.csv").open(encoding="utf-8", newline="") as stream:
        if list(csv.DictReader(stream)) != paired:
            raise ValueError(
                "Contact comparison differs from the primary measurements."
            )
    if totals != json.loads((current / "vergleich.json").read_text(encoding="utf-8")):
        raise ValueError("Contact summary differs from the primary measurements.")
    for suite in totals:
        name = "rk23-devs" if suite == "rk23" else "qss-" + suite
        if sha256(EDITION / "daten" / (name + ".csv")) != totals[suite]["after_sha256"]:
            raise ValueError(
                f"Current textbook matrix differs from the replay: {suite}"
            )


def verify_legacy_lab() -> None:
    """Check the published checkout compatibility ZIP, not a package input."""
    if LABORQUELLEN_ZIP.is_file():
        with zipfile.ZipFile(LABORQUELLEN_ZIP) as sources:
            for name in ("_polynomial.py", "advanced_qss.py", "qss.py"):
                path = Path("argesim_benchmarks/solvers") / name
                expected = (ROOT / path).read_bytes()
                for directory in (
                    AUDIT / "quellen",
                    Path("rechenlabor/messplanung/projekt"),
                    Path("rechenlabor/kavitaet_vollgitter/basis/original"),
                    Path("rechenlabor/kavitaet_kleingitter/original"),
                ):
                    if sources.read((directory / path).as_posix()) != expected:
                        raise ValueError(
                            f"Published solver differs from {path} in {directory}"
                        )
            regression = "test_qss_calendar_regressions.py"
            if (
                sources.read((AUDIT / "programme" / regression).as_posix())
                != (ROOT / "tests" / regression).read_bytes()
            ):
                raise ValueError(
                    "Published calendar regression tests differ from the repository."
                )


def output_hashes(out: Path) -> dict[str, str]:
    return {name: sha256(out / name) for name in DISTRIBUTION_OUTPUTS}


def distribution_record(out: Path) -> dict[str, object]:
    digest = hashlib.sha256()
    for path in canonical_source_files():
        digest.update(path.relative_to(ROOT).as_posix().encode("utf-8") + b"\0")
        digest.update(bytes.fromhex(sha256(path)))
    return {
        "edition": REVISION,
        "sources_sha256": digest.hexdigest(),
        "outputs_sha256": output_hashes(out),
    }


def read_edition_manifest(out: Path, edition: str) -> dict:
    record = release_archive_guard.decode((out / RECORD).read_bytes())
    if record.get("edition") != edition:
        raise ValueError(
            f"Publication manifest edition {record.get('edition')!r} differs from "
            f"requested edition {edition!r}. Matching release artifacts are required."
        )
    return record


def check(out: Path, *, expected_edition: str | None = None) -> None:
    _assert_release_policy(expected_edition)
    edition = expected_edition if expected_edition is not None else REVISION
    record = read_edition_manifest(out, edition)
    verify_measurements()
    if out.resolve() == DOCS.resolve():
        verify_legacy_lab()
    if record != distribution_record(out):
        raise ValueError(
            "Textbook sources, PDFs or labs changed. Rebuild and commit the edition together."
        )
    release_archive_guard.verify_archive(
        ROOT, out / LAB, expected_commit=_release_head(), edition=edition,
        manifest=out / RECORD, allow_ancestor=True,
    )


def _zip_info(name: str, compression: int) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, DATE)
    info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
    info.compress_type = compression
    return info


def write_entry(
    archive: zipfile.ZipFile,
    name: str,
    data: bytes,
    compression: int = zipfile.ZIP_DEFLATED,
) -> None:
    archive.writestr(_zip_info(name, compression), data, compresslevel=6)


def _add_unique(
    entries: Entries,
    name: str,
    data: bytes | Path,
    compression: int = zipfile.ZIP_DEFLATED,
) -> None:
    entries[name] = (data, compression)


def _adapted_core_script(name: str, data: bytes) -> bytes:
    """Adapt core_bachelor lab relative paths so pruefen.py runs standalone at archive root."""
    text = data.decode("utf-8")
    if name == "beispiele/benchmarkbilanz.py":
        text = text.replace(
            'Path(__file__).resolve().parents[2] / "results/qss-extension.csv"',
            'ROOT / "daten/qss-extension.csv"',
        )
    elif name == "rechenlabor/kapitelvergleich.py":
        text = text.replace(
            'HERE.parent / "results/qss-extension.csv"',
            'HERE / "qss-extension.csv"',
        )
    elif name == "rechenlabor/auditproben.py":
        text = text.replace(
            'Path(__file__).resolve().parents[2] / "cp2_feldlabor/results/rope/rope-metrics.json"',
            'ROOT / "rechenlabor/cp2_feldlabor/rope/rope-metrics.json"',
        )
    return text.encode("utf-8")


def _collect_core_bachelor_entries(
    entries: Entries, snapshot: _PackageSnapshot | None = None
) -> None:
    def read(path: Path) -> bytes:
        return snapshot.read(path) if snapshot is not None else path.read_bytes()

    core_exp = LABS / "core_bachelor" / "experiments"
    _add_unique(entries, "pruefen.py", core_exp / "pruefen.py")
    for src in _source_files(core_exp / "beispiele", snapshot):
        if src.parent == core_exp / "beispiele" and src.suffix == ".py":
            rel = f"beispiele/{src.name}"
            _add_unique(entries, rel, _adapted_core_script(rel, read(src)))
    for name in (
        "auditproben.py",
        "grundlagen.py",
        "kapitelproben.py",
        "kapitelvergleich.py",
        "methodenlabor.py",
        "rk4_vertrag.py",
    ):
        rel = f"rechenlabor/{name}"
        _add_unique(entries, rel, _adapted_core_script(rel, read(core_exp / name)))

    _add_unique(
        entries,
        "rechenlabor/revisionspruefung/taktkalender.py",
        LABS / "revisionspruefung" / "experiments" / "taktkalender.py",
    )
    _add_unique(entries, "rechenlabor/c21-idas.json", LABS / "core_bachelor/reference/c21-idas.json")
    _add_unique(entries, "rechenlabor/rhs_vertrag.cpp", LABS / "core_bachelor/impl.cpp")
    qss_ext = LABS / "core_bachelor/results/qss-extension.csv"
    _add_unique(entries, "daten/qss-extension.csv", qss_ext)
    qss_archive_ext = LABS / "qss_pruefung/results/messung/extension.csv"
    exists = qss_archive_ext in snapshot.blobs if snapshot is not None else qss_archive_ext.is_file()
    _add_unique(entries, "rechenlabor/qss-extension.csv", qss_archive_ext if exists else qss_ext)


def _collect_lab_tree(
    entries: Entries,
    lab_names: tuple[str, ...],
    snapshot: _PackageSnapshot | None = None,
) -> None:
    lab_dirs = (LABS / "_shared", *(LABS / name for name in lab_names))
    if snapshot is not None:
        lab_dirs = (*lab_dirs, MINI_EXPERIMENTS)
    for directory in lab_dirs:
        for path in _source_files(directory, snapshot):
            _add_unique(entries, path.relative_to(ROOT).as_posix(), path)


def _collect_solver_copies(
    entries: Entries,
    *,
    include_package: bool = True,
    snapshot: _PackageSnapshot | None = None,
) -> None:
    for pkg_name in RUNTIME_PACKAGES:
        for path in _source_files(ROOT / pkg_name, snapshot):
            rel = path.relative_to(ROOT)
            is_c18_synthetic = rel.as_posix() == C18_TRACES
            if is_c18_synthetic:
                _add_unique(entries, C18_NOTICE, ROOT / C18_NOTICE)
            # The notice links back to the canonical CSV even in Laborquellen.
            if include_package or is_c18_synthetic:
                _add_unique(entries, rel.as_posix(), path)
            if path.suffix not in RUNTIME_SUFFIXES or rel.parts[:2] == (
                "argesim_benchmarks", "experiments"
            ):
                continue
            for directory in (
                AUDIT / "quellen",
                Path("rechenlabor/messplanung/projekt"),
                Path("rechenlabor/kavitaet_vollgitter/basis/original"),
                Path("rechenlabor/kavitaet_kleingitter/original"),
            ):
                _add_unique(entries, (directory / rel).as_posix(), path)

    regression = "test_qss_calendar_regressions.py"
    _add_unique(entries, (AUDIT / "programme" / regression).as_posix(), ROOT / "tests" / regression)


def _publish_replace(src: Path, dest: Path) -> None:
    os.chmod(src, 0o644)
    src.replace(dest)


def _write_entries_zip(
    path: Path,
    entries: Entries,
    *,
    snapshot: _PackageSnapshot | None = None,
    fields: dict[str, _FieldRecord] | None = None,
    expand_fields: bool = False,
    validate: Callable[[Path], object] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=f".{path.stem}-", suffix=".zip", delete=False
    ) as tmp:
        tmp_path = Path(tmp.name)
    try:
        with zipfile.ZipFile(tmp_path, "w") as archive:
            for name in sorted(entries):
                data, compression = entries[name]
                if isinstance(data, bytes):
                    write_entry(archive, name, data, compression=compression)
                else:
                    with archive.open(_zip_info(name, compression), "w") as dest:
                        if snapshot is None:
                            with data.open("rb") as src:
                                shutil.copyfileobj(src, dest, 1024 * 1024)
                        else:
                            for block in snapshot.blocks(data):
                                dest.write(block)
            if fields is not None:
                assert snapshot is not None
                _write_field_parts(archive, snapshot, fields, expand=expand_fields)
        if validate is not None:
            validate(tmp_path)
        elif expand_fields:
            with zipfile.ZipFile(tmp_path) as archive:
                if bad := archive.testzip():
                    raise ValueError(f"Invalid full lab archive member: {bad}")
        # Core/full use the independent archive verifier; the other ZIPs
        # (Laborquellen and operator study) require the same exclusion policy.
        if validate is None:
            release_archive_guard.c18_rights_guard.check_archive(tmp_path)
        _publish_replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


class _FieldRecord(TypedDict):
    parts: list[str]
    sha256: str
    size: int


def _collect_fields(
    entries: Entries, snapshot: _PackageSnapshot, lab_names: tuple[str, ...], *, complete: bool
) -> dict[str, _FieldRecord]:
    index_bytes = snapshot.read(FIELD_INDEX)
    index: dict[str, _FieldRecord] = json.loads(index_bytes)
    required = {
        field
        for lab in lab_names
        for field in json.loads(snapshot.read(LABS / lab / "config/lab_config.json"))["field_archives"]
    }
    if missing := required - index.keys():
        raise ValueError(f"Unregistered field archives: {sorted(missing)}")
    if not complete:
        index = {name: index[name] for name in sorted(required)}
        index_bytes = (json.dumps(index, indent=2) + "\n").encode("ascii")
    _add_unique(entries, FIELD_INDEX.relative_to(ROOT).as_posix(), index_bytes)
    return index


def _write_field_parts(
    archive: zipfile.ZipFile,
    snapshot: _PackageSnapshot,
    fields: dict[str, _FieldRecord],
    *,
    expand: bool,
) -> None:
    names = set(archive.namelist())
    for name, record in sorted(fields.items()):
        digest = hashlib.sha256()
        size = 0
        # Only the full lab needs the historical expanded field paths. Stage one
        # nested ZIP at a time on disk, not the whole field catalog in memory.
        with (tempfile.TemporaryFile() if expand else nullcontext()) as joined:
            for part in record["parts"]:
                if part in {"", ".", ".."} or PurePosixPath(part).name != part or "\\" in part:
                    raise ValueError(f"Invalid field part: {part!r}")
                path = PACKAGES / part
                member = path.relative_to(ROOT).as_posix()
                if member in names:
                    raise ValueError(f"Duplicate field part: {member}")
                names.add(member)
                with archive.open(_zip_info(member, zipfile.ZIP_STORED), "w") as dest:
                    for block in snapshot.blocks(path):
                        dest.write(block)
                        if joined is not None:
                            joined.write(block)
                        digest.update(block)
                        size += len(block)
            if size != record["size"] or digest.hexdigest() != record["sha256"]:
                raise ValueError(f"Field archive changed or incomplete: {name}")
            if joined is None:
                continue
            with zipfile.ZipFile(joined) as source:
                for info in source.infolist():
                    if info.is_dir():
                        continue
                    member = info.filename
                    parts = PurePosixPath(member).parts
                    if (
                        not member.startswith("rechenlabor/") or ".." in parts
                        or "\\" in member or member in names
                        or PurePosixPath(member).as_posix() != member
                    ):
                        raise ValueError(f"Invalid or duplicate legacy field path: {member!r}")
                    names.add(member)
                    dest_info = _zip_info(member, zipfile.ZIP_DEFLATED)
                    dest_info.file_size = info.file_size
                    with source.open(info) as src, archive.open(dest_info, "w") as dest:
                        shutil.copyfileobj(src, dest, 1024 * 1024)


def assemble_laborquellen(path: Path = LABORQUELLEN_ZIP) -> None:
    """Assemble Laborquellen.zip cleanly from labs/, argesim_benchmarks/, and tests/."""
    entries: Entries = {}
    # Legacy unpacked rechenlabor/ subtrees needed by offline PDES/cavity/QSS scripts.
    for lab_dir in sorted(LABS.iterdir()):
        if not lab_dir.is_dir() or lab_dir.name.startswith("_") or lab_dir.name == "core_bachelor":
            continue
        exp_dir = lab_dir / "experiments"
        if exp_dir.is_dir():
            for src in sorted(exp_dir.rglob("*")):
                if (
                    src.is_file()
                    and src.name != "run_experiment.py"
                    and not _is_ignored(src.relative_to(exp_dir).parts)
                ):
                    rel = (Path("rechenlabor") / lab_dir.name / src.relative_to(exp_dir)).as_posix()
                    _add_unique(entries, rel, src.read_bytes())
        res_dir = lab_dir / "results"
        if res_dir.is_dir():
            for src in sorted(res_dir.rglob("*")):
                if (
                    src.is_file()
                    and src.name not in {"SHA256SUMS", "summary.json"}
                    and not _is_ignored(src.relative_to(res_dir).parts)
                ):
                    rel = (Path("rechenlabor") / lab_dir.name / src.relative_to(res_dir)).as_posix()
                    _add_unique(entries, rel, src.read_bytes())

    # Include explicitly retained historical archive docs/datasets only where not in labs/.
    for rel_dir in (
        AUDIT / "quellen",
        Path("rechenlabor/messplanung/projekt"),
        Path("rechenlabor/kavitaet_vollgitter"),
        Path("rechenlabor/kavitaet_kleingitter"),
        Path("rechenlabor/physik_residual"),
        Path("rechenlabor/operator_vergleich"),
        Path("rechenlabor/transferatlas"),
        Path("rechenlabor/cp_dynamik"),
    ):
        src_dir = EDITION / rel_dir
        if src_dir.is_dir():
            for src in sorted(src_dir.rglob("*")):
                if src.is_file() and not _is_ignored(src.relative_to(src_dir).parts):
                    rel_posix = src.relative_to(EDITION).as_posix()
                    if rel_posix not in entries:
                        _add_unique(entries, rel_posix, src.read_bytes())

    _collect_core_bachelor_entries(entries)
    _collect_solver_copies(entries, include_package=False)
    _write_entries_zip(path, entries)


def _collect_legacy_lab_aliases(
    entries: Entries, snapshot: _PackageSnapshot | None, lab_names: tuple[str, ...]
) -> None:
    for lab in lab_names:
        if lab == "core_bachelor":
            continue
        for folder in ("experiments", "results"):
            directory = LABS / lab / folder
            for src in _source_files(directory, snapshot):
                if src.name not in {"SHA256SUMS", "summary.json", "run_experiment.py"}:
                    name = (Path("rechenlabor") / lab / src.relative_to(directory)).as_posix()
                    entries.setdefault(name, (src, zipfile.ZIP_DEFLATED))


def _collect_core_compatibility(entries: Entries, snapshot: _PackageSnapshot | None) -> None:
    for source in _source_files(MATERIAL, snapshot):
        if source.suffix in compact.MATERIAL_TYPES:
            # Canonical Bachelor aliases take precedence over historical material.
            entries.setdefault(source.relative_to(MATERIAL).as_posix(), (source, zipfile.ZIP_DEFLATED))

    # Historical sources used by the standalone PDES evidence checker.
    for doc_rel, compression in (
        ("kapitel/16.md", zipfile.ZIP_DEFLATED),
        (MANUSCRIPT, zipfile.ZIP_BZIP2),
    ):
        doc_path = EDITION / doc_rel
        exists = doc_path in snapshot.blobs if snapshot is not None else doc_path.is_file()
        if exists:
            _add_unique(entries, doc_rel, doc_path, compression=compression)

    separate_fields = {"D2Q9_Prueffelder.zip", "Gruppen_QSS34_Prueffelder.zip", "QSS34_Fortsetzung.zip"}
    for sub in (AUDIT, PDES, TRAJECTORY):
        for src in _source_files(EDITION / sub, snapshot):
            if src.name not in separate_fields:
                _add_unique(entries, src.relative_to(EDITION).as_posix(), src)

    _collect_legacy_lab_aliases(entries, snapshot, ("cp2_feldlabor", "cp2_genauigkeit"))
    for band in ("band1", "band2", "band3"):
        fig_dir = FIGURES / band
        for src in _source_files(fig_dir, snapshot):
            if src.parent == fig_dir and src.suffix == ".svg":
                _add_unique(entries, src.relative_to(ROOT).as_posix(), src)


def core_lab(path: Path, *, core_all: bool = False) -> None:
    """Assemble the Bachelor lab without requiring the textbook PDFs."""
    _offline_lab(path, variant="core", core_all=core_all)


def _release_head() -> str:
    return release_archive_guard.repository_head(ROOT)


def _assert_release_policy(expected_edition: str | None) -> str:
    head = _release_head()
    approved = REVISION if expected_edition is None else expected_edition
    if not approved or approved != REVISION:
        raise ValueError(f"Requested edition {approved!r} differs from producer {REVISION!r}.")
    source_edition = release_archive_guard.revision(
        ROOT, release_archive_guard.tree(ROOT, head)
    )
    if source_edition != approved:
        raise ValueError("Producer edition differs from immutable Git source edition.")
    return head


def operator_lab(path: Path) -> None:
    """Assemble ARGESIM_Operatoren_Vergleichsstudie.zip from labs/, sciml/, and field archives."""
    entries: Entries = {}
    lab_names = ("modaloperator", "cp2_operatoren", "codano")
    _collect_lab_tree(entries, lab_names)
    modal_legacy = EDITION / MODAL
    if modal_legacy.is_dir():
        for src in sorted(modal_legacy.rglob("*")):
            if src.is_file() and not _is_ignored(src.relative_to(modal_legacy).parts):
                _add_unique(entries, src.relative_to(EDITION).as_posix(), src.read_bytes())
    index_path = PACKAGES / "Feldpakete.json"
    if index_path.is_file():
        full_index = json.loads(index_path.read_text(encoding="utf-8"))
        required_archives: list[str] = []
        for lab_name in lab_names:
            cfg_path = LABS / lab_name / "config" / "lab_config.json"
            if cfg_path.is_file():
                cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
                for arc in cfg.get("field_archives") or ():
                    if arc not in required_archives:
                        required_archives.append(str(arc))
        sub_index = {
            arc: full_index[arc] for arc in required_archives if arc in full_index
        }
        if sub_index:
            _add_unique(
                entries,
                index_path.relative_to(ROOT).as_posix(),
                (json.dumps(sub_index, indent=2) + "\n").encode("utf-8"),
            )
            for arc, record in sub_index.items():
                for part_name in record["parts"]:
                    part_path = PACKAGES / part_name
                    _add_unique(
                        entries,
                        part_path.relative_to(ROOT).as_posix(),
                        part_path.read_bytes(),
                        compression=zipfile.ZIP_STORED,
                    )
    sciml_dir = ROOT / "argesim_benchmarks" / "solvers" / "sciml"
    if sciml_dir.is_dir():
        for src in sorted(sciml_dir.rglob("*.py")):
            _add_unique(entries, src.relative_to(ROOT).as_posix(), src.read_bytes())
    ch30 = CANONICAL / "band3" / "ch30_neural_operators.tex"
    if ch30.is_file():
        _add_unique(entries, ch30.relative_to(ROOT).as_posix(), ch30.read_bytes())
    _write_entries_zip(path, entries)


def _collect_full_compatibility(
    entries: Entries, snapshot: _PackageSnapshot, lab_names: tuple[str, ...]
) -> None:
    _collect_legacy_lab_aliases(entries, snapshot, lab_names)
    for source in _source_files(EDITION, snapshot):
        rel = source.relative_to(EDITION)
        if rel.parts[0] != "pakete" and rel.as_posix() != "druck/Druckabbildungen.zip":
            entries.setdefault(rel.as_posix(), (source, zipfile.ZIP_DEFLATED))


def _offline_lab(path: Path, *, variant: str, core_all: bool = False) -> None:
    with _package_snapshot() as snapshot:
        entries: Entries = {}
        all_labs = tuple(sorted({
            config.relative_to(LABS).parts[0]
            for config in _source_files(LABS, snapshot)
            if config.relative_to(LABS).match("*/config/lab_config.json")
            and len(config.relative_to(LABS).parts) == 3
            and not config.relative_to(LABS).parts[0].startswith("_")
        }))
        if len(all_labs) != 20 or not set(CORE_LABS).issubset(all_labs):
            raise ValueError(f"Expected 20 standardized labs including all core labs: {all_labs}")
        mini_labs = {
            p.relative_to(MINI_EXPERIMENTS).parts[0]
            for p in _source_files(MINI_EXPERIMENTS, snapshot)
            if len(p.relative_to(MINI_EXPERIMENTS).parts) > 1
        }
        if len(mini_labs) != 18:
            raise ValueError(f"Expected 18 canonical mini-experiment subtrees: {sorted(mini_labs)}")

        full = variant == "full"
        complete = full or core_all
        lab_names = all_labs if complete else CORE_LABS
        _collect_lab_tree(entries, lab_names, snapshot)
        _collect_core_bachelor_entries(entries, snapshot)
        _collect_solver_copies(entries, snapshot=snapshot)
        if full:
            _collect_full_compatibility(entries, snapshot, lab_names)
        else:
            _collect_core_compatibility(entries, snapshot)
        fields = _collect_fields(entries, snapshot, lab_names, complete=complete)
        metadata = {
            "schema_version": 1,
            "commit": snapshot.commit,
            "edition": REVISION,
            "variant": variant,
            "core_all": core_all,
        }
        _add_unique(entries, M14_BUILD, (json.dumps(metadata, indent=2) + "\n").encode("ascii"))
        _write_entries_zip(
            path, entries, snapshot=snapshot, fields=fields, expand_fields=full,
            validate=lambda staged: release_archive_guard.verify_archive(
                ROOT, staged, expected_commit=snapshot.commit, edition=REVISION,
                variant=variant, core_all=core_all, require_edition_metadata=True,
            ),
        )


def full_lab(target: Path) -> None:
    """Assemble the complete offline lab from the current Git commit."""
    _offline_lab(target, variant="full")


def verify_navigation(book, *, volume: str = "gesamtausgabe") -> None:
    toc = book.get_toc()
    if not toc:
        raise ValueError("PDF outline / table of contents is empty.")
    if not all(1 <= p <= len(book) for _, _, p in toc):
        raise ValueError("TOC contains out-of-range page destination.")

    has_parts = any(
        lvl == 1 and re.match(r"^(?:[IVX]+\s+)?(?:Band\s|Anh)", title)
        for lvl, title, _ in toc
    )
    chap_level = 2 if has_parts else 1

    chapters: list[int] = []
    appendices: list[str] = []
    for level, title, _ in toc:
        if level != chap_level:
            continue
        if match := re.match(r"^(\d+)\s+\S", title):
            chapters.append(int(match[1]))
        elif match := re.match(r"^([A-F])\s+\S", title):
            appendices.append(match[1])

    expected_chapters = {
        "band1": list(range(1, 11)),
        "band2": list(range(1, 13)),
        "band3": list(range(1, 13)),
        "gesamtausgabe": list(range(1, 35)),
    }
    expected_appendices = {
        "band1": ["A", "E"],
        "band2": ["A", "E"],
        "band3": ["A", "B", "C", "D", "E", "F"],
        "gesamtausgabe": ["A", "B", "C", "D", "E", "F"],
    }
    if chapters != expected_chapters[volume]:
        raise ValueError(
            f"Volume '{volume}' chapters mismatch: expected {expected_chapters[volume]}, got {chapters}"
        )
    if appendices != expected_appendices[volume]:
        raise ValueError(
            f"Volume '{volume}' appendices mismatch: expected {expected_appendices[volume]}, got {appendices}"
        )

    targets = book.resolve_names()
    if volume in {"band3", "gesamtausgabe"}:
        missing_bm = [i for i in range(1, 25) if f"subsection.B.2.{i}" not in targets]
        if missing_bm:
            raise ValueError(
                f"Missing Appendix B benchmark entries in named destinations: {missing_bm}"
            )

    for page in book:
        for link in page.get_links():
            if link.get("kind") == 1 and not 0 <= link.get("page", -1) < len(book):
                raise ValueError(f"Invalid page link on page {page.number + 1}")
            name = link.get("nameddest")
            if name and (
                name not in targets or not 0 <= targets[name]["page"] < len(book)
            ):
                raise ValueError(f"Invalid PDF link on page {page.number + 1}: {name}")


def expected_attachments() -> dict[str, bytes]:
    material = compact.material_files()
    attachments = {
        p.name: p.read_bytes()
        for p in material
        if p.parent == MATERIAL and p.name != "START_HIER.txt"
    }
    for folder, name in (
        ("cp2_feldlabor", "CP2_Feldlabor.zip"),
        ("cp2_genauigkeit", "CP2_Genauigkeit.zip"),
    ):
        attachments[name] = compact.zip_bytes(
            [p for p in material if folder in p.relative_to(MATERIAL).parts]
        )
    attachments["QSS_Revisionsvergleich_v9_18.csv"] = (
        EDITION / COMPARISON
    ).read_bytes()
    attachments["QSS_Gegenprobe_c635504.csv"] = (
        EDITION / REPLAY / "skalenvergleich.csv"
    ).read_bytes()
    for name in ("qss-extension.csv", "rk23-devs.csv"):
        attachments["Archiv_" + name] = attachments.pop(name)
        attachments[name] = (EDITION / "daten" / name).read_bytes()
    attachments["QSS_Kontaktvergleich_v9_19.csv"] = (
        EDITION / CONTACT / "vergleich.csv"
    ).read_bytes()
    attachments["CP2_Vollgitter_v9_20.json"] = (
        EDITION / PDES / "vollgitter.json"
    ).read_bytes()
    for name in ("vergleich.csv", "smooth_vergleich.csv", "smooth_fenster.csv"):
        attachments["CP2_Verlaufspruefung_" + name] = (
            EDITION / TRAJECTORY / "results" / name
        ).read_bytes()
    return dict(sorted(attachments.items()))


def verify_published_pdf(
    path: Path,
    attachments: dict[str, bytes] | None = None,
    *,
    volume: str = "gesamtausgabe",
) -> None:
    import pymupdf

    with pymupdf.open(path) as book:
        verify_navigation(book, volume=volume)
        if book.metadata.get("author") != "Christian Stenzel":
            raise ValueError(f"Unexpected author in {path.name}: {book.metadata.get('author')!r}")
        if volume == "gesamtausgabe" and attachments is not None:
            names = book.embfile_names()
            if sorted(names) != sorted(attachments) or any(
                book.embfile_get(name) != data for name, data in attachments.items()
            ):
                raise ValueError("Invalid embedded lab files.")
        targets = book.resolve_names()
        required_dests = {
            "band1": tuple(f"chapter.{i}" for i in range(1, 11))
            + ("appendix.A", "appendix.E"),
            "band2": tuple(f"chapter.{i}" for i in range(1, 13))
            + ("appendix.A", "appendix.E"),
            "band3": tuple(f"chapter.{i}" for i in range(1, 13))
            + ("appendix.A", "appendix.B", "appendix.C", "appendix.D", "appendix.E", "appendix.F"),
            "gesamtausgabe": tuple(f"chapter.{i}" for i in range(1, 35))
            + (
                "appendix.A",
                "appendix.B",
                "appendix.C",
                "appendix.D",
                "appendix.E",
                "appendix.F",
            ),
        }[volume]
        for dest_name in required_dests:
            dest = targets.get(dest_name)
            if dest is None or not 0 <= dest["page"] < len(book):
                raise ValueError(f"Missing canonical destination in {path.name}: {dest_name}")


def publish_pdf(src_pdf: Path, dest_pdf: Path, attachments: dict[str, bytes]) -> None:
    import pymupdf

    with pymupdf.open(src_pdf) as book:
        verify_navigation(book, volume="gesamtausgabe")
        if book.metadata.get("author") != "Christian Stenzel":
            raise ValueError("Unexpected title or author")
        existing = set(book.embfile_names())
        for name, data in sorted(attachments.items()):
            if name in existing:
                book.embfile_del(name)
            xref = book.embfile_add(
                name, data, filename=name, ufilename=name, desc=name
            )
            for field in ("CreationDate", "ModDate"):
                book.xref_set_key(xref, "Params/" + field, "(D:20261204000000Z)")
        book.xref_set_key(-1, "ID", "null")
        identifier = hashlib.sha256(book.tobytes(no_new_id=True)).hexdigest()[:32]
        book.xref_set_key(-1, "ID", f"[<{identifier}><{identifier}>]")
        book.save(dest_pdf, garbage=4, deflate=True, no_new_id=True)
    verify_published_pdf(dest_pdf, attachments, volume="gesamtausgabe")


def resolve_volumes(volume_arg: str) -> list[str]:
    if volume_arg not in VOLUME_MAP:
        raise ValueError(f"Unsupported --volume {volume_arg!r}")
    return VOLUME_MAP[volume_arg]


def package_existing(out: Path) -> None:
    """Reject unbound PDFs before writing any package outputs."""
    _assert_release_policy(None)
    raise ValueError("Existing PDFs have no verified same-source render receipt. "
                     "Use --volume all --output-dir with an empty staging directory.")


def build(out: Path, *, volume: str = "all") -> dict | None:
    if volume == "all":
        source_commit = _assert_release_policy(None)
        release_archive_guard.require(not release_archive_guard.git(ROOT, "status", "--porcelain",
                                                                   "--untracked-files=all"),
                                      "all-volume build requires a clean source checkout")
    verify_measurements()
    out.mkdir(parents=True, exist_ok=True)
    volumes = resolve_volumes(volume)

    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp)
        code, report = build_books.build_books(
            masters_dir=MASTERS,
            output_dir=stage,
            volumes=volumes,
            require_all=True,
        )
        if code != 0:
            raise ValueError(f"Canonical book build failed ({report['status']}): {report['built']}")

        if "gesamtausgabe" in volumes:
            attachments = expected_attachments()
            raw_pdf = stage / PDF
            published_pdf = stage / "published.ARGESIM_SOLVER_STUDY.pdf"
            publish_pdf(raw_pdf, published_pdf, attachments)
            _publish_replace(published_pdf, raw_pdf)

        deliver = []
        for vol in volumes:
            pdf_name = VOLUME_PDF_NAMES[vol]
            verify_published_pdf(
                stage / pdf_name,
                expected_attachments() if vol == "gesamtausgabe" else None,
                volume=vol,
            )
            deliver.append(pdf_name)

        if volume == "all":
            if out.resolve() == DOCS.resolve():
                assemble_laborquellen(LABORQUELLEN_ZIP)
            core_lab(stage / LAB)
            operator_lab(stage / OPERATOR_LAB)
            record = distribution_record(stage)
            manifest = (json.dumps(record, indent=2) + "\n").encode("utf-8")
            (stage / RECORD).write_bytes(manifest)
            deliver.extend((LAB, OPERATOR_LAB, RECORD))
        for name in deliver:
            _publish_replace(stage / name, out / name)

    if volume == "all":
        check(out)
        if not out.resolve().is_relative_to(ROOT):
            release_archive_guard.require(_release_head() == source_commit and not release_archive_guard.git(
                ROOT, "status", "--porcelain", "--untracked-files=all"), "source changed during build")
            return {
                "source_commit": source_commit,
                "manifest_sha256": hashlib.sha256(manifest).hexdigest(),
                "outputs_sha256": record["outputs_sha256"],
                "pdf_sha256": {name: record["outputs_sha256"][name] for name in ALL_PDFS},
            }
    return None


def verify_pdf_command(out: Path, *, volume: str = "all") -> None:
    volumes = resolve_volumes(volume)
    attachments = expected_attachments() if "gesamtausgabe" in volumes else None
    for vol in volumes:
        pdf_name = VOLUME_PDF_NAMES[vol]
        verify_published_pdf(
            out / pdf_name,
            attachments if vol == "gesamtausgabe" else None,
            volume=vol,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-manifest-edition", action="store_true",
                      help="compare only the publication manifest edition with --expected-edition")
    mode.add_argument(
        "--check-source-edition",
        action="store_true",
        help="compare the requested candidate edition with the producer and its Git source",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="verify the publication without typesetting tools",
    )
    mode.add_argument(
        "--verify-pdf",
        action="store_true",
        help="verify published PDF navigation and embedded lab payloads (requires PyMuPDF)",
    )
    mode.add_argument(
        "--full-lab",
        type=Path,
        metavar="ZIP",
        help="assemble all programs, data, labs, and field archives without building PDFs",
    )
    mode.add_argument(
        "--core-lab",
        type=Path,
        metavar="ZIP",
        help="assemble the Bachelor lab ZIP without building PDFs",
    )
    parser.add_argument(
        "--core-all",
        action="store_true",
        help="include all 20 standardized labs and the full split field catalog in --core-lab",
    )
    mode.add_argument(
        "--package-only",
        action="store_true",
        help="unsupported for unbound PDFs; use --volume all for a fresh build",
    )
    parser.add_argument(
        "--volume",
        choices=("1", "2", "3", "all", "band1", "band2", "band3", "gesamtausgabe"),
        default="all",
        help="volume(s) to build or verify (1, 2, 3, or all; default: all)",
    )
    parser.add_argument(
        "--expected-edition", help="Release edition selected independently by the caller or CI."
    )
    parser.add_argument("--output-dir", type=Path, default=DOCS)
    args = parser.parse_args(argv)
    if args.core_all and args.core_lab is None:
        parser.error("--core-all requires --core-lab")
    if args.check_source_edition and not args.expected_edition:
        parser.error("--check-source-edition requires --expected-edition")
    if args.check_manifest_edition and not args.expected_edition:
        parser.error("--check-manifest-edition requires --expected-edition")
    try:
        out = args.output_dir.resolve()
        if args.check_manifest_edition:
            read_edition_manifest(out, args.expected_edition)
            print(f"Publication manifest edition verified: {args.expected_edition}")
            return 0
        if args.expected_edition is not None:
            _assert_release_policy(args.expected_edition)
        if args.check_source_edition:
            print(f"Candidate source edition verified: {args.expected_edition}")
            return 0
        if args.full_lab:
            verify_measurements()
            full_lab(args.full_lab)
        elif args.core_lab:
            verify_measurements()
            core_lab(args.core_lab, core_all=args.core_all)
        elif args.verify_pdf:
            verify_pdf_command(out, volume=args.volume)
        elif args.package_only:
            package_existing(out)
        elif args.check:
            check(out, expected_edition=args.expected_edition)
        else:
            receipt = build(out, volume=args.volume)
            if receipt is not None:
                print(json.dumps(receipt, sort_keys=True))
    except (
        OSError,
        ValueError,
        RuntimeError,
        zipfile.BadZipFile,
    ) as exc:
        sys.exit(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
