#!/usr/bin/env python3
"""Offline direct-page review coordination for four W08 editions.

Use private staging with a single coordinator writer and immutable inputs during
each invocation. Seal output digests out of band and advance one state at a time.
Each output is published atomically to an unused path. A multi-output invocation
rolls back on a reported publication failure. After a process or system crash,
discard any unsealed outputs and restart from the last sealed input state.

The manifest records staged bytes and the local Poppler version. Direct visual
observations come from reviewers. Release still requires the independent
Mathilda G-DID-08 rerender and signed decisions.
"""

import argparse
import hashlib
import json
import os
import re
import stat
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path


PDFS = {
    "band1": "ARGESIM_Band_I_Grundlagen.pdf",
    "band2": "ARGESIM_Band_II_Solvertechnik.pdf",
    "band3": "ARGESIM_Band_III_Anwendungen.pdf",
    "gesamtausgabe": "ARGESIM_SOLVER_STUDY.pdf",
}
DPI = 96
RENDER_ARGS = ["-png", "-r", str(DPI)]
DIRECT = "direct_page_image"
CLOSED = {"verified", "rejected_with_evidence"}
SEVERITIES = {"P0", "P1", "P2", "P3"}
MAX_ARTIFACT_BYTES = 32 * 1024 * 1024
MAX_PNG_BYTES = 64 * 1024 * 1024
MAX_PNG_SCANLINE_BYTES = 128 * 1024 * 1024
INVALIDATION_REASONS = {
    "needs_fix",
    "page_changed",
    "page_relocated",
    "ambiguous_render_hash",
    "prior_finding_open",
    "renderer_changed",
}
ROW_KEYS = (
    "edition page_number pdf_sha256 rendered_page_sha256 inspection_mode "
    "review_status reviewer_id reviewer_model verification_evidence findings"
)
PNG_NAME = re.compile(r"page-(0*[1-9][0-9]*)\.png")
PDFINFO_PAGES = re.compile(r"^Pages:[ \t]+([1-9][0-9]*)[ \t]*$", re.MULTILINE)
VERSION = r"[0-9]+(?:\.[0-9]+)+(?:[-+~][A-Za-z0-9.+_~-]+)?"


class Invalid(ValueError):
    """Input or staging does not satisfy the workflow contract."""


def require(condition, message):
    if not condition:
        raise Invalid(message)


def fields(value, keys, label, optional=""):
    required = set(keys.split())
    allowed = required | set(optional.split())
    require(
        isinstance(value, dict) and required <= value.keys() <= allowed,
        f"{label}: missing or unexpected object fields",
    )


def schema(value, keys, label):
    fields(value, "schema_version " + keys, label)
    require(
        type(value["schema_version"]) is int and value["schema_version"] == 1,
        f"{label}: schema_version must be integer 1",
    )


def integer(value, label, *, maximum=None):
    require(type(value) is int and value >= 1, f"{label}: expected a positive integer")
    require(maximum is None or value <= maximum, f"{label}: integer out of range")
    return value


def array(value, label):
    require(isinstance(value, list), f"{label}: expected a list")
    return value


def nonempty(value, label, minimum=1):
    require(
        isinstance(value, str)
        and len(value.strip()) >= minimum
        and not any(0xD800 <= ord(char) <= 0xDFFF for char in value),
        f"{label}: expected text with at least {minimum} characters",
    )
    return value


def digest(value, label):
    require(
        isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value),
        f"{label}: expected a lowercase SHA256 digest",
    )
    return value


def bytes_digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode("ascii")


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, f"duplicate JSON key {key!r}")
        value[key] = item
    return value


def invalid_constant(value):
    raise Invalid(f"invalid JSON constant {value}")


def absolute(path):
    return Path(os.path.abspath(path))


def file_stamp(info):
    return info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns


class Staging:
    """Track regular files and inventory directories throughout validation."""

    def __init__(self):
        self.files = {}
        self.directories = {}
        self.inventories = {}

    def directory(self, path, *, inventory=False):
        path = absolute(path)
        for part in (*reversed(path.parents), path):
            info = part.lstat()
            require(stat.S_ISDIR(info.st_mode), f"{part}: expected a real directory")
            identity = info.st_dev, info.st_ino
            original = self.directories.setdefault(part, identity)
            require(identity == original, f"{part}: directory changed during validation")
        if inventory:
            stamp = file_stamp(info)
            original = self.inventories.setdefault(path, stamp)
            require(stamp == original, f"{path}: inventory changed during validation")
        return path

    def read(self, path, reader):
        path = absolute(path)
        self.directory(path.parent)
        initial = path.lstat()
        require(stat.S_ISREG(initial.st_mode), f"{path}: expected a regular file")
        stamp = file_stamp(initial)
        original = self.files.setdefault(path, stamp)
        require(stamp == original, f"{path}: file changed during validation")
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(path, flags), "rb") as handle:
            require(file_stamp(os.fstat(handle.fileno())) == stamp, f"{path}: opened file changed")
            result = reader(handle)
            require(file_stamp(os.fstat(handle.fileno())) == stamp, f"{path}: file changed while read")
        require(file_stamp(path.lstat()) == stamp, f"{path}: file changed while read")
        return result

    def verify(self):
        for path, identity in self.directories.items():
            info = path.lstat()
            require(
                stat.S_ISDIR(info.st_mode) and (info.st_dev, info.st_ino) == identity,
                f"{path}: directory changed during validation",
            )
        for paths in (self.files, self.inventories):
            for path, stamp in paths.items():
                require(file_stamp(path.lstat()) == stamp, f"{path}: input changed during validation")

    def artifact(self, path, anchor, label):
        digest(anchor, f"{label} trusted digest")
        raw = self.read(path, lambda handle: handle.read(MAX_ARTIFACT_BYTES + 1))
        require(len(raw) <= MAX_ARTIFACT_BYTES, f"{label}: JSON artifact too large")
        require(bytes_digest(raw) == anchor, f"{label}: exact bytes do not match trusted digest")
        require(raw.startswith(b"{") and raw.endswith(b"}\n"), f"{label}: expected one final LF")
        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=invalid_constant,
        )


