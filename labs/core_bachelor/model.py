"""Mathematical model specification for lab 'core_bachelor'."""

from __future__ import annotations

from dataclasses import dataclass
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


MODEL_SPEC = LabModelSpec(
    lab_id=LAB_ID,
    title='Core Bachelor Computational Laboratory (Chapters 1-18 Examples & Contracts)',
    book_section=BOOK_SECTION,
    summary='Covers core ODE initial-value problems, RK4 step-size error budgets, adaptive DP5(4), implicit Radau IIA and BDF, DAE pendulum constraints, Brent root-bracketing and hybrid saltation events, method-of-lines PDEs, QSS/DEVS quantization, and pure-Python D2Q9 LBM verification.',
    field_archives=(),
)


def load_config() -> dict[str, object]:
    """Load the deterministic lab configuration."""
    return json.loads((LAB_DIR / "config" / "lab_config.json").read_text(encoding="ascii"))


def describe_model() -> dict[str, object]:
    """Return a JSON-serializable model descriptor."""
    return {
        "lab_id": MODEL_SPEC.lab_id,
        "title": MODEL_SPEC.title,
        "book_section": MODEL_SPEC.book_section,
        "summary": MODEL_SPEC.summary,
        "field_archives": list(MODEL_SPEC.field_archives),
        "config": load_config(),
    }
