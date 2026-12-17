"""Independently accept M14 offline snapshots of a trusted local Git commit."""

from __future__ import annotations

import argparse
from contextlib import ExitStack
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import time
import unicodedata
import zipfile
import zlib

if __package__:
    from . import release_archive_guard
else:
    import release_archive_guard


FULL_LABS = frozenset({
    "bildpruefung", "codano", "core_bachelor", "cp2_feldlabor", "cp2_genauigkeit",
    "cp2_operatoren", "cp_dynamik", "fno_benchmarks", "fno_transfer",
    "kavitaet_kleingitter", "kavitaet_verlauf", "kavitaet_vollgitter", "messplanung",
    "modaloperator", "operator_vergleich", "pdes_partitionierung", "physik_residual",
    "qss_pruefung", "revisionspruefung", "transferatlas",
})
CORE_LABS = frozenset({
    "core_bachelor", "cp2_feldlabor", "cp2_genauigkeit", "kavitaet_verlauf",
    "pdes_partitionierung", "qss_pruefung", "revisionspruefung",
})
MINI_IDS = frozenset({
    "me01_euler_energy_growth", "me02_rk_convergence_order", "me03_stability_limits",
    "me04_stiffness", "me05_newton_convergence", "me06_dae_constraint_drift",
    "me07_qss_event_sequences", "me08_quantization_accuracy",
    "me09_scheduler_complexity", "me10_pdes_synchronization",
    "me11_negative_speedups_false_sharing", "me12_pde_grid_convergence_mol",
    "me13_lbm_d2q9_boundary_conditions", "me14_fourier_spectral_truncation",
    "me15_elementary_neural_operator", "me16_pod_model_reduction",
    "me17_kalman_estimation", "me18_mpc_receding_horizon",
})
MINI_ROOT = "labs/_mini_experiments"
EDITION = "docs/lehrbuch/gesamtausgabe"
MATERIAL = "docs/lehrbuch/studienbuch/material"
PACKAGES = f"{EDITION}/pakete"
FIELD_INDEX = f"{PACKAGES}/Feldpakete.json"
FIELD_LOADER = "labs/_shared/field_loader.py"
RUNTIME = ("argesim_benchmarks", "nsa_devs")
RUNTIME_SUFFIXES = {".py", ".cpp", ".hpp", ".h", ".csv", ".json"}
BUILD_RECORD = "M14_BUILD.json"
C18_TRACES = "argesim_benchmarks/data/c18_synthetic_traces.csv"
C18_NOTICE = "docs/C18_FIGURE_RECONSTRUCTION.md"
ASCII_SOURCES = (
    "scripts/build_studienbuch.py", "scripts/m14_offline_acceptance.py",
    FIELD_LOADER, "tests/test_m14_offline_acceptance.py",
)
GATES = {
    "A01": "commit and build metadata", "A02": "exact standard lab inventory",
    "A03": "exact mini inventory", "A04": "exact Git selection and member bytes",
    "A05": "lab and mini SHA256SUMS", "A06": "canonical solver and shared runtime",
    "A07": "packaged field loader", "A08": "outer ZIP structure, SHA256 and CRC",
    "A09": "standard evaluator execution", "A10": "mini oracle execution",
    "A11": "report schema and ASCII sources",
}
EXIT_CODES = {"PASS": 0, "FAIL": 1, "ENV_BLOCKER": 2}
BLOCK = 1024 * 1024
MAX_ARCHIVE = 768 * BLOCK
MAX_EXPANDED = 1024 * BLOCK
MAX_MEMBER = 192 * BLOCK
MAX_ENTRIES = 4096
MAX_DIRECTORY = 4 * BLOCK
MAX_JSON = BLOCK
SHA256 = re.compile(r"[0-9a-f]{64}")
FULL_SHA = re.compile(r"[0-9a-f]{40}")
MATERIAL_SUFFIXES = {".csv", ".json", ".npy", ".npz", ".pdf", ".py", ".txt"}
RESOURCE_ERRORS = {errno.ENOSPC, errno.EDQUOT, errno.ENOMEM, errno.EAGAIN, errno.EMFILE, errno.ENFILE}


class Invalid(ValueError):
    """Invalid package, provenance or result."""


class Blocked(RuntimeError):
    """The local environment cannot complete a required check."""


def require(condition, message):
    if not condition:
        raise Invalid(message)


def positive_number(value):
    return type(value) in (int, float) and 0 < value < math.inf


def json_object(data):
    def unique(pairs):
        result = {}
        for name, value in pairs:
            require(name not in result, f"Duplicate JSON key: {name!r}")
            result[name] = value
        return result

    def bad_constant(value):
        raise Invalid(f"Invalid JSON number: {value}")

    def safe_float(value):
        number = float(value)
        require(math.isfinite(number), f"JSON number outside finite float range: {value}")
        return number

    value = json.loads(data, object_pairs_hook=unique, parse_constant=bad_constant,
                       parse_float=safe_float)
    require(isinstance(value, dict), "Expected a JSON object")
    return value


def relative_parts(name):
    """Require one portable spelling for a relative regular-file path."""
    parts = name.split("/")
    require(
        len(name) <= 1024 and len(parts) <= 32 and name == unicodedata.normalize("NFC", name)
        and all(
            part not in ("", ".", "..") and len(part.encode("utf-8")) <= 255
            and not part.endswith((".", " "))
            and all(ord(ch) >= 32 and ord(ch) != 127 and ch not in '\\:<>"|?*' for ch in part)
            and not re.fullmatch(r"(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])", part.split(".")[0])
            for part in parts
        ),
        f"Unsafe or non-canonical path: {name!r}",
    )
    return parts


def digest_stream(source, length, target=None):
    digest = hashlib.sha256()
    while length:
        data = source.read(min(BLOCK, length))
        require(data, "Unexpected EOF while hashing")
        digest.update(data)
        if target is not None:
            target.write(data)
        length -= len(data)
    return digest.hexdigest()


