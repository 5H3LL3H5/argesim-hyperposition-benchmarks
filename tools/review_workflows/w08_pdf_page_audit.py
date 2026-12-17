"""W08: Serialized PDF Page Render & Visual Batch Audit Manifest Generator."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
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

W08_REQUIRED_INSPECTION_MODE = "direct_page_image"
W08_VALID_REVIEW_STATUSES: frozenset[str] = frozenset({"verified", "pass"})
W08_CLOSED_FINDING_STATUSES: frozenset[str] = frozenset(
    {"verified", "rejected_with_evidence"}
)
PAGE_PNG_RE = re.compile(r"^page-(\d+)\.png$")
W08_RENDER_DPI = 96
PDFTOPPM_VERSION_RE = re.compile(
    r"^pdftoppm version ([0-9]+(?:\.[0-9]+)+(?:[-+~][A-Za-z0-9.+_~-]+)?)[ \t]*$",
    re.MULTILINE,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _detect_pdftoppm_version(renderer: str | None = None) -> str | None:
    exe = renderer or shutil.which("pdftoppm")
    if not exe:
        return None
    try:
        proc = subprocess.run(
            [exe, "-v"],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    matches = PDFTOPPM_VERSION_RE.findall(f"{proc.stdout}\n{proc.stderr}")
    return matches[0] if len(matches) == 1 else None


def _count_pdf_pages_fast(pdf_path: Path) -> int | None:
    pdfinfo = shutil.which("pdfinfo")
    if pdfinfo:
        try:
            proc = subprocess.run(
                [pdfinfo, str(pdf_path)],
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
            if proc.returncode == 0:
                for line in proc.stdout.splitlines():
                    if line.startswith("Pages:"):
                        parts = line.split(":", 1)
                        if len(parts) == 2 and parts[1].strip().isdigit():
                            return int(parts[1].strip())
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        import pymupdf  # type: ignore[import-not-found]

        with pymupdf.open(pdf_path) as doc:
            return len(doc)
    except Exception:
        return None


def _scan_edition_pngs(render_dir: Path | None, edition: str) -> dict[int, Path]:
    if render_dir is None:
        return {}
    ed_dir = render_dir / edition
    if not ed_dir.is_dir():
        return {}
    found: dict[int, Path] = {}
    for png_path in sorted(ed_dir.glob("page-*.png")):
        match = PAGE_PNG_RE.fullmatch(png_path.name)
        if match:
            found[int(match.group(1))] = png_path
    return found


def _is_safe_real_dir(path: Path | None) -> Path | None:
    if path is None:
        return None
    if path.is_symlink():
        return None
    abs_path = Path(os.path.abspath(path))
    if abs_path.is_symlink() or not abs_path.is_dir():
        return None
    return abs_path.resolve()


def _strict_render_inventory(directory: Path, page_count: int) -> dict[int, Path]:
    resolved_dir = _is_safe_real_dir(directory)
    if resolved_dir is None:
        raise ValueError(f"missing or unsafe render directory: {directory}")
    pages: dict[int, Path] = {}
    for path in sorted(resolved_dir.glob("page-*.png")):
        match = PAGE_PNG_RE.fullmatch(path.name)
        if not match or path.is_symlink() or not path.is_file():
            raise ValueError(f"invalid render entry: {path}")
        number = int(match.group(1))
        if number in pages:
            raise ValueError(f"duplicate rendered page number: {number}")
        pages[number] = path
    expected = set(range(1, page_count + 1))
    if set(pages) != expected:
        raise ValueError(
            f"incomplete render inventory: missing={sorted(expected - pages.keys())}, "
            f"unexpected={sorted(pages.keys() - expected)}"
        )
    return pages


def _verify_render_provenance(
    pdf_path: Path,
    pdf_sha: str,
    page_count: int,
    render_root: Path | None,
    edition: str,
) -> dict[int, str]:
    """Independently bind every reviewed PNG to the exact PDF at 96 DPI.

    This checks render integrity, not whether a reviewer actually viewed a page.
    No caller-supplied manifest is accepted as its own trust anchor.
    """
    resolved_render_root = _is_safe_real_dir(render_root)
    if resolved_render_root is None:
        raise ValueError("missing or unsafe render_root; release requires actual PNGs")
    inventory = _strict_render_inventory(resolved_render_root / edition, page_count)
    renderer = shutil.which("pdftoppm")
    if renderer is None:
        raise ValueError("pdftoppm unavailable; render provenance cannot be verified")
    # Use a disk-backed sibling staging area; never overwrite reviewed PNGs.
    with tempfile.TemporaryDirectory(prefix=".w08-verify-", dir=resolved_render_root) as tmp:
        stage = Path(tmp).resolve()
        result = common.run_serialized_command(
            [
                renderer, "-png", "-r", str(W08_RENDER_DPI),
                str(pdf_path.resolve()), str(stage / "page"),
            ],
            cwd=stage,
            tmpdir=stage,
            task_kind="light",
            timeout_s=900,
        )
        if result["returncode"] != 0:
            raise ValueError(f"independent render failed: {result.get('stderr', '')}")
        expected = _strict_render_inventory(stage, page_count)
        hashes: dict[int, str] = {}
        for number, path in inventory.items():
            actual = common.sha256_file(path)
            if actual != common.sha256_file(expected[number]):
                raise ValueError(
                    f"page {number}: rendered_page_sha256 mismatch against independent PDF render"
                )
            hashes[number] = actual
        if common.sha256_file(pdf_path) != pdf_sha:
            raise ValueError("PDF changed during independent render verification")
    return hashes


def _is_unresolved_finding(item: Any) -> tuple[bool, str]:
    if isinstance(item, dict):
        status = item.get("status")
        sev = item.get("severity", "unspecified")
        fid = item.get("finding_id") or item.get("id") or "unnamed"
        if isinstance(status, str) and status in W08_CLOSED_FINDING_STATUSES:
            return False, ""
        return True, f"{fid} (severity={sev}, status={status!r})"
    return True, repr(item)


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


def validate_w08_coverage_matrix(
    matrix_path: Path,
    *,
    pdf_dir: Path | None = None,
    render_root: Path | None = None,
    require_100_percent: bool = True,
) -> dict[str, Any]:
    """Validate full visual coverage and independently re-render the release PDFs.

    Draft reports may show coverage, but never authorize a release.
    """
    eff_pdf_dir = pdf_dir or (REPO_ROOT / "docs")
    errors: list[str] = []
    editions_summary: dict[str, dict[str, Any]] = {}
    renderer_version = _detect_pdftoppm_version()

    def _fail_early(err_msg: str) -> dict[str, Any]:
        return {
            "status": "fail",
            "ok": False,
            "render_provenance": "not_verified",
            "renderer": "pdftoppm",
            "renderer_version": renderer_version,
            "render_dpi": W08_RENDER_DPI,
            "matrix_path": str(matrix_path),
            "pdf_dir": str(eff_pdf_dir),
            "render_root": str(render_root) if render_root else None,
            "require_100_percent": require_100_percent,
            "total_expected_pages": 0,
            "total_covered_pages": 0,
            "coverage_pct": 0.0,
            "editions": {},
            "errors": [err_msg],
        }

    if not matrix_path.is_file():
        return _fail_early(f"Missing W08 page coverage matrix: {matrix_path}")

    try:
        payload = common.read_json_ascii(matrix_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return _fail_early(f"Failed to load W08 page coverage matrix {matrix_path}: {exc}")

    if not isinstance(payload, dict) or not isinstance(payload.get("editions"), dict):
        return _fail_early(
            f"Invalid W08 coverage matrix {matrix_path}: expected top-level 'editions' object"
        )

    editions_map = payload["editions"]
    expected_editions = {ed for ed, _ in VOLUME_PDFS}
    extra_editions = sorted(set(editions_map.keys()) - expected_editions)
    if extra_editions:
        errors.append(f"Unexpected edition keys in W08 matrix: {extra_editions}")

    total_expected_pages = 0
    total_covered_pages = 0
    render_candidates: list[tuple[str, Path, str, int, dict[int, str]]] = []
    resolved_render_root = _is_safe_real_dir(render_root)
    render_root_valid = resolved_render_root is not None
    if not render_root_valid:
        errors.append("missing or unsafe render_root; release requires actual PNGs")

    for edition, rel_pdf in VOLUME_PDFS:
        pdf_path = eff_pdf_dir / Path(rel_pdf).name
        try:
            is_pdf_file = pdf_path.is_file()
        except OSError as exc:
            errors.append(f"{edition}: unable to stat PDF {pdf_path}: {exc}")
            editions_summary[edition] = {
                "present": False,
                "pdf_sha256": None,
                "page_count": 0,
                "covered_pages": 0,
                "coverage_pct": 0.0,
            }
            continue
        if not is_pdf_file:
            errors.append(f"{edition}: missing PDF {pdf_path}")
            editions_summary[edition] = {
                "present": False,
                "pdf_sha256": None,
                "page_count": 0,
                "covered_pages": 0,
                "coverage_pct": 0.0,
            }
            continue

        try:
            actual_sha = common.sha256_file(pdf_path)
            actual_pages = _count_pdf_pages_fast(pdf_path)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            errors.append(f"{edition}: PDF preflight failed for {pdf_path}: {exc}")
            editions_summary[edition] = {
                "present": True,
                "pdf_sha256": None,
                "page_count": 0,
                "covered_pages": 0,
                "coverage_pct": 0.0,
            }
            continue
        if actual_pages is None or actual_pages < 1:
            errors.append(f"{edition}: unable to determine page count for {pdf_path}")
            editions_summary[edition] = {
                "present": True,
                "pdf_sha256": actual_sha,
                "page_count": 0,
                "covered_pages": 0,
                "coverage_pct": 0.0,
            }
            continue

        total_expected_pages += actual_pages
        ed_obj = editions_map.get(edition)
        if not isinstance(ed_obj, dict):
            errors.append(f"{edition}: missing edition entry in W08 coverage matrix")
            editions_summary[edition] = {
                "present": True,
                "pdf_sha256": actual_sha,
                "page_count": actual_pages,
                "covered_pages": 0,
                "coverage_pct": 0.0,
            }
            continue

        if "pdf_sha256" in ed_obj and ed_obj["pdf_sha256"] != actual_sha:
            errors.append(
                f"{edition}: stale pdf_sha256 {ed_obj['pdf_sha256']!r} "
                f"(expected {actual_sha})"
            )
        if "page_count" in ed_obj and (
            not common.is_strict_int(ed_obj["page_count"]) or ed_obj["page_count"] != actual_pages
        ):
            errors.append(
                f"{edition}: page_count mismatch {ed_obj['page_count']!r} "
                f"(expected {actual_pages})"
            )

        pages = ed_obj.get("pages")
        if not isinstance(pages, list):
            errors.append(f"{edition}: 'pages' must be a list")
            editions_summary[edition] = {
                "present": True,
                "pdf_sha256": actual_sha,
                "page_count": actual_pages,
                "covered_pages": 0,
                "coverage_pct": 0.0,
            }
            continue

        edition_pngs: dict[int, Path] = {}
        if render_root_valid and resolved_render_root is not None:
            try:
                edition_pngs = _strict_render_inventory(
                    resolved_render_root / edition, actual_pages
                )
            except (OSError, ValueError) as exc:
                errors.append(f"{edition}: {exc}")
        claimed_hashes: dict[int, str] = {}
        seen_pages: set[int] = set()
        verified_pages: set[int] = set()
        open_findings_count = 0

        for idx, entry in enumerate(pages):
            if not isinstance(entry, dict):
                errors.append(f"{edition}.pages[{idx}]: entry must be a JSON object")
                continue

            entry_errors: list[str] = []
            entry_edition = entry.get("edition")
            if entry_edition != edition:
                entry_errors.append(
                    f"{edition}.pages[{idx}]: edition {entry_edition!r} != {edition!r}"
                )

            pnum = entry.get("page_number")
            if not common.is_strict_int(pnum) or pnum < 1 or pnum > actual_pages:
                entry_errors.append(
                    f"{edition}.pages[{idx}]: invalid page_number {pnum!r} "
                    f"(expected int 1..{actual_pages})"
                )
                p_label = f"{edition}.pages[{idx}]"
            else:
                p_label = f"{edition} p.{pnum}"
                if pnum in seen_pages:
                    entry_errors.append(f"{p_label}: duplicate page_number")
                seen_pages.add(pnum)

            entry_pdf_sha = entry.get("pdf_sha256")
            if entry_pdf_sha != actual_sha:
                entry_errors.append(
                    f"{p_label}: stale pdf_sha256 {entry_pdf_sha!r} != {actual_sha}"
                )

            rsha = entry.get("rendered_page_sha256")
            if not isinstance(rsha, str) or not common.SHA256_RE.fullmatch(rsha):
                entry_errors.append(
                    f"{p_label}: invalid rendered_page_sha256 {rsha!r} "
                    "(expected 64-char lowercase hex)"
                )
            elif not common.is_strict_int(pnum) or pnum not in edition_pngs:
                entry_errors.append(f"{p_label}: missing rendered page PNG")
            else:
                try:
                    actual_png_sha = common.sha256_file(edition_pngs[pnum])
                except OSError as exc:
                    entry_errors.append(f"{p_label}: unable to read rendered PNG: {exc}")
                else:
                    if rsha != actual_png_sha:
                        entry_errors.append(
                            f"{p_label}: rendered_page_sha256 mismatch against "
                            f"{edition_pngs[pnum].name} ({rsha} != {actual_png_sha})"
                        )

            mode = entry.get("inspection_mode")
            if mode != W08_REQUIRED_INSPECTION_MODE:
                entry_errors.append(
                    f"{p_label}: invalid inspection_mode {mode!r} "
                    f"(only {W08_REQUIRED_INSPECTION_MODE!r} allowed; "
                    "sampled/contact_sheet/automated_only rejected)"
                )

            if not common.is_nonempty_str(entry.get("reviewer_id")):
                entry_errors.append(f"{p_label}: missing non-empty reviewer_id")
            if not common.is_nonempty_str(entry.get("reviewer_model")):
                entry_errors.append(f"{p_label}: missing non-empty reviewer_model")

            rstatus = entry.get("review_status")
            if not isinstance(rstatus, str) or rstatus not in W08_VALID_REVIEW_STATUSES:
                entry_errors.append(
                    f"{p_label}: review_status {rstatus!r} not in "
                    f"{sorted(W08_VALID_REVIEW_STATUSES)}"
                )

            findings = entry.get("findings")
            if not isinstance(findings, list):
                entry_errors.append(f"{p_label}: 'findings' must be a list")
            else:
                for f_item in findings:
                    unresolved, desc = _is_unresolved_finding(f_item)
                    if unresolved:
                        open_findings_count += 1
                        entry_errors.append(
                            f"{p_label}: unresolved visual finding {desc}"
                        )

            ev = entry.get("verification_evidence")
            if not common.is_nonempty_str(ev) or len(ev.strip()) < 8:
                entry_errors.append(
                    f"{p_label}: verification_evidence must be a non-empty string >= 8 chars"
                )

            if entry_errors:
                errors.extend(entry_errors)
            elif common.is_strict_int(pnum):
                verified_pages.add(pnum)
                claimed_hashes[pnum] = rsha

        if len(verified_pages) == actual_pages:
            render_candidates.append(
                (edition, pdf_path, actual_sha, actual_pages, claimed_hashes)
            )
        total_covered_pages += len(verified_pages)
        missing_pages = sorted(set(range(1, actual_pages + 1)) - seen_pages)
        if require_100_percent:
            if missing_pages:
                errors.append(
                    f"{edition}: incomplete page coverage {len(verified_pages)}/{actual_pages} "
                    f"(missing {len(missing_pages)} page(s); first={missing_pages[:10]})"
                )
            elif len(verified_pages) < actual_pages:
                errors.append(
                    f"{edition}: only {len(verified_pages)}/{actual_pages} pages "
                    "passed direct visual verification"
                )

        ed_pct = round(100.0 * len(verified_pages) / actual_pages, 2)
        editions_summary[edition] = {
            "present": True,
            "pdf_sha256": actual_sha,
            "page_count": actual_pages,
            "covered_pages": len(verified_pages),
            "missing_pages_count": len(missing_pages),
            "open_findings_count": open_findings_count,
            "coverage_pct": ed_pct,
        }

    overall_pct = (
        round(100.0 * total_covered_pages / total_expected_pages, 2)
        if total_expected_pages > 0
        else 0.0
    )
    # Only a complete, otherwise valid matrix can justify expensive re-rendering.
    # This avoids re-rendering the entire book after every draft batch.
    if not require_100_percent:
        errors.append("draft coverage is non-authorizing; release validation required")
    if not errors:
        for edition, pdf_path, pdf_sha, page_count, claimed in render_candidates:
            try:
                observed = _verify_render_provenance(
                    pdf_path, pdf_sha, page_count, resolved_render_root, edition
                )
                if observed != claimed:
                    errors.append(f"{edition}: matrix hashes differ from independent render")
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                errors.append(f"{edition}: render provenance: {exc}")
    ok = len(errors) == 0
    return {
        "status": "pass" if ok else "fail",
        "ok": ok,
        "render_provenance": "verified" if ok else "not_verified",
        "renderer": "pdftoppm",
        "renderer_version": renderer_version,
        "render_dpi": W08_RENDER_DPI,
        "matrix_path": str(matrix_path),
        "pdf_dir": str(eff_pdf_dir),
        "render_root": str(render_root) if render_root else None,
        "require_100_percent": require_100_percent,
        "total_expected_pages": total_expected_pages,
        "total_covered_pages": total_covered_pages,
        "coverage_pct": overall_pct,
        "editions": editions_summary,
        "errors": errors,
    }


def sync_w08_coverage_matrix(
    matrix_path: Path,
    *,
    pdf_dir: Path | None = None,
    render_dir: Path | None = None,
    batch_size: int = 25,
) -> dict[str, Any]:
    """Synchronize W08 page coverage matrix with current PDFs and rendered PNGs.

    Reuses prior verified page entries ONLY when (edition, page_number,
    rendered_page_sha256) matches cryptographically and no unresolved findings
    exist, recording ``prior_verified_from_pdf_sha256``. All new or changed
    pages are marked ``pending`` and grouped into non-overlapping batches.
    """
    if batch_size < 1:
        raise ValueError(f"batch_size must be >= 1 (got {batch_size})")

    eff_pdf_dir = pdf_dir or (REPO_ROOT / "docs")
    prev_pages: dict[tuple[str, int], dict[str, Any]] = {}
    if matrix_path.is_file():
        existing = common.read_json_ascii(matrix_path)
        if isinstance(existing, dict) and isinstance(existing.get("editions"), dict):
            for ed_key, ed_val in existing["editions"].items():
                if not isinstance(ed_val, dict):
                    continue
                for entry in ed_val.get("pages", []):
                    if (
                        isinstance(entry, dict)
                        and common.is_strict_int(entry.get("page_number"))
                    ):
                        prev_pages[(str(ed_key), int(entry["page_number"]))] = entry

    editions_out: dict[str, dict[str, Any]] = {}
    pending_batches: list[dict[str, Any]] = []
    total_pages = 0
    total_verified = 0
    total_reused = 0
    total_pending = 0

    for edition, rel_pdf in VOLUME_PDFS:
        pdf_path = eff_pdf_dir / Path(rel_pdf).name
        if not pdf_path.is_file():
            raise FileNotFoundError(f"Missing PDF for {edition}: {pdf_path}")
        pdf_sha = common.sha256_file(pdf_path)
        page_count = _count_pdf_pages_fast(pdf_path)
        if page_count is None or page_count < 1:
            raise RuntimeError(f"Unable to count pages for {pdf_path}")

        edition_pngs = _scan_edition_pngs(render_dir, edition)
        pages_out: list[dict[str, Any]] = []
        pending_page_nums: list[int] = []
        ed_verified = 0
        ed_reused = 0

        for pnum in range(1, page_count + 1):
            png_path = edition_pngs.get(pnum)
            rendered_sha = common.sha256_file(png_path) if png_path is not None else None
            prev = prev_pages.get((edition, pnum))

            reusable = False
            if (
                prev is not None
                and isinstance(prev.get("review_status"), str)
                and prev.get("review_status") in W08_VALID_REVIEW_STATUSES
                and prev.get("inspection_mode") == W08_REQUIRED_INSPECTION_MODE
                and rendered_sha is not None
                and prev.get("rendered_page_sha256") == rendered_sha
                and common.is_nonempty_str(prev.get("reviewer_id"))
                and common.is_nonempty_str(prev.get("reviewer_model"))
                and common.is_nonempty_str(prev.get("verification_evidence"))
                and len(str(prev.get("verification_evidence")).strip()) >= 8
                and isinstance(prev.get("findings"), list)
                and not any(_is_unresolved_finding(f)[0] for f in prev["findings"])
            ):
                reusable = True

            if reusable and prev is not None:
                entry = dict(prev)
                prior_sha = prev.get("prior_verified_from_pdf_sha256") or prev.get(
                    "pdf_sha256"
                )
                entry["edition"] = edition
                entry["page_number"] = pnum
                entry["pdf_sha256"] = pdf_sha
                entry["rendered_page_sha256"] = rendered_sha
                if prior_sha:
                    entry["prior_verified_from_pdf_sha256"] = prior_sha
                ed_verified += 1
                ed_reused += 1
            else:
                entry = {
                    "edition": edition,
                    "page_number": pnum,
                    "pdf_sha256": pdf_sha,
                    "rendered_page_sha256": rendered_sha,
                    "inspection_mode": "pending",
                    "reviewer_id": "",
                    "reviewer_model": "",
                    "review_status": "pending",
                    "findings": [],
                    "verification_evidence": "",
                }
                pending_page_nums.append(pnum)
            pages_out.append(entry)

        ed_pending = len(pending_page_nums)
        total_pages += page_count
        total_verified += ed_verified
        total_reused += ed_reused
        total_pending += ed_pending

        ed_batches: list[dict[str, Any]] = []
        for idx, start in enumerate(range(0, ed_pending, batch_size), start=1):
            chunk = pending_page_nums[start : start + batch_size]
            batch_rec = {
                "batch_id": f"{edition}-PENDING-B{idx:03d}",
                "edition": edition,
                "pdf_sha256": pdf_sha,
                "page_numbers": chunk,
                "start_page": chunk[0],
                "end_page": chunk[-1],
                "page_count": len(chunk),
                "inspection_mode": W08_REQUIRED_INSPECTION_MODE,
            }
            ed_batches.append(batch_rec)
            pending_batches.append(batch_rec)

        editions_out[edition] = {
            "edition": edition,
            "pdf_filename": pdf_path.name,
            "pdf_path": rel_pdf,
            "pdf_sha256": pdf_sha,
            "page_count": page_count,
            "verified_pages": ed_verified,
            "reused_pages": ed_reused,
            "pending_pages": ed_pending,
            "coverage_pct": round(100.0 * ed_verified / page_count, 2),
            "pending_batch_count": len(ed_batches),
            "pages": pages_out,
        }

    overall_pct = (
        round(100.0 * total_verified / total_pages, 2) if total_pages > 0 else 0.0
    )
    payload = {
        "schema_version": "1.0",
        "workflow": "W08",
        "generated_utc": _utc_now(),
        "inspection_mode_required": W08_REQUIRED_INSPECTION_MODE,
        "batch_size": batch_size,
        "summary": {
            "total_pages": total_pages,
            "verified_pages": total_verified,
            "reused_pages": total_reused,
            "pending_pages": total_pending,
            "coverage_pct": overall_pct,
            "pending_batches_count": len(pending_batches),
        },
        "editions": editions_out,
        "pending_batches": pending_batches,
    }
    common.write_json_ascii(matrix_path, payload)
    return {
        "status": "ok",
        "matrix_path": str(matrix_path),
        "total_pages": total_pages,
        "verified_pages": total_verified,
        "reused_pages": total_reused,
        "pending_pages": total_pending,
        "coverage_pct": overall_pct,
        "pending_batches_count": len(pending_batches),
        "editions": {
            ed: {k: v for k, v in data.items() if k != "pages"}
            for ed, data in editions_out.items()
        },
    }


def run_w08(
    *,
    root: Path = REPO_ROOT,
    pdf_dir: Path | None = None,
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
        pdf_path = (pdf_dir / Path(rel_pdf).name) if pdf_dir is not None else (root / rel_pdf)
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
            str(pdf_path if pdf_dir is not None else rel_pdf),
            "--pages",
            "all",
            "--dpi",
            str(dpi),
            "--require-german-umlauts",
        ]
        if edition != "gesamtausgabe":
            render_cmd.append("--allow-even-blank-pages")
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
    parser.add_argument("--pdf-dir", type=Path, default=None)
    parser.add_argument("--render-out-dir", type=Path, default=None)
    parser.add_argument("--matrix-path", type=Path, default=None)
    parser.add_argument("--init-matrix", action="store_true")
    parser.add_argument("--validate-matrix", action="store_true")
    parser.add_argument("--batch-size", type=int, default=25)
    parser.add_argument("--dpi", type=int, default=96)
    parser.add_argument("--docker-pymupdf", action="store_true")
    parser.add_argument("--execute", action="store_true", help="Actually run render_pdf_pages.py")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    eff_pdf_dir = args.pdf_dir.resolve() if args.pdf_dir else (root / "docs")
    eff_render_dir = Path(os.path.abspath(args.render_out_dir)) if args.render_out_dir else None
    eff_matrix_path = (
        args.matrix_path.resolve()
        if args.matrix_path
        else (root / common.DIDACTIC_EXCELLENCE_REL / "coverage" / "w08_page_coverage_matrix.json")
    )

    if args.init_matrix:
        report = sync_w08_coverage_matrix(
            eff_matrix_path,
            pdf_dir=eff_pdf_dir,
            render_dir=eff_render_dir,
            batch_size=args.batch_size,
        )
        if args.output:
            common.write_json_ascii(args.output, report)
        if args.json or not args.output:
            print(json.dumps(report, indent=2, ensure_ascii=True))
        return 0

    if args.validate_matrix:
        report = validate_w08_coverage_matrix(
            eff_matrix_path,
            pdf_dir=eff_pdf_dir,
            render_root=eff_render_dir,
            require_100_percent=True,
        )
        if args.output:
            common.write_json_ascii(args.output, report)
        if args.json or not args.output:
            print(json.dumps(report, indent=2, ensure_ascii=True))
        return 0 if report["status"] == "pass" else 1

    report = run_w08(
        root=root,
        pdf_dir=args.pdf_dir.resolve() if args.pdf_dir else None,
        render_out_dir=eff_render_dir,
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
