"""Rasterize PDF pages and run automated visual/bounding/text-layer checks."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unicodedata
import zlib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DOCKER_IMAGE = "argesim-book-toolchain:trixie"

LEAK_PATTERNS = (
    r'\\"a',
    r'\\"o',
    r'\\"u',
    r'\\"A',
    r'\\"O',
    r'\\"U',
    r"\{\\ss\}",
    r"\\ss\{\}",
    r"Undefined control sequence",
)
LEAK_RE = re.compile("|".join(LEAK_PATTERNS))


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _analyze_png_pixels(png_path: Path, border_px: int = 2) -> dict[str, Any]:
    """Decode an 8-bit PNG with stdlib zlib and compute ink/clipping metrics."""
    raw = png_path.read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a valid PNG file: {png_path}")
    pos = 8
    width = 0
    height = 0
    bit_depth = 0
    color_type = 0
    idat_chunks: list[bytes] = []
    while pos + 8 <= len(raw):
        length = struct.unpack(">I", raw[pos : pos + 4])[0]
        ctype = raw[pos + 4 : pos + 8]
        cdata = raw[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(
                ">IIBBBBB", cdata
            )
            if bit_depth != 8 or interlace != 0:
                return {
                    "width": width,
                    "height": height,
                    "skipped_reason": f"unsupported bit_depth={bit_depth} interlace={interlace}",
                }
        elif ctype == b"IDAT":
            idat_chunks.append(cdata)
        elif ctype == b"IEND":
            break

    channels_map = {0: 1, 2: 3, 4: 2, 6: 4}
    if color_type not in channels_map:
        return {
            "width": width,
            "height": height,
            "skipped_reason": f"unsupported color_type={color_type}",
        }
    bpp = channels_map[color_type]
    stride = width * bpp
    decompressed = zlib.decompress(b"".join(idat_chunks))
    if len(decompressed) < height * (stride + 1):
        raise ValueError(f"Truncated PNG IDAT stream in {png_path}")

    prev = bytearray(stride)
    ink_pixels = 0
    edge_ink_pixels = 0
    total_pixels = width * height
    threshold = 245

    try:
        import numpy as _np
    except ImportError:
        _np = None

    offset = 0
    for y in range(height):
        ftype = decompressed[offset]
        offset += 1
        row = bytearray(decompressed[offset : offset + stride])
        offset += stride
        if ftype == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:
            if _np is not None:
                arr = _np.frombuffer(row, dtype=_np.uint8)
                arr += _np.frombuffer(prev, dtype=_np.uint8)
            else:
                for i in range(stride):
                    row[i] = (row[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up = prev[i]
                up_left = prev[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(left, up, up_left)) & 0xFF
        elif ftype != 0:
            return {
                "width": width,
                "height": height,
                "skipped_reason": f"unsupported PNG filter={ftype}",
            }
        prev = row

        on_y_edge = y < border_px or y >= height - border_px
        if _np is not None:
            px = _np.frombuffer(row, dtype=_np.uint8).reshape(width, bpp)
            if bpp == 1:
                dark_mask = px[:, 0] < threshold
            elif bpp == 2:
                dark_mask = (px[:, 0] < threshold) & (px[:, 1] > 16)
            elif bpp == 3:
                dark_mask = (
                    (px[:, 0] < threshold)
                    | (px[:, 1] < threshold)
                    | (px[:, 2] < threshold)
                )
            else:
                dark_mask = (px[:, 3] > 16) & (
                    (px[:, 0] < threshold)
                    | (px[:, 1] < threshold)
                    | (px[:, 2] < threshold)
                )
            row_ink = int(_np.count_nonzero(dark_mask))
            if row_ink:
                ink_pixels += row_ink
                if on_y_edge:
                    edge_ink_pixels += row_ink
                elif border_px > 0:
                    edge_ink_pixels += int(
                        _np.count_nonzero(dark_mask[:border_px])
                        + _np.count_nonzero(dark_mask[max(border_px, width - border_px) :])
                    )
        else:
            for x in range(width):
                px_off = x * bpp
                if bpp == 1:
                    dark = row[px_off] < threshold
                elif bpp == 2:
                    dark = row[px_off] < threshold and row[px_off + 1] > 16
                elif bpp == 3:
                    dark = (
                        row[px_off] < threshold
                        or row[px_off + 1] < threshold
                        or row[px_off + 2] < threshold
                    )
                else:
                    dark = row[px_off + 3] > 16 and (
                        row[px_off] < threshold
                        or row[px_off + 1] < threshold
                        or row[px_off + 2] < threshold
                    )
                if dark:
                    ink_pixels += 1
                    if on_y_edge or x < border_px or x >= width - border_px:
                        edge_ink_pixels += 1

    return {
        "width": width,
        "height": height,
        "total_pixels": total_pixels,
        "ink_pixels": ink_pixels,
        "ink_ratio": round(ink_pixels / max(total_pixels, 1), 6),
        "edge_ink_pixels": edge_ink_pixels,
        "is_blank": (ink_pixels / max(total_pixels, 1)) < 0.0005,
        "edge_clipping_suspected": edge_ink_pixels > 0,
    }


def _parse_page_spec(spec: str, max_pages: int | None) -> tuple[int | None, int | None]:
    if spec == "all":
        return 1, max_pages
    if "-" in spec:
        left, right = spec.split("-", 1)
        return int(left), int(right)
    page = int(spec)
    return page, page


def check_text_layer(pdf_path: Path, require_german_umlauts: bool = False) -> dict[str, Any]:
    pdftotext = shutil.which("pdftotext")
    if not pdftotext:
        return {"status": "env_blocker", "error": "pdftotext not found in PATH"}
    proc = subprocess.run(
        [pdftotext, str(pdf_path), "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        return {"status": "fail", "error": f"pdftotext failed: {proc.stderr.strip()}"}

    raw_text = proc.stdout
    nfc_text = unicodedata.normalize("NFC", raw_text)
    replacement_chars = raw_text.count("\ufffd")
    leaks = sorted(set(LEAK_RE.findall(raw_text)))
    umlauts_present = {
        ch: nfc_text.count(ch)
        for ch in ("\u00e4", "\u00f6", "\u00fc", "\u00df", "\u00c4", "\u00d6", "\u00dc")
    }
    total_umlauts = sum(umlauts_present.values())
    issues: list[str] = []
    if replacement_chars > 0:
        issues.append(f"Found {replacement_chars} Unicode replacement char(s) U+FFFD")
    if leaks:
        issues.append(f"Literal TeX escape leaks in extracted text: {leaks}")
    if raw_text != nfc_text:
        issues.append("Extracted text is not NFC-normalized (decomposed combining marks)")
    if require_german_umlauts and total_umlauts == 0:
        issues.append("Expected German umlauts/eszett in PDF text layer, found 0")

    return {
        "status": "pass" if not issues else "fail",
        "char_count": len(nfc_text),
        "replacement_chars": replacement_chars,
        "literal_tex_leaks": leaks,
        "nfc_clean": raw_text == nfc_text,
        "umlaut_counts": umlauts_present,
        "issues": issues,
    }


def check_pymupdf_bboxes(
    pdf_path: Path,
    *,
    use_docker: bool = False,
    docker_image: str = DEFAULT_DOCKER_IMAGE,
) -> dict[str, Any]:
    script = """