def zip_members(archive):
    """Validate member metadata before any decompression or staging."""
    members = {}
    namespace = {}
    total = 0
    require(0 < len(archive.infolist()) <= MAX_ENTRIES, "Invalid ZIP entry count")
    for info in archive.infolist():
        name = info.orig_filename
        parts = relative_parts(name)
        require(name == info.filename, f"ZIP name truncated or changed: {name!r}")
        require(name not in members, f"Duplicate ZIP member: {name!r}")
        mode = info.external_attr >> 16
        require(
            stat.S_IFMT(mode) in {0, stat.S_IFREG} and not (info.external_attr & 0x18)
            and not (mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX)),
            f"Non-regular ZIP member: {name!r}",
        )
        require(info.flag_bits & ~0x806 == 0, f"Unsupported ZIP flags: {name!r}")
        require(info.compress_type in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
                or (name == "lehrbuch_numerische_simulation.md"
                    and info.compress_type == zipfile.ZIP_BZIP2),
                f"Unsupported ZIP compression: {name!r}")
        require(0 <= info.file_size <= MAX_MEMBER, f"ZIP member size limit: {name!r}")
        require(info.volume == 0, "Multi-disk ZIP is unsupported")
        if info.compress_type == zipfile.ZIP_STORED:
            require(info.file_size == info.compress_size, f"Invalid stored size: {name!r}")
        total += info.file_size
        require(total <= MAX_EXPANDED, "Combined ZIP member size exceeds limit")
        for i in range(1, len(parts) + 1):
            prefix = "/".join(parts[:i])
            key = unicodedata.normalize("NFC", prefix.casefold())
            entry = (prefix, i == len(parts))
            require(namespace.setdefault(key, entry) == entry,
                    f"Conflicting ZIP path: {prefix!r}")
        members[name] = info
    return members


def zip_layout(source, size):
    """Bound the central directory before letting zipfile allocate it."""
    require(22 <= size <= MAX_ARCHIVE, "Outer ZIP size outside acceptance limits")
    source.seek(size - 22)
    sig, disk, start_disk, n_disk, n, directory, offset, comment = struct.unpack(
        "<4s4H2LH", source.read(22)
    )
    require(
        sig == b"PK\x05\x06" and disk == start_disk == comment == 0
        and 0 < n == n_disk <= MAX_ENTRIES and directory <= MAX_DIRECTORY
        and offset + directory == size - 22,
        "Expected one bounded, non-ZIP64 directory with no archive comment",
    )
    return n, offset


def check_local_records(source, members, directory):
    """Require contiguous local records that agree with the central directory."""
    end = 0
    for item in sorted(members.values(), key=lambda entry: entry.header_offset):
        require(item.header_offset == end, f"Unexpected ZIP record offset: {item.filename}")
        source.seek(end)
        raw = source.read(30)
        require(len(raw) == 30, f"Truncated local ZIP header: {item.filename}")
        sig, _, flags, method, _, _, crc, compressed, size, name_len, extra = (
            struct.unpack("<4s5H3L2H", raw)
        )
        encoding = "utf-8" if flags & 0x800 else "cp437"
        name = source.read(name_len).decode(encoding)
        require(
            sig == b"PK\x03\x04" and name == item.orig_filename
            and (flags, method, crc, compressed, size) == (
                item.flag_bits, item.compress_type, item.CRC, item.compress_size, item.file_size
            ),
            f"Local and central ZIP headers disagree: {item.filename}",
        )
        end += 30 + name_len + extra + compressed
        require(end <= directory, f"ZIP member overlaps directory: {item.filename}")
    require(end == directory, "Unaccounted bytes before ZIP central directory")


def archive_signature(source):
    st = os.fstat(source.fileno())
    require(stat.S_ISREG(st.st_mode), "ZIP input is not a regular file")
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def inspect_zip(path, stack, evidence):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    source = stack.enter_context(os.fdopen(fd, "rb"))
    signature = archive_signature(source)
    size = signature[2]
    count, directory = zip_layout(source, size)
    source.seek(0)
    evidence.update(sha256=digest_stream(source, size), bytes=size)
    archive = stack.enter_context(zipfile.ZipFile(source))
    members = zip_members(archive)
    require(len(members) == count, "ZIP central directory entry count differs")
    check_local_records(source, members, directory)
    hashes = {}
    for name, info in members.items():
        with archive.open(info) as member:
            hashes[name] = digest_stream(member, info.file_size)
            require(not member.read(1), f"Extra bytes in ZIP member: {name}")
    require(archive_signature(source) == signature, "ZIP input changed during validation")
    evidence.update(members=count, crc_checked=count,
                    uncompressed_bytes=sum(info.file_size for info in members.values()))
    return archive, members, hashes


def read_zip_control(archive, name, hashes):
    info = archive.getinfo(name)
    require(info.file_size <= MAX_JSON, f"Control file exceeds size limit: {name}")
    data = archive.read(info)
    require(hashlib.sha256(data).hexdigest() == hashes[name],
            f"ZIP control file changed after inspection: {name}")
    return data


def read_zip_json(archive, name, hashes):
    return json_object(read_zip_control(archive, name, hashes))


def build_metadata(archive, variant, commit, edition, hashes):
    data = read_zip_json(archive, BUILD_RECORD, hashes)
    require(data.keys() == {"schema_version", "commit", "edition", "variant", "core_all"},
            "Unexpected or missing M14_BUILD.json keys (edition is required)")
    require(type(data.get("schema_version")) is int and data["schema_version"] == 1,
            "Invalid M14_BUILD.json schema_version")
    require(data.get("variant") == variant, f"Build variant must be {variant!r}")
    require(data.get("commit") == commit, f"Build commit does not match {commit}")
    require(data.get("edition") == edition, f"Build edition does not match source edition {edition}")
    require(type(data.get("core_all")) is bool, "Build core_all must be a JSON boolean")
    require(variant == "core" or not data["core_all"], "core_all is only valid for core ZIPs")
    return data


def git_command(repo, *args):
    path = shutil.which("git")
    if not path:
        raise Blocked("git executable not found")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    return [path, "-C", str(repo), *args], env


def git_output(repo, *args):
    command, env = git_command(repo, *args)
    proc = subprocess.run(command, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                          timeout=30, check=False)
    require(proc.returncode == 0, f"git {args[0]}: {proc.stderr[:2048].decode(errors='replace').strip()}")
    return proc.stdout


