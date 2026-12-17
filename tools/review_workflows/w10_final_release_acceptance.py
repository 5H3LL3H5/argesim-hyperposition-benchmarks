"""W10: Final Release Acceptance Orchestrator emitting release_verdict.json."""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import release_archive_guard  # noqa: E402
from tools.review_workflows import common  # noqa: E402
from tools.review_workflows import run_didactic_gates  # noqa: E402
from tools.review_workflows import w08_pdf_page_audit  # noqa: E402

REQUIRED_BUCHSTAND_OUTPUTS: tuple[str, ...] = (
    "ARGESIM_Band_I_Grundlagen.pdf",
    "ARGESIM_Band_II_Solvertechnik.pdf",
    "ARGESIM_Band_III_Anwendungen.pdf",
    "ARGESIM_SOLVER_STUDY.pdf",
    "ARGESIM_Bachelor_Rechenlabor.zip",
    "ARGESIM_Operatoren_Vergleichsstudie.zip",
)

REQUIRED_GATES_1_TO_5: tuple[str, ...] = (
    "fast",
    "numerical",
    "laboratory",
    "scientific",
    "publication",
)
PUBLICATION_MANIFEST = "ARGESIM_Buchstand.json"
PUBLICATION_GATE_EVIDENCE = "gates_1_to_5_publication"
PUBLICATION_BUILD_STEP = "canonical_book_build"
PUBLICATION_DIGEST_FIELDS = frozenset({"manifest_sha256", "outputs_sha256", "pdf_sha256"})
PUBLICATION_RECEIPT_FIELDS = PUBLICATION_DIGEST_FIELDS | {"source_commit"}

REQUIRED_ADVERSARIAL_ROLES: tuple[str, ...] = (
    "critic",
    "challenger",
    "auditor",
    "success_auditor",
)

ED25519_SPKI_PREFIX: bytes = bytes.fromhex("302a300506032b6570032100")
ED25519_SPKI_LEN: int = 44
ED25519_SIG_LEN: int = 64
_PEM_BEGIN: str = "-----BEGIN PUBLIC KEY-----"
_PEM_END: str = "-----END PUBLIC KEY-----"
_ASCII_WS_RE = re.compile(r"[ \t\r\n\f\v]+")


def _read_object(path: Path) -> tuple[dict[str, Any], str]:
    def unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key {key!r}")
            result[key] = value
        return result

    raw = path.read_bytes()
    data = json.loads(common.assert_ascii_bytes(raw, str(path)), object_pairs_hook=unique_keys)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    return data, hashlib.sha256(raw).hexdigest()


def _check_buchstand(root: Path) -> dict[str, Any]:
    docs_dir = root / "docs"
    buch_path = docs_dir / PUBLICATION_MANIFEST
    if not buch_path.is_file():
        return {"present": False, "ok": False, "errors": ["Missing ARGESIM_Buchstand.json"]}
    try:
        data, digest = _read_object(buch_path)
        outputs = data.get("outputs_sha256")
        if not isinstance(outputs, dict) or not outputs:
            raise ValueError("expected non-empty outputs_sha256")
    except (OSError, ValueError) as exc:
        return {"present": True, "ok": False, "errors": [f"{buch_path}: {exc}"]}
    errors = [
        f"Missing required artifact in outputs_sha256: docs/{name}"
        for name in REQUIRED_BUCHSTAND_OUTPUTS
        if name not in outputs
    ]
    verified: dict[str, str] = {}
    for name, expected_sha in outputs.items():
        if Path(name).name != name or name in ("", ".", ".."):
            errors.append(f"Invalid artifact name: {name!r}")
            continue
        if not isinstance(expected_sha, str) or not common.SHA256_RE.fullmatch(expected_sha):
            errors.append(f"Invalid SHA-256 for docs/{name}")
            continue
        try:
            target = (docs_dir / name).resolve()
            if not target.is_relative_to(docs_dir.resolve()):
                raise ValueError("artifact escapes docs/")
            if not target.is_file():
                raise ValueError("expected a regular artifact file")
            actual_sha = common.sha256_file(target)
        except (OSError, RuntimeError, ValueError) as exc:
            errors.append(f"docs/{name}: {exc}")
            continue
        verified[name] = actual_sha
        if actual_sha != expected_sha:
            errors.append(
                f"SHA-256 mismatch for docs/{name}: "
                f"expected {expected_sha[:12]}, got {actual_sha[:12]}"
            )
    return {
        "present": True,
        "edition": data.get("edition"),
        "manifest_sha256": digest,
        "artifact_sha256": verified,
        "checked_artifacts": len(verified),
        "errors": errors,
        "ok": len(errors) == 0,
    }


def _check_g_did_08_pdf_binding(pdf_dir: Path, buchstand: dict[str, Any]) -> dict[str, Any]:
    """Bind the effective G-DID-08 PDF files to the validated release manifest."""
    errors: list[str] = []
    actual_hashes: dict[str, str] = {}
    if not buchstand["ok"]:
        errors.append("Cannot bind G-DID-08 PDFs without a valid docs/ARGESIM_Buchstand.json")
    else:
        expected_hashes = buchstand["artifact_sha256"]
        for _, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
            name = Path(rel_pdf).name
            expected_sha = expected_hashes.get(name)
            if expected_sha is None:
                errors.append(f"Missing validated SHA-256 for {rel_pdf}")
                continue
            path = pdf_dir / name
            try:
                if not path.is_file():
                    raise ValueError("missing or not a regular PDF file")
                actual_sha = common.sha256_file(path)
            except (OSError, ValueError) as exc:
                errors.append(f"{name}: {exc}")
                continue
            actual_hashes[name] = actual_sha
            if actual_sha != expected_sha:
                errors.append(
                    f"SHA-256 mismatch for {name}: "
                    f"expected {expected_sha[:12]}, got {actual_sha[:12]}"
                )
    return {
        "pdf_dir": str(pdf_dir),
        "artifact_sha256": actual_hashes,
        "errors": errors,
        "ok": not errors,
    }


