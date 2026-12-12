"""W09: Incremental Main Delta-Review Orchestrator (Impact, Dispatch, W07, G-DID, Resume)."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import uuid
from collections import deque
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import (  # noqa: E402
    common,
    resource_controller,
    run_didactic_gates,
    w01_full_chapter_audit,
    w02_leitbeispiel_continuity,
    w04_algorithm_reconstruction,
    w05_figure_audit,
    w06_laboratory_audit,
    w07_review_fix_reverify,
    w08_pdf_page_audit,
)

SHARED_GLOBAL_TEX: frozenset[str] = frozenset(
    {
        "book/canonical/preamble.tex",
        "book/masters/gesamtausgabe.tex",
    }
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_didactic_graph(root: Path) -> dict[str, Any]:
    graph_path = root / common.GRAND_REVISION_REL / "didactic_graph.json"
    if not graph_path.is_file():
        return {"chapters": []}
    return common.read_json_ascii(graph_path)


def _load_figure_registry(root: Path) -> list[dict[str, str]]:
    reg_path = root / "book" / "figures" / "figure_registry.csv"
    if not reg_path.is_file():
        return []
    with reg_path.open("r", encoding="ascii", newline="") as handle:
        return list(csv.DictReader(handle))


def _default_runs_dir(state_dir: Path) -> Path:
    return state_dir / "runs"


def load_last_reviewed_revision(state_dir: Path) -> dict[str, Any] | None:
    marker = _default_runs_dir(state_dir) / "w09_last_reviewed.json"
    if not marker.is_file():
        return None
    try:
        data = common.read_json_ascii(marker)
        if isinstance(data, dict) and common.is_nonempty_str(data.get("last_reviewed_revision")):
            return data
    except (OSError, ValueError, json.JSONDecodeError):
        return None
    return None


def resolve_default_base_ref(root: Path, state_dir: Path) -> str:
    last_rev = load_last_reviewed_revision(state_dir)
    if last_rev is not None:
        rev = str(last_rev["last_reviewed_revision"])
        if common.git_rev_parse(root, rev):
            return rev
    progress_path = state_dir / "progress.json"
    if progress_path.is_file():
        try:
            pdata = common.read_json_ascii(progress_path)
            if isinstance(pdata, dict) and common.is_nonempty_str(pdata.get("baseline_commit")):
                bsha = str(pdata["baseline_commit"])
                if common.git_rev_parse(root, bsha):
                    return bsha
        except (OSError, ValueError, json.JSONDecodeError):
            pass
    return "HEAD~1"


def compute_dedup_key(
    repo_root: Path,
    head_sha: str,
    review_config: dict[str, Any],
) -> str:
    canonical_cfg = json.dumps(review_config, sort_keys=True, ensure_ascii=True)
    raw = f"{repo_root.resolve().as_posix()}|{head_sha}|{canonical_cfg}"
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


def _find_cached_completed_run(runs_dir: Path, dedup_key: str) -> dict[str, Any] | None:
    if not runs_dir.is_dir():
        return None
    for cp_path in sorted(runs_dir.glob("*/checkpoint.json")):
        try:
            data = common.read_json_ascii(cp_path)
        except (OSError, ValueError, json.JSONDecodeError):
            continue
        if (
            isinstance(data, dict)
            and data.get("dedup_key") == dedup_key
            and data.get("review_status") == "completed"
            and data.get("substantive_evidence_verified") is True
        ):
            return data
    return None


def _band_for_path(path: str) -> str | None:
    if path.startswith("book/canonical/band1/") or "band1" in Path(path).name:
        return "I"
    if path.startswith("book/canonical/band2/") or "band2" in Path(path).name:
        return "II"
    if path.startswith("book/canonical/band3/") or "band3" in Path(path).name:
        return "III"
    return None


def analyze_delta_impact(
    *,
    root: Path,
    base_sha: str,
    head_sha: str,
    findings_path: Path | None = None,
    state_dir: Path | None = None,
) -> dict[str, Any]:
    """Compute transitive dependency impact across chapters, macros, figures, solvers, labs, and findings."""
    sdir = state_dir or (root / common.DIDACTIC_EXCELLENCE_REL)
    changed_entries = common.git_diff_name_status(
        root, base_sha, head_sha, detect_renames=True
    )

    all_touched_paths: set[str] = set()
    deleted_files: list[str] = []
    renamed_files: list[dict[str, str]] = []
    for entry in changed_entries:
        st = entry.get("status", "")
        p = entry.get("path", "")
        if p:
            all_touched_paths.add(p)
        if st == "D" and p:
            deleted_files.append(p)
        if st.startswith(("R", "C")):
            old_p = entry.get("old_path", "")
            if old_p:
                all_touched_paths.add(old_p)
            if st.startswith("R") and old_p and p:
                renamed_files.append({"old_path": old_p, "new_path": p, "status": st})

    graph = _load_didactic_graph(root)
    chapters = [ch for ch in graph.get("chapters", []) if isinstance(ch, dict)]
    by_cid = {str(ch["chapter_id"]): ch for ch in chapters if "chapter_id" in ch}
    by_file = {
        str(ch["canonical_file"]): str(ch["chapter_id"])
        for ch in chapters
        if "canonical_file" in ch and "chapter_id" in ch
    }
    fig_rows = _load_figure_registry(root)

    directly_impacted_chapters: set[str] = set()
    immediate_downstream: set[str] = set()
    transitive_downstream: set[str] = set()
    impacted_figures: set[str] = set()
    impacted_solvers: set[str] = set()
    impacted_labs: set[str] = set()
    impacted_mini_experiments: set[str] = set()
    mini_experiments_changed = False
    shared_lab_inputs_changed = False
    impacted_appendices: set[str] = set()
    macro_or_frontmatter_changes: list[str] = []
    unmapped_changes: list[str] = []
    global_macro_change = False
    band_macro_changes: set[str] = set()

    for path in sorted(all_touched_paths):
        mapped = False
        if path in by_file:
            directly_impacted_chapters.add(by_file[path])
            mapped = True
        elif path.startswith("book/canonical/band") and path.endswith("00_frontmatter.tex"):
            macro_or_frontmatter_changes.append(path)
            band = _band_for_path(path)
            if band:
                band_macro_changes.add(band)
            mapped = True
        elif (
            path in SHARED_GLOBAL_TEX
            or path.startswith("book/canonical/notation")
            or path.startswith("book/canonical/bib_")
        ):
            macro_or_frontmatter_changes.append(path)
            global_macro_change = True
            mapped = True
        elif path.startswith("book/masters/"):
            macro_or_frontmatter_changes.append(path)
            band = _band_for_path(path)
            if band:
                band_macro_changes.add(band)
            else:
                global_macro_change = True
            mapped = True

        if path.startswith("book/canonical/appendices/"):
            impacted_appendices.add(path)
            band = _band_for_path(path)
            if band:
                for cid, ch in by_cid.items():
                    if ch.get("band") == band:
                        immediate_downstream.add(cid)
            mapped = True

        if path.startswith("book/figures/"):
            mapped = True
            if path == "book/figures/style.py":
                global_macro_change = True
                for row in fig_rows:
                    if row.get("figure_id"):
                        impacted_figures.add(row["figure_id"])
            for row in fig_rows:
                fid = row.get("figure_id", "")
                gen = row.get("generator_script", "")
                if fid and (fid in path or gen == path):
                    impacted_figures.add(fid)
                    if row.get("chapter"):
                        directly_impacted_chapters.add(row["chapter"])

        if path.startswith(("argesim_benchmarks/solvers/", "argesim_benchmarks/models/", "nsa_devs/")):
            impacted_solvers.add(path)
            stem = Path(path).stem.lower()
            for cid, ch in by_cid.items():
                bench_tokens = [str(b).lower() for b in ch.get("argesim_benchmarks", [])]
                if any(tok and tok in stem for tok in bench_tokens):
                    immediate_downstream.add(cid)
            mapped = True

        if path.startswith("labs/"):
            parts = Path(path).parts
            if len(parts) >= 2 and parts[1] == "_mini_experiments":
                mini_experiments_changed = True
                if len(parts) >= 4:
                    impacted_mini_experiments.add("/".join(parts[:3]))
            elif len(parts) >= 3 and not parts[1].startswith("_"):
                lab_id = f"labs/{parts[1]}"
                impacted_labs.add(lab_id)
                for cid, ch in by_cid.items():
                    if lab_id in ch.get("linked_labs", []):
                        immediate_downstream.add(cid)
            else:
                shared_lab_inputs_changed = True
            mapped = True

        if path.startswith("docs/quality/"):
            mapped = True

        if not mapped:
            unmapped_changes.append(path)

    # Global or band-level frontmatter/macro fan-out
    if global_macro_change:
        for cid in by_cid:
            immediate_downstream.add(cid)
    elif band_macro_changes:
        for cid, ch in by_cid.items():
            if ch.get("band") in band_macro_changes:
                immediate_downstream.add(cid)

    # Figure input_data_paths propagation
    for row in fig_rows:
        inputs = [p.strip() for p in row.get("input_data_paths", "").split(";") if p.strip()]
        if any(inp in all_touched_paths for inp in inputs):
            if row.get("figure_id"):
                impacted_figures.add(row["figure_id"])
            if row.get("chapter"):
                directly_impacted_chapters.add(row["chapter"])

    # Inline TeX drawings have no standalone asset in the CSV figure registry.
    w05_registry = root / common.DIDACTIC_EXCELLENCE_REL / "figure_audit/figure_registry_v11.json"
    if w05_registry.is_file():
        for row in common.read_json_ascii(w05_registry)["figures"]:
            if row.get("source_kind") == "inline_tex" and row["source_code"] in all_touched_paths:
                impacted_figures.add(row["figure_id"])

    # Transitive BFS across didactic_graph unlocks edges
    traversed_edges: list[dict[str, str]] = []
    seed_chapters: set[str] = set(directly_impacted_chapters) | set(immediate_downstream)
    queue: deque[str] = deque(sorted(seed_chapters))
    visited: set[str] = set(seed_chapters)
    while queue:
        cid = queue.popleft()
        ch = by_cid.get(cid, {})
        for lab in ch.get("linked_labs", []):
            impacted_labs.add(str(lab))
        for nxt in ch.get("unlocks", []):
            nxt_str = str(nxt)
            traversed_edges.append({"from": cid, "to": nxt_str})
            if cid in directly_impacted_chapters and nxt_str not in directly_impacted_chapters:
                immediate_downstream.add(nxt_str)
            if nxt_str not in visited:
                visited.add(nxt_str)
                if (
                    nxt_str not in directly_impacted_chapters
                    and nxt_str not in immediate_downstream
                ):
                    transitive_downstream.add(nxt_str)
                queue.append(nxt_str)

    transitive_downstream -= immediate_downstream
    all_downstream = sorted(immediate_downstream | transitive_downstream)
    all_impacted_chapters = sorted(directly_impacted_chapters | set(all_downstream))

    # Regression check against previously verified findings
    regression_candidates: list[str] = []
    fdb_path = findings_path or (sdir / "findings" / "findings_db_v11.json")
    if fdb_path.is_file():
        try:
            payload = common.read_json_ascii(fdb_path)
            for item in payload.get("findings", []):
                if not isinstance(item, dict):
                    continue
                if item.get("status") != "verified":
                    continue
                src_p = str(item.get("source_path", ""))
                ch_id = str(item.get("chapter_id", ""))
                if (
                    src_p in all_touched_paths
                    or ch_id in set(all_impacted_chapters)
                    or global_macro_change
                ):
                    regression_candidates.append(str(item.get("finding_id")))
        except (OSError, ValueError, json.JSONDecodeError):
            pass

    conservative_fallback = bool(unmapped_changes or global_macro_change)

    applicable_workflows: list[str] = []
    if all_impacted_chapters or macro_or_frontmatter_changes or impacted_appendices or conservative_fallback:
        applicable_workflows.append("W01")
    if all_impacted_chapters or macro_or_frontmatter_changes or impacted_appendices:
        applicable_workflows.append("W02")
    if directly_impacted_chapters or impacted_solvers:
        applicable_workflows.append("W04")
    if impacted_figures or any(p.startswith("book/figures/") for p in all_touched_paths):
        applicable_workflows.append("W05")
    if impacted_labs or any(p.startswith("labs/") for p in all_touched_paths):
        applicable_workflows.append("W06")
    if regression_candidates:
        applicable_workflows.append("W07")
    if all_impacted_chapters or impacted_figures or macro_or_frontmatter_changes or impacted_appendices:
        applicable_workflows.append("W08")
    if not applicable_workflows and changed_entries:
        applicable_workflows.append("W01")

    applicable_roles: list[str] = []
    if directly_impacted_chapters or macro_or_frontmatter_changes or impacted_appendices:
        applicable_roles.extend(["reviewer_a_math", "reviewer_b_didactic", "reviewer_k_editorial"])
    if impacted_solvers or directly_impacted_chapters:
        applicable_roles.append("reviewer_c_numerical")
    if impacted_figures:
        applicable_roles.append("reviewer_g_visual")
    if all_impacted_chapters or macro_or_frontmatter_changes:
        applicable_roles.append("reviewer_i_leitbeispiel")
    if "W06" in applicable_workflows or conservative_fallback:
        applicable_roles.append("reviewer_l_repro")
    if unmapped_changes:
        applicable_roles.append("reviewer_f_architecture")
    applicable_roles = sorted(set(applicable_roles))

    applicable_gates: list[str] = []
    if "W01" in applicable_workflows:
        applicable_gates.extend(["G-DID-01", "G-DID-07"])
    if "W02" in applicable_workflows:
        applicable_gates.append("G-DID-04")
    if "W04" in applicable_workflows:
        applicable_gates.append("G-DID-03")
    if "W05" in applicable_workflows:
        applicable_gates.append("G-DID-05")
    if "W06" in applicable_workflows:
        applicable_gates.append("G-DID-06")
    if "W08" in applicable_workflows:
        applicable_gates.append("G-DID-08")
    applicable_gates = sorted(set(applicable_gates))

    return {
        "changed_files_count": len(changed_entries),
        "changed_files": changed_entries,
        "deleted_files": sorted(deleted_files),
        "renamed_files": renamed_files,
        "impact": {
            "directly_impacted_chapters": sorted(directly_impacted_chapters),
            "downstream_unlocked_chapters": all_downstream,
            "transitive_downstream_chapters": sorted(transitive_downstream),
            "dependency_edges_traversed": traversed_edges,
            "macro_or_frontmatter_changes": sorted(macro_or_frontmatter_changes),
            "global_macro_change": global_macro_change,
            "band_macro_changes": sorted(band_macro_changes),
            "impacted_appendices": sorted(impacted_appendices),
            "impacted_figures": sorted(impacted_figures),
            "impacted_solvers": sorted(impacted_solvers),
            "impacted_labs": sorted(impacted_labs),
            "impacted_mini_experiments": sorted(impacted_mini_experiments),
            "mini_experiments_changed": mini_experiments_changed,
            "shared_lab_inputs_changed": shared_lab_inputs_changed,
            "unmapped_changes": sorted(unmapped_changes),
            "conservative_fallback_triggered": conservative_fallback,
        },
        "verified_findings_requiring_regression_recheck": sorted(regression_candidates),
        "applicable_workflows": applicable_workflows,
        "applicable_roles": applicable_roles,
        "applicable_gates": applicable_gates,
    }


def _default_specialist_executor(
    *,
    role: str,
    prompt: str,
    root: Path,
    tmpdir: Path,
    model: str | None,
    effort: str | None,
    dry_run: bool,
    controller: resource_controller.AdmissionController | None,
) -> dict[str, Any]:
    return common.dispatch_agy_review(
        role,
        prompt,
        cwd=root,
        model=model,
        effort=effort,
        read_only=True,
        allow_read_file=True,
        print_timeout="180s",
        tmpdir=tmpdir,
        dry_run=dry_run,
        timeout_s=210,
        controller=controller,
    )


def _save_run_checkpoint(run_dir: Path, payload: dict[str, Any]) -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)
    cp = run_dir / "checkpoint.json"
    common.write_json_ascii(cp, payload)
    return cp


def _build_specialist_prompt(
    *,
    role: str,
    base_sha: str,
    head_sha: str,
    impact_bundle: dict[str, Any],
) -> str:
    impact = impact_bundle["impact"]
    changed_list = [e["path"] for e in impact_bundle["changed_files"][:25]]
    return (
        f"Execute a bounded independent read-only W09 delta review as {role} for git range "
        f"{base_sha[:12]}..{head_sha[:12]}.\n"
        f"Changed files ({impact_bundle['changed_files_count']}): {changed_list}.\n"
        f"Directly impacted chapters: {impact['directly_impacted_chapters']}.\n"
        f"Downstream unlocked chapters: {impact['downstream_unlocked_chapters']}.\n"
        f"Macro/frontmatter changes: {impact['macro_or_frontmatter_changes']}.\n"
        f"Regression finding IDs to recheck: "
        f"{impact_bundle['verified_findings_requiring_regression_recheck']}.\n"
        "Do NOT create plan artifacts, write files, or ask user questions. "
        "Use read_file with bounded StartLine/EndLine ranges to inspect 2-3 key changed canonical "
        "files directly (focusing on the highest-risk chapters/findings for your specialist role). "
        "Cite exact file paths, line numbers, equations, and parameters you verified, and immediately "
        "output a concise pure-ASCII structured verdict (PASS or FINDING) with concrete evidence."
    )


def _run_w06_for_impact(root: Path, impact: dict[str, Any]) -> dict[str, Any]:
    # W06 always verifies the mini inventory separately from the standard filter.
    # Shared inputs may affect any lab; use the unfiltered structural audit then.
    names = set()
    if not impact["shared_lab_inputs_changed"]:
        for lab in impact["impacted_labs"]:
            parts = Path(lab).parts
            if len(parts) == 2 and parts[0] == "labs" and not parts[1].startswith("_"):
                names.add(parts[1])
    return w06_laboratory_audit.run_w06(
        root=root,
        labs_filter=sorted(names) or None,
        require_mini_experiments=impact["mini_experiments_changed"],
        dry_run=True,
    )


def run_w09(
    *,
    root: Path = REPO_ROOT,
    base_ref: str | None = None,
    head_ref: str | None = None,
    findings_path: Path | None = None,
    state_dir: Path | None = None,
    runs_dir: Path | None = None,
    run_id: str | None = None,
    resume_run_id: str | None = None,
    roles_filter: list[str] | None = None,
    workflows_filter: list[str] | None = None,
    execute_reviews: bool = False,
    evaluate_gates: bool = False,
    update_last_reviewed: bool = False,
    force: bool = False,
    model: str | None = None,
    effort: str | None = None,
    tmpdir: Path | str | None = None,
    dry_run: bool = False,
    controller: resource_controller.AdmissionController | None = None,
    specialist_executor: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    sdir = state_dir or (root / common.DIDACTIC_EXCELLENCE_REL)
    rdir = runs_dir or _default_runs_dir(sdir)
    ctrl = controller or common.get_admission_controller()
    checkpoint: dict[str, Any] = {}
    if resume_run_id:
        cp_path = rdir / resume_run_id / "checkpoint.json"
        if not cp_path.is_file():
            return {
                "workflow": "W09",
                "name": "Incremental Commit-Diff Review",
                "status": "fail",
                "review_status": "invalid_checkpoint",
                "substantive_evidence_verified": False,
                "dry_run": dry_run,
                "run_id": resume_run_id,
                "errors": [f"Missing checkpoint for resume_run_id={resume_run_id!r}: {cp_path}"],
            }
        checkpoint = common.read_json_ascii(cp_path)
        if base_ref is None:
            base_ref = checkpoint.get("base_commit") or checkpoint.get("base_ref")
        if head_ref is None:
            head_ref = checkpoint.get("head_commit") or checkpoint.get("head_ref")
        if roles_filter is None and "roles_filter" in checkpoint:
            roles_filter = checkpoint["roles_filter"]
        if workflows_filter is None and "workflows_filter" in checkpoint:
            workflows_filter = checkpoint["workflows_filter"]
        if not evaluate_gates and "evaluate_gates" in checkpoint:
            evaluate_gates = bool(checkpoint["evaluate_gates"])

    eff_base_ref = base_ref or resolve_default_base_ref(root, sdir)
    eff_head_ref = head_ref or "HEAD"

    admission = common.check_admission("light", dry_run=dry_run, controller=ctrl)
    if not dry_run and not admission["admitted"]:
        return {
            "workflow": "W09",
            "name": "Incremental Commit-Diff Review",
            "status": "resource_deferred",
            "review_status": "resource_deferred",
            "substantive_evidence_verified": False,
            "dry_run": dry_run,
            "admission": admission,
            "base_ref": eff_base_ref,
            "head_ref": eff_head_ref,
        }

    base_sha = common.git_rev_parse(root, eff_base_ref)
    head_sha = common.git_rev_parse(root, eff_head_ref)
    if not base_sha or not head_sha:
        return {
            "workflow": "W09",
            "name": "Incremental Commit-Diff Review",
            "status": "fail",
            "review_status": "invalid_baseline",
            "substantive_evidence_verified": False,
            "dry_run": dry_run,
            "admission": admission,
            "base_ref": eff_base_ref,
            "head_ref": eff_head_ref,
            "base_commit": base_sha,
            "head_commit": head_sha,
            "errors": [
                f"Invalid git revision reference: base={eff_base_ref!r} ({base_sha}), "
                f"head={eff_head_ref!r} ({head_sha})"
            ],
        }

    if not common.git_is_ancestor(root, base_sha, head_sha):
        return {
            "workflow": "W09",
            "name": "Incremental Commit-Diff Review",
            "status": "fail",
            "review_status": "invalid_baseline",
            "substantive_evidence_verified": False,
            "dry_run": dry_run,
            "admission": admission,
            "base_ref": eff_base_ref,
            "head_ref": eff_head_ref,
            "base_commit": base_sha,
            "head_commit": head_sha,
            "errors": [
                f"Base commit {base_sha} ({eff_base_ref}) is NOT an ancestor of "
                f"head commit {head_sha} ({eff_head_ref})"
            ],
        }

    impact_bundle = analyze_delta_impact(
        root=root,
        base_sha=base_sha,
        head_sha=head_sha,
        findings_path=findings_path,
        state_dir=sdir,
    )

    selected_roles = (
        sorted(set(roles_filter))
        if roles_filter is not None
        else list(impact_bundle["applicable_roles"])
    )
    selected_workflows = (
        list(workflows_filter)
        if workflows_filter is not None
        else list(impact_bundle["applicable_workflows"])
    )
    review_config = {
        "base_commit": base_sha,
        "head_commit": head_sha,
        "roles": selected_roles,
        "workflows": selected_workflows,
        "evaluate_gates": bool(evaluate_gates),
    }
    dedup_key = compute_dedup_key(root, head_sha, review_config)

    # Impact-only / dry-run mode NEVER reports review_status == "completed".
    if not execute_reviews or dry_run:
        return {
            "workflow": "W09",
            "name": "Incremental Commit-Diff Review",
            "status": "pass",
            "review_status": "impact_analyzed_review_pending",
            "substantive_evidence_verified": False,
            "dry_run": dry_run,
            "execute_reviews": execute_reviews,
            "dedup_key": dedup_key,
            "admission": admission,
            "base_ref": eff_base_ref,
            "head_ref": eff_head_ref,
            "base_commit": base_sha,
            "head_commit": head_sha,
            **impact_bundle,
        }

    # Check idempotent deduplication unless --force or explicit --resume-run
    if not force and not resume_run_id:
        cached = _find_cached_completed_run(rdir, dedup_key)
        if cached is not None:
            return {
                "workflow": "W09",
                "name": "Incremental Commit-Diff Review",
                "status": "pass",
                "review_status": "completed",
                "deduplicated_rerun": True,
                "cached_from_run_id": cached.get("run_id"),
                "substantive_evidence_verified": True,
                "dry_run": False,
                "execute_reviews": True,
                "dedup_key": dedup_key,
                "admission": admission,
                "base_ref": eff_base_ref,
                "head_ref": eff_head_ref,
                "base_commit": base_sha,
                "head_commit": head_sha,
                **impact_bundle,
                "workflow_results": cached.get("workflow_results", {}),
                "specialist_reviews": cached.get("specialist_reviews", {}),
                "w07_routing": cached.get("w07_routing"),
                "gate_results": cached.get("gate_results", {}),
            }

    eff_run_id = resume_run_id or run_id or f"w09_{head_sha[:8]}_{uuid.uuid4().hex[:8]}"
    run_dir = rdir / eff_run_id
    cp_path = run_dir / "checkpoint.json"

    controlled_tmp = resource_controller.resolve_disk_tmpdir(
        tmpdir or (resource_controller.default_tmpdir_root() / eff_run_id),
        create=True,
        ensure_disk_backed=True,
    )

    workflow_results: dict[str, Any] = dict(checkpoint.get("workflow_results", {}))
    specialist_reviews: dict[str, Any] = dict(checkpoint.get("specialist_reviews", {}))
    gate_results: dict[str, Any] = dict(checkpoint.get("gate_results", {}))
    collected_findings: list[dict[str, Any]] = list(checkpoint.get("collected_findings", []))
    coverage_records: list[dict[str, Any]] = list(checkpoint.get("coverage_records", []))
    errors: list[str] = []

    def _checkpoint_now(rstatus: str, subst_ok: bool) -> dict[str, Any]:
        state_payload = {
            "schema_version": "1.0",
            "workflow": "W09",
            "run_id": eff_run_id,
            "dedup_key": dedup_key,
            "updated_at_utc": _utc_now(),
            "base_ref": eff_base_ref,
            "head_ref": eff_head_ref,
            "base_commit": base_sha,
            "head_commit": head_sha,
            "roles_filter": list(roles_filter) if roles_filter is not None else None,
            "workflows_filter": list(workflows_filter) if workflows_filter is not None else None,
            "evaluate_gates": bool(evaluate_gates),
            "tmpdir": controlled_tmp.as_posix(),
            "review_status": rstatus,
            "substantive_evidence_verified": subst_ok,
            "workflow_results": workflow_results,
            "specialist_reviews": specialist_reviews,
            "gate_results": gate_results,
            "collected_findings": collected_findings,
            "coverage_records": coverage_records,
            "errors": errors,
        }
        _save_run_checkpoint(run_dir, state_payload)
        return state_payload

    # Step 1: Execute applicable deterministic workflows
    impacted_chaps = impact_bundle["impact"]["directly_impacted_chapters"]
    for wf in selected_workflows:
        if wf in workflow_results and workflow_results[wf].get("status") not in {
            "resource_deferred",
            "error",
        }:
            continue
        if wf == "W01":
            res = w01_full_chapter_audit.run_w01(
                root=root,
                chapter_filter=impacted_chaps or None,
                reviewed_commit=head_sha,
                dry_run=False,
            )
        elif wf == "W02":
            res = w02_leitbeispiel_continuity.run_w02(root=root, dry_run=False)
        elif wf == "W04":
            res = w04_algorithm_reconstruction.run_w04(
                root=root,
                chapter_ids=impacted_chaps or None,
                dry_run=False,
            )
        elif wf == "W05":
            res = w05_figure_audit.run_w05(root=root, dry_run=False)
        elif wf == "W06":
            res = _run_w06_for_impact(root, impact_bundle["impact"])
        elif wf == "W08":
            res = w08_pdf_page_audit.run_w08(root=root, dry_run=True)
        elif wf == "W07":
            continue
        else:
            continue

        workflow_results[wf] = res
        if res.get("status") == "resource_deferred":
            _checkpoint_now("resource_deferred", False)
            return {
                "workflow": "W09",
                "name": "Incremental Commit-Diff Review",
                "status": "resource_deferred",
                "review_status": "resource_deferred",
                "run_id": eff_run_id,
                "checkpoint_path": cp_path.as_posix(),
                "substantive_evidence_verified": False,
                "dry_run": False,
                "execute_reviews": True,
                "dedup_key": dedup_key,
                "admission": res.get("admission", admission),
                "base_ref": eff_base_ref,
                "head_ref": head_ref,
                "base_commit": base_sha,
                "head_commit": head_sha,
                **impact_bundle,
                "workflow_results": workflow_results,
            }

    # Step 2: Execute specialist reviewer contexts
    executor = specialist_executor or _default_specialist_executor
    for role in selected_roles:
        prev_rev = specialist_reviews.get(role)
        if isinstance(prev_rev, dict) and prev_rev.get("substantive_evidence_verified") is True:
            continue
        prompt = _build_specialist_prompt(
            role=role,
            base_sha=base_sha,
            head_sha=head_sha,
            impact_bundle=impact_bundle,
        )
        rev_out = executor(
            role=role,
            prompt=prompt,
            root=root,
            tmpdir=controlled_tmp,
            model=model,
            effort=effort,
            dry_run=False,
            controller=ctrl,
        )
        ev_ok, ev_reasons = common.verify_review_substantive_evidence(rev_out)
        rev_out["substantive_evidence_verified"] = ev_ok
        rev_out["evidence_verification_errors"] = ev_reasons
        specialist_reviews[role] = rev_out

        role_log_path = run_dir / f"specialist_{role}.json"
        common.write_json_ascii(role_log_path, rev_out)

        if rev_out.get("mode") == "resource_deferred":
            _checkpoint_now("resource_deferred", False)
            return {
                "workflow": "W09",
                "name": "Incremental Commit-Diff Review",
                "status": "resource_deferred",
                "review_status": "resource_deferred",
                "run_id": eff_run_id,
                "checkpoint_path": cp_path.as_posix(),
                "substantive_evidence_verified": False,
                "dry_run": False,
                "execute_reviews": True,
                "dedup_key": dedup_key,
                "admission": rev_out.get("admission", admission),
                "base_ref": eff_base_ref,
                "head_ref": eff_head_ref,
                "base_commit": base_sha,
                "head_commit": head_sha,
                **impact_bundle,
                "workflow_results": workflow_results,
                "specialist_reviews": specialist_reviews,
            }

        if not ev_ok:
            errors.append(f"Specialist {role} failed substantive evidence gate: {ev_reasons}")

        if isinstance(rev_out.get("findings"), list):
            for f in rev_out["findings"]:
                if isinstance(f, dict):
                    collected_findings.append(f)
        if isinstance(rev_out.get("coverage_records"), list):
            for c in rev_out["coverage_records"]:
                if isinstance(c, dict):
                    coverage_records.append(c)

    # Step 3: Route findings & regression checks through W07
    w07_routing: dict[str, Any]
    if collected_findings or impact_bundle["verified_findings_requiring_regression_recheck"]:
        fix_wps = w07_review_fix_reverify.build_fix_work_packages(
            collected_findings,
            worktree_base=controlled_tmp / "w07_worktrees",
        )
        disjoint_ok, conflicts = w07_review_fix_reverify.check_disjoint_file_ownership(fix_wps)
        if not disjoint_ok:
            errors.extend(conflicts)
        w07_routing = {
            "status": "pass" if disjoint_ok else "fail",
            "disjoint_ownership_ok": disjoint_ok,
            "fix_work_packages": fix_wps,
            "regression_recheck_ids": impact_bundle["verified_findings_requiring_regression_recheck"],
            "conflicts": conflicts,
        }
    else:
        w07_routing = {
            "status": "pass",
            "disjoint_ownership_ok": True,
            "fix_work_packages": [],
            "regression_recheck_ids": [],
            "conflicts": [],
        }

    # Step 4: Evaluate relevant G-DID gates if requested
    if evaluate_gates:
        for gid in impact_bundle["applicable_gates"]:
            if gid in gate_results and gate_results[gid].get("status") == "PASS":
                continue
            gate_results[gid] = run_didactic_gates.evaluate_gate(
                gid, root=root, state_dir=sdir, dry_run=False
            )
            if gate_results[gid]["status"] != "PASS":
                errors.append(f"Gate {gid} failed: {gate_results[gid].get('errors')}")

    # Step 5: Persist evidence & final verdict
    all_specialists_verified = bool(selected_roles) and all(
        specialist_reviews.get(r, {}).get("substantive_evidence_verified") is True
        for r in selected_roles
    )
    if not selected_roles:
        all_specialists_verified = len(workflow_results) > 0 and not errors

    wf_failures = [
        wf
        for wf, wres in workflow_results.items()
        if wres.get("status") in {"fail", "error"}
    ]
    if wf_failures:
        errors.append(f"Workflow failures: {wf_failures}")

    substantive_verified = all_specialists_verified and not errors
    review_status = "completed" if substantive_verified else "failed"

    if collected_findings:
        common.write_json_ascii(
            run_dir / "findings.json",
            {"schema_version": "1.0", "run_id": eff_run_id, "findings": collected_findings},
        )
    if coverage_records:
        common.write_json_ascii(
            run_dir / "coverage.json",
            {"schema_version": "1.0", "run_id": eff_run_id, "records": coverage_records},
        )

    final_cp = _checkpoint_now(review_status, substantive_verified)

    if review_status == "completed" and update_last_reviewed:
        marker_path = rdir / "w09_last_reviewed.json"
        common.write_json_ascii(
            marker_path,
            {
                "schema_version": "1.0",
                "last_reviewed_revision": head_sha,
                "base_commit": base_sha,
                "run_id": eff_run_id,
                "dedup_key": dedup_key,
                "updated_at_utc": _utc_now(),
                "substantive_evidence_verified": True,
            },
        )

    return {
        "workflow": "W09",
        "name": "Incremental Commit-Diff Review",
        "status": "pass" if review_status == "completed" else "fail",
        "review_status": review_status,
        "run_id": eff_run_id,
        "checkpoint_path": (run_dir / "checkpoint.json").as_posix(),
        "substantive_evidence_verified": substantive_verified,
        "dry_run": False,
        "execute_reviews": True,
        "dedup_key": dedup_key,
        "admission": admission,
        "base_ref": eff_base_ref,
        "head_ref": eff_head_ref,
        "base_commit": base_sha,
        "head_commit": head_sha,
        "tmpdir": controlled_tmp.as_posix(),
        **impact_bundle,
        "selected_roles": selected_roles,
        "selected_workflows": selected_workflows,
        "workflow_results": workflow_results,
        "specialist_reviews": specialist_reviews,
        "w07_routing": w07_routing,
        "gate_results": gate_results,
        "errors": final_cp["errors"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--base",
        default=None,
        help="Base git ref/SHA (defaults to durable last_reviewed_revision or baseline_commit)",
    )
    parser.add_argument(
        "--head",
        default=None,
        help="Head git ref/SHA (default: HEAD, or checkpoint head on --resume-run)",
    )
    parser.add_argument("--findings", type=Path, default=None)
    parser.add_argument("--state-dir", type=Path, default=None)
    parser.add_argument("--runs-dir", type=Path, default=None)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--resume-run", default=None, help="Resume an interrupted W09 run_id")
    parser.add_argument(
        "--role",
        nargs="*",
        default=None,
        help="Optional subset of specialist reviewer agents",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute workflows & fresh specialist reviewer contexts (otherwise impact analysis only)",
    )
    parser.add_argument(
        "--evaluate-gates",
        action="store_true",
        help="Evaluate applicable G-DID gates during --execute",
    )
    parser.add_argument(
        "--update-last-reviewed",
        action="store_true",
        help="Persist head SHA to w09_last_reviewed.json ONLY when review_status=='completed'",
    )
    parser.add_argument("--force", action="store_true", help="Bypass dedup cache")
    parser.add_argument("--model", default=None)
    parser.add_argument("--effort", default=None)
    parser.add_argument("--tmpdir", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    report = run_w09(
        root=args.root.resolve(),
        base_ref=args.base,
        head_ref=args.head,
        findings_path=args.findings.resolve() if args.findings else None,
        state_dir=args.state_dir.resolve() if args.state_dir else None,
        runs_dir=args.runs_dir.resolve() if args.runs_dir else None,
        run_id=args.run_id,
        resume_run_id=args.resume_run,
        roles_filter=list(args.role) if args.role else None,
        execute_reviews=args.execute,
        evaluate_gates=args.evaluate_gates,
        update_last_reviewed=args.update_last_reviewed,
        force=args.force,
        model=args.model,
        effort=args.effort,
        tmpdir=args.tmpdir.resolve() if args.tmpdir else None,
        dry_run=args.dry_run,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    if report.get("status") == "resource_deferred":
        return 75
    return 0 if report.get("status") == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