def confirm_commit(repo, commit):
    require(FULL_SHA.fullmatch(commit), "--commit must be a full lowercase 40-digit Git SHA")
    top = Path(os.fsdecode(git_output(repo, "rev-parse", "--show-toplevel").rstrip(b"\n")))
    require(repo == top.resolve(), "--repo must point to the Git worktree root")
    resolved = git_output(repo, "rev-parse", "--verify", f"{commit}^{{commit}}").strip()
    require(resolved == commit.encode("ascii"), "--commit is not the exact Git commit object")
    return git_output(repo, "rev-parse", "--verify", f"{commit}^{{tree}}").decode().strip()


def git_tree(repo, commit):
    rows = git_output(repo, "ls-tree", "-r", "-l", "-z", commit, "--", "labs", *RUNTIME,
                      EDITION, MATERIAL, C18_NOTICE, release_archive_guard.BUILDER,
                      "book/figures", "tests/test_qss_calendar_regressions.py")
    items = {}
    for row in rows.split(b"\0"):
        if not row:
            continue
        info, name = row.split(b"\t", 1)
        mode, kind, oid, size = info.decode("ascii").split()
        items[name.decode("utf-8")] = (mode, kind, oid, int(size) if size != "-" else -1)
    return items


def field_records(payload):
    require(payload, "Feldpakete.json is empty")
    all_parts = set()
    fields = {}
    for name, record in sorted(payload.items()):
        require(len(relative_parts(name)) == 1 and name.endswith(".zip"),
                f"Invalid field archive name: {name!r}")
        require(isinstance(record, dict), f"Invalid field record: {name}")
        size, sha, parts = (record.get(k) for k in ("size", "sha256", "parts"))
        require(type(size) is int and 0 < size <= MAX_MEMBER,
                f"Invalid field archive size: {name}")
        require(isinstance(sha, str) and SHA256.fullmatch(sha), f"Invalid field SHA256: {name}")
        require(isinstance(parts, list) and 0 < len(parts) <= 999, f"Invalid part list: {name}")
        for i, part in enumerate(parts, 1):
            require(part == f"{name}.{i:03d}" and part not in all_parts,
                    f"Invalid ordered split part for {name}: {part!r}")
            all_parts.add(part)
        fields[name] = {"size": size, "sha256": sha, "parts": parts}
    return fields


def is_source(path):
    return not any(part.startswith(".") or part == "__pycache__" for part in path.split("/"))


def select_members(tree, labs, fields):
    """Specify the M14 canonical snapshot without consulting the builder."""
    lab_dirs = {"_shared", "_mini_experiments", *labs}
    selected = {FIELD_INDEX, *(f"{PACKAGES}/{p}" for f in fields.values() for p in f["parts"])}
    if C18_TRACES in tree:
        require(C18_NOTICE in tree, "C18 traces require their Git provenance notice")
        selected.add(C18_NOTICE)
    for path in tree:
        parts = path.split("/")
        if is_source(path) and (parts[0] in RUNTIME or (
            len(parts) >= 3 and parts[0] == "labs" and parts[1] in lab_dirs
        )):
            selected.add(path)
    return selected


ADAPTATIONS = {
    "beispiele/benchmarkbilanz.py": (
        b'Path(__file__).resolve().parents[2] / "results/qss-extension.csv"',
        b'ROOT / "daten/qss-extension.csv"',
    ),
    "rechenlabor/kapitelvergleich.py": (
        b'HERE.parent / "results/qss-extension.csv"', b'HERE / "qss-extension.csv"',
    ),
    "rechenlabor/auditproben.py": (
        b'Path(__file__).resolve().parents[2] / "cp2_feldlabor/results/rope/rope-metrics.json"',
        b'ROOT / "rechenlabor/cp2_feldlabor/rope/rope-metrics.json"',
    ),
}


def legacy_selection(tree, variant, labs):
    """Map the supported old offline entry points to canonical source blobs."""
    core = "labs/core_bachelor"
    edition_labs = ("qss_pruefung", "pdes_partitionierung", "kavitaet_verlauf")
    alias = {
        "pruefen.py": f"{core}/experiments/pruefen.py",
        "rechenlabor/c21-idas.json": f"{core}/reference/c21-idas.json",
        "rechenlabor/rhs_vertrag.cpp": f"{core}/impl.cpp",
        "daten/qss-extension.csv": f"{core}/results/qss-extension.csv",
        "rechenlabor/qss-extension.csv": "labs/qss_pruefung/results/messung/extension.csv",
        "rechenlabor/revisionspruefung/taktkalender.py": "labs/revisionspruefung/experiments/taktkalender.py",
        "rechenlabor/qss_pruefung/programme/test_qss_calendar_regressions.py": "tests/test_qss_calendar_regressions.py",
    }
    for name in ("auditproben", "grundlagen", "kapitelproben", "kapitelvergleich", "methodenlabor", "rk4_vertrag"):
        alias[f"rechenlabor/{name}.py"] = f"{core}/experiments/{name}.py"
    for path in sorted(tree):
        if not is_source(path):
            continue
        parts = path.split("/")
        if path.startswith(f"{core}/experiments/beispiele/") and len(parts) == 5 and path.endswith(".py"):
            alias[f"beispiele/{parts[-1]}"] = path
        if (parts[0] in RUNTIME and Path(path).suffix in RUNTIME_SUFFIXES
                and parts[:2] != ["argesim_benchmarks", "experiments"]):
            for prefix in (
                "qss_pruefung/quellen", "messplanung/projekt", "kavitaet_vollgitter/basis/original",
                "kavitaet_kleingitter/original",
            ):
                alias[f"rechenlabor/{prefix}/{path}"] = path
    if variant == "core":
        for path in sorted(tree):
            if not is_source(path):
                continue
            parts = path.split("/")
            if path.startswith(f"{MATERIAL}/") and Path(path).suffix in MATERIAL_SUFFIXES:
                alias.setdefault(path[len(MATERIAL) + 1:], path)
            if path.startswith(f"{EDITION}/"):
                rel = path[len(EDITION) + 1:]
                sub = rel.split("/")
                if rel in {"kapitel/16.md", "lehrbuch_numerische_simulation.md"} or (
                    len(sub) >= 3 and sub[0] == "rechenlabor" and sub[1] in edition_labs
                    and sub[-1] not in {"D2Q9_Prueffelder.zip", "Gruppen_QSS34_Prueffelder.zip", "QSS34_Fortsetzung.zip"}
                ):
                    alias[rel] = path
            if (len(parts) == 4 and parts[:2] == ["book", "figures"]
                    and parts[2] in {"band1", "band2", "band3"} and path.endswith(".svg")):
                alias[path] = path
    alias_labs = labs - {"core_bachelor"} if variant == "full" else {"cp2_feldlabor", "cp2_genauigkeit"}
    # Experiments have priority over results where the flattened names coincide.
    for path in sorted(tree):
        parts = path.split("/")
        if (is_source(path) and len(parts) >= 4 and parts[0] == "labs" and parts[1] in alias_labs
                and parts[2] in {"experiments", "results"}
                and parts[-1] not in {"SHA256SUMS", "summary.json", "run_experiment.py"}):
            alias.setdefault(f"rechenlabor/{parts[1]}/{'/'.join(parts[3:])}", path)
    if variant == "full":
        for path in sorted(tree):
            if is_source(path) and path.startswith(f"{EDITION}/"):
                rel = path[len(EDITION) + 1:]
                if not rel.startswith("pakete/") and rel != "druck/Druckabbildungen.zip":
                    alias.setdefault(rel, path)
    return alias


