"""W03: Mathematical Proof Reconstruction Harness and /boost Escalation Ledger."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import common, w02_leitbeispiel_continuity  # noqa: E402

SATZ_RE = re.compile(r"\\begin\{satzbox\}(?:\[([^\]]*)\])?")
PROOF_RE = re.compile(r"\\begin\{proof\}")

CENTRAL_PROOFS: tuple[dict[str, Any], ...] = (
    {
        "proof_id": "PROOF-01",
        "title": "Explicit Euler & Runge-Kutta Order Conditions + Convergence",
        "chapters": ["I.5", "I.6"],
        "boost_candidate": False,
    },
    {
        "proof_id": "PROOF-02",
        "title": "Lax-Richtmyer / Dahlquist Equivalence (Consistency + Stability -> Convergence)",
        "chapters": ["I.5", "I.7", "I.10"],
        "boost_candidate": True,
    },
    {
        "proof_id": "PROOF-03",
        "title": "RATTLE Symplectic and Constraint-Manifold Invariants",
        "chapters": ["I.8", "II.4"],
        "boost_candidate": True,
    },
    {
        "proof_id": "PROOF-04",
        "title": "QSS1-QSS4 Quantization Error Bounds and LIQSS Stability",
        "chapters": ["II.7", "II.8"],
        "boost_candidate": True,
    },
    {
        "proof_id": "PROOF-05",
        "title": "Strang Splitting & Modal Propagator Error Analysis",
        "chapters": ["I.10", "III.8"],
        "boost_candidate": True,
    },
    {
        "proof_id": "PROOF-06",
        "title": "Kalman Filter Covariance Update (Joseph Stabilized Form)",
        "chapters": ["III.10"],
        "boost_candidate": True,
    },
    {
        "proof_id": "PROOF-07",
        "title": "Offset-Free MPC Steady-State Disturbance Rejection Theorem",
        "chapters": ["III.11"],
        "boost_candidate": True,
    },
)

BOOST_MANDATORY_TOPICS: tuple[str, ...] = (
    "uncertain_mathematical_derivations",
    "convergence_and_stability_proofs",
    "qss1_qss4_polynomial_error_bounds",
    "liqss_mliqss_quantization_stability",
    "quantization_bounds",
    "dae_index_reduction",
    "rattle_invariants",
    "event_localization_root_isolation",
    "conservative_optimistic_pdes",
    "time_warp_causality",
    "lbm_consistency",
    "neural_operator_formulations",
    "physics_structured_operators",
    "observability_controllability",
    "kalman_derivations",
    "mpc_feasibility_stability",
    "offset_free_disturbance_rejection",
)


def scan_theorems_and_proofs(root: Path = REPO_ROOT) -> list[dict[str, Any]]:
    chapters = common.discover_canonical_chapters(root)
    extracted: list[dict[str, Any]] = []
    for ch in chapters:
        raw = (root / ch["source_path"]).read_bytes()
        text = raw.decode("utf-8")
        satz_titles = [m.strip() for m in SATZ_RE.findall(text)]
        proof_count = len(PROOF_RE.findall(text))
        extracted.append(
            {
                "chapter_id": ch["chapter_id"],
                "source_path": ch["source_path"],
                "source_sha256": hashlib.sha256(raw).hexdigest(),
                "theorem_count": len(satz_titles),
                "proof_count": proof_count,
                "theorem_titles": satz_titles,
            }
        )
    return extracted


def validate_reconstruction_record(record: Any, source: str = "proof") -> list[str]:
    if not isinstance(record, dict):
        return [f"{source}: reconstruction record must be a JSON object"]
    required = (
        "proof_id",
        "chapter_id",
        "reviewer_id",
        "reviewer_model",
        "premises_used",
        "derived_steps",
        "status",
        "boost_escalated",
    )
    missing = [k for k in required if k not in record]
    if missing:
        return [f"{source}: missing required field(s): {missing}"]

    errors: list[str] = []
    for key in ("proof_id", "chapter_id", "reviewer_id", "reviewer_model"):
        if not common.is_nonempty_str(record[key]):
            errors.append(f"{source}: '{key}' must be non-empty string")
    for list_key in ("premises_used", "derived_steps"):
        val = record[list_key]
        if not isinstance(val, list) or not val or not all(map(common.is_nonempty_str, val)):
            errors.append(f"{source}: '{list_key}' must be non-empty list")
    if record["status"] not in ("reconstructed_pass", "gap_found", "disputed", "blocked"):
        errors.append(f"{source}: invalid status {record['status']!r}")
    if not isinstance(record["boost_escalated"], bool):
        errors.append(f"{source}: 'boost_escalated' must be boolean")
    if record["status"] in ("gap_found", "disputed") and not record["boost_escalated"]:
        errors.append(
            f"{source}: status {record['status']!r} requires boost_escalated=true"
        )
    return errors


def _check_reconstruction_binding(
    record: dict[str, Any],
    candidate_sha: str | None,
    chapter_scan: list[dict[str, Any]],
    candidate_sources: dict[str, str],
    source: str,
) -> list[str]:
    errors = []
    if not candidate_sha or record.get("reviewed_commit") != candidate_sha:
        errors.append(f"{source}: reviewed_commit must match candidate HEAD")
    proof = next((p for p in CENTRAL_PROOFS if p["proof_id"] == record["proof_id"]), None)
    chapter_ids = {cid.strip() for cid in record["chapter_id"].split(",")}
    chapters = {ch["chapter_id"]: ch for ch in chapter_scan}
    if not chapter_ids <= chapters.keys() or (proof and not chapter_ids <= set(proof["chapters"])):
        errors.append(f"{source}: invalid chapter_id for {record['proof_id']}")
    expected = {
        ch["source_path"]: ch["source_sha256"]
        for ch in chapter_scan if ch["chapter_id"] in chapter_ids
    }
    if not expected or record.get("source_sha256") != expected:
        errors.append(f"{source}: source_sha256 must match the declared chapter bytes")
    elif any(candidate_sources.get(path) != digest for path, digest in expected.items()):
        errors.append(f"{source}: declared chapters differ from the candidate Git tree")
    return errors


def build_boost_ledger(
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    ledger: list[dict[str, Any]] = []
    for rec in records:
        if rec.get("boost_escalated") or rec.get("status") in {"gap_found", "disputed"}:
            ledger.append(
                {
                    "proof_id": rec["proof_id"],
                    "chapter_id": rec["chapter_id"],
                    "reason": rec.get("dispute_note") or rec.get("status"),
                    "recommended_command": (
                        "agy -p 'Adversarial /boost derivation audit for "
                        f"{rec['proof_id']}' --agent reviewer_a_math "
                        "--effort xhigh --sandbox --mode plan"
                    ),
                    "status": rec.get("boost_resolution_status", "pending"),
                }
            )
    return ledger


def run_w03(
    *,
    root: Path = REPO_ROOT,
    reconstructions_dir: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    admission = common.check_admission("light", dry_run=dry_run)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W03",
            "name": "Mathematical Reconstruction & /boost Escalation",
            "status": "resource_deferred",
            "dry_run": dry_run,
            "admission": admission,
            "reconstructions_loaded": 0,
            "pending_central_proofs": [p["proof_id"] for p in CENTRAL_PROOFS],
            "validation_errors": [admission["reason"]],
        }
    target_dir = reconstructions_dir or (
        root / common.DIDACTIC_EXCELLENCE_REL / "mathematical_reconstruction"
    )
    candidate_sha = common.git_rev_parse(root, "HEAD")
    chapter_scan = scan_theorems_and_proofs(root)

    records: list[dict[str, Any]] = []
    validation_errors: list[str] = []
    record_digests: dict[str, str] = {}
    if not candidate_sha:
        validation_errors.append("Cannot resolve candidate HEAD commit")
    if target_dir.is_dir():
        candidate_sources = (
            w02_leitbeispiel_continuity.candidate_source_digests(
                root, candidate_sha, [ch["source_path"] for ch in chapter_scan]
            )
            if candidate_sha else {}
        )
        for jpath in sorted(target_dir.glob("*.json")):
            try:
                raw = jpath.read_bytes()
                payload = json.loads(common.assert_ascii_bytes(raw, str(jpath)))
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                validation_errors.append(f"{jpath}: {exc}")
                continue
            errs = validate_reconstruction_record(payload, source=jpath.name)
            if not errs:
                errs = _check_reconstruction_binding(
                    payload, candidate_sha, chapter_scan, candidate_sources, jpath.name
                )
            validation_errors.extend(errs)
            if not errs:
                records.append(payload)
                record_digests[jpath.name] = hashlib.sha256(raw).hexdigest()

    boost_ledger = build_boost_ledger(records)
    reconstructed: dict[str, set[str]] = {}
    unresolved: set[str] = set()
    for record in records:
        proof_id = record["proof_id"]
        if record["status"] == "reconstructed_pass":
            reconstructed.setdefault(proof_id, set()).update(
                cid.strip() for cid in record["chapter_id"].split(",")
            )
        else:
            unresolved.add(proof_id)
    pending_central = [
        p["proof_id"] for p in CENTRAL_PROOFS
        if p["proof_id"] in unresolved
        or not set(p["chapters"]) <= reconstructed.get(p["proof_id"], set())
    ]

    status = "pass" if (not validation_errors and not pending_central) else (
        "fail" if validation_errors else "pending_reconstruction"
    )
    return {
        "workflow": "W03",
        "name": "Mathematical Reconstruction & /boost Escalation",
        "status": status,
        "dry_run": dry_run,
        "admission": admission,
        "candidate_sha": candidate_sha,
        "reconstruction_sha256": record_digests,
        "central_proofs": list(CENTRAL_PROOFS),
        "boost_mandatory_topics": list(BOOST_MANDATORY_TOPICS),
        "chapter_theorem_summary": {
            "chapters_scanned": len(chapter_scan),
            "total_satzboxes": sum(c["theorem_count"] for c in chapter_scan),
            "total_proof_envs": sum(c["proof_count"] for c in chapter_scan),
        },
        "reconstructions_loaded": len(records),
        "pending_central_proofs": pending_central,
        "boost_escalation_ledger": boost_ledger,
        "validation_errors": validation_errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--reconstructions-dir", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    report = run_w03(
        root=args.root.resolve(),
        reconstructions_dir=(
            args.reconstructions_dir.resolve() if args.reconstructions_dir else None
        ),
        dry_run=args.dry_run,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