def _bind_g_did_08_review_digests(
    binding: dict[str, Any], matrix: dict[str, Any]
) -> None:
    """Join the gate's observed byte identities, not just files checked before it."""
    editions = matrix.get("editions")
    if not isinstance(editions, dict):
        editions = {}
    hashes = binding["artifact_sha256"]
    for edition, rel_pdf in w08_pdf_page_audit.VOLUME_PDFS:
        name = Path(rel_pdf).name
        record = editions.get(edition)
        if not isinstance(record, dict) or record.get("pdf_sha256") != hashes[name]:
            binding["errors"].append(f"G-DID-08 did not verify the Buchstand PDF digest for {name}")
    binding["ok"] = not binding["errors"]


def _check_findings_closure(state_dir: Path) -> dict[str, Any]:
    fdb_path = state_dir / "findings" / "findings_db_v11.json"
    if not fdb_path.is_file():
        return {
            "present": False,
            "ok": False,
            "open_findings": [],
            "errors": [f"Missing findings DB: {fdb_path}"],
        }
    try:
        payload, digest = _read_object(fdb_path)
    except (OSError, ValueError) as exc:
        return {"present": True, "ok": False, "open_findings": [], "errors": [f"{fdb_path}: {exc}"]}
    items, errs = common.validate_findings_payload(
        payload, source=fdb_path.name, allow_empty=True
    )
    open_items = [
        f["finding_id"]
        for f in items
        if f.get("status") not in {"verified", "blocked", "rejected_with_evidence"}
    ]
    if open_items:
        errs.append(f"Unclosed findings remain: {open_items}")
    return {
        "present": True,
        "findings_sha256": digest,
        "total_findings": len(items),
        "open_findings": open_items,
        "errors": errs,
        "ok": len(errs) == 0,
    }


def _require_plain_file(path: Path) -> None:
    if path.absolute() != path.resolve(strict=True) or not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"Expected a regular file at a path without symlinks or traversal: {path}")


def _is_legacy_publication_report(report: dict[str, Any]) -> bool:
    """Recognize same-head reports from before Gate 5 emitted a producer receipt."""
    steps = report.get("steps")
    if (PUBLICATION_RECEIPT_FIELDS & report.keys()
            or not isinstance(steps, list) or len(steps) not in (2, 6)):
        return False
    for step in steps:
        if (not isinstance(step, dict) or step.get("status") != "PASS"
                or type(step.get("exit_code")) is not int or step["exit_code"] != 0):
            return False
        command = step.get("command")
        if not isinstance(command, list) or not all(common.is_nonempty_str(arg) for arg in command):
            return False
        stdout_tail = step.get("stdout_tail")
        if not isinstance(stdout_tail, str) or any(
            line.lstrip().startswith("{") for line in stdout_tail.splitlines()
        ):
            return False

    def script_args(command: list[str]) -> list[str]:
        if command[1:3] == ["run", "--rm"] and "python3" in command:
            return command[command.index("python3") + 1:]
        return command[1:]

    # f5a546d checked one PDF. 06a3f49 recorded the builder and all four audits.
    # The historical runner also emitted these steps with native Python.
    verify, *remaining = steps
    verify_command = verify["command"]
    mode = "docker" if verify_command[1:3] == ["run", "--rm"] else "native"
    verify_args = script_args(verify_command)
    verify_pdf = ["scripts/build_studienbuch.py", "--verify-pdf"]
    if verify.get("name") != f"verify_published_pdf_{mode}" or verify_args not in (
        verify_pdf, verify_pdf + ["--volume", "all"]
    ):
        return False

    pdfs = [Path(path) for _, path in w08_pdf_page_audit.VOLUME_PDFS]
    if len(steps) == 2:
        if verify_args != verify_pdf:
            return False
        pdfs = [pdfs[-1]]
    else:
        build, *remaining = remaining
        command = build["command"]
        if (build.get("name") != PUBLICATION_BUILD_STEP or len(command) not in (2, 4)
                or not f"/{command[1]}".endswith("/book/build/build_books.py")
                or (len(command) == 4 and command[2] != "--output-dir")):
            return False

    for step, pdf in zip(remaining, pdfs, strict=True):
        args = script_args(step["command"])
        if (step.get("name") != f"pdf_visual_text_check_{pdf.stem}"
                or len(args) < 2 or args[0] != "scripts/render_pdf_pages.py"
                or Path(args[1]).name != pdf.name):
            return False
    return True


def _check_publication_receipt(
    report: dict[str, Any], source_sha: str, buchstand: dict[str, Any]
) -> None:
    require = release_archive_guard.require
    outputs = buchstand.get("artifact_sha256", {})
    require(buchstand["ok"] and set(outputs) == set(REQUIRED_BUCHSTAND_OUTPUTS),
            "Buchstand must validate exactly the six publication outputs")
    pdfs = {Path(rel).name: outputs[Path(rel).name] for _, rel in w08_pdf_page_audit.VOLUME_PDFS}
    expected_steps = [PUBLICATION_BUILD_STEP, *(f"pdf_visual_text_check_{Path(name).stem}" for name in pdfs)]
    steps = report.get("steps")
    require(isinstance(steps, list) and all(isinstance(step, dict) for step in steps)
            and [step.get("name") for step in steps] == expected_steps
            and all(type(step.get("exit_code")) is int and step["exit_code"] == 0
                    and step.get("status") == "PASS" for step in steps),
            "publication report must record one successful producer and four successful PDF audits")
    stdout_tail = steps[0].get("stdout_tail")
    require(isinstance(stdout_tail, str) and stdout_tail.strip(), "missing producer output")
    receipt = release_archive_guard.decode(stdout_tail.strip().rsplit("\n", 1)[-1])
    digests = {"manifest_sha256": buchstand["manifest_sha256"], "outputs_sha256": outputs, "pdf_sha256": pdfs}
    require(receipt == {"source_commit": source_sha, **digests},
            "producer receipt must bind the publication source, Buchstand and all six outputs")
    require(report.get("source_commit", source_sha) == source_sha,
            "publication report source_commit must match git_commit")
    require(all(report.get(key) == digest for key, digest in digests.items()),
            "publication report digests disagree with the producer receipt")