def git_content(repo, tree, name, limit):
    mode, kind, oid, size = tree[name]
    require(mode in {"100644", "100755"} and kind == "blob" and 0 <= size <= limit,
            f"Not a bounded regular Git blob: {name}")
    data = git_output(repo, "cat-file", "blob", oid)
    require(len(data) == size, f"Git blob size mismatch: {name}")
    return data


def selected_fields(repo, tree, catalog, labs, complete):
    required = set()
    for lab in labs:
        name = f"labs/{lab}/config/lab_config.json"
        config = json_object(git_content(repo, tree, name, MAX_JSON))
        require(config.get("lab_id") == lab, f"Invalid canonical lab configuration: {lab}")
        names = config.get("field_archives")
        require(isinstance(names, list) and all(isinstance(name, str) for name in names),
                f"Invalid canonical field requirements: {lab}")
        required.update(names)
    require(required <= catalog.keys(), f"Unknown field archives required: {sorted(required - catalog.keys())}")
    return catalog if complete else {name: catalog[name] for name in sorted(required)}


def expanded_field_digests(repo, tree, fields):
    """Reconstruct full's legacy field entries directly from pinned Git parts."""
    output = {}
    total = 0
    for name, record in fields.items():
        with tempfile.TemporaryFile() as joined:
            digest = hashlib.sha256()
            for part in record["parts"]:
                data = git_content(repo, tree, f"{PACKAGES}/{part}", record["size"])
                require(joined.tell() + len(data) <= record["size"], f"Field part overflow: {name}")
                joined.write(data)
                digest.update(data)
            require(joined.tell() == record["size"] and digest.hexdigest() == record["sha256"],
                    f"Canonical field archive size or SHA256 mismatch: {name}")
            with zipfile.ZipFile(joined) as nested:
                require(len(nested.infolist()) <= MAX_ENTRIES, f"Too many field members: {name}")
                for entry in nested.infolist():
                    if entry.is_dir():
                        continue
                    path = entry.orig_filename
                    relative_parts(path)
                    require(path == entry.filename and path.startswith("rechenlabor/")
                            and path not in output and 0 <= entry.file_size <= MAX_MEMBER,
                            f"Invalid canonical expanded field member: {path}")
                    total += entry.file_size
                    require(total <= MAX_EXPANDED, "Expanded field size exceeds limit")
                    with nested.open(entry) as stream:
                        output[path] = (entry.file_size, digest_stream(stream, entry.file_size))
                        require(not stream.read(1), f"Extra bytes in canonical field member: {path}")
    return output


def git_digests(repo, tree, names):
    """Stream SHA256 of actual Git blobs, without checkout filters or worktree files."""
    entries = {}
    for name in names:
        require(name in tree, f"Required Git member absent: {name}")
        relative_parts(name)
        mode, kind, oid, size = tree[name]
        require(mode in {"100644", "100755"} and kind == "blob" and 0 <= size <= MAX_MEMBER,
                f"Selected Git entry is not a bounded regular blob: {name}")
        entries[oid] = size
    require(len(entries) <= MAX_ENTRIES and sum(entries.values()) <= MAX_EXPANDED,
            "Selected Git object set exceeds acceptance limits")
    command, env = git_command(repo, "cat-file", "--batch")
    hashes = {}
    with tempfile.TemporaryFile() as request, tempfile.TemporaryFile() as err:
        for oid in entries:
            request.write(f"{oid}\n".encode("ascii"))
        request.seek(0)
        with subprocess.Popen(command, env=env, stdin=request, stdout=subprocess.PIPE, stderr=err) as proc:
            try:
                for oid, size in entries.items():
                    expected = f"{oid} blob {size}\n".encode("ascii")
                    require(proc.stdout.readline(128) == expected, f"Git blob unavailable: {oid}")
                    hashes[oid] = digest_stream(proc.stdout, size)
                    require(proc.stdout.read(1) == b"\n", f"Invalid Git batch response: {oid}")
                require(proc.wait(timeout=30) == 0, "git cat-file did not complete successfully")
            finally:
                if proc.poll() is None:
                    proc.kill()
    return {name: hashes[tree[name][2]] for name in names}


def inventory(names):
    labs, minis = set(), set()
    for name in names:
        parts = name.split("/")
        if parts[0] != "labs" or len(parts) < 3:
            continue
        if parts[1] == "_mini_experiments" and len(parts) >= 4:
            minis.add(parts[2])
        elif not parts[1].startswith("_"):
            labs.add(parts[1])
    return labs, minis


def difference(expected, actual):
    return {"missing": sorted(expected - actual), "unexpected": sorted(actual - expected)}


