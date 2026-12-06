"""Shared schemas, validators, locks, git helpers, and agy dispatchers for W01-W10."""

from __future__ import annotations

import fcntl
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import threading
from collections import deque
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore[import-untyped]
except ImportError:
    yaml = None  # type: ignore[assignment]

from tools.review_workflows import resource_controller

REPO_ROOT = Path(__file__).resolve().parents[2]
DIDACTIC_EXCELLENCE_REL = Path("docs/quality/didactic_excellence")
GRAND_REVISION_REL = Path("docs/quality/grand_revision")
DEFAULT_LOCK_PATH = (
    resource_controller.default_tmpdir_root() / "argesim_v11_heavy_workload.lock"
)

SPECIALIST_REVIEWER_AGENTS: tuple[str, ...] = (
    "reviewer_a_math",
    "reviewer_b_didactic",
    "reviewer_c_numerical",
    "reviewer_d_performance",
    "reviewer_e_science",
    "reviewer_f_architecture",
    "reviewer_g_visual",
    "reviewer_h_student",
    "reviewer_i_leitbeispiel",
    "reviewer_j_literature",
    "reviewer_k_editorial",
    "reviewer_l_repro",
)
ADVERSARIAL_AGENTS: tuple[str, ...] = (
    "critic",
    "challenger",
    "auditor",
    "success_auditor",
)
READ_ONLY_SETTINGS_JSON = '{"permissions":{"allow":["read_file(*)"]}}'

GIT_COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

SINGLE_THREAD_ENV: dict[str, str] = {
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
}

FINDING_REQUIRED_FIELDS: tuple[str, ...] = (
    "finding_id",
    "reviewer_id",
    "reviewer_role",
    "reviewer_model",
    "reviewed_commit",
    "volume",
    "chapter_id",
    "section_id",
    "pdf_page",
    "source_path",
    "source_line_start",
    "source_line_end",
    "category",
    "severity",
    "problem",
    "evidence",
    "impact_on_learning",
    "proposed_correction",
    "acceptance_criteria",
    "verification_method",
    "status",
    "fixing_commit",
    "verification_commit",
)

FINDING_SEVERITIES: tuple[str, ...] = ("P0", "P1", "P2", "P3")
SEVERITY_RANK: dict[str, int] = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}

FINDING_STATUSES: tuple[str, ...] = (
    "discovered",
    "confirmed",
    "assigned",
    "in_progress",
    "fixed",
    "awaiting_verification",
    "verified",
    "rejected_with_evidence",
    "blocked",
)

FINDING_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "discovered": ("confirmed", "rejected_with_evidence", "blocked"),
    "confirmed": ("assigned", "in_progress", "blocked"),
    "assigned": ("in_progress", "blocked"),
    "in_progress": ("fixed", "blocked"),
    "fixed": ("awaiting_verification", "blocked"),
    "awaiting_verification": (
        "verified",
        "rejected_with_evidence",
        "assigned",
        "in_progress",
        "blocked",
    ),
    "rejected_with_evidence": ("assigned", "in_progress", "blocked"),
    "blocked": ("confirmed", "assigned", "in_progress", "verified"),
    "verified": ("confirmed",),
}

FINDING_JSON_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "ARGESIM v11.0 Structured Finding",
    "type": "object",
    "required": list(FINDING_REQUIRED_FIELDS),
    "properties": {
        "finding_id": {"type": "string", "minLength": 1},
        "reviewer_id": {"type": "string", "minLength": 1},
        "reviewer_role": {"type": "string", "minLength": 1},
        "reviewer_model": {"type": "string", "minLength": 1},
        "reviewed_commit": {"type": "string", "pattern": "^[0-9a-f]{7,40}$"},
        "volume": {"type": "string", "minLength": 1},
        "chapter_id": {"type": "string", "minLength": 1},
        "section_id": {"type": "string", "minLength": 1},
        "pdf_page": {"type": ["integer", "null"], "minimum": 1},
        "source_path": {"type": "string", "minLength": 1},
        "source_line_start": {"type": "integer", "minimum": 1},
        "source_line_end": {"type": "integer", "minimum": 1},
        "category": {"type": "string", "minLength": 1},
        "severity": {"type": "string", "enum": list(FINDING_SEVERITIES)},
        "problem": {"type": "string", "minLength": 1},
        "evidence": {"type": "string", "minLength": 1},
        "impact_on_learning": {"type": "string", "minLength": 1},
        "proposed_correction": {"type": "string", "minLength": 1},
        "acceptance_criteria": {"type": "string", "minLength": 1},
        "verification_method": {"type": "string", "minLength": 1},
        "status": {"type": "string", "enum": list(FINDING_STATUSES)},
        "fixing_commit": {
            "type": ["string", "null"],
            "pattern": "^([0-9a-f]{7,40})?$",
        },
        "verification_commit": {
            "type": ["string", "null"],
            "pattern": "^([0-9a-f]{7,40})?$",
        },
    },
    "additionalProperties": True,
}

DIDACTIC_SUFFICIENCY_CRITERIA: tuple[str, ...] = (
    "1. Is the underlying problem understandable?",
    "2. Is the need for the method motivated?",
    "3. Are all essential prerequisites introduced?",
    "4. Is the mathematical idea developed?",
    "5. Is the physical interpretation explained?",
    "6. Is the geometric interpretation explained?",
    "7. Are all nontrivial derivation steps present?",
    "8. Are assumptions and limitations explicit?",
    "9. Are fully worked numerical examples available?",
    "10. Are typical misunderstandings addressed?",
    "11. Are alternative methods considered?",
    "12. Is the relationship to implementation explained?",
    "13. Can a student independently reconstruct the method?",
    "14. Can the student apply the method to a new problem?",
    "15. Can the student implement the algorithm?",
)

COVERAGE_REQUIRED_FIELDS: tuple[str, ...] = (
    "section_id",
    "source_path",
    "source_revision",
    "pdf_edition",
    "pdf_page",
    "reviewer_id",
    "dimension",
    "concrete_evidence",
    "finding_ids",
    "review_status",
)

PDF_EDITIONS: tuple[str, ...] = ("band1", "band2", "band3", "gesamtausgabe")
COVERAGE_REVIEW_STATUSES: tuple[str, ...] = (
    "pending",
    "pass",
    "finding",
    "reverified_pass",
    "blocked",
)

