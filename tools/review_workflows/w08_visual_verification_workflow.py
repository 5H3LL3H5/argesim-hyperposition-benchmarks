#!/usr/bin/env python3
"""Offline direct-page review coordination for four W08 editions.

Use private staging with a single coordinator writer and immutable inputs during
each invocation. Seal output digests out of band and advance one state at a time.
Each output is published atomically to an unused path. A multi-output invocation
rolls back on a reported publication failure. After a process or system crash,
discard any unsealed outputs and restart from the last sealed input state.

The manifest records staged bytes. Without a coordinator-pinned producer
receipt, renderer.version is a local observation (legacy manifests are also
unverified for producer). Direct visual observations come from reviewers.
Neither an import nor a producer receipt is an independent rerender. Release
still requires the independent Mathilda G-DID-08 rerender and signed decisions.

normalize-cloud-shards consumes raw extracted JSON, not Markdown. Supply each
part in order as --cloud-part PATH SHA256 and externally pin the local state,
shards, manifest, and --cloud-assignment JSON. The schema_version 1 assignment
maps task_id, cloud_shard_id, and assignment_comment_id to pipeline_shard_id;
also pin commit_sha, run_id, artifact_id, owner, reviewer_id and reviewer_model.
Include original_shard_id and untiled_assignment_comment_id for an untiled
replacement that declares them. Write the batch to --output and seal it
separately before ingest. An observer version difference is not a byte mismatch
or evidence of an independent rerender.

Replan any legacy prior state before submitting a persistent or reopened finding.
A new open observation uses the original finding ID, severity, and edition, but
may identify a different physical page. It is not a verified closure.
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


def schema(value, keys, label, optional=""):
    fields(value, "schema_version " + keys, label, optional=optional)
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

    def artifact(self, path, anchor, label, *, extracted=False):
        digest(anchor, f"{label} trusted digest")
        raw = self.read(path, lambda handle: handle.read(MAX_ARTIFACT_BYTES + 1))
        require(len(raw) <= MAX_ARTIFACT_BYTES, f"{label}: JSON artifact too large")
        require(bytes_digest(raw) == anchor, f"{label}: exact bytes do not match trusted digest")
        require(extracted or (raw.startswith(b"{") and raw.endswith(b"}\n")),
                f"{label}: expected one final LF")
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


UNVERIFIED_IMPORT = "unverified_import"
PINNED_PRODUCER = "coordinator_pinned_producer_receipt"


def render_provenance(manifest):
    # Historical manifests called the local probe a producer version. It was not.
    return manifest.get("render_provenance", {"kind": UNVERIFIED_IMPORT})


def producer_version(manifest):
    if render_provenance(manifest)["kind"] == PINNED_PRODUCER:
        return manifest["renderer"]["version"]
    return None


def validate_manifest(manifest, *, producer_receipt=False):
    label = "producer receipt" if producer_receipt else "manifest"
    schema(manifest, "renderer editions", label, optional="" if producer_receipt else "render_provenance")
    provenance = render_provenance(manifest)
    fields(provenance, "kind", "render provenance", optional="receipt_sha256")
    if provenance["kind"] == PINNED_PRODUCER:
        digest(provenance.get("receipt_sha256"), "producer receipt")
    else:
        require(provenance == {"kind": UNVERIFIED_IMPORT}, "invalid render provenance")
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
    fields(finding, "finding_id severity status", label, optional="description verification_evidence")
    if "description" in finding:
        nonempty(finding["description"], f"{label} description")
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


def validate_cloud_evidence(evidence):
    fields(evidence, "anchor_sha256_match part_sha256 observer_poppler_version producer_poppler_version",
           "page cloud evidence", optional="severity_aliases")
    require(evidence["anchor_sha256_match"] is True, "cloud page: anchor SHA256 must match")
    digest(evidence["part_sha256"], "cloud part")
    require(re.fullmatch(VERSION, nonempty(evidence["observer_poppler_version"], "observer Poppler version")),
            "invalid observer Poppler version")
    producer = evidence["producer_poppler_version"]
    require(producer is None or re.fullmatch(VERSION, nonempty(producer, "producer Poppler version")),
            "invalid producer Poppler version")
    aliases = {}
    if "severity_aliases" in evidence:
        entries = array(evidence["severity_aliases"], "cloud severity aliases")
        require(entries, "cloud severity aliases: empty mapping")
        for entry in entries:
            fields(entry, "finding_id original_severity", "cloud severity alias")
            identifier = nonempty(entry["finding_id"], "cloud severity alias finding ID")
            require(entry["original_severity"] == "Polish" and identifier not in aliases,
                    "cloud severity alias: unsupported label or duplicate finding ID")
            aliases[identifier] = entry["original_severity"]
    return aliases


def validate_cloud_producer(evidence, manifest):
    # A producer string in legacy evidence is historical metadata, not proof.
    if "render_provenance" in manifest:
        require(evidence["producer_poppler_version"] == producer_version(manifest),
                "cloud evidence: producer version does not match manifest provenance")


def validate_row(row, edition, pdf_sha, page, *, pending=False):
    label = f"{edition} page {page['page_number']}"
    fields(row, ROW_KEYS, label, optional="cloud_evidence")
    aliases = validate_cloud_evidence(row["cloud_evidence"]) if "cloud_evidence" in row else {}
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
            and row["reviewer_model"] == "" and row["verification_evidence"] == "" and not findings
            and "cloud_evidence" not in row,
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
    require(all(identifier in by_id and by_id[identifier]["severity"] == "P3"
                and by_id[identifier]["status"] == "open" for identifier in aliases),
            f"{label}: cloud severity alias must identify an open P3 finding")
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


CLOSURE_CONTEXT = (
    "manifest_sha256 edition page_number pdf_sha256 rendered_page_sha256 reviewer_id reviewer_model"
)


def observation(row, finding, manifest_sha, parent_sha):
    event = {key: row[key] for key in (
        "edition", "page_number", "pdf_sha256", "rendered_page_sha256", "reviewer_id", "reviewer_model",
    )}
    return {**event, "manifest_sha256": manifest_sha, "previous_state_sha256": parent_sha,
            "finding": finding, "page_verification_evidence": row["verification_evidence"],
            **({"cloud_evidence": row["cloud_evidence"]} if "cloud_evidence" in row else {})}


def observation_closure(event):
    finding = event["finding"]
    if finding["status"] in CLOSED:
        return {**{key: event[key] for key in CLOSURE_CONTEXT.split()},
                "status": finding["status"], "verification_evidence": finding["verification_evidence"]}
    return None


def validate_observation(event, obligation, manifest, manifest_sha):
    label = "prior finding observation"
    fields(event, CLOSURE_CONTEXT + " previous_state_sha256 finding page_verification_evidence",
           label, optional="cloud_evidence")
    finding = event["finding"]
    validate_finding(finding, label)
    require(event["edition"] == obligation["edition"] and all(
        finding[key] == obligation["finding"][key] for key in ("finding_id", "severity")
    ), f"{label}: conflicting ID, severity or edition")
    number = integer(event["page_number"], label)
    for key in ("manifest_sha256", "pdf_sha256", "rendered_page_sha256"):
        digest(event[key], f"{label} {key}")
    if event["previous_state_sha256"] is not None:
        digest(event["previous_state_sha256"], f"{label} previous state")
    for key in ("reviewer_id", "reviewer_model", "page_verification_evidence"):
        nonempty(event[key], f"{label} {key}", 8 if key == "page_verification_evidence" else 1)
    if "cloud_evidence" in event:
        validate_cloud_evidence(event["cloud_evidence"])
    if event["manifest_sha256"] == manifest_sha:
        edition = manifest["editions"][event["edition"]]
        require(number <= edition["page_count"] and event["pdf_sha256"] == edition["pdf_sha256"]
                and event["rendered_page_sha256"] == edition["pages"][number - 1]["rendered_page_sha256"],
                f"{label}: current manifest/PDF/PNG context mismatch")
        if "cloud_evidence" in event:
            validate_cloud_producer(event["cloud_evidence"], manifest)


def validate_ledger(ledger, manifest, manifest_sha, parent_sha):
    by_id = {}
    for obligation in array(ledger, "prior findings"):
        fields(obligation, "edition page_number manifest_sha256 pdf_sha256 finding closure", "prior finding",
               optional="origin_evidence history legacy_closure" if parent_sha is not None else "")
        require(nonempty(obligation["edition"], "prior finding edition") in PDFS, "unknown prior finding edition")
        integer(obligation["page_number"], "prior finding page number")
        digest(obligation["manifest_sha256"], "prior finding manifest")
        digest(obligation["pdf_sha256"], "prior finding PDF")
        finding = obligation["finding"]
        identifier = validate_finding(finding, "prior finding")
        require(identifier not in by_id, f"duplicate prior finding ID {identifier!r}")
        if obligation["closure"] is not None:
            validate_closure(obligation["closure"], obligation)
        origin = obligation.get("origin_evidence")
        if "origin_evidence" in obligation:
            validate_observation(origin, obligation, manifest, manifest_sha)
            require(all(origin[key] == obligation[key] for key in (
                "edition", "page_number", "manifest_sha256", "pdf_sha256", "finding",
            )), "prior finding: original context mismatch")
        else:
            require(finding["status"] not in CLOSED, "prior finding origin must record an open finding")
        if parent_sha is not None:
            history = array(obligation.get("history"), "prior finding history")
            closure = observation_closure(origin) if origin is not None else None
            if "legacy_closure" in obligation:
                require(origin is None, "prior finding: conflicting closure origins")
                closure = obligation["legacy_closure"]
                validate_closure(closure, obligation)
            epochs = {origin["previous_state_sha256"]} if origin is not None else set()
            require(parent_sha not in epochs, "prior finding origin cannot be in the current plan")
            for index, event in enumerate(history):
                validate_observation(event, obligation, manifest, manifest_sha)
                epoch = event["previous_state_sha256"]
                require(epoch is not None and epoch not in epochs, "prior finding: duplicate or missing history epoch")
                require(epoch != parent_sha or (index == len(history) - 1 and event["manifest_sha256"] == manifest_sha),
                        "prior finding: inconsistent current history context")
                epochs.add(epoch)
                next_closure = observation_closure(event)
                require(closure is None or event["finding"]["status"] == "open",
                        "prior finding: a closed finding requires an explicit open observation")
                closure = next_closure
            require(obligation["closure"] == closure, "prior finding: closure disagrees with history")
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
        "state", optional="previous_state_sha256",
    )
    parent_sha = state.get("previous_state_sha256")
    if "previous_state_sha256" in state:
        digest(parent_sha, "state previous state")
        require(state["previous_manifest_sha256"] is not None, "state: missing previous manifest")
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
    ledger = validate_ledger(state["prior_findings"], manifest, manifest_sha, parent_sha)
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
                findings[identifier] = coordinate, finding
            rows[coordinate] = row

    carried = validate_metadata(state, rows, "carried", "origin_manifest_sha256 origin_pdf_sha256")
    for coordinate, row in rows.items():
        # A carried observation retains its origin manifest's provenance.
        if "cloud_evidence" in row and coordinate not in carried:
            validate_cloud_producer(row["cloud_evidence"], manifest)
    for identifier, obligation in ledger.items():
        history = obligation.get("history", [])
        event = history[-1] if history else obligation.get("origin_evidence")
        current = event is not None and event["previous_state_sha256"] == parent_sha
        conflict = f"state finding {identifier!r} conflicts with its prior obligation"
        if identifier not in findings:
            require(not current, conflict + ": current observation lacks row")
            continue
        coordinate, finding = findings[identifier]
        row = rows[coordinate]
        origin = carried.get(coordinate)
        if current:
            require(origin is None and event == observation(row, finding, manifest_sha, parent_sha), conflict)
        else:
            closure = obligation["closure"]
            require(closure is not None and finding["severity"] == obligation["finding"]["severity"], conflict)
            require(origin is not None or parent_sha is None, conflict + ": missing carry origin")
            row_manifest = origin["origin_manifest_sha256"] if origin else manifest_sha
            row_pdf = origin["origin_pdf_sha256"] if origin else row["pdf_sha256"]
            seen = observation({**row, "pdf_sha256": row_pdf}, finding, row_manifest,
                               event["previous_state_sha256"] if event else None)
            require(observation_closure(seen) == closure and (event is None or seen == event), conflict)
    invalidated = validate_metadata(state, rows, "invalidated", "reason")
    require(not carried.keys() & invalidated.keys(), "state: carried and invalidated pages overlap")
    open_prior_pages = open_obligation_pages(ledger)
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


def open_obligation_pages(ledger):
    pages = set()
    for obligation in ledger.values():
        if obligation["closure"] is None:
            history = obligation.get("history", [])
            location = history[-1] if history else obligation
            pages.add((location["edition"], location["page_number"]))
    return pages


def prior_ledger(old_state, old_rows, old_carried, ledger):
    for obligation in ledger.values():
        if "history" not in obligation:
            obligation["history"] = []
            if obligation["closure"] is not None:
                obligation["legacy_closure"] = obligation["closure"]
    for coordinate, row in old_rows.items():
        for finding in row["findings"]:
            identifier = finding["finding_id"]
            if identifier in ledger:
                continue
            carried = old_carried.get(coordinate)
            manifest_sha = carried["origin_manifest_sha256"] if carried else old_state["manifest_sha256"]
            pdf_sha = carried["origin_pdf_sha256"] if carried else row["pdf_sha256"]
            event = observation({**row, "pdf_sha256": pdf_sha}, finding, manifest_sha,
                                None if carried else old_state.get("previous_state_sha256"))
            ledger[identifier] = {
                **{key: event[key] for key in ("edition", "page_number", "manifest_sha256", "pdf_sha256", "finding")},
                "origin_evidence": event,
                "closure": observation_closure(event),
                "history": [],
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
        ledger = prior_ledger(old_state, old_rows, old_carried, ledger)
    open_prior_pages = open_obligation_pages(ledger)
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
    if has_old:
        state["previous_state_sha256"] = args.old_state_sha256
    # The tool, DPI and arguments are fixed by manifest validation. Only
    # independently pinned producer versions can establish a profile change.
    old_producer = producer_version(old_manifest) if old_manifest is not None else None
    new_producer = producer_version(manifest)
    compatible = old_manifest is not None and (
        old_producer is None or new_producer is None or old_producer == new_producer
    )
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


CLOUD_IDENTITY = "task_id assignment_comment_id commit_sha run_id artifact_id owner"
CLOUD_REPLACEMENT = "original_shard_id untiled_assignment_comment_id"
CLOUD_HEADER = (CLOUD_IDENTITY + " shard_id status edition pdf_sha256 poppler_version dpi tiled full_resolution "
                "1_page_per_image_view pages_inspected open_findings_count part parts total_shard_pages claim_comment_id")
CLOUD_OPTIONAL = CLOUD_REPLACEMENT + " confirmation_comment_id inspection_mode anchor_poppler_version"


def cloud_batch(approval, parts, state, state_sha, manifest, rows, assignments):
    schema(approval, CLOUD_IDENTITY + " cloud_shard_id pipeline_shard_id reviewer_id reviewer_model",
           "cloud assignment", optional=CLOUD_REPLACEMENT + " claim_comment_id confirmation_comment_id")
    for key in ("task_id", "cloud_shard_id", "pipeline_shard_id", "owner", "reviewer_id", "reviewer_model"):
        nonempty(approval[key], f"cloud assignment {key}")
    require(re.fullmatch(r"[0-9a-f]{40}", nonempty(approval["commit_sha"], "cloud commit")),
            "cloud assignment: expected full lowercase commit SHA")
    for key in ("assignment_comment_id", "run_id", "artifact_id", "claim_comment_id", "confirmation_comment_id"):
        if key in approval:
            integer(approval[key], f"cloud assignment {key}")
    if "original_shard_id" in approval:
        nonempty(approval["original_shard_id"], "cloud original shard")
    if "untiled_assignment_comment_id" in approval:
        require(re.fullmatch(r"[1-9][0-9]*", nonempty(approval["untiled_assignment_comment_id"], "untiled assignment")),
                "cloud assignment: expected decimal untiled assignment ID")

    shard = approval["pipeline_shard_id"]
    require(shard in assignments, "cloud assignment: unknown pipeline shard")
    expected = assignments[shard]
    require(all(rows[key]["review_status"] == "pending" for key in expected), "cloud assignment: shard already ingested")
    edition = expected[0][0]
    target = manifest["editions"][edition]
    producer = producer_version(manifest)
    require(0 < len(parts) <= len(expected), "cloud parts: invalid part count")
    coordinates, normalized, source_parts = [], [], []
    part_digests = set()
    common = None
    for index, (part_sha, part) in enumerate(parts, 1):
        digest(part_sha, "cloud part")
        require(part_sha not in part_digests, "cloud parts: duplicate byte digest")
        part_digests.add(part_sha)
        fields(part, CLOUD_HEADER + " pages", "cloud part", optional=CLOUD_OPTIONAL)
        label = f"cloud part {index}"
        require(integer(part["part"], label) == index and integer(part["parts"], label) == len(parts),
                f"{label}: incomplete or out-of-order numbered parts")
        require(integer(part["total_shard_pages"], label) == len(expected), f"{label}: shard page count mismatch")
        require(part["status"] == "candidate" and part["shard_id"] == approval["cloud_shard_id"],
                f"{label}: cloud candidate or shard identity mismatch")
        for key in CLOUD_IDENTITY.split() + CLOUD_REPLACEMENT.split():
            require(part.get(key) == approval.get(key) and (key in part) == (key in approval),
                    f"{label}: approved {key} mismatch")
        for key in ("run_id", "artifact_id", "assignment_comment_id", "claim_comment_id", "confirmation_comment_id"):
            if key in part:
                integer(part[key], f"{label} {key}")
            if key in approval:
                require(part.get(key) == approval[key], f"{label}: approved {key} mismatch")
        require(part["edition"] == edition and part["pdf_sha256"] == target["pdf_sha256"],
                f"{label}: edition or PDF digest mismatch")
        require(type(part["dpi"]) is int and part["dpi"] == DPI and part["tiled"] is False
                and part["full_resolution"] is True and part["1_page_per_image_view"] is True
                and part.get("inspection_mode", DIRECT) == DIRECT,
                f"{label}: expected untiled full-resolution one-page direct inspection at 96 DPI")
        if "anchor_poppler_version" in part:
            anchor_version = nonempty(part["anchor_poppler_version"], f"{label} anchor Poppler version")
            require(re.fullmatch(VERSION, anchor_version), f"{label}: invalid anchor Poppler version")
            require(producer is None or anchor_version == producer, f"{label}: anchor producer version mismatch")
        header = {key: value for key, value in part.items() if key != "pages"}
        identity = {key: value for key, value in header.items()
                    if key not in ("part", "pages_inspected", "open_findings_count",
                                   "poppler_version", "anchor_poppler_version")}
        require(common is None or identity == common, f"{label}: inconsistent source metadata across parts")
        common = identity
        pages = array(part["pages"], f"{label} pages")
        require(integer(part["pages_inspected"], label) == len(pages), f"{label}: inspected page count mismatch")
        open_count = 0
        for raw in pages:
            fields(raw, ROW_KEYS + " anchor_sha256_match", f"{label} page")
            number = integer(raw["page_number"], label, maximum=target["page_count"])
            require(raw["reviewer_id"] == approval["reviewer_id"] and raw["reviewer_model"] == approval["reviewer_model"],
                    f"{label}: reviewer ID or model mismatch")
            row = {key: raw[key] for key in ROW_KEYS.split()}
            row["cloud_evidence"] = {
                "anchor_sha256_match": raw["anchor_sha256_match"], "part_sha256": part_sha,
                "observer_poppler_version": part["poppler_version"], "producer_poppler_version": producer,
            }
            aliases, normalized_findings = [], []
            for finding in array(row["findings"], f"{label} findings"):
                if isinstance(finding, dict) and finding.get("severity") == "Polish":
                    aliases.append({"finding_id": finding.get("finding_id"), "original_severity": "Polish"})
                    finding = {**finding, "severity": "P3"}
                normalized_findings.append(finding)
            row["findings"] = normalized_findings
            if aliases:
                row["cloud_evidence"]["severity_aliases"] = aliases
            findings = validate_row(row, edition, target["pdf_sha256"], target["pages"][number - 1])
            require(all(finding["status"] == "open" for finding in findings.values()),
                    f"{label}: candidates may submit only open findings")
            open_count += len(findings)
            coordinates.append((edition, number))
            normalized.append(row)
        require(type(part["open_findings_count"]) is int and part["open_findings_count"] == open_count,
                f"{label}: open finding count mismatch")
        source_parts.append({"sha256": part_sha, "header": header})
    require(coordinates == expected, "cloud parts: pages must match the exact ordered assignment without overlap")
    return {"schema_version": 1, "manifest_sha256": state["manifest_sha256"], "shard_id": shard,
            "pages": normalized, "cloud_source": {"assignment": approval, "parts": source_parts,
                                                    "state_sha256": state_sha, "shards_sha256": state["shards_sha256"]}}


def validate_cloud_batch(batch, state, state_sha, manifest, rows, assignments):
    source = batch["cloud_source"]
    fields(source, "assignment parts state_sha256 shards_sha256", "cloud source")
    require(source["state_sha256"] == state_sha and source["shards_sha256"] == state["shards_sha256"],
            "cloud source: stale state or shard mapping")
    pages = array(batch["pages"], "batch pages")
    parts, start = [], 0
    for source_part in array(source["parts"], "cloud source parts"):
        fields(source_part, "sha256 header", "cloud source part")
        header = source_part["header"]
        fields(header, CLOUD_HEADER, "cloud source header", optional=CLOUD_OPTIONAL)
        length = integer(header["pages_inspected"], "cloud source part length", maximum=len(pages) - start)
        raw = []
        for row in pages[start:start + length]:
            fields(row, ROW_KEYS + " cloud_evidence", "cloud batch page")
            evidence = row["cloud_evidence"]
            aliases = validate_cloud_evidence(evidence)
            findings = []
            for finding in array(row["findings"], "cloud batch findings"):
                identifier = validate_finding(finding, "cloud batch finding")
                findings.append({**finding, "severity": aliases[identifier]} if identifier in aliases else finding)
            raw.append({**{key: row[key] for key in ROW_KEYS.split()}, "findings": findings,
                        "anchor_sha256_match": evidence["anchor_sha256_match"]})
        parts.append((source_part["sha256"], {**header, "pages": raw}))
        start += length
    require(cloud_batch(source["assignment"], parts, state, state_sha, manifest, rows, assignments) == batch,
            "cloud source: submitted rows or evidence do not match source metadata")


def validate_batch_approval(approval, batch, args):
    pins = ("batch_sha256", "manifest_sha256", "state_sha256", "shards_sha256")
    schema(approval, " ".join(pins) + " approved shard_id reviewer_id reviewer_model", "batch approval")
    require(approval["approved"] is True, "batch approval: explicit coordinator approval required")
    for key in pins:
        require(digest(approval[key], f"batch approval {key}") == getattr(args, key),
                f"batch approval: {key} mismatch")
    schema(batch, "manifest_sha256 shard_id pages", "batch", optional="cloud_source")
    require(nonempty(approval["shard_id"], "approved shard ID") == batch["shard_id"],
            "batch approval: shard ID mismatch")
    keys = ("reviewer_id", "reviewer_model")
    for key in keys:
        nonempty(approval[key], f"batch approval {key}")
    if "cloud_source" in batch:
        source = batch["cloud_source"]
        fields(source, "assignment parts state_sha256 shards_sha256", "cloud source")
        assignment = source["assignment"]
        require(isinstance(assignment, dict) and all(assignment.get(key) == approval[key] for key in keys),
                "batch approval: cloud assignment reviewer ID or model mismatch")
    for row in array(batch["pages"], "batch pages"):
        require(isinstance(row, dict) and all(row.get(key) == approval[key] for key in keys),
                "batch approval: page reviewer ID or model mismatch")


def apply_batch(batch, state, state_sha, manifest, rows, ledger, assignments):
    schema(batch, "manifest_sha256 shard_id pages", "batch", optional="cloud_source")
    if "cloud_source" in batch:
        validate_cloud_batch(batch, state, state_sha, manifest, rows, assignments)
    require(batch["manifest_sha256"] == state["manifest_sha256"], "batch: manifest linkage mismatch")
    identifier = nonempty(batch["shard_id"], "batch shard ID")
    require(identifier in assignments, f"batch: unknown shard {identifier!r}")
    expected = set(assignments[identifier])
    require(all(rows[key]["review_status"] == "pending" for key in expected), "batch: shard was already ingested")
    seen = set()
    existing = {finding["finding_id"]: (coordinate, row, finding)
                for coordinate, row in rows.items() for finding in row["findings"]}
    carried = {(item["edition"], item["page_number"]) for item in state["carried"]}
    for row in array(batch["pages"], "batch pages"):
        fields(row, ROW_KEYS + (" cloud_evidence" if "cloud_source" in batch else ""), "batch page")
        edition = nonempty(row["edition"], "batch edition")
        number = integer(row["page_number"], "batch page number")
        coordinate = edition, number
        require(coordinate in expected and coordinate not in seen, "batch: duplicate or unassigned page")
        seen.add(coordinate)
        record = manifest["editions"][edition]
        findings = validate_row(row, edition, record["pdf_sha256"], record["pages"][number - 1])
        for finding_id, finding in findings.items():
            prior = ledger.get(finding_id)
            previous = existing.get(finding_id)
            reopening = prior is not None and prior["closure"] is not None and finding["status"] == "open"
            if previous is not None:
                old_coordinate, old_row, old_finding = previous
                require(reopening and old_coordinate in carried and old_finding["status"] in CLOSED,
                        f"duplicate finding ID {finding_id!r}")
                # A carried page keeps its direct review, but the previous
                # closure of this ID belongs in history, not a second row.
                old_row["findings"] = [item for item in old_row["findings"] if item["finding_id"] != finding_id]
            existing[finding_id] = coordinate, row, finding
            if prior is not None:
                require(edition == prior["edition"] and finding["severity"] == prior["finding"]["severity"],
                        f"finding {finding_id!r}: conflicting prior edition or severity")
                event = observation(row, finding, state["manifest_sha256"], state.get("previous_state_sha256"))
                closure = observation_closure(event)
                require(prior["closure"] is None or reopening,
                        f"finding {finding_id!r}: closed finding requires an explicit open observation")
                if "history" in prior:
                    prior["history"].append(event)
                else:
                    require(closure is not None, "legacy prior state: replan before recording an open observation")
                prior["closure"] = closure
        state["editions"][edition]["pages"][number - 1] = row
    require(seen == expected, "batch: missing assigned pages")


def summarize(manifest, state=None):
    editions = {}
    open_ids = set()
    for edition, record in manifest["editions"].items():
        counts = dict(total=record["page_count"], verified=0, needs_fix=0, pending=0,
                      carried=0, invalidated=0, open_findings=0)
        if state is None:
            counts["pending"] = counts["total"]
        else:
            for row in state["editions"][edition]["pages"]:
                counts[row["review_status"]] += 1
                for finding in row["findings"]:
                    if finding["status"] not in CLOSED:
                        open_ids.add(finding["finding_id"])
                        counts["open_findings"] += 1
        editions[edition] = counts
    if state is not None:
        for key in ("carried", "invalidated"):
            for item in state[key]:
                editions[item["edition"]][key] += 1
        for item in state["prior_findings"]:
            if item["closure"] is None and item["finding"]["finding_id"] not in open_ids:
                editions[item["edition"]]["open_findings"] += 1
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
        "render_provenance": dict(render_provenance(manifest)),
        "editions": editions,
    }


def command(args):
    staging = Staging()
    if args.command == "render-manifest":
        receipt_path, receipt_sha = args.producer_receipt, args.producer_receipt_sha256
        require((receipt_path is None) == (receipt_sha is None), "producer receipt path and pin are all-or-none")
        if receipt_path is None:
            manifest = scan_inventory(staging, args.pdf_dir, args.render_root, local_renderer())
            manifest["render_provenance"] = {"kind": UNVERIFIED_IMPORT}
        else:
            receipt = validate_manifest(staging.artifact(receipt_path, receipt_sha, "producer receipt"),
                                        producer_receipt=True)
            manifest = scan_inventory(staging, args.pdf_dir, args.render_root, receipt["renderer"], receipt["editions"])
            manifest["render_provenance"] = {"kind": PINNED_PRODUCER, "receipt_sha256": receipt_sha}
        manifest_sha, = emit_files(staging, [(args.output, json_bytes(manifest))])
        return {**summarize(manifest), "manifest_sha256": manifest_sha, "render_provenance": manifest["render_provenance"]}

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
    if args.command in {"ingest-batch", "normalize-cloud-shards"}:
        shards = staging.artifact(args.shards, args.shards_sha256, "shards")
        require(args.shards_sha256 == state["shards_sha256"], "state: shard snapshot linkage mismatch")
        assignments = verify_shards(shards, state, rows, carried)
        if args.command == "normalize-cloud-shards":
            approval = staging.artifact(args.cloud_assignment, args.cloud_assignment_sha256, "cloud assignment")
            parts = [(sha, staging.artifact(path, sha, "cloud part", extracted=True)) for path, sha in args.cloud_part]
            batch = cloud_batch(approval, parts, state, args.state_sha256, manifest, rows, assignments)
        else:
            batch = staging.artifact(args.batch, args.batch_sha256, "batch")
            approval = staging.artifact(args.batch_approval, args.batch_approval_sha256, "batch approval")
            validate_batch_approval(approval, batch, args)
        apply_batch(batch, state, args.state_sha256, manifest, rows, ledger, assignments)
        validate_state(state, manifest, args.manifest_sha256)
        if args.command == "normalize-cloud-shards":
            payload = json_bytes(batch)
            require(len(payload) <= MAX_ARTIFACT_BYTES, "normalized batch exceeds artifact size limit")
            batch_sha, = emit_files(staging, [(args.output, payload)])
            return {"status": "ok", "batch_sha256": batch_sha, "shard_id": batch["shard_id"],
                    "pages": len(batch["pages"])}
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
        "normalize-cloud-shards",
        "ingest-batch",
        "validate-release",
        "status-report",
        "export-matrix",
    ):
        sub = commands.add_parser(name, allow_abbrev=False)
        sub.add_argument("--pdf-dir", type=Path, required=True)
        sub.add_argument("--render-root", type=Path, required=True)
        if name == "render-manifest":
            sub.description = (
                "Import exact staged PDFs and PNGs; never rerender. By default renderer.version is a local "
                "observation, not producer provenance. A separately coordinator-pinned schema_version 1 "
                "producer receipt contains renderer (tool, version, dpi, args) and editions (PDF filename, "
                "SHA-256, page count and ordered page_number/path/PNG SHA-256 entries as in a manifest). "
                "A matching receipt records only coordinator-attested provenance, not an independent rerender."
            )
            sub.add_argument("--producer-receipt", type=Path, help="coordinator-attested producer receipt JSON")
            sub.add_argument("--producer-receipt-sha256", help="receipt digest from the coordinator, out of band")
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
        if name in {"normalize-cloud-shards", "ingest-batch"}:
            sub.add_argument("--shards", type=Path, required=True)
            sub.add_argument("--shards-sha256", required=True)
        if name == "ingest-batch":
            sub.description = (
                "Advance state only with a separate coordinator-pinned approval for native or cloud batches. "
                "Approval JSON contains schema_version=1, approved=true, batch_sha256, manifest_sha256, "
                "state_sha256, shards_sha256, shard_id, reviewer_id and reviewer_model. The coordinator "
                "must verify the submission and assigned reviewer/model outside this CLI. SHA-256 binds "
                "exact bytes; it does not independently authenticate the reviewer."
            )
            sub.add_argument("--batch", type=Path, required=True)
            sub.add_argument("--batch-sha256", required=True)
            sub.add_argument("--batch-approval", type=Path, required=True, help="separate coordinator approval JSON")
            sub.add_argument("--batch-approval-sha256", required=True, help="approval digest from the coordinator, out of band")
        if name == "normalize-cloud-shards":
            sub.description = (
                "Validate and normalize cloud candidates without advancing state. Exact cloud severity Polish maps "
                "to P3; the original label, evidence, and exact source part digest remain recoverable. "
                "Ingestion still requires a separate coordinator-pinned batch approval."
            )
            sub.add_argument("--cloud-assignment", type=Path, required=True)
            sub.add_argument("--cloud-assignment-sha256", required=True)
            sub.add_argument("--cloud-part", nargs=2, action="append", required=True, metavar=("PATH", "SHA256"))
        if name == "status-report":
            sub.add_argument("--json-out", type=Path)
            sub.add_argument("--markdown-out", type=Path)
        if name in {"export-matrix", "normalize-cloud-shards"}:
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
