"""Additive C18 exclusion gate: no trust in producer manifest or member name.

Checks known content fingerprints and recognizable C18 CSV schemas. This is a
regression gate, not a general copyright detector or visual similarity tool.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import stat
import tarfile
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

SYNTHETIC_SHA256 = "c6c65761b0261141d7dc439b14bd68df928229430b607c52dacc412494a65d17"
RESTRICTED_SHA256 = frozenset({
    "35f66f9cafaad10e02e18078e82f37ff80760d2143f6b588ab1ba079cf01819c",  # rechenlabor/fno_benchmarks/messung/c18_modelle.npz
    "003bd9d8112b47a0d139b352ad1b88860241b3d3db0a5806891f2184257ae9b3",  # rechenlabor/operator_vergleich/messung/c18.npz
    "de346dae5d531fa691ee0e63c32b5e4a784951ae81401b22ea907f88af19a408",  # rechenlabor/transferatlas/messung/kernnetze.npz
    "b18cc53bef5c2b3520fd3f175df2563e954bee87a42cd5ee9ca2ff2a9c3ce50c",  # Transfer_und_Vergleichsfelder.zip
    "ec3a814bff9cac41d0649097001e5349cc9470f2ec6735b8334e85b9d37a514d",  # labs/messplanung/results/messung/messplanung.json
    "7c2b8b4ed60fa06f0d0dacb9b35d94c8ca8f3b36ce1a11d603be09918778d309",  # labs/transferatlas/results/messung/aktionsnetz_0.json
    "3176f4f6026fd741093c65b90ec4f1a9fe575e26bc074569b9a85affcf85eaff",  # labs/transferatlas/results/messung/aktionsnetz_1.json
    "a9c784bd08a876d6181a3bd0de63a085b7c6f3cb3b379ff06ec83f2626aa5bf5",  # labs/transferatlas/results/messung/katalog_einzeln.csv
    "badb5cfcd72e3eef85220efd3a8227a90452dd81be2213dce019d7a0e3d779fa",  # labs/transferatlas/results/messung/kerne_einzeln.csv
    "aed2fe99bee54ec459bacf2ab42975ddaf441f1a8a6d5d4de218f5894dff2c08",  # labs/transferatlas/results/messung/netzindex.json
    "36ca0ab924cb98d34cd285a2147b358cc941452c6c5c7fafbeb7ae6dd1c75a42",
    "af31e3a2c385d498529c89482f20764b8629f42e353b25a7017f0bd3d7507886",
})
RESTRICTED_GIT_BLOBS = frozenset({
    "6202751edc8f24b24c3bf6c919fe52ee28b49371",  # labs/messplanung/results/messung/messplanung.json
    "1003575c41497cfe6708642424606d4cec9c9fad",  # labs/transferatlas/results/messung/aktionsnetz_0.json
    "3a4cdf897e60a03d5e016516e169071cdae48a58",  # labs/transferatlas/results/messung/aktionsnetz_1.json
    "1e5f63660d33e1896f3bd0abdf51bcfb3a6469f9",  # labs/transferatlas/results/messung/katalog_einzeln.csv
    "e8193a06af3f9d80a9817ff0706db3821bad7859",  # labs/transferatlas/results/messung/kerne_einzeln.csv
    "6eaeac767292dab56912e1e7d61ad5df0453237d",  # labs/transferatlas/results/messung/netzindex.json
    "3a0ea097e44d2125b6814ce9fe557fcd1c315758",  # both raw CSV copies
    "c0264477dc3da2e31660442225c49de3251ef598",  # historical plot PDF
    "6ef89363c8eef3b1ea439bf22071e1bb35bc08bd",  # historical plot SVG
    "9b24b9aadd7adf57699da4e19370d14e72c60117",  # legacy SVG: conservative hold
})
FORBIDDEN_NAMES = frozenset({"c18.npz", "c18_figure_traces.csv", "c18-definition.pdf", "c18_modelle.npz"})
CSV_SCHEMAS = (
    {"time_s", "thickening", "force"},
    {"time_s", "training_thickening", "training_force", "validation_thickening", "validation_force"},
)
SPLIT = re.compile(r"(.+\.zip)\.(\d{3})$", re.I)
CHUNK = 1024 * 1024
# Limit nesting and cumulative bytes inspected; fail rather than silently skip.
MAX_DEPTH = 5
MAX_BYTES = 16 * 1024**3


class RightsReject(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise RightsReject(message)


def check_name(name):
    p = PurePosixPath(name)
    require(bool(name) and not p.is_absolute() and ".." not in p.parts
            and "\\" not in name and ":" not in name, f"unsafe member: {name}")
    require(p.name.casefold() not in FORBIDDEN_NAMES, f"restricted C18 member: {name}")


def check_tree(items):
    """The mapping must be obtained from the independently pinned Git tree."""
    for name, oid in items.items():
        check_name(name)
        require(oid not in RESTRICTED_GIT_BLOBS, f"restricted C18 Git blob: {name}")


def _csv_header(prefix):
    try:
        line = prefix.split(b"\n", 1)[0].decode("utf-8-sig").strip()
        return {part.strip().casefold() for part in next(csv.reader([line]))}
    except (UnicodeError, csv.Error, StopIteration):
        return set()


def _check_stream(name, source, size, budget, depth):
    check_name(name)
    require(depth <= MAX_DEPTH and 0 <= size <= budget[0], f"scan limit: {name}")
    budget[0] -= size
    sha = hashlib.sha256()
    git = hashlib.sha1(f"blob {size}\0".encode("ascii"), usedforsecurity=False)
    remaining = size
    prefix = source.read(min(4096, size))
    sha.update(prefix)
    git.update(prefix)
    remaining -= len(prefix)
    archive_like = (prefix.startswith((b"PK\x03\x04", b"PK\x05\x06", b"\x1f\x8b"))
                    or prefix[257:262] == b"ustar"
                    or name.lower().endswith((".zip", ".whl", ".tar", ".tar.gz", ".tgz")))
    # Split ZIP parts are assembled and checked together below, not in isolation.
    archive_like = archive_like and SPLIT.fullmatch(name) is None
    temp = tempfile.TemporaryFile() if archive_like else None
    try:
        if temp is not None:
            temp.write(prefix)
        while remaining:
            block = source.read(min(CHUNK, remaining))
            require(bool(block), f"truncated member: {name}")
            remaining -= len(block)
            sha.update(block)
            git.update(block)
            if temp is not None:
                temp.write(block)
        require(not source.read(1), f"member size mismatch: {name}")
        digest = sha.hexdigest()
        require(digest not in RESTRICTED_SHA256 and git.hexdigest() not in RESTRICTED_GIT_BLOBS,
                f"restricted C18 content: {name}")
        if _csv_header(prefix) in CSV_SCHEMAS:
            require(digest == SYNTHETIC_SHA256, f"unapproved C18 CSV schema/content: {name}")
        if temp is not None:
            temp.seek(0)
            _scan_container(temp, budget, depth + 1)
    finally:
        if temp is not None:
            temp.close()


def _scan_zip(archive, budget, depth, *, split=True):
    require(depth <= MAX_DEPTH, "nested archive depth exceeded")
    names = set()
    parts = {}
    for info in archive.infolist():
        name = info.filename
        check_name(name)
        require(name not in names, f"duplicate ZIP member: {name}")
        names.add(name)
        kind = stat.S_IFMT(info.external_attr >> 16)
        require(kind in (0, stat.S_IFREG, stat.S_IFDIR), f"nonregular ZIP member: {name}")
        if info.is_dir():
            continue
        match = SPLIT.fullmatch(name)
        if match and split:
            parts.setdefault(match[1], {})[int(match[2])] = info
        with archive.open(info) as source:
            _check_stream(name, source, info.file_size, budget, depth)
    for name, group in parts.items():
        require(sorted(group) == list(range(1, len(group) + 1)), f"incomplete split ZIP: {name}")
        with tempfile.TemporaryFile() as joined:
            for i in sorted(group):
                with archive.open(group[i]) as source:
                    while block := source.read(CHUNK):
                        joined.write(block)
            joined.seek(0)
            with zipfile.ZipFile(joined) as nested:
                _scan_zip(nested, budget, depth + 1)


def check_zip(archive, *, split=True):
    """When split=False, caller MUST inspect the reassembled field ZIPs."""
    _scan_zip(archive, [MAX_BYTES], 0, split=split)


def _scan_container(source, budget, depth):
    require(depth <= MAX_DEPTH, "nested archive depth exceeded")
    if zipfile.is_zipfile(source):
        source.seek(0)
        with zipfile.ZipFile(source) as archive:
            _scan_zip(archive, budget, depth)
        return
    source.seek(0)
    with tarfile.open(fileobj=source, mode="r:*") as archive:
        seen = set()
        for info in archive:
            check_name(info.name)
            require(info.name not in seen, f"duplicate TAR member: {info.name}")
            seen.add(info.name)
            if info.isdir():
                continue
            require(info.isfile(), f"nonregular TAR member: {info.name}")
            require(not SPLIT.fullmatch(info.name), f"split ZIP in TAR needs explicit review: {info.name}")
            with archive.extractfile(info) as stream:
                _check_stream(info.name, stream, info.size, budget, depth)


def check_archive(path):
    with Path(path).open("rb") as source:
        _scan_container(source, [MAX_BYTES], 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="+", type=Path)
    for path in parser.parse_args().archive:
        check_archive(path)
        print(f"C18 content exclusion PASS: {path}")


if __name__ == "__main__":
    main()
