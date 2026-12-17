"""Mathematical model specification for lab 'bildpruefung'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'bildpruefung'
BOOK_SECTION = 'I.1-III.12, Appendix B'


@dataclass(frozen=True)
class LabModelSpec:
    lab_id: str
    title: str
    book_section: str
    summary: str
    field_archives: tuple[str, ...]
    state_variables: tuple[str, ...] = field(default_factory=tuple)
    governing_equations: tuple[str, ...] = field(default_factory=tuple)


MODEL_SPEC = LabModelSpec(
    lab_id=LAB_ID,
    title='Figure Atlas & Quantitative Plot Verification Laboratory',
    book_section=BOOK_SECTION,
    summary='The historical atlas covers the 100 numbered figures of the v9.22 print edition. The lab includes phase portraits, Dolan-More performance profiles, C05/C09/C12/C19R/C21/CP2 curve data and SHA-256 checks. A separate repository test checks the 127 figure captions in the combined v12.0 PDF.',
    field_archives=('Transfer_und_Vergleichsfelder.zip',),
    state_variables=('c05_states: (y1, y2) with hysteresis thresholds 5.8 and 2.5', 'c09_levels: (h1_m, h2_m, u_regler_V, u_wirksam_V) across k=0..15 discrete steps', 'c12_kinematics: (x1..x4 [m], v1..v4 [m/s]) at t_s in {0,1,2,3,4}', 'c19r_weights: source/well cell weights (1.0 center vs 0.25 area-averaged)', 'profile_scores: (ms, score, pareto, tau) over 57 solver/quantum configurations'),
    governing_equations=('Score budget classification: score = max_j |x_j - x_ref_j| / budget_j <= 1.0', 'C12 elastic 4-ball collision transfer: v_after = v_before exchanged across equal masses', 'Dolan-More performance profile: rho_s(tau) = |{p : t_{p,s} / min_q t_{p,q} <= tau}| / N_p'),
)


def load_config() -> dict[str, object]:
    """Load the deterministic lab configuration."""
    return json.loads((LAB_DIR / "config" / "lab_config.json").read_text(encoding="ascii"))


def describe_model() -> dict[str, object]:
    """Return a JSON-serializable model descriptor including equations and tolerances."""
    cfg = load_config()
    return {
        "lab_id": MODEL_SPEC.lab_id,
        "title": MODEL_SPEC.title,
        "book_section": MODEL_SPEC.book_section,
        "summary": MODEL_SPEC.summary,
        "field_archives": list(MODEL_SPEC.field_archives),
        "state_variables": list(MODEL_SPEC.state_variables),
        "governing_equations": list(MODEL_SPEC.governing_equations),
        "parameters": dict(cfg.get("parameters") or {}),
        "tolerances": dict(cfg.get("tolerances") or {}),
        "config": cfg,
    }