def _bind_publication_handoff(
    root: Path,
    candidate_sha: str,
    report: dict[str, Any],
    report_sha: str,
    buchstand: dict[str, Any],
    signoffs: dict[str, Any],
) -> dict[str, Any]:
    """Bind producer evidence from the source parent to the artifact checkout."""
    guard = release_archive_guard
    signed_ext = signoffs.get("signed_external_sha256")
    guard.require(signoffs.get("ok") and isinstance(signed_ext, dict)
                  and signed_ext.get(PUBLICATION_GATE_EVIDENCE) == report_sha,
                  "original publication report digest must match the verified candidate signoffs")

    source_sha = guard.commit(root, report.get("git_commit"))
    guard.require(guard.repository_head(root) == candidate_sha, "candidate must be the worktree HEAD")
    headers = guard.git(root, "cat-file", "commit", candidate_sha).split(b"\n\n", 1)[0].splitlines()
    parents = [line for line in headers if line.startswith(b"parent ")]
    guard.require(parents == [b"parent " + source_sha.encode("ascii")],
                  "candidate must have the publication source as its sole direct parent")

    _check_publication_receipt(report, source_sha, buchstand)
    files = {f"docs/{name}": digest for name, digest in buchstand["artifact_sha256"].items()}
    manifest_sha = buchstand["manifest_sha256"]
    files[f"docs/{PUBLICATION_MANIFEST}"] = manifest_sha
    changed = guard.git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z",
                        "--no-renames", "--ignore-submodules=none", source_sha, candidate_sha)
    paths = {os.fsdecode(name) for name in changed.split(b"\0") if name}
    guard.require(paths and paths <= files.keys(), "candidate delta must contain only publication artifacts")

    entries = guard.git(root, "ls-tree", "--full-tree", "-z", candidate_sha, "--", *files)
    verified = set()
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        mode, kind, oid = metadata.decode("ascii").split()
        rel = os.fsdecode(raw_path)
        guard.require(rel in files and mode == "100644" and kind == "blob",
                      f"candidate artifact must be a regular non-executable Git blob: {rel}")
        _require_plain_file(root / rel)
        git_sha = hashlib.sha256(guard.blob(root, oid)).hexdigest()
        guard.require(git_sha == files[rel], f"worktree artifact differs from candidate Git blob: {rel}")
        verified.add(rel)
    guard.require(verified == files.keys(), "candidate Git tree is missing publication artifacts")
    guard.require(not guard.git(root, "-c", "core.fsmonitor=false", "status", "--porcelain",
                                "--untracked-files=all", "--ignore-submodules=none"),
                  "candidate worktree must be clean")
    return {"status": "bound", "source_commit": source_sha, "candidate_commit": candidate_sha,
            "report_sha256": report_sha, "manifest_sha256": manifest_sha}


def _check_gates_1_to_5(
    root: Path,
    candidate_sha: str | None,
    *,
    buchstand: dict[str, Any],
    signoffs: dict[str, Any],
    gates_dir: Path | None = None,
) -> dict[str, Any]:
    eff_gates_dir = gates_dir or (root / common.GRAND_REVISION_REL / "gates")
    statuses: dict[str, str] = {}
    digests: dict[str, str] = {}
    errors: list[str] = []
    handoff = None
    for gname in REQUIRED_GATES_1_TO_5:
        rpath = eff_gates_dir / f"{gname}_report.json"
        if not rpath.is_file():
            statuses[gname] = "MISSING"
            errors.append(f"Missing gate report: {rpath}")
            continue
        try:
            if gname == "publication":
                _require_plain_file(rpath)
            data, digests[gname] = _read_object(rpath)
        except (OSError, RuntimeError, ValueError) as exc:
            statuses[gname] = "INVALID"
            errors.append(f"{rpath}: {exc}")
            continue
        gate_errors = []
        if data.get("gate") != gname or type(data.get("exit_code")) is not int or data["exit_code"] != 0:
            gate_errors.append(f"Gate {gname}: expected a successful execution of this gate")
        if data.get("dry_run", False) is not False:
            gate_errors.append(f"Gate {gname}: dry run does not count as execution")
        st = str(data.get("status", "UNKNOWN"))
        statuses[gname] = st
        if st != "PASS":
            gate_errors.append(f"Gate {gname} status is {st!r} (expected 'PASS')")
        if not candidate_sha or data.get("git_commit") != candidate_sha:
            if gname == "publication" and candidate_sha and not gate_errors:
                try:
                    handoff = _bind_publication_handoff(
                        root, candidate_sha, data, digests[gname], buchstand, signoffs
                    )
                except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
                    gate_errors.append(f"Gate publication handoff: {exc}")
            else:
                gate_errors.append(f"Gate {gname}: git_commit must match candidate HEAD")
        elif gname == "publication" and not gate_errors and not _is_legacy_publication_report(data):
            try:
                _check_publication_receipt(data, candidate_sha, buchstand)
            except ValueError as exc:
                gate_errors.append(f"Gate publication: {exc}")
        errors.extend(gate_errors)
    return {"statuses": statuses, "report_sha256": digests, "publication_handoff": handoff,
            "errors": errors, "ok": not errors}


def _ed25519_spki_der(pem: Any) -> bytes:
    if not common.is_nonempty_str(pem):
        raise ValueError("public_key_pem must be a non-empty string")
    if not pem.isascii():
        raise ValueError("public_key_pem must be strict ASCII")
    stripped = pem.strip()
    if not stripped.startswith(_PEM_BEGIN) or not stripped.endswith(_PEM_END):
        raise ValueError("public_key_pem must have single BEGIN/END PUBLIC KEY markers")
    if stripped.count(_PEM_BEGIN) != 1 or stripped.count(_PEM_END) != 1:
        raise ValueError("public_key_pem must contain exactly one PUBLIC KEY block")
    if "PRIVATE KEY" in stripped.upper():
        raise ValueError("public_key_pem must not contain PRIVATE KEY material")
    body = stripped[len(_PEM_BEGIN) : -len(_PEM_END)]
    if "-----" in body:
        raise ValueError("public_key_pem must contain only a single PEM block")
    compact_b64 = _ASCII_WS_RE.sub("", body)
    if not compact_b64:
        raise ValueError("public_key_pem has empty base64 body")
    try:
        der = base64.b64decode(compact_b64.encode("ascii"), validate=True)
    except (UnicodeEncodeError, binascii.Error, ValueError) as exc:
        raise ValueError(f"public_key_pem invalid base64: {exc}") from exc
    if len(der) != ED25519_SPKI_LEN or not der.startswith(ED25519_SPKI_PREFIX):
        raise ValueError(
            "public_key_pem must be a valid 44-byte RFC 8410 Ed25519 SubjectPublicKeyInfo DER"
        )
    return der


