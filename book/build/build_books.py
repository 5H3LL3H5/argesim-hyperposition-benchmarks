"""Canonical single-source XeLaTeX + BibTeX book builder for ARGESIM volumes."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MASTERS_DIR = ROOT / "book" / "masters"
DEFAULT_OUTPUT_DIR = ROOT / "docs"
DOCKER_BOOK_IMAGE = "argesim-book-toolchain:trixie"
DETERMINISTIC_EPOCH = "1795651200"

VOLUME_TARGETS: dict[str, tuple[str, str]] = {
    "band1": ("band1_grundlagen.tex", "ARGESIM_Band_I_Grundlagen.pdf"),
    "band2": ("band2_solvertechnik.tex", "ARGESIM_Band_II_Solvertechnik.pdf"),
    "band3": ("band3_anwendungen.tex", "ARGESIM_Band_III_Anwendungen.pdf"),
    "gesamtausgabe": ("gesamtausgabe.tex", "ARGESIM_SOLVER_STUDY.pdf"),
}

FORBIDDEN_LOG_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("undefined_references", re.compile(r"undefined references", re.IGNORECASE)),
    ("undefined_reference_line", re.compile(r"LaTeX Warning: Reference `[^']+' on page \d+ undefined")),
    ("undefined_citation", re.compile(r"(?:LaTeX|Package natbib) Warning: Citation `[^']+' on page \d+ undefined")),
    ("undefined_citations_summary", re.compile(r"There were undefined citations", re.IGNORECASE)),
    ("multiply_defined", re.compile(r"multiply[- ]defined", re.IGNORECASE)),
    ("missing_character", re.compile(r"Missing character:")),
    ("rerun_crossrefs", re.compile(r"Rerun to get cross-references")),
    ("rerun_outlines", re.compile(r"Rerun to get outlines")),
    ("labels_changed", re.compile(r"Label\(s\) may have changed")),
)

LEAK_RE = re.compile(
    r'(\\"[aouAOU]|\{\\ss\}|\\ss\{\}|Undefined control sequence)'
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _has_native_toolchain() -> bool:
    required = ("xelatex", "bibtex", "xdvipdfmx", "pdftotext")
    return all(shutil.which(cmd) for cmd in required)


def _has_docker_toolchain(image: str = DOCKER_BOOK_IMAGE) -> bool:
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return False
    proc = subprocess.run(
        [docker_bin, "image", "inspect", image],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0


def _build_container_script() -> str:
    return r"""
import hashlib, json, os, re, shutil, subprocess, sys, unicodedata
from pathlib import Path

work_root = Path(sys.argv[1])
master_rel = sys.argv[2]
out_pdf = Path(sys.argv[3])
require_umlauts = sys.argv[4] == "1"

master_src = work_root / master_rel
if not master_src.is_file():
    print(json.dumps({"status": "fail", "error": f"Missing master: {master_src}"}))
    sys.exit(1)

stage = out_pdf.parent
stage.mkdir(parents=True, exist_ok=True)
stem = master_src.stem
stage_tex = stage / master_src.name
shutil.copyfile(master_src, stage_tex)

texinputs = ":".join([
    str(stage),
    str(work_root / "book" / "canonical") + "//",
    str(work_root / "book" / "figures") + "//",
    str(work_root / "book" / "masters") + "//",
    str(work_root) + "//",
    "",
])
bibinputs = ":".join([
    str(stage),
    str(work_root / "book" / "canonical") + "//",
    str(work_root) + "//",
    "",
])
env = {
    **os.environ,
    "TZ": "UTC",
    "SOURCE_DATE_EPOCH": os.environ.get("SOURCE_DATE_EPOCH", "1795651200"),
    "FORCE_SOURCE_DATE": "1",
    "TEXINPUTS": texinputs,
    "BIBINPUTS": bibinputs,
    "BSTINPUTS": bibinputs,
}

def run_cmd(cmd):
    return subprocess.run(
        cmd, cwd=stage, env=env, capture_output=True, text=True, check=False
    )

