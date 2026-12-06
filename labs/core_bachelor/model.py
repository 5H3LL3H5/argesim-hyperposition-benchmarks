"""Mathematical model specification for lab 'core_bachelor'."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
LAB_ID = 'core_bachelor'
BOOK_SECTION = 'I.1-I.10, II.1-II.5'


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
    title='Core Bachelor Computational Laboratory (Chapters 1-18 Examples & Contracts)',
    book_section=BOOK_SECTION,
    summary='Covers core ODE initial-value problems, RK4 step-size error budgets, adaptive DP5(4), implicit Radau IIA and BDF, DAE pendulum constraints, Brent root-bracketing and hybrid saltation events, method-of-lines PDEs, QSS/DEVS quantization, and pure-Python D2Q9 LBM verification.',
    field_archives=(),
    state_variables=('y(t): ODE/DAE/PDE state vector across Chapters 1-18 examples', 't_event: hybrid event root bracket [left, right] with nextafter/ULP resolution check'),
    governing_equations=('Core test ODE: dy/dt = -2*y, y(0) = 1 -> y(t) = exp(-2*t)', 'RK4 global error budget: e_N <= C * h^4', 'Brent root isolation with sub-ULP EventBracket guard'),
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
