"""Mathematical model specification for lab 'physik_residual'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'physik_residual'
BOOK_SECTION = 'III.8, III.9'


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
    title='Physics Residual, Exact Rational Goal Certification & Dual Operator Lab',
    book_section=BOOK_SECTION,
    summary='Certifies discrete elliptic residual goals via exact rational arithmetic plus dual-operator sensor error bounds on groundwater wells and cavity fields.',
    field_archives=('Transfer_und_Vergleichsfelder.zip',),
    state_variables=('x in Q^n: exact rational field state (fractions.Fraction)', 'z in R^n: dual-operator adjoint witness certifying goal interval [L, U]'),
    governing_equations=('Elliptic discrete residual: r = b - K*x, with exact rational interval enclosure', 'Goal-oriented dual bound: <g, x_true - x> = <z, r> + dual_residual_error', 'Exact integer-scaled 1D stencil check in impl.cpp'),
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