def parse_sha256sums(data):
    entries = {}
    for i, line in enumerate(data.decode("ascii").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        checksum, separator, path = line.partition("  ")
        require(bool(separator and SHA256.fullmatch(checksum)), f"Malformed SHA256SUMS line {i}")
        relative_parts(path)
        require(path not in entries, f"Duplicate SHA256SUMS path: {path}")
        entries[path] = checksum
    require(entries, "Empty SHA256SUMS manifest")
    return entries


def verify_manifests(archive, hashes, labs):
    reports, errors = {}, []
    roots = [(f"labs/{lab}", ("SHA256SUMS", "results/SHA256SUMS")) for lab in sorted(labs)]
    roots += [(f"{MINI_ROOT}/{mini}", ("SHA256SUMS",)) for mini in sorted(MINI_IDS)]
    for root, manifests in roots:
        covered = set()
        for manifest in manifests:
            name = f"{root}/{manifest}"
            try:
                entries = parse_sha256sums(read_zip_control(archive, name, hashes))
                bad = sorted(path for path, sha in entries.items() if hashes.get(f"{root}/{path}") != sha)
                reports[name] = {"checked": len(entries), "missing_or_changed": bad}
                covered.update(entries)
                if bad:
                    errors.append(f"{name}: missing or changed manifest targets")
            except (KeyError, ValueError) as exc:
                errors.append(f"{name}: {exc}")
        excluded = {*manifests, "results/evaluation_summary.json", "results/artifact_manifest.json"}
        actual = {p[len(root) + 1:] for p in hashes if p.startswith(f"{root}/")}
        uncovered = sorted(actual - covered - excluded)
        if uncovered:
            errors.append(f"{root}: uncovered manifest paths: {uncovered}")
        if len(manifests) == 1 and not {"README.md", "contract.json", "run.py"} <= covered:
            errors.append(f"{root}: mini manifest must cover README.md, contract.json and run.py")
    return {"manifests": reports, "errors": errors}


# The PID namespace also ensures children such as C++ compiler invocations die
# on timeout even if the canonical evaluator creates a separate process group.
# No user home, repository imports, credentials or field overrides are inherited.
RUN_SCRIPT = """
import resource, runpy, sys
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
resource.setrlimit(resource.RLIMIT_FSIZE, (64 << 20, 64 << 20))
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
"""
PROBE_SCRIPT = """
import importlib.util, json, os, shutil, sys
missing = [name for name in sys.argv[1:] if importlib.util.find_spec(name) is None]
print(json.dumps({'missing': missing, 'compiler': shutil.which('g++'),
                  'network_namespace': os.stat('/proc/self/ns/net').st_ino,
                  'pid': os.getpid()}))
"""


def isolated_env(repo, cwd):
    dirs = []
    for entry in os.get_exec_path():
        directory = Path(entry)
        if directory.is_absolute() and not directory.resolve().is_relative_to(repo):
            dirs.append(entry)
    return {
        "PATH": os.pathsep.join(dirs), "HOME": str(cwd), "TMPDIR": str(cwd),
        "LANG": "C.UTF-8", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1", "MPLBACKEND": "Agg", "PIP_NO_INDEX": "1",
        "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
    }


def run_child(command, repo, cwd, timeout):
    started = time.monotonic()
    with tempfile.TemporaryFile(dir=cwd) as out, tempfile.TemporaryFile(dir=cwd) as err:
        with subprocess.Popen(
            command, cwd=cwd, env=isolated_env(repo, cwd), stdin=subprocess.DEVNULL,
            stdout=out, stderr=err, start_new_session=True,
        ) as proc:
            timed_out = False
            try:
                proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
        elapsed = time.monotonic() - started
        out.seek(0)
        err.seek(0)
        data = out.read(MAX_JSON + 1)
        evidence = {
            "returncode": proc.returncode, "wall_s": round(elapsed, 6),
            "timeout_s": timeout, "stderr": err.read(4096).decode("utf-8", "replace"),
        }
    if timed_out:
        return None, evidence | {"status": "ENV_BLOCKER", "reason": "Wall-clock timeout"}
    if proc.returncode in {-signal.SIGKILL, -signal.SIGXCPU, -signal.SIGXFSZ, 137, 152, 153}:
        return None, evidence | {"status": "ENV_BLOCKER", "reason": "Resource signal"}
    if len(data) > MAX_JSON:
        return None, evidence | {"status": "FAIL", "reason": "Child JSON exceeds size limit"}
    try:
        return json_object(data), evidence
    except (ValueError, RecursionError):
        evidence["stdout_excerpt"] = data[:1024].decode("utf-8", "replace")
        return None, evidence | {"status": "FAIL", "reason": "Child did not emit valid JSON"}


def offline_runner(repo, base, dependencies, timeout):
    with tempfile.TemporaryDirectory(prefix="probe-", dir=base) as work:
        cwd = Path(work)
        path = isolated_env(repo, cwd)["PATH"]
        unshare = shutil.which("unshare", path=path)
        python = shutil.which("python3", path=path)
        if not unshare or not python:
            raise Blocked("Linux unshare and preinstalled python3 are required")
        if not Path("/proc/self/ns/net").exists():
            raise Blocked("Network namespace identity is unavailable")
        ns_flags = ["--net", "--pid", "--fork", "--kill-child"]
        if getattr(os, "geteuid", lambda: 0)() != 0:
            ns_flags = ["--user", "--map-root-user", *ns_flags]
        command = [unshare, *ns_flags, "--", python, "-I", "-B"]
        payload, evidence = run_child(command + ["-c", PROBE_SCRIPT, *dependencies], repo, cwd, timeout)
        if (not payload or evidence["returncode"] != 0 or payload.get("pid") != 1
                or type(payload.get("network_namespace")) is not int
                or payload["network_namespace"] == Path("/proc/self/ns/net").stat().st_ino):
            raise Blocked(f"Cannot enforce offline network/PID isolation: {evidence}")
        return command, payload


def run_packaged(runner, repo, base, script, args, timeout):
    with tempfile.TemporaryDirectory(prefix="run-", dir=base) as work:
        return run_child(runner + ["-c", RUN_SCRIPT, str(script), *args], repo, Path(work), timeout)


def stage_snapshot(archive, members, hashes, dest):
    """Stage only privately, after every member has passed independent byte checks."""
    dest.mkdir(mode=0o700)
    for name, info in members.items():
        path = dest.joinpath(*relative_parts(name))
        path.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(info) as source, path.open("xb") as target:
            actual = digest_stream(source, info.file_size, target)
            require(not source.read(1) and actual == hashes[name],
                    f"ZIP member changed after validation: {name}")


def runtime_error(evidence, reason):
    return evidence | {"status": "FAIL", "reason": reason}


def validate_field_result(payload, evidence, dest, fields):
    if payload is None:
        return evidence
    if evidence["returncode"] or payload.get("status") != "pass":
        return runtime_error(evidence, f"Field loader failed: {payload.get('error')}")
    records = payload.get("archives")
    if (not isinstance(records, list) or len(records) != len(fields)
            or payload.get("archives_verified") != len(fields)
            or payload.get("total_bytes") != sum(f["size"] for f in fields.values())
            or payload.get("index_path") != str(dest / FIELD_INDEX)):
        return runtime_error(evidence, "Field loader summary differs from canonical index")
    seen = set()
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("archive"), str):
            return runtime_error(evidence, "Invalid field loader archive record")
        name = record["archive"]
        item = fields.get(name)
        if (not item or name in seen or record.get("status") != "ok"
                or record.get("parts") != len(item["parts"])
                or record.get("size") != item["size"] or record.get("sha256") != item["sha256"]
                or type(record.get("member_count")) is not int or record["member_count"] <= 0):
            return runtime_error(evidence, f"Invalid field loader result: {name!r}")
        seen.add(name)
    return evidence | {"status": "PASS", "index": FIELD_INDEX, "archives": records,
                       "split_parts": {name: [f"{PACKAGES}/{part}" for part in item["parts"]]
                                       for name, item in fields.items()},
                       "total_bytes": payload["total_bytes"]}


