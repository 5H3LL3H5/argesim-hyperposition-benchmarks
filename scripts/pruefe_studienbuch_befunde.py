"""Check findings against the exact textbook edition in a Git checkout."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import runpy
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass, replace
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PDF = "docs/ARGESIM_SOLVER_STUDY.pdf"
BAND1_PDF = "docs/ARGESIM_Band_I_Grundlagen.pdf"
BAND2_PDF = "docs/ARGESIM_Band_II_Solvertechnik.pdf"
BAND3_PDF = "docs/ARGESIM_Band_III_Anwendungen.pdf"
VOLUME_PDFS = (BAND1_PDF, BAND2_PDF, BAND3_PDF, PDF)
MANIFEST = "docs/ARGESIM_Buchstand.json"
ARCHIVES = "docs/ARGESIM_Review_Archivindex.csv"
ARCHIVE_INVENTORY = "docs/ARGESIM_Review_Archivpflichten.csv"
ARCHIVE_STATUSES = frozenset({"Entfallen", "Nur Archiv"})
REVIEW_NOTES = "docs/reviews/v922-csv"
GRAND_REVISION = "docs/quality/grand_revision"
LABS_DIR = "labs"
EDITION = "docs/lehrbuch/gesamtausgabe"
LAB = f"{EDITION}/pakete/Laborquellen.zip"
CORE_BRENT = "labs/core_bachelor/experiments/beispiele/ereignis.py"
CODANO = f"{EDITION}/rechenlabor/codano"
CODANO_LAB = "labs/codano/experiments"
GITHUB = "https://github.com/5H3LL3H5/argesim-hyperposition-benchmarks"
ARCHIVE_PATHS = {
    "Hauptbuch": PDF,
    "Anlage": "docs/lehrbuch/studienbuch/material/Studienanhang_Archiv.pdf",
}
COMMIT = re.compile(r"[a-f0-9]{40}")
FINDING = re.compile(r"[A-Z][A-Z0-9-]+")
INPUTS = (
    *VOLUME_PDFS,
    MANIFEST,
    ARCHIVES,
    ARCHIVE_INVENTORY,
    REVIEW_NOTES,
    GRAND_REVISION,
    f":(exclude){GRAND_REVISION}/gates",
    LABS_DIR,
    EDITION,
    "book/canonical",
    "book/masters",
    "book/figures",
    "book/build",
    "docs/ARGESIM_Bachelor_Rechenlabor.zip",
    "docs/ARGESIM_Operatoren_Vergleichsstudie.zip",
    "docs/lehrbuch/studienbuch",
    "scripts/build_studienbuch.py",
    "scripts/build_studienbuch_kompakt.py",
    "scripts/pruefe_studienbuch_befunde.py",
    "argesim_benchmarks/solvers",
)


@dataclass(frozen=True)
class Result:
    id: str
    outcome: str
    criterion: str
    path: str
    evidence: tuple[str, ...] = ()
    pdf_page: int | None = None
    kind: str = "test"
    review_status: str | None = None


def git(root: Path, *args: str) -> bytes:
    try:
        return subprocess.run(
            ("git", *args), cwd=root, capture_output=True, check=True
        ).stdout
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"Git {' '.join(args)}: {detail or exc.returncode}") from exc


def checkout_commit(root: Path, expected: str | None) -> str:
    commit = git(root, "rev-parse", "HEAD").decode("ascii").strip()
    if expected is not None and expected != commit:
        raise ValueError(
            f"Pr\u00fcf-Commit {expected} erwartet, Checkout ist {commit}."
        )
    if git(root, "status", "--porcelain", "--untracked-files=normal", "--", *INPUTS):
        raise ValueError(
            "Bucheingaben, Pr\u00fcfquellen oder Ausgaben im Checkout sind ge\u00e4ndert."
        )
    return commit


def git_blob(root: Path, commit: str, path: str) -> bytes | None:
    if not COMMIT.fullmatch(commit):
        raise ValueError(f"Ung\u00fcltige Git-Revision: {commit}")
    if git(root, "cat-file", "-t", commit).strip() != b"commit":
        raise ValueError(f"{commit} ist kein Commit.")
    if not git(root, "ls-tree", "--full-tree", commit, "--", path):
        return None
    return git(root, "cat-file", "blob", f"{commit}:{path}")


def csv_entries(path: Path, separator: str, id_column: str, columns: set[str]):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter=separator, strict=True)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not columns | {id_column} <= set(fields):
            raise ValueError(f"Fehlende oder doppelte Spalten in {path.name}.")
        entries = {}
        for row in reader:
            ident = row.get(id_column)
            if (
                None in row
                or None in row.values()
                or not ident
                or not FINDING.fullmatch(ident)
                or ident in entries
            ):
                raise ValueError(
                    f"Ung\u00fcltige oder doppelte ID in {path.name}: {ident!r}"
                )
            entries[ident] = row
        if not entries:
            raise ValueError(f"Keine Befund-IDs in {path.name}.")
        return entries


def _check_brent_module(module: dict) -> list[str]:
    brent = module["brent"]
    bracket = module["EventBracket"]
    failures: list[str] = []
    for direction in (1, -1):
        bound = 2.0**-54
        exact = Fraction(-direction, 2**55)
        left, right = (-bound, 2.0) if direction == 1 else (-2.0, bound)

        def residual(t):
            return float(Fraction(t) - exact)

        result = brent(residual, left, right, 1.0)
        if isinstance(result, bracket):
            if (
                result.diagnosis != "time_resolution"
                or not left <= result.left <= exact <= result.right <= right
                or math.nextafter(result.left, math.inf) != result.right
                or (result.left_value, result.right_value)
                != (residual(result.left), residual(result.right))
                or result.left_value * result.right_value >= 0
            ):
                failures.append(
                    f"Probe {direction:+d} mit ung\u00fcltiger Vorzeichenklammer."
                )
        elif not math.isfinite(result):
            failures.append(
                f"Probe {direction:+d} mit nicht endlicher R\u00fcckgabe."
            )
        else:
            excess = abs(Fraction(result) - exact) - 1
            if excess > 0:
                failures.append(
                    f"Probe {direction:+d} \u00fcberschreitet xtol um {excess}."
                )
    return failures


def check_brent(root: Path) -> tuple[str, ...]:
    lab_zip = root / LAB
    unpacked = root / CORE_BRENT
    failures: list[str] = []
    checked = False
    if lab_zip.is_file():
        with ZipFile(lab_zip) as lab, tempfile.TemporaryDirectory() as directory:
            path = lab.extract("beispiele/ereignis.py", directory)
            failures.extend(_check_brent_module(runpy.run_path(path)))
            checked = True
    if unpacked.is_file():
        failures.extend(_check_brent_module(runpy.run_path(str(unpacked))))
        checked = True
    if not checked:
        raise FileNotFoundError(f"Missing Brent source: {lab_zip} and {unpacked}")
    return tuple(failures)


def attachment_keys(node, visited: set[int]) -> list[bytes]:
    node = node.get_object()
    if id(node) in visited:
        raise ValueError("Namensbaum mit wiederholtem Knoten.")
    visited.add(id(node))
    if "/Kids" in node and "/Names" not in node:
        return [
            name for child in node["/Kids"] for name in attachment_keys(child, visited)
        ]
    if "/Names" not in node or "/Kids" in node or len(node["/Names"]) % 2:
        raise ValueError("Ung\u00fcltiges Blatt im Namensbaum.")
    return [
        bytes(key) if isinstance(key, bytes) else key.original_bytes
        for key in node["/Names"][::2]
    ]


def check_pdf_names(book) -> tuple[str, ...]:
    try:
        node = book.trailer["/Root"]["/Names"]["/EmbeddedFiles"]
        keys = attachment_keys(node, set())
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        return (f"Anlagen-Namensbaum nicht lesbar: {exc}",)
    if not keys:
        return ("Der Anlagen-Namensbaum enth\u00e4lt keine Eintr\u00e4ge.",)
    inversions = sum(left >= right for left, right in zip(keys, keys[1:]))
    if inversions:
        return (
            f"{len(keys)} Schl\u00fcssel, davon {inversions} nicht aufsteigende Nachbarpaare.",
        )
    return ()


def check_volume_pdfs(root: Path, book, read_pdf=None) -> tuple[str, ...]:
    failures = list(check_pdf_names(book))
    if read_pdf is not None:
        for pdf_rel in (BAND1_PDF, BAND2_PDF, BAND3_PDF):
            pdf_path = root / pdf_rel
            if not pdf_path.is_file():
                failures.append(f"Fehlendes Teilband-PDF: {pdf_rel}")
                continue
            vol_book = read_pdf(pdf_path)
            if not getattr(vol_book, "pages", ()):
                failures.append(f"Teilband-PDF ohne Seiten: {pdf_rel}")
            if not getattr(vol_book, "outline", ()):
                failures.append(f"Teilband-PDF ohne Gliederung: {pdf_rel}")
            trailer = getattr(vol_book, "trailer", None)
            if isinstance(trailer, dict):
                root_obj = trailer.get("/Root", {})
                names_obj = (
                    root_obj.get("/Names", {}) if isinstance(root_obj, dict) else {}
                )
                if isinstance(names_obj, dict) and "/EmbeddedFiles" in names_obj:
                    for msg in check_pdf_names(vol_book):
                        failures.append(f"{pdf_rel}: {msg}")
    return tuple(failures)


def check_measurement_sources(root: Path) -> tuple[str, ...]:
    failures = []
    base_dir = root / CODANO
    rel_dir = CODANO
    if not base_dir.is_dir() and (root / CODANO_LAB).is_dir():
        base_dir = root / CODANO_LAB
        rel_dir = CODANO_LAB
    for filename, script in (
        ("saite_tfno_messung.json", "saite_tfno.py"),
        ("messung.json", "austausch.py"),
        ("messung_kapazitaet.json", "austausch.py"),
    ):
        data = json.loads((base_dir / filename).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            failures.append(f"{filename} enth\u00e4lt kein JSON-Objekt.")
            continue
        commit = data.get("source_commit")
        if not isinstance(commit, str) or not COMMIT.fullmatch(commit):
            failures.append(f"{filename} hat keinen vollst\u00e4ndigen source_commit.")
            continue
        content = git_blob(root, commit, f"{rel_dir}/{script}")
        if content is None and rel_dir != CODANO:
            content = git_blob(root, commit, f"{CODANO}/{script}")
        if content is None and rel_dir != CODANO_LAB:
            content = git_blob(root, commit, f"{CODANO_LAB}/{script}")
        if content is None:
            failures.append(f"{filename} nennt {commit[:8]}, dort fehlt {script}.")
        elif data.get("source_script_sha256") != sha256(content).hexdigest():
            failures.append(f"{filename} hat keinen passenden source_script_sha256.")
    return tuple(failures)


def book_pages(book) -> dict[str, int]:
    """Derive physical page numbers from unique PDF outline titles."""
    hits: dict[str, list[int]] = {}
    stack = list(book.outline)
    while stack:
        entry = stack.pop()
        if isinstance(entry, list):
            stack.extend(entry)
        else:
            page = book.get_destination_page_number(entry)
            if page is not None and page >= 0:
                hits.setdefault(str(entry.title), []).append(page + 1)
    return {title: pages[0] for title, pages in hits.items() if len(pages) == 1}


def _lookup_page(pages: dict[str, int], *candidates: str) -> int | None:
    for title in candidates:
        if title in pages:
            return pages[title]
    for title, page in pages.items():
        if any(cand in title for cand in candidates):
            return page
    return None


def finding_checks(root: Path, book, read_pdf=None) -> list[Result]:
    pages = book_pages(book)
    checks = (
        (
            "R90-K-01",
            "Exakte Brent-Toleranz in beiden Rundungsrichtungen",
            LAB,
            (
                "Wie Brent die Klammer schlie\u00dft",
                "Ereignislokalisierung und hybride Solver",
            ),
            "Beide exakten Gegenproben sind erf\u00fcllt.",
            lambda: check_brent(root),
        ),
        (
            "R90-PDF-01",
            "Streng aufsteigende PDF-Anlagenschl\u00fcssel und Teilband-PDFs",
            PDF,
            (
                "Rechenlabor zur Gesamtausgabe",
                "Reproduzierbarkeit, Rechenstand und Literaturverzeichnis",
            ),
            "Alle Anlagenschl\u00fcssel und Band-I-III-PDFs sind gepr\u00fcft.",
            lambda: check_volume_pdfs(root, book, read_pdf=read_pdf),
        ),
        (
            "R91-LAB-01",
            "Quell-Commit und Skript-Hash der Operator-Messdateien",
            CODANO,
            (
                "9.43 \u00b7 Was bleibt bei \u00e4hnlicher Modellgr\u00f6\u00dfe?",
                "Neural Operators im Vergleich",
            ),
            "Die drei Messdateien verweisen auf vorhandene Skripte mit identischem Hash.",
            lambda: check_measurement_sources(root),
        ),
    )
    results = []
    for ident, criterion, path, titles, passed, check in checks:
        try:
            problems = check()
            result = Result(
                ident,
                "fail" if problems else "pass",
                criterion,
                path,
                problems or (passed,),
            )
        except (ArithmeticError, OSError, ValueError, KeyError, BadZipFile) as exc:
            result = Result(ident, "error", criterion, path, (str(exc),))
        results.append(replace(result, pdf_page=_lookup_page(pages, *titles)))
    return results


def grand_revision_checks(root: Path) -> list[Result]:
    """Verify v10.0 canonical volumes, labs/, and docs/quality/grand_revision state."""
    rev_dir = root / GRAND_REVISION
    findings_json = rev_dir / "findings_db.json"
    if not findings_json.is_file():
        return []

    results: list[Result] = []
    try:
        fdb = json.loads(findings_json.read_text(encoding="utf-8"))
        allowed_statuses = {"verified", "blocked"}
        open_p0 = [
            f["finding_id"]
            for f in fdb.get("findings", [])
            if f.get("severity") == "P0" and f.get("status") not in allowed_statuses
        ]
        results.append(
            Result(
                "V10-FINDINGS-P0",
                "fail" if open_p0 else "pass",
                "Keine offenen P0-Befunde in docs/quality/grand_revision",
                f"{GRAND_REVISION}/findings_db.json",
                tuple(f"Offener P0-Befund: {fid}" for fid in open_p0)
                or ("Alle P0-Befunde geschlossen (verified/blocked).",),
            )
        )
        open_all = [
            f["finding_id"]
            for f in fdb.get("findings", [])
            if f.get("status") not in allowed_statuses
        ]
        results.append(
            Result(
                "V10-FINDINGS-ALL",
                "fail" if open_all else "pass",
                "Alle Befunde in docs/quality/grand_revision verifiziert oder blockiert",
                f"{GRAND_REVISION}/findings_db.json",
                tuple(f"Nicht verifizierter Befund: {fid}" for fid in open_all[:25])
                + ((f"... und {len(open_all) - 25} weitere.",) if len(open_all) > 25 else ())
                or ("Alle Befunde geschlossen (verified/blocked).",),
            )
        )
    except (OSError, ValueError, KeyError) as exc:
        results.append(
            Result(
                "V10-FINDINGS-P0",
                "error",
                "Keine offenen P0-Befunde in docs/quality/grand_revision",
                f"{GRAND_REVISION}/findings_db.json",
                (str(exc),),
            )
        )

    cov_json = rev_dir / "coverage_summary.json"
    if cov_json.is_file():
        try:
            cov = json.loads(cov_json.read_text(encoding="utf-8"))
            total = int(cov.get("total_units", 0))
            ok = total >= 650
            results.append(
                Result(
                    "V10-COVERAGE-01",
                    "pass" if ok else "fail",
                    "Vollstaendige v10.0-Coverage-Matrix (>= 650 Einheiten)",
                    f"{GRAND_REVISION}/coverage_summary.json",
                    (f"{total} Coverage-Einheiten geprueft.",),
                )
            )
        except (OSError, ValueError, KeyError) as exc:
            results.append(
                Result(
                    "V10-COVERAGE-01",
                    "error",
                    "Vollstaendige v10.0-Coverage-Matrix (>= 650 Einheiten)",
                    f"{GRAND_REVISION}/coverage_summary.json",
                    (str(exc),),
                )
            )

    labs_root = root / LABS_DIR
    if labs_root.is_dir():
        lab_dirs = sorted(
            p for p in labs_root.iterdir() if p.is_dir() and not p.name.startswith("_")
        )
        missing_eval = [p.name for p in lab_dirs if not (p / "evaluate.py").is_file()]
        ok = len(lab_dirs) == 20 and not missing_eval
        ev = (
            (f"Labore: {len(lab_dirs)}, fehlendes evaluate.py: {missing_eval}",)
            if not ok
            else (f"Alle {len(lab_dirs)} Rechenlabore unter labs/ verfuegbar.",)
        )
        results.append(
            Result(
                "V10-LABS-01",
                "pass" if ok else "fail",
                "Vollstaendige 11-teilige Rechenlabore unter labs/",
                LABS_DIR,
                ev,
            )
        )

    return results


def archive_entries(root: Path, read_pdf) -> list[Result]:
    rows = csv_entries(
        root / ARCHIVES,
        ",",
        "id",
        {
            "status",
            "aktuelle_seite",
            "ausgabe",
            "seitenart",
            "archivseiten",
            "archivlinks",
        },
    )
    expected = csv_entries(root / ARCHIVE_INVENTORY, ",", "id", {"status"})
    for ident, row in expected.items():
        if row["status"] not in ARCHIVE_STATUSES:
            raise ValueError(
                f"Ung\u00fcltiger Soll-Archivstatus f\u00fcr {ident}: {row['status']!r}"
            )
    page_counts: dict[tuple[str, str], int | None] = {}
    results = [
        Result(
            ident,
            "fail",
            "Archivfundstelle",
            ARCHIVES,
            ("Pflicht-ID fehlt im Archivregister.",),
            kind="archive",
            review_status=expected[ident]["status"],
        )
        for ident in sorted(expected.keys() - rows.keys())
    ]
    for ident, row in rows.items():
        path = ARCHIVE_PATHS.get(row["seitenart"])
        commit = row["ausgabe"]
        result = Result(
            ident,
            "pass",
            "Archivfundstelle",
            ARCHIVES,
            kind="archive",
            review_status=row["status"],
        )
        if ident not in expected:
            results.append(
                replace(
                    result,
                    outcome="fail",
                    evidence=("ID fehlt in der Archiv-Soll-Liste.",),
                )
            )
            continue
        if row["status"] != expected[ident]["status"]:
            results.append(
                replace(
                    result,
                    outcome="fail",
                    evidence=(
                        f"Archivstatus weicht vom Soll ab: {expected[ident]['status']}.",
                    ),
                )
            )
            continue
        pages = [page.strip() for page in row["archivseiten"].split(",")]
        try:
            if (
                not path
                or not COMMIT.fullmatch(commit)
                or row["aktuelle_seite"]
                or any(not re.fullmatch(r"[1-9][0-9]*", p) for p in pages)
                or len(pages) != len(set(pages))
            ):
                results.append(
                    replace(
                        result,
                        outcome="fail",
                        evidence=("Ung\u00fcltige Archivdaten.",),
                    )
                )
                continue
            links = tuple(
                f"{GITHUB}/blob/{commit}/{path}?raw=true#page={p}" for p in pages
            )
            if set(row["archivlinks"].split()) != set(links):
                results.append(
                    replace(
                        result,
                        outcome="fail",
                        evidence=(
                            "Archivlinks weichen von Commit, Pfad oder Seiten ab.",
                        ),
                    )
                )
                continue
            key = (commit, path)
            if key not in page_counts:
                data = git_blob(root, commit, path)
                page_counts[key] = (
                    len(read_pdf(io.BytesIO(data)).pages) if data is not None else None
                )
            count = page_counts[key]
            if count is None or any(int(page) > count for page in pages):
                results.append(
                    replace(
                        result,
                        outcome="fail",
                        evidence=("Archiv-PDF oder angegebene Seite fehlt.", *links),
                    )
                )
                continue
            results.append(replace(result, evidence=links))
        except (OSError, ValueError) as exc:
            results.append(replace(result, outcome="error", evidence=(str(exc),)))
    return results


def coverage(
    root: Path, worklist: Path | None, commit: str
) -> tuple[str, dict[str, Result]]:
    if worklist is None:
        return commit, {
            path.stem: Result(
                path.stem,
                "manual",
                "Fachlicher Einzelbeleg",
                path.relative_to(root).as_posix(),
                kind="manual",
            )
            for path in sorted((root / REVIEW_NOTES).glob("*.md"))
            if FINDING.fullmatch(path.stem)
        }
    rows = csv_entries(worklist, ";", "ID", {"Ausgabe"})
    revisions = {row["Ausgabe"] for row in rows.values()}
    if len(revisions) != 1 or not re.fullmatch(
        r"[a-f0-9]{8}|[a-f0-9]{40}", next(iter(revisions))
    ):
        raise ValueError(
            "Die Arbeitsliste muss genau eine hexadezimale Ausgabe bezeichnen."
        )
    revision = (
        git(root, "rev-parse", "--verify", f"{next(iter(revisions))}^{{commit}}")
        .decode("ascii")
        .strip()
    )
    git(root, "merge-base", "--is-ancestor", revision, commit)
    return revision, {
        ident: Result(
            ident,
            "manual",
            "Kein automatisches Abnahmekriterium registriert",
            "",
            kind="manual",
            review_status=row.get("Aussageart / Delta") or None,
        )
        for ident, row in rows.items()
    }


def run_audit(
    root: Path, expected: str | None, worklist: Path | None, read_pdf
) -> dict:
    commit = checkout_commit(root, expected)
    subprocess.run(
        [sys.executable, str(root / "scripts/build_studienbuch.py"), "--check"],
        cwd=root,
        check=True,
    )
    manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    source_revision, results = coverage(root, worklist, commit)
    book = read_pdf(root / PDF)
    for result in (
        *finding_checks(root, book, read_pdf=read_pdf),
        *archive_entries(root, read_pdf),
        *grand_revision_checks(root),
    ):
        previous = results.get(result.id)
        if previous is not None:
            if previous.kind != "manual":
                raise ValueError(f"Befund doppelt registriert: {result.id}")
            if result.review_status is None:
                result = replace(result, review_status=previous.review_status)
        results[result.id] = result
    checkout_commit(root, commit)
    counts = Counter(result.outcome for result in results.values())
    return {
        "schema_version": 1,
        "commit": commit,
        "edition": manifest["edition"],
        "pdf_path": PDF,
        "pdf_sha256": manifest["outputs_sha256"][Path(PDF).name],
        "coverage_source": "arbeitsliste" if worklist is not None else "repository",
        "coverage_revision": source_revision,
        "counts": {
            state: counts[state] for state in ("pass", "fail", "error", "manual")
        },
        "results": [asdict(results[ident]) for ident in sorted(results)],
    }


def exit_status(report: dict, strict: bool) -> int:
    counts = report["counts"]
    if counts["error"]:
        return 2
    return int(strict and bool(counts["fail"]))


def write_report(report: dict, output: Path | None) -> None:
    data = json.dumps(report, ensure_ascii=True, indent=2) + "\n"
    if output is None:
        print(data, end="")
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        staged = Path(directory) / output.name
        staged.write_text(data, encoding="utf-8")
        staged.replace(output)
    counts = report["counts"]
    print(f"### Lehrbuchbefunde ({report['edition']}) - `{report['commit'][:8]}`\n")
    archived = sum(
        item["kind"] == "archive" and item["outcome"] == "pass"
        for item in report["results"]
    )
    print(
        f"{counts['pass']} bestanden, {counts['fail']} fehlgeschlagen, "
        f"{counts['error']} Prueffehler, {counts['manual']} fachliche Belege\n"
    )
    print(f"Bestaetigte Archivfundstellen: {archived}\n")
    for result in report["results"]:
        if result["outcome"] in {"fail", "error"}:
            evidence = " ".join(result["evidence"])
            print(f"- `{result['id']}`: {result['criterion']}. {evidence}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--expected-commit",
        help="Pruefung auf diesen vollstaendigen Git-SHA begrenzen",
    )
    parser.add_argument(
        "--arbeitsliste",
        type=Path,
        help="Optionale lokale CSV mit Altbefund-IDs",
    )
    parser.add_argument(
        "--output", type=Path, help="JSON-Bericht in diese Datei schreiben"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exitcode 1 bei fehlgeschlagenem Abnahmetest",
    )
    args = parser.parse_args()
    try:
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
    except ImportError:
        print("Fuer die Befundpruefung wird pypdf benoetigt.", file=sys.stderr)
        return 2
    try:
        report = run_audit(ROOT, args.expected_commit, args.arbeitsliste, PdfReader)
        write_report(report, args.output)
    except (
        OSError,
        ValueError,
        KeyError,
        csv.Error,
        PdfReadError,
        subprocess.CalledProcessError,
    ) as exc:
        print(f"Befundpruefung abgebrochen: {exc}", file=sys.stderr)
        return 2
    return exit_status(report, args.strict)


if __name__ == "__main__":
    sys.exit(main())