def snapshot_aux():
    parts = []
    for ext in (".aux", ".toc", ".out", ".lof", ".lot"):
        p = stage / f"{stem}{ext}"
        if p.is_file():
            parts.append(ext.encode() + b":" + hashlib.sha256(p.read_bytes()).digest())
    return b"|".join(parts)

# Pass 1
proc = run_cmd(["xelatex", "-no-pdf", "-halt-on-error", "-interaction=nonstopmode", stage_tex.name])
if proc.returncode != 0:
    print(json.dumps({"status": "fail", "stage": "xelatex_pass1", "log_tail": proc.stdout[-4000:]}))
    sys.exit(1)

# Run bibtex if citations or bibdata exist in .aux
aux_path = stage / f"{stem}.aux"
aux_text = aux_path.read_text(encoding="utf-8", errors="replace") if aux_path.is_file() else ""
bibtex_issues = []
if "\\bibdata{" in aux_text or "\\citation{" in aux_text:
    bproc = run_cmd(["bibtex", stem])
    b_out = (bproc.stdout or "") + "\n" + (bproc.stderr or "")
    if bproc.returncode != 0:
        print(json.dumps({"status": "fail", "stage": "bibtex", "log_tail": b_out[-4000:]}))
        sys.exit(1)
    for line in b_out.splitlines():
        if line.startswith("Warning--") or "I didn't find a database entry" in line:
            bibtex_issues.append(line.strip())

# Subsequent xelatex passes until .aux/.toc/.out stabilize
prev_state = snapshot_aux()
last_proc = proc
passes = 1
for idx in range(5):
    last_proc = run_cmd(["xelatex", "-no-pdf", "-halt-on-error", "-interaction=nonstopmode", stage_tex.name])
    passes += 1
    if last_proc.returncode != 0:
        print(json.dumps({"status": "fail", "stage": f"xelatex_pass{passes}", "log_tail": last_proc.stdout[-4000:]}))
        sys.exit(1)
    cur_state = snapshot_aux()
    if cur_state == prev_state and idx >= 1:
        break
    prev_state = cur_state
else:
    print(json.dumps({"status": "fail", "stage": "stabilize", "error": "Auxiliary files did not stabilize after 6 passes"}))
    sys.exit(1)

log_path = stage / f"{stem}.log"
log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else last_proc.stdout

xproc = run_cmd(["xdvipdfmx", "-q", "-o", str(out_pdf.name), f"{stem}.xdv"])
if xproc.returncode != 0 or not out_pdf.is_file():
    print(json.dumps({"status": "fail", "stage": "xdvipdfmx", "error": xproc.stderr or xproc.stdout}))
    sys.exit(1)

# Normalize trailer ID via PyMuPDF if installed for deterministic output
pymupdf_info = None
try:
    import pymupdf
    tmp_norm = stage / f"{stem}.norm.pdf"
    with pymupdf.open(out_pdf) as doc:
        doc.xref_set_key(-1, "ID", "null")
        ident = hashlib.sha256(doc.tobytes(no_new_id=True)).hexdigest()[:32]
        doc.xref_set_key(-1, "ID", f"[<{ident}><{ident}>]")
        doc.save(tmp_norm, garbage=4, deflate=True, no_new_id=True)
    tmp_norm.replace(out_pdf)
    with pymupdf.open(out_pdf) as doc:
        toc = doc.get_toc()
        oob = 0
        oob_details = []
        non_nfc_pages = []
        for page in doc:
            rect = page.rect
            for blk in page.get_text("blocks"):
                x0, y0, x1, y1 = blk[:4]
                txt = str(blk[4]) if len(blk) > 4 else ""
                if txt.strip() and (x0 < rect.x0 - 2.0 or y0 < rect.y0 - 2.0 or x1 > rect.x1 + 2.0 or y1 > rect.y1 + 2.0):
                    oob += 1
                    if len(oob_details) < 5:
                        oob_details.append({
                            "page": page.number + 1,
                            "bbox": [round(float(v), 1) for v in (x0, y0, x1, y1)],
                            "page_rect": [round(float(v), 1) for v in (rect.x0, rect.y0, rect.x1, rect.y1)],
                            "text": " ".join(txt.split())[:120],
                        })
            pt = page.get_text()
            if unicodedata.normalize("NFC", pt) != pt:
                non_nfc_pages.append(page.number + 1)
        pymupdf_info = {
            "pages": len(doc),
            "toc_entries": len(toc),
            "out_of_bounds_blocks": oob,
            "out_of_bounds_details": oob_details,
            "non_nfc_pages": non_nfc_pages,
        }
