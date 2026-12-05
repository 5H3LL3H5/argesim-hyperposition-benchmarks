"""Mathematical model specification for lab 'cp2_feldlabor'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'cp2_feldlabor'
BOOK_SECTION = 'III.5, III.8'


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
    title='CP2 Field Laboratory (Swinging Rope & D2Q9 Lid-Driven Cavity)',
    book_section=BOOK_SECTION,
    summary="NumPy-only verification of FNO and Newmark predictions against exact d'Alembert rope waves (65 and 501 nodes) and 17x17 D2Q9 cavity fields.",
    field_archives=(),
    state_variables=('u_rope(t, x): transverse displacement of vibrating string on x in [0, 0.5] (N=65, 501)', 'u_cav(t, x, y), v_cav(t, x, y): 17x17 D2Q9 lid-driven cavity velocity fields'),
    governing_equations=("1D wave equation: u_tt = c^2 * u_xx with d'Alembert odd reflection and Dirichlet endpoints u(t,0)=u(t,L)=0", '2D incompressible D2Q9 Navier-Stokes cavity flow at Re=100, lid speed U=0.05'),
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