def emit_files(staging, outputs):
    """Stage complete contents first and atomically publish without clobbering."""
    paths = [absolute(path) for path, _ in outputs]
    require(len(paths) == len(set(paths)), "output paths must be distinct")
    for path in paths:
        staging.directory(path.parent)
        require(not os.path.lexists(path), f"{path}: output path already exists")
        require(
            not any(root in path.parents for root in staging.inventories),
            f"{path}: output path is inside the input render inventory",
        )

    temporary = []
    published = []
    try:
        for path, (_, data) in zip(paths, outputs):
            with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".w08-", delete=False) as handle:
                temp = Path(handle.name)
                temporary.append(temp)
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        staging.verify()
        digests = []
        for path, temp, (_, data) in zip(paths, temporary, outputs):
            os.link(temp, path, follow_symlinks=False)
            published.append((path, temp))
            readback = path.read_bytes()
            require(readback == data, f"{path}: output readback differs")
            digests.append(bytes_digest(readback))
        return digests
    except BaseException:
        for path, temp in reversed(published):
            try:
                if os.path.samestat(path.lstat(), temp.lstat()):
                    path.unlink()
            except FileNotFoundError:
                continue
        raise
    finally:
        for temp in temporary:
            temp.unlink(missing_ok=True)


def file_digest(handle):
    hasher = hashlib.sha256()
    for block in iter(lambda: handle.read(1024 * 1024), b""):
        hasher.update(block)
    return hasher.hexdigest()


def run_poppler(command):
    process = subprocess.run(
        command,
        check=False,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        env={**os.environ, "LC_ALL": "C"},
        timeout=60,
    )
    require(process.returncode == 0, f"{command[0]} failed with exit code {process.returncode}")
    return (
        process.stdout.decode("utf-8", errors="replace"),
        process.stderr.decode("utf-8", errors="replace"),
    )


def local_renderer():
    stdout, stderr = run_poppler(["pdftoppm", "-v"])
    versions = re.findall(rf"^pdftoppm version ({VERSION})[ \t]*$", stdout + "\n" + stderr, re.MULTILINE)
    require(len(versions) == 1, "cannot determine the local pdftoppm version")
    return {"tool": "pdftoppm", "version": versions[0], "dpi": DPI, "args": RENDER_ARGS}


def physical_page_count(pdf):
    stdout, _ = run_poppler(["pdfinfo", str(pdf)])
    counts = PDFINFO_PAGES.findall(stdout)
    require(len(counts) == 1, f"{pdf}: pdfinfo did not report one positive page count")
    return int(counts[0])


def page_name(name, label):
    match = PNG_NAME.fullmatch(name)
    require(match is not None and len(name) <= 255, f"{label}: invalid PNG page filename")
    return int(match[1])


def canonical_png_name(number, count):
    return f"page-{number:0{len(str(count))}d}.png"


