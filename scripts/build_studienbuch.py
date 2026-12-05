"""Publish or verify the canonical v10.0 3-volume textbook and offline labs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import runpy
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from book.build import build_books  # noqa: E402
from labs._shared import field_loader  # noqa: E402
from scripts import build_studienbuch_kompakt as compact  # noqa: E402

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
LABORQUELLEN_ZIP = PACKAGES / "Laborquellen.zip"
RECORD = "ARGESIM_Buchstand.json"
REVISION = "v10.0"
DATE = (2026, 12, 4, 0, 0, 0)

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
                if (
                    path.is_file()
                    and not _is_ignored(path.relative_to(pkg_dir).parts)
                    and path.suffix in {".py", ".cpp", ".hpp", ".h", ".csv", ".json"}
                ):
                    files.append(path)
    files.append(Path(__file__).resolve())
    return sorted(set(files))


def edition_files() -> list[Path]:
    return sorted(
        p
        for p in EDITION.rglob("*")
        if p.is_file() and not _is_ignored(p.relative_to(EDITION).parts)
    )


def verify_measurements() -> None:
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


def distribution_record(out: Path) -> dict[str, object]:
    digest = hashlib.sha256()
    for path in canonical_source_files():
        digest.update(path.relative_to(ROOT).as_posix().encode("utf-8") + b"\0")
        digest.update(bytes.fromhex(sha256(path)))
    outputs = (*ALL_PDFS, LAB, OPERATOR_LAB)
    return {
        "edition": REVISION,
        "sources_sha256": digest.hexdigest(),
        "outputs_sha256": {name: sha256(out / name) for name in outputs},
    }


def check(out: Path) -> None:
    verify_measurements()
    record = json.loads((out / RECORD).read_text(encoding="utf-8"))
    if record != distribution_record(out):
        raise ValueError(
            "Textbook sources, PDFs or labs changed. Rebuild and commit the edition together."
        )


def write_entry(
    archive: zipfile.ZipFile,
    name: str,
    data: bytes,
    compression: int = zipfile.ZIP_DEFLATED,
) -> None:
    info = zipfile.ZipInfo(name, DATE)
    info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
    info.compress_type = compression
    archive.writestr(info, data, compresslevel=6)


def _add_unique(
    entries: dict[str, tuple[bytes, int]],
    name: str,
    data: bytes,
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
    entries: dict[str, tuple[bytes, int]],
) -> None:
    core_exp = LABS / "core_bachelor" / "experiments"
    _add_unique(entries, "pruefen.py", (core_exp / "pruefen.py").read_bytes())
    for src in sorted((core_exp / "beispiele").glob("*.py")):
        rel = f"beispiele/{src.name}"
        _add_unique(entries, rel, _adapted_core_script(rel, src.read_bytes()))
    for name in (
        "auditproben.py",
        "grundlagen.py",
        "kapitelproben.py",
        "kapitelvergleich.py",
        "methodenlabor.py",
        "rk4_vertrag.py",
    ):
        rel = f"rechenlabor/{name}"
        _add_unique(entries, rel, _adapted_core_script(rel, (core_exp / name).read_bytes()))

    _add_unique(
        entries,
        "rechenlabor/revisionspruefung/taktkalender.py",
        (LABS / "revisionspruefung" / "experiments" / "taktkalender.py").read_bytes(),
    )
    _add_unique(
        entries,
        "rechenlabor/c21-idas.json",
        (LABS / "core_bachelor" / "reference" / "c21-idas.json").read_bytes(),
    )
    _add_unique(
        entries,
        "rechenlabor/rhs_vertrag.cpp",
        (LABS / "core_bachelor" / "impl.cpp").read_bytes(),
    )
    qss_ext = LABS / "core_bachelor" / "results" / "qss-extension.csv"
    _add_unique(entries, "daten/qss-extension.csv", qss_ext.read_bytes())
    qss_archive_ext = LABS / "qss_pruefung" / "results" / "messung" / "extension.csv"
    _add_unique(
        entries,
        "rechenlabor/qss-extension.csv",
        (qss_archive_ext if qss_archive_ext.is_file() else qss_ext).read_bytes(),
    )


def _collect_lab_tree(
    entries: dict[str, tuple[bytes, int]],
    lab_names: tuple[str, ...],
) -> None:
    shared_dir = LABS / "_shared"
    if shared_dir.is_dir():
        for path in sorted(shared_dir.rglob("*")):
            if path.is_file() and not _is_ignored(path.relative_to(LABS).parts):
                _add_unique(entries, path.relative_to(ROOT).as_posix(), path.read_bytes())
    for lab_name in lab_names:
        lab_dir = LABS / lab_name
        if not lab_dir.is_dir():
            continue
        for path in sorted(lab_dir.rglob("*")):
            if path.is_file() and not _is_ignored(path.relative_to(lab_dir).parts):
                _add_unique(entries, path.relative_to(ROOT).as_posix(), path.read_bytes())


def _collect_solver_copies(
    entries: dict[str, tuple[bytes, int]],
    *,
    include_package: bool = True,
) -> None:
    if include_package:
        for pkg_name in ("argesim_benchmarks", "nsa_devs"):
            pkg_root = ROOT / pkg_name
            for path in sorted(pkg_root.rglob("*")):
                if (
                    path.is_file()
                    and not _is_ignored(path.relative_to(pkg_root).parts)
                    and path.suffix in {".py", ".cpp", ".hpp", ".h", ".csv", ".json"}
                ):
                    _add_unique(
                        entries, path.relative_to(ROOT).as_posix(), path.read_bytes()
                    )

    for directory in (
        AUDIT / "quellen",
        Path("rechenlabor/messplanung/projekt"),
        Path("rechenlabor/kavitaet_vollgitter/basis/original"),
        Path("rechenlabor/kavitaet_kleingitter/original"),
    ):
        for pkg_name in ("argesim_benchmarks", "nsa_devs"):
            pkg_root = ROOT / pkg_name
            for path in sorted(pkg_root.rglob("*")):
                rel = path.relative_to(ROOT)
                if pkg_name == "argesim_benchmarks" and rel.parts[1] == "experiments":
                    continue
                if (
                    path.is_file()
                    and not _is_ignored(path.relative_to(pkg_root).parts)
                    and path.suffix in {".py", ".cpp", ".hpp", ".h", ".csv", ".json"}
                ):
                    _add_unique(entries, (directory / rel).as_posix(), path.read_bytes())

    regression = "test_qss_calendar_regressions.py"
    _add_unique(
        entries,
        (AUDIT / "programme" / regression).as_posix(),
        (ROOT / "tests" / regression).read_bytes(),
    )


def _publish_replace(src: Path, dest: Path) -> None:
    os.chmod(src, 0o644)
    src.replace(dest)


def _write_entries_zip(
    path: Path, entries: dict[str, tuple[bytes, int]]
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
                write_entry(archive, name, data, compression=compression)
        _publish_replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def assemble_laborquellen(path: Path = LABORQUELLEN_ZIP) -> None:
    """Assemble Laborquellen.zip cleanly from labs/, argesim_benchmarks/, and tests/."""
    entries: dict[str, tuple[bytes, int]] = {}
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


def core_lab(path: Path) -> None:
    """Assemble ARGESIM_Bachelor_Rechenlabor.zip from labs/ and argesim_benchmarks/."""
    entries: dict[str, tuple[bytes, int]] = {}
    for source in compact.material_files():
        _add_unique(entries, source.relative_to(MATERIAL).as_posix(), source.read_bytes())
    _collect_core_bachelor_entries(entries)

    lab_tuple = (
        "core_bachelor",
        "cp2_feldlabor",
        "cp2_genauigkeit",
        "kavitaet_verlauf",
        "pdes_partitionierung",
        "qss_pruefung",
        "revisionspruefung",
    )
    _collect_lab_tree(entries, lab_tuple)
    _collect_solver_copies(entries, include_package=True)

    # Include historical chapter/manuscript sources needed by rechenlabor/pdes_partitionierung/nachweis.py.
    for doc_rel, compression in (
        ("kapitel/16.md", zipfile.ZIP_DEFLATED),
        (MANUSCRIPT, zipfile.ZIP_BZIP2),
    ):
        doc_path = EDITION / doc_rel
        if doc_path.is_file():
            _add_unique(entries, doc_rel, doc_path.read_bytes(), compression=compression)

    # Include legacy rechenlabor/ layout for standalone cavity/PDES/QSS scripts.
    separate_fields = {
        "D2Q9_Prueffelder.zip",
        "Gruppen_QSS34_Prueffelder.zip",
        "QSS34_Fortsetzung.zip",
    }
    for sub in (AUDIT, PDES, TRAJECTORY):
        sub_dir = EDITION / sub
        if sub_dir.is_dir():
            for src in sorted(sub_dir.rglob("*")):
                if (
                    src.is_file()
                    and src.name not in separate_fields
                    and not _is_ignored(src.relative_to(sub_dir).parts)
                ):
                    _add_unique(entries, src.relative_to(EDITION).as_posix(), src.read_bytes())

    for sub_lab in ("cp2_feldlabor", "cp2_genauigkeit"):
        for folder_name in ("experiments", "results"):
            sub_dir = LABS / sub_lab / folder_name
            if sub_dir.is_dir():
                for src in sorted(sub_dir.rglob("*")):
                    if (
                        src.is_file()
                        and src.name not in {"SHA256SUMS", "summary.json", "run_experiment.py"}
                        and not _is_ignored(src.relative_to(sub_dir).parts)
                    ):
                        rel = (Path("rechenlabor") / sub_lab / src.relative_to(sub_dir)).as_posix()
                        _add_unique(entries, rel, src.read_bytes())

    for fig_dir in (FIGURES / "band1", FIGURES / "band2", FIGURES / "band3"):
        if fig_dir.is_dir():
            for src in sorted(fig_dir.glob("*.svg")):
                _add_unique(entries, src.relative_to(ROOT).as_posix(), src.read_bytes())

    _write_entries_zip(path, entries)


def operator_lab(path: Path) -> None:
    """Assemble ARGESIM_Operatoren_Vergleichsstudie.zip from labs/, sciml/, and field archives."""
    entries: dict[str, tuple[bytes, int]] = {}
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


def full_lab(target: Path) -> None:
    """Assemble the complete, self-contained offline lab from labs/, packages, and Feldpakete."""
    target = target.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    entries: dict[str, tuple[bytes, int]] = {}

    all_labs = tuple(
        sorted(p.name for p in LABS.iterdir() if p.is_dir() and not p.name.startswith("_"))
    )
    _collect_lab_tree(entries, all_labs)
    _collect_core_bachelor_entries(entries)
    _collect_solver_copies(entries, include_package=True)

    # Source rechenlabor/ from labs/ first, then supplement with retained historical edition files.
    for lab_dir in sorted(LABS.iterdir()):
        if not lab_dir.is_dir() or lab_dir.name.startswith("_") or lab_dir.name == "core_bachelor":
            continue
        for folder_name in ("experiments", "results"):
            sub_dir = lab_dir / folder_name
            if sub_dir.is_dir():
                for src in sorted(sub_dir.rglob("*")):
                    if (
                        src.is_file()
                        and src.name not in {"SHA256SUMS", "summary.json", "run_experiment.py"}
                        and not _is_ignored(src.relative_to(sub_dir).parts)
                    ):
                        rel = (Path("rechenlabor") / lab_dir.name / src.relative_to(sub_dir)).as_posix()
                        if rel not in entries:
                            _add_unique(entries, rel, src.read_bytes())

    for source in edition_files():
        rel = source.relative_to(EDITION)
        rel_posix = rel.as_posix()
        if (
            rel.parts[0] != "pakete"
            and rel_posix != "druck/Druckabbildungen.zip"
            and rel_posix not in entries
        ):
            _add_unique(entries, rel_posix, source.read_bytes())

    if LABORQUELLEN_ZIP.is_file():
        with zipfile.ZipFile(LABORQUELLEN_ZIP) as core:
            for name in core.namelist():
                if name != "rechenlabor/bildpruefung/buchatlas.py" and name not in entries:
                    _add_unique(entries, name, core.read(name))

    index = json.loads((PACKAGES / "Feldpakete.json").read_text(encoding="utf-8"))
    for name, record in sorted(index.items()):
        data = b"".join((PACKAGES / p).read_bytes() for p in record["parts"])
        if (
            len(data) != record["size"]
            or hashlib.sha256(data).hexdigest() != record["sha256"]
        ):
            raise ValueError(f"Field archive changed or incomplete: {name}")
        with zipfile.ZipFile(io.BytesIO(data)) as fields:
            for field in fields.namelist():
                if field in entries:
                    raise ValueError(f"Duplicate entry in the full lab: {field}")
                _add_unique(entries, field, fields.read(field))

    _write_entries_zip(target, entries)
    with zipfile.ZipFile(target) as assembled:
        if len(assembled.namelist()) != len(set(assembled.namelist())) or assembled.testzip():
            raise ValueError("Invalid full lab archive")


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
    """Attach embedded payloads to compiled Gesamtausgabe PDF, build ZIPs, and lock Buchstand."""
    verify_measurements()
    out.mkdir(parents=True, exist_ok=True)
    for pdf_name in ALL_PDFS:
        if not (out / pdf_name).is_file():
            raise FileNotFoundError(f"Missing compiled canonical PDF: {out / pdf_name}")

    attachments = expected_attachments()
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp)
        published_pdf = stage / PDF
        publish_pdf(out / PDF, published_pdf, attachments)
        _publish_replace(published_pdf, out / PDF)

        for vol, pdf_name in VOLUME_PDF_NAMES.items():
            verify_published_pdf(
                out / pdf_name,
                attachments if vol == "gesamtausgabe" else None,
                volume=vol,
            )

        if out.resolve() == DOCS.resolve():
            assemble_laborquellen(LABORQUELLEN_ZIP)
        core_lab(stage / LAB)
        operator_lab(stage / OPERATOR_LAB)
        _publish_replace(stage / LAB, out / LAB)
        _publish_replace(stage / OPERATOR_LAB, out / OPERATOR_LAB)
        (stage / RECORD).write_text(
            json.dumps(distribution_record(out), indent=2) + "\n", encoding="utf-8"
        )
        _publish_replace(stage / RECORD, out / RECORD)

    check(out)


def build(out: Path, *, volume: str = "all") -> None:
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

        for vol in volumes:
            pdf_name = VOLUME_PDF_NAMES[vol]
            verify_published_pdf(
                stage / pdf_name,
                expected_attachments() if vol == "gesamtausgabe" else None,
                volume=vol,
            )
            _publish_replace(stage / pdf_name, out / pdf_name)

        if volume == "all":
            if out.resolve() == DOCS.resolve():
                assemble_laborquellen(LABORQUELLEN_ZIP)
            core_lab(stage / LAB)
            operator_lab(stage / OPERATOR_LAB)
            _publish_replace(stage / LAB, out / LAB)
            _publish_replace(stage / OPERATOR_LAB, out / OPERATOR_LAB)
            (stage / RECORD).write_text(
                json.dumps(distribution_record(out), indent=2) + "\n", encoding="utf-8"
            )
            _publish_replace(stage / RECORD, out / RECORD)

    if volume == "all":
        check(out)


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
        help="assemble all programs, data, labs, and field archives",
    )
    mode.add_argument(
        "--package-only",
        action="store_true",
        help="embed PDF attachments, assemble ZIPs, and lock Buchstand using existing PDFs",
    )
    parser.add_argument(
        "--volume",
        choices=("1", "2", "3", "all", "band1", "band2", "band3", "gesamtausgabe"),
        default="all",
        help="volume(s) to build or verify (1, 2, 3, or all; default: all)",
    )
    parser.add_argument("--output-dir", type=Path, default=DOCS)
    args = parser.parse_args(argv)
    try:
        out = args.output_dir.resolve()
        if args.full_lab:
            check(out)
            full_lab(args.full_lab)
        elif args.verify_pdf:
            verify_pdf_command(out, volume=args.volume)
        elif args.package_only:
            package_existing(out)
        elif args.check:
            check(out)
        else:
            build(out, volume=args.volume)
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
