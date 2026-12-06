"""Mathematical model specification for lab 'kavitaet_verlauf'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'kavitaet_verlauf'
BOOK_SECTION = 'III.5, III.9'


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
    title='CP2 Full-Grid (257x257) Startup Trajectory & POD-Blending Laboratory',
    book_section=BOOK_SECTION,
    summary='Evaluates closed-loop POD stepper, direct vs correction transform operators, and error-guarded blending across dense startup and nonforecast cavity ticks.',
    field_archives=(),
    state_variables=('f_i(x, y): 9-velocity D2Q9 discrete distribution functions (AoS and SoA layouts)', 'rho(x, y), u(x, y), v(x, y): macroscopic fluid density and velocity'),
    governing_equations=('D2Q9 BGK collision-streaming: f_i(x+c_i, t+1) = f_i(x, t) - (1/tau)*(f_i(x, t) - f_i^eq(rho, u))', 'Exact layout equivalence invariant: ||f_AoS - f_SoA||_inf <= 1e-12'),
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