def pass_layout(width, height, bits, interlace):
    """Compute PNG scanline sizes for standard or Adam7 image data."""
    if not interlace:
        return [((width * bits + 7) // 8 + 1, height)]
    passes = (
        (0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
        (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2),
    )
    layout = []
    for x, y, dx, dy in passes:
        if width > x and height > y:
            columns = (width - x + dx - 1) // dx
            rows = (height - y + dy - 1) // dy
            layout.append(((columns * bits + 7) // 8 + 1, rows))
    return layout


def validate_scanlines(chunks, layout, label):
    stream = zlib.decompressobj()
    offset = 0
    next_filter = 0
    remaining_passes = iter(layout)
    row_size, rows = next(remaining_passes)
    pass_end = row_size * rows
    for chunk in chunks:
        buffered = False
        while chunk or buffered:
            pixels = stream.decompress(chunk, 65536)
            chunk = stream.unconsumed_tail
            buffered = len(pixels) == 65536 and not stream.eof
            end = offset + len(pixels)
            while next_filter < end:
                if next_filter == pass_end:
                    following = next(remaining_passes, None)
                    require(following is not None, f"{label}: PNG has extra scanline data")
                    row_size, rows = following
                    pass_end += row_size * rows
                stop = min(end, pass_end)
                require(
                    all(value <= 4 for value in pixels[next_filter - offset:stop - offset:row_size]),
                    f"{label}: invalid PNG scanline filter",
                )
                consumed_rows = (stop - next_filter + row_size - 1) // row_size
                next_filter += consumed_rows * row_size
            offset = end
            require(not stream.unused_data, f"{label}: trailing PNG compression data")
    require(
        stream.eof and offset == pass_end and next(remaining_passes, None) is None,
        f"{label}: truncated PNG scanline data",
    )


def png_digest(handle, label, expected=None):
    raw = handle.read(MAX_PNG_BYTES + 1)
    require(len(raw) <= MAX_PNG_BYTES, f"{label}: PNG file too large")
    actual = bytes_digest(raw)
    require(expected is None or actual == expected, f"{label}: PNG digest differs from manifest")
    require(raw.startswith(b"\x89PNG\r\n\x1a\n"), f"{label}: invalid PNG signature")
    view = memoryview(raw)
    offset = 8
    layout = None
    color = depth = 0
    has_palette = False
    idat = []
    after_idat = False
    while offset + 12 <= len(raw):
        length, kind = struct.unpack_from(">I4s", raw, offset)
        end = offset + length + 12
        require(length < 2**31 and end <= len(raw), f"{label}: invalid PNG chunk length")
        require(re.fullmatch(rb"[A-Za-z]{2}[A-Z][A-Za-z]", kind), f"{label}: invalid PNG chunk type")
        payload = view[offset + 8:end - 4]
        crc = struct.unpack_from(">I", raw, end - 4)[0]
        require(zlib.crc32(payload, zlib.crc32(kind)) == crc, f"{label}: invalid PNG chunk checksum")
        if layout is None:
            require(kind == b"IHDR" and length == 13, f"{label}: missing PNG IHDR")
            width, height, depth, color, compression, filters, interlace = struct.unpack(
                ">IIBBBBB", payload,
            )
            depths = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
            require(
                0 < width < 2**31 and 0 < height < 2**31
                and depth in depths.get(color, ())
                and compression == filters == 0 and interlace in (0, 1),
                f"{label}: invalid PNG IHDR",
            )
            channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color]
            layout = pass_layout(width, height, depth * channels, interlace)
            require(
                sum(row_bytes * rows for row_bytes, rows in layout) <= MAX_PNG_SCANLINE_BYTES,
                f"{label}: PNG scanline extent too large",
            )
        elif kind == b"IEND":
            require(length == 0 and end == len(raw) and idat, f"{label}: invalid PNG IEND")
            validate_scanlines(idat, layout, label)
            return actual
        elif kind == b"IDAT":
            require(not after_idat and (color != 3 or has_palette), f"{label}: misplaced PNG IDAT")
            idat.append(payload)
        elif kind == b"PLTE":
            limit = 2**depth if color == 3 else 256
            require(
                not has_palette and not idat and color in (2, 3, 6)
                and 0 < length <= limit * 3 and length % 3 == 0,
                f"{label}: invalid PNG palette",
            )
            has_palette = True
        else:
            require(kind[0:1].islower(), f"{label}: unexpected critical PNG chunk")
            after_idat = bool(idat)
        offset = end
    raise Invalid(f"{label}: missing PNG IEND")


def scan_inventory(staging, pdf_dir, render_root, renderer, expected_editions=None):
    pdf_dir = staging.directory(pdf_dir)
    render_root = staging.directory(render_root, inventory=True)
    require({path.name for path in render_root.iterdir()} == PDFS.keys(), "invalid render edition inventory")
    editions = {}
    for edition, filename in PDFS.items():
        expected = expected_editions[edition] if expected_editions is not None else None
        pdf = pdf_dir / filename
        pdf_sha = staging.read(pdf, file_digest)
        require(expected is None or pdf_sha == expected["pdf_sha256"], f"{pdf}: PDF digest differs from manifest")
        count = physical_page_count(pdf)
        require(staging.read(pdf, file_digest) == pdf_sha, f"{pdf}: SHA256 changed during pdfinfo")
        require(expected is None or count == expected["page_count"], f"{pdf}: page count differs from manifest")
        directory = staging.directory(render_root / edition, inventory=True)
        numbered = {}
        for path in sorted(directory.iterdir()):
            number = page_name(path.name, str(path))
            require(number <= count, f"{path}: page outside physical PDF range")
            require(number not in numbered, f"{path}: duplicate numeric page alias")
            relative = f"{edition}/{path.name}"
            expected_sha = None
            if expected is not None:
                expected_page = expected["pages"][number - 1]
                require(relative == expected_page["path"], f"{path}: PNG path differs from manifest")
                expected_sha = expected_page["rendered_page_sha256"]
            numbered[number] = {
                "page_number": number,
                "rendered_page_sha256": staging.read(
                    path, lambda handle: png_digest(handle, path, expected_sha),
                ),
                "path": relative,
            }
        require(
            all(page["path"] == f"{edition}/{canonical_png_name(n, count)}" for n, page in numbered.items()),
            f"{edition}: inconsistent Poppler page padding",
        )
        require(len(numbered) == count, f"{edition}: missing rendered pages")
        editions[edition] = {
            "pdf_filename": filename,
            "pdf_sha256": pdf_sha,
            "page_count": count,
            "pages": [numbered[number] for number in range(1, count + 1)],
        }
    return {"schema_version": 1, "renderer": renderer, "editions": editions}


def validate_manifest(manifest):
    schema(manifest, "renderer editions", "manifest")
    renderer = manifest["renderer"]
    fields(renderer, "tool version dpi args", "renderer")
    require(
        renderer["tool"] == "pdftoppm" and type(renderer["dpi"]) is int
        and renderer["dpi"] == DPI and renderer["args"] == RENDER_ARGS
        and isinstance(renderer["version"], str) and re.fullmatch(VERSION, renderer["version"]),
        "manifest: invalid renderer configuration",
    )
    fields(manifest["editions"], " ".join(PDFS), "manifest editions")
    for edition, filename in PDFS.items():
        record = manifest["editions"][edition]
        fields(record, "pdf_filename pdf_sha256 page_count pages", edition)
        require(record["pdf_filename"] == filename, f"{edition}: unexpected PDF filename")
        digest(record["pdf_sha256"], f"{edition} PDF")
        count = integer(record["page_count"], f"{edition} page count")
        pages = array(record["pages"], f"{edition} manifest pages")
        require(len(pages) == count, f"{edition}: manifest page count mismatch")
        for number, page in enumerate(pages, 1):
            label = f"{edition} page {number}"
            fields(page, "page_number rendered_page_sha256 path", label)
            require(integer(page["page_number"], label) == number, f"{label}: page order mismatch")
            digest(page["rendered_page_sha256"], label)
            path = page["path"]
            prefix = edition + "/"
            require(isinstance(path, str) and path.startswith(prefix), f"{label}: invalid relative path")
            require(page_name(path[len(prefix):], label) == number, f"{label}: relative path page mismatch")
            require(path == prefix + canonical_png_name(number, count), f"{label}: invalid Poppler page padding")
    return manifest


def live_manifest(staging, args):
    manifest = validate_manifest(staging.artifact(args.manifest, args.manifest_sha256, "manifest"))
    scan_inventory(staging, args.pdf_dir, args.render_root, manifest["renderer"], manifest["editions"])
    return manifest


def validate_finding(finding, label):
    fields(finding, "finding_id severity status", label, optional="verification_evidence")
    identifier = nonempty(finding["finding_id"], f"{label} ID")
    require(identifier == identifier.strip(), f"{label}: finding ID has surrounding whitespace")
    severity = nonempty(finding["severity"], f"{label} severity")
    require(severity in SEVERITIES, f"{label}: invalid finding severity")
    status = nonempty(finding["status"], f"{label} status")
    require(status == status.strip(), f"{label}: finding status has surrounding whitespace")
    if status in CLOSED:
        nonempty(finding.get("verification_evidence"), f"{label} evidence", 8)
    elif "verification_evidence" in finding:
        nonempty(finding["verification_evidence"], f"{label} evidence", 0)
    return identifier


def validate_row(row, edition, pdf_sha, page, *, pending=False):
    label = f"{edition} page {page['page_number']}"
    fields(row, ROW_KEYS, label)
    require(
        row["edition"] == edition and integer(row["page_number"], label) == page["page_number"]
        and row["pdf_sha256"] == pdf_sha and row["rendered_page_sha256"] == page["rendered_page_sha256"],
        f"{label}: edition, physical page or PDF/PNG digest mismatch",
    )
    status = nonempty(row["review_status"], f"{label} review status")
    findings = array(row["findings"], f"{label} findings")
    if pending and status == "pending":
        require(
            row["inspection_mode"] == "pending" and row["reviewer_id"] == ""
            and row["reviewer_model"] == "" and row["verification_evidence"] == "" and not findings,
            f"{label}: invalid pending evidence",
        )
        return {}

    require(status in {"verified", "needs_fix"}, f"{label}: invalid review status")
    require(row["inspection_mode"] == DIRECT, f"{label}: direct page image inspection required")
    nonempty(row["reviewer_id"], f"{label} reviewer ID")
    nonempty(row["reviewer_model"], f"{label} reviewer model")
    nonempty(row["verification_evidence"], f"{label} evidence", 8)
    by_id = {}
    for finding in findings:
        identifier = validate_finding(finding, f"{label} finding")
        require(identifier not in by_id, f"{label}: duplicate finding ID {identifier!r}")
        by_id[identifier] = finding
    has_open = any(finding["status"] not in CLOSED for finding in findings)
    require(
        has_open == (status == "needs_fix"),
        f"{label}: verified requires closed findings and needs_fix requires an open finding",
    )
    return by_id


def pending_row(edition, pdf_sha, page):
    return {
        "edition": edition,
        "page_number": page["page_number"],
        "pdf_sha256": pdf_sha,
        "rendered_page_sha256": page["rendered_page_sha256"],
        "inspection_mode": "pending",
        "review_status": "pending",
        "reviewer_id": "",
        "reviewer_model": "",
        "verification_evidence": "",
        "findings": [],
    }


def validate_closure(closure, obligation):
    fields(
        closure,
        "manifest_sha256 edition page_number pdf_sha256 rendered_page_sha256 reviewer_id "
        "reviewer_model status verification_evidence",
        "prior finding closure",
    )
    require(closure["edition"] == obligation["edition"], "prior finding closure: edition mismatch")
    integer(closure["page_number"], "closure page number")
    for key in ("manifest_sha256", "pdf_sha256", "rendered_page_sha256"):
        digest(closure[key], f"closure {key}")
    require(nonempty(closure["status"], "closure status") in CLOSED, "invalid prior finding closure")
    nonempty(closure["reviewer_id"], "closure reviewer ID")
    nonempty(closure["reviewer_model"], "closure reviewer model")
    nonempty(closure["verification_evidence"], "closure evidence", 8)


def validate_ledger(ledger):
    by_id = {}
    for obligation in array(ledger, "prior findings"):
        fields(obligation, "edition page_number manifest_sha256 pdf_sha256 finding closure", "prior finding")
        require(nonempty(obligation["edition"], "prior finding edition") in PDFS, "unknown prior finding edition")
        integer(obligation["page_number"], "prior finding page number")
        digest(obligation["manifest_sha256"], "prior finding manifest")
        digest(obligation["pdf_sha256"], "prior finding PDF")
        finding = obligation["finding"]
        identifier = validate_finding(finding, "prior finding")
        require(finding["status"] not in CLOSED, "prior finding origin must record an open finding")
        require(identifier not in by_id, f"duplicate prior finding ID {identifier!r}")
        if obligation["closure"] is not None:
            validate_closure(obligation["closure"], obligation)
        by_id[identifier] = obligation
    require(list(by_id) == sorted(by_id), "prior findings are out of order")
    return by_id


def validate_metadata(state, rows, key, extras):
    index = {}
    for record in array(state[key], key):
        fields(record, "edition page_number " + extras, key)
        edition = nonempty(record["edition"], f"{key} edition")
        page = integer(record["page_number"], f"{key} page")
        coordinate = edition, page
        require(coordinate in rows and coordinate not in index, f"{key}: unknown or duplicate page")
        index[coordinate] = record
    require(list(index) == sorted(index), f"{key}: page metadata out of order")
    return index


def validate_state(state, manifest, manifest_sha):
    schema(
        state,
        "manifest_sha256 previous_manifest_sha256 shards_sha256 editions prior_findings carried invalidated",
        "state",
    )
    require(state["manifest_sha256"] == manifest_sha, "state: manifest linkage mismatch")
    digest(state["shards_sha256"], "state shard snapshot")
    previous = state["previous_manifest_sha256"]
    if previous is not None:
        digest(previous, "state previous manifest")
    else:
        require(
            not state["carried"] and not state["invalidated"] and not state["prior_findings"],
            "initial state cannot contain prior review metadata",
        )
    fields(state["editions"], " ".join(PDFS), "state editions")
    ledger = validate_ledger(state["prior_findings"])
    rows = {}
    findings = {}
    for edition, expected in manifest["editions"].items():
        record = state["editions"][edition]
        fields(record, "pdf_sha256 page_count pages", f"{edition} state")
        require(record["pdf_sha256"] == expected["pdf_sha256"], f"{edition}: state PDF digest mismatch")
        count = integer(record["page_count"], f"{edition} state page count")
        pages = array(record["pages"], f"{edition} state pages")
        require(len(pages) == count == expected["page_count"], f"{edition}: state page count mismatch")
        for row, page in zip(pages, expected["pages"]):
            coordinate = edition, page["page_number"]
            for identifier, finding in validate_row(
                row, edition, expected["pdf_sha256"], page, pending=True,
            ).items():
                require(identifier not in findings, f"duplicate state finding ID {identifier!r}")
                findings[identifier] = finding
                if identifier in ledger:
                    original = ledger[identifier]["finding"]
                    closure = ledger[identifier]["closure"]
                    require(
                        closure is not None and finding["severity"] == original["severity"]
                        and finding["status"] == closure["status"]
                        and finding["verification_evidence"] == closure["verification_evidence"]
                        and coordinate == (closure["edition"], closure["page_number"])
                        and row["rendered_page_sha256"] == closure["rendered_page_sha256"]
                        and row["reviewer_id"] == closure["reviewer_id"]
                        and row["reviewer_model"] == closure["reviewer_model"],
                        f"state finding {identifier!r} conflicts with its prior obligation",
                    )
            rows[coordinate] = row

    carried = validate_metadata(state, rows, "carried", "origin_manifest_sha256 origin_pdf_sha256")
    invalidated = validate_metadata(state, rows, "invalidated", "reason")
    require(not carried.keys() & invalidated.keys(), "state: carried and invalidated pages overlap")
    open_prior_pages = {
        (item["edition"], item["page_number"]) for item in ledger.values() if item["closure"] is None
    }
    for coordinate, origin in carried.items():
        digest(origin["origin_manifest_sha256"], "carried origin manifest")
        digest(origin["origin_pdf_sha256"], "carried origin PDF")
        require(
            rows[coordinate]["review_status"] == "verified" and coordinate not in open_prior_pages,
            "state: carried page lacks valid verification",
        )
    for record in invalidated.values():
        reason = nonempty(record["reason"], "invalidation reason")
        require(reason in INVALIDATION_REASONS, "state: invalidation reason is unknown")
    return rows, carried, ledger


def page_locations(record):
    by_digest = {}
    for page in record["pages"]:
        by_digest.setdefault(page["rendered_page_sha256"], set()).add(page["page_number"])
    return by_digest


def prior_ledger(old_state, old_rows, ledger):
    for (edition, number), row in old_rows.items():
        for finding in row["findings"]:
            if finding["status"] in CLOSED:
                continue
            identifier = finding["finding_id"]
            ledger[identifier] = {
                "edition": edition,
                "page_number": number,
                "manifest_sha256": old_state["manifest_sha256"],
                "pdf_sha256": row["pdf_sha256"],
                "finding": finding,
                "closure": None,
            }
    return ledger


def invalidation_reason(row, page, source_locations, new_locations, compatible, open_prior, pdf_changed):
    if row is not None and row["review_status"] == "needs_fix":
        return "needs_fix"
    image_sha = page["rendered_page_sha256"]
    before = source_locations.get(image_sha, set())
    after = new_locations[image_sha]
    number = page["page_number"]
    if row is None or row["review_status"] != "verified":
        return "page_relocated" if before and number not in before else None
    if open_prior:
        return "prior_finding_open"
    if not compatible:
        return "renderer_changed"
    if pdf_changed and (len(before) > 1 or len(after) > 1):
        return "ambiguous_render_hash"
    if before - after and after - before:
        return "page_relocated"
    if row["rendered_page_sha256"] != image_sha:
        return "page_relocated" if before else "page_changed"
    return None


def create_plan(staging, args, manifest):
    old_options = (args.old_manifest, args.old_manifest_sha256, args.old_state, args.old_state_sha256)
    has_old = all(option is not None for option in old_options)
    require(has_old or not any(option is not None for option in old_options), "old snapshot options are all-or-none")
    batch_size = integer(args.batch_size, "batch size")
    old_manifest = None
    old_rows, old_carried, ledger = {}, {}, {}
    if has_old:
        old_manifest = validate_manifest(staging.artifact(
            args.old_manifest, args.old_manifest_sha256, "old manifest",
        ))
        old_state = staging.artifact(args.old_state, args.old_state_sha256, "old state")
        old_rows, old_carried, ledger = validate_state(old_state, old_manifest, args.old_manifest_sha256)
        ledger = prior_ledger(old_state, old_rows, ledger)
    open_prior_pages = {
        (item["edition"], item["page_number"]) for item in ledger.values() if item["closure"] is None
    }
    editions_with_open_prior = {edition for edition, _ in open_prior_pages}
    shards = {"schema_version": 1, "manifest_sha256": args.manifest_sha256, "shards": []}
    state = {
        "schema_version": 1,
        "manifest_sha256": args.manifest_sha256,
        "previous_manifest_sha256": args.old_manifest_sha256,
        "editions": {},
        "prior_findings": [ledger[identifier] for identifier in sorted(ledger)],
        "carried": [],
        "invalidated": [],
    }
    compatible = old_manifest is not None and old_manifest["renderer"] == manifest["renderer"]
    for edition, record in manifest["editions"].items():
        old_edition = old_manifest["editions"][edition] if old_manifest else None
        pdf_changed = old_edition is not None and old_edition["pdf_sha256"] != record["pdf_sha256"]
        source_locations = page_locations(old_edition) if old_edition else {}
        new_locations = page_locations(record)
        rows = []
        pending = []
        for page in record["pages"]:
            number = page["page_number"]
            coordinate = edition, number
            old = old_rows.get(coordinate)
            reason = invalidation_reason(
                old, page, source_locations, new_locations, compatible, coordinate in open_prior_pages, pdf_changed,
            )
            if old is not None and old["review_status"] == "verified" and reason is None:
                origin = old_carried.get(coordinate)
                if origin is None:
                    origin = {
                        "edition": edition,
                        "page_number": number,
                        "origin_manifest_sha256": args.old_manifest_sha256,
                        "origin_pdf_sha256": old["pdf_sha256"],
                    }
                state["carried"].append(origin)
                rows.append({**old, "pdf_sha256": record["pdf_sha256"]})
            else:
                if reason is not None:
                    state["invalidated"].append({"edition": edition, "page_number": number, "reason": reason})
                rows.append(pending_row(edition, record["pdf_sha256"], page))
                pending.append(number)
        if not pending and edition in editions_with_open_prior:
            # A removed page can leave an obligation with no pending page on
            # which a reviewer can submit an explicitly evidenced closure.
            last = record["pages"][-1]
            number = last["page_number"]
            state["carried"].pop()
            state["invalidated"].append({
                "edition": edition, "page_number": number, "reason": "prior_finding_open",
            })
            rows[-1] = pending_row(edition, record["pdf_sha256"], last)
            pending.append(number)
        state["editions"][edition] = {
            "pdf_sha256": record["pdf_sha256"], "page_count": record["page_count"], "pages": rows,
        }
        for index, start in enumerate(range(0, len(pending), batch_size), 1):
            shards["shards"].append({
                "shard_id": f"{edition}-B{index:03d}",
                "edition": edition,
                "pdf_sha256": record["pdf_sha256"],
                "page_numbers": pending[start:start + batch_size],
            })
    state["shards_sha256"] = bytes_digest(json_bytes(shards))
    return state, shards


def verify_shards(shards, state, rows, carried):
    schema(shards, "manifest_sha256 shards", "shards")
    require(shards["manifest_sha256"] == state["manifest_sha256"], "shards: manifest linkage mismatch")
    assignments = {}
    assigned = set()
    for shard in array(shards["shards"], "shard list"):
        fields(shard, "shard_id edition pdf_sha256 page_numbers", "shard")
        identifier = nonempty(shard["shard_id"], "shard ID")
        require(identifier not in assignments, f"duplicate shard ID {identifier!r}")
        edition = nonempty(shard["edition"], "shard edition")
        require(edition in PDFS, f"shard {identifier}: unknown edition")
        require(shard["pdf_sha256"] == state["editions"][edition]["pdf_sha256"], "shard: PDF digest mismatch")
        numbers = array(shard["page_numbers"], "shard page numbers")
        require(numbers, f"shard {identifier}: empty assignment")
        coordinates = []
        for number in numbers:
            coordinate = edition, integer(number, f"shard {identifier} page")
            require(coordinate in rows and coordinate not in carried, f"shard {identifier}: invalid page")
            require(coordinate not in assigned, f"shard {identifier}: overlapping page assignment")
            assigned.add(coordinate)
            coordinates.append(coordinate)
        require(coordinates == sorted(coordinates), f"shard {identifier}: page numbers out of order")
        pending_count = sum(rows[key]["review_status"] == "pending" for key in coordinates)
        require(pending_count in (0, len(coordinates)), f"shard {identifier}: partially ingested state")
        assignments[identifier] = coordinates
    require(assigned == rows.keys() - carried.keys(), "shards: assignment is not an exact coverage partition")
    return assignments


def apply_batch(batch, state, manifest, rows, ledger, assignments):
    schema(batch, "manifest_sha256 shard_id pages", "batch")
    require(batch["manifest_sha256"] == state["manifest_sha256"], "batch: manifest linkage mismatch")
    identifier = nonempty(batch["shard_id"], "batch shard ID")
    require(identifier in assignments, f"batch: unknown shard {identifier!r}")
    expected = set(assignments[identifier])
    require(all(rows[key]["review_status"] == "pending" for key in expected), "batch: shard was already ingested")
    seen = set()
    existing = {finding["finding_id"] for row in rows.values() for finding in row["findings"]}
    for row in array(batch["pages"], "batch pages"):
        fields(row, ROW_KEYS, "batch page")
        edition = nonempty(row["edition"], "batch edition")
        number = integer(row["page_number"], "batch page number")
        coordinate = edition, number
        require(coordinate in expected and coordinate not in seen, "batch: duplicate or unassigned page")
        seen.add(coordinate)
        record = manifest["editions"][edition]
        findings = validate_row(row, edition, record["pdf_sha256"], record["pages"][number - 1])
        for finding_id, finding in findings.items():
            require(finding_id not in existing, f"duplicate finding ID {finding_id!r}")
            existing.add(finding_id)
            if finding_id in ledger:
                prior = ledger[finding_id]
                require(
                    prior["closure"] is None and edition == prior["edition"]
                    and finding["severity"] == prior["finding"]["severity"] and finding["status"] in CLOSED,
                    f"finding {finding_id!r}: prior obligation requires explicit matching closure",
                )
                prior["closure"] = {
                    **{key: row[key] for key in (
                        "edition", "page_number", "pdf_sha256", "rendered_page_sha256",
                        "reviewer_id", "reviewer_model",
                    )},
                    "manifest_sha256": state["manifest_sha256"],
                    "status": finding["status"],
                    "verification_evidence": finding["verification_evidence"],
                }
        state["editions"][edition]["pages"][number - 1] = row
    require(seen == expected, "batch: missing assigned pages")


def summarize(manifest, state=None):
    editions = {}
    for edition, record in manifest["editions"].items():
        counts = dict(total=record["page_count"], verified=0, needs_fix=0, pending=0,
                      carried=0, invalidated=0, open_findings=0)
        if state is None:
            counts["pending"] = counts["total"]
        else:
            for row in state["editions"][edition]["pages"]:
                counts[row["review_status"]] += 1
                counts["open_findings"] += sum(item["status"] not in CLOSED for item in row["findings"])
        editions[edition] = counts
    if state is not None:
        for key in ("carried", "invalidated"):
            for item in state[key]:
                editions[item["edition"]][key] += 1
        for item in state["prior_findings"]:
            editions[item["edition"]]["open_findings"] += item["closure"] is None
    totals = {key: sum(item[key] for item in editions.values()) for key in editions["band1"]}
    return {"schema_version": 1, "status": "ok", **totals, "editions": editions}


def markdown_report(summary):
    columns = ("total", "verified", "needs_fix", "pending", "carried", "invalidated", "open_findings")
    lines = [
        "# W08 visual review status",
        "",
        "| Edition | " + " | ".join(key.replace("_", " ").capitalize() for key in columns) + " |",
        "| --- | " + " | ".join("---:" for _ in columns) + " |",
    ]
    for edition, counts in (*summary["editions"].items(), ("Total", summary)):
        lines.append(f"| {edition} | " + " | ".join(str(counts[key]) for key in columns) + " |")
    return ("\n".join(lines) + "\n").encode("ascii")


def export_matrix_payload(manifest, state, manifest_sha, state_sha):
    editions = {}
    for edition, filename in PDFS.items():
        ed_manifest = manifest["editions"][edition]
        ed_state = state["editions"][edition]
        pages = []
        for row in ed_state["pages"]:
            require(
                row["review_status"] == "verified" and row["inspection_mode"] == DIRECT,
                f"{edition} page {row['page_number']}: requires verified direct_page_image review",
            )
            require(
                not any(finding["status"] not in CLOSED for finding in row["findings"]),
                f"{edition} page {row['page_number']}: open findings remain",
            )
            pages.append({
                "edition": row["edition"],
                "page_number": row["page_number"],
                "pdf_sha256": row["pdf_sha256"],
                "rendered_page_sha256": row["rendered_page_sha256"],
                "inspection_mode": row["inspection_mode"],
                "reviewer_id": row["reviewer_id"],
                "reviewer_model": row["reviewer_model"],
                "review_status": row["review_status"],
                "findings": [dict(item) for item in row["findings"]],
                "verification_evidence": row["verification_evidence"],
            })
        editions[edition] = {
            "edition": edition,
            "pdf_filename": filename,
            "pdf_sha256": ed_manifest["pdf_sha256"],
            "page_count": ed_manifest["page_count"],
            "pages": pages,
        }
    return {
        "schema_version": "1.0",
        "workflow": "W08",
        "manifest_sha256": manifest_sha,
        "state_sha256": state_sha,
        "renderer": dict(manifest["renderer"]),
        "editions": editions,
    }


def command(args):
    staging = Staging()
    if args.command == "render-manifest":
        manifest = scan_inventory(staging, args.pdf_dir, args.render_root, local_renderer())
        manifest_sha, = emit_files(staging, [(args.output, json_bytes(manifest))])
        return {**summarize(manifest), "manifest_sha256": manifest_sha}

    manifest = live_manifest(staging, args)
    if args.command == "plan-shards":
        state, shards = create_plan(staging, args, manifest)
        rows, carried, _ = validate_state(state, manifest, args.manifest_sha256)
        verify_shards(shards, state, rows, carried)
        state_sha, shards_sha = emit_files(
            staging, [(args.state_out, json_bytes(state)), (args.shards_out, json_bytes(shards))],
        )
        return {
            **summarize(manifest, state),
            "manifest_sha256": args.manifest_sha256,
            "state_sha256": state_sha,
            "shards_sha256": shards_sha,
        }

    state = staging.artifact(args.state, args.state_sha256, "state")
    rows, carried, ledger = validate_state(state, manifest, args.manifest_sha256)
    if args.command == "ingest-batch":
        shards = staging.artifact(args.shards, args.shards_sha256, "shards")
        require(args.shards_sha256 == state["shards_sha256"], "state: shard snapshot linkage mismatch")
        assignments = verify_shards(shards, state, rows, carried)
        batch = staging.artifact(args.batch, args.batch_sha256, "batch")
        apply_batch(batch, state, manifest, rows, ledger, assignments)
        validate_state(state, manifest, args.manifest_sha256)
        state_sha, = emit_files(staging, [(args.state_out, json_bytes(state))])
        return {**summarize(manifest, state), "state_sha256": state_sha}

    summary = summarize(manifest, state)
    if args.command == "validate-release":
        staging.verify()
        summary["status"] = (
            "pass" if summary["verified"] == summary["total"] and summary["open_findings"] == 0 else "fail"
        )
        return summary

    if args.command == "export-matrix":
        staging.verify()
        release_ok = (
            summary["verified"] == summary["total"]
            and summary["needs_fix"] == 0
            and summary["pending"] == 0
            and summary["open_findings"] == 0
            and all(item["closure"] is not None for item in state["prior_findings"])
        )
        require(
            release_ok,
            "export-matrix: validate-release failed (incomplete verified coverage or open findings/obligations)",
        )
        matrix = export_matrix_payload(
            manifest, state, args.manifest_sha256, args.state_sha256,
        )
        matrix_sha, = emit_files(staging, [(args.output, json_bytes(matrix))])
        return {
            **summary,
            "manifest_sha256": args.manifest_sha256,
            "state_sha256": args.state_sha256,
            "matrix_sha256": matrix_sha,
            "output": str(args.output),
        }

    outputs = []
    if args.json_out is not None:
        outputs.append((args.json_out, json_bytes(summary)))
    if args.markdown_out is not None:
        outputs.append((args.markdown_out, markdown_report(summary)))
    emit_files(staging, outputs)
    return summary


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in (
        "render-manifest",
        "plan-shards",
        "ingest-batch",
        "validate-release",
        "status-report",
        "export-matrix",
    ):
        sub = commands.add_parser(name, allow_abbrev=False)
        sub.add_argument("--pdf-dir", type=Path, required=True)
        sub.add_argument("--render-root", type=Path, required=True)
        if name == "render-manifest":
            sub.add_argument("--output", type=Path, required=True)
            continue
        sub.add_argument("--manifest", type=Path, required=True)
        sub.add_argument("--manifest-sha256", required=True)
        if name in {"plan-shards", "ingest-batch"}:
            sub.add_argument("--state-out", type=Path, required=True)
        if name == "plan-shards":
            sub.add_argument("--shards-out", type=Path, required=True)
            sub.add_argument("--batch-size", type=int, default=10)
            sub.add_argument("--old-manifest", type=Path)
            sub.add_argument("--old-manifest-sha256")
            sub.add_argument("--old-state", type=Path)
            sub.add_argument("--old-state-sha256")
            continue
        sub.add_argument("--state", type=Path, required=True)
        sub.add_argument("--state-sha256", required=True)
        if name == "ingest-batch":
            sub.add_argument("--shards", type=Path, required=True)
            sub.add_argument("--shards-sha256", required=True)
            sub.add_argument("--batch", type=Path, required=True)
            sub.add_argument("--batch-sha256", required=True)
        if name == "status-report":
            sub.add_argument("--json-out", type=Path)
            sub.add_argument("--markdown-out", type=Path)
        if name == "export-matrix":
            sub.add_argument("--output", type=Path, required=True)
    return parser.parse_args(argv)


def main(argv=None):
    args = arguments(argv)
    try:
        summary = command(args)
    except (ValueError, OSError, RecursionError, subprocess.SubprocessError, zlib.error) as error:
        print(f"{args.command}: {error}", file=sys.stderr)
        return 1
    sys.stdout.write(json_bytes(summary).decode("ascii"))
    if summary["status"] == "fail":
        print("validate-release: incomplete direct coverage or open findings", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