FIGURE_CATEGORIES: tuple[str, ...] = (
    "Physical system sketches",
    "Free-body diagrams",
    "Geometrical mathematical constructions",
    "Step-by-step derivation illustrations",
    "Algorithm execution diagrams",
    "Data-flow diagrams",
    "Software architecture diagrams",
    "Sequence diagrams",
    "Event timelines",
    "Field visualizations",
    "Scientific result plots",
    "Error visualizations",
    "Method-comparison illustrations",
    "Typical misconception illustrations",
    "Cross-volume learning maps",
)

FIGURE_REQUIRED_FIELDS: tuple[str, ...] = (
    "figure_id",
    "figure_type",
    "concept",
    "didactic_purpose",
    "source_code",
    "data_provenance",
    "related_equation",
    "related_example",
    "book_location",
    "author",
    "independent_reviewer",
    "verification_result",
)

LEITBEISPIEL_IDS: tuple[str, ...] = tuple(f"LB-{i:02d}" for i in range(1, 10))

LEITBEISPIEL_REQUIRED_FIELDS: tuple[str, ...] = (
    "example_id",
    "physical_description",
    "system_diagram",
    "parameters",
    "units",
    "coordinate_conventions",
    "state_variables",
    "mathematical_equations",
    "initial_conditions",
    "boundary_conditions",
    "analytical_references",
    "solver_interfaces",
    "verification_criteria",
    "relevant_experiments",
    "book_section_references",
)

MINI_EXPERIMENT_REQUIRED_ELEMENTS: tuple[str, ...] = (
    "learning_objective",
    "mathematical_model",
    "setup",
    "executable_code",
    "expected_behavior",
    "tasks",
    "independent_reference",
    "interpretation",
    "typical_errors",
    "solution_guidance",
)


def is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def assert_ascii_bytes(data: bytes, label: str = "data") -> str:
    for idx, byte in enumerate(data):
        if byte > 0x7F:
            raise ValueError(
                f"{label}: non-ASCII byte 0x{byte:02x} at byte offset {idx}"
            )
    return data.decode("ascii")


def read_json_ascii(path: Path) -> Any:
    raw = path.read_bytes()
    text = assert_ascii_bytes(raw, label=path.as_posix())
    return json.loads(text)


def write_json_ascii(path: Path, payload: Any) -> None:
    encoded = (json.dumps(payload, indent=2, ensure_ascii=True) + "\n").encode("ascii")
    assert_ascii_bytes(encoded, label=path.as_posix())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded)


def _optional_jsonschema_validate(instance: Any, schema: dict[str, Any]) -> list[str]:
    if importlib.util.find_spec("jsonschema") is None:
        return []
    import jsonschema

    validator = jsonschema.Draft202012Validator(schema)
    errs: list[str] = []
    for err in sorted(validator.iter_errors(instance), key=lambda e: list(e.path)):
        loc = ".".join(str(p) for p in err.path) or "<root>"
        errs.append(f"jsonschema[{loc}]: {err.message}")
    return errs


def validate_finding(record: Any, source: str = "finding") -> list[str]:
    errors: list[str] = []
    if not isinstance(record, dict):
        return [f"{source}: finding must be a JSON object"]

    missing = [f for f in FINDING_REQUIRED_FIELDS if f not in record]
    if missing:
        errors.append(f"{source}: missing required field(s): {missing}")
        return errors

    fid = record["finding_id"]
    label = f"{source} ({fid})"

    nonempty_str_fields = (
        "finding_id",
        "reviewer_id",
        "reviewer_role",
        "reviewer_model",
        "volume",
        "chapter_id",
        "section_id",
        "source_path",
        "category",
        "problem",
        "evidence",
        "impact_on_learning",
        "proposed_correction",
        "acceptance_criteria",
        "verification_method",
    )
    for key in nonempty_str_fields:
        if not is_nonempty_str(record[key]):
            errors.append(f"{label}: '{key}' must be a non-empty string")

    reviewed_commit = record["reviewed_commit"]
    if not isinstance(reviewed_commit, str) or not GIT_COMMIT_RE.fullmatch(
        reviewed_commit
    ):
        errors.append(
            f"{label}: invalid reviewed_commit {reviewed_commit!r} "
            "(expected 7-40 lowercase hex chars)"
        )

    pdf_page = record["pdf_page"]
    if pdf_page is not None and (not is_strict_int(pdf_page) or pdf_page < 1):
        errors.append(f"{label}: 'pdf_page' must be integer >= 1 or null")

    lstart = record["source_line_start"]
    lend = record["source_line_end"]
    if not is_strict_int(lstart) or lstart < 1:
        errors.append(f"{label}: 'source_line_start' must be integer >= 1")
    if not is_strict_int(lend) or lend < 1:
        errors.append(f"{label}: 'source_line_end' must be integer >= 1")
    if is_strict_int(lstart) and is_strict_int(lend) and lend < lstart:
        errors.append(
            f"{label}: 'source_line_end' ({lend}) < 'source_line_start' ({lstart})"
        )

    sev = record["severity"]
    if sev not in FINDING_SEVERITIES:
        errors.append(
            f"{label}: invalid severity {sev!r} (expected {FINDING_SEVERITIES})"
        )

    status = record["status"]
    if status not in FINDING_STATUSES:
        errors.append(
            f"{label}: invalid status {status!r} (expected {FINDING_STATUSES})"
        )

    fixing_commit = record["fixing_commit"]
    verification_commit = record["verification_commit"]
    for cname, cval in (
        ("fixing_commit", fixing_commit),
        ("verification_commit", verification_commit),
    ):
        if cval is not None and cval != "":
            if not isinstance(cval, str) or not GIT_COMMIT_RE.fullmatch(cval):
                errors.append(f"{label}: invalid {cname} {cval!r}")

    if status in {"fixed", "awaiting_verification", "verified"}:
        if not isinstance(fixing_commit, str) or not GIT_COMMIT_RE.fullmatch(
            fixing_commit
        ):
            errors.append(
                f"{label}: status {status!r} requires valid 'fixing_commit'"
            )

    if status == "verified":
        if not isinstance(verification_commit, str) or not GIT_COMMIT_RE.fullmatch(
            verification_commit
        ):
            errors.append(
                f"{label}: status 'verified' requires valid 'verification_commit'"
            )
        verifier_id = record.get("verifier_id")
        fixer_id = record.get("fixer_id")
        if (
            is_nonempty_str(verifier_id)
            and is_nonempty_str(fixer_id)
            and verifier_id == fixer_id
        ):
            errors.append(
                f"{label}: independent verifier cannot equal fixer ({verifier_id!r})"
            )

    if not errors:
        errors.extend(_optional_jsonschema_validate(record, FINDING_JSON_SCHEMA))
    return errors


