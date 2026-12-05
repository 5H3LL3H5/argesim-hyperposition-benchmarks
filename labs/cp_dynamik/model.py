"""Mathematical model specification for lab 'cp_dynamik'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'cp_dynamik'
BOOK_SECTION = 'III.6, III.8'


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
    title='CP1/B & CP2/2 Dynamical Transform-Kernel Laboratory',
    book_section=BOOK_SECTION,
    summary='Compares 7 integral-transform kernel readouts (Fourier, Laplace, Wavelet, Hankel, 1D Radon, Wavelet-Laplace, Fourier-Mellin) with POD and RBF/Volterra models on CP1/B predator-prey trajectories and CP2/2 piecewise-constant lid drives.',
    field_archives=('CP_Dynamikfelder.zip',),
    state_variables=('y(t) in R^10: nonlinear coupled population/enzyme reaction states (CP1 Task B, t in [0, 10])', 'U_cav(t, x, y): 33x33 D2Q9 cavity velocity fields across 8 lid-drive intervals'),
    governing_equations=('CP1 stiff/nonstiff ODE system: dy/dt = f_CP1(y; v1_start, z2_start), t in [0, 10]', 'Causal multi-interval operator rollout respecting temporal non-anticipativeness'),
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
