"""Mathematical model specification for lab 'cp2_operatoren'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'cp2_operatoren'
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
    title='CP2 Operator Surrogates & C++20 Reference Kernel Laboratory',
    book_section=BOOK_SECTION,
    summary='Evaluates hybrid operator surrogates against double-precision C++20 string (Verlet/Newmark) and D2Q9 cavity references across Reynolds sweeps.',
    field_archives=('CP2_Operatorfelder.zip',),
    state_variables=('u(t, x): dispersive/classical string displacement with bending stiffness gamma', 'U_cav(t, x, y): divergence-projected D2Q9 cavity velocity field'),
    governing_equations=('Dispersive wave PDE: u_tt = c^2 * u_xx - gamma * u_xxxx', 'Discrete divergence projection: div(P(u)) = 0 on interior cells', 'C++20 Verlet/Newmark reference in impl.cpp'),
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