def validate_standard_result(payload, evidence, lab, config):
    if payload is None:
        return evidence
    if payload.get("lab_id") != lab:
        return runtime_error(evidence, "Standard evaluator reported wrong lab_id")
    result = evidence | {key: payload.get(key) for key in (
        "tests_run", "executed_tests", "failures", "errors", "skipped",
        "failure_reasons", "blocker_reasons",
    )}
    if (payload.get("status") == "env_blocker" and evidence["returncode"] == 2
            and payload.get("blocker_reasons") and not payload.get("failure_reasons")):
        return result | {"status": "ENV_BLOCKER"}
    if evidence["returncode"] or payload.get("status") != "pass":
        return runtime_error(result, "Standard evaluator failed")
    counts = [payload.get(k) for k in ("tests_run", "executed_tests", "failures", "errors", "skipped")]
    checks = payload.get("checks")
    if not isinstance(checks, dict):
        return runtime_error(result, "Standard evaluator omitted checks")
    runtime = checks.get("runtime_config")
    if (any(type(n) is not int or n < 0 for n in counts) or counts[0] < 3 or not counts[1]
            or counts[2] or counts[3] or counts[1] + counts[4] != counts[0]
            or payload.get("failure_reasons") != [] or payload.get("blocker_reasons") != []
            or payload.get("write_mode") is not False or payload.get("written_files") != []
            or checks.get("lab_id") != lab or checks.get("lab_id_consistent") is not True
            or not isinstance(runtime, dict) or runtime.get("status") != "ok"
            or runtime.get("deterministic_seed") != config.get("deterministic_seed")):
        return runtime_error(result, "Invalid passing standard evaluator result")
    return result | {"status": "PASS"}


def validate_contract(contract, mini):
    require(contract.get("schema_version") == "1.0" and contract.get("mini_experiment_id") == mini,
            f"Invalid mini contract identity: {mini}")
    require(type(contract.get("seed")) is int and type(contract.get("rng_used")) is bool,
            f"Invalid mini seed or RNG declaration: {mini}")
    require(positive_number(contract.get("wall_budget_s")) and contract["wall_budget_s"] <= 60,
            f"Invalid mini wall budget: {mini}")
    require(contract.get("dependencies") == ["python3-stdlib"],
            f"Invalid mini dependency contract: {mini}")
    require(all(contract.get(key) for key in (
        "learning_objective", "mathematical_model", "setup", "executable_code",
        "expected_behavior", "tasks", "independent_reference", "interpretation",
        "typical_errors", "solution_guidance",
    )), f"Incomplete mini teaching contract: {mini}")
    require(re.search(r"\brun\.py\b", contract["executable_code"]) is not None,
            f"Mini contract does not declare run.py: {mini}")


def validate_mini_result(payload, evidence, mini, contract):
    evidence = evidence | {"seed": contract["seed"], "wall_budget_s": contract["wall_budget_s"]}
    if payload is None:
        return evidence
    checks = payload.get("checks")
    reported = payload.get("elapsed_s")
    if (evidence["returncode"] != 0 or payload.get("status") != "PASS"
            or payload.get("mini_experiment_id") != mini
            or type(payload.get("seed")) is not int or payload["seed"] != contract["seed"]
            or payload.get("rng_used") is not contract["rng_used"]
            or not isinstance(checks, dict) or not checks
            or any(not key or value is not True for key, value in checks.items())
            or type(reported) not in (int, float) or not 0 <= reported <= contract["wall_budget_s"]):
        return runtime_error(evidence, "Mini oracle identity, seed, status, checks or timing failed")
    if evidence["wall_s"] > contract["wall_budget_s"]:
        return evidence | {"status": "ENV_BLOCKER", "reason": "Measured wall budget exceeded"}
    return evidence | {"status": "PASS", "checks": checks, "elapsed_s": reported}


def execution_status(results):
    states = {item["status"] for item in results.values()}
    if "FAIL" in states:
        return "FAIL"
    if "ENV_BLOCKER" in states:
        return "ENV_BLOCKER"
    return "PASS" if states == {"PASS"} else "FAIL"


def gate(report, name, check):
    try:
        evidence = check()
        status = evidence.pop("status", "PASS")
    except (Blocked, MemoryError, subprocess.TimeoutExpired) as exc:
        status, evidence = "ENV_BLOCKER", {"reason": str(exc) or type(exc).__name__}
    except OSError as exc:
        status = "ENV_BLOCKER" if exc.errno in RESOURCE_ERRORS else "FAIL"
        evidence = {"reason": str(exc)}
    except (ValueError, TypeError, KeyError, struct.error, zipfile.BadZipFile,
            RecursionError, RuntimeError, zlib.error) as exc:
        status, evidence = "FAIL", {"reason": str(exc) or type(exc).__name__}
    report["gates"][name].update(status=status, evidence=evidence)
    return status == "PASS"