def validate_findings_payload(
    payload: Any,
    source: str = "findings",
    *,
    allow_empty: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    errors: list[str] = []
    if isinstance(payload, dict):
        items = payload.get("findings")
        if not isinstance(items, list):
            return [], [f"{source}: expected 'findings' list in JSON object"]
    elif isinstance(payload, list):
        items = payload
    else:
        return [], [f"{source}: expected JSON object or list"]

    if not items and not allow_empty:
        return [], [f"{source}: findings list cannot be empty"]

    seen_ids: set[str] = set()
    valid: list[dict[str, Any]] = []
    for idx, item in enumerate(items):
        item_errs = validate_finding(item, f"{source}[{idx}]")
        errors.extend(item_errs)
        if isinstance(item, dict) and is_nonempty_str(item.get("finding_id")):
            fid = item["finding_id"]
            if fid in seen_ids:
                errors.append(f"{source}[{idx}]: duplicate finding_id {fid!r}")
            else:
                seen_ids.add(fid)
        if not item_errs:
            valid.append(item)
    return valid, errors


def validate_finding_transition(
    finding: dict[str, Any],
    target_status: str,
    *,
    fixing_commit: str | None = None,
    verification_commit: str | None = None,
    verifier_id: str | None = None,
    fixer_id: str | None = None,
    rejection_evidence: str | None = None,
) -> list[str]:
    errors = validate_finding(finding, "transition.current")
    if errors:
        return errors

    current_status = finding["status"]
    fid = finding["finding_id"]
    if target_status not in FINDING_STATUSES:
        return [f"{fid}: invalid target status {target_status!r}"]

    allowed = FINDING_TRANSITIONS.get(current_status, ())
    if target_status not in allowed:
        if current_status == "fixed" and target_status == "verified":
            return [
                f"{fid}: forbidden direct transition 'fixed' -> 'verified' "
                "(fixed != verified; must pass through 'awaiting_verification' "
                "with independent verification)"
            ]
        return [
            f"{fid}: invalid transition {current_status!r} -> {target_status!r} "
            f"(allowed: {allowed})"
        ]

    eff_fix_commit = fixing_commit or finding.get("fixing_commit")
    eff_ver_commit = verification_commit or finding.get("verification_commit")
    eff_fixer = fixer_id or finding.get("fixer_id")

    if target_status in {"fixed", "awaiting_verification", "verified"}:
        if not isinstance(eff_fix_commit, str) or not GIT_COMMIT_RE.fullmatch(
            eff_fix_commit
        ):
            errors.append(
                f"{fid}: transition to {target_status!r} requires valid fixing_commit"
            )

    if target_status == "verified":
        if not isinstance(eff_ver_commit, str) or not GIT_COMMIT_RE.fullmatch(
            eff_ver_commit
        ):
            errors.append(
                f"{fid}: closing to 'verified' requires valid verification_commit"
            )
        if not is_nonempty_str(verifier_id):
            errors.append(
                f"{fid}: closing to 'verified' requires independent verifier_id"
            )
        elif is_nonempty_str(eff_fixer) and verifier_id == eff_fixer:
            errors.append(
                f"{fid}: independent verifier_id ({verifier_id!r}) must differ "
                "from fixer_id"
            )

    if target_status == "rejected_with_evidence":
        if not is_nonempty_str(rejection_evidence):
            errors.append(
                f"{fid}: transition to 'rejected_with_evidence' requires "
                "non-empty rejection_evidence"
            )

    return errors


def _norm_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def deduplicate_findings(
    findings: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Deduplicate findings by canonical defect signature while preserving all evidence."""
    grouped: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for item in findings:
        key = (
            item.get("volume", ""),
            item.get("chapter_id", ""),
            item.get("section_id", ""),
            item.get("source_path", ""),
            item.get("source_line_start", 0),
            item.get("category", ""),
            _norm_text(str(item.get("problem", ""))),
        )
        grouped.setdefault(key, []).append(item)

    deduped: list[dict[str, Any]] = []
    merged_groups = 0
    for items in grouped.values():
        ordered = sorted(
            items,
            key=lambda x: (
                SEVERITY_RANK.get(str(x.get("severity", "P3")), 99),
                str(x.get("finding_id", "")),
            ),
        )
        primary = dict(ordered[0])
        if len(ordered) > 1:
            merged_groups += 1
            all_ids = [str(x["finding_id"]) for x in ordered]
            all_reviewers = sorted({str(x["reviewer_id"]) for x in ordered})
            ev_parts: list[str] = []
            seen_ev: set[str] = set()
            for x in ordered:
                ev = str(x["evidence"]).strip()
                tag = f"[{x['finding_id']} / {x['reviewer_id']}] {ev}"
                if ev and ev not in seen_ev:
                    seen_ev.add(ev)
                    ev_parts.append(tag)
            primary["evidence"] = " | ".join(ev_parts)
            primary["merged_finding_ids"] = all_ids
            primary["merged_reviewers"] = all_reviewers
        deduped.append(primary)

    deduped.sort(key=lambda x: str(x["finding_id"]))
    stats = {
        "input_count": len(findings),
        "output_count": len(deduped),
        "merged_groups": merged_groups,
        "duplicates_collapsed": len(findings) - len(deduped),
    }
    return deduped, stats


def validate_coverage_record(record: Any, source: str = "coverage") -> list[str]:
    errors: list[str] = []
    if not isinstance(record, dict):
        return [f"{source}: coverage record must be a JSON object"]
    missing = [f for f in COVERAGE_REQUIRED_FIELDS if f not in record]
    if missing:
        return [f"{source}: missing required field(s): {missing}"]

    sid = record["section_id"]
    label = f"{source} ({sid})"
    for key in (
        "section_id",
        "source_path",
        "reviewer_id",
        "dimension",
        "concrete_evidence",
    ):
        if not is_nonempty_str(record[key]):
            errors.append(f"{label}: '{key}' must be a non-empty string")

    rev = record["source_revision"]
    if not isinstance(rev, str) or not GIT_COMMIT_RE.fullmatch(rev):
        errors.append(f"{label}: invalid source_revision {rev!r}")

    edition = record["pdf_edition"]
    if edition not in PDF_EDITIONS:
        errors.append(
            f"{label}: invalid pdf_edition {edition!r} (expected {PDF_EDITIONS})"
        )

    page = record["pdf_page"]
    if not is_strict_int(page) or page < 1:
        errors.append(f"{label}: 'pdf_page' must be integer >= 1")

    fids = record["finding_ids"]
    if not isinstance(fids, list) or not all(is_nonempty_str(x) for x in fids):
        errors.append(f"{label}: 'finding_ids' must be a list of non-empty strings")

    rstatus = record["review_status"]
    if rstatus not in COVERAGE_REVIEW_STATUSES:
        errors.append(
            f"{label}: invalid review_status {rstatus!r} "
            f"(expected {COVERAGE_REVIEW_STATUSES})"
        )
    if rstatus == "finding" and isinstance(fids, list) and not fids:
        errors.append(f"{label}: review_status 'finding' requires non-empty finding_ids")

    return errors


def validate_coverage_sufficiency(
    records: list[dict[str, Any]],
    *,
    required_criteria_count: int = 15,
    source: str = "coverage_sufficiency",
) -> list[str]:
    errors: list[str] = []
    if not records:
        return [f"{source}: no coverage records provided"]

    criteria_seen: set[str] = set()
    for idx, rec in enumerate(records):
        errors.extend(validate_coverage_record(rec, f"{source}[{idx}]"))
        if isinstance(rec, dict):
            crit_map = rec.get("criteria_evaluations")
            if isinstance(crit_map, dict):
                for cname, cval in crit_map.items():
                    if cval not in {"pass", "finding", "reverified_pass", "blocked"}:
                        errors.append(
                            f"{source}[{idx}]: invalid criterion evaluation "
                            f"{cname}={cval!r}"
                        )
                    else:
                        criteria_seen.add(str(cname))
            dim = str(rec.get("dimension", "")).strip()
            if dim:
                criteria_seen.add(dim)

    if len(criteria_seen) < required_criteria_count:
        errors.append(
            f"{source}: evaluated only {len(criteria_seen)} distinct criteria/dimensions "
            f"(expected >= {required_criteria_count} for 15-criterion sufficiency)"
        )
    return errors


def validate_figure_record(record: Any, source: str = "figure") -> list[str]:
    errors: list[str] = []
    if not isinstance(record, dict):
        return [f"{source}: figure record must be a JSON object"]
    missing = [f for f in FIGURE_REQUIRED_FIELDS if f not in record]
    if missing:
        return [f"{source}: missing required field(s): {missing}"]

    fid = record["figure_id"]
    label = f"{source} ({fid})"
    for key in FIGURE_REQUIRED_FIELDS:
        val = record[key]
        if key == "figure_type":
            if val not in FIGURE_CATEGORIES:
                errors.append(
                    f"{label}: invalid figure_type {val!r} "
                    f"(must be one of 15 mandatory categories)"
                )
        elif key == "verification_result":
            if val not in {"pass", "fail", "pending", "blocked"}:
                errors.append(f"{label}: invalid verification_result {val!r}")
        elif isinstance(val, list):
            if not val or not all(is_nonempty_str(x) for x in val):
                errors.append(f"{label}: '{key}' list must contain non-empty strings")
        elif not is_nonempty_str(val):
            errors.append(f"{label}: '{key}' must be non-empty string")
    return errors


def validate_figure_registry(
    payload: Any, source: str = "figure_registry"
) -> tuple[list[dict[str, Any]], list[str]]:
    if isinstance(payload, dict):
        items = payload.get("figures")
        if not isinstance(items, list):
            return [], [f"{source}: expected 'figures' list"]
    elif isinstance(payload, list):
        items = payload
    else:
        return [], [f"{source}: expected JSON object or list"]

    errors: list[str] = []
    valid: list[dict[str, Any]] = []
    seen: set[str] = set()
    for idx, item in enumerate(items):
        errs = validate_figure_record(item, f"{source}[{idx}]")
        errors.extend(errs)
        if isinstance(item, dict) and is_nonempty_str(item.get("figure_id")):
            fid = item["figure_id"]
            if fid in seen:
                errors.append(f"{source}[{idx}]: duplicate figure_id {fid!r}")
            else:
                seen.add(fid)
        if not errs:
            valid.append(item)
    return valid, errors


def validate_leitbeispiel_spec(record: Any, source: str = "leitbeispiel") -> list[str]:
    errors: list[str] = []
    if not isinstance(record, dict):
        return [f"{source}: Leitbeispiel spec must be a JSON object"]
    missing = [f for f in LEITBEISPIEL_REQUIRED_FIELDS if f not in record]
    if missing:
        return [f"{source}: missing required field(s): {missing}"]

    ex_id = record["example_id"]
    label = f"{source} ({ex_id})"
    if ex_id not in LEITBEISPIEL_IDS:
        errors.append(
            f"{label}: invalid example_id {ex_id!r} (expected {LEITBEISPIEL_IDS})"
        )

    for key in LEITBEISPIEL_REQUIRED_FIELDS:
        if key == "example_id":
            continue
        val = record[key]
        if isinstance(val, dict):
            if not val:
                errors.append(f"{label}: '{key}' dict cannot be empty")
        elif isinstance(val, list):
            if not val:
                errors.append(f"{label}: '{key}' list cannot be empty")
        elif not is_nonempty_str(val):
            errors.append(f"{label}: '{key}' must be non-empty string, list, or dict")
    return errors


def single_thread_env(
    extra: dict[str, str] | None = None,
    *,
    tmpdir: Path | str | None = None,
    ensure_disk_backed: bool = True,
) -> dict[str, str]:
    return resource_controller.build_controlled_env(
        tmpdir=tmpdir,
        extra_env=extra,
        create=True,
        ensure_disk_backed=ensure_disk_backed,
    )


def detect_hardware_profile() -> dict[str, Any]:
    logical = os.cpu_count() or 1
    physical: int | None = None
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        pairs: set[tuple[str, str]] = set()
        phys_id = "0"
        core_id = ""
        for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                if core_id:
                    pairs.add((phys_id, core_id))
                phys_id = "0"
                core_id = ""
            elif ":" in line:
                k, v = [p.strip() for p in line.split(":", 1)]
                if k == "physical id":
                    phys_id = v
                elif k == "core id":
                    core_id = v
        if core_id:
            pairs.add((phys_id, core_id))
        if pairs:
            physical = len(pairs)
    max_compute = max(1, min(2, physical or logical))
    return {
        "logical_cpus": logical,
        "physical_cores": physical,
        "max_concurrent_compute_workers": max_compute,
        "single_thread_env": dict(SINGLE_THREAD_ENV),
    }


_CONTROLLER_LOCK = threading.Lock()
_DEFAULT_CONTROLLER: resource_controller.AdmissionController | None = None


def get_admission_controller() -> resource_controller.AdmissionController:
    global _DEFAULT_CONTROLLER
    with _CONTROLLER_LOCK:
        if _DEFAULT_CONTROLLER is None:
            _DEFAULT_CONTROLLER = resource_controller.AdmissionController(
                state_path=resource_controller.default_state_path()
            )
        return _DEFAULT_CONTROLLER


def reset_admission_controller(
    controller: resource_controller.AdmissionController | None = None,
) -> None:
    global _DEFAULT_CONTROLLER
    with _CONTROLLER_LOCK:
        _DEFAULT_CONTROLLER = controller


def check_admission(
    task_kind: str = "worker",
    *,
    dry_run: bool = False,
    controller: resource_controller.AdmissionController | None = None,
    sample: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ctrl = controller or get_admission_controller()
    decision = ctrl.check_admission(task_kind, sample=sample)
    would_admit = bool(decision["admitted"])
    decision["dry_run"] = dry_run
    decision["would_admit"] = would_admit
    if dry_run:
        decision["admitted"] = True
    return decision


@contextmanager
def admission_guard(
    task_kind: str = "worker",
    *,
    dry_run: bool = False,
    label: str = "",
    controller: resource_controller.AdmissionController | None = None,
    sample: dict[str, Any] | None = None,
) -> Iterator[dict[str, Any]]:
    ctrl = controller or get_admission_controller()
    if dry_run:
        yield check_admission(
            task_kind, dry_run=True, controller=ctrl, sample=sample
        )
        return
    lease = ctrl.acquire_slot(
        task_kind, label=label, sample=sample, raise_on_deny=True
    )
    assert lease is not None
    try:
        yield {
            "admitted": True,
            "would_admit": True,
            "dry_run": False,
            "task_kind": lease.task_kind,
            "effective_state": lease.state_at_acquire,
            "slot_id": lease.slot_id,
        }
    finally:
        ctrl.release_slot(lease)


@contextmanager
def serialized_heavy_lock(lock_path: Path | None = None) -> Iterator[Path]:
    """Serialize heavy workloads (Docker XeLaTeX, quality gates, SciML, C++20)."""
    target = lock_path or DEFAULT_LOCK_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a+", encoding="ascii") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield target
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def run_serialized_command(
    cmd: list[str],
    *,
    cwd: Path = REPO_ROOT,
    timeout_s: int = 300,
    lock_path: Path | None = None,
    extra_env: dict[str, str] | None = None,
    tmpdir: Path | str | None = None,
    task_kind: str = "heavy",
    controller: resource_controller.AdmissionController | None = None,
    sample: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ctrl = controller or get_admission_controller()
    label = cmd[0] if cmd else "serialized_command"
    lease = ctrl.acquire_slot(task_kind, label=label, sample=sample)
    if lease is None:
        admission = ctrl.check_admission(task_kind, sample=sample)
        return {
            "command": cmd,
            "returncode": 75,
            "stdout": "",
            "stderr": admission["reason"],
            "status": "resource_deferred",
            "admission": admission,
        }
    try:
        try:
            child_env = single_thread_env(extra_env, tmpdir=tmpdir)
        except resource_controller.AdmissionDeniedError as exc:
            return {
                "command": cmd,
                "returncode": 75,
                "stdout": "",
                "stderr": str(exc),
                "status": "resource_deferred",
                "admission": {
                    "admitted": False,
                    "task_kind": task_kind,
                    "reason": str(exc),
                },
            }
        with serialized_heavy_lock(lock_path):
            proc = subprocess.run(
                cmd,
                cwd=cwd,
                env=child_env,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
    finally:
        ctrl.release_slot(lease)
    return {
        "command": cmd,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "tmpdir": child_env.get("TMPDIR"),
        "status": "executed",
    }


def find_agy_binary() -> str | None:
    which_agy = shutil.which("agy")
    if which_agy:
        return which_agy
    candidate = Path.home() / ".local" / "bin" / "agy"
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return str(candidate)
    return None


def build_agy_command(
    agent: str,
    prompt: str,
    *,
    agy_bin: str | None = None,
    json_schema_path: Path | None = None,
    model: str | None = None,
    effort: str | None = None,
    read_only: bool = True,
    allow_read_file: bool = True,
    settings_json: str | None = None,
    print_timeout: str | None = None,
    output_format: str = "json",
    add_dirs: list[Path] | None = None,
) -> list[str]:
    binary = agy_bin or find_agy_binary() or "agy"
    cmd: list[str] = [binary, "-p", prompt, "--agent", agent]
    if read_only:
        cmd.extend(["--sandbox", "--mode", "plan"])
        eff_settings = settings_json or (READ_ONLY_SETTINGS_JSON if allow_read_file else None)
    else:
        eff_settings = settings_json
    if eff_settings:
        cmd.extend(["--settings", eff_settings])
    if model:
        cmd.extend(["--model", model])
    if effort:
        cmd.extend(["--effort", effort])
    if print_timeout:
        cmd.extend(["--print-timeout", print_timeout])
    if json_schema_path is not None:
        cmd.extend(["--json-schema", str(json_schema_path)])
    if output_format:
        cmd.extend(["--output-format", output_format])
    if add_dirs:
        for d in add_dirs:
            cmd.extend(["--add-dir", str(d)])
    return cmd


def parse_agy_json_output(stdout: str) -> dict[str, Any] | None:
    """Parse final JSON object from agy --output-format json stdout."""
    stripped = stdout.strip()
    if not stripped:
        return None
    try:
        parsed = json.loads(stripped)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    for line in reversed(stripped.splitlines()):
        cand = line.strip()
        if cand.startswith("{") and cand.endswith("}"):
            try:
                parsed = json.loads(cand)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                continue
    return None


def verify_review_substantive_evidence(
    review_result: dict[str, Any],
    *,
    min_response_chars: int = 40,
) -> tuple[bool, list[str]]:
    """Reject script-exit-0-only, denied-action, empty, or metadata-only reviews."""
    reasons: list[str] = []
    if not isinstance(review_result, dict):
        return False, ["Review payload must be a JSON object"]

    mode = str(review_result.get("mode", ""))
    if mode in {"dry_run", "resource_deferred", "env_blocker"}:
        reasons.append(f"Non-executed mode {mode!r} cannot satisfy review acceptance")
        return False, reasons

    if review_result.get("returncode") not in (0, None):
        reasons.append(f"Non-zero returncode: {review_result.get('returncode')}")

    parsed = review_result.get("parsed_output")
    if parsed is None and isinstance(review_result.get("stdout"), str):
        parsed = parse_agy_json_output(review_result["stdout"])

    if isinstance(parsed, dict):
        if parsed.get("status") not in (None, "SUCCESS", "success", "pass", "PASS"):
            reasons.append(f"Agent execution status={parsed.get('status')!r}")
        if parsed.get("denied_actions"):
            reasons.append(f"Denied tool actions: {parsed.get('denied_actions')}")
        resp_text = str(parsed.get("response", "")).strip()
        if not resp_text:
            reasons.append("Empty agent response text (metadata-only execution rejected)")
        elif len(resp_text) < min_response_chars and not review_result.get("findings"):
            reasons.append(
                f"Response too brief ({len(resp_text)} chars < {min_response_chars}) without structured findings"
            )
    else:
        findings = review_result.get("findings")
        coverage = review_result.get("coverage_records")
        evidence_text = str(
            review_result.get("substantive_evidence")
            or review_result.get("response")
            or ""
        ).strip()
        has_findings = isinstance(findings, list) and len(findings) > 0
        has_coverage = isinstance(coverage, list) and len(coverage) > 0
        if not has_findings and not has_coverage and len(evidence_text) < min_response_chars:
            reasons.append(
                "Missing substantive evidence, findings, or coverage records (exit-0-only/metadata-only rejected)"
            )

    if review_result.get("metadata_only") is True:
        reasons.append("Explicit metadata_only=True review rejected")

    return len(reasons) == 0, reasons


def dispatch_agy_review(
    agent: str,
    prompt: str,
    *,
    cwd: Path = REPO_ROOT,
    json_schema_path: Path | None = None,
    model: str | None = None,
    effort: str | None = None,
    read_only: bool = True,
    allow_read_file: bool = True,
    settings_json: str | None = None,
    print_timeout: str | None = None,
    add_dirs: list[Path] | None = None,
    tmpdir: Path | str | None = None,
    dry_run: bool = True,
    timeout_s: int = 300,
    controller: resource_controller.AdmissionController | None = None,
    sample: dict[str, Any] | None = None,
) -> dict[str, Any]:
    agy_bin = find_agy_binary()
    cmd = build_agy_command(
        agent,
        prompt,
        agy_bin=agy_bin,
        json_schema_path=json_schema_path,
        model=model,
        effort=effort,
        read_only=read_only,
        allow_read_file=allow_read_file,
        settings_json=settings_json,
        print_timeout=print_timeout,
        add_dirs=add_dirs if add_dirs is not None else [cwd],
    )
    if dry_run or agy_bin is None:
        admission = check_admission(
            "worker", dry_run=dry_run, controller=controller, sample=sample
        )
        return {
            "mode": "dry_run" if dry_run else "env_blocker",
            "agent": agent,
            "agy_available": agy_bin is not None,
            "command": cmd,
            "read_only_enforced": read_only,
            "substantive_evidence_verified": False,
            "admission": admission,
        }
    ctrl = controller or get_admission_controller()
    lease = ctrl.acquire_slot("worker", label=agent, sample=sample)
    if lease is None:
        admission = check_admission(
            "worker", dry_run=False, controller=ctrl, sample=sample
        )
        return {
            "mode": "resource_deferred",
            "agent": agent,
            "agy_available": True,
            "command": cmd,
            "read_only_enforced": read_only,
            "substantive_evidence_verified": False,
            "admission": admission,
        }
    try:
        try:
            child_env = single_thread_env(tmpdir=tmpdir)
        except resource_controller.AdmissionDeniedError as exc:
            return {
                "mode": "resource_deferred",
                "agent": agent,
                "agy_available": True,
                "command": cmd,
                "read_only_enforced": read_only,
                "substantive_evidence_verified": False,
                "admission": {
                    "admitted": False,
                    "task_kind": "worker",
                    "reason": str(exc),
                },
            }
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            env=child_env,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
    finally:
        ctrl.release_slot(lease)

    parsed_output = parse_agy_json_output(proc.stdout)
    result: dict[str, Any] = {
        "mode": "executed",
        "agent": agent,
        "agy_available": True,
        "command": cmd,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "parsed_output": parsed_output,
        "tmpdir": child_env.get("TMPDIR"),
        "read_only_enforced": read_only,
        "admission": {
            "admitted": True,
            "task_kind": "worker",
            "effective_state": lease.state_at_acquire,
            "slot_id": lease.slot_id,
        },
    }
    ev_ok, ev_reasons = verify_review_substantive_evidence(result)
    result["substantive_evidence_verified"] = ev_ok
    result["evidence_verification_errors"] = ev_reasons
    return result


def discover_canonical_chapters(root: Path = REPO_ROOT) -> list[dict[str, Any]]:
    """Dynamically discover all canonical Band I/II/III chapter .tex files."""
    canonical = root / "book" / "canonical"
    band_roman = {"band1": "I", "band2": "II", "band3": "III"}
    chapters: list[dict[str, Any]] = []
    for band_dir_name, roman in band_roman.items():
        bdir = canonical / band_dir_name
        if not bdir.is_dir():
            continue
        for tex_path in sorted(bdir.glob("ch*.tex")):
            match = re.match(r"ch(\d+)_", tex_path.name)
            abs_num = int(match.group(1)) if match else 0
            local_num = (
                abs_num if roman == "I" else (abs_num - 10 if roman == "II" else abs_num - 22)
            )
            chapter_id = f"{roman}.{local_num}"
            raw_text = tex_path.read_text(encoding="utf-8")
            chapters.append(
                {
                    "chapter_id": chapter_id,
                    "band": roman,
                    "volume": band_dir_name,
                    "absolute_number": abs_num,
                    "local_number": local_num,
                    "source_path": tex_path.relative_to(root).as_posix(),
                    "line_count": len(raw_text.splitlines()),
                }
            )
    chapters.sort(key=lambda item: item["absolute_number"])
    return chapters


def discover_frontmatter_and_appendices(root: Path = REPO_ROOT) -> dict[str, list[str]]:
    canonical = root / "book" / "canonical"
    frontmatter = sorted(
        p.relative_to(root).as_posix()
        for p in canonical.glob("band*/00_frontmatter.tex")
        if p.is_file()
    )
    appendices = sorted(
        p.relative_to(root).as_posix()
        for p in (canonical / "appendices").glob("app*.tex")
        if p.is_file()
    )
    return {"frontmatter": frontmatter, "appendices": appendices}


def git_rev_parse(root: Path = REPO_ROOT, ref: str = "HEAD") -> str | None:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--verify", f"{ref}^{{commit}}"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except OSError:
        pass
    return None


def git_is_ancestor(root: Path, base_ref: str, head_ref: str) -> bool:
    try:
        proc = subprocess.run(
            ["git", "merge-base", "--is-ancestor", base_ref, head_ref],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.returncode == 0
    except OSError:
        return False


def git_diff_name_status(
    root: Path,
    base_ref: str,
    head_ref: str,
    *,
    detect_renames: bool = True,
) -> list[dict[str, str]]:
    cmd = ["git", "diff"]
    if detect_renames:
        cmd.append("-M")
    cmd.extend(["--name-status", f"{base_ref}..{head_ref}"])
    proc = subprocess.run(
        cmd,
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"git diff --name-status {base_ref}..{head_ref} failed: "
            f"{proc.stderr.strip()}"
        )
    changes: list[dict[str, str]] = []
    for raw_line in proc.stdout.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split("\t")
        status = parts[0]
        if status.startswith(("R", "C")) and len(parts) >= 3:
            changes.append({"status": status, "old_path": parts[1], "path": parts[2]})
        elif len(parts) >= 2:
            changes.append({"status": status, "path": parts[1]})
    return changes


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


EXECUTION_PLAN_REQUIRED_FIELDS: tuple[str, ...] = (
    "objective",
    "inputs",
    "dependencies",
    "assigned_agent",
    "file_ownership",
    "expected_outputs",
    "acceptance_criteria",
    "verification_assignment",
)


if yaml is not None:

    class StrictYamlLoader(yaml.SafeLoader):
        """YAML SafeLoader that raises ValueError on duplicate mapping keys."""

        def construct_mapping(self, node: Any, deep: bool = False) -> dict[Any, Any]:
            mapping: dict[Any, Any] = {}
            for key_node, value_node in node.value:
                key = self.construct_object(key_node, deep=deep)
                try:
                    hash(key)
                except TypeError as exc:
                    raise ValueError(
                        f"Unhashable YAML mapping key {key!r} at line "
                        f"{key_node.start_mark.line + 1}"
                    ) from exc
                if key in mapping:
                    raise ValueError(
                        f"Duplicate YAML mapping key {key!r} at line "
                        f"{key_node.start_mark.line + 1}"
                    )
                mapping[key] = self.construct_object(value_node, deep=deep)
            return mapping

else:

    class StrictYamlLoader:  # type: ignore[no-redef]
        """Fallback sentinel when PyYAML is not installed."""


def _strip_yaml_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_double:
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx]
    return line


def _parse_yaml_scalar(token: str) -> Any:
    val = token.strip()
    if val in {"", "null", "Null", "NULL", "~"}:
        return None
    if val in {"true", "True", "TRUE"}:
        return True
    if val in {"false", "False", "FALSE"}:
        return False
    if val == "[]":
        return []
    if val == "{}":
        return {}
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [_parse_yaml_scalar(part) for part in inner.split(",")]
    if val.startswith('"') and val.endswith('"'):
        return val[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if val.startswith("'") and val.endswith("'"):
        return val[1:-1].replace("''", "'")
    if re.fullmatch(r"-?[0-9]+", val):
        return int(val)
    if re.fullmatch(r"-?[0-9]+\.[0-9]+", val):
        return float(val)
    return val


def _parse_yaml_strict_fallback(text: str) -> Any:
    """Minimal indentation-based YAML subset parser enforcing unique mapping keys."""
    tokens: list[tuple[int, int, str]] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        cleaned = _strip_yaml_comment(raw).rstrip()
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        tokens.append((lineno, indent, cleaned.strip()))

    if not tokens:
        return {}

    def parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        _, first_indent, first_content = tokens[idx]
        if first_content.startswith("- "):
            items: list[Any] = []
            while idx < len(tokens):
                _, indent, content = tokens[idx]
                if indent < first_indent or not content.startswith("- "):
                    break
                if indent > first_indent:
                    break
                item_text = content[2:].strip()
                idx += 1
                if item_text and ":" in item_text and not item_text.startswith(('"', "'")):
                    k_part, _, v_part = item_text.partition(":")
                    key = _parse_yaml_scalar(k_part)
                    val = _parse_yaml_scalar(v_part) if v_part.strip() else None
                    entry: dict[Any, Any] = {key: val}
                    if idx < len(tokens) and tokens[idx][1] > indent:
                        nested, idx = parse_block(idx, indent + 1)
                        if isinstance(nested, dict):
                            for nk, nv in nested.items():
                                if nk in entry:
                                    raise ValueError(
                                        f"Duplicate YAML mapping key {nk!r}"
                                    )
                                entry[nk] = nv
                    items.append(entry)
                elif not item_text and idx < len(tokens) and tokens[idx][1] > indent:
                    nested, idx = parse_block(idx, indent + 1)
                    items.append(nested)
                else:
                    items.append(_parse_yaml_scalar(item_text))
            return items, idx

        mapping: dict[Any, Any] = {}
        while idx < len(tokens):
            lineno, indent, content = tokens[idx]
            if indent < min_indent:
                break
            if indent > first_indent:
                raise ValueError(
                    f"Unexpected YAML indentation at line {lineno}: {content!r}"
                )
            if content.startswith("- "):
                break
            if ":" not in content:
                raise ValueError(f"Expected YAML mapping entry at line {lineno}: {content!r}")
            k_part, _, v_part = content.partition(":")
            key = _parse_yaml_scalar(k_part)
            if key in mapping:
                raise ValueError(
                    f"Duplicate YAML mapping key {key!r} at line {lineno}"
                )
            idx += 1
            if v_part.strip():
                mapping[key] = _parse_yaml_scalar(v_part)
            elif idx < len(tokens) and tokens[idx][1] > indent:
                nested, idx = parse_block(idx, indent + 1)
                mapping[key] = nested
            else:
                mapping[key] = None
        return mapping, idx

    parsed, _ = parse_block(0, 0)
    return parsed


def load_yaml_strict(source: Path | str) -> Any:
    """Load YAML from Path or string while rejecting duplicate mapping keys."""
    if isinstance(source, Path):
        raw = source.read_bytes()
        text = assert_ascii_bytes(raw, label=source.as_posix())
    else:
        text = assert_ascii_bytes(source.encode("utf-8"), label="<yaml>")

    if yaml is not None:
        return yaml.load(text, Loader=StrictYamlLoader)
    return _parse_yaml_strict_fallback(text)


def extract_execution_plan_work_packages(
    plan: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Extract flat work-package map and structural errors from parsed execution_plan."""
    errors: list[str] = []
    if not isinstance(plan, dict):
        return {}, ["execution_plan root must be a YAML mapping"]

    milestones = plan.get("milestones")
    if not isinstance(milestones, dict) or not milestones:
        return {}, ["execution_plan must contain a non-empty 'milestones' mapping"]

    work_packages: dict[str, dict[str, Any]] = {}
    for ms_id, ms_data in milestones.items():
        if not isinstance(ms_data, dict):
            errors.append(f"Milestone {ms_id!r} must be a mapping")
            continue
        wps = ms_data.get("work_packages")
        if not isinstance(wps, dict) or not wps:
            errors.append(f"Milestone {ms_id!r} must contain non-empty 'work_packages'")
            continue
        for wp_id, wp_data in wps.items():
            if not is_nonempty_str(wp_id):
                errors.append(f"Milestone {ms_id!r} has invalid work package id {wp_id!r}")
                continue
            if wp_id in work_packages:
                errors.append(f"Duplicate work package id {wp_id!r} across milestones")
                continue
            if not isinstance(wp_data, dict):
                errors.append(
                    f"Work package {wp_id!r} must be a mapping (found {type(wp_data).__name__})"
                )
                continue
            missing = [f for f in EXECUTION_PLAN_REQUIRED_FIELDS if f not in wp_data]
            if missing:
                errors.append(
                    f"Work package {wp_id!r} missing required field(s): {missing}"
                )
            deps = wp_data.get("dependencies")
            if not isinstance(deps, list) or not all(is_nonempty_str(d) for d in deps):
                errors.append(
                    f"Work package {wp_id!r} 'dependencies' must be a list of strings"
                )
                deps = []
            entry = dict(wp_data)
            entry["milestone"] = str(ms_id)
            entry["dependencies"] = list(deps)
            work_packages[str(wp_id)] = entry
    return work_packages, errors


def validate_execution_plan_dag(
    source: Path | str | dict[str, Any],
    *,
    raise_on_error: bool = True,
) -> dict[str, Any]:
    """Validate strict YAML uniqueness, work-package fields, missing deps, and DAG acyclicity."""
    errors: list[str] = []
    if isinstance(source, (Path, str)):
        try:
            plan = load_yaml_strict(source)
        except ValueError as exc:
            if raise_on_error:
                raise
            return {
                "status": "fail",
                "work_package_count": 0,
                "topological_order": [],
                "critical_depths": {},
                "errors": [str(exc)],
            }
    elif isinstance(source, dict):
        plan = source
    else:
        msg = f"Unsupported execution_plan source type: {type(source).__name__}"
        if raise_on_error:
            raise ValueError(msg)
        return {
            "status": "fail",
            "work_package_count": 0,
            "topological_order": [],
            "critical_depths": {},
            "errors": [msg],
        }

    work_packages, struct_errors = extract_execution_plan_work_packages(plan)
    errors.extend(struct_errors)

    adj: dict[str, list[str]] = {wp_id: [] for wp_id in work_packages}
    indegree: dict[str, int] = {wp_id: 0 for wp_id in work_packages}
    edges: list[tuple[str, str]] = []

    for wp_id, wp_data in work_packages.items():
        seen_deps: set[str] = set()
        for dep in wp_data.get("dependencies", []):
            if dep == wp_id:
                errors.append(f"Self-dependency detected on work package {wp_id!r}")
                continue
            if dep not in work_packages:
                errors.append(
                    f"Missing dependency {dep!r} referenced by work package {wp_id!r}"
                )
                continue
            if dep in seen_deps:
                continue
            seen_deps.add(dep)
            adj[dep].append(wp_id)
            indegree[wp_id] += 1
            edges.append((dep, wp_id))

    queue = deque(sorted(wp_id for wp_id, deg in indegree.items() if deg == 0))
    topo_order: list[str] = []
    depth: dict[str, int] = {wp_id: 1 for wp_id in work_packages}

    while queue:
        node = queue.popleft()
        topo_order.append(node)
        for nxt in sorted(adj[node]):
            depth[nxt] = max(depth[nxt], depth[node] + 1)
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    if len(topo_order) != len(work_packages):
        cycle_nodes = sorted(set(work_packages) - set(topo_order))
        errors.append(
            f"Cycle detected in execution_plan DAG involving work packages: {cycle_nodes}"
        )

    if errors and raise_on_error:
        raise ValueError("; ".join(errors))

    return {
        "status": "pass" if not errors else "fail",
        "work_package_count": len(work_packages),
        "edge_count": len(edges),
        "topological_order": topo_order,
        "critical_depths": depth,
        "errors": errors,
    }
