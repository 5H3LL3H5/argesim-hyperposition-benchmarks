"""Unified Native Workflow & Specialist Reviewer Dispatcher for W01-W10 and G-DID-01..08."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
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
    w03_mathematical_reconstruction,
    w04_algorithm_reconstruction,
    w05_figure_audit,
    w06_laboratory_audit,
    w07_review_fix_reverify,
    w08_pdf_page_audit,
    w09_main_delta_review,
    w10_final_release_acceptance,
)

SUPPORTED_WORKFLOWS: tuple[str, ...] = (
    "W01",
    "W02",
    "W03",
    "W04",
    "W05",
    "W06",
    "W07",
    "W08",
    "W09",
    "W10",
    "G-DID",
)

SUPPORTED_ROLES: tuple[str, ...] = (
    *common.SPECIALIST_REVIEWER_AGENTS,
    *common.ADVERSARIAL_AGENTS,
)

REVIEW_MODES: tuple[str, ...] = (
    "dry_run",
    "local_deterministic",
    "agy_headless",
    "hybrid",
)

ROLE_TO_W01_LABEL: dict[str, str] = {
    "reviewer_a_math": "Reviewer A",
    "reviewer_b_didactic": "Reviewer B",
    "reviewer_c_numerical": "Reviewer C",
    "reviewer_d_performance": "Reviewer D",
    "reviewer_e_science": "Reviewer E",
    "reviewer_f_architecture": "Reviewer F",
    "reviewer_g_visual": "Reviewer G",
    "reviewer_h_student": "Reviewer H",
    "reviewer_i_leitbeispiel": "Reviewer I",
    "reviewer_j_literature": "Reviewer J",
    "reviewer_k_editorial": "Reviewer K",
    "reviewer_l_repro": "Reviewer L",
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def _scoped_admission_controller(
    controller: resource_controller.AdmissionController | None,
) -> Iterator[None]:
    if controller is None:
        yield
        return
    prev_default = getattr(common, "_DEFAULT_CONTROLLER", None)
    common.reset_admission_controller(controller)
    try:
        yield
    finally:
        common.reset_admission_controller(prev_default)


def _resolve_chapter_paths(root: Path, chapters: list[str] | None) -> list[str]:
    if not chapters:
        return []
    wanted = set(chapters)
    return [
        ch["source_path"]
        for ch in common.discover_canonical_chapters(root)
        if ch["chapter_id"] in wanted
    ]


def _default_specialist_prompt(
    *,
    workflow: str,
    role: str,
    chapters: list[str] | None,
    chapter_paths: list[str] | None,
    head_sha: str,
    blind_bundle_dir: Path | None = None,
    blind_bundle_dirs: list[Path] | None = None,
) -> str:
    chap_str = ", ".join(chapters) if chapters else "relevant canonical chapters"
    path_hint = (
        f" Exact file path(s): {', '.join(chapter_paths)}."
        if chapter_paths
        else ""
    )
    bundle_dirs = list(blind_bundle_dirs or ([] if blind_bundle_dir is None else [blind_bundle_dir]))
    if workflow == "W04" and bundle_dirs:
        bundle_list = ", ".join(p.as_posix() for p in bundle_dirs)
        return (
            f"Execute blind W04 algorithm reconstruction review as {role} at commit {head_sha[:12]}.\n"
            "Do NOT create plan artifacts, write files, or ask user questions.\n"
            f"Read ONLY files under {bundle_list} (algorithm_spec.md and prerequisites.md). "
            "Do NOT read or reference repository solvers or implementation files. "
            "Identify any missing algorithmic details, parameters, boundary cases, or equations needed "
            "for independent implementation, and return concrete pure-ASCII findings or PASS with evidence."
        )
    if workflow == "W03":
        return (
            f"Execute W03 mathematical proof reconstruction as {role} for {chap_str} at commit {head_sha[:12]}.{path_hint}\n"
            "Use read_file on the canonical chapter source(s), independently check key hypotheses, "
            "derivation steps, and edge cases, cite exact file paths and line numbers, and return a "
            "concise pure-ASCII verdict with concrete proof verification evidence."
        )
    return (
        f"Execute {workflow} independent read-only bounded review as {role} for {chap_str} at commit {head_sha[:12]}.{path_hint}\n"
        "Do NOT create plan artifacts, write files, or ask user questions. "
        "Use read_file to inspect the key mathematical/didactic sections of the canonical file(s) "
        "(e.g. StartLine/EndLine ranges for definitions, proofs, worked examples, and summary), "
        "then immediately output a concise pure-ASCII verdict (PASS or FINDING) citing exact file "
        "paths, line numbers, equations, and verification evidence."
    )


def dispatch_workflow(
    *,
    workflow: str | None = None,
    root: Path = REPO_ROOT,
    state_dir: Path | None = None,
    runs_dir: Path | None = None,
    chapters: list[str] | None = None,
    roles: list[str] | None = None,
    base_ref: str | None = None,
    head_ref: str = "HEAD",
    gate: str = "all",
    pdf_dir: Path | None = None,
    w08_matrix_path: Path | None = None,
    render_root: Path | None = None,
    resume_run_id: str | None = None,
    review_mode: str = "dry_run",
    execute: bool = False,
    persist_run: bool = False,
    model: str | None = None,
    effort: str | None = None,
    print_timeout: str = "180s",
    tmpdir: Path | str | None = None,
    controller: resource_controller.AdmissionController | None = None,
    specialist_executor: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    sdir = state_dir or (root / common.DIDACTIC_EXCELLENCE_REL)
    rdir = runs_dir or (sdir / "runs")
    ctrl = controller or common.get_admission_controller()

    if resume_run_id:
        cp_path = rdir / resume_run_id / "checkpoint.json"
        if not cp_path.is_file():
            return {
                "status": "fail",
                "errors": [f"Cannot resume run {resume_run_id!r}: missing {cp_path}"],
            }
        prev_cp = common.read_json_ascii(cp_path)
        workflow = workflow or prev_cp.get("workflow")
        chapters = chapters if chapters is not None else prev_cp.get("chapters")
        if roles is None:
            roles = prev_cp["roles"] if "roles" in prev_cp else prev_cp.get("roles_filter")
        base_ref = base_ref or prev_cp.get("base_commit") or prev_cp.get("base_ref")
        head_ref = prev_cp.get("head_commit") or prev_cp.get("head_ref") or head_ref
        gate = prev_cp.get("gate") or gate
        if review_mode == "dry_run" and prev_cp.get("review_mode"):
            review_mode = str(prev_cp["review_mode"])
    else:
        prev_cp = {}

    if workflow not in SUPPORTED_WORKFLOWS:
        return {
            "status": "fail",
            "errors": [
                f"Unsupported or missing workflow {workflow!r}; expected one of {SUPPORTED_WORKFLOWS}"
            ],
        }
    if review_mode not in REVIEW_MODES:
        return {
            "status": "fail",
            "errors": [f"Unsupported review_mode {review_mode!r}; expected one of {REVIEW_MODES}"],
        }
    if roles:
        invalid_roles = [r for r in roles if r not in SUPPORTED_ROLES]
        if invalid_roles:
            return {
                "status": "fail",
                "errors": [
                    f"Unsupported role(s) {invalid_roles}; expected subset of {SUPPORTED_ROLES}"
                ],
            }

    eff_dry_run = (not execute) or (review_mode == "dry_run")
    task_kind = "heavy" if workflow == "W08" and not eff_dry_run else "light"
    admission = common.check_admission(task_kind, dry_run=eff_dry_run, controller=ctrl)

    head_sha = common.git_rev_parse(root, head_ref) or ("0" * 40)
    eff_run_id = resume_run_id or f"{workflow.lower().replace('-', '_')}_{head_sha[:8]}_{uuid.uuid4().hex[:8]}"
    run_dir = rdir / eff_run_id

    try:
        controlled_tmp = resource_controller.resolve_disk_tmpdir(
            tmpdir or (resource_controller.default_tmpdir_root() / eff_run_id),
            create=True,
            ensure_disk_backed=True,
        )
    except resource_controller.AdmissionDeniedError as exc:
        return {
            "workflow": workflow,
            "run_id": eff_run_id,
            "status": "resource_deferred",
            "errors": [str(exc)],
        }

    def _write_checkpoint(payload: dict[str, Any]) -> str | None:
        if not eff_dry_run or persist_run or resume_run_id:
            run_dir.mkdir(parents=True, exist_ok=True)
            cp = run_dir / "checkpoint.json"
            common.write_json_ascii(cp, payload)
            return cp.as_posix()
        return None

    if not eff_dry_run and not admission["admitted"]:
        cp_saved = _write_checkpoint(
            {
                "schema_version": "1.0",
                "run_id": eff_run_id,
                "workflow": workflow,
                "status": "resource_deferred",
                "resumable": True,
                "updated_at_utc": _utc_now(),
                "git_commit": head_sha,
                "chapters": chapters,
                "roles": roles,
                "base_ref": base_ref,
                "head_ref": head_ref,
                "gate": gate,
                "review_mode": review_mode,
                "tmpdir": controlled_tmp.as_posix(),
                "admission": admission,
            }
        )
        return {
            "schema_version": "1.0",
            "workflow": workflow,
            "run_id": eff_run_id,
            "status": "resource_deferred",
            "resumable": True,
            "substantive_evidence_verified": False,
            "checkpoint_path": cp_saved,
            "git_commit": head_sha,
            "tmpdir": controlled_tmp.as_posix(),
            "admission": admission,
            "errors": [admission["reason"]],
        }

    # Route deterministic workflow execution (scope explicit controller for inner workflows)
    workflow_report: dict[str, Any]
    w01_roles = [ROLE_TO_W01_LABEL[r] for r in (roles or []) if r in ROLE_TO_W01_LABEL] or None

    with _scoped_admission_controller(controller):
        if workflow == "W01":
            workflow_report = w01_full_chapter_audit.run_w01(
                root=root,
                chapter_filter=chapters,
                role_filter=w01_roles,
                reviewed_commit=head_sha,
                dry_run=eff_dry_run,
            )
        elif workflow == "W02":
            workflow_report = w02_leitbeispiel_continuity.run_w02(
                root=root,
                require_specs=True,
                dry_run=eff_dry_run,
            )
        elif workflow == "W03":
            workflow_report = w03_mathematical_reconstruction.run_w03(
                root=root,
                reconstructions_dir=sdir / "mathematical_reconstruction",
                dry_run=eff_dry_run,
            )
        elif workflow == "W04":
            blind_ws = (controlled_tmp / "blind_workspace") if not eff_dry_run else None
            bundle_out = (blind_ws / "bundles") if blind_ws is not None else None
            workflow_report = w04_algorithm_reconstruction.run_w04(
                root=root,
                bundle_out_dir=bundle_out,
                chapter_ids=chapters,
                dry_run=eff_dry_run,
            )
        elif workflow == "W05":
            workflow_report = w05_figure_audit.run_w05(
                root=root,
                v11_registry_path=sdir / "figure_audit" / "figure_registry_v11.json",
                dry_run=eff_dry_run,
            )
        elif workflow == "W06":
            workflow_report = w06_laboratory_audit.run_w06(
                root=root,
                dry_run=eff_dry_run,
            )
        elif workflow == "W07":
            workflow_report = w07_review_fix_reverify.run_w07(
                root=root,
                findings_path=sdir / "findings" / "findings_db_v11.json",
                dry_run=eff_dry_run,
            )
        elif workflow == "W08":
            workflow_report = w08_pdf_page_audit.run_w08(
                root=root,
                render_out_dir=(controlled_tmp / "w08_pages") if not eff_dry_run else None,
                dry_run=eff_dry_run,
            )
        elif workflow == "W09":
            workflow_report = w09_main_delta_review.run_w09(
                root=root,
                base_ref=base_ref,
                head_ref=head_ref,
                state_dir=sdir,
                runs_dir=rdir,
                run_id=eff_run_id,
                resume_run_id=resume_run_id,
                roles_filter=roles,
                execute_reviews=(not eff_dry_run and review_mode in {"agy_headless", "hybrid"}),
                evaluate_gates=(not eff_dry_run),
                model=model,
                effort=effort,
                tmpdir=controlled_tmp,
                dry_run=eff_dry_run,
                controller=ctrl,
                specialist_executor=specialist_executor,
            )
        elif workflow == "W10":
            workflow_report = w10_final_release_acceptance.run_w10(
                root=root,
                state_dir=sdir,
                pdf_dir=pdf_dir,
                w08_matrix_path=w08_matrix_path,
                render_root=render_root,
                dry_run=eff_dry_run,
            )
        else:  # G-DID
            selected_gates = list(run_didactic_gates.ALL_DIDACTIC_GATES) if gate == "all" else [gate]
            workflow_report = run_didactic_gates.evaluate_all_gates(
                root=root,
                state_dir=sdir,
                gates=selected_gates,
                pdf_dir=pdf_dir,
                w08_matrix_path=w08_matrix_path,
                render_root=render_root,
                dry_run=eff_dry_run,
            )

    # Optional separate-context specialist execution for non-W09 workflows
    specialist_reviews: dict[str, Any] = dict(prev_cp.get("specialist_reviews", {}))
    evidence_errors: list[str] = []
    if roles and workflow != "W09":
        blind_workspace: Path | None = None
        blind_bundle_dirs: list[Path] = []
        if workflow == "W04" and not eff_dry_run:
            blind_workspace = controlled_tmp / "blind_workspace"
            bundles_root = blind_workspace / "bundles"
            gen = workflow_report.get("generated_bundles", [])
            blind_bundle_dirs = [Path(item["bundle_dir"]) for item in gen if item.get("bundle_dir")]
            if not blind_bundle_dirs:
                evidence_errors.append("W04 produced no blind bundles for specialist review")
            else:
                iso_violations = w04_algorithm_reconstruction.verify_blind_bundle_isolation(
                    bundles_root
                )
                if iso_violations:
                    evidence_errors.append(
                        f"W04 blind isolation violation(s) in {bundles_root}: {iso_violations}"
                    )
                unexpected_entries = sorted(
                    p.name
                    for p in blind_workspace.iterdir()
                    if p.name not in {"bundles", ".agents"}
                )
                if unexpected_entries:
                    evidence_errors.append(
                        f"W04 blind workspace contains unexpected entries: {unexpected_entries}"
                    )

        exec_cwd = blind_workspace if blind_workspace is not None else root
        add_dirs = [blind_workspace] if blind_workspace is not None else [root]

        chapter_paths = _resolve_chapter_paths(root, chapters)
        for role in roles:
            if (
                isinstance(specialist_reviews.get(role), dict)
                and specialist_reviews[role].get("substantive_evidence_verified") is True
            ):
                continue
            if evidence_errors and workflow == "W04":
                break
            if blind_workspace is not None:
                agents_dst = blind_workspace / ".agents" / "agents"
                if agents_dst.exists():
                    shutil.rmtree(agents_dst)
                agents_dst.mkdir(parents=True, exist_ok=True)
                src_agent = root / ".agents" / "agents" / f"{role}.md"
                if not src_agent.is_file():
                    evidence_errors.append(
                        f"Missing specialist agent definition for blind workspace: {src_agent}"
                    )
                    break
                shutil.copy2(src_agent, agents_dst / f"{role}.md")

            prompt = _default_specialist_prompt(
                workflow=workflow,
                role=role,
                chapters=chapters,
                chapter_paths=chapter_paths,
                head_sha=head_sha,
                blind_bundle_dirs=blind_bundle_dirs or None,
            )
            if eff_dry_run or review_mode == "local_deterministic":
                rev = common.dispatch_agy_review(
                    role,
                    prompt,
                    cwd=exec_cwd,
                    model=model,
                    effort=effort,
                    read_only=True,
                    allow_read_file=True,
                    add_dirs=add_dirs,
                    tmpdir=controlled_tmp,
                    dry_run=True,
                    controller=ctrl,
                )
            elif specialist_executor is not None:
                rev = specialist_executor(
                    role=role,
                    prompt=prompt,
                    root=root,
                    cwd=exec_cwd,
                    add_dirs=add_dirs,
                    blind_bundle_dirs=[p.as_posix() for p in blind_bundle_dirs],
                    tmpdir=controlled_tmp,
                    model=model,
                    effort=effort,
                    dry_run=False,
                    controller=ctrl,
                )
            else:
                rev = common.dispatch_agy_review(
                    role,
                    prompt,
                    cwd=exec_cwd,
                    model=model,
                    effort=effort,
                    read_only=True,
                    allow_read_file=True,
                    print_timeout=print_timeout,
                    add_dirs=add_dirs,
                    tmpdir=controlled_tmp,
                    dry_run=False,
                    timeout_s=210,
                    controller=ctrl,
                )

            if not eff_dry_run and review_mode in {"agy_headless", "hybrid"}:
                ev_ok, ev_reasons = common.verify_review_substantive_evidence(rev)
                rev["substantive_evidence_verified"] = ev_ok
                rev["evidence_verification_errors"] = ev_reasons
                if rev.get("mode") == "resource_deferred":
                    evidence_errors.append(f"{role}: resource_deferred")
                elif not ev_ok:
                    evidence_errors.append(f"{role}: {ev_reasons}")
            specialist_reviews[role] = rev

    # Compute overall status
    wf_status = workflow_report.get("status")
    if workflow == "W10":
        wf_status = (
            "resource_deferred"
            if workflow_report.get("status") == "resource_deferred"
            else ("pass" if workflow_report.get("release_verdict") == "PASS" else "fail")
        )
    elif workflow == "G-DID":
        wf_status = "pass" if workflow_report.get("overall_status") == "PASS" else "fail"

    substantive_verified = False
    if not eff_dry_run:
        if workflow == "W09":
            substantive_verified = bool(workflow_report.get("substantive_evidence_verified"))
        elif roles and review_mode in {"agy_headless", "hybrid"}:
            substantive_verified = bool(specialist_reviews) and all(
                specialist_reviews.get(r, {}).get("substantive_evidence_verified") is True
                for r in roles
            )
        elif review_mode == "local_deterministic":
            substantive_verified = (not roles) and (wf_status in {"pass", "gap_detected"})

    overall_status = wf_status
    if any(
        isinstance(v, dict) and v.get("mode") == "resource_deferred"
        for v in specialist_reviews.values()
    ):
        overall_status = "resource_deferred"
    elif evidence_errors:
        overall_status = "fail"

    evidence_paths: list[str] = []
    if not eff_dry_run or persist_run or resume_run_id:
        run_dir.mkdir(parents=True, exist_ok=True)
        res_file = run_dir / "dispatch_result.json"
        evidence_paths.append(res_file.as_posix())
        for role, rdata in specialist_reviews.items():
            sfile = run_dir / f"specialist_{role}.json"
            common.write_json_ascii(sfile, rdata)
            evidence_paths.append(sfile.as_posix())

    result: dict[str, Any] = {
        "schema_version": "1.0",
        "run_id": eff_run_id,
        "workflow": workflow,
        "review_mode": review_mode,
        "dry_run": eff_dry_run,
        "status": overall_status,
        "substantive_evidence_verified": substantive_verified,
        "git_commit": head_sha,
        "chapters": chapters,
        "roles": roles,
        "base_ref": base_ref,
        "head_ref": head_ref,
        "gate": gate,
        "tmpdir": controlled_tmp.as_posix(),
        "admission": admission,
        "evidence_paths": evidence_paths,
        "workflow_report": workflow_report,
        "specialist_reviews": specialist_reviews,
        "errors": evidence_errors,
    }
    cp_path_str = _write_checkpoint(
        {
            "schema_version": "1.0",
            "run_id": eff_run_id,
            "workflow": workflow,
            "status": overall_status,
            "resumable": overall_status in {"resource_deferred", "fail"},
            "updated_at_utc": _utc_now(),
            "git_commit": head_sha,
            "chapters": chapters,
            "roles": roles,
            "base_ref": base_ref,
            "head_ref": head_ref,
            "gate": gate,
            "review_mode": review_mode,
            "tmpdir": controlled_tmp.as_posix(),
            "substantive_evidence_verified": substantive_verified,
            "evidence_paths": evidence_paths,
            "specialist_reviews": specialist_reviews,
            "errors": evidence_errors,
        }
    )
    if cp_path_str:
        result["checkpoint_path"] = cp_path_str
    if not eff_dry_run or persist_run or resume_run_id:
        common.write_json_ascii(run_dir / "dispatch_result.json", result)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Unified dispatcher for ARGESIM v11.0 workflows W01-W10, G-DID-01..08, "
            "and separate-context specialist reviewers."
        )
    )
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--state-dir", type=Path, default=None)
    parser.add_argument("--runs-dir", type=Path, default=None)
    parser.add_argument(
        "--workflow",
        choices=SUPPORTED_WORKFLOWS,
        default=None,
        help="Target workflow W01..W10 or G-DID",
    )
    parser.add_argument(
        "--chapter",
        nargs="*",
        default=None,
        help="Chapter ID(s) to scope audit (e.g. I.5 II.7)",
    )
    parser.add_argument(
        "--role",
        nargs="*",
        choices=SUPPORTED_ROLES,
        default=None,
        help="Specialist reviewer or adversarial role(s) to invoke",
    )
    parser.add_argument("--base", default=None, help="Base git ref/SHA (W09)")
    parser.add_argument("--head", default="HEAD", help="Head git ref/SHA (default: HEAD)")
    parser.add_argument(
        "--gate",
        default="all",
        choices=[*run_didactic_gates.ALL_DIDACTIC_GATES, "all"],
        help="Gate ID for G-DID (default: all)",
    )
    parser.add_argument("--pdf-dir", type=Path, default=None, help="Staged PDF directory (W10/G-DID-08)")
    parser.add_argument("--w08-matrix-path", type=Path, default=None, help="Exported W08 coverage matrix path (W10/G-DID-08)")
    parser.add_argument("--render-root", type=Path, default=None, help="Reviewed 96-DPI PNG render root (W10/G-DID-08)")
    parser.add_argument("--resume-run", default=None, help="Resume persisted run_id")
    parser.add_argument(
        "--review-mode",
        choices=REVIEW_MODES,
        default="dry_run",
        help="Execution mode (default: dry_run)",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--dry-run",
        action="store_true",
        help="Run structural/metadata check without executing live agy/heavy steps",
    )
    mode_group.add_argument(
        "--execute",
        action="store_true",
        help="Execute workflow and/or specialist contexts with durable run persistence",
    )
    parser.add_argument(
        "--persist-run",
        action="store_true",
        help="Persist checkpoint under runs/<run_id>/ even in dry-run mode",
    )
    parser.add_argument("--model", default=None)
    parser.add_argument("--effort", default=None)
    parser.add_argument("--print-timeout", default="180s")
    parser.add_argument("--tmpdir", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--json", action="store_true", help="Emit ASCII JSON output")
    args = parser.parse_args(argv)

    if not args.workflow and not args.resume_run:
        parser.error("one of --workflow or --resume-run is required")

    eff_mode = args.review_mode
    if args.execute and eff_mode == "dry_run":
        eff_mode = "agy_headless" if args.role else "local_deterministic"

    report = dispatch_workflow(
        workflow=args.workflow,
        root=args.root.resolve(),
        state_dir=args.state_dir.resolve() if args.state_dir else None,
        runs_dir=args.runs_dir.resolve() if args.runs_dir else None,
        chapters=list(args.chapter) if args.chapter else None,
        roles=list(args.role) if args.role else None,
        base_ref=args.base,
        head_ref=args.head,
        gate=args.gate,
        pdf_dir=args.pdf_dir.resolve() if args.pdf_dir else None,
        w08_matrix_path=args.w08_matrix_path.resolve() if args.w08_matrix_path else None,
        render_root=Path(os.path.abspath(args.render_root)) if args.render_root else None,
        resume_run_id=args.resume_run,
        review_mode=eff_mode,
        execute=bool(args.execute),
        persist_run=bool(args.persist_run),
        model=args.model,
        effort=args.effort,
        print_timeout=args.print_timeout,
        tmpdir=args.tmpdir.resolve() if args.tmpdir else None,
    )
    if args.output:
        common.write_json_ascii(args.output, report)
    if args.json or not args.output:
        print(json.dumps(report, indent=2, ensure_ascii=True))

    st = report.get("status")
    if st == "resource_deferred":
        return 75
    if st in {"pass", "gap_detected"}:
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