def _normalize_ed25519_spki_pem(pem: Any) -> str:
    der = _ed25519_spki_der(pem)
    b64_norm = base64.b64encode(der).decode("ascii")
    lines = [b64_norm[idx : idx + 64] for idx in range(0, len(b64_norm), 64)]
    return f"{_PEM_BEGIN}\n" + "\n".join(lines) + f"\n{_PEM_END}\n"


def _validate_key_spec(
    key_id: Any,
    spec: Any,
    *,
    source: Path,
    expected_role: str | None = None,
) -> tuple[dict[str, Any] | None, bool, list[str]]:
    errors: list[str] = []
    if not common.is_nonempty_str(key_id):
        return None, False, [f"{source}: trust key_id must be a non-empty string"]
    if not isinstance(spec, dict):
        return None, False, [f"{source}: key {key_id!r} entry must be a JSON object"]

    role = spec.get("role", expected_role)
    if expected_role is not None and spec.get("role") not in (None, expected_role):
        errors.append(
            f"{source}: key {key_id!r} role {spec.get('role')!r} does not match {expected_role!r}"
        )
    if not isinstance(role, str) or role not in REQUIRED_ADVERSARIAL_ROLES:
        errors.append(
            f"{source}: key {key_id!r} has invalid role {role!r} "
            f"(expected one of {REQUIRED_ADVERSARIAL_ROLES})"
        )

    reviewer_id = spec.get("reviewer_id")
    if not common.is_nonempty_str(reviewer_id):
        errors.append(f"{source}: key {key_id!r} requires a non-empty reviewer_id")

    algorithm = spec.get("algorithm")
    if algorithm != "ed25519":
        errors.append(
            f"{source}: key {key_id!r} algorithm must be 'ed25519', got {algorithm!r}"
        )

    normalized_pem: str | None = None
    try:
        normalized_pem = _normalize_ed25519_spki_pem(spec.get("public_key_pem"))
    except ValueError as exc:
        errors.append(f"{source}: key {key_id!r} invalid public_key_pem: {exc}")

    active = True
    if "active" in spec:
        if not isinstance(spec["active"], bool):
            errors.append(f"{source}: key {key_id!r} 'active' must be a boolean")
        else:
            active = spec["active"]
    if "status" in spec:
        if not isinstance(spec["status"], str):
            errors.append(f"{source}: key {key_id!r} 'status' must be a string")
        elif spec["status"] != "active":
            active = False

    if errors or normalized_pem is None:
        return None, False, errors
    normalized = {
        "key_id": key_id,
        "role": role,
        "reviewer_id": reviewer_id,
        "algorithm": algorithm,
        "public_key_pem": normalized_pem,
        "active": active,
    }
    return normalized, active, []


def _load_and_validate_trust_roots(
    trust_roots: Path,
) -> tuple[dict[str, dict[str, Any]], str | None, list[str]]:
    if not trust_roots.is_file():
        return {}, None, [f"Missing or invalid trust roots file: {trust_roots}"]
    try:
        data, digest = _read_object(trust_roots)
    except (OSError, ValueError) as exc:
        return {}, None, [f"{trust_roots}: {exc}"]

    errors: list[str] = []
    schema_version = data.get("schema_version")
    if schema_version is not None and schema_version != "1.0":
        errors.append(
            f"{trust_roots}: unsupported trust roots schema_version {schema_version!r}"
        )

    raw_keys = data.get("keys")
    raw_roles = data.get("roles")
    if raw_keys is None and raw_roles is None:
        errors.append(f"{trust_roots}: trust roots must define 'keys' or 'roles'")
        return {}, digest, errors

    all_keys: dict[str, dict[str, Any]] = {}
    active_keys: dict[str, dict[str, Any]] = {}

    if raw_keys is not None:
        if not isinstance(raw_keys, dict) or not raw_keys:
            errors.append(f"{trust_roots}: 'keys' must be a non-empty JSON object")
        else:
            for key_id, spec in raw_keys.items():
                norm, is_active, kerrs = _validate_key_spec(
                    key_id, spec, source=trust_roots
                )
                errors.extend(kerrs)
                if norm is not None:
                    all_keys[key_id] = norm
                    if is_active:
                        active_keys[key_id] = norm

    if raw_roles is not None:
        if not isinstance(raw_roles, dict) or not raw_roles:
            errors.append(f"{trust_roots}: 'roles' must be a non-empty JSON object")
        else:
            for role_name, entry in raw_roles.items():
                if role_name not in REQUIRED_ADVERSARIAL_ROLES:
                    errors.append(
                        f"{trust_roots}: unknown role {role_name!r} in 'roles'"
                    )
                    continue
                if isinstance(entry, str):
                    spec = active_keys.get(entry)
                    if spec is None:
                        errors.append(
                            f"{trust_roots}: role {role_name!r} references unknown or inactive key_id {entry!r}"
                        )
                    elif spec["role"] != role_name:
                        errors.append(
                            f"{trust_roots}: role {role_name!r} references key_id {entry!r} "
                            f"bound to role {spec['role']!r}"
                        )
                elif isinstance(entry, dict):
                    key_id = entry.get("key_id")
                    norm, is_active, kerrs = _validate_key_spec(
                        key_id, entry, source=trust_roots, expected_role=role_name
                    )
                    errors.extend(kerrs)
                    if norm is not None:
                        existing = all_keys.get(norm["key_id"])
                        if existing is not None and existing != norm:
                            errors.append(
                                f"{trust_roots}: conflicting definitions for key_id {norm['key_id']!r}"
                            )
                        else:
                            all_keys[norm["key_id"]] = norm
                            if is_active:
                                active_keys[norm["key_id"]] = norm
                else:
                    errors.append(
                        f"{trust_roots}: role {role_name!r} mapping must be a key_id string or object"
                    )

    active_roles = {spec["role"] for spec in active_keys.values()}
    for role in REQUIRED_ADVERSARIAL_ROLES:
        if role not in active_roles:
            errors.append(
                f"{trust_roots}: missing active ed25519 public key for role {role!r}"
            )

    pub_der_to_roles: dict[bytes, set[str]] = {}
    reviewer_to_roles: dict[str, set[str]] = {}
    for spec in active_keys.values():
        pub_der = _ed25519_spki_der(spec["public_key_pem"])
        pub_der_to_roles.setdefault(pub_der, set()).add(spec["role"])
        reviewer_to_roles.setdefault(spec["reviewer_id"], set()).add(spec["role"])

    for roles_set in pub_der_to_roles.values():
        if len(roles_set) > 1:
            errors.append(
                f"{trust_roots}: Ed25519 public key is shared across multiple roles "
                f"{sorted(roles_set)}"
            )
    for reviewer_id, roles_set in reviewer_to_roles.items():
        if len(roles_set) > 1:
            errors.append(
                f"{trust_roots}: reviewer_id {reviewer_id!r} is shared across multiple roles "
                f"{sorted(roles_set)}"
            )

    return active_keys, digest, errors