def ascii_evidence(repo):
    files = {}
    for source in ASCII_SOURCES:
        path = repo / source
        try:
            require(path.resolve().is_relative_to(repo) and path.is_file(), "Source missing or outside repo")
            with path.open("rb") as stream:
                data = stream.read(MAX_JSON + 1)
            require(len(data) <= MAX_JSON, "Source exceeds size limit")
            files[source] = {"ascii": data.isascii(), "bytes": len(data)}
        except (ValueError, OSError) as exc:
            files[source] = {"ascii": False, "reason": str(exc)}
    return {"sources": files, "status": "PASS" if all(f["ascii"] for f in files.values()) else "FAIL"}


def accept(repo, commit, core, full, timeout):
    report = {
        "schema_version": 1, "commit": commit,
        "packages": {"core": str(core), "full": str(full)},
        "gates": {key: {"name": value, "status": "NOT_RUN"} for key, value in GATES.items()},
    }
    gate(report, "A11", lambda: ascii_evidence(repo))
    with ExitStack() as stack:
        packages = {}
        paths = {"core": core, "full": full}

        def archives():
            evidence = {}
            for variant, path in paths.items():
                evidence[variant] = item = {}
                try:
                    packages[variant] = inspect_zip(path, stack, item)
                    item["status"] = "PASS"
                except OSError as exc:
                    item.update(status="ENV_BLOCKER" if exc.errno in RESOURCE_ERRORS else "FAIL",
                                reason=str(exc))
                except (ValueError, TypeError, RuntimeError, zipfile.BadZipFile, struct.error, zlib.error) as exc:
                    item.update(status="FAIL", reason=str(exc))
            return {"status": execution_status(evidence), "variants": evidence}

        archive_ok = gate(report, "A08", archives)
        selection = {}
        trusted = {}

        def binding():
            trusted["tree_id"] = confirm_commit(repo, commit)
            trusted["tree"] = git_tree(repo, commit)
            evidence = {"resolved_commit": commit, "tree": trusted["tree_id"], "variants": {}}
            if not archive_ok:
                return evidence | {"status": "NOT_RUN", "reason": "A08 prevents build metadata validation"}
            producer = release_archive_guard.BUILDER
            mode, kind, oid, size = trusted["tree"][producer]
            require(mode in {"100644", "100755"} and kind == "blob" and 0 <= size <= MAX_JSON,
                    "Expected a bounded regular Git producer source")
            edition = release_archive_guard.revision(repo, {producer: oid})
            for variant, (archive, _, hashes) in packages.items():
                metadata = build_metadata(archive, variant, commit, edition, hashes)
                evidence["variants"][variant] = metadata
                selection[variant] = FULL_LABS if variant == "full" or metadata["core_all"] else CORE_LABS
            return evidence

        binding_ok = gate(report, "A01", binding)
        if archive_ok and binding_ok:
            _accept_checked(report, repo, commit, packages, selection, trusted["tree"], timeout)
    for item in report["gates"].values():
        if item["status"] == "NOT_RUN":
            item.setdefault("evidence", {"reason": "Prerequisite gate did not pass"})
    states = {item["status"] for item in report["gates"].values()}
    status = "FAIL" if "FAIL" in states else "PASS" if states == {"PASS"} else "ENV_BLOCKER"
    report.update(status=status, exit_code=EXIT_CODES[status])
    return report


def _accept_checked(report, repo, commit, packages, selection, tree, timeout):
    def inventories(mini):
        evidence = {}
        for variant, (_, members, _) in packages.items():
            actual = inventory(members)[int(mini)]
            expected = MINI_IDS if mini else selection[variant]
            delta = difference(expected, actual)
            evidence[variant] = {"expected": sorted(expected), "actual": sorted(actual), **delta}
        return {"variants": evidence, "status": "FAIL" if any(
            item["missing"] or item["unexpected"] for item in evidence.values()) else "PASS"}

    lab_ok = gate(report, "A02", lambda: inventories(False))
    mini_ok = gate(report, "A03", lambda: inventories(True))
    canonical = {}
    expected = {}
    fields = {}

    def provenance():
        raw_index = json_object(git_content(repo, tree, FIELD_INDEX, MAX_JSON))
        catalog = field_records(raw_index)
        aliases = {}
        for variant, labs in selection.items():
            complete = variant == "full" or labs == FULL_LABS
            fields[variant] = selected_fields(repo, tree, catalog, labs, complete)
            expected[variant] = select_members(tree, labs, fields[variant])
            aliases[variant] = legacy_selection(tree, variant, labs)
        canonical.update(git_digests(repo, tree, set().union(
            *expected.values(), *(set(mapping.values()) for mapping in aliases.values()),
        )))
        expanded = expanded_field_digests(repo, tree, catalog)
        adapted = {}
        for name, replacements in ADAPTATIONS.items():
            source = aliases["core"][name]
            blob = git_content(repo, tree, source, MAX_JSON).replace(*replacements)
            adapted[name] = (len(blob), hashlib.sha256(blob).hexdigest())
        evidence = {}
        for variant, (_, members, hashes) in packages.items():
            direct = {name: name for name in expected[variant]}
            direct.update(aliases[variant])
            wanted = {name: (tree[source][3], canonical[source]) for name, source in direct.items()}
            wanted.update(adapted)
            if variant == "full":
                require(not (wanted.keys() & expanded.keys()), "Expanded fields collide with another member")
                wanted.update(expanded)
            if variant == "core" and selection[variant] != FULL_LABS:
                subset = {name: raw_index[name] for name in fields[variant]}
                serialized = (json.dumps(subset, indent=2) + "\n").encode("ascii")
                wanted[FIELD_INDEX] = (len(serialized), hashlib.sha256(serialized).hexdigest())
            delta = difference(set(wanted) | {BUILD_RECORD}, set(members))
            changed = sorted(name for name in wanted.keys() & hashes.keys() if (
                wanted[name] != (members[name].file_size, hashes[name])
            ))
            evidence[variant] = {**delta, "changed": changed, "expected_canonical_members": len(wanted),
                                 "field_archives": sorted(fields[variant])}
        return {"variants": evidence, "status": "FAIL" if any(
            item["missing"] or item["unexpected"] or item["changed"] for item in evidence.values()) else "PASS"}

    source_ok = gate(report, "A04", provenance)

    def manifests():
        variants = {variant: verify_manifests(archive, hashes, selection[variant])
                    for variant, (archive, _, hashes) in packages.items()}
        return {"variants": variants,
                "status": "FAIL" if any(item["errors"] for item in variants.values()) else "PASS"}

    manifest_ok = gate(report, "A05", manifests)

    def runtime():
        require(canonical, "Canonical Git objects not available")
        roots = (*RUNTIME, "labs/_shared")
        required = {f"{name}/__init__.py" for name in roots} | {
            FIELD_LOADER, "labs/_shared/lab_runtime.py", "argesim_benchmarks/runtime.py",
        }
        require(required <= canonical.keys(), "Required solver or shared runtime is missing from Git")
        evidence = {}
        for variant, (_, _, hashes) in packages.items():
            evidence[variant] = {}
            for root in roots:
                names = {p for p in canonical if p.startswith(f"{root}/")}
                observed = {p for p in hashes if p.startswith(f"{root}/")}
                evidence[variant][root] = {**difference(names, observed), "members": len(names),
                    "changed": sorted(p for p in names & observed if canonical[p] != hashes[p])}
        return {"variants": evidence, "status": "FAIL" if any(
            item["missing"] or item["unexpected"] or item["changed"]
            for package in evidence.values() for item in package.values()) else "PASS"}

    runtime_ok = gate(report, "A06", runtime) if canonical else False
    if all((lab_ok, mini_ok, source_ok, manifest_ok, runtime_ok)):
        _accept_execution(report, repo, packages, selection, fields, timeout)


