"""Mathematical model specification for lab 'kavitaet_kleingitter'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'kavitaet_kleingitter'
BOOK_SECTION = 'II.7, II.8, III.5'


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
    title='CP2 Cavity Small-Grid (9x9 & 17x17) QSS vs Classical Matrix',
    book_section=BOOK_SECTION,
    summary='Systematic evaluation of 19 quantized-state methods and 9 classical ODE solvers plus IDAS DAE on 9x9 and 17x17 lid-driven cavity vorticity/D2Q9 systems.',
    field_archives=('Kavitaet_Kleingitter_Felder.zip',),
    state_variables=('omega(t, x, y): 2D vorticity field on 17x17 grid (225 interior DOFs)', 'psi(t, x, y): streamfunction solving -Laplacian(psi) = omega via 2D DST'),
    governing_equations=('Vorticity-streamfunction Navier-Stokes: d(omega)/dt = (1/Re)*Laplacian(omega) - u*omega_x - v*omega_y', 'Poisson streamfunction equation: -Laplacian(psi) = omega with no-slip wall boundary vorticity'),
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