REQUIRED_EXTERNAL_EVIDENCE_KEYS: tuple[str, ...] = (
    "m14_offline_acceptance.json",
    "ARGESIM_Full_Rechenlabor.zip",
    "gates_1_to_5_fast",
    "gates_1_to_5_numerical",
    "gates_1_to_5_laboratory",
    "gates_1_to_5_scientific",
    PUBLICATION_GATE_EVIDENCE,
)


def _canonical_signoff_payload_bytes(data: dict[str, Any]) -> bytes:
    payload = {
        "commit_sha": data["commit_sha"],
        "evidence_sha256": data["evidence_sha256"],
        "external_acceptance_sha256": data["external_acceptance_sha256"],
        "reviewer_id": data["reviewer_id"],
        "reviewer_role": data["reviewer_role"],
        "verdict": data["verdict"],
    }
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")


def _verify_ed25519_signature(
    openssl_bin: str,
    public_key_pem: str,
    canonical_bytes: bytes,
    sig_bytes: bytes,
) -> tuple[bool, str | None]:
    try:
        with tempfile.TemporaryDirectory(prefix="argesim-w10-sig-") as tmp_dir:
            tmp_path = Path(tmp_dir)
            pub_path = tmp_path / "pub.pem"
            msg_path = tmp_path / "msg.json"
            sig_path = tmp_path / "msg.sig"
            pub_path.write_bytes((public_key_pem.rstrip("\r\n") + "\n").encode("ascii"))
            msg_path.write_bytes(canonical_bytes)
            sig_path.write_bytes(sig_bytes)
            proc = subprocess.run(
                [
                    openssl_bin,
                    "pkeyutl",
                    "-verify",
                    "-pubin",
                    "-inkey",
                    str(pub_path),
                    "-rawin",
                    "-in",
                    str(msg_path),
                    "-sigfile",
                    str(sig_path),
                ],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
    except (subprocess.TimeoutExpired, OSError, subprocess.SubprocessError) as exc:
        return False, f"openssl verify failed: {exc}"
    if proc.returncode == 0:
        return True, None
    detail = (proc.stderr or proc.stdout or f"exit code {proc.returncode}").strip()
    return False, detail


def _check_adversarial_signoffs(
    root: Path,
    state_dir: Path,
    candidate_sha: str | None,
    manifest_sha: str | None,
    trust_roots: Path | None = None,
) -> dict[str, Any]:
    reviews_dir = state_dir / "reviews"
    required_roles = REQUIRED_ADVERSARIAL_ROLES
    records: dict[str, list[tuple[Path, dict[str, Any], str]]] = {
        role: [] for role in required_roles
    }
    errors: list[str] = []
    for path in sorted(reviews_dir.glob("*.json")):
        try:
            data, digest = _read_object(path)
        except (OSError, ValueError) as exc:
            errors.append(f"{path}: {exc}")
            continue
        role = data.get("reviewer_role")
        if isinstance(role, str) and role in records:
            records[role].append((path, data, digest))

    bound: dict[str, str] = {}
    for role, matches in records.items():
        if len(matches) != 1:
            errors.append(f"{role}: expected one role verdict, found {len(matches)}")
            continue
        path, data, digest = matches[0]
        if (data.get("verdict") != "PASS" or data.get("status", "pass") != "pass"
                or not common.is_nonempty_str(data.get("reviewer_id"))):
            errors.append(f"{path}: {role} requires a reviewer_id and a PASS verdict")
            continue
        if not candidate_sha or data.get("commit_sha") != candidate_sha:
            errors.append(f"{path}: commit_sha must match candidate HEAD")
            continue
        evidence = data.get("evidence_sha256")
        if (not isinstance(evidence, dict) or not manifest_sha
                or evidence.get(f"docs/{PUBLICATION_MANIFEST}") != manifest_sha):
            errors.append(f"{path}: evidence_sha256 must bind the release artifact manifest")
            continue
        evidence_errors = []
        for rel, expected in evidence.items():
            try:
                target = (root / rel).resolve()
                if Path(rel).is_absolute() or not target.is_relative_to(root.resolve()):
                    raise ValueError("evidence path must be relative to the candidate root")
                if not isinstance(expected, str) or not common.SHA256_RE.fullmatch(expected):
                    raise ValueError("invalid evidence SHA-256")
                if not target.is_file() or common.sha256_file(target) != expected:
                    raise ValueError("evidence SHA-256 mismatch")
            except (OSError, ValueError) as exc:
                evidence_errors.append(f"{path}: {rel}: {exc}")
        ext_map = data.get("external_acceptance_sha256")
        if not isinstance(ext_map, dict) or not ext_map:
            evidence_errors.append(
                f"{path}: external_acceptance_sha256 must be a non-empty digest map"
            )
        else:
            missing_ext = [k for k in REQUIRED_EXTERNAL_EVIDENCE_KEYS if k not in ext_map]
            if missing_ext:
                evidence_errors.append(
                    f"{path}: external_acceptance_sha256 missing required keys: {missing_ext}"
                )
            for ek, ev in ext_map.items():
                if not common.is_nonempty_str(ek) or not isinstance(ev, str) or not common.SHA256_RE.fullmatch(ev):
                    evidence_errors.append(
                        f"{path}: external_acceptance_sha256[{ek!r}] must be valid SHA-256"
                    )
        errors.extend(evidence_errors)
        if not evidence_errors:
            bound[role] = digest

    if trust_roots is None:
        # This checkout has no trusted release-role signature verifier or trust roots.
        errors.append("Missing trust configuration for adversarial signoff signatures")
        return {
            "signoffs_present": {role: bool(matches) for role, matches in records.items()},
            "content_bound_sha256": bound,
            "signature_status": "trust_configuration_missing",
            "errors": errors,
            "ok": False,
        }

    active_keys, trust_roots_sha256, trust_errors = _load_and_validate_trust_roots(
        trust_roots
    )
    errors.extend(trust_errors)
    openssl_bin = shutil.which("openssl")
    if openssl_bin is None:
        errors.append("Missing openssl binary for Ed25519 signature verification")

    verified_key_ids: dict[str, str] = {}
    verified_pub_ders: dict[str, bytes] = {}
    verified_reviewer_ids: dict[str, str] = {}
    if not trust_errors and openssl_bin is not None:
        for role in required_roles:
            matches = records[role]
            if len(matches) != 1:
                continue
            path, data, _ = matches[0]
            sig_obj = data.get("signature")
            if not isinstance(sig_obj, dict):
                errors.append(f"{path}: {role} missing 'signature' object")
                continue
            if sig_obj.get("algorithm") != "ed25519":
                errors.append(f"{path}: {role} signature algorithm must be 'ed25519'")
                continue
            key_id = sig_obj.get("key_id")
            sig_b64 = sig_obj.get("signature_b64")
            if not common.is_nonempty_str(key_id) or not common.is_nonempty_str(sig_b64):
                errors.append(
                    f"{path}: {role} signature requires non-empty key_id and signature_b64"
                )
                continue
            key_spec = active_keys.get(key_id)
            if key_spec is None:
                errors.append(
                    f"{path}: {role} references unknown or inactive key_id {key_id!r}"
                )
                continue
            if key_spec["role"] != role:
                errors.append(
                    f"{path}: key_id {key_id!r} is bound to role {key_spec['role']!r}, "
                    f"not {role!r}"
                )
                continue
            if key_spec["reviewer_id"] != data.get("reviewer_id"):
                errors.append(
                    f"{path}: key_id {key_id!r} reviewer_id mismatch "
                    f"(expected {key_spec['reviewer_id']!r}, got {data.get('reviewer_id')!r})"
                )
                continue
            try:
                sig_bytes = base64.b64decode(sig_b64.encode("ascii"), validate=True)
            except (UnicodeEncodeError, binascii.Error, ValueError) as exc:
                errors.append(f"{path}: {role} invalid base64 signature: {exc}")
                continue
            if len(sig_bytes) != ED25519_SIG_LEN:
                errors.append(
                    f"{path}: {role} Ed25519 signature must be {ED25519_SIG_LEN} bytes, "
                    f"got {len(sig_bytes)}"
                )
                continue
            required_payload_keys = (
                "commit_sha",
                "evidence_sha256",
                "external_acceptance_sha256",
                "reviewer_id",
                "reviewer_role",
                "verdict",
            )
            if any(k not in data for k in required_payload_keys):
                errors.append(
                    f"{path}: {role} missing canonical payload field for signature verification"
                )
                continue
            try:
                canonical_bytes = _canonical_signoff_payload_bytes(data)
            except (TypeError, ValueError) as exc:
                errors.append(f"{path}: {role} canonical payload serialization error: {exc}")
                continue
            sig_ok, detail = _verify_ed25519_signature(
                openssl_bin,
                key_spec["public_key_pem"],
                canonical_bytes,
                sig_bytes,
            )
            if not sig_ok:
                errors.append(
                    f"{path}: {role} Ed25519 signature verification failed for key_id "
                    f"{key_id!r}: {detail}"
                )
                continue
            if role in bound:
                verified_key_ids[role] = key_id
                verified_pub_ders[role] = _ed25519_spki_der(key_spec["public_key_pem"])
                verified_reviewer_ids[role] = data["reviewer_id"]

    if len(verified_key_ids) == len(required_roles):
        if len(set(verified_key_ids.values())) != len(required_roles):
            errors.append(
                "Adversarial signoffs require 4 distinct key_ids across roles"
            )
        if len(set(verified_pub_ders.values())) != len(required_roles):
            errors.append(
                "Adversarial signoffs require 4 distinct Ed25519 public keys across roles"
            )
        if len(set(verified_reviewer_ids.values())) != len(required_roles):
            errors.append(
                "Adversarial signoffs require 4 distinct reviewer_ids across roles"
            )

    signed_ext_maps: list[dict[str, str]] = []
    for role in required_roles:
        if role in verified_key_ids and len(records[role]) == 1:
            ext_val = records[role][0][1].get("external_acceptance_sha256")
            if isinstance(ext_val, dict):
                signed_ext_maps.append(ext_val)
    common_external_sha256: dict[str, str] | None = None
    if len(signed_ext_maps) == len(required_roles):
        first_map = signed_ext_maps[0]
        if any(m != first_map for m in signed_ext_maps[1:]):
            errors.append(
                "Adversarial signoffs disagree on signed external_acceptance_sha256"
            )
        else:
            common_external_sha256 = dict(first_map)

    all_verified = (
        not errors
        and not trust_errors
        and len(bound) == len(required_roles)
        and len(verified_key_ids) == len(required_roles)
        and len(set(verified_key_ids.values())) == len(required_roles)
        and len(set(verified_pub_ders.values())) == len(required_roles)
        and len(set(verified_reviewer_ids.values())) == len(required_roles)
        and common_external_sha256 is not None
    )
    return {
        "signoffs_present": {role: bool(matches) for role, matches in records.items()},
        "content_bound_sha256": bound,
        "signed_external_sha256": common_external_sha256,
        "signature_status": "verified" if all_verified else "verification_failed",
        "verified_key_ids": verified_key_ids,
        "trust_roots_sha256": trust_roots_sha256,
        "errors": errors,
        "ok": all_verified,
    }


def _check_external_evidence_binding(
    *,
    root: Path,
    candidate_sha: str | None,
    buchstand: dict[str, Any],
    signoffs: dict[str, Any],
    gates_1_5: dict[str, Any],
    m14_report: Path | None,
    full_zip: Path | None,
    dry_run: bool,
) -> dict[str, Any]:
    errors: list[str] = []
    signed_ext = signoffs.get("signed_external_sha256")
    m14_sha: str | None = None
    full_sha: str | None = None
    archive_source_commit: str | None = None
    core_reported: str | None = None
    gate_digests = gates_1_5.get("report_sha256", {})

    if not signoffs.get("ok") or not isinstance(signed_ext, dict):
        errors.append("Signed external_acceptance_sha256 missing or unverified")
    else:
        for gname in REQUIRED_GATES_1_TO_5:
            ext_key = f"gates_1_to_5_{gname}"
            actual_g = gate_digests.get(gname)
            if not actual_g or signed_ext.get(ext_key) != actual_g:
                errors.append(
                    f"Signed external digest mismatch for {ext_key}: "
                    f"signed={signed_ext.get(ext_key)!r}, actual={actual_g!r}"
                )

    if full_zip is None:
        if not dry_run:
            errors.append("Missing --full-zip for detached external evidence binding")
    elif not full_zip.is_file():
        errors.append(f"Full offline ZIP not found: {full_zip}")
    else:
        full_sha = common.sha256_file(full_zip)
        if isinstance(signed_ext, dict) and signed_ext.get("ARGESIM_Full_Rechenlabor.zip") != full_sha:
            errors.append(
                "Full offline ZIP SHA-256 mismatches signed external_acceptance_sha256"
            )

    if m14_report is None:
        if not dry_run:
            errors.append("Missing --m14-report for detached external evidence binding")
    elif not m14_report.is_file():
        errors.append(f"M14 report not found: {m14_report}")
    else:
        try:
            m14_data, m14_sha = _read_object(m14_report)
            raw_commit = m14_data.get("commit")
            if isinstance(raw_commit, str) and re.fullmatch(r"[0-9a-f]{40}", raw_commit):
                archive_source_commit = raw_commit
                handoff = gates_1_5.get("publication_handoff")
                if isinstance(handoff, dict):
                    if archive_source_commit != handoff.get("source_commit"):
                        errors.append("M14 archive source must match the publication source")
                elif candidate_sha and archive_source_commit != candidate_sha:
                    errors.append("M14 archive source must match the publication source")
            else:
                errors.append("M14 report missing 40-hex archive_source_commit ('commit')")
            if (
                archive_source_commit
                and candidate_sha
                and archive_source_commit != candidate_sha
            ):
                if not common.git_is_ancestor(root, archive_source_commit, candidate_sha):
                    errors.append(
                        f"M14 archive_source_commit {archive_source_commit} is not an ancestor "
                        f"of release_candidate_commit {candidate_sha}"
                    )
                else:
                    diff_proc = subprocess.run(
                        [
                            "git", "-C", str(root), "diff", "--name-only",
                            archive_source_commit, candidate_sha, "--",
                            "labs/", "argesim_benchmarks/", "nsa_devs/",
                            "docs/lehrbuch/", "book/figures/",
                            "tests/test_qss_calendar_regressions.py",
                        ],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if diff_proc.returncode != 0 or diff_proc.stdout.strip():
                        errors.append(
                            "Runtime packaging source tree changed since M14 archive_source_commit"
                        )
            if m14_data.get("status") != "PASS":
                errors.append(f"M14 report status is {m14_data.get('status')!r}, expected 'PASS'")
            m14_gates = m14_data.get("gates", {})
            expected_gates = {f"A{i:02d}" for i in range(1, 12)}
            if not isinstance(m14_gates, dict) or set(m14_gates) != expected_gates:
                errors.append("M14 report must include all 11 acceptance gates (A01..A11)")
            elif any(
                not isinstance(v, dict) or v.get("status") != "PASS"
                for v in m14_gates.values()
            ):
                errors.append("M14 report contains non-PASS gate(s)")
            else:
                evidence = m14_gates["A08"].get("evidence")
                variants = evidence.get("variants") if isinstance(evidence, dict) else None
                core = variants.get("core") if isinstance(variants, dict) else None
                full = variants.get("full") if isinstance(variants, dict) else None
                if not isinstance(core, dict) or not isinstance(full, dict):
                    errors.append("M14 report A08 requires core and full variant objects")
                core_reported = core.get("sha256") if isinstance(core, dict) else None
                full_reported = full.get("sha256") if isinstance(full, dict) else None
                core_expected = buchstand.get("artifact_sha256", {}).get(
                    "ARGESIM_Bachelor_Rechenlabor.zip"
                )
                if core_expected and core_reported != core_expected:
                    errors.append(
                        "M14 report A08 core ZIP SHA-256 mismatches Buchstand artifact_sha256"
                    )
                if full_sha and full_reported != full_sha:
                    errors.append(
                        "M14 report A08 full ZIP SHA-256 mismatches --full-zip"
                    )
            if isinstance(signed_ext, dict) and signed_ext.get("m14_offline_acceptance.json") != m14_sha:
                errors.append(
                    "M14 report SHA-256 mismatches signed external_acceptance_sha256"
                )
        except (OSError, ValueError) as exc:
            errors.append(f"{m14_report}: {exc}")

    return {
        "ok": not errors,
        "archive_source_commit": archive_source_commit,
        "release_candidate_commit": candidate_sha,
        "core_zip_sha256": core_reported,
        "full_zip_sha256": full_sha,
        "m14_report_sha256": m14_sha,
        "gates_1_to_5_sha256": gate_digests,
        "errors": errors,
    }


def run_w10(
    *,
    root: Path = REPO_ROOT,
    state_dir: Path | None = None,
    gates_dir: Path | None = None,
    pdf_dir: Path | None = None,
    w08_matrix_path: Path | None = None,
    render_root: Path | None = None,
    trust_roots: Path | None = None,
    m14_report: Path | None = None,
    full_zip: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W10",
            "name": "Final Release Acceptance",
            "release_verdict": "FAIL",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
        }
    sdir = state_dir or (root / common.DIDACTIC_EXCELLENCE_REL)
    eff_pdf_dir = pdf_dir or (root / "docs")
    eff_w08_matrix_path = w08_matrix_path or (
        sdir / "coverage" / "w08_page_coverage_matrix.json"
    )
    eff_trust_roots = trust_roots
    if eff_trust_roots is None:
        env_trust_roots = os.environ.get("ARGESIM_RELEASE_TRUST_ROOTS", "").strip()
        if env_trust_roots:
            eff_trust_roots = Path(env_trust_roots)
    head_sha = common.git_rev_parse(root, "HEAD")

    buchstand = _check_buchstand(root)
    pdf_binding = _check_g_did_08_pdf_binding(eff_pdf_dir, buchstand)
    try:
        didactic_gates = run_didactic_gates.evaluate_all_gates(
            root=root,
            state_dir=sdir,
            pdf_dir=eff_pdf_dir,
            w08_matrix_path=eff_w08_matrix_path,
            render_root=render_root,
            dry_run=dry_run,
        )
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        didactic_gates = {"overall_status": "FAIL", "gates": {}, "error": str(exc)}
    findings_closure = _check_findings_closure(sdir)
    signoffs = _check_adversarial_signoffs(
        root,
        sdir,
        head_sha,
        buchstand.get("manifest_sha256"),
        trust_roots=eff_trust_roots,
    )
    gates_1_5 = _check_gates_1_to_5(
        root, head_sha, buchstand=buchstand, signoffs=signoffs, gates_dir=gates_dir
    )
    ext_binding = _check_external_evidence_binding(
        root=root,
        candidate_sha=head_sha,
        buchstand=buchstand,
        signoffs=signoffs,
        gates_1_5=gates_1_5,
        m14_report=m14_report,
        full_zip=full_zip,
        dry_run=dry_run,
    )

    g8_gate = didactic_gates.get("gates", {}).get("G-DID-08", {})
    g8_checks = g8_gate.get("checks", {}) if isinstance(g8_gate, dict) else {}
    g8_matrix = (
        g8_checks.get("w08_coverage_matrix", {})
        if isinstance(g8_checks, dict)
        else {}
    )
    if not isinstance(g8_matrix, dict):
        g8_matrix = {}
    if not dry_run and pdf_binding["ok"]:
        _bind_g_did_08_review_digests(pdf_binding, g8_matrix)
    w08_provenance = {
        "status": g8_gate.get("status") if isinstance(g8_gate, dict) else None,
        "render_provenance": g8_matrix.get("render_provenance", "not_verified"),
        "renderer": g8_matrix.get("renderer"),
        "renderer_version": g8_matrix.get("renderer_version"),
        "render_dpi": g8_matrix.get("render_dpi"),
        "coverage_pct": g8_matrix.get("coverage_pct", 0.0),
        "matrix_path": g8_matrix.get("matrix_path", str(eff_w08_matrix_path)),
    }

    all_ok = (
        not dry_run
        and bool(head_sha)
        and buchstand["ok"]
        and pdf_binding["ok"]
        and gates_1_5["ok"]
        and didactic_gates["overall_status"] == "PASS"
        and findings_closure["ok"]
        and signoffs["ok"]
        and ext_binding["ok"]
    )
    verdict = {
        "workflow": "W10",
        "name": "Final Release Acceptance",
        "release_verdict": "PASS" if all_ok else "FAIL",
        "dry_run": dry_run,
        "admission": admission,
        "commit_sha": head_sha,
        "buchstand_check": buchstand,
        "g_did_08_pdf_binding": pdf_binding,
        "gates_1_to_5": gates_1_5,
        "didactic_gates_summary": {
            "overall_status": didactic_gates["overall_status"],
            "error": didactic_gates.get("error"),
            "gates": {
                gid: g["status"] for gid, g in didactic_gates["gates"].items()
            },
            "g_did_08": w08_provenance,
        },
        "w08_provenance": w08_provenance,
        "findings_closure": findings_closure,
        "adversarial_signoffs": signoffs,
        "external_evidence_binding": ext_binding,
    }
    return verdict


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--state-dir", type=Path, default=None)
    parser.add_argument("--gates-dir", type=Path, default=None)
    parser.add_argument("--pdf-dir", type=Path, default=None)
    parser.add_argument("--w08-matrix-path", type=Path, default=None)
    parser.add_argument("--render-root", type=Path, default=None)
    parser.add_argument("--trust-roots", type=Path, default=None)
    parser.add_argument("--m14-report", type=Path, default=None)
    parser.add_argument("--full-zip", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--dry-run", action="store_true")
    mode_group.add_argument("--execute", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    verdict = run_w10(
        root=args.root.resolve(),
        state_dir=args.state_dir.resolve() if args.state_dir else None,
        gates_dir=args.gates_dir,
        pdf_dir=args.pdf_dir.resolve() if args.pdf_dir else None,
        w08_matrix_path=args.w08_matrix_path.resolve() if args.w08_matrix_path else None,
        render_root=Path(os.path.abspath(args.render_root)) if args.render_root else None,
        trust_roots=args.trust_roots.resolve() if args.trust_roots else None,
        m14_report=args.m14_report.resolve() if args.m14_report else None,
        full_zip=args.full_zip.resolve() if args.full_zip else None,
        dry_run=bool(args.dry_run),
    )
    if args.output:
        common.write_json_ascii(args.output, verdict)
    if args.json or not args.output:
        print(json.dumps(verdict, indent=2, ensure_ascii=True))
    return 0 if verdict["release_verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