except ImportError:
    pass

# Text-layer extraction check via pdftotext
tproc = subprocess.run(["pdftotext", str(out_pdf), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
text_raw = tproc.stdout
text_nfc = unicodedata.normalize("NFC", text_raw)
umlauts = {ch: text_nfc.count(ch) for ch in ("\u00e4", "\u00f6", "\u00fc", "\u00df", "\u00c4", "\u00d6", "\u00dc")}

print(json.dumps({
    "status": "ok",
    "passes": passes,
    "bibtex_issues": bibtex_issues,
    "log_text": log_text,
    "pdftotext_rc": tproc.returncode,
    "replacement_chars": text_raw.count("\ufffd"),
    "nfc_clean": text_raw == text_nfc,
    "umlaut_counts": umlauts,
    "text_sample_leaks": re.findall(r'(\\"[aouAOU]|\{\\ss\}|\\ss\{\}|Undefined control sequence)', text_raw),
    "pymupdf": pymupdf_info,
    "require_umlauts": require_umlauts,
}))
"""


def _validate_build_payload(
    payload: dict[str, Any],
    *,
    require_german_umlauts: bool,
) -> list[str]:
    errors: list[str] = []
    if payload.get("status") != "ok":
        err = payload.get("error") or payload.get("log_tail") or "Unknown build failure"
        return [f"Build failed at stage={payload.get('stage')}: {err}"]

    if payload.get("bibtex_issues"):
        errors.append(f"BibTeX warnings/errors: {payload['bibtex_issues']}")

    log_text = str(payload.get("log_text") or "")
    for name, pattern in FORBIDDEN_LOG_PATTERNS:
        if pattern.search(log_text):
            errors.append(f"XeLaTeX log check failed ({name})")

    if payload.get("pdftotext_rc", 1) != 0:
        errors.append("pdftotext returned non-zero exit code")
    if payload.get("replacement_chars", 0) > 0:
        errors.append(f"Found {payload['replacement_chars']} U+FFFD replacement chars in PDF")
    if not payload.get("nfc_clean", False):
        errors.append("Extracted PDF text is not NFC-normalized")
    if payload.get("text_sample_leaks"):
        errors.append(f"Literal TeX escapes leaked into PDF: {sorted(set(payload['text_sample_leaks']))}")
    if require_german_umlauts and sum((payload.get("umlaut_counts") or {}).values()) == 0:
        errors.append("Expected German umlauts in PDF text layer, found 0")

    pymupdf_info = payload.get("pymupdf")
    if isinstance(pymupdf_info, dict):
        if pymupdf_info.get("out_of_bounds_blocks", 0) > 0:
            details = pymupdf_info.get("out_of_bounds_details") or []
            errors.append(
                f"PyMuPDF found {pymupdf_info['out_of_bounds_blocks']} text block(s) outside page MediaBox: {details}"
            )
        if pymupdf_info.get("non_nfc_pages"):
            errors.append(f"PyMuPDF found non-NFC pages: {pymupdf_info['non_nfc_pages']}")

    return errors


def compile_master(
    master_path: Path,
    output_pdf: Path,
    *,
    work_root: Path = ROOT,
    use_docker: bool | None = None,
    docker_image: str = DOCKER_BOOK_IMAGE,
    require_german_umlauts: bool = True,
) -> dict[str, Any]:
    """Compile a single canonical LaTeX master into a verified PDF."""
    resolved_root = work_root.resolve()
    resolved_master = master_path.resolve()
    if not resolved_master.is_file():
        return {"status": "fail", "master": str(master_path), "errors": ["Master .tex not found"]}

    try:
        master_rel = resolved_master.relative_to(resolved_root).as_posix()
    except ValueError as exc:
        return {
            "status": "fail",
            "master": str(master_path),
            "errors": [f"Master must reside inside work_root ({resolved_root}): {exc}"],
        }

    native_ok = _has_native_toolchain()
    docker_ok = _has_docker_toolchain(docker_image)

    if use_docker is True and not docker_ok:
        return {
            "status": "env_blocker",
            "master": master_rel,
            "errors": [f"Docker image {docker_image} is unavailable"],
        }
    if use_docker is False and not native_ok:
        return {
            "status": "env_blocker",
            "master": master_rel,
            "errors": ["Native xelatex/bibtex/xdvipdfmx/pdftotext toolchain is unavailable"],
        }
    run_in_docker = (use_docker is True) or (use_docker is None and not native_ok)
    if run_in_docker and not docker_ok:
        return {
            "status": "env_blocker",
            "master": master_rel,
            "errors": [f"Neither native TeX nor Docker image {docker_image} is available"],
        }

    script = _build_container_script()
    output_pdf.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="argesim-book-build-") as tmp_dir:
        stage_dir = Path(tmp_dir)
        pdf_name = output_pdf.name
        if run_in_docker:
            docker_bin = shutil.which("docker") or "docker"
            cmd = [
                docker_bin,
                "run",
                "--rm",
                "--user",
                f"{os.getuid()}:{os.getgid()}",
                "-e",
                f"SOURCE_DATE_EPOCH={DETERMINISTIC_EPOCH}",
                "-v",
                f"{resolved_root}:/work:ro",
                "-v",
                f"{stage_dir}:/stage:rw",
                "-w",
                "/stage",
                docker_image,
                "python3",
                "-c",
                script,
                "/work",
                master_rel,
                f"/stage/{pdf_name}",
                "1" if require_german_umlauts else "0",
            ]
        else:
            cmd = [
                sys.executable,
                "-c",
                script,
                str(resolved_root),
                master_rel,
                str(stage_dir / pdf_name),
                "1" if require_german_umlauts else "0",
            ]

        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        raw_out = (proc.stdout or "").strip()
        try:
            payload = json.loads(raw_out.splitlines()[-1]) if raw_out else {}
        except json.JSONDecodeError:
            payload = {
                "status": "fail",
                "stage": "runner",
                "error": f"Invalid builder JSON output (rc={proc.returncode}): {raw_out[-1000:]} {proc.stderr[-1000:]}",
            }

        errors = _validate_build_payload(
            payload, require_german_umlauts=require_german_umlauts
        )
        staged_pdf = stage_dir / pdf_name
        if not errors and not staged_pdf.is_file():
            errors.append(f"Expected output PDF was not produced: {staged_pdf}")

        if errors:
            return {
                "status": "fail",
                "master": master_rel,
                "output_pdf": output_pdf.as_posix(),
                "errors": errors,
                "passes": payload.get("passes"),
            }

        pdf_bytes = staged_pdf.read_bytes()
        tmp_dest = output_pdf.with_suffix(".pdf.tmp")
        tmp_dest.write_bytes(pdf_bytes)
        tmp_dest.replace(output_pdf)

        overfull_count = len(
            re.findall(r"Overfull \\hbox", str(payload.get("log_text") or ""))
        )
        return {
            "status": "pass",
            "master": master_rel,
            "output_pdf": output_pdf.as_posix(),
            "sha256": _sha256_bytes(pdf_bytes),
            "size_bytes": len(pdf_bytes),
            "passes": payload.get("passes"),
            "overfull_hbox_count": overfull_count,
            "umlaut_counts": payload.get("umlaut_counts"),
            "pymupdf": payload.get("pymupdf"),
        }


def build_books(
    *,
    masters_dir: Path = DEFAULT_MASTERS_DIR,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    volumes: list[str] | None = None,
    use_docker: bool | None = None,
    require_all: bool = False,
    require_german_umlauts: bool = True,
) -> tuple[int, dict[str, Any]]:
    """Build all present canonical volume masters into output_dir."""
    selected = volumes or list(VOLUME_TARGETS.keys())
    results: list[dict[str, Any]] = []
    skipped: list[str] = []

    for vol in selected:
        if vol not in VOLUME_TARGETS:
            raise ValueError(f"Unknown volume '{vol}'. Expected one of {list(VOLUME_TARGETS)}")
        tex_name, pdf_name = VOLUME_TARGETS[vol]
        master_path = masters_dir / tex_name
        if not master_path.is_file():
            if require_all or volumes is not None:
                results.append(
                    {
                        "volume": vol,
                        "status": "fail",
                        "master": master_path.as_posix(),
                        "errors": [f"Requested master not found: {master_path}"],
                    }
                )
            else:
                skipped.append(vol)
            continue
        res = compile_master(
            master_path,
            output_dir / pdf_name,
            work_root=ROOT,
            use_docker=use_docker,
            require_german_umlauts=require_german_umlauts,
        )
        res["volume"] = vol
        results.append(res)

    if any(r["status"] == "env_blocker" for r in results):
        code = 2
        status = "ENV_BLOCKER"
    elif any(r["status"] == "fail" for r in results):
        code = 1
        status = "FAIL"
    else:
        code = 0
        status = "PASS"

    return code, {
        "status": status,
        "exit_code": code,
        "masters_dir": masters_dir.as_posix(),
        "output_dir": output_dir.as_posix(),
        "built": results,
        "skipped_absent": skipped,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--masters-dir",
        type=Path,
        default=DEFAULT_MASTERS_DIR,
        help="Directory containing canonical master .tex files",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for compiled output PDFs",
    )
    parser.add_argument(
        "--volume",
        action="append",
        choices=tuple(VOLUME_TARGETS.keys()),
        default=None,
        help="Specific volume(s) to build (default: all existing masters)",
    )
    parser.add_argument(
        "--require-all",
        action="store_true",
        help="Fail if any of the 4 canonical masters is missing",
    )
    parser.add_argument(
        "--no-docker",
        action="store_true",
        help="Require native xelatex/bibtex/xdvipdfmx instead of Docker",
    )
    parser.add_argument(
        "--docker",
        action="store_true",
        help="Force Docker toolchain even if native xelatex is installed",
    )
    parser.add_argument(
        "--no-require-german-umlauts",
        action="store_true",
        help="Disable checking for German umlauts in PDF text layer",
    )
    parser.add_argument(
        "--smoke-master",
        type=Path,
        default=None,
        help="Compile a single custom master .tex path for smoke testing",
    )
    parser.add_argument(
        "--smoke-out",
        type=Path,
        default=None,
        help="Output PDF path when using --smoke-master",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)

    use_docker: bool | None = None
    if args.docker:
        use_docker = True
    elif args.no_docker:
        use_docker = False

    if args.smoke_master is not None:
        out_pdf = args.smoke_out or (args.output_dir / (args.smoke_master.stem + ".pdf"))
        res = compile_master(
            args.smoke_master,
            out_pdf,
            work_root=ROOT,
            use_docker=use_docker,
            require_german_umlauts=not args.no_require_german_umlauts,
        )
        code = 0 if res["status"] == "pass" else (2 if res["status"] == "env_blocker" else 1)
        report: dict[str, Any] = {"status": res["status"].upper(), "exit_code": code, "built": [res]}
    else:
        code, report = build_books(
            masters_dir=args.masters_dir.resolve(),
            output_dir=args.output_dir.resolve(),
            volumes=args.volume,
            use_docker=use_docker,
            require_all=args.require_all,
            require_german_umlauts=not args.no_require_german_umlauts,
        )

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"Book build {report['status']} (built={len(report['built'])}, "
            f"skipped={report.get('skipped_absent', [])})"
        )
        for item in report["built"]:
            if item["status"] == "pass":
                print(
                    f"  [PASS] {item['master']} -> {item['output_pdf']} "
                    f"({item['passes']} passes, sha256={item['sha256'][:12]})"
                )
            else:
                print(
                    f"  [{item['status'].upper()}] {item['master']}: {item.get('errors')}",
                    file=sys.stderr,
                )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