def _accept_execution(report, repo, packages, selection, fields, timeout):
    configs = {}
    contracts = {}
    results = {key: {} for key in ("A07", "A09", "A10")}

    def execute():
        deps = set()
        for variant, (archive, _, hashes) in packages.items():
            configs[variant] = {}
            contracts[variant] = {}
            for lab in sorted(selection[variant]):
                config = read_zip_json(archive, f"labs/{lab}/config/lab_config.json", hashes)
                require(config.get("lab_id") == lab, f"Invalid lab config id: {lab}")
                required = config.get("required_dependencies")
                require(isinstance(required, list) and all(
                    isinstance(d, str) and re.fullmatch(r"[A-Za-z_]\w*", d, re.ASCII) for d in required
                ), f"Invalid lab dependency list: {lab}")
                deps.update(required)
                configs[variant][lab] = config
            for mini in sorted(MINI_IDS):
                contract = read_zip_json(archive, f"{MINI_ROOT}/{mini}/contract.json", hashes)
                validate_contract(contract, mini)
                contracts[variant][mini] = contract
        with tempfile.TemporaryDirectory(prefix="m14-acceptance-") as scratch:
            base = Path(scratch).resolve()
            require(not base.is_relative_to(repo), "Cannot stage within Git worktree")
            runner, probe = offline_runner(repo, base, sorted(deps), timeout)
            missing = set(probe["missing"])
            for variant, (archive, members, hashes) in packages.items():
                with tempfile.TemporaryDirectory(prefix=f"{variant}-", dir=base) as work:
                    dest = Path(work) / "snapshot"
                    stage_snapshot(archive, members, hashes, dest)
                    payload, evidence = run_packaged(runner, repo, base, dest / FIELD_LOADER,
                                                     ["--verify", "--check-zip", "--json"], timeout)
                    results["A07"][variant] = validate_field_result(payload, evidence, dest, fields[variant])
                    labs = {}
                    for lab, config in configs[variant].items():
                        unavailable = sorted(missing.intersection(config["required_dependencies"]))
                        if unavailable:
                            labs[lab] = {"status": "ENV_BLOCKER", "missing_dependencies": unavailable,
                                         "reason": "Required dependencies not preinstalled"}
                            continue
                        payload, evidence = run_packaged(runner, repo, base,
                                                         dest / "labs" / lab / "evaluate.py", [], timeout)
                        labs[lab] = validate_standard_result(payload, evidence, lab, config)
                    results["A09"][variant] = {"status": execution_status(labs), "labs": labs}
                    minis = {}
                    for mini, contract in contracts[variant].items():
                        lim = min(timeout, contract["wall_budget_s"])
                        payload, evidence = run_packaged(runner, repo, base, dest / MINI_ROOT / mini / "run.py",
                                                         ["--seed", str(contract["seed"])], lim)
                        minis[mini] = validate_mini_result(payload, evidence, mini, contract)
                    results["A10"][variant] = {"status": execution_status(minis), "minis": minis}
        return {"status": execution_status(results["A07"]), "variants": results["A07"],
                "offline": {"isolation": "network and PID namespaces", "python_flags": ["-I", "-B"],
                            "preflight": probe}}

    gate(report, "A07", execute)
    for name in ("A09", "A10"):
        if len(results[name]) == len(packages):
            gate(report, name, lambda: {"status": execution_status(results[name]),
                                        "variants": results[name]})
        else:
            cause = report["gates"]["A07"]
            report["gates"][name].update(
                status="ENV_BLOCKER" if cause["status"] == "ENV_BLOCKER" else "NOT_RUN",
                evidence={"reason": "Offline execution could not complete", "variants": results[name]},
            )


def write_report(output, report):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", dir=output.parent,
                                     prefix=".m14-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(report, stream, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.replace(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="Trusted local Git worktree")
    parser.add_argument("--commit", required=True, help="Full trusted Git commit SHA (not a ref)")
    parser.add_argument("--core", type=Path, required=True)
    parser.add_argument("--full", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="JSON report path outside the worktree")
    parser.add_argument("--timeout", type=float, default=120, help="Seconds per subprocess (default: 120)")
    args = parser.parse_args(argv)
    if not positive_number(args.timeout) or args.timeout > 600:
        parser.error("--timeout must be positive and at most 600 seconds")
    repo, core, full, output = (p.resolve() for p in (args.repo, args.core, args.full, args.output))
    if output.is_relative_to(repo) or output in {core, full}:
        parser.error("--output must be outside the worktree and must not overwrite an input ZIP")
    report = accept(repo, args.commit, core, full, args.timeout)
    try:
        write_report(output, report)
    except OSError as exc:
        print(f"Cannot write acceptance report: {exc}", file=sys.stderr)
        return EXIT_CODES["ENV_BLOCKER"]
    return report["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