import json, sys, unicodedata
import pymupdf
pdf_path = sys.argv[1]
doc = pymupdf.open(pdf_path)
toc = doc.get_toc()
out_of_bounds = []
margin_overflow = []
leaks = []
white_body_pages = []
for page in doc:
    rect = page.rect
    for block in page.get_text("blocks"):
        x0, y0, x1, y1 = block[:4]
        txt = block[4] if len(block) > 4 else ""
        if not str(txt).strip():
            continue
        if x0 < rect.x0 - 2.0 or y0 < rect.y0 - 2.0 or x1 > rect.x1 + 2.0 or y1 > rect.y1 + 2.0:
            out_of_bounds.append({"page": page.number + 1, "bbox": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)], "rect": [round(rect.x0, 2), round(rect.y0, 2), round(rect.x1, 2), round(rect.y1, 2)]})
    for blk in page.get_text("dict").get("blocks", []):
        if blk.get("type") != 0:
            continue
        for ln in blk.get("lines", []):
            sps = [sp for sp in ln.get("spans", []) if sp.get("text", "").strip()]
            if not sps:
                continue
            lx0 = min(sp["bbox"][0] for sp in sps)
            lx1 = max(sp["bbox"][2] for sp in sps)
            if rect.width >= 500.0 and (lx1 > rect.x1 - 40.0 or lx0 < rect.x0 + 35.0):
                ltxt = "".join(sp.get("text", "") for sp in sps).strip()
                margin_overflow.append({"page": page.number + 1, "x0": round(lx0, 1), "x1": round(lx1, 1), "text": ltxt[:80]})
    white_serif_chars = 0
    for blk in page.get_text("dict").get("blocks", []):
        for ln in blk.get("lines", []):
            for sp in ln.get("spans", []):
                if sp.get("color") == 0xFFFFFF and "NotoSerif" in sp.get("font", ""):
                    white_serif_chars += len(sp.get("text", "").strip())
    if white_serif_chars > 40:
        white_body_pages.append({"page": page.number + 1, "white_serif_chars": white_serif_chars})
    page_text = page.get_text()
    if unicodedata.normalize("NFC", page_text) != page_text:
        leaks.append({"page": page.number + 1, "issue": "non-NFC"})
