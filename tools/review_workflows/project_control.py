"""Reusable Project-Control Engine: Strict YAML/DAG, Status Reconciliation & Dynamic Forecasting."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.review_workflows import common, resource_controller  # noqa: E402

SCHEMA_VERSION = "1.0"
COMPLETED_WP_STATUSES: frozenset[str] = frozenset(
    {"completed", "verified_locally_open_pdf_gate"}
)
IMPLEMENTED_WP_STATUSES: frozenset[str] = frozenset(
    {"completed", "verified_locally_open_pdf_gate", "awaiting_verification"}
)
HEAVY_WORK_PACKAGES: frozenset[str] = frozenset(
    {"WP-M13-01", "WP-M14-01", "WP-M14-02"}
)

# Only the isolated ACP deliverable is outside the v11 release inventory.
POST_RELEASE_WORK_PACKAGES = frozenset({"WP-INFRA-ACP-01"})


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _atomic_write_json_ascii(path: Path, payload: Any) -> None:
    encoded = (json.dumps(payload, indent=2, ensure_ascii=True) + "\n").encode("ascii")
    common.assert_ascii_bytes(encoded, label=path.as_posix())
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=".pc_", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass


def _atomic_write_text_ascii(path: Path, text: str) -> None:
    encoded = text.encode("ascii")
    common.assert_ascii_bytes(encoded, label=path.as_posix())
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=".pc_", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass


def _git_current_branch(root: Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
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


def _git_commit_timestamps(root: Path, max_count: int = 80) -> dict[str, int]:
    """Return mapping from short/full SHA prefixes to UNIX commit timestamps."""
    timestamps: dict[str, int] = {}
    try:
        proc = subprocess.run(
            ["git", "log", f"-n{max_count}", "--format=%H %ct"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            return timestamps
        for line in proc.stdout.splitlines():
            parts = line.strip().split()
            if len(parts) == 2 and parts[1].isdigit():
                full_sha = parts[0]
                ts = int(parts[1])
                timestamps[full_sha] = ts
                timestamps[full_sha[:7]] = ts
    except OSError:
        pass
    return timestamps


def _parse_iso_utc(ts: str | None) -> float | None:
    if not ts or not isinstance(ts, str):
        return None
    try:
        norm = ts.replace("Z", "+00:00")
        return datetime.fromisoformat(norm).timestamp()
    except ValueError:
        return None


def validate_execution_plan(
    plan_path: Path,
    *,
    raise_on_error: bool = False,
) -> dict[str, Any]:
    return common.validate_execution_plan_dag(
        plan_path, raise_on_error=raise_on_error
    )


def _extract_progress_wp_map(progress: dict[str, Any]) -> dict[str, dict[str, Any]]:
    wp_map: dict[str, dict[str, Any]] = {}
    milestones = progress.get("milestones", {})
    if not isinstance(milestones, dict):
        return wp_map
    for ms_id, ms_data in milestones.items():
        if not isinstance(ms_data, dict):
            continue
        wps = ms_data.get("work_packages", {})
        if not isinstance(wps, dict):
            continue
        for wp_id, wp_data in wps.items():
            if isinstance(wp_data, dict):
                entry = dict(wp_data)
                entry["milestone"] = str(ms_id)
                wp_map[str(wp_id)] = entry
    return wp_map


def detect_status_drift(
    *,
    root: Path = REPO_ROOT,
    state_dir: Path | None = None,
) -> dict[str, Any]:
    """Detect stale or unknown drift across execution_plan, progress, agent_registry, and git."""
    sdir = state_dir or (root / common.DIDACTIC_EXCELLENCE_REL)
    plan_path = sdir / "execution_plan.yaml"
    prog_path = sdir / "progress.json"
    reg_path = sdir / "agent_registry.json"

    dag_res = validate_execution_plan(plan_path, raise_on_error=False)
    drift_items: list[dict[str, str]] = []
    if dag_res["status"] != "pass":
        for err in dag_res.get("errors", []):
            drift_items.append({"kind": "dag_or_yaml_error", "detail": str(err)})

    plan_wps: dict[str, dict[str, Any]] = {}
    if plan_path.is_file() and dag_res["status"] == "pass":
        plan_obj = common.load_yaml_strict(plan_path)
        plan_wps, _ = common.extract_execution_plan_work_packages(plan_obj)

    if not prog_path.is_file():
        drift_items.append({"kind": "missing_progress", "detail": f"Missing {prog_path}"})
        return {
            "status": "stale",
            "drift_count": len(drift_items),
            "drift_items": drift_items,
            "dag_validation": dag_res,
        }

    progress = common.read_json_ascii(prog_path)
    prog_wps = _extract_progress_wp_map(progress)

    # 1. Work package set drift
    missing_in_progress = sorted(set(plan_wps) - set(prog_wps))
    extra_in_progress = sorted(set(prog_wps) - set(plan_wps))
    for wp in missing_in_progress:
        drift_items.append(
            {"kind": "missing_wp_in_progress", "detail": f"{wp} present in execution_plan.yaml but missing in progress.json"}
        )
    for wp in extra_in_progress:
        drift_items.append(
            {"kind": "stale_wp_in_progress", "detail": f"{wp} in progress.json is not in execution_plan.yaml"}
        )

    # 2. Git commit & branch verification
    branch = _git_current_branch(root)
    recorded_branch = progress.get("active_branch")
    if branch and branch != "HEAD" and recorded_branch and branch != recorded_branch:
        drift_items.append(
            {
                "kind": "branch_drift",
                "detail": f"progress.active_branch={recorded_branch!r} differs from git HEAD branch {branch!r}",
            }
        )

    for label, sha in (progress.get("verified_commits") or {}).items():
        if isinstance(sha, str) and sha and not common.git_rev_parse(root, sha):
            drift_items.append(
                {
                    "kind": "stale_commit_ref",
                    "detail": f"verified_commits[{label!r}]={sha!r} does not resolve in git",
                }
            )
    for wp_id, wp_data in prog_wps.items():
        sha = wp_data.get("commit")
        if isinstance(sha, str) and sha and not common.git_rev_parse(root, sha):
            drift_items.append(
                {
                    "kind": "stale_wp_commit_ref",
                    "detail": f"{wp_id} commit={sha!r} does not resolve in git",
                }
            )

    # 3. Unknown status drift & cross-check with agent_registry execution_log
    for wp_id, wp_data in prog_wps.items():
        st = str(wp_data.get("status", "unknown"))
        if st in {"unknown", ""}:
            drift_items.append(
                {"kind": "unknown_wp_status", "detail": f"{wp_id} has status={st!r}"}
            )

    if reg_path.is_file():
        reg = common.read_json_ascii(reg_path)
        events_by_wp: dict[str, list[dict[str, Any]]] = {}
        for ev in reg.get("execution_log", []):
            if isinstance(ev, dict) and ev.get("work_package"):
                events_by_wp.setdefault(str(ev["work_package"]), []).append(ev)
        for wp_id, wp_data in prog_wps.items():
            evs = events_by_wp.get(wp_id, [])
            if wp_data.get("status") == "pending" and any(
                e.get("status") in {"completed", "awaiting_verification"} for e in evs
            ):
                drift_items.append(
                    {
                        "kind": "stale_vs_agent_registry",
                        "detail": f"{wp_id} is 'pending' in progress.json but execution_log records completed/awaiting_verification",
                    }
                )

    # 4. Release-ready invariant check
    blockers = progress.get("release_blockers", [])
    open_blockers = [b for b in blockers if isinstance(b, dict) and b.get("blocking_release")]
    if progress.get("release_ready_status") is True and open_blockers:
        drift_items.append(
            {
                "kind": "invalid_release_ready_flag",
                "detail": "release_ready_status=true while blocking release_blockers remain open",
            }
        )

    return {
        "status": "clean" if not drift_items else "stale",
        "drift_count": len(drift_items),
        "drift_items": drift_items,
        "dag_validation": dag_res,
    }


def reconcile_progress(
    *,
    root: Path = REPO_ROOT,
    state_dir: Path | None = None,
    wp_updates: dict[str, dict[str, Any]] | None = None,
    next_executable_task: str | None = None,
    current_milestone: str | None = None,
    controller: resource_controller.AdmissionController | None = None,
    write: bool = False,
) -> dict[str, Any]:
    """Single-writer reconciliation binding (git_commit, timestamp_utc, schema_version) and preserving checkpoints."""
    sdir = state_dir or (root / common.DIDACTIC_EXCELLENCE_REL)
    prog_path = sdir / "progress.json"
    plan_path = sdir / "execution_plan.yaml"
    if not prog_path.is_file():
        raise FileNotFoundError(f"Missing progress.json at {prog_path}")

    dag_res = validate_execution_plan(plan_path, raise_on_error=True)
    plan_obj = common.load_yaml_strict(plan_path)
    plan_wps, _ = common.extract_execution_plan_work_packages(plan_obj)

    progress = common.read_json_ascii(prog_path)
    head_sha = common.git_rev_parse(root, "HEAD") or ("0" * 40)
    now_utc = _utc_now()

    # Preserve bounded historical checkpoint before mutating
    history = list(progress.get("historical_checkpoints", []))
    prev_snapshot = {
        "timestamp_utc": progress.get("last_updated_utc"),
        "git_commit": progress.get("last_reconciled_commit"),
        "current_milestone": progress.get("current_milestone"),
        "next_executable_task": progress.get("next_executable_task"),
        "implementation_status": progress.get("implementation_status"),
        "local_verification_status": progress.get("local_verification_status"),
        "release_ready_status": progress.get("release_ready_status"),
    }
    if prev_snapshot["timestamp_utc"] and (
        not history or history[-1] != prev_snapshot
    ):
        history.append(prev_snapshot)
    progress["historical_checkpoints"] = history[-20:]

    milestones = progress.setdefault("milestones", {})
    for wp_id, wp_meta in plan_wps.items():
        ms_id = str(wp_meta["milestone"])
        ms_block = milestones.setdefault(ms_id, {"status": "pending", "work_packages": {}})
        wps_block = ms_block.setdefault("work_packages", {})
        if wp_id not in wps_block:
            wps_block[wp_id] = {"status": "pending"}

    if wp_updates:
        for wp_id, patch in wp_updates.items():
            if wp_id not in plan_wps:
                raise ValueError(f"Cannot update unknown work package {wp_id!r}")
            ms_id = str(plan_wps[wp_id]["milestone"])
            target = milestones[ms_id]["work_packages"].setdefault(wp_id, {})
            target.update(patch)

    if current_milestone is not None:
        progress["current_milestone"] = current_milestone
    if next_executable_task is not None:
        progress["next_executable_task"] = next_executable_task

    ctrl = controller or common.get_admission_controller()
    progress["schema_version"] = SCHEMA_VERSION
    progress["last_updated_utc"] = now_utc
    progress["last_reconciled_commit"] = head_sha
    progress["resource_controller_snapshot"] = ctrl.status(refresh=True)

    if write:
        _atomic_write_json_ascii(prog_path, progress)

    drift = detect_status_drift(root=root, state_dir=sdir)

    return {
        "schema_version": SCHEMA_VERSION,
        "git_commit": head_sha,
        "timestamp_utc": now_utc,
        "written": write,
        "dag_validation": dag_res,
        "drift_check": drift,
        "progress": progress,
    }


def _compute_empirical_calibrations(
    root: Path,
    reg_path: Path,
) -> dict[str, Any]:
    """Calibrate observed active vs wait/queue durations from git timestamps and execution_log."""
    commit_ts = _git_commit_timestamps(root)
    events: list[dict[str, Any]] = []
    if reg_path.is_file():
        reg = common.read_json_ascii(reg_path)
        events = [e for e in reg.get("execution_log", []) if isinstance(e, dict)]

    # Order events with valid timestamps
    parsed_events: list[tuple[float, dict[str, Any]]] = []
    for ev in events:
        ts = _parse_iso_utc(ev.get("timestamp_utc"))
        if ts is None:
            c = str(ev.get("commit", ""))
            if c in commit_ts:
                ts = float(commit_ts[c])
        if ts is not None:
            parsed_events.append((ts, ev))
    parsed_events.sort(key=lambda item: item[0])

    wp_durations: list[dict[str, Any]] = []
    active_samples: list[float] = []
    wait_samples: list[float] = []
    prev_end_ts: float | None = None

    for ts, ev in parsed_events:
        base_c = str(ev.get("base_commit", ""))
        head_c = str(ev.get("commit", ""))
        start_ts = float(commit_ts[base_c]) if base_c in commit_ts else prev_end_ts
        end_ts = float(commit_ts[head_c]) if head_c in commit_ts else ts
        active_s: float | None = None
        if start_ts is not None and end_ts >= start_ts:
            active_s = round(end_ts - start_ts, 2)
            if active_s > 0:
                active_samples.append(active_s)
        wait_s: float | None = None
        if prev_end_ts is not None and start_ts is not None and start_ts >= prev_end_ts:
            wait_s = round(start_ts - prev_end_ts, 2)
            wait_samples.append(wait_s)
        wp_durations.append(
            {
                "event_id": ev.get("event_id"),
                "work_package": ev.get("work_package"),
                "status": ev.get("status"),
                "observed_active_seconds": active_s if active_s is not None else "unknown",
                "observed_wait_or_queue_seconds": wait_s if wait_s is not None else "unknown",
            }
        )
        prev_end_ts = end_ts

    avg_active = round(sum(active_samples) / len(active_samples), 2) if active_samples else None
    avg_wait = round(sum(wait_samples) / len(wait_samples), 2) if wait_samples else None

    return {
        "events_analyzed": len(wp_durations),
        "observed_active_total_seconds": round(sum(active_samples), 2) if active_samples else 0.0,
        "observed_wait_queue_total_seconds": round(sum(wait_samples), 2) if wait_samples else 0.0,
        "mean_observed_active_seconds": avg_active if avg_active is not None else "unknown",
        "mean_observed_wait_seconds": avg_wait if avg_wait is not None else "unknown",
        "per_event": wp_durations,
    }


def _pert_range(
    opt_s: float, likely_s: float, pess_s: float
) -> dict[str, float]:
    expected = (opt_s + 4.0 * likely_s + pess_s) / 6.0
    std_dev = (pess_s - opt_s) / 6.0
    return {
        "optimistic_s": round(opt_s, 2),
        "likely_s": round(likely_s, 2),
        "pessimistic_s": round(pess_s, 2),
        "expected_s": round(expected, 2),
        "std_dev_s": round(std_dev, 2),
    }


def _longest_dag_path(
    nodes: list[str],
    deps_map: dict[str, list[str]],
    weights: dict[str, float],
) -> tuple[list[str], float]:
    node_set = set(nodes)
    best_len: dict[str, float] = {}
    best_prev: dict[str, str | None] = {}

    def solve(u: str) -> float:
        if u in best_len:
            return best_len[u]
        preds = [d for d in deps_map.get(u, []) if d in node_set]
        if not preds:
            best_len[u] = weights.get(u, 1.0)
            best_prev[u] = None
            return best_len[u]
        best_p = max(preds, key=solve)
        best_len[u] = solve(best_p) + weights.get(u, 1.0)
        best_prev[u] = best_p
        return best_len[u]

    if not nodes:
        return [], 0.0
    end_node = max(nodes, key=solve)
    path: list[str] = []
    cur: str | None = end_node
    while cur is not None:
        path.append(cur)
        cur = best_prev.get(cur)
    path.reverse()
    return path, round(best_len[end_node], 2)


def generate_forecast(
    *,
    root: Path = REPO_ROOT,
    state_dir: Path | None = None,
    controller: resource_controller.AdmissionController | None = None,
    duration_models: dict[str, tuple[float, float, float]] | None = None,
    write: bool = False,
) -> dict[str, Any]:
    """Compute dynamic resource-aware critical-path & remaining-work forecast."""
    sdir = state_dir or (root / common.DIDACTIC_EXCELLENCE_REL)
    plan_path = sdir / "execution_plan.yaml"
    prog_path = sdir / "progress.json"
    reg_path = sdir / "agent_registry.json"
    fdb_path = sdir / "findings" / "findings_db_v11.json"

    dag_res = validate_execution_plan(plan_path, raise_on_error=True)
    plan_obj = common.load_yaml_strict(plan_path)
    plan_wps, _ = common.extract_execution_plan_work_packages(plan_obj)
    progress = common.read_json_ascii(prog_path) if prog_path.is_file() else {}
    prog_wps = _extract_progress_wp_map(progress)

    head_sha = common.git_rev_parse(root, "HEAD") or ("0" * 40)
    now_utc = _utc_now()
    ctrl = controller or common.get_admission_controller()
    rc_snap = ctrl.status(refresh=True)
    limits = rc_snap["limits"]
    eff_state = rc_snap["effective_state"]

    # Findings breakdown
    findings_by_severity: dict[str, int] = {"P0": 0, "P1": 0, "P2": 0, "P3": 0}
    findings_by_status: dict[str, int] = {}
    remaining_findings_by_severity: dict[str, int] = {"P0": 0, "P1": 0, "P2": 0, "P3": 0}
    remaining_findings_by_status: dict[str, int] = {}
    if fdb_path.is_file():
        fdb = common.read_json_ascii(fdb_path)
        for item in fdb.get("findings", []):
            if not isinstance(item, dict):
                continue
            sev = str(item.get("severity", "P3"))
            st = str(item.get("status", "unknown"))
            findings_by_severity[sev] = findings_by_severity.get(sev, 0) + 1
            findings_by_status[st] = findings_by_status.get(st, 0) + 1
            if st not in {"verified", "rejected_with_evidence", "blocked"}:
                remaining_findings_by_status[st] = remaining_findings_by_status.get(st, 0) + 1
                remaining_findings_by_severity[sev] = (
                    remaining_findings_by_severity.get(sev, 0) + 1
                )

    # Calibrations
    calibrations = _compute_empirical_calibrations(root, reg_path)
    dur_overrides = duration_models or {}

    # Work package tracking & scope progress (implemented vs verified_locally vs release_ready)
    wp_records: dict[str, Any] = {}
    remaining_wps: list[str] = []
    implemented_count = 0
    verified_locally_count = 0
    release_ready_count = 0
    open_verifications: list[dict[str, Any]] = []

    for wp_id in dag_res["topological_order"]:
        p_meta = plan_wps[wp_id]
        st_meta = prog_wps.get(wp_id, {})
        status = str(st_meta.get("status", "pending"))
        is_impl = status in IMPLEMENTED_WP_STATUSES
        is_ver_local = status in COMPLETED_WP_STATUSES
        is_rel_ready = status == "completed" and not (
            st_meta.get("pdf_rebuild_status") == "deferred_resource_orange"
        )
        if is_impl:
            implemented_count += 1
        if is_ver_local:
            verified_locally_count += 1
        if is_rel_ready:
            release_ready_count += 1
        if not is_ver_local:
            remaining_wps.append(wp_id)

        ver_assign = list(p_meta.get("verification_assignment", []))
        if not is_ver_local or status == "awaiting_verification":
            open_verifications.append(
                {
                    "work_package": wp_id,
                    "status": status,
                    "verification_assignment": ver_assign,
                }
            )

        pert: dict[str, float] | str = "unknown"
        if wp_id in dur_overrides:
            o, m, p = dur_overrides[wp_id]
            pert = _pert_range(o, m, p)

        wp_records[wp_id] = {
            "milestone": p_meta["milestone"],
            "status": status,
            "implemented": is_impl,
            "verified_locally": is_ver_local,
            "release_ready": is_rel_ready,
            "dependencies": list(p_meta.get("dependencies", [])),
            "requires_heavy_slot": wp_id in HEAVY_WORK_PACKAGES,
            "verification_assignment": ver_assign,
            "pert_duration": pert,
        }

    total_wps = len(plan_wps)
    post_release_wps = sorted(POST_RELEASE_WORK_PACKAGES.intersection(plan_wps))
    release_scope_records = [
        record for wp_id, record in wp_records.items() if wp_id not in POST_RELEASE_WORK_PACKAGES
    ]
    deps_map = {wp_id: plan_wps[wp_id]["dependencies"] for wp_id in plan_wps}
    unit_weights = {
        wp_id: (
            wp_records[wp_id]["pert_duration"]["expected_s"]
            if isinstance(wp_records[wp_id]["pert_duration"], dict)
            else 1.0
        )
        for wp_id in plan_wps
    }

    full_cp, full_cp_weight = _longest_dag_path(
        dag_res["topological_order"], deps_map, unit_weights
    )
    rem_cp, rem_cp_weight = _longest_dag_path(
        remaining_wps, deps_map, unit_weights
    )

    # Resource-constrained schedule feasibility & waves
    max_workers = int(limits["max_workers"])
    max_heavy = int(limits["max_heavy_tasks"])
    release_blockers = list(progress.get("release_blockers", []))
    has_pending_heavy = any(wp_records[w]["requires_heavy_slot"] for w in remaining_wps) or bool(
        release_blockers
    )

    if max_workers <= 0 and remaining_wps:
        schedule_feasible = False
        schedule_status = "impossible_under_red_state"
        schedule_waves: list[dict[str, Any]] = []
    else:
        schedule_feasible = True
        schedule_status = (
            "feasible_with_deferred_heavy_gates"
            if (max_heavy <= 0 and has_pending_heavy)
            else "feasible"
        )
        # Wave simulation respecting DAG dependencies + resource_controller limits
        scheduled: set[str] = set(w for w in plan_wps if w not in set(remaining_wps))
        pending_set = set(remaining_wps)
        schedule_waves = []
        wave_idx = 1
        while pending_set:
            ready = sorted(
                w
                for w in pending_set
                if all(dep in scheduled for dep in deps_map[w])
            )
            if not ready:
                schedule_feasible = False
                schedule_status = "impossible_dependency_deadlock"
                break
            admitted_now: list[str] = []
            deferred_heavy: list[str] = []
            heavy_used = 0
            for w in ready:
                if wp_records[w]["requires_heavy_slot"]:
                    if heavy_used < max_heavy and len(admitted_now) < max_workers:
                        admitted_now.append(w)
                        heavy_used += 1
                    else:
                        deferred_heavy.append(w)
                elif len(admitted_now) < max_workers:
                    admitted_now.append(w)
            if not admitted_now:
                # Heavy-gated wave cannot advance under max_heavy==0
                schedule_waves.append(
                    {
                        "wave": wave_idx,
                        "admitted_work_packages": [],
                        "deferred_heavy_work_packages": deferred_heavy,
                        "status": "blocked_by_heavy_gate",
                    }
                )
                break
            schedule_waves.append(
                {
                    "wave": wave_idx,
                    "admitted_work_packages": admitted_now,
                    "deferred_heavy_work_packages": deferred_heavy,
                    "status": "scheduled",
                }
            )
            scheduled.update(admitted_now)
            pending_set.difference_update(admitted_now)
            wave_idx += 1

    # Aggregate remaining PERT range (explicitly "unknown" if any remaining WP lacks calibration)
    all_rem_calibrated = bool(remaining_wps) and all(
        isinstance(wp_records[w]["pert_duration"], dict) for w in remaining_wps
    )
    if not remaining_wps:
        rem_duration_summary: Any = {"optimistic_s": 0.0, "likely_s": 0.0, "pessimistic_s": 0.0, "expected_s": 0.0}
    elif all_rem_calibrated:
        opt_sum = sum(wp_records[w]["pert_duration"]["optimistic_s"] for w in remaining_wps)
        lik_sum = sum(wp_records[w]["pert_duration"]["likely_s"] for w in remaining_wps)
        pes_sum = sum(wp_records[w]["pert_duration"]["pessimistic_s"] for w in remaining_wps)
        exp_sum = sum(wp_records[w]["pert_duration"]["expected_s"] for w in remaining_wps)
        rem_duration_summary = {
            "optimistic_s": round(opt_sum, 2),
            "likely_s": round(lik_sum, 2),
            "pessimistic_s": round(pes_sum, 2),
            "expected_s": round(exp_sum, 2),
            "critical_path_expected_s": rem_cp_weight,
        }
    else:
        rem_duration_summary = {
            "status": "unknown",
            "reason": (
                "Remaining M10-M14 content work packages lack empirical per-WP throughput "
                "calibration; no fabricated estimates emitted."
            ),
            "uncalibrated_work_packages": [
                w for w in remaining_wps if not isinstance(wp_records[w]["pert_duration"], dict)
            ],
        }

    drift = detect_status_drift(root=root, state_dir=sdir)

    forecast: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "generated_utc": now_utc,
        "git_commit": head_sha,
        "dag_summary": {
            "status": dag_res["status"],
            "work_package_count": total_wps,
            "edge_count": dag_res["edge_count"],
            "full_critical_path": full_cp,
            "remaining_critical_path": rem_cp,
            "remaining_critical_path_steps": len(rem_cp),
        },
        "scope_progress": {
            "total_work_packages": total_wps,
            "implemented_count": implemented_count,
            "verified_locally_count": verified_locally_count,
            "release_ready_count": release_ready_count,
            "remaining_count": len(remaining_wps),
            "implemented_pct": round((implemented_count / total_wps) * 100.0, 2) if total_wps else 0.0,
            "verified_locally_pct": round((verified_locally_count / total_wps) * 100.0, 2) if total_wps else 0.0,
            "release_ready_pct": round((release_ready_count / total_wps) * 100.0, 2) if total_wps else 0.0,
        },
        "release_scope_progress": {
            "total_work_packages": total_wps - len(post_release_wps),
            "accounted_work_packages": len(release_scope_records),
            "implemented_count": sum(w["implemented"] for w in release_scope_records),
            "verified_locally_count": sum(w["verified_locally"] for w in release_scope_records),
            "release_ready_count": sum(w["release_ready"] for w in release_scope_records),
            "excluded_post_release_work_packages": post_release_wps,
        },
        "resource_constrained_schedule": {
            "effective_state": eff_state,
            "limits": limits,
            "schedule_feasible": schedule_feasible,
            "schedule_status": schedule_status,
            "heavy_gate_blocked": max_heavy <= 0 and has_pending_heavy,
            "waves": schedule_waves,
        },
        "empirical_calibrations": calibrations,
        "remaining_work_duration_forecast": rem_duration_summary,
        "findings_summary": {
            "by_severity": findings_by_severity,
            "by_status": findings_by_status,
            "remaining_by_severity": remaining_findings_by_severity,
            "remaining_by_status": remaining_findings_by_status,
            "total_remaining": sum(remaining_findings_by_severity.values()),
        },
        "deferred_blockers": release_blockers,
        "open_verifications_count": len(open_verifications),
        "open_verifications": open_verifications,
        "status_drift": drift,
        "work_packages": wp_records,
    }

    if write:
        fdir = sdir / "forecast"
        _atomic_write_json_ascii(fdir / "forecast_latest.json", forecast)
        _atomic_write_text_ascii(
            fdir / "forecast_latest.md", render_forecast_markdown(forecast)
        )
    return forecast


def render_forecast_markdown(forecast: dict[str, Any]) -> str:
    sp = forecast["scope_progress"]
    release_scope = forecast["release_scope_progress"]
    release_total = release_scope["total_work_packages"]
    post_release = ", ".join(release_scope["excluded_post_release_work_packages"]) or "none"
    rcs = forecast["resource_constrained_schedule"]
    fs = forecast["findings_summary"]
    cal = forecast["empirical_calibrations"]
    rem_cp = forecast["dag_summary"]["remaining_critical_path"]
    lines = [
        "# ARGESIM v11.0 Dynamic Resource-Aware Project Forecast",
        "",
        f"- **Generated (UTC)**: `{forecast['generated_utc']}`",
        f"- **Git Commit**: `{forecast['git_commit']}`",
        f"- **Host Resource State**: `{rcs['effective_state']}` "
        f"(workers=`{rcs['limits']['max_workers']}`, "
        f"light=`{rcs['limits']['max_light_tasks']}`, "
        f"heavy=`{rcs['limits']['max_heavy_tasks']}`)",
        f"- **Schedule Status**: `{rcs['schedule_status']}` "
        f"(feasible=`{rcs['schedule_feasible']}`, heavy_gate_blocked=`{rcs['heavy_gate_blocked']}`)",
        "",
        "## Work Package Scope and Progress",
        "",
        f"- Release-scope inventory: `{release_scope['accounted_work_packages']}/{release_total}` WPs accounted for; "
        f"`{sp['total_work_packages']}` global WPs (inventory, not completion).",
        f"- Post-release/non-blocking (global only): `{post_release}`.",
        f"- Release-scope progress: implemented `{release_scope['implemented_count']}/{release_total}`, "
        f"verified locally `{release_scope['verified_locally_count']}/{release_total}`, "
        f"release ready `{release_scope['release_ready_count']}/{release_total}`.",
        "",
        "### Global progress",
        "",
        f"- Implemented: `{sp['implemented_count']}/{sp['total_work_packages']}` (`{sp['implemented_pct']}%`)",
        f"- Verified Locally: `{sp['verified_locally_count']}/{sp['total_work_packages']}` (`{sp['verified_locally_pct']}%`)",
        f"- Release Ready: `{sp['release_ready_count']}/{sp['total_work_packages']}` (`{sp['release_ready_pct']}%`)",
        "",
        "## Critical Path & Remaining Duration",
        "",
        f"- **Remaining Critical Path ({len(rem_cp)} WPs)**: `{' -> '.join(rem_cp) if rem_cp else 'none'}`",
        f"- **Empirical Calibrations**: `{cal['events_analyzed']}` events, "
        f"active=`{cal['observed_active_total_seconds']}s`, "
        f"wait/queue=`{cal['observed_wait_queue_total_seconds']}s`",
        f"- **Remaining Duration Forecast**: `{forecast['remaining_work_duration_forecast'].get('status', 'calibrated')}`",
        "",
        "## Remaining Findings & Deferred Blockers",
        "",
        f"- **Remaining Findings ({fs['total_remaining']})**: "
        f"P0=`{fs['remaining_by_severity'].get('P0', 0)}`, "
        f"P1=`{fs['remaining_by_severity'].get('P1', 0)}`, "
        f"P2=`{fs['remaining_by_severity'].get('P2', 0)}`, "
        f"P3=`{fs['remaining_by_severity'].get('P3', 0)}`",
        "- **Remaining Findings by Status**: "
        + (", ".join(f"{status}=`{count}`" for status, count in sorted(fs["remaining_by_status"].items())) or "none"),
        f"- **Deferred Release Blockers**: `{[b.get('blocker_id') for b in forecast['deferred_blockers']]}`",
        f"- **Status Drift Check**: `{forecast['status_drift']['status']}` "
        f"(drift_count=`{forecast['status_drift']['drift_count']}`)",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_dag = sub.add_parser("validate-dag", help="Validate strict YAML and DAG acyclicity")
    p_dag.add_argument("--plan", type=Path, default=None)
    p_dag.add_argument("--root", type=Path, default=REPO_ROOT)
    p_dag.add_argument("--json", action="store_true")

    p_next = sub.add_parser("v12-next", help="Read-only pre-v12 handoff decision")
    p_next.add_argument("--snapshot", type=Path, required=True, help="GitHub observations and current handoff")

    p_role = sub.add_parser("select-role", help="Select a Harness model or script offline")
    p_role.add_argument("--task", type=Path, required=True, help="Classified task JSON")
    p_role.add_argument("--provider", help="Engine chosen by the operator")
    p_role.add_argument("--mapping", type=Path,
                        default=REPO_ROOT / common.DIDACTIC_EXCELLENCE_REL / "v12/role-models.json")
    p_role.add_argument("--capabilities", type=Path, help="Operator-supplied profile/model/effort capabilities")

    p_drift = sub.add_parser("check-drift", help="Detect stale or unknown status drift")
    p_drift.add_argument("--root", type=Path, default=REPO_ROOT)
    p_drift.add_argument("--state-dir", type=Path, default=None)
    p_drift.add_argument("--json", action="store_true")

    p_rec = sub.add_parser("reconcile", help="Reconcile authoritative progress.json")
    p_rec.add_argument("--root", type=Path, default=REPO_ROOT)
    p_rec.add_argument("--state-dir", type=Path, default=None)
    p_rec.add_argument("--write", action="store_true")
    p_rec.add_argument("--json", action="store_true")

    p_fc = sub.add_parser("forecast", help="Generate dynamic resource-aware critical-path forecast")
    p_fc.add_argument("--root", type=Path, default=REPO_ROOT)
    p_fc.add_argument("--state-dir", type=Path, default=None)
    p_fc.add_argument("--write", action="store_true")
    p_fc.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "select-role":
        from scripts.release_archive_guard import decode
        from tools.review_workflows.role_selection import select_role

        try:
            task = decode(args.task.read_bytes())
            mapping, capabilities = {}, {}
            if task.get("kind") == "judgment":
                mapping = decode(args.mapping.read_bytes())
                if args.capabilities:
                    capabilities = decode(args.capabilities.read_bytes())
            decision = select_role(task, args.provider, mapping, capabilities)
        except (OSError, ValueError) as exc:
            decision = dict(action="HOLD", reason=str(exc), selected=None, actual=None)
        print(json.dumps(decision, sort_keys=True))
        return 2 if decision["action"] == "HOLD" else 0

    if args.command == "v12-next":
        from scripts.release_archive_guard import decode
        from tools.review_workflows import v12_issue_handoff

        try:
            decision = v12_issue_handoff.next_v12_action(decode(args.snapshot.read_bytes()))
        except (OSError, ValueError) as exc:
            decision = dict(action="HOLD", reason=str(exc))
        print(json.dumps(decision, sort_keys=True))
        return 2 if decision["action"] == "HOLD" else 0

    root = args.root.resolve()

    if args.command == "validate-dag":
        plan = (
            args.plan.resolve()
            if args.plan
            else (root / common.DIDACTIC_EXCELLENCE_REL / "execution_plan.yaml")
        )
        res = validate_execution_plan(plan, raise_on_error=False)
        print(json.dumps(res, indent=2, ensure_ascii=True))
        return 0 if res["status"] == "pass" else 1

    sdir = (
        args.state_dir.resolve()
        if getattr(args, "state_dir", None)
        else (root / common.DIDACTIC_EXCELLENCE_REL)
    )
    if args.command == "check-drift":
        res = detect_status_drift(root=root, state_dir=sdir)
        print(json.dumps(res, indent=2, ensure_ascii=True))
        return 0 if res["status"] == "clean" else 1

    if args.command == "reconcile":
        res = reconcile_progress(root=root, state_dir=sdir, write=args.write)
        print(json.dumps(res, indent=2, ensure_ascii=True))
        return 0

    if args.command == "forecast":
        res = generate_forecast(root=root, state_dir=sdir, write=args.write)
        if args.json or not args.write:
            print(json.dumps(res, indent=2, ensure_ascii=True))
        else:
            print(render_forecast_markdown(res))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
