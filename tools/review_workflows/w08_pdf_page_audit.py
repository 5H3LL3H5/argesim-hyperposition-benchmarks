"""W08: Serialized PDF Page Render & Visual Batch Audit Manifest Generator."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import common  # noqa: E402

VOLUME_PDFS: tuple[tuple[str, str], ...] = (
    ("band1", "docs/ARGESIM_Band_I_Grundlagen.pdf"),
    ("band2", "docs/ARGESIM_Band_II_Solvertechnik.pdf"),
    ("band3", "docs/ARGESIM_Band_III_Anwendungen.pdf"),
    ("gesamtausgabe", "docs/ARGESIM_SOLVER_STUDY.pdf"),
)


def _count_pdf_pages_fast(pdf_path: Path) -> int | None:
    pdfinfo = shutil.which("pdfinfo")
    if not pdfinfo:
        return None
    proc = subprocess.run(
        [pdfinfo, str(pdf_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    for line in proc.stdout.splitlines():
        if line.startswith("Pages:"):
            parts = line.split(":", 1)
            if len(parts) == 2 and parts[1].strip().isdigit():
                return int(parts[1].strip())
    return None


def _build_page_batches(
    edition: str, total_pages: int | None, batch_size: int = 10
) -> list[dict[str, Any]]:
    if not total_pages or total_pages <= 0:
        return [
            {
                "batch_id": f"{edition}-B001",
                "edition": edition,
                "page_range": "all",
                "reviewer_roles": ["Reviewer B", "Reviewer G", "Reviewer K"],
                "requires_human_or_vlm_visual_inspection": True,
            }
        ]
    batches: list[dict[str, Any]] = []
    idx = 1
    for start in range(1, total_pages + 1, batch_size):
        end = min(total_pages, start + batch_size - 1)
        batches.append(
            {
                "batch_id": f"{edition}-B{idx:03d}",
                "edition": edition,
                "start_page": start,
                "end_page": end,
                "page_range": f"{start}-{end}",
                "reviewer_roles": ["Reviewer B", "Reviewer G", "Reviewer K"],
                "requires_human_or_vlm_visual_inspection": True,
            }
        )
        idx += 1
    return batches


def run_w08(
    *,
    root: Path = REPO_ROOT,
    render_out_dir: Path | None = None,
    batch_size: int = 10,
    dpi: int = 96,
    use_docker_pymupdf: bool = False,
    dry_run: bool = True,
) -> dict[str, Any]:
    admission = common.check_admission("heavy", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W08",
            "name": "Serialized PDF Page Render & Visual Audit Manifests",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
            "serialized_lock_enforced": True,
            "hardware_profile": common.detect_hardware_profile(),
            "missing_pdfs": [],
            "render_errors": [admission["reason"]],
            "volumes": [],
        }
    volumes: list[dict[str, Any]] = []
    missing_pdfs: list[str] = []
    render_errors: list[str] = []

    for edition, rel_pdf in VOLUME_PDFS:
        pdf_path = root / rel_pdf
        if not pdf_path.is_file():
            missing_pdfs.append(rel_pdf)
            volumes.append({"edition": edition, "pdf_path": rel_pdf, "present": False})
            continue

        page_count = _count_pdf_pages_fast(pdf_path)
        sha = common.sha256_file(pdf_path)
        batches = _build_page_batches(edition, page_count, batch_size=batch_size)

        render_cmd = [
            sys.executable,
            "scripts/render_pdf_pages.py",
            rel_pdf,
            "--pages",
            "all",
            "--dpi",
            str(dpi),
            "--require-german-umlauts",
        ]
        if render_out_dir is not None:
            render_cmd.extend(["--out-dir", str(render_out_dir / edition)])
        if use_docker_pymupdf:
            render_cmd.append("--docker-pymupdf")

        render_result: dict[str, Any] | None = None
        if not dry_run:
            render_result = common.run_serialized_command(render_cmd, cwd=root)
            if render_result["returncode"] != 0:
                render_errors.append(f"{edition}: render failed ({render_result['returncode']})")

        volumes.append(
            {
                "edition": edition,
                "pdf_path": rel_pdf,
                "present": True,
                "sha256": sha,
                "page_count": page_count,
                "batch_count": len(batches),
                "batches": batches,
                "render_command": render_cmd,
                "render_result": render_result,
            }
        )

    ok = not missing_pdfs and not render_errors
    return {
        "workflow": "W08",
        "name": "Serialized PDF Page Render & Visual Audit Manifests",
        "status": "pass" if ok else "fail",
        "dry_run": dry_run,
        "admission": admission,
        "serialized_lock_enforced": True,
        "hardware_profile": common.detect_hardware_profile(),
        "note": (
            "Automated bbox/ink checks do not substitute for visual inspection of "
            "rendered PNG batches across layout, equations, figures, and prose."
        ),
        "missing_pdfs": missing_pdfs,
        "render_errors": render_errors,
        "volumes": volumes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--render-out-dir", type=Path, default=None)
    parser.add_argument("--batch-size", type=int, default=10)
    parser.add_argument("--dpi", type=int, default=96)
    parser.add_argument("--docker-pymupdf", action="store_true")
    parser.add_argument("--execute", action="store_true", help="Actually run render_pdf_pages.py")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    report = run_w08(
        root=args.root.resolve(),
        render_out_dir=args.render_out_dir.resolve() if args.render_out_dir else None,
        batch_size=args.batch_size,
        dpi=args.dpi,
        use_docker_pymupdf=args.docker_pymupdf,
        dry_run=not args.execute,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