print(json.dumps({
    "page_count": len(doc),
    "toc_entries": len(toc),
    "embedded_files": len(doc.embfile_names()),
    "out_of_bounds_blocks": out_of_bounds[:50],
    "out_of_bounds_count": len(out_of_bounds),
    "margin_overflow_blocks": margin_overflow[:50],
    "margin_overflow_count": len(margin_overflow),
    "white_body_text_pages": white_body_pages[:50],
    "white_body_text_count": len(white_body_pages),
    "text_issues": leaks[:20],
}))
"""
    try:
        import pymupdf  # noqa: F401
        has_local_pymupdf = True
    except ImportError:
        has_local_pymupdf = False

    if has_local_pymupdf and not use_docker:
        proc = subprocess.run(
            [sys.executable, "-c", script, str(pdf_path)],
            capture_output=True,
            text=True,
            check=False,
        )
    else:
        docker_bin = shutil.which("docker")
        if not docker_bin:
            return {"status": "env_blocker", "error": "docker and local pymupdf unavailable"}
        inspect = subprocess.run(
            [docker_bin, "image", "inspect", docker_image],
            capture_output=True,
            text=True,
            check=False,
        )
        if inspect.returncode != 0:
            return {
                "status": "env_blocker",
                "error": f"Docker image {docker_image} not built locally",
            }
        resolved = pdf_path.resolve()
        proc = subprocess.run(
            [
                docker_bin,
                "run",
                "--rm",
                "-v",
                f"{resolved.parent}:/input:ro",
                docker_image,
                "python3",
                "-c",
                script,
                f"/input/{resolved.name}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    if proc.returncode != 0:
        return {"status": "fail", "error": proc.stderr.strip() or proc.stdout.strip()}
    data = json.loads(proc.stdout)
    issues: list[str] = []
    if data["out_of_bounds_count"] > 0:
        issues.append(
            f"{data['out_of_bounds_count']} text block(s) exceed page MediaBox"
        )
    if data.get("margin_overflow_count", 0) > 0:
        issues.append(
            f"{data['margin_overflow_count']} line(s) severely overflow page margins "
            f"(first={data.get('margin_overflow_blocks', [])[:5]})"
        )
    if data.get("white_body_text_count", 0) > 0:
        issues.append(
            f"{data['white_body_text_count']} page(s) have invisible white serif body text "
            f"(first={data.get('white_body_text_pages', [])[:5]})"
        )
    if data["text_issues"]:
        issues.append(f"{len(data['text_issues'])} page(s) with non-NFC text")
    return {
        "status": "pass" if not issues else "fail",
        **data,
        "issues": issues,
    }


def render_and_check(
    pdf_path: Path,
    *,
    out_dir: Path | None = None,
    pages: str = "all",
    dpi: int = 96,
    require_german_umlauts: bool = False,
    check_pymupdf: bool = False,
    use_docker: bool = False,
    allow_blank_pages: set[int] | None = None,
) -> tuple[int, dict[str, Any]]:
    if not pdf_path.is_file():
        return 1, {"status": "fail", "error": f"PDF not found: {pdf_path}"}

    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        return 2, {"status": "env_blocker", "error": "pdftoppm not found in PATH"}

    text_report = check_text_layer(
        pdf_path, require_german_umlauts=require_german_umlauts
    )
    if text_report["status"] == "env_blocker":
        return 2, {"status": "env_blocker", "text_layer": text_report}

    pymupdf_report: dict[str, Any] | None = None
    if check_pymupdf:
        pymupdf_report = check_pymupdf_bboxes(pdf_path, use_docker=use_docker)
        if pymupdf_report["status"] == "env_blocker":
            return 2, {
                "status": "env_blocker",
                "text_layer": text_report,
                "pymupdf": pymupdf_report,
            }

    first_p, last_p = _parse_page_spec(pages, None)
    with tempfile.TemporaryDirectory(prefix="argesim-pdf-pages-") as tmp_dir:
        stage_dir = Path(tmp_dir)
        cmd = [pdftoppm, "-png", "-r", str(dpi)]
        if first_p is not None:
            cmd.extend(["-f", str(first_p)])
        if last_p is not None:
            cmd.extend(["-l", str(last_p)])
        prefix = stage_dir / "page"
        cmd.extend([str(pdf_path), str(prefix)])
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            return 1, {
                "status": "fail",
                "error": f"pdftoppm failed: {proc.stderr.strip()}",
            }

        png_files = sorted(stage_dir.glob("page-*.png"))
        if not png_files:
            return 1, {"status": "fail", "error": "pdftoppm produced no PNG pages"}

        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            for stale in out_dir.glob("page-*.png"):
                stale.unlink()

        page_metrics: list[dict[str, Any]] = []
        blank_pages: list[int] = []
        clipped_pages: list[int] = []
        allowed_blanks = allow_blank_pages or set()

        for png in png_files:
            match = re.search(r"page-(\d+)\.png$", png.name)
            page_no = int(match.group(1)) if match else 0
            target_png = png
            if out_dir is not None:
                target_png = out_dir / png.name
                shutil.copy2(png, target_png)
            metrics = _analyze_png_pixels(target_png)
            metrics["page"] = page_no
            metrics["png_path"] = target_png.as_posix()
            page_metrics.append(metrics)
            if metrics.get("is_blank") and page_no not in allowed_blanks:
                blank_pages.append(page_no)
            if metrics.get("edge_clipping_suspected"):
                clipped_pages.append(page_no)

        ok = (
            text_report["status"] == "pass"
            and not blank_pages
            and not clipped_pages
            and (pymupdf_report is None or pymupdf_report["status"] == "pass")
        )
        report: dict[str, Any] = {
            "status": "pass" if ok else "fail",
            "pdf": pdf_path.as_posix(),
            "dpi": dpi,
            "pages_rendered": len(png_files),
            "blank_pages": blank_pages,
            "clipped_pages": clipped_pages,
            "text_layer": text_report,
            "pymupdf": pymupdf_report,
            "page_metrics": page_metrics,
        }
        return (0 if ok else 1), report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="Path to PDF file")
    parser.add_argument("--out-dir", type=Path, default=None, help="Directory for PNGs")
    parser.add_argument("--pages", default="all", help="Page range (e.g., 1-5 or all)")
    parser.add_argument("--dpi", type=int, default=96, help="Rasterization DPI")
    parser.add_argument(
        "--require-german-umlauts",
        action="store_true",
        help="Require NFC German umlauts in extracted PDF text",
    )
    parser.add_argument(
        "--pymupdf",
        action="store_true",
        help="Also run PyMuPDF bounding-box and TOC check (local or Docker)",
    )
    parser.add_argument(
        "--docker-pymupdf",
        action="store_true",
        help="Run PyMuPDF checks inside Docker argesim-book-toolchain:trixie",
    )
    parser.add_argument(
        "--allow-even-blank-pages",
        action="store_true",
        help="Allow intentional twoside openright empty verso (even-numbered) pages",
    )
    parser.add_argument("--json-out", type=Path, default=None, help="Write JSON report")
    args = parser.parse_args(argv)

    allow_blank = set(range(2, 10000, 2)) if args.allow_even_blank_pages else None
    code, report = render_and_check(
        args.pdf.resolve(),
        out_dir=args.out_dir.resolve() if args.out_dir else None,
        pages=args.pages,
        dpi=args.dpi,
        require_german_umlauts=args.require_german_umlauts,
        check_pymupdf=args.pymupdf or args.docker_pymupdf,
        use_docker=args.docker_pymupdf,
        allow_blank_pages=allow_blank,
    )
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="ascii")

    if code == 0:
        print(
            f"PDF render/check PASS: {report['pages_rendered']} page(s), "
            f"0 blank, 0 edge-clipped, NFC clean."
        )
    else:
        print(
            f"PDF render/check {report['status'].upper()}: "
            f"blank={report.get('blank_pages')} clipped={report.get('clipped_pages')} "
            f"error={report.get('error')}",
            file=sys.stderr,
        )
    return code


if __name__ == "__main__":
    raise SystemExit(main())
