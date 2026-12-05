"""Blind textbook reconstruction for III_12: 7-step verification protocol."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Sequence


@dataclass(frozen=True)
class ProjectVerificationReport:
    """Traceable outcome of the 7-step verification protocol (alg:III_12_protocol)."""

    all_passed: bool
    recommended_classical_solver: str
    breakeven_queries: float | None
    ranking_reversal_warning: bool
    manifest_sha256: str
    failed_steps: tuple[str, ...]


def analyze_ranking_reversal(
    started_runs: int,
    completed_runs: int,
    passed_runs: int,
    costs_a: tuple[float, float],
    costs_b: tuple[float, float],
    weight_p: float,
) -> dict[str, object]:
    """Evaluate denominator & task-weight ranking reversal (satz:III_12_ranking_reversal)."""
    if started_runs <= 0 or completed_runs <= 0 or completed_runs > started_runs:
        raise ValueError("Invalid started/completed run counts")
    rate_started = passed_runs / started_runs
    rate_completed = passed_runs / completed_runs
    c_a = weight_p * costs_a[0] + (1.0 - weight_p) * costs_a[1]
    c_b = weight_p * costs_b[0] + (1.0 - weight_p) * costs_b[1]
    winner = "A" if c_a < c_b else ("B" if c_b < c_a else "tie")
    return {
        "pass_rate_started": rate_started,
        "pass_rate_completed": rate_completed,
        "denominator_gap": abs(rate_completed - rate_started),
        "weighted_cost_a": c_a,
        "weighted_cost_b": c_b,
        "winner": winner,
    }


def execute_seven_step_protocol(
    *,
    observables: Sequence[str],
    budgets: Sequence[float],
    has_spatial_ops: bool = False,
    dae_index: int = 0,
    has_guards: bool = False,
    stiffness_ratio: float = 1.0,
    classical_ref_error: float = 0.0,
    spatial_error: float = 0.0,
    temporal_error: float = 0.0,
    c_data: float = 0.0,
    c_train: float = 0.0,
    c_inf: float = 1.0,
    c_ref: float = 1.0,
    use_surrogate: bool = False,
    surrogate_guarded: bool = False,
    controlled_plant: bool = False,
    pbh_observable: bool = True,
    joseph_psd_ok: bool = True,
    git_commit: str = "HEAD",
    seed: int = 0,
    data_sha256: str = "",
) -> ProjectVerificationReport:
    """Execute the 7-step verification protocol (alg:III_12_protocol)."""
    failed: list[str] = []

    # Step 1: Mandate & budget contract
    if not observables or not budgets or any(b <= 0.0 for b in budgets):
        failed.append("step1_budget_contract")

    # Step 2 & 3: Structure classification and classical reference solver
    if dae_index >= 2:
        solver = "RATTLE"
    elif dae_index == 1:
        solver = "Radau_or_IDA"
    elif has_spatial_ops:
        solver = "MOL_TVD_or_D2Q9"
    elif has_guards:
        solver = "DP54_with_brentq"
    elif stiffness_ratio >= 50.0:
        solver = "esdirk32_or_BDF"
    else:
        solver = "rk45_or_QSS"

    if budgets and classical_ref_error > max(budgets):
        failed.append("step3_classical_reference_budget")
    if has_spatial_ops and (spatial_error < 0.0 or temporal_error < 0.0):
        failed.append("step3_error_separation")

    # Step 4: Break-even & leakage-free ML/ROM check
    breakeven = (c_data + c_train) / (c_ref - c_inf) if c_inf < c_ref else None
    if use_surrogate and breakeven is None:
        failed.append("step4_unjustified_surrogate_no_breakeven")

    # Step 5: Uncertainty, OOD, projection, hard fallback
    if use_surrogate and not surrogate_guarded:
        failed.append("step5_unguarded_surrogate")

    # Step 6: Estimator & controller verification
    if controlled_plant and not (pbh_observable and joseph_psd_ok):
        failed.append("step6_estimator_controller_check")

    # Step 7: Reproducible traceability manifest
    if not git_commit or not data_sha256:
        failed.append("step7_traceability_manifest")

    manifest = {
        "observables": list(observables),
        "budgets": list(budgets),
        "solver": solver,
        "git_commit": git_commit,
        "seed": seed,
        "data_sha256": data_sha256,
    }
    manifest_sha = hashlib.sha256(
        json.dumps(manifest, sort_keys=True).encode("ascii")
    ).hexdigest()

    return ProjectVerificationReport(
        all_passed=(len(failed) == 0),
        recommended_classical_solver=solver,
        breakeven_queries=breakeven,
        ranking_reversal_warning=False,
        manifest_sha256=manifest_sha,
        failed_steps=tuple(failed),
    )
